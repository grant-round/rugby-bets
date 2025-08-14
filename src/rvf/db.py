from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


def _create_engine_url(db_url: str):
    connect_args = {}
    if db_url.startswith("sqlite"):  # pragma: no cover - behavior specific to sqlite
        connect_args = {"check_same_thread": False}
    engine = create_engine(db_url, future=True, pool_pre_ping=True, connect_args=connect_args)
    return engine


engine = _create_engine_url(settings.db_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


@contextmanager
def session_scope() -> Iterator:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()