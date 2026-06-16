# 数据模型

更新日期：2026-06-15

数据库位于每个 Workspace 的 `.phd-workspace/workspace.db`，由 Alembic 管理。
当前 migration revision 为 `0001_initial`。

所有主键均为 UUID 字符串，时间字段为 UTC ISO 8601 字符串。

## 关系概览

```text
Workspace
├── SourceFolder
│   └── SourceFile
│       ├── SourceChange
│       └── TrackedItem ── TrackingSpec
├── ReviewItem ── SourceChange / TrackingSpec
├── Project
│   └── Experiment
├── Task
├── Checkpoint
└── EventLog
```

## 核心索引表

### workspaces

记录 Workspace 名称、root path 和数据库路径。当前每个数据库只使用一条记录。

### source_folders

| 关键字段 | 说明 |
| --- | --- |
| `workspace_id` | 所属 Workspace |
| `path` | 已 resolve 的绝对路径；Workspace 内唯一 |
| `mode` | 当前固定为 `read_only_index` |
| `status` | 当前默认 `active` |
| `linked_project_id` | 可选的默认 Project |
| `last_scanned_at` | null 表示尚未建立扫描基线 |
| `file_count` | 最近扫描发现的活动文件数 |

### source_files

| 关键字段 | 说明 |
| --- | --- |
| `relative_path` | 相对 Source Folder 的 POSIX path |
| `size` / `modified_at` | 文件 metadata |
| `hash` | SHA256 |
| `indexed` | 活动文件为 1，软删除文件为 0 |
| `status` | `active` 或 `deleted` |

唯一约束：`source_folder_id + relative_path`。

## Tracking 与变化

### tracking_specs

| 关键字段 | 说明 |
| --- | --- |
| `source_pattern` | gitwildmatch pattern |
| `track_type` | 规则类型 |
| `linked_object_type/id` | 可选目标对象关联 |
| `analysis_rules` | JSON 文本，当前规则引擎尚未读取 |
| `review_required` | SQLite integer boolean |
| `status` | `active` 或 `inactive` |

### tracked_items

表示 TrackingSpec 与 SourceFile 的匹配关系。

状态包括：

- `clean`：基线同步或当前无未反映变化。
- `changed`：扫描检测到匹配文件变化。
- `untracked`：规则更新后不再匹配。

唯一约束：`tracking_spec_id + source_file_id`。

### source_changes

每次真实文件变化只生成一条 SourceChange。

| 字段 | 说明 |
| --- | --- |
| `change_type` | `added`、`modified`、`deleted` |
| `old_hash` / `new_hash` | 变更前后 hash |
| `analysis_status` | `pending` 或 Review 接受后的 `reviewed` |
| `summary` | 当前为规则生成的简短路径摘要 |

## Review

### review_items

| 字段 | 说明 |
| --- | --- |
| `source_type` | 当前为 `source_change` |
| `source_id` | SourceChange id |
| `tracking_spec_id` | 产生建议的 TrackingSpec |
| `suggestion_type` | 建议类别 |
| `proposed_payload` | JSON 文本 |
| `source_hash` | 建议生成时的证据 hash |
| `ai_output` | 预留 JSON 文本，目前未写入 |
| `risk_level` | `low`、`medium` 等展示级别 |
| `target_object_type/id` | Accept 后写入的 confirmed object |
| `status` | `pending`、`accepted`、`rejected`、`conflict` |
| `human_comment` | 人工审阅备注 |

幂等唯一约束：
`source_id + tracking_spec_id + suggestion_type`。

## Confirmed Objects

### projects

保存项目目标、状态、阻塞、关键文件、决策和下一步。
`key_files`、`key_decisions` 以 JSON 文本保存。

### experiments

保存实验假设、数据版本、代码版本、配置、命令、指标、结果与可复现状态。
`metrics`、`artifacts` 以 JSON 文本保存。

### tasks

保存任务状态、优先级、关联对象、来源、截止日期和备注。

### checkpoints

保存指定 scope 的阶段摘要、已完成内容、当前状态、下一步、风险和开放问题。

## 审计

### event_logs

主要状态变化会写 EventLog：

- Workspace create/open
- Source Folder create/scan
- TrackingSpec create/update/archive/sync
- Review accept/reject/conflict
- Workspace Object create/update

`payload` 为 JSON 文本。当前没有外键关联到具体 entity，也没有查询 API。

## JSON 存储说明

当前 SQLite 中的结构化扩展字段使用 Text 存储 JSON，而不是 SQLite 原生 JSON
column。写入路径通过 Pydantic 或内部 serializer 校验，但部分读取 API仍直接返回
JSON 字符串。后续若统一 wire format，需要通过新 migration 和 response schema
兼容旧 Workspace。

