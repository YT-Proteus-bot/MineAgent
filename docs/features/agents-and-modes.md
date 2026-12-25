# Agent 模式与多 Agent 协作

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

同一张画布可以只有一个 Agent，也可以把 Agent 组织成上下级、平行协作或 Router + Worker 双层结构。
本页聚焦「节点里的 Agent 怎么想、怎么分工」；更宏观的框架适配见
[支持的框架与 33 种模式](../reference/frameworks.md)。

![模式选择下拉](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/12-modes.png)

*图 1 · 顶部「选择模式」不只是改一个设置值，而是可以按模式直接生成一套最小可运行画布。*

## 1. 推理模式

`agent` / `worker` / `supervisor` / AutoGen Tool Agent 等 agent 类节点，
都可以在右侧属性面板里单独选择推理策略，保存后写入 `agent.json` 的 `params.mode`。

| 模式 | 行为 | 适合 |
| --- | --- | --- |
| `react` | 思考 → 调工具 → 观察，循环到能给出答案 | 需要外部工具、检索 |
| `plan_execute` | 先列计划，再逐步执行，最后汇总 | 多步骤、可分解任务 |
| `goal` | 围绕目标反复推进，每轮自评达成度，未达成继续 | 长程目标、创作、研究 |
| `reflexion` | 先出一版，自我批判后重写 | 对质量要求高的产出 |
| `tool_call` | 只做一轮工具调用，快、便宜 | 简单查询 |
| `simple` | 单次推理，不循环、不用工具 | 分类、摘要、直接回答 |

在画布顶部还可以选择「当前画布的默认模式」；**新建 agent 节点**会采用该默认值。
注意：从顶部下拉切换模式会直接按该模式生成一套节点模板并替换当前画布内容（可用 `Ctrl+Z` 撤销）。
切换到新模板前请先保存或备份需要保留的画布。

## 2. 多 Agent 组织关系

在 agent 节点的属性面板里指定「上级」「下级」「平级」。改一边另一端会自动同步：
给 A 勾选 B 为上级，B 的下级列表就会出现 A。

![Agent 组织关系属性](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/07-agent-org.png)

*图 2 · Agent 节点属性：模型、上级/下级/平级和推理模式在同一处配置。*

**组织关系只表达组织与调度，不改变画布上的数据连线。** 数据怎么流仍由节点之间的边决定。

运行时这些关系会注入节点上下文，代码里可直接使用：

```python
ctx.superior          # 我的上级 agent 名字
ctx.subordinates      # 我的下级 agent 名字列表
ctx.peers             # 平级 agent 名字列表
ctx.delegate("名字", 任务)   # 把活派给某个 agent，等它返回结果
```

`supervisor` 节点的默认模板会遍历 `ctx.subordinates` 逐个 `delegate` 再汇总，
所以「supervisor + 若干 worker + 勾好上下级」就能跑出分层协作。

## 3. 节点级模型与可靠性

### 节点级模型

右键 agent 节点 →「配置模型 / API Key」，可为该 agent 单独指定服务商、Base URL、模型名和 Key。
优先级是：**节点级 > 画布级 > 全局模型配置**。

Key 加密保存在本机 `agent_models` 表，运行时以 `MINEAGENT_KEY_<节点ID>` 环境变量注入子进程，
不会出现在 `agent.json` 或任何生成项目文件中。

### 执行可靠性

每个节点的属性面板都有一组「可靠性」开关：

- 单节点超时（0 表示不限）
- 失败重试次数与重试退避
- 每分钟调用上限（限流）
- 失败策略（阻断流程 / 走 error 连线等）
- 执行沙箱
- 工具调用幂等

它们不是画布上的节点，而是节点属性。原因在于：重试、超时、限流是「怎么跑」的执行约束，
做成节点会诱导用户把控制流当业务流。生成代码中由统一执行包装处理：超时、仅对网络/限流/超时类错误重试、
超过每分钟上限就等待。

### 错误出口

每个节点右下角有红色错误端口，从这里拖出的边是红色虚线「错误」边。

- 节点失败且接了错误边 → 走错误分支继续；
- 没有错误边 → 中断整条流程；
- 失败策略选「走 error 连线」时，原生模式会生成 `conditional_edges` 做分流。

红色错误端口、可靠性分组在 [画布与节点](canvas.md) 的节点详情截图中也能看到。

## 4. Super-agent：Router + Worker 双层

`super_agent` 模式模板参考 [DeepSeek Super-agent](https://github.com/deepseek-ai/dsh-superagent-prototype) 的双层结构：

```text
input → Router（主管）→ Worker A ┐
                      → Worker B ┴→ 汇总 → output
```

Router 层（`supervisor` 节点）可用 `ctx.delegate_many` 把任务并行派给多个 Worker：

```python
results = ctx.delegate_many(
    [(name, ctx.text) for name in ctx.subordinates],
    max_workers=4, timeout=180,
)
```

- 多个 Worker 用线程池并行跑，互不阻塞；
- 单个 Worker 失败不会拖垮整体，失败项会整理进最终提示，由 Router 决定重试或降级；
- 派发/完成有 `delegate_start` / `delegate_done` 事件，画布上能看到谁在跑。

**能力边界**：

| 运行模式 | 并行派发 | 说明 |
| --- | --- | --- |
| 零依赖预览（runner） | 完整支持 | `delegate_many` 真并行 |
| 原生运行（agent.py） | 结构上并行 | LangGraph 会把 Router 的多个后继并行执行；但 Router 内部暂不做「拆任务 + 定向派发」，Worker 拿到的是同一份输入 |

预览模式能验证完整的 Router/Worker 语义；原生模式目前表达的是「并行分支 + 汇总」。
要做到原生模式也定向派发，需要 LangGraph 的 `Send` API 或 map-reduce 模式，属于后续工作。
常驻调度（Router 7×24 监听 IM / GitHub 事件、Watchdog 自恢复）属于服务层，
目前只预留并发、超时、断点续跑等配置项，事件源接入尚未实现。

## 5. 节点级模型的配置位置

| 层级 | 入口 | 影响范围 |
| --- | --- | --- |
| 节点级 | 右键 agent → 配置模型 / API Key | 只影响这一个 agent |
| 画布级 | 顶部「画布配置」→ 对话模型 | 只影响这张画布 |
| 全局 | 用户中心 → 模型配置 | 整个项目默认值 |
| 项目文件 | `projects/<画布>/.env` | 脱离网页独立运行时使用 |

更完整的模型接入、密钥存储和测试连接见 [模型与数据层](knowledge-and-data.md)。

## 继续阅读

- [支持的框架与 33 种模式](../reference/frameworks.md)：每个框架有哪些模式、每个模式生成什么节点。
- [节点运行时 SDK](../reference/runtime-sdk.md)：`ctx.agent`、`ctx.delegate` 等方法。
- [运行与代码生成](run-and-codegen.md)：两种运行路径的差异。
