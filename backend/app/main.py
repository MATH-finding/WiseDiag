from contextlib import asynccontextmanager
import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler as slimit_handler
from slowapi.errors import RateLimitExceeded

from app.api.deps.rate_limit import limiter
from app.api.router import router as api_router
from app.api.schemas.system import RootResponse
from app.core.settings import settings
from app.db.session import SessionLocal, init_db
from app.modules.knowledge.service import (
    configure_import_executor,
    get_embedding_model,
    recover_interrupted_imports,
)
from app.modules.seed.seed_data import seed_consultations, seed_patients_full
from app.modules.users.service import seed_auth_defaults

logger = logging.getLogger(__name__)


def _warmup_embedding_model() -> None:
    """后台预热 embedding model，避免首次请求时加载。"""
    try:
        get_embedding_model()
        logger.info("Embedding model warmup completed.")
    except Exception as exc:
        logger.warning("Embedding model warmup failed: %s", exc)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()

    warmup_executor = ThreadPoolExecutor(max_workers=1)
    import_executor = ThreadPoolExecutor(max_workers=1)
    configure_import_executor(import_executor)

    loop = asyncio.get_running_loop()
    loop.run_in_executor(warmup_executor, _warmup_embedding_model)

    with SessionLocal() as session:
        if settings.auth_seed_on_startup:
            seed_auth_defaults(session)
        if settings.patients_seed_on_startup:
            seed_patients_full(session)
            seed_consultations(session)

    recover_interrupted_imports()

    try:
        yield
    finally:
        configure_import_executor(None)
        import_executor.shutdown(wait=False)
        warmup_executor.shutdown(wait=False)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Minimal FastAPI bootstrap for grassroots medical decision support workflows.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, slimit_handler)


@app.get("/", response_model=RootResponse)
def read_root() -> RootResponse:
    return RootResponse(
        name=settings.app_name,
        status="bootstrap-ready",
        message="Medical decision support backend skeleton is running.",
    )


app.include_router(api_router, prefix=settings.api_v1_prefix)
