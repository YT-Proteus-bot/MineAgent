# 运行与代码生成

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

MineAgent 的核心不是「搭完图只给个 JSON」，而是把画布持续编译成真正的 Python 项目，并尽可能直接执行它。
这一页讲清楚保存、生成、运行、事件流和导出项目之间的关系。

![运行面板](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/05-run.png)

*图 1 · 运行面板：左侧输入任务，右侧逐条展示执行节点、耗时、模型输出和最终结果。*

## 1. 点「保存」时发生什么

一次保存会完成以下工作：

1. 把画布 JSON 写入 SQLite（`canvases` 表），同时保存画布级服务设置。
2. 把当前图写入 `projects/<画布名>/agent.json`。
3. 按当前框架把节点和连线生成到 `agent.py`：
   - 每个节点是一段带 `═══` 注释标记的代码块；
   - 节点之间的边生成 `add_node` / `add_edge`，多端口节点生成 `add_conditional_edges`；
   - `tool` 节点不直接作为图的一步，而是被汇总进 `TOOLS`，由 agent 在 ReAct 循环里调用。
4. 写出 `requirements.txt`、`config.json`、`agent.json` 和运行脚本等基础文件。
5. 按「服务设置」生成生产化文件：`server.py`、`settings.py`、`telemetry.py`、`checkpoint.py`、
   Dockerfile、docker-compose、GitHub Actions、`tests/`。
6. 内容有变化时写 `VERSION`、归档旧版 `agent.py` 到 `.history/`，并追加 `CHANGELOG.md`。

生成后的 `projects/<画布名>/` 是一个**自包含的 Agent 项目**，可以独立运行或部署，不依赖 MineAgent 平台。
完整文件清单见 [生成项目结构](../reference/project-layout.md)。

## 2. 两条运行路径

点「运行」时，后端会检查当前框架的依赖是否就绪：

| 条件 | 执行路径 | 说明 |
| --- | --- | --- |
| 依赖已安装 | **真实运行 `agent.py`** | 走框架原生代码，例如 LangGraph 的 `StateGraph`、AutoGen 的群聊、CrewAI 的 Crew/Task |
| 依赖缺失 | **零依赖预览 `runner.py`** | 用内置图执行器按节点 `run(ctx)` 逐节点执行，不需要 `pip install` 框架 |

运行面板会标明当前是「真实运行 agent.py」还是「零依赖预览」。
预览和原生输出都通过标准输出上的 `@@EVENT@@{json}` 行回传，再以 SSE 推给浏览器，
所以两条路径在界面上的执行高亮和日志体验一致。

> `Harness（零依赖）` 框架没有外部框架依赖，`agent.py` 本身就是项目自带的图执行器，
> 直接读 `agent.json` 跑节点；它通常总走真实执行路径。

## 3. 运行面板

运行面板可以折叠，展开后分两块：

- **任务输入**：给 `input` 节点的文本；`Ctrl+Enter` 开始运行。
- **执行过程 / 最终输出**：
  - 每个节点开始时高亮，节点上显示脉冲边框和「运行中」角标；
  - 记录节点开始 / 结束时间、耗时、输出、错误和重试次数；
  - 模型输出逐 token 回显；
  - 多轮循环能看到 `delegate_start` / `delegate_done` 等事件；
  - 结束后在「最终输出」标签页单独展示答案。

运行中节点高亮的依据是后端事件，不是前端猜测。如果节点失败：

- 接了红色「错误出口」边时，流程走错误分支继续；
- 没接错误边，整条 run 中断，并在运行面板报告错误。

### 事件与执行语义

`runner.py`（预览路径）的核心规则：

1. 从 `input` 节点出发，沿边推进。
2. 多入边节点会先补齐尚未执行过的上游分支（fan-in），再合并输入。
3. 返回 `true` / `false` / `loop` / `exit` 的多端口节点视为路由节点：按出口走，并把输入原样透传给下游。
4. 节点失败时优先走错误边；否则中断。
5. 每个节点执行前后回传 `node_start` / `node_end`（含耗时、输出、重试次数），模型 token 走 `token` 事件。
6. 回边按循环处理，每个节点默认最多访问 8 次，可在 `agent.json` 的 `max_visits` 中调整。

## 4. 节点代码怎么看

两种写法取决于走哪条路径：

- **预览路径 `runner.py`**：节点写成 `def run(ctx: NodeContext):`，通过 `ctx` 调模型、工具、检索等。
- **原生路径 `agent.py`**：节点写成框架习惯的 `def xxx(state: AgentState) -> dict:`，直接调框架 API。

画布右侧「节点详情 → 代码逻辑」展示的是当前节点代码块；修改并保存后，生成项目里的同一段会跟着变化。
详细的 `ctx` 能力见 [节点运行时 SDK](../reference/runtime-sdk.md)。

### 生成代码示例

```python
# ═══════════════════════════════════════════════════════════════
# 节点：Agent（ReAct）  (agent_3)  类型：agent
# ═══════════════════════════════════════════════════════════════

def agent_3(state: AgentState) -> dict:
    """Agent（ReAct） —— 推理模式：react，最多 6 步。"""
    agent = create_agent(
        model=llm,
        tools=TOOLS,
        system_prompt="你是一个能调用工具的智能体……",
    )
    result = agent.invoke(
        {"messages": [{"role": "user", "content": state.get("data", "")}]},
        config={"recursion_limit": 14},
    )
    messages = result.get("messages") or []
    answer = str(getattr(messages[-1], "content", "")) if messages else ""
    return {"data": answer}
```

不同类型的节点会生成各自的真实写法：

| 节点类型 | 生成结果 |
| --- | --- |
| `tool` / `web_search` | `@tool def xxx(query: str)`，自动汇总进 `TOOLS` |
| `agent` | `create_agent(...)` + `invoke`（ReAct 等模式） |
| `planner` / `observation` / `formatter` | `ChatPromptTemplate` + `llm.invoke(...)` |
| `router` | 返回 `{"route": "true"/"false"}`，图里接条件边 |
| `retriever` | `vectorstore.as_retriever(...)` 骨架 |
| `memory` | 对话历史窗口 |
| `input` / `output` | 图的首尾函数 |

> 实际生成内容随框架而异；原生执行覆盖 LangChain/LangGraph、AutoGen、CrewAI、Harness，其他框架的生成物是可编辑的架构代码骨架。

## 5. 运行附件

运行面板的任务输入支持三种附件方式：

1. 点「📎 添加文件」选择；
2. 把文件拖到输入框；
3. 在输入框 `Ctrl+V` 粘贴剪贴板图片。

单文件 ≤ 20MB，保存到项目目录的 `inputs/`。运行时附件路径会拼到 input，并通过环境变量
`MINEAGENT_INPUT_FILES` 传给子进程；节点里可用 `ctx.files` 获取相对路径列表，再用 `ctx.read_file(path)` 读取。
`doc_loader` / `pdf_parser` / `ocr_extract` 等节点直接填路径即可。

附件是画布级的：切走再回来仍在，删除画布时会随项目目录清理。

## 6. 独立运行生成的项目

`projects/` 里的项目完全可以脱离网页使用：

```powershell
cd "projects\竞品调研智能体"

# ① 零依赖预览：不装任何框架，用 runner 按图跑一遍
.\run.ps1 "帮我调研一下国产 Agent 编排平台"

# ② 真正运行原生代码：先装当前框架依赖
.\run.ps1 -Install
.\run.ps1 -UseFramework "帮我调研一下国产 Agent 编排平台"

# 或直接运行入口
python agent.py --input "..."
```

生成项目里已经包含 `runtime_sdk.py`、`runner.py`、`providers/`、`.env.example` 等；
拷到别的目录用系统 Python 也能按图预览。密钥不写进项目文件：网页上配置的密钥由运行时通过环境变量注入，
独立运行时在项目的 `.env` 中填写。

## 7. 代码保存与冲突注意事项

- 推荐始终在网页的「代码逻辑」里编辑，再点保存；这样画布和文件一致。
- 如果你直接在磁盘上改了 `agent.py`，后来又回到网页保存，那么以画布里的代码为准，磁盘改动可能被覆盖。
- 要保留手动修改，请先在网页里改成相同内容，或避免再对这张画布保存。
- 每次保存都会清掉残留的 `__pycache__`，并保留 `skills/`、`outputs/` 下用于占位的 `.gitkeep`。

## 继续阅读

- [生成项目结构](../reference/project-layout.md)
- [Agent 模式与多 Agent 协作](agents-and-modes.md)
- [编排约束与服务设置](governance.md)
- [评测与版本管理](evaluation-and-versions.md)
