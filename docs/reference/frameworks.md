# 支持的框架与 33 种模式

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

MineAgent 用同一张画布表达不同框架的 Agent 结构。当前分为「可原生执行」和「架构图与代码骨架」两类。

## 1. 框架支持状态

| 框架 | 状态 | 说明 |
| --- | --- | --- |
| **LangChain / LangGraph** | 可运行 | 画布 1:1 映射为 `StateGraph`，条件边对应多端口节点 |
| **AutoGen** | 可运行 | 映射为 `AssistantAgent` + `RoundRobinGroupChat` 等原生写法 |
| **CrewAI** | 可运行 | 映射为 `Agent` / `Task` / `Crew` |
| **Harness（零依赖）** | 可运行 | 不套外部框架：`agent.py` 读 `agent.json`，由项目自带图执行器执行 |
| **MetaGPT** | 架构图 | 生成对应风格架构图与代码骨架，暂不接原生执行 |
| **Agno** | 架构图 | 同上 |
| **SmolAgents** | 架构图 | 同上 |
| **Semantic Kernel** | 架构图 | 同上 |
| **OpenAI Agents SDK** | 架构图 | 同上 |
| **Dify Workflow** | 架构图 | 同上 |

原生执行的项目会生成真正的框架入口 `agent.py`；如果本机没装该框架，会提示并回退到内置 `runner.py`。

```powershell
.\.venv\Scripts\python.exe -m pip install -r "projects\你的画布\requirements.txt"
```

## 2. 各框架支持的推理 / 协作模式

顶部「选择模式」下拉按当前框架列出可用模式。

![模式选择](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/12-modes.png)

*图 1 · 模式下拉：每个条目展示类别、最少/默认节点数和一句说明。*

| 框架 | 模式 |
| --- | --- |
| LangChain / LangGraph（12） | 单次调用、CoT、函数调用、ReAct、Plan-and-Execute、ReWOO、反思迭代、目标驱动、自洽投票、Tree-of-Thoughts、主管调度、分治汇总 |
| AutoGen（12） | 单次调用、函数调用、双人对话、群聊、顺序接力、嵌套对话、辩论、反思迭代、代码行动、移交、群体交接、护栏校验 |
| CrewAI（7） | 单次调用、顺序接力、层级分派、并行处理、共识投票、辩论、分治汇总 |
| MetaGPT（5） | 标准作业流程、顺序接力、辩论、Plan-and-Execute、反思迭代 |
| Agno（9） | 单次调用、函数调用、ReAct、显式推理、意图路由、主管调度、并行处理、节点工作流、护栏校验 |
| SmolAgents（5） | 代码行动、函数调用、ReAct、受管执行、Plan-and-Execute |
| Semantic Kernel（6） | 单次调用、函数调用、Plan-and-Execute、群聊、移交、意图路由 |
| OpenAI Agents SDK（7） | 单次调用、函数调用、移交、护栏校验、结构化输出、主管调度、并行处理 |
| Dify（5） | 对话流、节点工作流、函数调用、CoT、检索增强 |
| 自定义（11） | 单次调用、CoT、函数调用、ReAct、Plan-and-Execute、目标驱动、反思迭代、顺序接力、层级分派、辩论、移交 |

模式分基础 / 推理 / 循环 / 规划 / 多智能体 / 框架专有等类别，下拉里会标出来。

## 3. 每个模式自带节点模板

**选中模式会直接生成对应的画布**，不是只改一个设置值。生成后 `Ctrl+Z` 可撤销。
注意它会替换当前画布内容，切换前请保存或备份要保留的画布。

33 个模式各有一套最小可用架构，从 3 个节点到 6 个节点：

| 模式 | 生成的节点链 |
| --- | --- |
| 单次调用 | input → llm → output |
| CoT 思维链 | input → llm（分步推理）→ output |
| 函数调用 | input → agent(tool_call) → tool → output |
| 结构化输出 | input → llm（只输出 JSON）→ formatter → output |
| Self-Ask | input → 拆子问题 → 逐题回答 → 汇总 → output |
| 自洽投票 | input → 采样 A/B/C → 投票汇总 → output |
| Tree-of-Thoughts | input → 展开思路 → 评估打分 → 求解 → output |
| ReAct | input → agent(react) → tool → 观察 → 回到 agent → output |
| 目标驱动 | input → agent(goal) → 完成度判断 → 达标?（否 → 回到 agent；是 → output） |
| 反思迭代 | input → 生成 → 评审 → 还要改?（是 → 回到生成；否 → output） |
| Plan-and-Execute | input → 任务规划 → 按计划执行 → 整理结果 → output |
| ReWOO | input → 规划工具序列 → 批量执行 → 融合结果 → output |
| 分治汇总 | input → 切分任务 → 分片 A/B → 合并 → output |
| 主管调度 | input → 主管 → worker → 汇总 → output |
| 群聊 | input → 群聊 → 参与者 → 收敛结论 → output |
| 顺序接力 | input → 第一棒 → 第二棒 → 第三棒 → output |
| 层级分派 | input → 管理者 → 执行者 → 验收 → 回到管理者 → output |
| 并行处理 | input → 拆分支 → 分支 A/B → 合并 → output |
| 辩论 | input → 正方/反方 → 裁判 → output |
| 共识投票 | input → 成员 A/B → 投票定案 → output |
| 嵌套对话 | input → 主 Agent → 子 Agent → 整合 → output |
| 移交 | input → 前台 Agent → 该谁处理?（是 → 专职 Agent；否 → output） |
| 群体交接 | input → Agent A → Agent B → Agent C → output |
| 意图路由 | input → 意图识别（true → 咨询 / false → 执行）→ output |
| 双人对话 | input → Assistant ↔ 代理用户 → 收敛 → output |
| 代码行动 | input → agent → 代码安全检查 → 代码执行 → 观察 → 回到 agent → output |
| 标准作业流程 | input → 分析师 → 执行者 → 复核 → output |
| 护栏校验 | input → 输入校验（不过 → output）→ Agent → 输出校验 → output |
| 节点工作流 | input → 处理 1 → 处理 2 → 输出整理 → output |
| 对话流 | input → 会话记忆 → 回答 → output |
| 受管执行 | input → 管理 Agent → 受管 Agent → 收口 → output |
| 显式推理 | input → 推理步骤 → 检查推理 → 整理 → output |
| 检索增强 | input → 检索 → 基于资料回答 → 附上引用 → output |

这些模板都通过编排约束检查（0 error / 0 warn）。

## 4. 和架构蓝本的关系

项目还预置了 14 张对照画布，把主流开源/闭源编排产品还原成节点图：

- **开源**：LangGraph 状态图、CrewAI 角色流水线、CrewAI 层级模式、AutoGen 对话驱动、MetaGPT 软件公司、Dify Chatflow、n8n 自动化流水线、Flowise 可视化 RAG、Langflow 线性链、SmolAgents 代码行动。
- **闭源**：OpenAI Agent Builder、AWS Bedrock Agents、字节 Coze Bot、DeepSeek Super-agent。

每张画布的节点带真实可运行的实现，不是空壳；可用的原生节点包括 critic、self_check、merge、
intent_recognizer、doc_loader、text_splitter、vector_indexer、hybrid_retriever 等。
生成脚本见 `tools/build_framework_blueprints.py`，批量实跑见 `tools/regen_and_run.py`。

想了解框架背后的所有节点，见 [113 种节点清单](nodes.md)。
