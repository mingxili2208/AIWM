# P0 AI Workspace Monitor MVP 设计文档

> 本文档是产品设计基线，不代表所有条目均已实现。当前代码状态、接口差异和
> 后续任务请查看 [`docs/progress.md`](docs/progress.md)，实现架构请查看
> [`docs/design.md`](docs/design.md)。

## 0. 文档目的

本文档用于指导 Codex 实现 P0 阶段的 AI Workspace Monitor MVP。

P0 不是自动科研系统，也不是完整 Agent 执行平台，而是一个本地优先、索引托管、AI 辅助、人工审阅确认的工作区状态监视器。

核心目标：

```text
外部工具负责生产；
P0 负责观察、解释、索引和确认状态。
```

P0 的第一版应完成：

```text
Source → Index → Tracking → SourceChange → Review → Workspace State → Dashboard
```

AI 可以接入，但所有 AI 输出必须进入 Review Queue，不能直接修改 confirmed workspace state。

---

## 1. 产品定位

### 1.1 P0 是什么

P0 是一个 AI-assisted workspace monitor，用于追踪科研、工程和长期项目中产生的本地文件变化，并将变化转化为可审阅的高层状态建议。

它负责：

- 导入本地项目目录；
- 扫描和索引文件；
- 通过 TrackingSpec 定义哪些文件值得追踪；
- 监听或扫描文件变化；
- 生成 SourceChange；
- 基于规则或 AI 生成 ProgressSuggestion；
- 将所有建议放入 Review Queue；
- 用户确认后更新 Project / Experiment / Task / Checkpoint；
- 在 Dashboard 展示当前状态。

### 1.2 P0 不是什么

P0 阶段不做：

- 自动科研；
- 自动跑实验；
- 自动改代码；
- 自动 git commit；
- 多 Agent 执行平台；
- 完整 RAG；
- PDF 深度解析；
- AST impact analysis；
- 自动判断任务完成；
- 自动把 AI 输出写入长期事实状态。

### 1.3 核心设计原则

```text
Source 是事实来源；
Index 是管理视图；
Monitor 是状态界面；
Agent / AI 是解释工人；
Review 是事实闸门；
Human 是最终确认者。
```

---

## 2. P0 MVP 范围

### 2.1 必须实现

1. Workspace 初始化；
2. Source Folder 管理；
3. 文件全量扫描；
4. 文件 hash / mtime / size 记录；
5. ignore 规则；
6. TrackingSpec CRUD；
7. TrackedItem 生成；
8. SourceChange 生成；
9. ReviewItem 生成；
10. Accept / Edit / Reject / Conflict 审阅流程；
11. Project / Experiment / Task / Checkpoint 基础 CRUD；
12. Dashboard v0；
13. 规则驱动的 ProgressSuggestion；
14. 可选 AI Analyzer 接口；
15. Import Center v0。

### 2.2 暂缓实现

1. ResearchQuestion 复杂模型；
2. Paper Claim Evidence Graph；
3. 向量数据库；
4. embedding / semantic search；
5. PDF parsing；
6. AST semantic diff；
7. 多 Agent runtime；
8. 自动执行实验；
9. 外部云同步；
10. 自适应规则学习。

---

## 3. 推荐技术栈

### 3.1 MVP 技术栈

为了让 Codex 更容易实现，第一版建议采用：

```text
Backend: Python + FastAPI + SQLite + SQLAlchemy
Frontend: React + Vite + TypeScript
File scan: pathlib + hashlib + pathspec
Optional watch: watchdog
AI provider: OpenAI-compatible API adapter
Packaging: local web app first; Tauri later
```

第一版不强行做桌面封装。先做本地启动：

```bash
backend: uvicorn app.main:app --reload --port 8765
frontend: npm run dev
```

后续再封装为 Tauri 桌面应用。

### 3.2 项目目录结构

```text
p0-workspace-monitor/
├── README.md
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── services/
│   │   │   ├── workspace_service.py
│   │   │   ├── source_scanner.py
│   │   │   ├── tracking_service.py
│   │   │   ├── change_service.py
│   │   │   ├── review_service.py
│   │   │   ├── object_service.py
│   │   │   ├── suggestion_service.py
│   │   │   ├── ai_service.py
│   │   │   └── import_service.py
│   │   ├── routers/
│   │   │   ├── workspace.py
│   │   │   ├── sources.py
│   │   │   ├── tracking.py
│   │   │   ├── changes.py
│   │   │   ├── review.py
│   │   │   ├── objects.py
│   │   │   ├── dashboard.py
│   │   │   └── ai.py
│   │   └── utils/
│   │       ├── hashing.py
│   │       ├── ignore.py
│   │       ├── filetypes.py
│   │       └── time.py
│   ├── requirements.txt
│   └── tests/
│
├── frontend/
│   ├── package.json
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── api/client.ts
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Workspace.tsx
│   │   │   ├── Review.tsx
│   │   │   ├── Tracking.tsx
│   │   │   ├── Objects.tsx
│   │   │   ├── Import.tsx
│   │   │   └── Settings.tsx
│   │   ├── components/
│   │   │   ├── SourceTree.tsx
│   │   │   ├── IndexTree.tsx
│   │   │   ├── ReviewItemCard.tsx
│   │   │   ├── DashboardCard.tsx
│   │   │   ├── ObjectEditor.tsx
│   │   │   └── TrackingSpecEditor.tsx
│   │   └── types.ts
│   └── tests/
│
└── docs/
    ├── design.md
    ├── api.md
    └── schema.md
```

---

## 4. Workspace 本地目录结构

用户创建 workspace 后，在指定 root 下生成：

```text
.phd-workspace/
├── workspace.db
├── config.yaml
├── markdown/
│   ├── projects/
│   ├── experiments/
│   ├── tasks/
│   ├── checkpoints/
│   └── reviews/
├── analysis/
├── imports/
├── exports/
└── logs/
```

P0 MVP 阶段：

```text
SQLite = 主结构化状态源
Markdown = 可读导出 / 分析草稿 / 审计材料
Source folders = 用户真实项目目录，默认只读
```

不要在 MVP 阶段做 Markdown 与 SQLite 双主写入。

---

## 5. 核心数据模型

### 5.1 Workspace

```sql
CREATE TABLE workspaces (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  root_path TEXT NOT NULL,
  db_path TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

### 5.2 SourceFolder

```sql
CREATE TABLE source_folders (
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  name TEXT NOT NULL,
  path TEXT NOT NULL,
  mode TEXT NOT NULL DEFAULT 'read_only_index',
  status TEXT NOT NULL DEFAULT 'active',
  linked_project_id TEXT,
  last_scanned_at TEXT,
  file_count INTEGER DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

### 5.3 SourceFile

```sql
CREATE TABLE source_files (
  id TEXT PRIMARY KEY,
  source_folder_id TEXT NOT NULL,
  path TEXT NOT NULL,
  relative_path TEXT NOT NULL,
  file_type TEXT,
  size INTEGER,
  modified_at TEXT,
  hash TEXT,
  indexed INTEGER DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'active',
  linked_object_type TEXT,
  linked_object_id TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE(source_folder_id, relative_path)
);
```

### 5.4 TrackingSpec

```sql
CREATE TABLE tracking_specs (
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  source_folder_id TEXT,
  name TEXT NOT NULL,
  source_pattern TEXT NOT NULL,
  track_type TEXT NOT NULL,
  linked_object_type TEXT,
  linked_object_id TEXT,
  monitor_goal TEXT,
  analysis_rules TEXT,
  review_required INTEGER DEFAULT 1,
  created_by TEXT NOT NULL DEFAULT 'user',
  status TEXT NOT NULL DEFAULT 'active',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

### 5.5 TrackedItem

```sql
CREATE TABLE tracked_items (
  id TEXT PRIMARY KEY,
  tracking_spec_id TEXT NOT NULL,
  source_file_id TEXT NOT NULL,
  current_hash TEXT,
  previous_hash TEXT,
  last_seen_at TEXT,
  last_changed_at TEXT,
  status TEXT NOT NULL DEFAULT 'clean',
  semantic_status TEXT NOT NULL DEFAULT 'unknown',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE(tracking_spec_id, source_file_id)
);
```

### 5.6 SourceChange

```sql
CREATE TABLE source_changes (
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  source_file_id TEXT NOT NULL,
  tracked_item_id TEXT,
  change_type TEXT NOT NULL,
  old_hash TEXT,
  new_hash TEXT,
  detected_at TEXT NOT NULL,
  analysis_status TEXT NOT NULL DEFAULT 'pending',
  summary TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

### 5.7 ReviewItem

```sql
CREATE TABLE review_items (
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  source_type TEXT NOT NULL,
  source_id TEXT NOT NULL,
  suggestion_type TEXT NOT NULL,
  title TEXT NOT NULL,
  proposed_payload TEXT NOT NULL,
  ai_output TEXT,
  ai_model TEXT,
  risk_level TEXT NOT NULL DEFAULT 'low',
  target_object_type TEXT,
  target_object_id TEXT,
  status TEXT NOT NULL DEFAULT 'pending',
  human_comment TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

### 5.8 Project

```sql
CREATE TABLE projects (
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  title TEXT NOT NULL,
  type TEXT DEFAULT 'uncertain',
  phd_relevance TEXT DEFAULT 'uncertain',
  current_goal TEXT,
  current_status TEXT,
  blockers TEXT,
  key_files TEXT,
  key_decisions TEXT,
  latest_checkpoint_id TEXT,
  next_action TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

### 5.9 Experiment

```sql
CREATE TABLE experiments (
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  project_id TEXT,
  title TEXT NOT NULL,
  hypothesis TEXT,
  dataset TEXT,
  dataset_version TEXT,
  code_repo TEXT,
  code_commit TEXT,
  config_path TEXT,
  command TEXT,
  metrics TEXT,
  result_path TEXT,
  result_summary TEXT,
  result_type TEXT DEFAULT 'unknown',
  reproducible TEXT DEFAULT 'unknown',
  artifacts TEXT,
  next_action TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

### 5.10 Task

```sql
CREATE TABLE tasks (
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  title TEXT NOT NULL,
  type TEXT DEFAULT 'project',
  status TEXT DEFAULT 'todo',
  priority TEXT DEFAULT 'medium',
  linked_object_type TEXT,
  linked_object_id TEXT,
  source TEXT,
  due_date TEXT,
  notes TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

### 5.11 Checkpoint

```sql
CREATE TABLE checkpoints (
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  scope_type TEXT NOT NULL,
  scope_id TEXT,
  summary TEXT NOT NULL,
  done TEXT,
  current_state TEXT,
  next_step TEXT,
  risks TEXT,
  open_questions TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
```

### 5.12 EventLog

```sql
CREATE TABLE event_logs (
  id TEXT PRIMARY KEY,
  workspace_id TEXT NOT NULL,
  event_type TEXT NOT NULL,
  entity_type TEXT,
  entity_id TEXT,
  payload TEXT,
  created_at TEXT NOT NULL
);
```

---

## 6. 后端服务设计

### 6.1 WorkspaceService

职责：

- 创建 workspace；
- 初始化 `.phd-workspace/`；
- 初始化 SQLite；
- 读取 / 写入 config；
- 返回当前 workspace 状态。

核心函数：

```python
def create_workspace(name: str, root_path: str) -> Workspace

def load_workspace(root_path: str) -> Workspace

def get_workspace_status(workspace_id: str) -> dict
```

### 6.2 SourceScanner

职责：

- 扫描 source folder；
- 应用 ignore 规则；
- 计算文件 hash；
- 判断 added / modified / deleted；
- 写入 source_files 和 source_changes。

核心函数：

```python
def scan_source_folder(source_folder_id: str) -> ScanResult

def compute_file_hash(path: str) -> str

def detect_changes(source_folder_id: str, scanned_files: list[ScannedFile]) -> list[SourceChange]
```

默认 ignore：

```text
.git/
node_modules/
__pycache__/
.venv/
venv/
build/
dist/
.cache/
*.pyc
*.aux
*.log
*.out
*.toc
*.synctex.gz
*.tmp
```

注意：`.log` 是否忽略需要可配置，因为实验日志有时需要追踪。默认忽略 LaTeX build log，但允许用户通过 TrackingSpec 追踪指定 logs 目录。

### 6.3 TrackingService

职责：

- TrackingSpec CRUD；
- 根据 glob pattern 匹配 SourceFile；
- 创建 TrackedItem；
- 当 SourceFile 变化时找到关联 TrackingSpec。

核心函数：

```python
def create_tracking_spec(data: TrackingSpecCreate) -> TrackingSpec

def match_tracking_specs(source_file: SourceFile) -> list[TrackingSpec]

def sync_tracked_items(tracking_spec_id: str) -> list[TrackedItem]
```

### 6.4 SuggestionService

职责：

- 根据 SourceChange 和 TrackingSpec 生成 ReviewItem；
- 第一版采用规则，不依赖 AI；
- 后续可调用 AIService 生成增强解释。

规则示例：

```python
if track_type == 'experiment_result' and change_type == 'added':
    suggestion_type = 'experiment_result_update'
    title = '检测到新的实验结果文件'

if track_type == 'experiment_config' and change_type in ['added', 'modified']:
    suggestion_type = 'reproducibility_update'
    title = '检测到实验配置变化'

if track_type == 'meeting_note' and change_type == 'added':
    suggestion_type = 'task_checkpoint_candidate'
    title = '检测到新的会议记录，可能需要提取任务或 checkpoint'
```

### 6.5 ReviewService

职责：

- ReviewItem CRUD；
- Accept / Edit / Reject / Conflict；
- Accept 后写入对应 workspace object；
- 保留 event log。

核心函数：

```python
def accept_review_item(review_item_id: str, edited_payload: dict | None = None) -> object

def reject_review_item(review_item_id: str, comment: str | None = None) -> ReviewItem

def mark_conflict(review_item_id: str, comment: str) -> ReviewItem
```

Accept 规则：

```text
ReviewItem.suggestion_type = experiment_result_update
→ 创建或更新 Experiment

ReviewItem.suggestion_type = task_candidate
→ 创建 Task

ReviewItem.suggestion_type = checkpoint_candidate
→ 创建 Checkpoint

ReviewItem.suggestion_type = tracking_spec_proposal
→ 创建 TrackingSpec
```

### 6.6 ObjectService

职责：

- Project / Experiment / Task / Checkpoint CRUD；
- 对象详情查询；
- 对象与 source file / review item 关联。

### 6.7 AIService

职责：

- OpenAI-compatible API adapter；
- 根据 source 文件内容、diff、TrackingSpec 生成 analysis draft；
- 只写入 ReviewItem.ai_output 或 AnalysisDocument；
- 不直接修改 Project / Experiment / Task / Checkpoint。

接口：

```python
def analyze_review_item(review_item_id: str) -> ReviewItem

def summarize_file(source_file_id: str) -> str

def propose_tracking_specs(source_folder_id: str) -> list[dict]
```

AI 红线：

```text
AI 不修改 source folder；
AI 不直接写 confirmed state；
AI 不自动判定任务完成；
AI 输出必须进入 Review Queue；
AI 输出必须保留 source_file_id / source_hash。
```

### 6.8 ImportService

职责：

- 导入历史目录；
- 创建 SourceFolder；
- 全量扫描；
- 生成基础 project analysis draft；
- 生成 TrackingSpec proposals；
- 统一进入 Review Queue。

P0 的 Import 不复制源目录，只做 read_only_index。

---

## 7. API 设计

### 7.1 Workspace

```http
POST /api/workspaces
GET  /api/workspaces/current
GET  /api/workspaces/{workspace_id}/status
```

### 7.2 Source Folder

```http
POST /api/source-folders
GET  /api/source-folders
GET  /api/source-folders/{id}
POST /api/source-folders/{id}/scan
GET  /api/source-folders/{id}/files
```

### 7.3 Tracking

```http
POST /api/tracking-specs
GET  /api/tracking-specs
GET  /api/tracking-specs/{id}
PUT  /api/tracking-specs/{id}
DELETE /api/tracking-specs/{id}
POST /api/tracking-specs/{id}/sync
GET  /api/tracked-items
```

### 7.4 Changes

```http
GET /api/source-changes
GET /api/source-changes/{id}
POST /api/source-changes/{id}/generate-suggestion
```

### 7.5 Review

```http
GET  /api/review-items?status=pending
GET  /api/review-items/{id}
POST /api/review-items/{id}/accept
POST /api/review-items/{id}/edit-accept
POST /api/review-items/{id}/reject
POST /api/review-items/{id}/conflict
POST /api/review-items/{id}/analyze-ai
```

### 7.6 Objects

```http
GET  /api/projects
POST /api/projects
GET  /api/projects/{id}
PUT  /api/projects/{id}

GET  /api/experiments
POST /api/experiments
GET  /api/experiments/{id}
PUT  /api/experiments/{id}

GET  /api/tasks
POST /api/tasks
GET  /api/tasks/{id}
PUT  /api/tasks/{id}

GET  /api/checkpoints
POST /api/checkpoints
GET  /api/checkpoints/{id}
PUT  /api/checkpoints/{id}
```

### 7.7 Dashboard

```http
GET /api/dashboard/summary
```

返回：

```json
{
  "active_projects": 3,
  "pending_reviews": 5,
  "recent_changes": 12,
  "open_tasks": 8,
  "latest_checkpoints": []
}
```

---

## 8. 前端页面设计

### 8.1 Dashboard

显示 5 张卡片：

1. Active Projects；
2. Recent Source Changes；
3. Pending Review；
4. Open Tasks；
5. Latest Checkpoints。

点击卡片跳转对应页面。

### 8.2 Workspace

布局：

```text
左侧：Source Tree
中间：Index / Object List
右侧：Detail Panel
```

Source Tree 显示真实文件。
Index Tree 显示 P0 管理对象。

### 8.3 Review

功能：

- pending / accepted / rejected / conflict tabs；
- review item detail；
- source file link；
- proposed payload preview；
- AI output preview；
- Accept / Edit / Reject / Conflict；
- Ask AI。

### 8.4 Tracking

功能：

- TrackingSpec list；
- TrackingSpec editor；
- glob pattern test；
- sync tracked items；
- linked object selector。

### 8.5 Objects

Tabs：

- Projects；
- Experiments；
- Tasks；
- Checkpoints。

每个对象支持基础 CRUD。

### 8.6 Import

流程：

```text
输入本地 path
↓
创建 SourceFolder
↓
扫描
↓
显示扫描摘要
↓
生成 TrackingSpec proposals
↓
进入 Review Queue
```

### 8.7 Settings

设置项：

- workspace root；
- ignore rules；
- AI provider；
- API key；
- default model；
- review strictness。

---

## 9. AI 接入设计

### 9.1 AI Provider 配置

支持 OpenAI-compatible API：

```yaml
ai:
  enabled: true
  provider: openai_compatible
  base_url: https://api.openai.com/v1
  api_key_env: OPENAI_API_KEY
  model: gpt-4.1-mini
```

### 9.2 AI 使用场景

P0 MVP 只做 4 个 AI 功能：

1. Analyze ReviewItem；
2. Summarize SourceFile；
3. Propose TrackingSpec；
4. Extract Tasks from Markdown note。

### 9.3 AI Prompt 输入约束

AI 分析时只能输入有限上下文：

```text
- SourceChange metadata
- TrackingSpec
- source file excerpt, not full huge file
- linked object summary
- previous checkpoint summary
```

### 9.4 AI 输出格式

所有 AI 输出必须是 JSON：

```json
{
  "summary": "...",
  "suggested_action": "create_experiment_update",
  "confidence": 0.62,
  "risk_level": "medium",
  "evidence": [
    {
      "source_file_id": "...",
      "source_hash": "...",
      "reason": "..."
    }
  ],
  "proposed_payload": {}
}
```

AI 输出进入 ReviewItem.ai_output，不直接更新正式对象。

---

## 10. MVP 实现顺序

### Phase 0：项目骨架

Codex 任务：

1. 创建 backend FastAPI 项目；
2. 创建 frontend Vite React 项目；
3. 实现 SQLite 连接；
4. 实现基础 health check；
5. 实现 README 启动说明。

验收：

```text
backend 可以启动；
frontend 可以启动；
前端可以调用 /api/health。
```

### Phase 1：Workspace 与数据库

Codex 任务：

1. 实现 models.py；
2. 实现数据库初始化；
3. 实现 create_workspace；
4. 自动创建 .phd-workspace；
5. 自动创建 workspace.db。

验收：

```text
用户输入 root_path 后，系统生成 .phd-workspace/workspace.db。
```

### Phase 2：Source Scanner

Codex 任务：

1. 实现 source folder CRUD；
2. 实现文件扫描；
3. 实现 hash 计算；
4. 实现 ignore 规则；
5. 实现 source_files 写入；
6. 实现 added / modified / deleted 检测。

验收：

```text
导入一个 repo 后，可以看到文件列表和扫描摘要。
修改文件后再次 scan，可以生成 SourceChange。
```

### Phase 3：TrackingSpec

Codex 任务：

1. 实现 TrackingSpec CRUD；
2. 实现 glob pattern 匹配；
3. 实现 sync tracked items；
4. 在 UI 中创建 TrackingSpec。

验收：

```text
创建 results/**/*.csv TrackingSpec 后，匹配的 CSV 文件成为 TrackedItem。
```

### Phase 4：Review Queue

Codex 任务：

1. SourceChange 自动生成 ReviewItem；
2. 实现 Review 页面；
3. 实现 Accept / Edit / Reject / Conflict；
4. 实现 event log。

验收：

```text
新增 results/baseline.csv 后，Review 页面出现待审阅项。
用户 Accept 后，状态变成 accepted。
```

### Phase 5：Workspace Objects

Codex 任务：

1. 实现 Project CRUD；
2. 实现 Experiment CRUD；
3. 实现 Task CRUD；
4. 实现 Checkpoint CRUD；
5. Review Accept 后创建对应对象。

验收：

```text
用户可以把 ReviewItem 接受为 Experiment / Task / Checkpoint。
```

### Phase 6：Dashboard

Codex 任务：

1. 实现 dashboard summary API；
2. 实现 Dashboard 页面；
3. 显示 active projects、pending reviews、recent changes、open tasks、latest checkpoints。

验收：

```text
Dashboard 能反映 Review、Task、Project、Checkpoint 的变化。
```

### Phase 7：AI Analyzer

Codex 任务：

1. 实现 AI provider config；
2. 实现 OpenAI-compatible client；
3. 实现 analyze_review_item；
4. 将 AI 输出写入 ReviewItem.ai_output；
5. 前端增加 Ask AI 按钮。

验收：

```text
点击 Ask AI 后，ReviewItem 获得 AI 分析草稿，但不自动更新正式状态。
```

### Phase 8：Import Center

Codex 任务：

1. 实现 Import 页面；
2. 输入 path 创建 SourceFolder；
3. 自动 scan；
4. 生成基础 TrackingSpec proposals；
5. proposals 进入 Review Queue。

验收：

```text
导入一个项目目录后，系统生成扫描摘要和若干 TrackingSpec 建议。
```

---

## 11. 推荐 Demo 场景

使用 SafeBenchHK 或任意实验 repo。

### 11.1 创建 SourceFolder

```text
~/projects/SafeBenchHK
```

### 11.2 创建 TrackingSpec

```yaml
name: SafeBenchHK experiment results
source_pattern: results/**/*.csv
track_type: experiment_result
linked_object_type: project
linked_object_id: safebenchhk
monitor_goal: detect_new_results_and_missing_summary
review_required: true
status: active
```

### 11.3 测试流程

```text
1. 导入 SafeBenchHK；
2. 扫描 source files；
3. 创建 TrackingSpec；
4. 新增 results/baseline.csv；
5. 再次 scan；
6. 生成 SourceChange；
7. 生成 ReviewItem；
8. 点击 Ask AI；
9. 用户 Accept；
10. 创建 Experiment；
11. Dashboard 更新。
```

---

## 12. 编码约束

### 12.1 后端约束

- 所有路径必须使用 pathlib；
- 不允许扫描系统根目录 `/`；
- 默认 source folder 只读；
- hash 使用 SHA256；
- 大于 10MB 的文件默认不读取内容，只记录 metadata；
- 所有 JSON payload 存储前需要 validate；
- 所有 API 返回 Pydantic schema；
- 所有状态变更写 event_logs。

### 12.2 前端约束

- 页面保持简单；
- 优先功能闭环，不追求 UI 美化；
- 每个对象列表支持搜索和状态筛选；
- ReviewItem 必须清楚显示 source、suggestion、status；
- Accept 前允许编辑 proposed_payload。

### 12.3 AI 约束

- AI 默认关闭；
- 没有 API key 时系统仍可正常使用；
- AI 失败不能影响核心流程；
- AI 输出必须进入 Review Queue；
- AI 输出必须可追溯 source_file_id 和 source_hash。

---

## 13. 测试要求

### 13.1 后端测试

至少覆盖：

1. workspace 初始化；
2. source folder scan；
3. ignore rule；
4. file hash 变化检测；
5. TrackingSpec pattern matching；
6. SourceChange 生成；
7. ReviewItem accept / reject；
8. Project / Experiment / Task / Checkpoint CRUD；
9. dashboard summary；
10. AI disabled fallback。

### 13.2 前端测试

至少覆盖：

1. Dashboard 渲染；
2. ReviewItem 操作；
3. TrackingSpec 创建；
4. SourceFolder 扫描按钮；
5. Object CRUD。

---

## 14. MVP 完成标准

P0 MVP 完成后，应能回答：

```text
1. 当前有哪些 source folders 被追踪？
2. 哪些文件最近发生变化？
3. 哪些变化还没有审阅？
4. 哪些 TrackingSpec 正在生效？
5. 哪些 Project 是 active？
6. 哪些 Task 是 open？
7. 最新 Checkpoint 是什么？
8. 哪些实验结果文件新增但还没有 summary？
9. 哪些 AI 建议还没有被用户确认？
```

最小产品闭环：

```text
导入目录
↓
扫描文件
↓
创建 TrackingSpec
↓
检测文件变化
↓
生成 ReviewItem
↓
用户确认
↓
更新 Workspace Object
↓
Dashboard 刷新
```

---

## 15. Codex 首轮实现提示词

可以把下面这段直接交给 Codex：

```text
请基于本文档实现 P0 AI Workspace Monitor MVP。

优先完成 backend：
1. FastAPI 项目骨架；
2. SQLite + SQLAlchemy models；
3. workspace 初始化；
4. source folder scan；
5. source_files / source_changes 写入；
6. TrackingSpec CRUD 与 pattern matching；
7. ReviewItem 创建与 Accept / Reject；
8. Project / Experiment / Task / Checkpoint CRUD；
9. dashboard summary API。

然后完成 frontend：
1. Vite + React + TypeScript 项目；
2. Dashboard 页面；
3. Source folder scan 页面；
4. TrackingSpec 页面；
5. Review Queue 页面；
6. Objects 页面。

注意：
- AI 功能先保留接口和 mock；
- source folder 默认只读；
- AI 输出不能直接修改 confirmed state；
- 所有建议必须进入 Review Queue；
- 保持代码清晰、模块化、可测试。
```
