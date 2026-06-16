# P0 AI Workspace Monitor

本地优先、人工确认的 AI 辅助工作区状态监视器。

当前版本已经打通首轮纵向闭环：

```text
创建/打开 Workspace
→ 添加 Source Folder
→ 建立扫描基线
→ 创建 TrackingSpec
→ 检测文件变化
→ 生成 ReviewItem
→ 人工确认
→ 更新 Workspace Object
→ Dashboard 刷新
```

AI、Import Center、实时监听和桌面封装尚未实现。详细状态见
[实施进度](docs/progress.md)。

## 文档

- [产品设计基线](P0_AI_Workspace_Monitor_MVP_Design_For_Codex.md)
- [文档索引](docs/README.md)
- [当前架构与行为](docs/design.md)
- [API 参考](docs/api.md)
- [数据模型](docs/schema.md)
- [实施进度与 Backlog](docs/progress.md)

## 技术栈

- Backend: Python 3.10、FastAPI、SQLAlchemy、SQLite、Alembic
- Frontend: React 18、Vite 5、TypeScript、TanStack Query
- File matching: `pathlib`、SHA256、`pathspec`

## 本地启动

启动后端：

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8765
```

启动前端：

```bash
cd frontend
npm install
npm run dev
```

访问 `http://localhost:5173`。Vite 会将 `/api` 代理到
`http://localhost:8765`，FastAPI 文档位于
`http://localhost:8765/docs`。

## Workspace 状态

创建 Workspace 后，目标 root 下会生成：

```text
.phd-workspace/
├── workspace.db
├── config.yaml
├── markdown/
├── analysis/
├── imports/
├── exports/
└── logs/
```

当前 Workspace 路径保存在操作系统用户配置目录中。测试或隔离运行时可通过
`AIWM_CONFIG_DIR` 修改注册配置目录：

```bash
AIWM_CONFIG_DIR=/tmp/aiwm-config uvicorn app.main:app --reload --port 8765
```

当前版本中 SQLite 是 confirmed state 的唯一主状态源。
`config.yaml` 和 Markdown 目录已创建，但配置读取与导出尚未实现。

## 测试

```bash
cd backend
. .venv/bin/activate
pytest
pip check
```

```bash
cd frontend
npm test -- --run
npm run build
npm audit --omit=dev
```

当前基线：

- Backend: 10 tests
- Frontend: 7 tests
- TypeScript 和 Vite production build 通过
- Production npm dependencies: 0 known vulnerabilities

受当前执行环境限制，后端测试直接调用路由与服务层，没有覆盖真实 localhost
HTTP 通信；浏览器端视觉和可访问性验证也仍待完成。
