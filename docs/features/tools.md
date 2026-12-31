# 工具预设与 Jev

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

拖一个 `tool` 节点到画布，在「节点详情」里选预设，参数和代码就会一起填好。
当前共 **77 个工具预设**，每个预设都有两份实现：

- `preview`：零依赖预览用，实现为 `run(ctx)`；
- `native`：生成 `agent.py` 用，实现为对应框架的 `@tool` 函数体。

![节点面板](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/04-node-picker.png)

*图 1 · 在画布上右键打开节点面板；添加 `tool` 节点后，于右侧节点详情选择工具预设。*

## 1. 网络与搜索（21）

| 预设 | 作用 |
| --- | --- |
| `web_search` | 用 DuckDuckGo 搜索并返回前几条结果摘要（依赖 `ddgs`） |
| `http_get` | 抓取一个 URL 的文本（只读，超时 20 秒） |
| `http_post` | 向一个 URL POST JSON，返回响应文本 |
| `web_fetch` | 抓取一个 URL 的正文文本（前 8000 字） |
| `scrape_links` | 抓取页面并提取所有链接（含锚文本），可按关键词过滤 |
| `jina_reader` | 用 Jina Reader 把任意 URL 转成干净 Markdown（免费额度） |
| `wikipedia` | 查维基百科词条摘要（免费、无需 key） |
| `arxiv` | 按关键词搜 arXiv 论文，返回标题、作者、摘要和链接 |
| `pubmed` | 查 PubMed 医学文献摘要（NCBI 公共接口） |
| `rss_feed` | 读取 RSS / Atom 源的最新条目 |
| `github_api` | 查仓库 / issue / PR / 用户（有 token 可提高额度） |
| `dns_lookup` | 查域名的 A / AAAA / MX / TXT 记录 |
| `ip_info` | 查 IP 的国家、地区、ISP |
| `open_meteo` | 查城市当前天气与未来三天预报 |
| `webhook_send` | 向任意 Webhook 发消息（Slack / 飞书 / 钉钉 / Discord 通用） |
| `tavily_search` | Tavily 深度搜索，带来源摘要（需 `TAVILY_API_KEY`） |
| `keenable_search` | Keenable 网页搜索，返回标题、链接和摘要（需 `KEENABLE_API_KEY`） |
| `firecrawl_search` | Firecrawl 网页搜索，返回标题、链接和摘要（可选 `FIRECRAWL_API_KEY`，无 key 时受 Firecrawl 的额度和网络限制） |
| `tinyfish_search` | TinySearch 网页搜索，返回标题、链接、摘要和日期（需 `TINYFISH_API_KEY`；可选地区、语言） |
| `serper_search` | Serper.dev 的 Google 搜索结果（需 `SERPER_API_KEY`） |
| `agent_nexus_discover` | Agent Nexus 服务发现：按需求查找 API / MCP Server / CLI，返回调用入口、认证方式、健康状态与可靠性信息 |

### TinySearch 网页搜索

`tinyfish_search` 是 TinyFish **TinySearch** 的预设。TinySearch 是面向 Agent 的网页搜索 API，返回结构化的标题、链接和摘要，适合需要实时网页来源的检索节点。

#### 启用与密钥

1. 在 [TinyFish 控制台](https://agent.tinyfish.ai/api-keys) 创建 API Key。
2. 在项目 `.env` 或运行环境中设置 `TINYFISH_API_KEY`；生成的 `agent.py` 只读这个环境变量。
3. 在画布上预览时，也可以在节点详情里临时填写 `API Key` 参数；它只用于预览，不会写入生成代码。

没有 Key 时预设会直接返回配置提示，不发送请求。Key 中含空格、换行或非 ASCII 字符时会在发送前被拒绝，错误信息不会回显 Key。

#### 参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `query` | 必填 | 查询词。会去除首尾空白，超过 2000 个字符时截断。 |
| `max_results` | `5` | 返回条数，范围 1～10。TinySearch 没有结果数量参数，这里由 MineAgent 在客户端截取。 |
| `location` | 空 | 地区国家代码，如 `US`、`GB`；只传非空值。只填地区时，TinySearch 会自动推断常见配对的 `language`。 |
| `language` | 空 | 结果语言代码，如 `en`、`fr`；只传非空值。只填语言时，TinySearch 会自动推断常见配对的 `location`。 |

`location` 和 `language` 都不填时，TinySearch 默认按 **US / 英文** 搜索；只填其中一个时，另一个由 TinySearch 自动推断。

#### 请求与输出

预设发送 `GET https://api.search.tinyfish.ai/?query=...`，查询和可选地区/语言放在 URL 参数中，超时 30 秒。请求头包括：

- `X-API-Key`：通过环境变量或预览参数取得的 Key；
- `Accept: application/json`；
- `X-TF-Client-Name: MineAgent`：声明来源应用，不包含用户数据。

响应从 `results` 读取，每条结果输出为：

```text
### 标题（2026-12-01）
最多 300 字的摘要
- 来源：https://example.com/page
```

没有 `url` 的结果会被跳过；`date` 是可选字段，只有接口返回时才显示。没有有效结果时返回「没有结果」。

#### 错误与限制

| 情况 | 预设行为 |
| --- | --- |
| 无 Key | 返回 `需要 TINYFISH_API_KEY`，不发送请求 |
| Key 含非法字符 | 直接提示重新复制 Key，不发送请求，也不回显该值 |
| 401 | 提示 Key 不对或失效，检查 `TINYFISH_API_KEY` |
| 402 | 提示额度用完，去 TinyFish 查看用量 |
| 429 | 提示被限流、稍后再试 |
| 其它 HTTP 错误 | 返回状态码和服务端错误消息 |
| 网络错误、读超时、断流、非 JSON | 返回中文错误提示或异常类型，不把原始异常直接抛出 |

注意：TinySearch 的 429 既可能表示每分钟请求过多，也可能表示 Hobby 计划当日免费额度已用完；可以稍后重试，也要检查账户额度。

#### 隐私

查询会交给 TinyFish 的第三方服务处理。TinyFish 披露其可能记录查询并用于改进服务，请避免在查询中放入 API Key、密码、个人隐私或未脱敏业务资料。数据处理方式见 [TinyFish 隐私政策](https://www.tinyfish.ai/privacy-policy)。

### Agent Nexus 服务发现

`agent_nexus_discover` 按自然语言需求，从 Agent Nexus 目录查找可用的 API、MCP Server 与 CLI 工具。它返回候选服务的调用入口和认证方式，是一个**服务发现**工具，不会代替你调用候选服务。

#### 启用与 Key

- 可免 Key 使用。Agent Nexus 当前公开接口提示：匿名层为 **100 次/天/IP**，免费 Key 为 **1,000 次/天**；额度由第三方调整，以其当前页面为准。
- 可选设置 `AGENT_NEXUS_API_KEY`；画布预览时也可以填写节点的 `API Key` 参数。该参数只用于预览，生成的 `agent.py` 只读环境变量。
- 没有 Key 也可以正常搜索；Key 中含空格、换行或非 ASCII 字符时会在发送前被拒绝，错误信息不会回显该值。

#### 参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `query` | 必填 | 自然语言需求描述，例如 `send transactional email`。 |
| `limit` | `5` | 返回条数，范围 1～20。preview 与生成的 native 代码都会使用画布上的值。 |
| `api_key` | 空 | 仅预览使用的可选 Key；native 只读 `AGENT_NEXUS_API_KEY`。 |

#### 请求与输出

预设发送 `GET https://agentnexus.app/api/public/discover?need=...&limit=...`，超时 25 秒。请求头包括：

- `User-Agent: MineAgent/1.0`；
- `Accept: application/json`；
- 有 Key 时带 `x-api-key`。

每个匹配服务会输出名称、类别、摘要、Endpoint、Auth 和 Docs，以及来自 Agent Nexus 的健康与可靠性信息：

```text
1. Example API (api) [up, reliability 78, verified=false]
   Send an example request.
   Checked: 2026-12-31T00:00:00Z
   Endpoint: https://api.example.com/send
   Auth: API key header
   Docs: https://docs.example.com/
```

这些字段的含义：

- **current_health / status**：Agent Nexus 最近一次探测的状态；
- **checked_at / last_probe_at**：探测时间，预设会显示为 `Checked`；
- **trust.reliability_score**：基于历史探测和报告得到的 0～100 分；
- **trust.verified**：Agent Nexus 的验证标记；预设会显式显示 `verified=true/false`，缺失时不显示。

这些值和评分都是 **Agent Nexus 的第三方观测**，不代表 MineAgent 的验证，也不保证具体调用一定成功或安全。调用返回的第三方服务前，请自行核对官方文档、权限范围、认证要求与当前健康时间。预设只展示上述摘要，不包含完整证据明细。

#### 错误与限制

| 情况 | 预设行为 |
| --- | --- |
| 空需求 | 返回需要描述需求的提示，不发送请求 |
| Key 含非法 header 字符 | 直接提示重新复制，不发送请求，也不回显 Key |
| 401 / 403 | 返回状态码与服务端消息，并提示检查 `AGENT_NEXUS_API_KEY` |
| 429 | 返回状态码、服务端消息，并提示可能请求过多或额度用完 |
| 5xx | 返回状态码、服务端消息，并提示服务暂时不可用 |
| 网络错误、读超时、断流、非 JSON | 返回中文错误提示或异常类型，不直接抛异常 |
| 返回不是 JSON 对象 / 无匹配 | 分别返回格式异常提示或「未找到匹配…的服务」 |

#### 隐私

需求描述（以及配置的 Key）会发送给 **Agent Nexus 的第三方服务** `agentnexus.app`。不要发送 API Key、密码、个人隐私或未脱敏业务资料。
Agent Nexus 的隐私说明见 [Privacy Notice](https://agentnexus.app/privacy)，条款见 [Terms & Conditions](https://agentnexus.app/terms)。

## 2. 文件与目录（8）

| 预设 | 作用 |
| --- | --- |
| `read_file` | 读取项目目录内的文本文件（默认 8000 字） |
| `read` | 按行读取项目内文本文件，支持 offset / limit |
| `write` | 把内容写入项目内文件（自动建目录） |
| `edit` | 把文件里的 old 文本替换为 new（只替换第一处） |
| `glob` | 按 glob 模式列出项目内文件 |
| `grep` | 用正则搜索项目内文件内容，返回路径、行号和命中行 |
| `working_directory` | 不带参数返回当前目录；带参数则切换 |
| `read_image` | 返回图片的文件大小与路径（不加载像素） |

## 3. 命令与代码（5）

| 预设 | 作用 |
| --- | --- |
| `pwsh` | 在本机执行一条 PowerShell 命令 |
| `bash` | 在本机执行一条 shell 命令（Windows 走 cmd，其他走 bash） |
| `python_repl` | 在子进程里跑一段 Python，返回 stdout / stderr |
| `workflow` | 执行项目内 `workflows/<name>.py` 的 `run()` |
| `calculator` | 安全地计算四则运算表达式（不执行任意代码） |

## 4. 数据与文本处理（12）

| 预设 | 作用 |
| --- | --- |
| `sql_query` | 对项目内的 SQLite 执行只读查询 |
| `csv_query` | 把 CSV 当表查：列筛选、排序、取前 N 行 |
| `json_query` | 从 JSON 文本里按 `a.b.0.c` 路径取值 |
| `regex_extract` | 用正则从文本里抽出所有匹配（可只取第一个分组） |
| `hash_text` | 算 md5 / sha1 / sha256，用于校验与去重 |
| `base64_codec` | Base64 编码/解码（支持 URL-safe） |
| `uuid_gen` | 生成指定数量的 UUID4 |
| `diff_text` | 比较两段文本，输出逐行差异 |
| `markdown_to_html` | 把 Markdown 渲染成 HTML 片段 |
| `html_to_text` | 去掉标签、脚本和样式，只留可读正文 |
| `pdf_extract` | 从 PDF 抽取文本（需 `pypdf`） |
| `docx_extract` | 从 `.docx` 抽取段落文本（需 `python-docx`） |

## 5. Office 文档（3）

都需要本机安装 LibreOffice（`soffice`）：

| 预设 | 作用 |
| --- | --- |
| `office_convert` | 用 LibreOffice 把文档转成 PDF |
| `office_render` | 用 LibreOffice 把文档渲染成 PNG |
| `office_recalculate` | 重算表格公式并另存 |

## 6. 知识与检索（2）

| 预设 | 作用 |
| --- | --- |
| `knowledge_search` | 从项目 `skills/docs/outputs` 里召回片段（预览模式） |
| `skill` | 从项目 `skills/` 目录读取指定技能文件 |

## 7. 多 Agent 协作（5）

| 预设 | 作用 |
| --- | --- |
| `subagent` | 用项目的大模型独立跑一个子任务，返回结果 |
| `list_agents` | 从 `agent.json` 里读出画布上的 agent 节点 |
| `send_message` | 把消息追加到 `.agents/<name>.inbox.jsonl` |
| `wait_agent` | 轮询 `.agents/<name>.outbox.jsonl`，返回最后一条输出 |
| `interrupt_agent` | 写 `.agents/<name>.cancel` 标记，请求目标 agent 停止 |

## 8. 团队任务（4）

基于项目内 `.team.db`：

| 预设 | 作用 |
| --- | --- |
| `team_task_create` | 插入一条任务，返回 id |
| `team_task_get` | 按 id 读取任务 |
| `team_task_list` | 列出任务，可按状态过滤 |
| `team_task_update` | 更新任务状态或负责人 |

## 9. 目标与交付（5）

| 预设 | 作用 |
| --- | --- |
| `todo_write` | 把待办列表写到项目根目录 `TODO.md` |
| `create_goal` | 把目标写进 `.goal.json` |
| `get_goal` | 读取 `.goal.json` 的对象与状态 |
| `update_goal` | 更新目标状态并追加历史记录 |
| `present` | 把产物路径登记到 `.presented.json` |

## 10. 会话与调度（6）

| 预设 | 作用 |
| --- | --- |
| `session_search` | 在 `.sessions.jsonl` 里按关键词搜索 |
| `session_trace` | 按 `session_id` 取出一次会话的全部记录 |
| `schedule_create` | 把定时任务写进 `.schedules.json`（装 crontab 后生效） |
| `schedule_list` | 返回 `.schedules.json` 的内容 |
| `schedule_edit` | 修改指定定时任务的 cron 或命令 |
| `schedule_view` | 查看单个定时任务配置 |

## 11. 交互与审批（2）

| 预设 | 作用 |
| --- | --- |
| `ask_user_question` | 在命令行里向用户提问并返回回答；非交互环境返回提示 |
| `propose_action` | 把动作写进 `.actions.json` 等待审批 |

## 12. 其他（4）

| 预设 | 作用 |
| --- | --- |
| `ralph` | 反复调用模型直到自评完成，返回最后一轮结果 |
| `current_time` | 返回服务器当前时间（ISO 格式） |
| `load_workspace_dependencies` | 返回 Python 解释器和 site-packages 路径 |
| `wolfram_alpha` | 数学 / 知识计算（需 `WOLFRAM_APP_ID`） |

## 13. 密钥与第三方数据政策

需要 key 的预设（Tavily / Serper.dev / Keenable / TinySearch / WolframAlpha / GitHub 等），
key 统一填在项目 `.env`。节点参数里的「API Key」只在**预览**时生效，生成的 `agent.py` 只读环境变量。

- **Keenable**：`KEENABLE_API_KEY` 必填，申请见 [Keenable 控制台](https://app.keenable.ai/console/api-keys)。
  计费与免费额度以官方说明为准；未配置 key 的免 key 通道按 IP 限流，本预设不走这条路。
  Keenable 默认会记录查询、结果、IP 和 user agent，只有 Enterprise 零留存组织例外，
  数据政策见 [Keenable 数据隐私](https://docs.keenable.ai/data-privacy)。
- **TinySearch**：`TINYFISH_API_KEY` 必填，在 [TinyFish 控制台](https://agent.tinyfish.ai/api-keys) 创建。
  地区和语言都不填时按 US、英文搜索。请求会带一个固定的 `X-TF-Client-Name: MineAgent` 头，只标明来源应用，不含用户信息。
  查询由 TinyFish 处理；TinyFish 披露可能记录查询并用于改进服务，不要发送敏感信息。数据政策见 [TinyFish 隐私政策](https://www.tinyfish.ai/privacy-policy)。
- **Agent Nexus**：`AGENT_NEXUS_API_KEY` 可选。免 Key 也能用，Key 用于提高额度；查询需求及可选的 Key 会发送给 `agentnexus.app`。
  健康状态与可靠性评分由 Agent Nexus 提供，是第三方观测，不保证调用成功；数据政策见 [Agent Nexus Privacy Notice](https://agentnexus.app/privacy)。
- **Tavily / Serper.dev / WolframAlpha**：同样会记录各自的请求，请按各家隐私政策使用。
- 在画布上保存 key 不会写进生成代码；不要把真实 `.env` 提交到 git。

## 14. 意图识别可以接 Jev（System One）

意图路由这类「模糊 if」交给生成式模型写 JSON 再解析，既贵又容易跑偏。
可以换成 [Jev](https://docs.typesafe.ai/)（TypeSafe 的 System One 模型）：它不生成文本，
只回答选择题 / 判断题 / 打分题，直接返回结构化答案与概率。

`intent_recognizer` 节点已经内置：

```python
resp = ctx.judge(
    {"message": ctx.text},
    {
        "intent": {"type": "choice", "instructions": "属于哪个意图？",
                   "criteria": {"咨询": None, "任务执行": None, "投诉": None}},
        "needs_tool": {"type": "noul", "instructions": "需要调外部工具吗？"},
        "effort": {"type": "score", "instructions": "处理量级",
                   "criteria": ["一句话", "几步", "要检索", "要拆多轮"]},
    },
)
# 返回示例
# {"answers": {"intent": {"choice": "投诉", "confidence": 0.93, "probabilities": {...}},
#              "needs_tool": {"noul": 0.88},
#              "effort": {"score": 2.1}}, "model": "jev-1.13.0", ...}
```

### 启用方式

| 需要 | 设置 |
| --- | --- |
| API Key | 环境变量 `TYPESAFE_API_KEY`，或项目 `.env` 里写 `TYPESAFE_API_KEY=sk-...` |
| 自定义网关 | `JEV_ENDPOINT`（官方端点 `https://api.typesafe.ai/v1/systemone` 在部分地区可能返回 451） |
| 模型版本 | `JEV_MODEL`（默认 `jev-latest`；线上建议钉具体版本如 `jev-1.13.0`） |

**没配也能用**：`ctx.judge()` 在缺 key、401、429、451、连接失败时抛 `JudgeUnavailable`，
节点会自动回退到普通对话模型判断，结果里的 `engine` 字段标明用了 `jev` 还是 `llm`。
只有 422 这类请求本身写错的情况才会真正报错。

## 15. 如何新增工具预设

1. 在 `backend/app/tool_presets_ext.py` 用 `_add(...)` 注册名称、label、description、`args`、`params`；
2. 同时提供 `preview` 和 `native` 两份实现，行为保持一致；
3. native 里用 `__PARAM_<KEY>__` 占位，由 codegen 写入画布上的参数；
4. 密钥只从环境变量读，不要把明文 key 放进生成代码；
5. 更新 README、`tools/test_tool_presets.py` 与预设计数脚本。

## 继续阅读

- [画布与节点](canvas.md)：如何添加工具节点。
- [节点运行时 SDK](../reference/runtime-sdk.md)：工具函数可用的上下文和常用 `ctx` 能力。
