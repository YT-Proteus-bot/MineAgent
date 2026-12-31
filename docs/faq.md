# 常见问题

[← 返回文档首页](README.md) · [项目 README](../README.md)

## 启动与界面

**端口被占用？**

```powershell
.\start.ps1 -Port 8080
```

**前端改了代码没生效？**

```powershell
.\start.ps1 -Rebuild
# 或
cd frontend
npm run build
```

开发模式用 `.\start.ps1 -Dev`：前端 Vite 5173 热更新、后端 8000。

**中文在终端里显示乱码？**

`start.ps1` 已存为 UTF-8 with BOM；如果被编辑器改存成别的编码，用 PowerShell 7 运行，
或重新执行 `.\start.ps1 -NoBrowser` 检查提示信息。运行 Python 测试时也可以设置
`$env:PYTHONIOENCODING='utf-8'`。

**页面打开但空白 / 没有节点？**

确认 `frontend/dist` 已构建；看浏览器控制台与后端日志。若首次启动没有任何画布，
MineAgent 会自动创建一张 LangChain 架构图；也可在左上画布下拉里「新增画布」。

## 模型与密钥

**运行提示「缺少模型 API Key」？**

按 [Agent 模式与多 Agent 协作](features/agents-and-modes.md) 的优先级检查：
节点级 → 画布级 → 全局模型配置；独立运行时检查项目 `.env`。也可以先用 mock 模型跑通。

**模型返回 401 / 404？**

- 401：Key 是否正确、过期或余额不足；检查是否填成了真实可用 key。
- 404：Base URL 是否包含正确的 `/v1`（例如 `https://api.deepseek.com/v1`），模型名是否与服务商一致。
- 可以点「测试连接」或「获取列表」验证。

**API Key 会出现在生成项目里吗？**

不会。`config.json` 只写 `api_key_env` 名字；运行时用环境变量注入，节点级 key 使用
`MINEAGENT_KEY_<节点ID>`。生成的 `agent.py` 也只读环境变量。

**怎么把数据彻底重置？**

删除 `backend/data/` 和 `projects/` 下的内容，再重新启动即可。
这会生成新的加密主密钥，已保存的 API Key 需要重填；**操作前请备份需要的项目和配置**。

## 画布与代码

**网页上改了代码，但项目目录里被我手改过？**

以画布为准：点保存会重新生成 `agent.py`，把画布里的代码块写回去。
想保留项目目录里的手改，先在网页上把那段同步过来，或者把节点标记为「已手改」。
建议始终在网页里编辑节点代码，或者改完不要再到网页点保存。

**切换模式后我的节点不见了？**

模式下拉会**按该模式生成标准模板并替换当前画布内容**。立即按 `Ctrl+Z` 撤销，或者切换前先保存/备份画布。

**为什么「保存」之后生成项目里没有 `nodes/` 目录？**

当前版本把每个节点编译为 `agent.py` 里的带 `═══` 标记的代码块，不再一个节点一个文件。
在网页「节点详情 → 代码逻辑」看到的就是真实代码。旧截图或旧文档如果出现 `nodes/`，属于历史版本。

**回滚了版本，为什么画布图没变？**

版本历史回滚的是生成项目的 `agent.py` 和 `VERSION`，不是数据库中的画布图快照。回滚不会重新生成代码；
回滚后若继续在网页保存，可能按当前画布重新生成代码。要保留旧版运行结果，直接运行项目或另存整个项目目录。

## 评测、知识库与数据

**评测会不会消耗模型额度？**

会。评测会真实运行当前画布，每运行一次都可能调用模型；勾选「启用 LLM 裁判」还会额外调用裁判模型。
可以先用 1 条用例、重复 1 次、关闭 LLM 裁判做验证。

**为什么换了 Embedding 模型后检索报错？**

不同模型的向量维度可能不同，集合记录了首次入库时的模型与维度。清空旧集合后用新模型重新建索引，
不要混用两个模型的向量。详见 [模型与数据层](features/knowledge-and-data.md#7-换模型必须重建索引)。

**知识库上传后为什么搜不到？**

上传只是选文件；还需要完成「保存并处理」，让系统切分、向量化并写入向量库。
之后检查当前节点/画布引用的 collection、向量模型是否与建库时一致。

**数据中台配了数据源但节点没用上？**

确认数据源属于当前画布、已设为默认，节点参数里的数据源/数据集选择正确。
「数据集」页还要把表或 SQL 注册成逻辑名，节点用逻辑名引用。

## 社区模板

**上传模板 / GitHub 登录失败？**

检查 OAuth App 的 Authorization callback URL 是否填了当前服务地址加 `/api/github/callback`，
例如 `http://127.0.0.1:8000/api/github/callback`；端口改变时回调地址也要同步。
同时确认模板仓库为公开仓库，已在应用里完成 GitHub 授权。

**加载模板安全吗？**

模板来自社区，上传时会剔除 API Key、token、`.env` 等敏感字段，但不会对提示词/说明里的业务秘密做语义识别。
加载第三方模板后先审查节点代码和工具权限，再运行。

## 工具与搜索

**TinySearch 没有 Key 能直接用吗？**

不能。`tinyfish_search` 需要 `TINYFISH_API_KEY`，在 [TinyFish 控制台](https://agent.tinyfish.ai/api-keys) 创建后写入项目 `.env` 或运行环境；
画布预览时也可以在节点的 `API Key` 参数中临时填写。没有 Key 时预设只返回提示，不发送请求。

**TinySearch 返回 401 / 402 / 429 怎么办？**

- `401`：Key 缺失、错误或已失效，检查 `TINYFISH_API_KEY`；注意不要把空格、换行或中文误复制进去。
- `402`：账户额度不足，去 TinyFish 查看用量和余额。
- `429`：可能是每分钟请求过多，也可能是 Hobby 计划当日免费额度已用完；稍后重试并检查账户额度。

**TinySearch 的 `max_results` 会改变接口返回吗？**

不会。TinySearch 没有结果数量参数，预设拿回默认一页后在本地截取 1～10 条。查询超过 2000 个字符会先截断。

**TinySearch 查询会被第三方处理吗？**

会。查询发送给 TinyFish 的 TinySearch 服务；TinyFish 披露可能记录查询并用于改进服务，因此不要放入密钥、密码、个人隐私或未脱敏业务资料。
预设只额外发送固定的 `X-TF-Client-Name: MineAgent` 头，用于标明来源应用，不含用户信息。
详见 [工具预设与 Jev](features/tools.md#tinysearch-网页搜索) 和 [TinyFish 隐私政策](https://www.tinyfish.ai/privacy-policy)。

**Agent Nexus 服务发现会直接调用找到的第三方服务吗？**

不会。`agent_nexus_discover` 只查询 Agent Nexus 目录并返回候选 API / MCP Server / CLI 的调用入口、认证方式和文档链接。
是否调用、用什么凭据调用，仍由你的 Agent 或后续节点决定。

**Agent Nexus 服务发现需要 API Key 吗？**

不需要，免 Key 即可使用。设置 `AGENT_NEXUS_API_KEY`（或预览时填写节点 `API Key`）可使用更高额度；
当前 Agent Nexus 公开接口提示匿名层为 100 次/天/IP、免费 Key 为 1,000 次/天，实际以第三方当前说明为准。
生成的 `agent.py` 只读环境变量，预览参数不会写入代码。

**Agent Nexus 的 `up`、`reliability` 和 `verified` 能当作调用保证吗？**

不能。`current_health` 是最近一次探测结果，`reliability_score` 是历史观测评分，`verified` 是 Agent Nexus 自己的标记；
它们都是第三方提供的信息，不代表 MineAgent 的验证，也不保证具体调用成功或服务安全。预设会同时显示 `verified` 和探测时间，
调用前仍应核对官方文档、权限范围与认证要求。

**查询 Agent Nexus 会把数据发给第三方吗？**

会。需求描述和可选的 Key 会发送给 `agentnexus.app`，不要放入密钥、密码、个人隐私或未脱敏业务资料。
详见 [Agent Nexus Privacy Notice](https://agentnexus.app/privacy)、[Terms & Conditions](https://agentnexus.app/terms) 和
[工具预设与 Jev](features/tools.md#agent-nexus-服务发现)。

## 文档与截图

**为什么部分截图顶栏按钮和现在不一样？**

这些是较早版本留下的截图。当前版本新增了版本、评测、数据中台、知识库等入口；
具体操作以正文和实际界面为准。新的缺失模块截图见 [docs README](README.md)。
