# 文档索引

本目录记录代码当前实际行为。根目录的
[`P0_AI_Workspace_Monitor_MVP_Design_For_Codex.md`](../P0_AI_Workspace_Monitor_MVP_Design_For_Codex.md)
是产品设计基线，两者职责不同：

- 产品设计基线：描述目标、完整 P0 范围和原始验收标准。
- `docs/`：描述当前实现、接口、Schema、进度和已知限制。

## 文档列表

| 文档 | 用途 |
| --- | --- |
| [design.md](design.md) | 当前系统架构、核心流程和行为约束 |
| [api.md](api.md) | 已实现 HTTP API、请求行为和状态码 |
| [schema.md](schema.md) | SQLite 表、关系、状态字段和 JSON 字段 |
| [progress.md](progress.md) | 已完成内容、部分实现、未实现与优先级 |

## 维护约定

实现行为发生变化时，应同步更新：

1. 对外接口变化更新 `api.md`。
2. 数据库迁移或字段语义变化更新 `schema.md`。
3. 核心流程或边界变化更新 `design.md`。
4. 每完成一个交付切片更新 `progress.md` 的状态和验证基线。

文档中的“已实现”必须能指向代码、API 或测试证据，不能只依据设计意图。

