from __future__ import annotations

from pathspec import PathSpec
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.events import record_event
from app.models import SourceFile, TrackedItem, TrackingSpec
from app.utils import utc_now


def matches(pattern: str, relative_path: str) -> bool:
    spec = PathSpec.from_lines("gitwildmatch", [pattern])
    return spec.match_file(relative_path)


def sync_tracked_items(session: Session, tracking_spec: TrackingSpec) -> list[TrackedItem]:
    query = select(SourceFile).where(SourceFile.status == "active")
    if tracking_spec.source_folder_id:
        query = query.where(SourceFile.source_folder_id == tracking_spec.source_folder_id)
    files = session.scalars(query).all()
    existing = {
        item.source_file_id: item
        for item in session.scalars(
            select(TrackedItem).where(TrackedItem.tracking_spec_id == tracking_spec.id)
        ).all()
    }
    now = utc_now()
    synced: list[TrackedItem] = []
    matched_ids: set[str] = set()
    for source_file in files:
        if not matches(tracking_spec.source_pattern, source_file.relative_path):
            continue
        matched_ids.add(source_file.id)
        item = existing.get(source_file.id)
        if item is None:
            item = TrackedItem(
                tracking_spec_id=tracking_spec.id,
                source_file_id=source_file.id,
                current_hash=source_file.hash,
                last_seen_at=now,
            )
            session.add(item)
        else:
            item.current_hash = source_file.hash
            item.last_seen_at = now
            item.status = "clean"
        synced.append(item)
    for source_file_id, item in existing.items():
        if source_file_id not in matched_ids:
            item.status = "untracked"
    record_event(
        session,
        tracking_spec.workspace_id,
        "tracking_spec.synced",
        "tracking_spec",
        tracking_spec.id,
        {"matched": len(synced)},
    )
    return synced
