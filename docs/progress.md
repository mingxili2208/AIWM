# 实施进度与 Backlog

更新日期：2026-06-15

## 当前结论

当前代码完成了“单 Workspace、手动扫描、规则建议、人工确认”的首轮纵向闭环。
它是可运行的 P0 core slice，但尚未达到原始设计文档中的完整 P0 MVP。

## 阶段状态

| Phase | 状态 | 当前结果 |
| --- | --- | --- |
| Phase 0 项目骨架 | 已完成 | FastAPI、React/Vite、health、README、依赖锁定 |
| Phase 1 Workspace 与数据库 | 已完成 | 创建/打开、目录初始化、SQLite、Alembic、当前 Workspace 恢复 |
| Phase 2 Source Scanner | 已完成核心 | 基线、SHA256、ignore、增删改、软删除、进程内扫描锁 |
| Phase 3 TrackingSpec | 已完成核心 | CRUD、pattern test、sync、TrackedItem、普通 ignore override |
| Phase 4 Review Queue | 已完成核心 | 自动建议、Accept/Edit/Reject/Conflict、stale hash 检查、EventLog |
| Phase 5 Workspace Objects | 已完成核心 | 四类对象 create/list/detail/update，Review 创建或更新对象 |
| Phase 6 Dashboard | 已完成 | 五类 summary 数据和前端展示 |
| Phase 7 AI Analyzer | 未实现 | 只有 `ai_disabled` 占位端点 |
| Phase 8 Import Center | 未实现 | 无后端服务和页面 |

## 已实现能力

- 单 Workspace 创建、打开和重启恢复。
- Workspace 本地目录及数据库初始化。
- Alembic schema revision `0001_initial`。
- 多 Source Folder 管理和手动扫描。
- 首次扫描只建立基线。
- 后续 added、modified、deleted 检测。
- SHA256、mtime、size 和软删除记录。
- 硬排除与普通 ignore。
- TrackingSpec 显式覆盖普通 ignore。
- TrackingSpec CRUD、pattern test、sync。
- experiment result、experiment config、meeting note 三类规则建议。
- 通用 source change notice。
- Review Accept、Edit Accept、Reject、Conflict。
- Accept 前磁盘 hash 重新验证。
- Project、Experiment、Task、Checkpoint 基础 CRUD。
- Dashboard summary。
- EventLog 写入。
- React 启动、Workspace、Tracking、Review、Objects、Dashboard 页面。

## 部分实现

### 配置

- `config.yaml` 会创建，但运行时不读取。
- ignore、AI、review strictness 不能从 Settings 修改。
- 当前 Workspace 注册配置只保存一个 root path。

### Source 与索引 UI

- 可添加 Folder、扫描、查看平面文件列表。
- 尚未实现 Source Tree、Index Tree、Detail Panel。
- 没有 SourceChange 独立页面。
- Source Folder 不能编辑、停用或移除。

### Tracking UI

- 支持创建、编辑、归档、pattern test 和 sync。
- 未提供 linked object selector、monitor goal、analysis rules 完整编辑。
- TrackedItem 没有独立可视化。

### Review UI

- 支持状态 tabs、source context、JSON payload 编辑和四类操作。
- 没有 source excerpt、diff、AI output 展示。
- conflict 没有解决或重新生成流程。

### Objects UI

- 支持简化创建和 JSON 编辑。
- 未实现完整类型化表单。
- 未实现搜索和状态筛选。
- 未实现对象关系视图。

### 审计与导出

- EventLog 已写入数据库，但没有查询 API 或页面。
- Markdown 目录已创建，但没有导出或 review 审计文件。

### API 类型

- 核心输入使用 Pydantic。
- 部分动态对象接口和 context 接口没有显式 response model。
- 数据库 JSON Text 在部分响应中仍作为字符串返回。

## 未实现

### 完整 P0 必需项

1. Import Center 页面和服务。
2. 导入后自动生成 TrackingSpec proposals。
3. AI Provider 配置。
4. Analyze ReviewItem。
5. Summarize SourceFile。
6. Propose TrackingSpec。
7. 从 Markdown note 提取 Task。
8. Settings 页面。
9. 可配置 ignore 规则。

### 原设计明确后置项

- 实时 watchdog。
- 定时扫描。
- Tauri 桌面封装。
- 多 Workspace 管理。
- PDF 深度解析。
- 向量数据库和 semantic search。
- AST semantic diff。
- 多 Agent runtime。
- 自动实验执行。
- 云同步。

## 下一批建议

### P0.1 文档与运行可靠性

- [x] 建立 `docs/` 文档体系。
- [ ] 读取和校验 `.phd-workspace/config.yaml`。
- [ ] 增加 Settings API 和页面，至少支持 ignore。
- [ ] 为 EventLog 增加只读 API。
- [ ] 为动态对象 API 增加明确 response schema。
- [ ] 增加真实 HTTP 集成测试。
- [ ] 增加浏览器端视觉和可访问性检查。

### P0.2 核心体验补全

- [ ] SourceChange 列表与详情页面。
- [ ] Source Tree / Index Tree / Detail Panel。
- [ ] Source Folder update/archive。
- [ ] Tracking linked object selector 和高级字段。
- [ ] Objects 类型化表单、搜索和状态筛选。
- [ ] Review conflict 解决和重新生成流程。
- [ ] Markdown 审计导出。

### P0.3 Import Center

- [ ] 输入本地路径并创建 Source Folder。
- [ ] 自动扫描并返回摘要。
- [ ] 基于规则生成 TrackingSpec proposals。
- [ ] proposals 进入 Review Queue。
- [ ] Import 页面展示完整流程。

### P0.4 AI Analyzer

- [ ] OpenAI-compatible provider config。
- [ ] API key 只从环境变量读取。
- [ ] 文件 excerpt 和 10MB 内容读取边界。
- [ ] JSON 输出 schema 校验。
- [ ] evidence 保存 source_file_id 和 source_hash。
- [ ] Ask AI UI。
- [ ] AI disabled、timeout 和 malformed output 测试。

## 验证基线

最近验证结果：

- Backend: 10 passed
- Frontend: 7 passed
- TypeScript check: passed
- Vite production build: passed
- `pip check`: passed
- Production `npm audit`: 0 vulnerabilities
- OpenAPI: 28 paths

测试限制：

- 当前环境禁止 localhost/socket 通信，后端测试直接调用路由与服务层。
- 尚未使用真实浏览器完成端到端和视觉验收。

