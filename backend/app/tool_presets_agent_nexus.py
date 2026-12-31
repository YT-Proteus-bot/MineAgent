"""Agent Nexus service-discovery preset for MineAgent (stdlib only).

The catalog, health and reliability data come from Agent Nexus
(https://agentnexus.app). They are third-party observations, not guarantees.
Free quota figures follow Agent Nexus's current public API notice.
"""
from __future__ import annotations

from typing import Any, Dict

AGENT_NEXUS_PRESETS: Dict[str, Dict[str, Any]] = {
    "agent_nexus_discover": {
        "label": "Agent Nexus 服务发现",
        "description": (
            "按自然语言需求查找 Agent Nexus 收录的 API、MCP Server 与 CLI 工具，"
            "返回调用地址、认证方式、最近探测状态、探测时间和历史可靠性评分；"
            "这些是第三方观测，不保证调用成功。查询会发送给 Agent Nexus。"
            "可免 key 使用，可选配置 AGENT_NEXUS_API_KEY 提高额度（以服务方当前说明为准）。"
        ),
        "params": [
            {"key": "query", "label": "需求描述", "default": ""},
            {"key": "limit", "label": "返回条数（1-20）", "default": 5},
            {"key": "api_key", "label": "API Key（可选；预览用，生成的代码读环境变量 AGENT_NEXUS_API_KEY）", "default": ""},
        ],
        "args": "query: str",
        "preview": '''from runtime_sdk import NodeContext


def run(ctx: NodeContext):
    """Agent Nexus: discover API / MCP / CLI services by natural-language need."""
    import http.client
    import json
    import os
    import urllib.error
    import urllib.parse
    import urllib.request

    def _fail(e):
        """把 HTTP 错误翻成一句能照做的中文。"""
        try:
            detail = json.loads(e.read().decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            detail = {}
        msg = ""
        if isinstance(detail, dict):
            err = detail.get("error")
            if isinstance(err, dict):
                msg = err.get("message") or err.get("detail") or err.get("code") or ""
            elif isinstance(err, str):
                msg = err
            if not msg:
                msg = detail.get("message") or detail.get("detail") or ""
        if not isinstance(msg, str):
            msg = json.dumps(msg, ensure_ascii=False)
        if e.code in (401, 403):
            hint = "（Key 无效或无权限，检查 AGENT_NEXUS_API_KEY）"
        elif e.code == 429:
            hint = "（请求过于频繁或免费额度已用完，稍后再试）"
        elif 500 <= e.code < 600:
            hint = "（服务暂时不可用，稍后再试）"
        else:
            hint = ""
        return f"Agent Nexus 返回 {e.code}：{msg or e.reason}{hint}"

    q = (ctx.params.get("query") or ctx.text or "").strip()
    if not q:
        return "Agent Nexus 服务发现需要描述你的需求（例如：send transactional email）"
    try:
        limit = max(1, min(20, int(ctx.params.get("limit") or 5)))
    except (TypeError, ValueError):
        limit = 5
    api_key = (os.environ.get("AGENT_NEXUS_API_KEY") or ctx.params.get("api_key") or "").strip()
    if any(not ("!" <= ch <= "~") for ch in api_key):
        return "AGENT_NEXUS_API_KEY 或 API Key 参数里有空格、换行或非 ASCII 字符，重新复制一遍"
    url = "https://agentnexus.app/api/public/discover?" + urllib.parse.urlencode(
        {"need": q, "limit": limit}
    )
    headers = {"User-Agent": "MineAgent/1.0", "Accept": "application/json"}
    if api_key:
        headers["x-api-key"] = api_key
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return _fail(e)
    except urllib.error.URLError as e:
        return f"Agent Nexus 请求失败：{getattr(e, 'reason', e)}"
    except (OSError, ValueError, http.client.HTTPException) as e:  # 读超时、断流、不是 JSON
        return f"Agent Nexus 请求失败：{type(e).__name__}"

    if not isinstance(data, dict):
        return "Agent Nexus 返回格式异常：不是 JSON 对象"
    matches = data.get("matches")
    if not isinstance(matches, list):
        matches = []
    if not matches:
        return f"未找到匹配「{q}」的服务。"
    out = []
    for i, m in enumerate(matches, 1):
        if not isinstance(m, dict):
            continue
        call = m.get("call") if isinstance(m.get("call"), dict) else {}
        health = m.get("current_health") if isinstance(m.get("current_health"), dict) else {}
        trust = m.get("trust") if isinstance(m.get("trust"), dict) else {}
        status = str(health.get("status") or "unknown")
        score = trust.get("reliability_score")
        verified = trust.get("verified")
        badge = status
        if score is not None:
            badge += f", reliability {score}"
        if isinstance(verified, bool):
            badge += f", verified={'true' if verified else 'false'}"
        lines = [
            f"{i}. {m.get('name') or m.get('slug')} ({m.get('category') or ''}) [{badge}]",
            f"   {m.get('summary') or ''}",
        ]
        checked_at = health.get("checked_at") or trust.get("last_probe_at")
        if checked_at:
            lines.append(f"   Checked: {checked_at}")
        if call.get("endpoint"):
            lines.append(f"   Endpoint: {call['endpoint']}")
        if call.get("auth_mode"):
            lines.append(f"   Auth: {call['auth_mode']}")
        if call.get("docs_url"):
            lines.append(f"   Docs: {call['docs_url']}")
        out.append("\\n".join(lines))
    return "\\n\\n".join(out) or "未找到可展示的匹配服务。"
'''.strip(),
        "native": '''    import http.client
    import json
    import os
    import urllib.error
    import urllib.parse
    import urllib.request

    def _fail(e):
        \"\"\"把 HTTP 错误翻成一句能照做的中文。\"\"\"
        try:
            detail = json.loads(e.read().decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            detail = {}
        msg = ""
        if isinstance(detail, dict):
            err = detail.get("error")
            if isinstance(err, dict):
                msg = err.get("message") or err.get("detail") or err.get("code") or ""
            elif isinstance(err, str):
                msg = err
            if not msg:
                msg = detail.get("message") or detail.get("detail") or ""
        if not isinstance(msg, str):
            msg = json.dumps(msg, ensure_ascii=False)
        if e.code in (401, 403):
            hint = "（Key 无效或无权限，检查 AGENT_NEXUS_API_KEY）"
        elif e.code == 429:
            hint = "（请求过于频繁或免费额度已用完，稍后再试）"
        elif 500 <= e.code < 600:
            hint = "（服务暂时不可用，稍后再试）"
        else:
            hint = ""
        return f"Agent Nexus 返回 {e.code}：{msg or e.reason}{hint}"

    q = (query or "").strip()
    if not q:
        return "Agent Nexus 服务发现需要描述你的需求（例如：send transactional email）"
    try:
        limit = max(1, min(20, int(__PARAM_LIMIT__ or 5)))  # 由 codegen/native.py 换成画布上填的值
    except (TypeError, ValueError):
        limit = 5
    api_key = (os.environ.get("AGENT_NEXUS_API_KEY") or "").strip()
    if any(not ("!" <= ch <= "~") for ch in api_key):
        return "AGENT_NEXUS_API_KEY 里有空格、换行或非 ASCII 字符，重新复制一遍"
    url = "https://agentnexus.app/api/public/discover?" + urllib.parse.urlencode(
        {"need": q, "limit": limit}
    )
    headers = {"User-Agent": "MineAgent/1.0", "Accept": "application/json"}
    if api_key:
        headers["x-api-key"] = api_key
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return _fail(e)
    except urllib.error.URLError as e:
        return f"Agent Nexus 请求失败：{getattr(e, 'reason', e)}"
    except (OSError, ValueError, http.client.HTTPException) as e:  # 读超时、断流、不是 JSON
        return f"Agent Nexus 请求失败：{type(e).__name__}"

    if not isinstance(data, dict):
        return "Agent Nexus 返回格式异常：不是 JSON 对象"
    matches = data.get("matches")
    if not isinstance(matches, list):
        matches = []
    if not matches:
        return f"未找到匹配「{q}」的服务。"
    out = []
    for i, m in enumerate(matches, 1):
        if not isinstance(m, dict):
            continue
        call = m.get("call") if isinstance(m.get("call"), dict) else {}
        health = m.get("current_health") if isinstance(m.get("current_health"), dict) else {}
        trust = m.get("trust") if isinstance(m.get("trust"), dict) else {}
        status = str(health.get("status") or "unknown")
        score = trust.get("reliability_score")
        verified = trust.get("verified")
        badge = status
        if score is not None:
            badge += f", reliability {score}"
        if isinstance(verified, bool):
            badge += f", verified={'true' if verified else 'false'}"
        lines = [
            f"{i}. {m.get('name') or m.get('slug')} ({m.get('category') or ''}) [{badge}]",
            f"   {m.get('summary') or ''}",
        ]
        checked_at = health.get("checked_at") or trust.get("last_probe_at")
        if checked_at:
            lines.append(f"   Checked: {checked_at}")
        if call.get("endpoint"):
            lines.append(f"   Endpoint: {call['endpoint']}")
        if call.get("auth_mode"):
            lines.append(f"   Auth: {call['auth_mode']}")
        if call.get("docs_url"):
            lines.append(f"   Docs: {call['docs_url']}")
        out.append("\\n".join(lines))
    return "\\n\\n".join(out) or "未找到可展示的匹配服务。"
'''.strip("\n"),
    }
}
