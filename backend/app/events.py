from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import EventLog
from app.utils import json_dump


def record_event(
    session: Session,
    workspace_id: str,
    event_type: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
    payload: dict[str, Any] | None = None,
) -> None:
    session.add(
        EventLog(
            workspace_id=workspace_id,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=json_dump(payload) if payload is not None else None,
        )
    )

