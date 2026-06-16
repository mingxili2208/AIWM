from pathlib import Path

import pytest
from fastapi import HTTPException

from app.routers import dashboard, objects
from app.services.workspace_service import open_workspace, validate_workspace_root


def test_workspace_initializes_database_and_restores(workspace_env):
    workspace, workspace_root, _ = workspace_env
    assert (workspace_root / ".phd-workspace" / "workspace.db").is_file()
    assert (workspace_root / ".phd-workspace" / "config.yaml").is_file()

    reopened = open_workspace(str(workspace_root))
    assert reopened.id == workspace.id


def test_rejects_system_root():
    with pytest.raises(HTTPException) as exc:
        validate_workspace_root(Path("/").anchor)
    assert exc.value.status_code == 400


def test_object_crud_and_dashboard(session):
    project = objects.create_object(
        "projects",
        {"title": "SafeBench", "current_status": "active"},
        session,
    )
    project_id = project["id"]
    updated = objects.update_object(
        "projects",
        project_id,
        {
            "title": "SafeBench HK",
            "current_status": "active",
            "current_goal": "Run baseline",
        },
        session,
    )
    assert updated["current_goal"] == "Run baseline"

    objects.create_object("tasks", {"title": "Inspect results"}, session)
    objects.create_object(
        "checkpoints",
        {
            "scope_type": "project",
            "scope_id": project_id,
            "summary": "Baseline ready",
        },
        session,
    )
    result = dashboard.summary(session)
    assert result.active_projects == 1
    assert result.open_tasks == 1
    assert result.latest_checkpoints[0]["summary"] == "Baseline ready"

