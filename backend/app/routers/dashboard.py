from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Checkpoint, Project, ReviewItem, SourceChange, Task
from app.schemas import DashboardSummary

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def summary(session: Session = Depends(get_session)):
    since = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    active_projects = session.scalar(
        select(func.count(Project.id)).where(
            (Project.current_status == "active") | (Project.current_status.is_(None))
        )
    ) or 0
    pending_reviews = session.scalar(
        select(func.count(ReviewItem.id)).where(ReviewItem.status == "pending")
    ) or 0
    recent_changes = session.scalar(
        select(func.count(SourceChange.id)).where(SourceChange.detected_at >= since)
    ) or 0
    open_tasks = session.scalar(
        select(func.count(Task.id)).where(Task.status.in_(["todo", "in_progress", "open"]))
    ) or 0
    checkpoints = session.scalars(
        select(Checkpoint).order_by(Checkpoint.created_at.desc()).limit(5)
    ).all()
    return DashboardSummary(
        active_projects=active_projects,
        pending_reviews=pending_reviews,
        recent_changes=recent_changes,
        open_tasks=open_tasks,
        latest_checkpoints=[
            {
                "id": item.id,
                "scope_type": item.scope_type,
                "scope_id": item.scope_id,
                "summary": item.summary,
                "created_at": item.created_at,
            }
            for item in checkpoints
        ],
    )

