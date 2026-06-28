"""Database factory — pick backend via DATABASE_BACKEND env var."""
import logging

from app.config import DATABASE_BACKEND
from app.db.base import DatabaseBackend

logger = logging.getLogger("kamero.db")

_backend: DatabaseBackend | None = None


def create_backend() -> DatabaseBackend:
    backend = DATABASE_BACKEND.lower()

    if backend == "sqlite":
        from app.db.sqlite_backend import SQLiteBackend
        return SQLiteBackend()

    if backend == "firestore":
        from app.db.firestore_backend import FirestoreBackend
        return FirestoreBackend()

    if backend in ("postgres", "postgresql"):
        from app.db.postgres_backend import PostgresBackend
        return PostgresBackend()

    raise ValueError(
        f"Unknown DATABASE_BACKEND={DATABASE_BACKEND!r}. "
        "Use sqlite, firestore, or postgres."
    )


def get_backend() -> DatabaseBackend:
    global _backend
    if _backend is None:
        _backend = create_backend()
        logger.info("Database backend: %s", DATABASE_BACKEND)
    return _backend


def init_db() -> None:
    get_backend().init()


def get_db():
    """FastAPI dependency — yields the shared database backend."""
    yield get_backend()
