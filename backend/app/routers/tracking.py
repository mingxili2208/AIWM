from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.events import record_event
from app.models import SourceFile, SourceFolder, TrackedItem, TrackingSpec, Workspace
from app.schemas import (
    PatternTestRequest,
    PatternTestResult,
    TrackedItemRead,
    TrackingSpecCreate,
    TrackingSpecRead,
    TrackingSpecUpdate,
)
from app.services.tracking_service import matches, sync_tracked_items
from app.utils import json_dump

router = APIRouter(prefix="/api", tags=["tracking"])


def _spec(session: Session, spec_id: str) -> TrackingSpec:
    spec = session.get(TrackingSpec, spec_id)
    if spec is None:
        raise HTTPException(status_code=404, detail="Tracking spec not found")
    return spec


@router.post("/tracking-specs", response_model=TrackingSpecRead, status_code=201)
def create(payload: TrackingSpecCreate, session: Session = Depends(get_session)):
    workspace = session.scalar(select(Workspace).limit(1))
    values = payload.model_dump()
    values["analysis_rules"] = (
        json_dump(values["analysis_rules"]) if values["analysis_rules"] is not None else None
    )
    values["review_required"] = int(values["review_required"])
    spec = TrackingSpec(workspace_id=workspace.id, **values)
    session.add(spec)
    session.flush()
    record_event(session, workspace.id, "tracking_spec.created", "tracking_spec", spec.id)
    session.commit()
    session.refresh(spec)
    return spec


@router.get("/tracking-specs", response_model=list[TrackingSpecRead])
def list_all(session: Session = Depends(get_session)):
    return session.scalars(select(TrackingSpec).order_by(TrackingSpec.created_at.desc())).all()


@router.post("/tracking-specs/test", response_model=PatternTestResult)
def test_pattern(payload: PatternTestRequest, session: Session = Depends(get_session)):
    folder = session.get(SourceFolder, payload.source_folder_id)
    if folder is None:
        raise HTTPException(status_code=404, detail="Source folder not found")
    paths = session.scalars(
        select(SourceFile.relative_path).where(
            SourceFile.source_folder_id == folder.id,
            SourceFile.status == "active",
        )
    ).all()
    matched = [path for path in paths if matches(payload.source_pattern, path)]
    return PatternTestResult(matches=matched, count=len(matched))


@router.get("/tracking-specs/{spec_id}", response_model=TrackingSpecRead)
def get_one(spec_id: str, session: Session = Depends(get_session)):
    return _spec(session, spec_id)


@router.put("/tracking-specs/{spec_id}", response_model=TrackingSpecRead)
def update(
    spec_id: str,
    payload: TrackingSpecUpdate,
    session: Session = Depends(get_session),
):
    spec = _spec(session, spec_id)
    values = payload.model_dump(exclude_unset=True)
    if "analysis_rules" in values:
        values["analysis_rules"] = (
            json_dump(values["analysis_rules"]) if values["analysis_rules"] is not None else None
        )
    if "review_required" in values:
        values["review_required"] = int(values["review_required"])
    for key, value in values.items():
        setattr(spec, key, value)
    record_event(session, spec.workspace_id, "tracking_spec.updated", "tracking_spec", spec.id)
    session.commit()
    session.refresh(spec)
    return spec


@router.delete("/tracking-specs/{spec_id}", status_code=204)
def delete(spec_id: str, session: Session = Depends(get_session)):
    spec = _spec(session, spec_id)
    spec.status = "inactive"
    record_event(session, spec.workspace_id, "tracking_spec.deleted", "tracking_spec", spec_id)
    session.commit()


@router.post("/tracking-specs/{spec_id}/sync", response_model=list[TrackedItemRead])
def sync(spec_id: str, session: Session = Depends(get_session)):
    spec = _spec(session, spec_id)
    items = sync_tracked_items(session, spec)
    session.commit()
    return items


@router.get("/tracked-items", response_model=list[TrackedItemRead])
def tracked_items(session: Session = Depends(get_session)):
    return session.scalars(select(TrackedItem).order_by(TrackedItem.updated_at.desc())).all()
