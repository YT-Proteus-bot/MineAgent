# 节点运行时 SDK

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

写节点代码前先确认它在哪条路径运行：

| 路径 | 节点写法 | 可用的上下文 |
| --- | --- | --- |
| **零依赖预览 `runner.py`** | `def run(ctx: NodeContext):` | 下表的 `ctx.*` 能力 |
| **原生 `agent.py`** | `def xxx(state: AgentState) -> dict:` | 直接用 LangGraph / AutoGen / CrewAI 等框架 API |

`runtime_sdk.py` 会被复制到每个生成项目，预览执行不依赖平台后端或第三方框架。

## 1. 上下文与模型

```python
ctx.text / ctx.input              # 上游输出（字符串 / 原始对象）
ctx.state                         # 跨节点共享的可变字典
ctx.params                        # 节点面板里配置的参数
ctx.llm(prompt, system=...)       # 调大模型
ctx.llm_stream(...)               # 流式调模型（token 实时推到画布）
ctx.agent(task, tools, mode=...)  # 内置 agent：react / plan_execute / goal / reflexion / tool_call / simple
ctx.judge(state, questions)       # Jev 结构化判断；没配 key 会抛 JudgeUnavailable
ctx.json_prompt(...)              # 要求模型返回结构化 JSON
```

## 2. 多 Agent 与记忆

```python
ctx.superior                      # 我的上级 agent 名字
ctx.subordinates                  # 下级 agent 名字列表
ctx.peers                         # 平级 agent 名字列表
ctx.delegate(名字, 任务)           # 把任务派给某个 agent，取回结果
ctx.delegate_many([...])           # 并行派给多个 agent；单点失败不影响其它
ctx.remember() / ctx.recall() / ctx.history()
```

## 3. 网络、工具与检索

```python
ctx.http(...) / ctx.search() / ctx.fetch_text()
ctx.mcp_call(...)
ctx.skill(name, inline)           # 读 skills/*.md，或直接用内联 skill.md 内容
ctx.retrieve()                    # 按配置走向量 / 关键词 / 混合检索
ctx.embed(text) / ctx.embed_many(texts)
ctx.vector_upsert() / ctx.vector_search()
ctx.use_collection() / ctx.vector_delete() / ctx.vector_store_drop()
ctx.rerank(query, docs, top_k=3)
ctx.build_context(docs, max_chars=...)
ctx.split_text(...) / ctx.load_document(path)
```

`skill` 节点既可以把整份 `skill.md` 粘进代码，也可以在参数里填文件名，再用 `ctx.skill()` 读取 `skills/` 下的文件。

## 4. 知识、数据与文件

```python
ctx.wiki_ingest() / ctx.wiki_query() / ctx.wiki_pages() / ctx.wiki_read()
ctx.query_data() / ctx.write_data() / ctx.data_tables()   # 数据源：SQL / Cypher / Redis
ctx.exec_python() / ctx.shell()
ctx.read_file() / ctx.write_file() / ctx.query_sql()
ctx.log() / ctx.emit() / ctx.route()
```

`ctx.query_data()` 的可用语句取决于底层数据源；例如关系库是 SQL，Neo4j 是 Cypher。
来自运行面板的附件可用 `ctx.files` 与 `ctx.read_file(path)` 读取。

## 5. 代码写在哪里

- **节点详情 → 代码逻辑**：编辑该节点的代码；保存后同步到生成项目的对应代码块。
- **内置预设**：工具预设同时提供 `preview` 与 `native` 两份实现。`native` 中 `__PARAM_<KEY>__` 占位会被 codegen 替换成画布参数；密钥只从环境变量读取。
- **恢复默认模板**：对手改过的节点可以丢弃手改并重新生成默认代码。

## 6. 示例：一个最小的输入节点

```python
from runtime_sdk import NodeContext


def run(ctx: NodeContext):
    """入口：把用户输入交给下游。"""
    text = ctx.text.strip()
    if not text:
        raise ValueError("输入为空，请先在运行面板填写输入")
    ctx.log(f"收到输入：{len(text)} 字")
    return text
```

## 继续阅读

- [画布与节点](../features/canvas.md)：节点代码在画布里的编辑和保存。
- [运行与代码生成](../features/run-and-codegen.md)：预览和原生两条路径如何执行。
- [工具预设与 Jev](../features/tools.md)：工具的两套实现、密钥和 Jev 用法。
- [模型与数据层](../features/knowledge-and-data.md)：`ctx.embed`、`ctx.rerank`、`ctx.query_data` 的配置来源。
