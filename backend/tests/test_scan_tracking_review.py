import pytest
from fastapi import HTTPException

from app.routers import changes, objects, reviews, sources, tracking
from app.schemas import PatternTestRequest, ReviewAccept, ReviewAction, TrackingSpecCreate
from app.services.scanner_service import _lock_for
from conftest import add_source


def create_spec(session, folder_id: str, pattern: str, track_type: str):
    return tracking.create(
        TrackingSpecCreate(
            name=f"{track_type} spec",
            source_folder_id=folder_id,
            source_pattern=pattern,
            track_type=track_type,
        ),
        session,
    )


def pending_reviews(session):
    return reviews.list_all("pending", session)


def test_baseline_change_review_accept_integration(workspace_env, session):
    _, _, source_root = workspace_env
    results = source_root / "results"
    results.mkdir()
    (results / "existing.csv").write_text("score\n1\n", encoding="utf-8")
    folder = add_source(session, source_root)

    baseline = sources.scan(folder.id, session)
    assert baseline.model_dump() == {
        "baseline": True,
        "scanned": 1,
        "added": 0,
        "modified": 0,
        "deleted": 0,
        "review_items_created": 0,
    }

    spec = create_spec(session, folder.id, "results/**/*.csv", "experiment_result")
    synced = tracking.sync(spec.id, session)
    assert len(synced) == 1

    new_result = results / "baseline.csv"
    new_result.write_text("score\n0.91\n", encoding="utf-8")
    scan = sources.scan(folder.id, session)
    assert scan.added == 1
    assert scan.review_items_created == 1

    review = pending_reviews(session)[0]
    assert review.suggestion_type == "experiment_result_update"
    accepted = reviews.accept(review.id, ReviewAccept(), session)
    assert accepted.target_object["result_path"] == str(new_result)
    assert len(objects.list_objects("experiments", session)) == 1


def test_ignore_can_be_overridden_by_tracking_spec(workspace_env, session):
    _, _, source_root = workspace_env
    logs = source_root / "logs"
    logs.mkdir()
    folder = add_source(session, source_root)
    assert sources.scan(folder.id, session).scanned == 0

    create_spec(session, folder.id, "logs/**/*.log", "other")
    (logs / "run.log").write_text("complete", encoding="utf-8")
    second = sources.scan(folder.id, session)
    assert second.added == 1
    assert second.review_items_created == 1


def test_multiple_specs_create_one_change_and_multiple_reviews(workspace_env, session):
    _, _, source_root = workspace_env
    results = source_root / "results"
    results.mkdir()
    folder = add_source(session, source_root)
    sources.scan(folder.id, session)
    create_spec(session, folder.id, "results/**/*.csv", "experiment_result")
    create_spec(session, folder.id, "**/*.csv", "other")

    (results / "new.csv").write_text("x\n1\n", encoding="utf-8")
    result = sources.scan(folder.id, session)
    assert result.review_items_created == 2
    assert len(changes.list_all(session)) == 1
    assert len(pending_reviews(session)) == 2


def test_stale_source_marks_review_conflict(workspace_env, session):
    _, _, source_root = workspace_env
    folder = add_source(session, source_root)
    sources.scan(folder.id, session)
    create_spec(session, folder.id, "*.md", "meeting_note")
    note = source_root / "meeting.md"
    note.write_text("first", encoding="utf-8")
    sources.scan(folder.id, session)
    review = pending_reviews(session)[0]

    note.write_text("changed after suggestion", encoding="utf-8")
    with pytest.raises(HTTPException) as exc:
        reviews.accept(review.id, ReviewAccept(), session)
    assert exc.value.status_code == 409
    assert reviews.get_one(review.id, session).status == "conflict"


def test_delete_is_review_only_and_ai_disabled(workspace_env, session):
    _, _, source_root = workspace_env
    file_path = source_root / "data.txt"
    file_path.write_text("data", encoding="utf-8")
    folder = add_source(session, source_root)
    sources.scan(folder.id, session)
    create_spec(session, folder.id, "*.txt", "experiment_result")
    file_path.unlink()

    result = sources.scan(folder.id, session)
    assert result.deleted == 1
    review = pending_reviews(session)[0]
    assert review.suggestion_type == "source_change_notice"
    accepted = reviews.accept(review.id, ReviewAccept(), session)
    assert accepted.target_object is None
    assert objects.list_objects("experiments", session) == []

    with pytest.raises(HTTPException) as exc:
        reviews.analyze_ai(review.id, session)
    assert exc.value.status_code == 503
    assert exc.value.detail["code"] == "ai_disabled"


def test_meeting_note_creates_checkpoint_and_reject_flow(workspace_env, session):
    _, _, source_root = workspace_env
    folder = add_source(session, source_root)
    sources.scan(folder.id, session)
    create_spec(session, folder.id, "notes/*.md", "meeting_note")
    notes = source_root / "notes"
    notes.mkdir()
    (notes / "weekly.md").write_text("# Weekly", encoding="utf-8")
    sources.scan(folder.id, session)
    review = pending_reviews(session)[0]
    accepted = reviews.edit_accept(
        review.id,
        ReviewAccept(
            proposed_payload={
                "scope_type": "workspace",
                "summary": "Weekly meeting reviewed",
                "next_step": "Run baseline",
            }
        ),
        session,
    )
    assert accepted.target_object["summary"] == "Weekly meeting reviewed"

    (notes / "later.md").write_text("# Later", encoding="utf-8")
    sources.scan(folder.id, session)
    second = pending_reviews(session)[0]
    rejected = reviews.reject(second.id, ReviewAction(comment="Not actionable"), session)
    assert rejected.status == "rejected"


def test_pattern_test_and_scan_lock_conflict(workspace_env, session):
    _, _, source_root = workspace_env
    result_dir = source_root / "results"
    result_dir.mkdir()
    (result_dir / "a.csv").write_text("a", encoding="utf-8")
    folder = add_source(session, source_root)
    sources.scan(folder.id, session)

    result = tracking.test_pattern(
        PatternTestRequest(
            source_folder_id=folder.id,
            source_pattern="results/**/*.csv",
        ),
        session,
    )
    assert result.matches == ["results/a.csv"]

    lock = _lock_for(folder.id)
    lock.acquire()
    try:
        with pytest.raises(HTTPException) as exc:
            sources.scan(folder.id, session)
        assert exc.value.status_code == 409
    finally:
        lock.release()
