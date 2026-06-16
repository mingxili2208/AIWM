from __future__ import annotations

from sqlalchemy import ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.utils import new_id, utc_now


class TimestampMixin:
    created_at: Mapped[str] = mapped_column(String, default=utc_now)
    updated_at: Mapped[str] = mapped_column(String, default=utc_now, onupdate=utc_now)


class Workspace(Base, TimestampMixin):
    __tablename__ = "workspaces"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String, nullable=False)
    root_path: Mapped[str] = mapped_column(Text, nullable=False)
    db_path: Mapped[str] = mapped_column(Text, nullable=False)


class SourceFolder(Base, TimestampMixin):
    __tablename__ = "source_folders"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    path: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[str] = mapped_column(String, default="read_only_index")
    status: Mapped[str] = mapped_column(String, default="active")
    linked_project_id: Mapped[str | None] = mapped_column(String)
    last_scanned_at: Mapped[str | None] = mapped_column(String)
    file_count: Mapped[int] = mapped_column(Integer, default=0)

    __table_args__ = (UniqueConstraint("workspace_id", "path"),)


class SourceFile(Base, TimestampMixin):
    __tablename__ = "source_files"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    source_folder_id: Mapped[str] = mapped_column(ForeignKey("source_folders.id"), nullable=False)
    path: Mapped[str] = mapped_column(Text, nullable=False)
    relative_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_type: Mapped[str | None] = mapped_column(String)
    size: Mapped[int | None] = mapped_column(Integer)
    modified_at: Mapped[str | None] = mapped_column(String)
    hash: Mapped[str | None] = mapped_column(String)
    indexed: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String, default="active")
    linked_object_type: Mapped[str | None] = mapped_column(String)
    linked_object_id: Mapped[str | None] = mapped_column(String)

    __table_args__ = (UniqueConstraint("source_folder_id", "relative_path"),)


class TrackingSpec(Base, TimestampMixin):
    __tablename__ = "tracking_specs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    source_folder_id: Mapped[str | None] = mapped_column(ForeignKey("source_folders.id"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    source_pattern: Mapped[str] = mapped_column(String, nullable=False)
    track_type: Mapped[str] = mapped_column(String, nullable=False)
    linked_object_type: Mapped[str | None] = mapped_column(String)
    linked_object_id: Mapped[str | None] = mapped_column(String)
    monitor_goal: Mapped[str | None] = mapped_column(Text)
    analysis_rules: Mapped[str | None] = mapped_column(Text)
    review_required: Mapped[int] = mapped_column(Integer, default=1)
    created_by: Mapped[str] = mapped_column(String, default="user")
    status: Mapped[str] = mapped_column(String, default="active")


class TrackedItem(Base, TimestampMixin):
    __tablename__ = "tracked_items"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    tracking_spec_id: Mapped[str] = mapped_column(ForeignKey("tracking_specs.id"), nullable=False)
    source_file_id: Mapped[str] = mapped_column(ForeignKey("source_files.id"), nullable=False)
    current_hash: Mapped[str | None] = mapped_column(String)
    previous_hash: Mapped[str | None] = mapped_column(String)
    last_seen_at: Mapped[str | None] = mapped_column(String)
    last_changed_at: Mapped[str | None] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="clean")
    semantic_status: Mapped[str] = mapped_column(String, default="unknown")

    __table_args__ = (UniqueConstraint("tracking_spec_id", "source_file_id"),)


class SourceChange(Base, TimestampMixin):
    __tablename__ = "source_changes"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    source_file_id: Mapped[str] = mapped_column(ForeignKey("source_files.id"), nullable=False)
    change_type: Mapped[str] = mapped_column(String, nullable=False)
    old_hash: Mapped[str | None] = mapped_column(String)
    new_hash: Mapped[str | None] = mapped_column(String)
    detected_at: Mapped[str] = mapped_column(String, default=utc_now)
    analysis_status: Mapped[str] = mapped_column(String, default="pending")
    summary: Mapped[str | None] = mapped_column(Text)


class ReviewItem(Base, TimestampMixin):
    __tablename__ = "review_items"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    source_type: Mapped[str] = mapped_column(String, nullable=False)
    source_id: Mapped[str] = mapped_column(String, nullable=False)
    tracking_spec_id: Mapped[str | None] = mapped_column(ForeignKey("tracking_specs.id"))
    suggestion_type: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    proposed_payload: Mapped[str] = mapped_column(Text, nullable=False)
    source_hash: Mapped[str | None] = mapped_column(String)
    ai_output: Mapped[str | None] = mapped_column(Text)
    ai_model: Mapped[str | None] = mapped_column(String)
    risk_level: Mapped[str] = mapped_column(String, default="low")
    target_object_type: Mapped[str | None] = mapped_column(String)
    target_object_id: Mapped[str | None] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="pending")
    human_comment: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        UniqueConstraint("source_id", "tracking_spec_id", "suggestion_type"),
        Index("ix_review_status", "status"),
    )


class Project(Base, TimestampMixin):
    __tablename__ = "projects"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    type: Mapped[str] = mapped_column(String, default="uncertain")
    phd_relevance: Mapped[str] = mapped_column(String, default="uncertain")
    current_goal: Mapped[str | None] = mapped_column(Text)
    current_status: Mapped[str | None] = mapped_column(String)
    blockers: Mapped[str | None] = mapped_column(Text)
    key_files: Mapped[str | None] = mapped_column(Text)
    key_decisions: Mapped[str | None] = mapped_column(Text)
    latest_checkpoint_id: Mapped[str | None] = mapped_column(String)
    next_action: Mapped[str | None] = mapped_column(Text)


class Experiment(Base, TimestampMixin):
    __tablename__ = "experiments"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    project_id: Mapped[str | None] = mapped_column(ForeignKey("projects.id"))
    title: Mapped[str] = mapped_column(String, nullable=False)
    hypothesis: Mapped[str | None] = mapped_column(Text)
    dataset: Mapped[str | None] = mapped_column(String)
    dataset_version: Mapped[str | None] = mapped_column(String)
    code_repo: Mapped[str | None] = mapped_column(Text)
    code_commit: Mapped[str | None] = mapped_column(String)
    config_path: Mapped[str | None] = mapped_column(Text)
    command: Mapped[str | None] = mapped_column(Text)
    metrics: Mapped[str | None] = mapped_column(Text)
    result_path: Mapped[str | None] = mapped_column(Text)
    result_summary: Mapped[str | None] = mapped_column(Text)
    result_type: Mapped[str] = mapped_column(String, default="unknown")
    reproducible: Mapped[str] = mapped_column(String, default="unknown")
    artifacts: Mapped[str | None] = mapped_column(Text)
    next_action: Mapped[str | None] = mapped_column(Text)


class Task(Base, TimestampMixin):
    __tablename__ = "tasks"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    type: Mapped[str] = mapped_column(String, default="project")
    status: Mapped[str] = mapped_column(String, default="todo")
    priority: Mapped[str] = mapped_column(String, default="medium")
    linked_object_type: Mapped[str | None] = mapped_column(String)
    linked_object_id: Mapped[str | None] = mapped_column(String)
    source: Mapped[str | None] = mapped_column(Text)
    due_date: Mapped[str | None] = mapped_column(String)
    notes: Mapped[str | None] = mapped_column(Text)


class Checkpoint(Base, TimestampMixin):
    __tablename__ = "checkpoints"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    scope_type: Mapped[str] = mapped_column(String, nullable=False)
    scope_id: Mapped[str | None] = mapped_column(String)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    done: Mapped[str | None] = mapped_column(Text)
    current_state: Mapped[str | None] = mapped_column(Text)
    next_step: Mapped[str | None] = mapped_column(Text)
    risks: Mapped[str | None] = mapped_column(Text)
    open_questions: Mapped[str | None] = mapped_column(Text)


class EventLog(Base):
    __tablename__ = "event_logs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    entity_type: Mapped[str | None] = mapped_column(String)
    entity_id: Mapped[str | None] = mapped_column(String)
    payload: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(String, default=utc_now)

