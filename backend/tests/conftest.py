from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.database import session_for
from app.routers import sources
from app.schemas import SourceFolderCreate
from app.services.workspace_service import create_workspace


@pytest.fixture
def workspace_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    config_dir = tmp_path / "config"
    monkeypatch.setenv("AIWM_CONFIG_DIR", str(config_dir))
    workspace_root = tmp_path / "workspace"
    workspace_root.mkdir()
    source_root = tmp_path / "source"
    source_root.mkdir()
    workspace = create_workspace("Test workspace", str(workspace_root))
    yield workspace, workspace_root, source_root


@pytest.fixture
def session(workspace_env):
    workspace, _, _ = workspace_env
    with session_for(Path(workspace.db_path)) as database_session:
        yield database_session


@pytest.fixture(autouse=True)
def clean_env():
    old = os.environ.get("AIWM_CONFIG_DIR")
    yield
    if old is None:
        os.environ.pop("AIWM_CONFIG_DIR", None)
    else:
        os.environ["AIWM_CONFIG_DIR"] = old


def add_source(session, source_root: Path):
    return sources.create(
        SourceFolderCreate(name="Source", path=str(source_root)),
        session,
    )

