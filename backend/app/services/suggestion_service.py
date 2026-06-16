from __future__ import annotations

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ReviewItem, SourceChange, SourceFile, TrackingSpec
from app.utils import json_dump


RULES = {
    "experiment_result": (
        "experiment_result_update",
        "New experiment result detected",
    ),
    "experiment_config": (
        "experiment_config_update",
        "Experiment configuration changed",
    ),
    "meeting_note": (
        "checkpoint_candidate",
        "Meeting note may contain a new checkpoint",
    ),
}


def _payload(
    tracking_spec: TrackingSpec,
    source_file: SourceFile,
    change: SourceChange,
    suggestion_type: str,
) -> dict:
    file_name = Path(source_file.relative_path).name
    stem = Path(source_file.relative_path).stem.replace("_", " ").replace("-", " ")
    if suggestion_type == "experiment_result_update":
        return {
            "title": stem or file_name,
            "project_id": (
                tracking_spec.linked_object_id
                if tracking_spec.linked_object_type == "project"
                else None
            ),
            "result_path": source_file.path,
            "result_summary": f"Detected {change.change_type} result file: {source_file.relative_path}",
            "artifacts": [source_file.path],
        }
    if suggestion_type == "experiment_config_update":
        return {
            "title": stem or file_name,
            "project_id": (
                tracking_spec.linked_object_id
                if tracking_spec.linked_object_type == "project"
                else None
            ),
            "config_path": source_file.path,
            "reproducible": "unknown",
        }
    if suggestion_type == "checkpoint_candidate":
        return {
            "scope_type": tracking_spec.linked_object_type or "workspace",
            "scope_id": tracking_spec.linked_object_id,
            "summary": f"Review meeting note: {source_file.relative_path}",
            "current_state": f"Detected {change.change_type} source file.",
        }
    return {
        "source_file_id": source_file.id,
        "relative_path": source_file.relative_path,
        "change_type": change.change_type,
    }


def create_review_items(
    session: Session,
    change: SourceChange,
    source_file: SourceFile,
    tracking_specs: list[TrackingSpec],
) -> int:
    created = 0
    for tracking_spec in tracking_specs:
        if change.change_type == "deleted":
            suggestion_type, title = "source_change_notice", "Tracked source file deleted"
        else:
            suggestion_type, title = RULES.get(
                tracking_spec.track_type,
                ("source_change_notice", "Tracked source file changed"),
            )
        existing = session.scalar(
            select(ReviewItem).where(
                ReviewItem.source_id == change.id,
                ReviewItem.tracking_spec_id == tracking_spec.id,
                ReviewItem.suggestion_type == suggestion_type,
            )
        )
        if existing is not None:
            continue
        item = ReviewItem(
            workspace_id=change.workspace_id,
            source_type="source_change",
            source_id=change.id,
            tracking_spec_id=tracking_spec.id,
            suggestion_type=suggestion_type,
            title=title,
            proposed_payload=json_dump(
                _payload(tracking_spec, source_file, change, suggestion_type)
            ),
            source_hash=change.new_hash,
            risk_level="medium" if suggestion_type != "source_change_notice" else "low",
            target_object_type=tracking_spec.linked_object_type,
            target_object_id=tracking_spec.linked_object_id,
        )
        session.add(item)
        session.flush()
        created += 1
    return created
