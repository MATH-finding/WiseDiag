"""
Rate limiting using SlowAPI with Redis-backed storage.

Provides per-IP limits for unauthenticated endpoints (e.g. login)
and per-user limits for authenticated endpoints (e.g. rag/query).
"""

from __future__ import annotations

from typing import Callable

import jwt
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.settings import settings

# ---------------------------------------------------------------------------
# Core limiter instance
# ---------------------------------------------------------------------------

def _request_identifier(request: Request) -> str:
    """
    Return the user_id from a JWT Bearer token if present and valid,
    otherwise fall back to the client's remote IP address.

    This lets us count limits per-user (when authenticated) rather than
    per-IP, which is more useful for authenticated endpoints.
    """
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
        try:
            payload = jwt.decode(
                token,
                settings.jwt_secret_key,
                algorithms=[settings.jwt_algorithm],
                audience=settings.jwt_audience,
                issuer=settings.jwt_issuer,
                options={"verify_exp": True},
            )
            user_id = payload.get("sub")
            if user_id:
                return str(user_id)
        except jwt.PyJWTError:
            pass
    return get_remote_address(request)

limiter = Limiter(
    key_func=_request_identifier,
    default_limits=[f"{settings.rate_limit_default_per_ip}/minute"],
    storage_uri=settings.redis_url,
)

# ---------------------------------------------------------------------------
# Per-user limiter helpers (for use in route dependencies)
# ---------------------------------------------------------------------------


def rate_limit(limit_string: str) -> Callable[[Request], None]:
    """
    Returns a SlowAPI limit decorator for a given limit string.

    Usage (in a route):
        @router.post("/rag/query")
        @limiter.limit("30/minute")           # global per-user
        def query_rag(request: Request, ...):
            ...

    Or as a Depends:
        def endpoint(
            request: Request,
            _: Annotated[None, Depends(rate_limit("5/minute"))],
        ):
            ...
    """
    def dependency(request: Request) -> None:
        limiter._check_request_limit(request, request.scope.get("endpoint"), [limit_string])  # type: ignore[attr-defined]
    return dependency

