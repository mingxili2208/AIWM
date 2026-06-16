from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import ReviewItem, SourceChange, SourceFile
from app.schemas import ReviewAccept, ReviewAcceptResult, ReviewAction, ReviewItemRead
from app.services.review_service import accept_review, set_review_status

router = APIRouter(prefix="/api/review-items", tags=["reviews"])


def _item(session: Session, item_id: str) -> ReviewItem:
    item = session.get(ReviewItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Review item not found")
    return item


@router.get("", response_model=list[ReviewItemRead])
def list_all(
    status: str | None = Query(default=None),
    session: Session = Depends(get_session),
):
    query = select(ReviewItem).order_by(ReviewItem.created_at.desc())
    if status:
        query = query.where(ReviewItem.status == status)
    return session.scalars(query).all()


@router.get("/{item_id}", response_model=ReviewItemRead)
def get_one(item_id: str, session: Session = Depends(get_session)):
    return _item(session, item_id)


@router.get("/{item_id}/context")
def context(item_id: str, session: Session = Depends(get_session)):
    item = _item(session, item_id)
    change = session.get(SourceChange, item.source_id)
    source_file = session.get(SourceFile, change.source_file_id) if change else None
    return {
        "review_item_id": item.id,
        "change_type": change.change_type if change else None,
        "detected_at": change.detected_at if change else None,
        "source_file_id": source_file.id if source_file else None,
        "source_path": source_file.path if source_file else None,
        "relative_path": source_file.relative_path if source_file else None,
        "indexed_hash": source_file.hash if source_file else None,
        "suggestion_hash": item.source_hash,
        "source_status": source_file.status if source_file else None,
    }


@router.post("/{item_id}/accept", response_model=ReviewAcceptResult)
def accept(
    item_id: str,
    payload: ReviewAccept,
    session: Session = Depends(get_session),
):
    item, target = accept_review(
        session, _item(session, item_id), payload.proposed_payload, payload.comment
    )
    return ReviewAcceptResult(review_item=item, target_object=target)


@router.post("/{item_id}/edit-accept", response_model=ReviewAcceptResult)
def edit_accept(
    item_id: str,
    payload: ReviewAccept,
    session: Session = Depends(get_session),
):
    if payload.proposed_payload is None:
        raise HTTPException(status_code=422, detail="Edited payload is required")
    item, target = accept_review(
        session, _item(session, item_id), payload.proposed_payload, payload.comment
    )
    return ReviewAcceptResult(review_item=item, target_object=target)


@router.post("/{item_id}/reject", response_model=ReviewItemRead)
def reject(
    item_id: str,
    payload: ReviewAction,
    session: Session = Depends(get_session),
):
    return set_review_status(session, _item(session, item_id), "rejected", payload.comment)


@router.post("/{item_id}/conflict", response_model=ReviewItemRead)
def conflict(
    item_id: str,
    payload: ReviewAction,
    session: Session = Depends(get_session),
):
    return set_review_status(session, _item(session, item_id), "conflict", payload.comment)


@router.post("/{item_id}/analyze-ai")
def analyze_ai(item_id: str, session: Session = Depends(get_session)):
    _item(session, item_id)
    raise HTTPException(
        status_code=503,
        detail={"code": "ai_disabled", "message": "AI analysis is disabled"},
    )
