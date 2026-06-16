from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_session
from app.events import record_event
from app.models import SourceFile, SourceFolder, Workspace
from app.schemas import (
    ScanResult,
    SourceFileRead,
    SourceFolderCreate,
    SourceFolderRead,
)
from app.services.scanner_service import scan_source_folder

router = APIRouter(prefix="/api/source-folders", tags=["sources"])


def _folder(session: Session, folder_id: str) -> SourceFolder:
    folder = session.get(SourceFolder, folder_id)
    if folder is None:
        raise HTTPException(status_code=404, detail="Source folder not found")
    return folder


@router.post("", response_model=SourceFolderRead, status_code=201)
def create(payload: SourceFolderCreate, session: Session = Depends(get_session)):
    path = Path(payload.path).expanduser().resolve()
    if path == Path(path.anchor):
        raise HTTPException(status_code=400, detail="System root cannot be indexed")
    if not path.exists() or not path.is_dir():
        raise HTTPException(status_code=400, detail="Source folder must be an existing directory")
    workspace = session.scalar(select(Workspace).limit(1))
    folder = SourceFolder(
        workspace_id=workspace.id,
        name=payload.name,
        path=str(path),
        linked_project_id=payload.linked_project_id,
    )
    session.add(folder)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Source folder already exists")
    record_event(session, workspace.id, "source_folder.created", "source_folder", folder.id)
    session.commit()
    session.refresh(folder)
    return folder


@router.get("", response_model=list[SourceFolderRead])
def list_all(session: Session = Depends(get_session)):
    return session.scalars(select(SourceFolder).order_by(SourceFolder.created_at)).all()


@router.get("/{folder_id}", response_model=SourceFolderRead)
def get_one(folder_id: str, session: Session = Depends(get_session)):
    return _folder(session, folder_id)


@router.post("/{folder_id}/scan", response_model=ScanResult)
def scan(folder_id: str, session: Session = Depends(get_session)):
    return scan_source_folder(session, _folder(session, folder_id))


@router.get("/{folder_id}/files", response_model=list[SourceFileRead])
def files(folder_id: str, session: Session = Depends(get_session)):
    _folder(session, folder_id)
    return session.scalars(
        select(SourceFile)
        .where(SourceFile.source_folder_id == folder_id)
        .order_by(SourceFile.relative_path)
    ).all()

