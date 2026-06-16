from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import SourceChange, SourceFile, TrackingSpec
from app.schemas import SourceChangeRead
from app.services.suggestion_service import create_review_items
from app.services.tracking_service import matches

router = APIRouter(prefix="/api/source-changes", tags=["changes"])


@router.get("", response_model=list[SourceChangeRead])
def list_all(session: Session = Depends(get_session)):
    return session.scalars(
        select(SourceChange).order_by(SourceChange.detected_at.desc())
    ).all()


@router.get("/{change_id}", response_model=SourceChangeRead)
def get_one(change_id: str, session: Session = Depends(get_session)):
    change = session.get(SourceChange, change_id)
    if change is None:
        raise HTTPException(status_code=404, detail="Source change not found")
    return change


@router.post("/{change_id}/generate-suggestion")
def generate_suggestion(change_id: str, session: Session = Depends(get_session)):
    change = session.get(SourceChange, change_id)
    if change is None:
        raise HTTPException(status_code=404, detail="Source change not found")
    source_file = session.get(SourceFile, change.source_file_id)
    if source_file is None:
        raise HTTPException(status_code=409, detail="Source file is unavailable")
    specs = session.scalars(
        select(TrackingSpec).where(
            TrackingSpec.workspace_id == change.workspace_id,
            TrackingSpec.status == "active",
            (TrackingSpec.source_folder_id == source_file.source_folder_id)
            | (TrackingSpec.source_folder_id.is_(None)),
        )
    ).all()
    matching = [
        spec for spec in specs if matches(spec.source_pattern, source_file.relative_path)
    ]
    created = create_review_items(session, change, source_file, matching)
    session.commit()
    return {"review_items_created": created}
