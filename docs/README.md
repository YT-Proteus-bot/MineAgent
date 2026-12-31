# MineAgent 文档

这里是 [MineAgent](../README.md) 的专题文档入口。README 负责介绍项目和快速启动；
本目录负责把每个功能模块讲清楚，并配上界面截图、操作路径和关键限制。

## 从这里开始

1. 第一次使用：回到 [README 的快速开始](../README.md#快速开始)，用 mock 模型先跑通。
2. 想了解画布怎么用：读 [画布与节点](features/canvas.md)。
3. 想接入真实模型或知识库：读 [知识库](features/knowledge.md) 和 [模型与数据层](features/knowledge-and-data.md)。
4. 想生成并部署独立服务：读 [运行与代码生成](features/run-and-codegen.md) 和 [编排约束与服务设置](features/governance.md)。

## 功能详解

| 文档 | 讲什么 | 代表性截图 |
| --- | --- | --- |
| [画布与节点](features/canvas.md) | 界面布局、节点增删改、代码编辑、连线、自动连线、布局、背景、快捷键 | [总览](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/00-overview.png)、[节点菜单](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/02-node-menu.png) |
| [运行与代码生成](features/run-and-codegen.md) | 保存生成、真实运行/预览、事件流、附件、独立运行导出项目 | [运行面板](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/05-run.png) |
| [Agent 模式与多 Agent 协作](features/agents-and-modes.md) | 推理模式、组织关系、节点级模型、可靠性、错误出口、Super-agent | [组织关系](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/07-agent-org.png)、[模式下拉](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/12-modes.png) |
| [AI 助手与架构还原](features/assistant.md) | 工具集、写操作确认、记忆、架构指纹、源码还原 | [AI 助手](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/11-assistant.png) |
| [知识库](features/knowledge.md) | 创建知识库、分段与向量化、外部知识库、LLM Wiki | [知识库首页](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/19-knowledge-base.png)、[创建向导](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/20-knowledge-wizard.png) |
| [模型与数据层](features/knowledge-and-data.md) | 模型优先级、Embedding / Rerank、向量库、数据源、数据中台 | [数据中台](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/21-data-hub-sources.png)、[重排模型](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/18-rerank-model.png) |
| [工具预设与 Jev](features/tools.md) | 77 个工具预设，含 TinySearch 网页搜索、Agent Nexus 服务发现的配置、参数、错误与隐私说明；另含 Jev 结构化判断 | [节点面板](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/04-node-picker.png) |
| [评测与版本管理](features/evaluation-and-versions.md) | 数据集、批量评测、报告、版本历史与回滚 | [评测总览](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/23-evaluation.png)、[版本历史](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/25-version-history.png) |
| [编排约束与服务设置](features/governance.md) | 17 条约束、自定义规则、服务化配置 | [约束](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/08-constraints.png)、[服务设置](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/17-service.png) |
| [社区模板](features/community.md) | 加载/上传模板、GitHub OAuth、脱敏边界 | [公共模板](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/15-community.png) |

## 参考资料

| 文档 | 内容 |
| --- | --- |
| [支持的框架与 33 种模式](reference/frameworks.md) | 原生执行支持、各框架模式、33 套最小架构模板 |
| [113 种节点清单](reference/nodes.md) | 13 类节点速查、RAG 全链路、如何新增节点 |
| [生成项目结构](reference/project-layout.md) | 仓库目录、`projects/<画布>/` 文件说明、`agent.py` 代码块约定 |
| [节点运行时 SDK](reference/runtime-sdk.md) | 预览和原生两种写法、`ctx` 方法速查 |
| [测试与维护](development/testing.md) | 后端、约束、节点、浏览器测试命令 |
| [常见问题](faq.md) | 启动、模型、Key、数据重置和代码同步问题 |

## 截图说明

截图统一放在 [`screenshots/`](screenshots/)，文件名按主题编号。部分截图记录较早版本的界面，
例如顶栏按钮位置或节点详情文案可能与当前版本略有差异；功能行为以正文和当前代码为准。
新增的 00 号总览与 19～25 号截图取自当前界面，覆盖总览、知识库、数据中台、评测和版本历史。

返回 [项目 README](../README.md)。
