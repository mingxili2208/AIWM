from __future__ import annotations

import threading
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException
from pathspec import PathSpec
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import DEFAULT_IGNORES, HARD_IGNORES
from app.events import record_event
from app.models import (
    SourceChange,
    SourceFile,
    SourceFolder,
    TrackedItem,
    TrackingSpec,
)
from app.schemas import ScanResult
from app.services.suggestion_service import create_review_items
from app.services.tracking_service import matches
from app.utils import sha256_file, utc_now

_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def _lock_for(source_folder_id: str) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(source_folder_id, threading.Lock())


def _active_specs(session: Session, folder: SourceFolder) -> list[TrackingSpec]:
    return list(
        session.scalars(
            select(TrackingSpec).where(
                TrackingSpec.workspace_id == folder.workspace_id,
                TrackingSpec.status == "active",
                (TrackingSpec.source_folder_id == folder.id)
                | (TrackingSpec.source_folder_id.is_(None)),
            )
        ).all()
    )


def _iter_files(root: Path, tracking_specs: list[TrackingSpec]):
    normal_ignore = PathSpec.from_lines("gitwildmatch", DEFAULT_IGNORES)
    hard_ignore = PathSpec.from_lines("gitwildmatch", HARD_IGNORES)
    for path in root.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if hard_ignore.match_file(relative):
            continue
        ignored = normal_ignore.match_file(relative)
        overridden = any(matches(spec.source_pattern, relative) for spec in tracking_specs)
        if ignored and not overridden:
            continue
        yield path, relative


def scan_source_folder(session: Session, folder: SourceFolder) -> ScanResult:
    lock = _lock_for(folder.id)
    if not lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Source folder scan already in progress")
    try:
        return _scan(session, folder)
    finally:
        lock.release()


def _scan(session: Session, folder: SourceFolder) -> ScanResult:
    root = Path(folder.path)
    if not root.exists() or not root.is_dir():
        raise HTTPException(status_code=400, detail="Source folder is unavailable")

    baseline = folder.last_scanned_at is None
    specs = _active_specs(session, folder)
    existing = {
        source_file.relative_path: source_file
        for source_file in session.scalars(
            select(SourceFile).where(SourceFile.source_folder_id == folder.id)
        ).all()
    }
    seen: set[str] = set()
    added = modified = deleted = review_count = 0
    now = utc_now()

    for path, relative in _iter_files(root, specs):
        seen.add(relative)
        stat = path.stat()
        new_hash = sha256_file(path)
        modified_at = datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat()
        source_file = existing.get(relative)
        change_type: str | None = None
        old_hash: str | None = None

        if source_file is None:
            source_file = SourceFile(
                source_folder_id=folder.id,
                path=str(path),
                relative_path=relative,
                file_type=path.suffix.lower().lstrip(".") or None,
                size=stat.st_size,
                modified_at=modified_at,
                hash=new_hash,
                status="active",
            )
            session.add(source_file)
            session.flush()
            if not baseline:
                added += 1
                change_type = "added"
        else:
            old_hash = source_file.hash
            if not baseline and source_file.status == "deleted":
                added += 1
                change_type = "added"
            elif not baseline and source_file.hash != new_hash:
                modified += 1
                change_type = "modified"
            source_file.path = str(path)
            source_file.size = stat.st_size
            source_file.modified_at = modified_at
            source_file.hash = new_hash
            source_file.status = "active"
            source_file.indexed = 1

        if change_type:
            change = SourceChange(
                workspace_id=folder.workspace_id,
                source_file_id=source_file.id,
                change_type=change_type,
                old_hash=old_hash,
                new_hash=new_hash,
                detected_at=now,
                summary=f"{change_type}: {relative}",
            )
            session.add(change)
            session.flush()
            matched_specs = [spec for spec in specs if matches(spec.source_pattern, relative)]
            review_count += create_review_items(session, change, source_file, matched_specs)
            _update_tracked_items(session, source_file, matched_specs, old_hash, now)

    if not baseline:
        for relative, source_file in existing.items():
            if relative in seen or source_file.status == "deleted":
                continue
            old_hash = source_file.hash
            source_file.status = "deleted"
            source_file.indexed = 0
            deleted += 1
            change = SourceChange(
                workspace_id=folder.workspace_id,
                source_file_id=source_file.id,
                change_type="deleted",
                old_hash=old_hash,
                new_hash=None,
                detected_at=now,
                summary=f"deleted: {relative}",
            )
            session.add(change)
            session.flush()
            matched_specs = [spec for spec in specs if matches(spec.source_pattern, relative)]
            review_count += create_review_items(session, change, source_file, matched_specs)

    folder.last_scanned_at = now
    folder.file_count = len(seen)
    record_event(
        session,
        folder.workspace_id,
        "source_folder.scanned",
        "source_folder",
        folder.id,
        {
            "baseline": baseline,
            "scanned": len(seen),
            "added": added,
            "modified": modified,
            "deleted": deleted,
            "review_items_created": review_count,
        },
    )
    session.commit()
    return ScanResult(
        baseline=baseline,
        scanned=len(seen),
        added=added,
        modified=modified,
        deleted=deleted,
        review_items_created=review_count,
    )


def _update_tracked_items(
    session: Session,
    source_file: SourceFile,
    specs: list[TrackingSpec],
    old_hash: str | None,
    now: str,
) -> None:
    for spec in specs:
        item = session.scalar(
            select(TrackedItem).where(
                TrackedItem.tracking_spec_id == spec.id,
                TrackedItem.source_file_id == source_file.id,
            )
        )
        if item is None:
            item = TrackedItem(
                tracking_spec_id=spec.id,
                source_file_id=source_file.id,
                previous_hash=old_hash,
                current_hash=source_file.hash,
                last_seen_at=now,
                last_changed_at=now,
                status="changed",
            )
            session.add(item)
        else:
            item.previous_hash = item.current_hash
            item.current_hash = source_file.hash
            item.last_seen_at = now
            item.last_changed_at = now
            item.status = "changed"
