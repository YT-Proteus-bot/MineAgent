# MineAgent · 可视化 Agent 编排画布

<!-- README 与 docs 中的截图统一经 jsDelivr 加载并固定到提交哈希，避免 GitHub raw 在部分网络下限流或返回非图片内容导致破图；更新截图时先提交图片，再把链接同步到新哈希。 -->

> Agent 定制自由化，Agent 流程可视化，降低普罗大众使用 Agent 的门槛。

MineAgent 是一个本地运行的前后端分离项目：在浏览器画布上拖节点、连线、写代码、配模型，
点「保存」就把整张画布编译成**一个可独立运行的 Python Agent 项目**，点「运行」直接在本机执行，
并实时回传每一步。它既适合学习和验证 Agent 架构，也适合把原型继续做成可部署的服务。

![MineAgent 画布总览](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/00-overview.png)

*画布、节点详情、运行面板在同一界面完成；上图是一张包含 Agent 循环、工具与人工审批的编排画布。*

**技术栈**：React 18 + TypeScript + React Flow + Vite ｜ Python FastAPI + SQLite（后端不依赖 ORM）｜
项目生成物为纯 Python，可单独拷贝运行。

---

## 核心能力

| 能力 | 你可以做什么 |
| --- | --- |
| **可视化编排** | 113 种细粒度节点、13 大类；支持搜索、悬停说明、自动连线、智能避障、循环回边、撤销重做、自动布局。 |
| **画布即代码** | 每个节点都对应生成项目 `agent.py` 里一段真正的框架原生代码，可在网页里直接改；保存时增量同步，手动改过的代码不会被覆盖。 |
| **双模式运行** | 依赖就绪时执行 `agent.py`；缺依赖时降级到零依赖 `runner.py` 预览。节点高亮、耗时、输出、token 流和最终结果都实时可见。 |
| **多 Agent 与多模式** | 每个 Agent 可单独选推理模式，支持上下级组织关系、节点级模型、重试、超时、限流、错误分支和并行委派。 |
| **AI 助手** | 内置能调用工具的助手，可诊断失败、修改画布、生成节点代码、还原开源 Agent 架构，写操作需确认后应用。 |
| **知识库与数据层** | 文档知识库、LLM Wiki、向量模型、重排模型、向量库和数据源；同一套节点代码可以切换底层实现。 |
| **工具与扩展** | 77 个工具预设，含 TinySearch 网页搜索、Agent Nexus 服务发现；覆盖搜索、网页、文件、Office、SQL、HTTP、MCP、团队任务等，并支持 Jev 结构化判断。 |
| **工程化落地** | 17 条编排约束、画布级服务设置、会话持久化、可观测、Docker、CI 测试，以及历史版本回滚。 |
| **社区与评测** | 从 GitHub 加载/分享画布模板；用数据集做规则、LLM 裁判和人工复核三层评测。 |

---

## 快速开始

**环境要求**：Windows 10/11、Python 3.9+。Node.js/npm 只在首次构建前端或开发模式下需要；已有 `frontend/dist` 时可不装。

```powershell
# 方式一：双击 start.bat

# 方式二：命令行（自动创建 .venv、安装依赖、构建前端并启动）
.\start.ps1

# 自定义端口 / 前端热更新开发模式
.\start.ps1 -Port 8080
.\start.ps1 -Dev
```

脚本会自动完成：Python 虚拟环境 → 后端依赖 → 前端依赖 → 前端构建 → 启动服务 → 打开浏览器。
默认地址是 `http://127.0.0.1:8000`，同一局域网的其他设备可通过 `http://<你的内网IP>:8000` 访问。
首次启动且没有任何画布时，会自动创建一张 LangChain 架构图。

**没有 API Key 也能先跑通完整链路**：另开一个终端启动仓库自带的 mock 模型：

```powershell
.\.venv\Scripts\python.exe tools\mock_llm.py --port 8012
```

然后在「用户中心 → 模型配置」中填写 Base URL `http://127.0.0.1:8012/v1`、模型 `mock-model`，
API Key 可随便填一值，即可体验「画布 → 保存生成 → 运行 → 事件流」。

> 想使用真实模型，请看 [知识库](docs/features/knowledge.md) 与 [模型与数据层](docs/features/knowledge-and-data.md)；
> 遇到启动或运行问题，先看 [常见问题](docs/faq.md)。

---

## 界面速览

| 画布与节点 | 运行与调试 |
| --- | --- |
| ![节点代码编辑](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/03-code-editor.png) | ![运行面板](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/05-run.png) |
| **AI 助手** | **113 种节点按需选择** |
| ![AI 助手](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/11-assistant.png) | ![节点面板](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/04-node-picker.png) |

每个功能模块的完整截图、操作路径和细节说明都在下面的专题文档中。

## 内置搜索工具：TinySearch

`tinyfish_search` 预设接入 TinyFish 的 **TinySearch** 网页搜索 API，适合需要实时网页结果的 Agent。它返回标题、链接、摘要和可用时的发布日期，输出格式与现有搜索预设一致。

| 项目 | 说明 |
| --- | --- |
| **启用** | 在 [TinyFish 控制台](https://agent.tinyfish.ai/api-keys) 创建 Key，并设置 `TINYFISH_API_KEY`。预览时也可填写节点的 `API Key` 参数；生成的 `agent.py` 只读环境变量。 |
| **主要参数** | `query` 必填；`max_results` 为 1～10，默认 5；`location`、`language` 可选。地区和语言都留空时默认按 **US / 英文** 搜索。 |
| **返回值** | 每条结果包含标题、链接、最多 300 字摘要；有日期时一并显示。无结果时返回「没有结果」。 |
| **限制** | 查询超过 2000 个字符会被截断；TinySearch 没有结果数量参数，`max_results` 由 MineAgent 在本地截取。 |
| **隐私** | 请求会带固定头 `X-TF-Client-Name: MineAgent`。查询由 TinyFish 处理，TinyFish 可能记录查询并用于改进服务；不要提交密钥、个人隐私等敏感查询。 |

完整参数、错误码和实现细节见 [工具预设与 Jev 的 TinySearch 小节](docs/features/tools.md#tinysearch-网页搜索)。

## 内置服务发现：Agent Nexus

`agent_nexus_discover` 根据自然语言需求，从 Agent Nexus 目录查找 API、MCP Server 或 CLI 工具，返回调用入口、认证方式和健康信息。它只做服务发现，不会自动调用搜索结果里的第三方服务。

| 项目 | 说明 |
| --- | --- |
| **启用** | 可免 Key 使用；设置 `AGENT_NEXUS_API_KEY` 可使用更高的免费额度（以 Agent Nexus 当前说明为准）。预览时也可填节点的 `API Key` 参数；生成的 `agent.py` 只读环境变量。 |
| **主要参数** | `query` 必填；`limit` 为 1～20，默认 5。 |
| **返回值** | 服务名称、类别、摘要、Endpoint、Auth、Docs，以及最近探测状态、探测时间、历史可靠性评分和 `verified` 标记。 |
| **可信度** | 健康状态和评分是 Agent Nexus 的第三方观测，不是调用成功的保证；调用前核对官方文档、权限和认证要求。 |
| **隐私** | 查询会发送给 `agentnexus.app` 的第三方服务，不要提交密钥、个人隐私等敏感内容。详见 [Agent Nexus 隐私政策](https://agentnexus.app/privacy)。 |

完整参数、错误码和实现细节见 [工具预设与 Jev 的 Agent Nexus 小节](docs/features/tools.md#agent-nexus-服务发现)。

---

## 功能文档

### 编排与运行

- [画布与节点](docs/features/canvas.md)：界面布局、节点面板、属性与代码编辑、连线与自动布局、背景、快捷键。
- [运行与代码生成](docs/features/run-and-codegen.md)：保存时生成什么、真实运行与预览的区别、事件流、运行附件、独立运行生成项目。
- [Agent 模式与多 Agent 协作](docs/features/agents-and-modes.md)：6 种推理模式、组织关系、节点级模型、可靠性、错误出口、Super-agent。
- [AI 助手与架构还原](docs/features/assistant.md)：工具集、读写确认、上下文与记忆、架构指纹库、从源码画出架构。

### 能力扩展

- [知识库](docs/features/knowledge.md)：三种创建方式、分段与 Embedding、外部知识库、LLM Wiki。
- [模型与数据层](docs/features/knowledge-and-data.md)：全局/画布/节点模型优先级、向量与重排、数据中台、46 个向量库、48 个数据源。
- [工具预设与 Jev](docs/features/tools.md)：77 个工具预设分类速查、TinySearch / Agent Nexus 用法、密钥约定、Jev 结构化意图识别。
- [评测与版本管理](docs/features/evaluation-and-versions.md)：数据集、规则/LLM/人工评测、对比与趋势、版本留档与回滚。
- [编排约束与服务设置](docs/features/governance.md)：17 条约束规则、自定义规则、服务入口、会话并发、可观测与安全。
- [社区模板](docs/features/community.md)：加载公共模板、上传自己的画布、GitHub OAuth 配置与脱敏边界。

### 参考与开发

- [支持的框架与 33 种模式](docs/reference/frameworks.md)：哪些能原生运行、各框架可用模式、每个模式生成的节点模板。
- [113 种节点清单](docs/reference/nodes.md)：13 类完整节点清单、RAG 全链路与新增节点的方法。
- [生成项目结构](docs/reference/project-layout.md)：仓库目录、`projects/<画布>/` 的完整文件清单和 `agent.py` 结构。
- [节点运行时 SDK](docs/reference/runtime-sdk.md)：`ctx` 可用能力与两种节点代码写法。
- [测试与维护](docs/development/testing.md)：测试脚本、浏览器交互测试、修改节点类型的步骤。
- [常见问题](docs/faq.md)：端口、构建、模型 401/404、Key、重置数据、代码同步冲突。

---

## 支持的框架

| 类型 | 框架 | 状态 |
| --- | --- | --- |
| 原生执行 | **LangChain / LangGraph** | 可运行；画布 1:1 映射为 `StateGraph`，条件边对应多端口节点 |
| 原生执行 | **AutoGen** | 可运行；映射为 `AssistantAgent` + 群聊，也支持 Tool Agent |
| 原生执行 | **CrewAI** | 可运行；映射为 `Agent` / `Task` / `Crew` |
| 原生执行 | **Harness（零依赖）** | 可运行；项目自带图执行器，直接读 `agent.json` |
| 架构图与代码骨架 | **MetaGPT、Agno、SmolAgents、Semantic Kernel、OpenAI Agents SDK、Dify Workflow** | 生成对应风格的架构图与代码骨架，暂不接原生执行 |

完整模式表、33 套模式模板和每种框架的适配细节见 [支持的框架与 33 种模式](docs/reference/frameworks.md)。

---

## 项目结构

```text
MineAgent/
├─ start.ps1 / start.bat      # 一键启动
├─ frontend/                  # React + TypeScript + React Flow
├─ backend/
│  ├─ app/                    # FastAPI、节点注册表、代码生成、约束、运行时
│  └─ data/                   # SQLite、密钥、运行记录、背景图（本机数据）
├─ projects/                  # 每张画布编译出的独立 Agent 项目
├─ docs/                      # 详细文档与截图
├─ tools/                     # mock LLM、冒烟与回归测试、图模板生成脚本
├─ CHANGELOG.md
└─ README.md
```

生成出来的 `projects/<画布名>/` 才是一个独立交付单元：里面有 `agent.py`、`agent.json`、`config.json`、
`server.py`、`Dockerfile`、`tests/`、`providers/` 等文件，整个目录拷走即可继续开发或部署。
完整清单见 [生成项目结构](docs/reference/project-layout.md)。

---

## 开发与测试

```powershell
# 后端 + 代码生成 + 真实执行（需要 mock 或真实 key）
.\.venv\Scripts\python.exe tools\smoke_test.py

# 数据库/接口/约束/功能/节点能力等回归测试
.\.venv\Scripts\python.exe tools\api_test.py
.\.venv\Scripts\python.exe tools\constraint_test.py
.\.venv\Scripts\python.exe tools\feature_test.py
.\.venv\Scripts\python.exe tools\granularity_test.py

# 浏览器端交互冒烟测试（headless Chrome + puppeteer-core）
cd frontend
node test\ui-smoke.mjs
```

所有测试命令的适用场景和更多检查脚本见 [测试与维护](docs/development/testing.md)。

---

## License

Copyright 2026 YT-Proteus-bot

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

项目采用 Apache-2.0，允许商用、允许闭源分发，只需保留版权声明与 NOTICE。
如果愿意在文档或产品页注明「基于 MineAgent 构建」，非常欢迎——但这是请求，不是许可条件。
