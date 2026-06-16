export type Workspace = {
  id: string;
  name: string;
  root_path: string;
  db_path: string;
};

export type SourceFolder = {
  id: string;
  name: string;
  path: string;
  status: string;
  last_scanned_at: string | null;
  file_count: number;
};

export type SourceFile = {
  id: string;
  relative_path: string;
  file_type: string | null;
  size: number | null;
  hash: string | null;
  status: string;
  updated_at: string;
};

export type TrackingSpec = {
  id: string;
  name: string;
  source_folder_id: string | null;
  source_pattern: string;
  track_type: string;
  linked_object_type: string | null;
  linked_object_id: string | null;
  monitor_goal: string | null;
  review_required: number;
  status: string;
};

export type ReviewItem = {
  id: string;
  title: string;
  suggestion_type: string;
  proposed_payload: string;
  source_hash: string | null;
  risk_level: string;
  status: string;
  human_comment: string | null;
  created_at: string;
};

export type DashboardSummary = {
  active_projects: number;
  pending_reviews: number;
  recent_changes: number;
  open_tasks: number;
  latest_checkpoints: Array<{
    id: string;
    summary: string;
    scope_type: string;
    created_at: string;
  }>;
};

export type WorkspaceObject = Record<string, string | number | null>;

export type ScanResult = {
  baseline: boolean;
  scanned: number;
  added: number;
  modified: number;
  deleted: number;
  review_items_created: number;
};

export type ReviewContext = {
  change_type: string | null;
  detected_at: string | null;
  source_path: string | null;
  relative_path: string | null;
  indexed_hash: string | null;
  suggestion_hash: string | null;
  source_status: string | null;
};
