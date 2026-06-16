# 当前实现设计

更新日期：2026-06-15

## 1. 系统定位

P0 当前实现是单 Workspace、本地优先、手动扫描、人工确认的工作区监视器。

```text
Source Folder（只读事实）
→ SourceFile 索引
→ TrackingSpec 匹配
→ SourceChange
→ ReviewItem
→ Human Review
→ Project / Experiment / Task / Checkpoint
→ Dashboard
```

系统不会运行实验、修改 Source Folder、自动提交代码，也不会让 AI 直接写入
confirmed state。

## 2. 运行架构

### Backend

- FastAPI 提供 `/api` 接口。
- 当前激活 Workspace 的路径保存在平台用户配置目录。
- 每个 Workspace 使用自己的 `.phd-workspace/workspace.db`。
- SQLAlchemy 根据当前 Workspace 动态建立 SQLite engine。
- Alembic 在创建或打开 Workspace 时升级数据库。
- SQLite 连接启用 foreign keys 和 WAL。

### Frontend

- React Router 提供 Dashboard、Workspace、Tracking、Review 和 Objects 页面。
- TanStack Query 管理 API server state 和 mutation 后的缓存刷新。
- Vite 开发服务器将 `/api` 代理到后端 `8765` 端口。

### Workspace 文件

创建 Workspace 时会初始化：

```text
.phd-workspace/
├── workspace.db
├── config.yaml
├── markdown/{projects,experiments,tasks,checkpoints,reviews}/
├── analysis/
├── imports/
├── exports/
└── logs/
```

目前只有 `workspace.db` 被作为运行时状态源。其余目录是后续导出、分析和审计
能力的预留结构。

## 3. 扫描行为

### 路径边界

- Workspace 和 Source Folder 必须是已存在的目录。
- 禁止将文件系统根目录 `/` 作为 Workspace 或 Source Folder。
- 使用 `Path.resolve()` 规范化路径。
- 不跟随符号链接。
- Source Folder 仅被读取，不会被写入或删除。

### 首次扫描

首次扫描建立 SourceFile 基线：

- 记录 path、relative path、size、mtime 和 SHA256。
- 不生成 SourceChange。
- 不填充 Review Queue。

后续扫描检测 `added`、`modified`、`deleted`。删除记录采用软删除：
SourceFile 保留，`status=deleted` 且 `indexed=0`。

### Ignore

硬排除项为 `.git/` 和 `.phd-workspace/`，TrackingSpec 不能覆盖。

普通 ignore 当前来自代码常量，包括 `node_modules/`、虚拟环境、构建目录、
缓存和常见临时文件。显式 TrackingSpec 可以覆盖普通 ignore，例如
`logs/**/*.log`。

注意：创建时写出的 `config.yaml` 尚未被扫描器读取，用户暂时不能配置 ignore。

### 并发

每个 Source Folder 使用进程内互斥锁。相同 Source Folder 已在扫描时，新的扫描
请求返回 `409`。该锁不支持多进程或多实例协调。

## 4. Tracking 与建议

TrackingSpec 使用 `pathspec` 的 gitwildmatch 语义匹配 POSIX relative path。

`sync` 的作用是将已有匹配文件写入 TrackedItem 基线，不生成历史 SourceChange。
如果规则改变，原有但不再匹配的 TrackedItem 会标记为 `untracked`。

当前规则映射：

| track_type | suggestion_type | Accept 行为 |
| --- | --- | --- |
| `experiment_result` | `experiment_result_update` | 创建或更新 Experiment |
| `experiment_config` | `experiment_config_update` | 创建或更新 Experiment |
| `meeting_note` | `checkpoint_candidate` | 创建 Checkpoint |
| 其他 | `source_change_notice` | 仅确认已阅 |

删除事件始终生成 `source_change_notice`，不会删除 confirmed object。

同一个 SourceChange 可以命中多个 TrackingSpec，因此可生成多个 ReviewItem。
唯一约束为 `source_id + tracking_spec_id + suggestion_type`。

## 5. Review 状态机

```text
pending → accepted
pending → rejected
pending → conflict
```

Accept 时会：

1. 读取 ReviewItem 对应的 SourceChange 和 SourceFile。
2. 重新读取磁盘文件并计算 SHA256。
3. 比较磁盘 hash、SourceFile hash 与 suggestion hash。
4. 校验 edited payload。
5. 创建或更新目标对象。
6. 更新 ReviewItem 和 SourceChange。
7. 在同一数据库事务中写 EventLog。

如果来源已经变化或删除状态不一致，ReviewItem 会变为 `conflict` 并返回 `409`。

AI analyze 端点目前固定返回结构化 `503 ai_disabled`，不会影响规则驱动流程。

## 6. Confirmed Objects

当前支持 Project、Experiment、Task、Checkpoint 的创建、列表、详情和更新。
首轮没有物理删除接口。

对象 API 使用动态 `/{kind}` 路由，其中 `kind` 只允许：

- `projects`
- `experiments`
- `tasks`
- `checkpoints`

Frontend 提供简化创建表单和 JSON 编辑器。完整类型化编辑、搜索和状态筛选尚未
实现。

## 7. 已知技术限制

- 单 Workspace 激活模型，不支持多 Workspace 列表和切换界面。
- 仅手动扫描，没有定时任务或 watchdog。
- `config.yaml` 只生成不读取。
- EventLog 没有查询 API 或审计页面。
- JSON 数据在部分接口中仍以字符串返回。
- 进程内扫描锁不适用于多 worker 部署。
- 当前后端测试未经过真实 HTTP socket。
- 尚未完成浏览器视觉、响应式和可访问性验收。

