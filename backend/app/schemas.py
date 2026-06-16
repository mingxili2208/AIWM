from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    root_path: str


class WorkspaceOpen(BaseModel):
    root_path: str


class WorkspaceRead(ORMModel):
    id: str
    name: str
    root_path: str
    db_path: str
    created_at: str
    updated_at: str


class SourceFolderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    path: str
    linked_project_id: str | None = None


class SourceFolderRead(ORMModel):
    id: str
    workspace_id: str
    name: str
    path: str
    mode: str
    status: str
    linked_project_id: str | None
    last_scanned_at: str | None
    file_count: int
    created_at: str
    updated_at: str


class SourceFileRead(ORMModel):
    id: str
    source_folder_id: str
    path: str
    relative_path: str
    file_type: str | None
    size: int | None
    modified_at: str | None
    hash: str | None
    status: str
    updated_at: str


class ScanResult(BaseModel):
    baseline: bool
    scanned: int
    added: int
    modified: int
    deleted: int
    review_items_created: int


class TrackingSpecBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    source_folder_id: str | None = None
    source_pattern: str = Field(min_length=1)
    track_type: str = Field(min_length=1)
    linked_object_type: str | None = None
    linked_object_id: str | None = None
    monitor_goal: str | None = None
    analysis_rules: dict[str, Any] | None = None
    review_required: bool = True
    status: Literal["active", "inactive"] = "active"


class TrackingSpecCreate(TrackingSpecBase):
    pass


class TrackingSpecUpdate(BaseModel):
    name: str | None = None
    source_folder_id: str | None = None
    source_pattern: str | None = None
    track_type: str | None = None
    linked_object_type: str | None = None
    linked_object_id: str | None = None
    monitor_goal: str | None = None
    analysis_rules: dict[str, Any] | None = None
    review_required: bool | None = None
    status: Literal["active", "inactive"] | None = None


class TrackingSpecRead(ORMModel):
    id: str
    workspace_id: str
    source_folder_id: str | None
    name: str
    source_pattern: str
    track_type: str
    linked_object_type: str | None
    linked_object_id: str | None
    monitor_goal: str | None
    analysis_rules: str | None
    review_required: int
    created_by: str
    status: str
    created_at: str
    updated_at: str


class PatternTestRequest(BaseModel):
    source_folder_id: str
    source_pattern: str = Field(min_length=1)


class PatternTestResult(BaseModel):
    matches: list[str]
    count: int


class TrackedItemRead(ORMModel):
    id: str
    tracking_spec_id: str
    source_file_id: str
    current_hash: str | None
    previous_hash: str | None
    status: str
    updated_at: str


class SourceChangeRead(ORMModel):
    id: str
    workspace_id: str
    source_file_id: str
    change_type: str
    old_hash: str | None
    new_hash: str | None
    detected_at: str
    analysis_status: str
    summary: str | None


class ReviewAction(BaseModel):
    comment: str | None = None


class ReviewAccept(BaseModel):
    proposed_payload: dict[str, Any] | None = None
    comment: str | None = None


class ReviewItemRead(ORMModel):
    id: str
    workspace_id: str
    source_type: str
    source_id: str
    tracking_spec_id: str | None
    suggestion_type: str
    title: str
    proposed_payload: str
    source_hash: str | None
    ai_output: str | None
    risk_level: str
    target_object_type: str | None
    target_object_id: str | None
    status: str
    human_comment: str | None
    created_at: str
    updated_at: str


class ReviewAcceptResult(BaseModel):
    review_item: ReviewItemRead
    target_object: dict[str, Any] | None


class ProjectData(BaseModel):
    title: str = Field(min_length=1)
    type: str = "uncertain"
    phd_relevance: str = "uncertain"
    current_goal: str | None = None
    current_status: str | None = "active"
    blockers: str | None = None
    key_files: list[str] | None = None
    key_decisions: list[str] | None = None
    latest_checkpoint_id: str | None = None
    next_action: str | None = None


class ExperimentData(BaseModel):
    title: str = Field(min_length=1)
    project_id: str | None = None
    hypothesis: str | None = None
    dataset: str | None = None
    dataset_version: str | None = None
    code_repo: str | None = None
    code_commit: str | None = None
    config_path: str | None = None
    command: str | None = None
    metrics: dict[str, Any] | None = None
    result_path: str | None = None
    result_summary: str | None = None
    result_type: str = "unknown"
    reproducible: str = "unknown"
    artifacts: list[str] | None = None
    next_action: str | None = None


class TaskData(BaseModel):
    title: str = Field(min_length=1)
    type: str = "project"
    status: str = "todo"
    priority: str = "medium"
    linked_object_type: str | None = None
    linked_object_id: str | None = None
    source: str | None = None
    due_date: str | None = None
    notes: str | None = None


class CheckpointData(BaseModel):
    scope_type: str = "workspace"
    scope_id: str | None = None
    summary: str = Field(min_length=1)
    done: str | None = None
    current_state: str | None = None
    next_step: str | None = None
    risks: str | None = None
    open_questions: str | None = None


class ObjectRead(ORMModel):
    id: str
    workspace_id: str
    created_at: str
    updated_at: str


class DashboardSummary(BaseModel):
    active_projects: int
    pending_reviews: int
    recent_changes: int
    open_tasks: int
    latest_checkpoints: list[dict[str, Any]]

