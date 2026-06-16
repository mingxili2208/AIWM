from __future__ import annotations

from typing import Any, Type

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.events import record_event
from app.models import Checkpoint, Experiment, Project, Task, Workspace
from app.schemas import CheckpointData, ExperimentData, ProjectData, TaskData
from app.utils import json_dump

router = APIRouter(prefix="/api", tags=["objects"])

OBJECTS: dict[str, tuple[Type, Type[BaseModel]]] = {
    "projects": (Project, ProjectData),
    "experiments": (Experiment, ExperimentData),
    "tasks": (Task, TaskData),
    "checkpoints": (Checkpoint, CheckpointData),
}


def _definition(kind: str):
    definition = OBJECTS.get(kind)
    if definition is None:
        raise HTTPException(status_code=404, detail="Unknown object type")
    return definition


def _serialize_values(kind: str, values: dict[str, Any]) -> dict[str, Any]:
    serialized = dict(values)
    json_fields = {
        "projects": ("key_files", "key_decisions"),
        "experiments": ("metrics", "artifacts"),
    }.get(kind, ())
    for key in json_fields:
        if serialized.get(key) is not None:
            serialized[key] = json_dump(serialized[key])
    return serialized


def _as_dict(instance) -> dict[str, Any]:
    return {
        column.name: getattr(instance, column.name)
        for column in instance.__table__.columns
    }


@router.get("/{kind}")
def list_objects(kind: str, session: Session = Depends(get_session)):
    model, _ = _definition(kind)
    return [_as_dict(item) for item in session.scalars(
        select(model).order_by(model.updated_at.desc())
    ).all()]


@router.post("/{kind}", status_code=201)
def create_object(
    kind: str,
    payload: dict[str, Any],
    session: Session = Depends(get_session),
):
    model, schema = _definition(kind)
    validated = schema.model_validate(payload)
    workspace = session.scalar(select(Workspace).limit(1))
    item = model(
        workspace_id=workspace.id,
        **_serialize_values(kind, validated.model_dump()),
    )
    session.add(item)
    session.flush()
    record_event(session, workspace.id, f"{kind[:-1]}.created", kind[:-1], item.id)
    session.commit()
    session.refresh(item)
    return _as_dict(item)


@router.get("/{kind}/{object_id}")
def get_object(kind: str, object_id: str, session: Session = Depends(get_session)):
    model, _ = _definition(kind)
    item = session.get(model, object_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Object not found")
    return _as_dict(item)


@router.put("/{kind}/{object_id}")
def update_object(
    kind: str,
    object_id: str,
    payload: dict[str, Any],
    session: Session = Depends(get_session),
):
    model, schema = _definition(kind)
    item = session.get(model, object_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Object not found")
    validated = schema.model_validate(payload)
    for key, value in _serialize_values(kind, validated.model_dump()).items():
        setattr(item, key, value)
    record_event(session, item.workspace_id, f"{kind[:-1]}.updated", kind[:-1], item.id)
    session.commit()
    session.refresh(item)
    return _as_dict(item)

