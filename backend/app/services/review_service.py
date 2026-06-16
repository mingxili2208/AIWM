from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.events import record_event
from app.models import (
    Checkpoint,
    Experiment,
    ReviewItem,
    SourceChange,
    SourceFile,
    SourceFolder,
    TrackingSpec,
)
from app.schemas import CheckpointData, ExperimentData
from app.utils import json_dump, json_load, sha256_file, utc_now


def accept_review(
    session: Session,
    item: ReviewItem,
    edited_payload: dict[str, Any] | None,
    comment: str | None,
) -> tuple[ReviewItem, dict[str, Any] | None]:
    if item.status != "pending":
        raise HTTPException(status_code=409, detail="Review item is not pending")

    change = session.get(SourceChange, item.source_id)
    source_file = session.get(SourceFile, change.source_file_id) if change else None
    if change is None or source_file is None:
        _mark_conflict(session, item, "Source change is unavailable")
        raise HTTPException(status_code=409, detail="Review source is unavailable")

    source_path = Path(source_file.path)
    if change.change_type != "deleted":
        actual_hash = sha256_file(source_path) if source_path.is_file() else None
        if (
            source_file.status != "active"
            or source_file.hash != item.source_hash
            or actual_hash != item.source_hash
        ):
            _mark_conflict(session, item, "Source file changed after this suggestion")
            raise HTTPException(status_code=409, detail="Review source is stale")
    elif source_file.status != "deleted" or source_path.exists():
        _mark_conflict(session, item, "Deleted source file has reappeared")
        raise HTTPException(status_code=409, detail="Review source is stale")

    payload = edited_payload if edited_payload is not None else json_load(item.proposed_payload, {})
    target: Experiment | Checkpoint | None = None
    try:
        if item.suggestion_type in {"experiment_result_update", "experiment_config_update"}:
            data = ExperimentData.model_validate(payload)
            target = _upsert_experiment(session, item, source_file, data)
            item.target_object_type = "experiment"
            item.target_object_id = target.id
        elif item.suggestion_type == "checkpoint_candidate":
            data = CheckpointData.model_validate(payload)
            target = Checkpoint(workspace_id=item.workspace_id, **data.model_dump())
            session.add(target)
            session.flush()
            item.target_object_type = "checkpoint"
            item.target_object_id = target.id
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc

    item.proposed_payload = json_dump(payload)
    item.status = "accepted"
    item.human_comment = comment
    item.updated_at = utc_now()
    change.analysis_status = "reviewed"
    record_event(
        session,
        item.workspace_id,
        "review.accepted",
        "review_item",
        item.id,
        {
            "target_object_type": item.target_object_type,
            "target_object_id": item.target_object_id,
        },
    )
    session.commit()
    session.refresh(item)
    if target is not None:
        session.refresh(target)
    return item, _model_dict(target) if target is not None else None


def set_review_status(
    session: Session,
    item: ReviewItem,
    status: str,
    comment: str | None,
) -> ReviewItem:
    if item.status != "pending":
        raise HTTPException(status_code=409, detail="Review item is not pending")
    item.status = status
    item.human_comment = comment
    record_event(
        session,
        item.workspace_id,
        f"review.{status}",
        "review_item",
        item.id,
        {"comment": comment},
    )
    session.commit()
    session.refresh(item)
    return item


def _mark_conflict(session: Session, item: ReviewItem, comment: str) -> None:
    item.status = "conflict"
    item.human_comment = comment
    record_event(
        session,
        item.workspace_id,
        "review.conflict",
        "review_item",
        item.id,
        {"comment": comment},
    )
    session.commit()


def _upsert_experiment(
    session: Session,
    item: ReviewItem,
    source_file: SourceFile,
    data: ExperimentData,
) -> Experiment:
    tracking_spec = session.get(TrackingSpec, item.tracking_spec_id) if item.tracking_spec_id else None
    target = None
    if (
        tracking_spec
        and tracking_spec.linked_object_type == "experiment"
        and tracking_spec.linked_object_id
    ):
        target = session.get(Experiment, tracking_spec.linked_object_id)
        if target is None:
            raise HTTPException(status_code=422, detail="Linked experiment does not exist")

    values = data.model_dump()
    if target is None:
        if not values.get("project_id"):
            folder = session.get(SourceFolder, source_file.source_folder_id)
            values["project_id"] = folder.linked_project_id if folder else None
        target = Experiment(workspace_id=item.workspace_id, **_serialize_experiment(values))
        session.add(target)
        session.flush()
        return target

    for key, value in _serialize_experiment(values).items():
        if value is not None:
            setattr(target, key, value)
    return target


def _serialize_experiment(values: dict[str, Any]) -> dict[str, Any]:
    serialized = dict(values)
    for key in ("metrics", "artifacts"):
        if serialized.get(key) is not None:
            serialized[key] = json_dump(serialized[key])
    return serialized


def _model_dict(model) -> dict[str, Any]:
    return {column.name: getattr(model, column.name) for column in model.__table__.columns}
