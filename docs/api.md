# API 参考

更新日期：2026-06-15

Base URL：`http://localhost:8765`

交互式 OpenAPI 文档：`GET /docs`

## 通用行为

- 请求和响应使用 JSON。
- 未激活 Workspace 时，大部分业务接口返回 `404 No active workspace`。
- 校验失败返回 `422`。
- 资源不存在返回 `404`。
- 重复创建或状态冲突返回 `409`。
- AI 未启用时返回 `503`，detail code 为 `ai_disabled`。

## Health

| Method | Path | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 返回 `{"status":"ok"}` |

## Workspace

| Method | Path | 说明 |
| --- | --- | --- |
| POST | `/api/workspaces` | 在已有 root 目录中创建并激活 Workspace |
| POST | `/api/workspaces/open` | 打开并激活已有 Workspace |
| GET | `/api/workspaces/current` | 返回当前 Workspace |
| GET | `/api/workspaces/{workspace_id}/status` | 返回基础激活状态 |

创建请求：

```json
{
  "name": "Research workspace",
  "root_path": "/home/user/research"
}
```

打开请求只需要 `root_path`。创建时 root 必须存在，且不能已经包含
`.phd-workspace/workspace.db`。

## Source Folder

| Method | Path | 说明 |
| --- | --- | --- |
| POST | `/api/source-folders` | 添加只读 Source Folder |
| GET | `/api/source-folders` | 列出所有 Source Folder |
| GET | `/api/source-folders/{id}` | 获取详情 |
| POST | `/api/source-folders/{id}/scan` | 手动扫描 |
| GET | `/api/source-folders/{id}/files` | 获取文件索引 |

添加请求：

```json
{
  "name": "SafeBenchHK",
  "path": "/home/user/projects/SafeBenchHK",
  "linked_project_id": null
}
```

Scan 响应：

```json
{
  "baseline": false,
  "scanned": 128,
  "added": 2,
  "modified": 1,
  "deleted": 0,
  "review_items_created": 2
}
```

首次扫描的 `baseline` 为 `true`，added、modified、deleted 均为 0。

## Tracking

| Method | Path | 说明 |
| --- | --- | --- |
| POST | `/api/tracking-specs` | 创建 TrackingSpec |
| GET | `/api/tracking-specs` | 列表 |
| GET | `/api/tracking-specs/{id}` | 详情 |
| PUT | `/api/tracking-specs/{id}` | 更新 |
| DELETE | `/api/tracking-specs/{id}` | 软删除，实际设置为 inactive |
| POST | `/api/tracking-specs/test` | 对已索引文件测试 pattern |
| POST | `/api/tracking-specs/{id}/sync` | 同步 TrackedItem 基线 |
| GET | `/api/tracked-items` | 列出 TrackedItem |

创建示例：

```json
{
  "name": "Experiment results",
  "source_folder_id": "source-folder-id",
  "source_pattern": "results/**/*.csv",
  "track_type": "experiment_result",
  "linked_object_type": "project",
  "linked_object_id": "project-id",
  "monitor_goal": "Detect new results",
  "analysis_rules": null,
  "review_required": true,
  "status": "active"
}
```

Pattern test：

```json
{
  "source_folder_id": "source-folder-id",
  "source_pattern": "results/**/*.csv"
}
```

## Source Change

| Method | Path | 说明 |
| --- | --- | --- |
| GET | `/api/source-changes` | 按检测时间倒序列出变化 |
| GET | `/api/source-changes/{id}` | 获取变化详情 |
| POST | `/api/source-changes/{id}/generate-suggestion` | 幂等补生成匹配的 ReviewItem |

SourceChange 类型为 `added`、`modified`、`deleted`。

## Review

| Method | Path | 说明 |
| --- | --- | --- |
| GET | `/api/review-items?status=pending` | 按状态筛选 ReviewItem |
| GET | `/api/review-items/{id}` | 获取详情 |
| GET | `/api/review-items/{id}/context` | 获取 source path、change 和 hash 上下文 |
| POST | `/api/review-items/{id}/accept` | 使用原 payload 或传入覆盖 payload 接受 |
| POST | `/api/review-items/{id}/edit-accept` | 要求 edited payload 后接受 |
| POST | `/api/review-items/{id}/reject` | 拒绝 |
| POST | `/api/review-items/{id}/conflict` | 手动标记冲突 |
| POST | `/api/review-items/{id}/analyze-ai` | 当前固定返回 AI disabled |

Accept 请求：

```json
{
  "proposed_payload": {
    "title": "Baseline result",
    "result_path": "/path/to/results/baseline.csv"
  },
  "comment": "Reviewed locally"
}
```

Accept 响应同时包含 `review_item` 和 `target_object`。通用变化通知的
`target_object` 为 `null`。

如果磁盘文件已在建议产生后变化，接口会将 ReviewItem 标记为 conflict 并返回
`409 Review source is stale`。

## Workspace Objects

对象路由中的 `{kind}` 只允许 `projects`、`experiments`、`tasks`、
`checkpoints`。

| Method | Path | 说明 |
| --- | --- | --- |
| GET | `/api/{kind}` | 列表 |
| POST | `/api/{kind}` | 创建 |
| GET | `/api/{kind}/{id}` | 详情 |
| PUT | `/api/{kind}/{id}` | 全量校验后更新 |

当前没有对象删除接口。

## Dashboard

| Method | Path | 说明 |
| --- | --- | --- |
| GET | `/api/dashboard/summary` | 返回 Dashboard 聚合 |

```json
{
  "active_projects": 1,
  "pending_reviews": 2,
  "recent_changes": 4,
  "open_tasks": 3,
  "latest_checkpoints": []
}
```

`recent_changes` 当前统计最近 7 天的 SourceChange。

## 尚未提供的接口

- Source Folder update/archive/delete
- EventLog query
- Workspace settings 与 ignore 配置
- Import Center
- 文件内容摘要
- TrackingSpec AI proposal
- AI provider settings

