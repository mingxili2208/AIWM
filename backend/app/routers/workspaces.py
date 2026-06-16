from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Workspace
from app.schemas import WorkspaceCreate, WorkspaceOpen, WorkspaceRead
from app.services.workspace_service import create_workspace, open_workspace

router = APIRouter(prefix="/api/workspaces", tags=["workspaces"])


@router.post("", response_model=WorkspaceRead, status_code=201)
def create(payload: WorkspaceCreate):
    return create_workspace(payload.name, payload.root_path)


@router.post("/open", response_model=WorkspaceRead)
def open_existing(payload: WorkspaceOpen):
    return open_workspace(payload.root_path)


@router.get("/current", response_model=WorkspaceRead)
def current(session: Session = Depends(get_session)):
    return session.scalar(select(Workspace).limit(1))


@router.get("/{workspace_id}/status")
def status(workspace_id: str, session: Session = Depends(get_session)):
    workspace = session.get(Workspace, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return {
        "id": workspace.id,
        "name": workspace.name,
        "root_path": workspace.root_path,
        "status": "active",
    }
