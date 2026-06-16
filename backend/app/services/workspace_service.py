from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from sqlalchemy import select

from app.config import (
    DATABASE_NAME,
    DEFAULT_IGNORES,
    WORKSPACE_DIR,
    set_current_workspace,
    workspace_db_path,
)
from app.database import session_for
from app.events import record_event
from app.models import Workspace


def validate_workspace_root(raw_path: str, require_initialized: bool = False) -> Path:
    root = Path(raw_path).expanduser().resolve()
    if root == Path(root.anchor):
        raise HTTPException(status_code=400, detail="System root cannot be a workspace")
    if not root.exists() or not root.is_dir():
        raise HTTPException(status_code=400, detail="Workspace root must be an existing directory")
    if require_initialized and not workspace_db_path(root).is_file():
        raise HTTPException(status_code=400, detail="Workspace is not initialized")
    return root


def upgrade_database(db_path: Path) -> None:
    backend_dir = Path(__file__).resolve().parents[2]
    config = Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "migrations"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    command.upgrade(config, "head")


def create_workspace(name: str, raw_path: str) -> Workspace:
    root = validate_workspace_root(raw_path)
    metadata_dir = root / WORKSPACE_DIR
    db_path = metadata_dir / DATABASE_NAME
    if db_path.exists():
        raise HTTPException(status_code=409, detail="Workspace already exists; open it instead")

    for relative in (
        "markdown/projects",
        "markdown/experiments",
        "markdown/tasks",
        "markdown/checkpoints",
        "markdown/reviews",
        "analysis",
        "imports",
        "exports",
        "logs",
    ):
        (metadata_dir / relative).mkdir(parents=True, exist_ok=True)

    config_lines = [
        f'name: "{name}"',
        f'root_path: "{root}"',
        "ignore:",
        *[f'  - "{pattern}"' for pattern in DEFAULT_IGNORES],
        "ai:",
        "  enabled: false",
    ]
    (metadata_dir / "config.yaml").write_text("\n".join(config_lines) + "\n", encoding="utf-8")
    upgrade_database(db_path)

    with session_for(db_path) as session:
        workspace = Workspace(name=name, root_path=str(root), db_path=str(db_path))
        session.add(workspace)
        session.flush()
        record_event(session, workspace.id, "workspace.created", "workspace", workspace.id)
        session.commit()
        session.refresh(workspace)

    set_current_workspace(root)
    return workspace


def open_workspace(raw_path: str) -> Workspace:
    root = validate_workspace_root(raw_path, require_initialized=True)
    db_path = workspace_db_path(root)
    upgrade_database(db_path)
    with session_for(db_path) as session:
        workspace = session.scalar(select(Workspace).limit(1))
        if workspace is None:
            raise HTTPException(status_code=400, detail="Workspace database is invalid")
        record_event(session, workspace.id, "workspace.opened", "workspace", workspace.id)
        session.commit()
        session.refresh(workspace)
    set_current_workspace(root)
    return workspace

