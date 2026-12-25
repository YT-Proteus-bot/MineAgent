# 知识库与 LLM Wiki

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

MineAgent 提供两条「让 Agent 读懂自己的资料」的路径：经典的**向量知识库**，以及把资料先整理成可读页面的 **LLM Wiki**。
知识库是全局的，不属于某一张画布；每张画布通过 collection 或节点参数引用它，所以同一份资料可以被多张画布共用。

![知识库首页](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/19-knowledge-base.png)

*图 1 · 顶部「知识库」入口：空列表直接给出三种创建方式，右上角也可以搜索已有知识库。*

## 1. 三种创建方式

| 方式 | 适合 | 入口与流程 |
| --- | --- | --- |
| **创建即用型知识库** | 大多数情况，想尽快用上 | 上传文档 → 选向量模型和向量库 → 建索引 |
| **构建自定义知识库** | 文档结构特殊，需调整分段策略 | 先选模板（空白 / General / Simple Q&A），再设置分段参数 |
| **连接外部知识库** | 已有 Dify 或其它检索服务 | 填检索地址、可选 Key 和库标识，直接查对方数据 |

### 三步创建向导

1. **选择数据源**：拖拽或选择文件，支持 TXT / MD / HTML / CSV / JSON / PDF / DOCX，单个 ≤ 30MB。
2. **文本分段与清洗**：配置分段标识符、最大长度（默认 900）、重叠长度（默认 120），再选 Embedding 模型和向量库。
3. **处理并完成**：显示建索引进度；完成后展示「文件数 · 片段数 · 向量维度」。

![知识库创建向导：文本分段与清洗](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/20-knowledge-wizard.png)

*图 2 · 第二步：分段设置、Embedding 模型、向量库、知识库名称和描述。*

**分段不是固定长度硬切**：先按分隔符切成语义段，再把小段拼到接近上限，相邻块之间留重叠，
尽量避免把一句话从中间切开。

## 2. Embedding 模型

模型厂商与协议见 [模型与数据层](knowledge-and-data.md)。内置预设里包含 BGE 全家桶
（bge-m3 / bge-large-zh-v1.5 / bge-small-zh-v1.5 等）。想纯本地跑有两条常用路线：

```powershell
# 最轻，不需要 torch；首次会下载模型
pip install fastembed        # 然后选 FastEmbed → BAAI/bge-m3

# 或者已经装了 Ollama
ollama pull bge-m3           # 然后选 Ollama → bge-m3
```

云端厂商也可能提供免费额度，具体以厂商当期政策为准。

> **Embedding 模型选定后不能随意更换**：换模型等于换向量空间，已建索引会失效。
> 更换后的正确做法见 [模型与数据层](knowledge-and-data.md#7-换模型必须重建索引)。

## 3. 外部知识库

「连接外部知识库」不占用本地存储，只保存检索配置。系统向配置的地址发送：

```http
POST <检索地址>
Content-Type: application/json
Authorization: Bearer <API Key>   # 可选

{"query": "用户的问题", "top_k": 5}
```

响应支持以下常见形态：

- `records[].segment.content`（Dify）
- `results[].content`
- `data[]` / `documents[]` / `hits[]` / `items[]`

配置的密钥通过 `Authorization: Bearer ...` 发送。

## 4. 密钥与数据边界

- 知识库的 Embedding、向量库、外部接口密钥分别加密保存。
- 管理接口只返回 `has_embedding_key: true/false`，不返回明文。
- 生成项目时只写 `api_key_env` 的名字，真实值由运行时环境变量注入。
- 知识库与画布名称等元数据保存在本机 SQLite；上传文件在知识库目录中，不进 git。

## 5. LLM Wiki：入库时就理解

传统 RAG 是「查询时做功」：入库只切块存向量，用户提问时才检索、拼接和推理。
LLM Wiki（Karpathy 的构想）反过来：**入库时先读懂并提炼成互相链接的页面，查询时直接读整页**。

MineAgent 提供两个节点：

| 节点 | 作用 |
| --- | --- |
| `wiki_ingest` | 把内容交给模型提炼标题、摘要、要点，写成一页 Markdown 到 `wiki/` |
| `wiki_query` | 列出 Wiki 页面，按字面重合粗排；命中不明确时让模型从候选里挑 |

存储就是项目里的 `wiki/` 目录，每页一个 `.md`，外加 `index.json` 记标题、摘要、互链和更新时间：

```text
wiki/
  index.json                  # 标题、摘要、互链、更新时间
  订单退款政策.md               # 摘要 + 要点 + 原文
```

好处是**可读、可编辑、可带走**：直接用编辑器改 Markdown、用 git 管版本都可以。
SDK 对应方法：`ctx.wiki_ingest` / `ctx.wiki_query` / `ctx.wiki_pages` / `ctx.wiki_read`。
`agent.py` 里的这两个节点也采用纯 Python 实现（不 import `runtime_sdk`），导出的项目仍可运行。

## 6. 常见问题

**建库时选了本地模型但很慢？** 首次下载模型会慢；之后确认模型缓存路径与磁盘空间。

**检索不到刚上传的文件？** 上传完还需完成「保存并处理」的切分与向量化；只选文件不会自动建索引。

**换了 Embedding 模型后报维度不匹配？** 这是有意的保护：清空旧集合后用新模型重新执行 `vector_indexer`，
不要混用两套向量。

**知识库能跨画布共用吗？** 能。知识库全局存在；画布通过 collection / 节点参数引用同一份索引。

## 继续阅读

- [模型与数据层](knowledge-and-data.md)：Embedding、Rerank、向量库、数据源与模型配置。
- [工具预设与 Jev](tools.md)：`rag_retriever`、`knowledge_search` 等检索入口。
- [运行与代码生成](run-and-codegen.md)：知识库能力如何随生成项目运行。
