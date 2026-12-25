# 项目与生成物结构

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

## 1. 仓库目录

```text
MineAgent/
├─ start.ps1 / start.bat          # 一键启动：venv → 依赖 → 构建 → 服务 → 浏览器
├─ README.md                      # 项目门面与文档导航
├─ docs/                          # 专题文档与截图
├─ frontend/                      # React 18 + TypeScript + React Flow + Vite
│  ├─ src/                        # 组件、store、API 封装、样式
│  ├─ test/                       # headless Chrome（puppeteer-core）交互测试
│  └─ dist/                       # 构建产物，由后端静态托管
├─ backend/
│  ├─ app/
│  │  ├─ main.py                  # FastAPI 入口 + 静态托管
│  │  ├─ config.py / db.py        # 路径、设置、SQLite
│  │  ├─ security.py              # Key 加密（HMAC 密钥流 + 校验标签）
│  │  ├─ node_registry.py         # 113 种节点类型注册表
│  │  ├─ node_templates*.py       # 节点的默认预览代码 run(ctx)
│  │  ├─ node_docs.py             # 节点悬停说明
│  │  ├─ tool_presets*.py         # 75 个工具预设的 preview / native 实现
│  │  ├─ framework_templates.py   # 框架 + 架构图模板 + 自动布局
│  │  ├─ framework_modes.py       # 框架支持的推理/协作模式
│  │  ├─ mode_templates.py        # 33 套模式模板
│  │  ├─ constraints.py           # 编排约束规则
│  │  ├─ evaluation.py            # 评测数据集、任务、报告、基线对比
│  │  ├─ versions.py              # 版本列表与回滚
│  │  ├─ community.py             # 社区模板脱敏、打包、GitHub API
│  │  ├─ codegen/
│  │  │  ├─ native.py             # 画布 → agent.py 框架原生代码
│  │  │  ├─ generators.py         # 项目骨架、requirements、文件落盘、版本
│  │  │  └─ production.py         # 服务设置 → server.py / Dockerfile / CI 等
│  │  ├─ providers/               # 向量模型 / 重排 / 向量库 / 数据源适配层
│  │  ├─ runtime/
│  │  │  ├─ runtime_sdk.py        # 节点可用的 ctx（会复制进每个项目）
│  │  │  └─ runner.py             # 内置零依赖图执行器
│  │  └─ routers/                 # canvases / run / projects / settings / providers / eval / versions 等
│  ├─ data/                       # mineagent.db、master.key、运行日志、背景图（本机数据）
│  └─ requirements.txt
├─ projects/                      # 每个画布编译出一个独立 Agent 项目
├─ tools/                         # mock_llm、构建/回归脚本、工具预设测试
├─ CHANGELOG.md
└─ LICENSE / NOTICE
```

## 2. 生成出来的项目

`projects/<画布名>/` 是完整的独立交付单元。把整个文件夹拷走，就不依赖 MineAgent 平台或它的数据库。

### 核心运行文件

| 文件 | 作用 |
| --- | --- |
| `agent.py` | **核心**：整张画布的框架原生代码，每个节点是一个带 `═══` 注释的函数块 |
| `agent.json` | 画布图定义：节点、边、参数、节点代码、默认模式、服务设置 |
| `runner.py` | 零依赖预览执行器，只用标准库 |
| `runtime_sdk.py` | `runner` 与节点代码使用的运行时上下文（NodeContext / Runtime） |
| `providers/` | 向量模型、Rerank、向量库、数据源适配层，与平台同实现 |
| `config.json` | 模型地址、模型名、向量与数据源配置、`api_key_env` 名字（**不含 key**） |
| `requirements.txt` | 当前框架及生成项目需要的依赖 |
| `.env.example` | 独立运行时要填的环境变量清单 |
| `run.ps1` / `run.sh` | 独立运行入口：默认预览，`-UseFramework` 走原生 `agent.py` |

### 服务化与运维文件

| 文件 / 目录 | 作用 |
| --- | --- |
| `server.py` | FastAPI 服务入口：`/chat`、`/chat/stream`、`/health`、`/ready`、`/metrics`、鉴权 |
| `settings.py` | 环境变量驱动的服务配置，默认值来自画布「服务设置」 |
| `telemetry.py` | 结构化日志与轻量 metrics |
| `checkpoint.py` | 会话持久化（SQLite / Postgres checkpointer） |
| `security.py` / `sandbox.py` / `secret_store.py` | 认证鉴权、执行沙箱、本机密钥存储 |
| `Dockerfile` / `docker-compose.yml` / `.dockerignore` | 容器镜像与编排 |
| `.github/workflows/ci.yml` | 生成项目的编译 + 冒烟测试工作流 |
| `tests/test_smoke.py` | 项目自带 pytest 冒烟测试，不需要真实模型 |
| `evals/` | `cases.jsonl`、`README.md`、`run.py`、`triage.py` 等回归评测脚本 |
| `docs/` | 验收说明、运行手册、Grafana Dashboard |
| `scripts/` | 备份/恢复、演练、压测、离线安装与打包等脚本 |
| `integrations/` | 外部数据平台与评测上报客户端（按配置生成） |
| `integrations.json` | 外部数据平台接入配置（只写环境变量名，不含 Token） |

### 版本、数据与扩展

| 文件 / 目录 | 作用 |
| --- | --- |
| `VERSION` | 版本号、内容 hash、生成时间、节点数、连线数 |
| `.history/` | 历史版本 `agent.py` 与版本元数据，供「版本历史」回滚 |
| `CHANGELOG.md` | 每次生成与回滚的流水 |
| `canvas.snapshot.json` | 画布快照，便于脱机追溯 |
| `skills/` | `skill.md` 技能文件 |
| `outputs/` | 运行产物；与 `skills/` 一样带 `.gitkeep` 保留目录 |
| `inputs/` | 运行面板上传的附件（运行后可能出现） |
| `wiki/` | LLM Wiki 页面与 `index.json`（使用 wiki 节点时出现） |
| `README.md` | 该生成项目自己的运行与部署说明 |

> 生成文件会随所用框架、服务设置与节点类型增减；上表是常见核心文件，不是每次都会逐个生成的硬编码清单。

## 3. `agent.py` 的代码块约定

每个节点会生成一段有固定起止注释的代码块：

```python
# ═══════════════════════════════════════════════════════════════
# 节点：Agent（ReAct）  (agent_3)  类型：agent
# ═══════════════════════════════════════════════════════════════

def agent_3(state: AgentState) -> dict:
    ...
```

节点之间用 LangGraph `StateGraph` 的 `add_node` / `add_edge` / `add_conditional_edges` 组装。
`tool` 节点不作为图里单独一步，其边会被穿透（`agent → tool → observation` 在代码里变成 `agent → observation`），
工具函数由 agent 内部调用。

**没有 `nodes/` 目录**。每个节点不是单独一个 `.py` 文件，而是 `agent.py` 里带 `═══` 标记的代码块；
打开一个文件就能看到完整实现。网页「节点详情 → 代码逻辑」展示的就是同一段。

## 4. 运行产物与清理

- 保存时清掉残留 `__pycache__`，让项目目录保持可打包状态。
- `inputs/` 存运行附件（单文件 ≤ 20MB），随画布项目一起保留；删画布时一起清理。
- `outputs/` 存运行输出或产物；`present` 工具只登记产物路径，不复制文件。
- 模型 key、数据库密码等只在环境变量 / 本机加密存储中，不写入以上结构文件。
- 备份时重点包含 `VERSION`、`CHANGELOG.md`、`.history/`、会话库、`.store.db`、`outputs/`、
  `config.json`、`agent.json`；生成脚本还提供备份/恢复与演练脚本。

## 5. 下一步

- [运行与代码生成](../features/run-and-codegen.md)
- [测试与维护](../development/testing.md)
- [节点运行时 SDK](runtime-sdk.md)
