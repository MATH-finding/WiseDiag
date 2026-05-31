from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.settings import settings
from app.db.base import Base

engine = create_engine(settings.database_url, echo=settings.database_echo)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db() -> None:
    if not settings.database_init_schema_on_startup:
        return

    from app.modules.auth import repository as auth_repository  # noqa: F401
    from app.modules.consultations import models as consultations_models  # noqa: F401
    from app.modules.knowledge import models as knowledge_models  # noqa: F401
    from app.modules.patients import models as patients_models  # noqa: F401
    from app.modules.users import models as users_models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
