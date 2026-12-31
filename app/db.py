"""Database engine, session factory, declarative base and FastAPI dependency.

Handbook Stage 2, issue #29:
- SQLite for the first two stages (handbook Page 5)
- Alembic migrations from the first table (handbook Page 7)
- DATABASE_URL comes from settings, never hardcoded (handbook Page 5)

Sync SQLAlchemy is used on purpose: the Stage 1 pipeline (readers, splitter,
extractor) is synchronous. FastAPI runs sync route handlers in a threadpool.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.settings import get_settings

settings = get_settings()

_connect_args = (
    {"check_same_thread": False}
    if settings.database_url.startswith("sqlite")
    else {}
)

engine = create_engine(settings.database_url, connect_args=_connect_args)

SessionLocal = sessionmaker(
    bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: yield a session and always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
