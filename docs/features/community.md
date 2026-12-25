# 社区模板：分享与加载

[← 返回文档首页](../README.md) · [项目 README](../../README.md)

画布可以像配置文件一样分享：把作品提交成社区模板，别人在应用里一键加载成新画布。
入口都在右上角「👤 用户中心」下拉菜单：**GitHub 账户 / 模型配置 / 公共模板 / 上传模板**。

![用户中心下拉](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/13-user-center.png)

*图 1 · 用户中心下拉（历史截图）：从这里进入账户、模型和模板功能；当前版本的上传模板也在同一菜单中。*

## 1. 上传自己的模板

在用户中心选择「上传模板」，或在已有画布上准备保存时，填写：

- 模板名称、描述、标签、署名；
- 要上传的当前画布与生成项目白名单文件。

提交后，后端调用 GitHub API 自动完成：

1. fork 模板仓库；
2. 新建分支；
3. 提交模板文件；
4. 创建 Pull Request。

之后由模板仓库维护者审阅合并。

![上传为社区模板](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/16-upload.png)

*图 2 · 上传模板对话框：填写名称、描述、标签、署名，并预览将提交的内容。*

## 2. 加载公共模板

用户中心 →「公共模板」会列出配置仓库 `templates/` 目录下的模板。
点击「加载」会自动新建一张画布，把节点、连线、参数和代码一起下载进来。

![公共模板和连接配置](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/15-community.png)

*图 3 · 社区模板面板：GitHub 登录状态、模板仓库/分支/目录、OAuth 配置和可加载模板列表。*

模板仓库需要以下信息：

| 配置 | 示例 / 说明 |
| --- | --- |
| 模板仓库 | `owner/repo` |
| 分支 | 例如 `main` |
| 模板目录 | 默认 `templates` |
| OAuth Client ID / Secret | GitHub OAuth App 的凭据 |
| 回调地址 | `http://127.0.0.1:8000/api/github/callback`（页面也会显示当前地址） |

## 3. 连接 GitHub

入口：用户中心 →「GitHub 账户」。填写模板仓库和 OAuth App 的 Client ID / Secret，
点「连接 GitHub」跳转授权（社区模板使用 `public_repo` + `read:user`），回调后 token 加密保存在本机。

![GitHub 账户配置](https://cdn.jsdelivr.net/gh/YT-Proteus-bot/MineAgent@a12ed1d713bd48a935d5ff0dbcdc9aeb0a505a72/docs/screenshots/14-github.png)

*图 4 · GitHub 账户/OAuth App 的配置界面。*

> 私有仓库的源码扫描需要额外授权 `repo`；它和社区模板的公开仓库授权是两件事。

## 4. 会上传什么、不会上传什么

**会上传**：

- `templates/<slug>/meta.json`
- 脱敏后的 `canvas.json`
- `project/` 下的白名单文件：`agent.py`、`agent.json`、`config.json`、README、requirements、run 脚本、skills 等

**不会上传**：

- 任何 API Key、`api_key_cipher`、OAuth token、`.env`
- 本机背景图路径
- 其它未在白名单中的项目文件

发布前会统一递归剔除敏感内容，`config.json` 里的 `api_key_env` 会重置为 `MINEAGENT_API_KEY`。
模板仓库需要是**公开仓库**；第一次上传前先初始化仓库 README。

## 5. 安全提醒

- 上传前检查画布名称、节点说明和提示词里是否含客户信息或内部资料；自动脱敏只覆盖字段，不会判断文本语义。
- 不要把 OAuth Client Secret 提交到 git，它保存在本机加密存储中。
- 社区模板来源是第三方贡献，加载后请先看节点代码和工具权限，再点击运行。

## 继续阅读

- [AI 助手与架构还原](assistant.md)：从 GitHub 源码扫描架构是另一种能力，不等同于加载模板。
- [常见问题](../faq.md)：端口或 OAuth 回调失败时先检查回调地址与端口是否一致。
