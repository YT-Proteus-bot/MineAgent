# 113 种节点清单

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

节点是画布上的独立、可编辑步骤。每个节点在「节点详情」中有说明、参数和代码逻辑；
悬停节点或节点面板条目会显示「概念 / 解释 / 用途 / 编码建议」。

![按关键词搜索节点](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/09-node-library.png)

*图 1 · 在节点面板搜索「检索」：RAG 的每一步都是独立节点。*

## 1. RAG 全链路

```text
索引侧：doc_loader → text_splitter → chunk_refiner → vector_indexer
查询侧：intent_recognizer → query_rewrite → query_expand → query_router
检索侧：hybrid_retriever（向量 + 关键词）→ reranker → context_builder → citation_formatter
质检侧：doc_grader → rag_evaluator
```

对应 SDK：`ctx.retrieve(mode="hybrid|vector|keyword")`、`ctx.vector_upsert/search`、
`ctx.rerank(query, docs, top_k)`、`ctx.build_context(docs, max_chars)`、`ctx.split_text()`、
`ctx.load_document()`（PDF / DOCX / Markdown / CSV）。

文档与多模态节点（`pdf_parser` / `ocr_extract` / `speech_to_text` / `image_analyzer`）依赖可选库；
未安装时节点返回可执行的安装提示，而不是让整条流程崩溃。

## 2. 13 类节点

### 输入输出

`input` 输入 · `output` 输出

每个智能体必须有一个 `input` 和一个 `output`；缺失时保存会被拦截并提示。

### 推理与决策

`llm` LLM 推理 · `agent` Agent 主体 · `prompt` 提示词模板 · `system_prompt` 系统提示词 ·
`planner` 任务规划 · `decomposer` 任务分解 · `router` 条件路由 · `reflector` 反思 ·
`critic` 评审 · `self_check` 自检 · `evaluator` 质量评估

### RAG 与检索

`intent_recognizer` 意图识别 · `slot_filler` 槽位抽取 · `query_rewrite` 查询改写 ·
`query_expand` 查询扩展 · `query_router` 查询路由 · `doc_loader` 文档加载 ·
`text_splitter` 文本切分 · `chunk_refiner` 分块精炼 · `wiki_ingest` Wiki 入库 ·
`wiki_query` Wiki 查询 · `vector_indexer` 向量入库 ·
`hybrid_retriever` 混合检索 · `bm25_search` 关键词检索 · `reranker` 重排 ·
`context_builder` 上下文拼装 · `citation_formatter` 引用标注 · `doc_grader` 相关性打分 ·
`rag_evaluator` RAG 质量评估

### 数据与存储

`dataset_reader` 数据集读取 · `db_write` 数据写入 · `kv_store` 键值存储 · `cache_lookup` 缓存查询 ·
`cache_write` 缓存写入 · `graph_query` 图关系查询

### 文档与多模态

`pdf_parser` PDF 解析 · `table_parser` 表格解析 · `ocr_extract` OCR 文字识别 ·
`image_analyzer` 图像理解 · `speech_to_text` 语音转写

### 文本加工

`translator` 翻译 · `classifier` 分类器 · `extractor` 实体抽取 · `sentiment` 情感分析 ·
`fact_checker` 事实核查 · `deduplicator` 去重 · `merger` 多路合并 · `outline_builder` 大纲生成 ·
`section_writer` 分段写作 · `polisher` 润色 · `title_generator` 标题生成

### 工具与能力

`tool` 工具 · `function` 自定义函数 · `http_request` HTTP 请求 · `web_search` 联网搜索 ·
`code_interpreter` 代码解释器 · `shell` 命令执行 · `file_io` 文件读写 · `sql_query` SQL 查询 ·
`rag_retriever` 知识库检索 · `embedding` 向量化 · `vector_store` 向量库 · `mcp_tool` MCP 工具 ·
`browser` 网页抓取 · `skill` 技能

### 记忆与状态

`memory` 记忆 · `state_store` 状态存取 · `blackboard` 黑板 · `history` 会话历史

### 流程控制

`condition` 条件判断 · `loop` 循环控制 · `join` 分支汇聚 · `delay` 延时 ·
`subgraph` 子图调用 · `human_approval` 人工审批 · `guardrail` 护栏 · `rate_limiter` 限流 ·
`circuit_breaker` 熔断 · `budget_guard` 预算控制 · `cost_tracker` 成本统计

### 观察与反馈

`observation` 观察 · `review_observation` 观察复核 · `format_observations` 观察格式化 ·
`error_handler` 错误处理 · `retry` 重试 · `fallback` 兜底

### 多智能体协作

`supervisor` 主管 · `worker` 工作者 · `group_chat` 群聊 · `handoff` 转交 ·
`debate` 辩论 · `message_bus` 消息总线

### 后处理与交付

`formatter` 格式化 · `parser` 结构化解析 · `summarizer` 摘要 · `validator` 结构校验 ·
`artifact_writer` 产物写出 · `notification` 通知推送 · `json_repair` JSON 修复 ·
`markdown_render` Markdown 渲染

### 框架专有

`langgraph_state` / `langgraph_node` / `langgraph_edge` ·
`autogen_assistant` / `autogen_user_proxy` / `autogen_group_chat` / `autogen_tool_agent` ·
`crewai_agent` / `crewai_task` / `crewai_crew` / `crewai_tool`

> 节点清单随版本演进以注册表为准；上表与当前 README 的节点分类一致。每个节点都能在画布上点开改代码，
> 没有藏在框架内部的「黑盒步骤」。

## 3. 新增节点类型

1. 在 `backend/app/node_registry.py` 的 `_DEFS` 添加一行（id、label、kind、分类、默认参数等）；
2. 在 `node_templates.py` 或 `node_templates_ext.py` 写默认 `run(ctx)` 代码；
3. 如需原生代码，在 `backend/app/codegen/native.py` 补对应生成分支；
4. 补充 `node_docs.py` 的悬停说明、README/文档和测试；
5. 前端菜单会自动出现，无需手改枚举。

## 4. 常用相关文档

- [画布与节点](../features/canvas.md)：添加、编辑、连线和自动布局。
- [节点运行时 SDK](runtime-sdk.md)：`ctx` 与节点代码写法。
- [Agent 模式与多 Agent 协作](../features/agents-and-modes.md)：推理模式与组织关系。
- [模型与数据层](../features/knowledge-and-data.md)：检索、向量库、数据源节点的配置。
