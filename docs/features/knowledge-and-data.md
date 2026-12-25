# 模型与数据层

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

MineAgent 把「用哪个模型」和「数据放在哪」分开配置：

- **模型**放在右上角「画布配置」：对话模型、向量检索模型、重排模型。
- **数据**放在顶部「数据中台」：数据源、向量库、数据集、外部接入。

这样切换向量库或数据库只改配置，节点代码里的 `ctx.vector_search(...)`、`ctx.query_data(...)` 不用改。
所有配置都属于**当前画布**，不同画布互不影响。

![数据中台：数据源](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/21-data-hub-sources.png)

*图 1 · 数据中台「数据源」页：已经接入的数据库会列在这里，可新建、编辑、删除、设为默认。*

![数据中台：数据集](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/22-data-hub-datasets.png)

*图 2 · 「数据集」页：把数据源里的表或 SQL 查询登记成逻辑名，节点里直接按逻辑名取数。*

## 1. 数据中台的四个页签

| 页签 | 管什么 | 节点里的用法 |
| --- | --- | --- |
| **数据源** | 业务库、文档库、图库、缓存、时序库的连接与密钥 | `ctx.query_data()` / `ctx.write_data()` / `ctx.data_tables()` |
| **向量库** | 存向量与原文，按相似度检索；建库和查询必须是同一个 | `ctx.vector_upsert()` / `ctx.vector_search()` |
| **数据集** | 把数据源中的表或 SQL 注册成稳定逻辑名（例如 `orders`） | `ctx.data.query("orders")` 或对应数据节点 |
| **外部接入** | HTTP 数据集 API / 自定义 SDK / JDBC / S3 兼容等外部数据平台 | 编译为生成项目的 `integrations.json` 和 `integrations/data_client.py` |

「数据源」页右上角 `+ 新建` 可添加连接；每个连接可以设为默认，节点参数留空时跟随默认。
密钥字段单独加密存，列表和接口只回显掩码。

## 2. 模型配置的四个层级

从高到低：

1. **节点级**：右键 agent 节点 →「配置模型 / API Key」，只影响该节点；
2. **画布级**：顶部「画布配置」→ 对话模型 / 向量检索模型 / 重排模型，只影响当前画布；
3. **全局**：用户中心 → 模型配置，作为整个项目默认值；
4. **项目文件**：`projects/<画布>/.env` 写 `MINEAGENT_API_KEY=...`，用于脱离网页独立运行。

填好 Base URL 和 Key 后可点「测试连接」。模型名支持点 `⟳ 获取列表` 调服务商 `/v1/models` 拉取候选，
也可以自由手填。

常见服务商预设内置在界面中（DeepSeek 是默认、OpenAI、通义、智谱、Moonshot、Ollama、自定义 OpenAI 兼容地址等）。

**密钥存储**：全局和画布密钥加密存在本机 `backend/data/mineagent.db`，接口只回显 `sk-****abcd`；
节点级 Key 存在 `agent_models` 表，运行时以 `MINEAGENT_KEY_<节点ID>` 注入。
生成项目中的 `config.json` 只保存地址、模型名和环境变量名，不保存密钥明文。

## 3. 向量模型 vs 重排模型

两者解决不同问题：

- **向量模型（Embedding）** 决定「能不能找得到」：把文本压成向量，在同一向量空间做近似检索。
  建库与查询必须用同一个模型。
- **重排模型（Rerank）** 决定「排得准不准」：拿到召回的候选（例如 20 条）后，把 query 和每条候选一起过 cross-encoder，
  逐条打相关性分，再取前几名。它只在查询时用，不影响索引，可随时更换。

典型链路：

```text
切分 → 向量化 → 入库 → 检索（向量模型 + 向量库）→ 重排（重排模型）→ 拼上下文
```

只配向量模型也能跑通；如果 top1 经常不是最佳答案，加一层重排收益最明显。

![重排模型配置](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/18-rerank-model.png)

*图 3 · 画布配置里的「重排模型」页签：选择厂商并填写连接配置。*

## 4. 内置清单

| 类别 | 规模 | 覆盖 |
| --- | --- | --- |
| 向量模型 | 38 家 | OpenAI、Azure、通义、智谱、硅基流动、火山、混元、千帆、百川、MiniMax、Cohere、Jina、Voyage、Gemini、Mistral、Together、Fireworks、DeepInfra、Nebius、Nomic、Mixedbread、Upstage、Snowflake、Vertex、Bedrock，以及 Ollama / TEI / vLLM / LM Studio / Xinference / LocalAI / FastChat、FastEmbed、sentence-transformers；模型可从服务商列表拉取或手动填写 |
| 重排模型 | 9 家 | Cohere Rerank、Jina Reranker、硅基流动（bge-reranker / Qwen3-Reranker）、阿里云百炼（gte-rerank）、Voyage AI、TEI / vLLM / Xinference 本地部署、任意 OpenAI 风格 `/rerank` 网关 |
| 向量库 | 46 个（已实现） | 内置 SQLite、sqlite-vec、Chroma、pgvector / pgvecto.rs / GaussDB、Qdrant、Milvus/Zilliz、Weaviate、LanceDB、FAISS、Elasticsearch、OpenSearch、Redis、Pinecone、DuckDB VSS、ClickHouse、Typesense、Upstash、Turbopuffer、Azure AI Search、ArangoDB、Vectara、Vespa、SurrealDB、Couchbase、Oracle、SAP HANA、Vertex AI、MySQL 家族、MongoDB Atlas、DashVector、腾讯云 VectorDB、百度向量数据库、VikingDB 等 |
| 数据源 | 48 个（已实现） | 关系型、文档型、图、KV、时序五类（详见下方） |

**数据源覆盖**：

- **关系型**：PostgreSQL、MySQL、MariaDB、SQL Server、Oracle、SQLite、ClickHouse、DuckDB、TiDB、OceanBase、GaussDB、PolarDB、Greenplum、Redshift、Snowflake、BigQuery、Databricks、Trino、Presto、Hive。
- **文档型**：MongoDB / DocumentDB、Couchbase、Firestore、ArangoDB、CouchDB。
- **图**：Neo4j、Memgraph、NebulaGraph、TigerGraph、JanusGraph、Dgraph、Apache AGE、HugeGraph、TuGraph。
- **KV**：Redis / Valkey、Memcached、etcd、DynamoDB、Cassandra、ScyllaDB、HBase。
- **时序**：InfluxDB、TimescaleDB、TDengine、Prometheus、QuestDB。

未实现的条目在下拉里禁用并标「即将支持」，不会让你配完才发现跑不起来。

## 5. 三个约定

### 配置跟着画布走

每张画布有自己的连接与模型实例，互不影响。同一类型里「设为默认」的实例会被节点默认使用；
节点参数留空就跟随它。旧版本存储在全局作用域中的记录仍可读，新记录一律属于当前画布。

### 密钥加密落库，只走环境变量

密钥字段加密存在 `providers` 表，接口只回显掩码。生成项目时 `config.json` 只写 `api_key_env` 名字
（第一个实例是 `MINEAGENT_EMB_KEY`，之后 `_2`、`_3`；Rerank / 向量库 / 数据源同理），
真实值运行时注入，不落进任何项目文件。

### 依赖懒加载

例如没安装 `chromadb` 时，对应节点不会让整个流程崩掉，而是返回可执行的提示：
`需要 chromadb → 运行 pip install chromadb`。主项目 `requirements.txt` 仍保持精简。

## 6. 节点里怎么用

```python
ctx.embed(text)                          # 单条文本 → 向量（走配置的向量模型）
ctx.embed_many(texts)                    # 批量
ctx.vector_upsert(text, metadata={})     # 写入配置的向量库
ctx.vector_search(query, top_k=4, where={"source": "faq"})
ctx.use_collection("another")            # 临时换集合
ctx.rerank(query, docs, top_k=3)         # 重排；没配模型时回退到对话模型打分
ctx.query_data("SELECT * FROM orders")   # 读数据源
ctx.write_data("INSERT INTO ...")        # 写数据源
```

节点代码不需要区分底层是 Chroma 还是 Qdrant，切换库只改配置。

## 7. 换模型必须重建索引

不同 Embedding 模型的向量维度可能不同，混用会产生无意义的相似度。
集合会记录首次入库时的维度与模型指纹；**维度不一致会直接报错**并提示重建，而不是静默返回垃圾结果。

```python
# 换模型后的正确做法
ctx.vector_store_drop("docs")   # 清空旧集合
# 再用新模型重新跑一遍 vector_indexer
```

重排模型不写索引，换它不用重建，改完下一次检索生效。

## 8. 导出的项目怎么连数据

`providers/` 会随 `runtime_sdk.py` 一起复制到 `projects/<画布>/`，所以生成项目脱离平台也能连自己的向量库：

```bash
# 1) 安装你使用的那一个库
pip install qdrant-client

# 2) 在项目 .env 填密钥（网页上配过可跳过）
MINEAGENT_VEC_KEY=your-token
MINEAGENT_RERANK_KEY=your-token

# 3) config.json 已经有连接配置，直接运行
python runner.py --input "你的问题"
```

## 9. 数据安全与排错

- 连接信息、集合名、模型名写入生成项目 `config.json`；密钥只通过环境变量注入。
- 未配置向量库时，`embedding` / `vector_indexer` / `vector_store` / `hybrid_retriever` 会回退到内置 SQLite 与哈希向量。
- 外部数据库连接失败时，先确认服务可达、端口和 TLS 要求；依赖缺失时按节点返回的安装提示安装对应厂商 SDK。
- 评测结果、运行日志和知识库配置都在本机 `backend/data/` 或项目目录中，迁移或删除前先备份。

## 继续阅读

- [知识库](knowledge.md)：文档上传、Embedding 建库与 LLM Wiki。
- [节点运行时 SDK](../reference/runtime-sdk.md)：所有 `ctx` 检索与数据方法。
- [评测与版本管理](evaluation-and-versions.md)：用数据集验证改动后的质量。
