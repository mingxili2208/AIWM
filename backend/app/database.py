from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session

from app.config import get_current_workspace_root, workspace_db_path


class Base(DeclarativeBase):
    pass


_engines: dict[Path, Engine] = {}


def get_engine(db_path: Path) -> Engine:
    db_path = db_path.resolve()
    engine = _engines.get(db_path)
    if engine is not None:
        return engine

    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def configure_sqlite(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    _engines[db_path] = engine
    return engine


def current_db_path() -> Path:
    root = get_current_workspace_root()
    if root is None:
        raise HTTPException(status_code=404, detail="No active workspace")
    return workspace_db_path(root)


def get_session() -> Generator[Session, None, None]:
    with Session(get_engine(current_db_path())) as session:
        yield session


@contextmanager
def session_for(db_path: Path) -> Generator[Session, None, None]:
    with Session(get_engine(db_path)) as session:
        yield session

