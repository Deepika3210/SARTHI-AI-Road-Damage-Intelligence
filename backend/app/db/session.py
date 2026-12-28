from typing import Generator, Dict, Any
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base, Session

from backend.app.core.config import get_settings
from backend.app.core.logging_config import logger

settings = get_settings()

Base = declarative_base()

_active_db_backend = "postgresql"
_active_db_url = settings.DATABASE_URL
_fallback_reason = None


def _build_engine(url: str):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    kwargs: Dict[str, Any] = {"pool_pre_ping": True, "connect_args": connect_args}
    if not url.startswith("sqlite"):
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 10
    return create_engine(url, **kwargs)


def init_engine():
    global _active_db_backend, _active_db_url, _fallback_reason
    primary_url = settings.DATABASE_URL
    if primary_url.startswith("sqlite"):
        _active_db_backend = "sqlite"
        _active_db_url = primary_url
        return _build_engine(primary_url)

    try:
        eng = _build_engine(primary_url)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        _active_db_backend = "postgresql"
        _active_db_url = primary_url
        _fallback_reason = None
        logger.info("Connected to primary PostgreSQL database.")
        return eng
    except Exception as exc:
        if settings.ENABLE_SQLITE_FALLBACK:
            _active_db_backend = "sqlite_fallback"
            _active_db_url = settings.SQLITE_FALLBACK_URL
            _fallback_reason = str(exc)
            logger.warning(
                "PostgreSQL unavailable (%s). Using local SQLite fallback at %s",
                exc,
                _active_db_url,
            )
            return _build_engine(_active_db_url)
        raise


engine = init_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_status() -> Dict[str, Any]:
    healthy = False
    error = None
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        healthy = True
    except Exception as exc:
        error = str(exc)

    return {
        "backend": _active_db_backend,
        "healthy": healthy,
        "fallback_reason": _fallback_reason,
        "error": error,
    }

