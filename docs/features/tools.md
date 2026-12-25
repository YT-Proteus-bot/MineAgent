# 工具预设与 Jev

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

拖一个 `tool` 节点到画布，在「节点详情」里选预设，参数和代码就会一起填好。
当前共 **75 个工具预设**，每个预设都有两份实现：

- `preview`：零依赖预览用，实现为 `run(ctx)`；
- `native`：生成 `agent.py` 用，实现为对应框架的 `@tool` 函数体。

![节点面板](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/04-node-picker.png)

*图 1 · 在画布上右键打开节点面板；添加 `tool` 节点后，于右侧节点详情选择工具预设。*

## 1. 网络与搜索（19）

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
| `serper_search` | Serper.dev 的 Google 搜索结果（需 `SERPER_API_KEY`） |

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

需要 key 的预设（Tavily / Serper.dev / Keenable / WolframAlpha / GitHub 等），
key 统一填在项目 `.env`。节点参数里的「API Key」只在**预览**时生效，生成的 `agent.py` 只读环境变量。

- **Keenable**：`KEENABLE_API_KEY` 必填，申请见 [Keenable 控制台](https://app.keenable.ai/console/api-keys)。
  计费与免费额度以官方说明为准；未配置 key 的免 key 通道按 IP 限流，本预设不走这条路。
  Keenable 默认会记录查询、结果、IP 和 user agent，只有 Enterprise 零留存组织例外，
  数据政策见 [Keenable 数据隐私](https://docs.keenable.ai/data-privacy)。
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
