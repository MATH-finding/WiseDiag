from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.deps.auth import require_permission_dependency
from app.api.deps.rate_limit import limiter
from app.api.schemas.diagnostic_card import DiagnosticCardRequest, DiagnosticCardResponse
from app.modules.auth.service import AuthenticatedUser
from app.modules.diagnostic_card.service import generate_diagnostic_card

router = APIRouter(prefix="/diagnostic-card")
CurrentUser = Annotated[AuthenticatedUser, Depends(require_permission_dependency("rag.use"))]


@router.post("/generate", response_model=DiagnosticCardResponse)
@limiter.limit("10/minute")
def generate_card(request: Request, payload: DiagnosticCardRequest, _: CurrentUser) -> DiagnosticCardResponse:
    return generate_diagnostic_card(payload)
