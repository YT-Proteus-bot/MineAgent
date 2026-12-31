# 测试与维护

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

## 1. 后端与代码生成测试

以下测试使用仓库 `.venv` 中的 Python：

```powershell
# 后端接口 + 代码生成 + 真实执行（需要 mock 或真实模型 key）
.\.venv\Scripts\python.exe tools\smoke_test.py

# 框架切换 / 改名 / 删除 / 文件浏览
.\.venv\Scripts\python.exe tools\api_test.py

# 编排约束：内置规则 / 自定义规则 / 运行拦截
.\.venv\Scripts\python.exe tools\constraint_test.py

# Agent 模式 / 多 Agent 委派 / 节点级模型
.\.venv\Scripts\python.exe tools\feature_test.py

# 节点库与细粒度能力（113 节点、检索链路、SDK 能力）
.\.venv\Scripts\python.exe tools\granularity_test.py
```

## 2. 浏览器端交互测试

前端测试用 `puppeteer-core` 驱动本机 Chrome，需要先启动 MineAgent（默认 `http://127.0.0.1:8000`）：

```powershell
cd frontend
node test\ui-smoke.mjs
```

`frontend/test/` 里还有按功能拆分的检查脚本，例如：

- `tool-presets-check.mjs`、`native-code-check.mjs`、`new-node-code.mjs`；
- `assistant-check.mjs`、`chat-history-check.mjs`、`usercenter-menu-check.mjs`；
- `constraint`、`link-check`、`edge-ui-check`、`layout-check`、`route-check`、`restore-canvas-check`；
- `mode-template-check`、`models-check`、`rerank-tab-check`、`sync-ui-check`。

这些脚本多会把截图写到系统临时目录，不会修改 `docs/screenshots/`。

## 3. 工具预设与节点数量检查

```powershell
# 当前主分支有 77 个工具预设，统计脚本会按类型列出
.\.venv\Scripts\python.exe tools\count_tool_presets.py

# 工具预设的 preview / native 一致性与离线断言
.\.venv\Scripts\python.exe tools\test_tool_presets.py
```

在 Windows 控制台若出现 UnicodeEncodeError，可设置 `$env:PYTHONIOENCODING='utf-8'` 后再运行。

`tools/test_tool_presets.py` 中的 `check_tinyfish()` 使用模拟的 `urlopen`，不会真实请求 TinySearch，
覆盖请求 URL、方法、查询与地区/语言参数、请求头、结果条数截断、2000 字查询上限、
无 Key / 非法 Key 不发请求，以及 401 / 402 / 429 错误提示。完整密钥或真实搜索质量需要在本地配置
`TINYFISH_API_KEY` 后单独验证。

`check_agent_nexus()` 同样使用模拟的 `urlopen`，覆盖预设注册、免 Key 与可选 Key、`need` / `limit`
参数、preview 与 native 的条数贯通、`verified` / 探测时间输出、非法 Key、
空查询、无匹配，以及 401 / 429 / URLError / 非 JSON 的可读错误提示。不会真实请求 Agent Nexus。

## 4. mock 模型

端到端测试不需要真实 API Key：

```powershell
.\.venv\Scripts\python.exe tools\mock_llm.py --port 8012
```

然后在模型配置里使用 `http://127.0.0.1:8012/v1` 和 `mock-model`。
部分测试会真实调用该地址，请保持它运行。

## 5. 前端构建与重启

```powershell
cd frontend
npm install
npm run build

# 回到仓库根目录
.\start.ps1 -Rebuild
```

`start.ps1 -Dev` 会同时启动后端和 Vite 热更新（前端 5173，后端 8000）。

## 6. 修改代码时的回归建议

| 改动 | 至少验证 |
| --- | --- |
| 节点模板 / 代码生成 | `tools/codegen_check.py`、`tools/smoke_test.py`、`frontend/test/native-code-check.mjs` |
| 节点注册表 / 节点文档 | `tools/granularity_test.py`、`node-doc-check.mjs` |
| 工具预设 | `tools/test_tool_presets.py`、`tool-presets-check.mjs` |
| 编排约束 | `constraint_test.py`；改到前端交互时再跑 `ui-smoke.mjs` 与相关脚本 |
| UI 交互 | `ui-smoke.mjs` 和相关单项脚本 |
| README / 文档 | 本地相对链接、图片路径是否存在；GitHub 预览是否能加载图片 |

## 7. 文档维护

- 详细文档在 `docs/`，截图统一放 `docs/screenshots/`；
- README 只保留项目门面、快速开始、功能导航和必要的参考摘要；
- 新增/修改截图时保持编号主题连续，并更新对应文档的文字说明；
- 旧截图可能带旧版顶栏或旧文案；若截图内容与当前功能冲突，优先重拍或在图注中说明。

## 继续阅读

- [常见问题](../faq.md)
- [项目与生成物结构](../reference/project-layout.md)
