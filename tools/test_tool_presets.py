"""逐个跑扩展工具，确认不是"语法对但跑不起来"。

前半段是真跑一遍预设（会联网，和 wikipedia / open_meteo 一样）；
后半段把 `urlopen` 换掉，只验请求构造、参数贯通和输出格式，不碰网络。
"""
from __future__ import annotations

import io
import json
import os
import pathlib
import sys
import traceback
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
# preview 代码里写的是 `from runtime_sdk import NodeContext`，
# 所以要把 runtime 目录也放进搜索路径
sys.path.insert(0, str(ROOT / "backend" / "app" / "runtime"))

from backend.app.tool_presets import TOOL_PRESETS  # noqa: E402

# 有 key 的搜索预设，key 统一从这些环境变量读
SEARCH_KEYS = (
    "TAVILY_API_KEY", "SERPER_API_KEY", "KEENABLE_API_KEY", "TINYFISH_API_KEY",
    "AGENT_NEXUS_API_KEY",
)


class FakeCtx:
    def __init__(self, text: str = "", params: dict | None = None):
        self.text = text
        self.params = params or {}
        self.state: dict = {}


CASES = [
    ("hash_text", "hello", {"algo": "md5"}),
    ("uuid_gen", "", {"count": 3}),
    ("base64_codec", "hello world", {"action": "encode"}),
    ("regex_extract", "a=1 b=22 c=333", {"pattern": r"\d+", "text": "a=1 b=22 c=333"}),
    ("html_to_text", "<b>hi</b><script>x</script>there", {"html": "<b>hi</b><script>x</script>there"}),
    ("markdown_to_html", "# 标题\n\n**粗**", {"text": "# 标题\n\n**粗**"}),
    ("diff_text", "x", {"old": "a\nb", "new": "a\nc"}),
    ("dns_lookup", "example.com", {"domain": "example.com"}),
    ("wikipedia", "人工智能", {"query": "人工智能", "lang": "zh"}),
    ("open_meteo", "北京", {"city": "北京"}),
    ("github_api", "repos/openai/openai-python", {"path": "repos/openai/openai-python"}),
    ("python_repl", "", {"code": "print(6*7)"}),
    # 没配 KEENABLE_API_KEY 时只返回提示，不发请求（配了会真联网）
    ("keenable_search", "MineAgent", {"query": "MineAgent"}),
    # 同上：没配 TINYFISH_API_KEY 时只返回提示
    ("tinyfish_search", "MineAgent", {"query": "MineAgent"}),
]


# --------------------------------------------------------------------------- #
# 离线校验：把 urlopen 换掉，断言请求地址 / 头部 / body / 输出格式
# --------------------------------------------------------------------------- #
class _FakeResp:
    """urlopen 的返回值只要支持 with 和 read()。"""

    def __init__(self, payload: dict):
        self._raw = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self) -> bytes:
        return self._raw


def _mocked_urlopen(seen: dict):
    """记录请求，然后返回两条假结果（第一条 snippet 超过 300 字）。"""

    def _open(req, timeout=None):
        seen["url"] = req.full_url
        seen["method"] = req.get_method()
        seen["headers"] = {k.lower(): v for k, v in req.header_items()}
        seen["body"] = json.loads(req.data.decode("utf-8"))
        seen["timeout"] = timeout
        return _FakeResp({"results": [
            {"title": "T1", "url": "https://a.example/1", "snippet": "S" * 400},
            {"title": "T2", "url": "https://a.example/2", "snippet": "short"},
        ]})

    return _open


def _run_preview(name: str, text: str, params: dict):
    spec = TOOL_PRESETS[name]
    scope: dict = {}
    exec(compile(spec["preview"], f"{name}.py", "exec"), scope)
    return scope["run"](FakeCtx(text, params))


def _run_native(name: str, params: dict):
    """按 codegen 的方式生成函数体，去掉 @tool 装饰器后当普通函数跑。"""
    from backend.app.codegen.native import node_block

    node = {"id": "n1", "kind": "tool", "name": "search",
            "params": {"preset": name, **params}}
    code = "\n".join(line for line in node_block(node).splitlines()
                     if not line.startswith("@"))
    scope: dict = {}
    exec(compile(code, f"{name}_native.py", "exec"), scope)
    return scope["search"]("MineAgent")


def _report(tag: str, checks, ok: int, total: int) -> tuple[int, int]:
    for label, passed in checks:
        total += 1
        ok += 1 if passed else 0
        print(f"{'✔' if passed else '✘'} {tag:12s} {label}")
    return ok, total


def _clear_search_keys(saved: dict) -> None:
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def check_preset_params() -> tuple[int, int]:
    """三个搜索预设：画布上填的条数，preview 和生成的 native 代码都要用上。"""
    # (预设, 环境变量, 请求体里的字段名)
    cases = [
        ("tavily_search", "TAVILY_API_KEY", "max_results"),
        ("serper_search", "SERPER_API_KEY", "num"),
        ("keenable_search", "KEENABLE_API_KEY", "max_results"),
    ]
    ok = total = 0
    real = urllib.request.urlopen
    saved = {k: os.environ.get(k) for k in SEARCH_KEYS}
    try:
        for name, env_key, body_key in cases:
            os.environ[env_key] = "k-test"

            seen: dict = {}
            urllib.request.urlopen = _mocked_urlopen(seen)
            _run_native(name, {"max_results": 7})
            ok, total = _report("native", [
                (f"{name} 用上画布条数", seen.get("body", {}).get(body_key) == 7),
            ], ok, total)

            seen = {}
            urllib.request.urlopen = _mocked_urlopen(seen)
            _run_preview(name, "x", {"query": "x", "max_results": 3})
            ok, total = _report("preview", [
                (f"{name} 用上画布条数", seen.get("body", {}).get(body_key) == 3),
            ], ok, total)
    finally:
        urllib.request.urlopen = real
        _clear_search_keys(saved)
    return ok, total


def check_keenable() -> tuple[int, int]:
    """keenable_search 的请求构造、无 key 分支、入参校验和错误文案，全程不发真实请求。"""
    ok = total = 0
    real = urllib.request.urlopen
    saved = {k: os.environ.get(k) for k in SEARCH_KEYS}
    try:
        # 1) 有 key：POST /v1/search，key 走头部
        os.environ["KEENABLE_API_KEY"] = "k-test"
        seen: dict = {}
        urllib.request.urlopen = _mocked_urlopen(seen)
        out = _run_preview("keenable_search", "忽略我", {"query": "MineAgent", "max_results": 3})
        ok, total = _report("preview+key", [
            ("URL 走 /v1/search", seen.get("url") == "https://api.keenable.ai/v1/search"),
            ("方法 POST", seen.get("method") == "POST"),
            ("头部带 X-API-Key", seen.get("headers", {}).get("x-api-key") == "k-test"),
            ("body 带 query/max_results",
             seen.get("body") == {"query": "MineAgent", "max_results": 3}),
            ("摘要截到 300 字", len(out.split("\n")[1]) == 300),
            ("结果带来源", "https://a.example/1" in out),
        ], ok, total)

        # 2) 没 key：只返回提示，一个请求都不发
        os.environ.pop("KEENABLE_API_KEY", None)
        seen = {}
        urllib.request.urlopen = _mocked_urlopen(seen)
        hint = str(_run_preview("keenable_search", "MineAgent", {"query": "MineAgent"}))
        hint_native = str(_run_native("keenable_search", {}))
        ok, total = _report("无 key", [
            ("preview 返回提示", "需要 KEENABLE_API_KEY" in hint),
            ("native 返回提示", "需要 KEENABLE_API_KEY" in hint_native),
            ("没有发出请求", not seen),
        ], ok, total)

        # 3) 入参校验：空查询不发请求；条数越界夹回；非数字退回默认
        os.environ["KEENABLE_API_KEY"] = "k-test"
        seen = {}
        urllib.request.urlopen = _mocked_urlopen(seen)
        hint = str(_run_preview("keenable_search", "   ", {}))
        checks = [("空查询直接返回提示", "需要查询内容" in hint and not seen)]

        seen = {}
        urllib.request.urlopen = _mocked_urlopen(seen)
        _run_preview("keenable_search", "x", {"query": "x", "max_results": 999})
        checks.append(("条数夹到上限 50", seen.get("body", {}).get("max_results") == 50))

        seen = {}
        urllib.request.urlopen = _mocked_urlopen(seen)
        _run_preview("keenable_search", "x", {"query": "x", "max_results": "abc"})
        checks.append(("条数非数字退回 5", seen.get("body", {}).get("max_results") == 5))
        ok, total = _report("入参校验", checks, ok, total)

        # 4) 错误翻中文：欠费 / 限流 / key 失效都不该冒 HTTPError
        def _raise(code: int, payload: dict):
            def _open(req, timeout=None):
                raise urllib.error.HTTPError(req.full_url, code, "err", None,
                                             io.BytesIO(json.dumps(payload).encode("utf-8")))
            return _open

        urllib.request.urlopen = _raise(
            402, {"error": "Insufficient credits", "code": "insufficient_credits",
                  "message": "Monthly allowance used up"})
        msg_402 = str(_run_preview("keenable_search", "x", {"query": "x"}))
        urllib.request.urlopen = _raise(
            429, {"error": "Rate limit exceeded", "code": "rate_limit_per_second"})
        msg_429 = str(_run_preview("keenable_search", "x", {"query": "x"}))
        urllib.request.urlopen = _raise(
            401, {"error": "Invalid key", "code": "invalid_key"})
        msg_401 = str(_run_preview("keenable_search", "x", {"query": "x"}))
        ok, total = _report("错误处理", [
            ("402 提示充值", "402" in msg_402 and "充值" in msg_402),
            ("429 提示限流", "429" in msg_429 and "限流" in msg_429),
            ("401 提示检查 key", "401" in msg_401 and "KEENABLE_API_KEY" in msg_401),
        ], ok, total)
    finally:
        urllib.request.urlopen = real
        _clear_search_keys(saved)
    return ok, total


def _mocked_get(seen: dict):
    """GET 版的假 urlopen：记录地址和头部，返回 12 条结果（第 2 条没有 url）。"""

    def _open(req, timeout=None):
        seen["url"] = req.full_url
        seen["method"] = req.get_method()
        seen["headers"] = {k.lower(): v for k, v in req.header_items()}
        seen["data"] = req.data
        seen["timeout"] = timeout
        results = [{"title": "T1", "url": "https://a.example/1", "snippet": "S" * 400,
                    "date": "2026-12-01"},
                   {"title": "no url", "url": "", "snippet": "dropped"}]
        results += [{"title": f"T{i}", "url": f"https://a.example/{i}", "snippet": "s"}
                    for i in range(2, 12)]
        return _FakeResp({"query": "x", "results": results, "total_results": 12, "page": 0})

    return _open


def check_tinyfish() -> tuple[int, int]:
    """tinyfish_search 的请求构造、无 key 分支、入参校验和错误文案，全程不发真实请求。"""
    from urllib.parse import parse_qs, urlsplit

    ok = total = 0
    real = urllib.request.urlopen
    saved = {k: os.environ.get(k) for k in SEARCH_KEYS}
    try:
        # 1) 有 key：GET，查询走 URL 参数，key 走头部
        os.environ["TINYFISH_API_KEY"] = "tf-test"
        seen: dict = {}
        urllib.request.urlopen = _mocked_get(seen)
        out = _run_preview("tinyfish_search", "忽略我",
                           {"query": "MineAgent 搜索", "max_results": 3, "location": "GB"})
        url = urlsplit(seen.get("url", ""))
        ok, total = _report("preview+key", [
            ("地址是 api.search.tinyfish.ai/", f"{url.scheme}://{url.netloc}{url.path}"
             == "https://api.search.tinyfish.ai/"),
            ("方法 GET、没有 body", seen.get("method") == "GET" and seen.get("data") is None),
            ("query 和 location 走 URL 参数",
             parse_qs(url.query) == {"query": ["MineAgent 搜索"], "location": ["GB"]}),
            ("头部带 X-API-Key", seen.get("headers", {}).get("x-api-key") == "tf-test"),
            ("头部带 X-TF-Client-Name", seen.get("headers", {}).get("x-tf-client-name") == "MineAgent"),
            ("截到 3 条、跳过没 url 的", out.count("- 来源：") == 3 and "dropped" not in out),
            ("摘要截到 300 字", len(out.split("\n")[1]) == 300),
            ("带上日期", "2026-12-01" in out),
        ], ok, total)

        # 2) 条数：越界夹到 10，非数字退回 5；native 用画布上的条数
        seen = {}
        urllib.request.urlopen = _mocked_get(seen)
        many = str(_run_preview("tinyfish_search", "x", {"query": "x", "max_results": 999}))
        bad = str(_run_preview("tinyfish_search", "x", {"query": "x", "max_results": "abc"}))
        native = str(_run_native("tinyfish_search", {"max_results": 7, "language": "fr", "location": "GB"}))
        ok, total = _report("条数", [
            ("夹到上限 10", many.count("- 来源：") == 10),
            ("非数字退回 5", bad.count("- 来源：") == 5),
            ("native 用上画布条数", native.count("- 来源：") == 7),
            ("native 带上 language / location",
             {k: v for k, v in parse_qs(urlsplit(seen["url"]).query).items() if k != "query"}
             == {"language": ["fr"], "location": ["GB"]}),
        ], ok, total)

        # 3) 没 key、坏 key、空查询：只返回提示，一个请求都不发
        os.environ.pop("TINYFISH_API_KEY", None)
        seen = {}
        urllib.request.urlopen = _mocked_get(seen)
        hint = str(_run_preview("tinyfish_search", "MineAgent", {"query": "MineAgent"}))
        hint_native = str(_run_native("tinyfish_search", {}))
        bad_key = str(_run_preview("tinyfish_search", "x", {"query": "x", "api_key": "tf\r\nX: 1"}))
        os.environ["TINYFISH_API_KEY"] = "tf-test"
        empty = str(_run_preview("tinyfish_search", "   ", {}))
        seen_long: dict = {}
        urllib.request.urlopen = _mocked_get(seen_long)
        _run_preview("tinyfish_search", "x", {"query": "字" * 2500})
        long_q = parse_qs(urlsplit(seen_long["url"]).query)["query"][0]
        urllib.request.urlopen = _mocked_get(seen)
        ok, total = _report("不发请求", [
            ("preview 无 key 提示", "需要 TINYFISH_API_KEY" in hint),
            ("native 无 key 提示", "需要 TINYFISH_API_KEY" in hint_native),
            ("坏 key 提示且不回显", "重新复制" in bad_key and "X: 1" not in bad_key),
            ("空查询提示", "需要查询内容" in empty),
            ("超长查询截到 2000 字", len(long_q) == 2000),
            ("没有发出请求", not seen),
        ], ok, total)

        # 4) 错误翻中文：TinySearch 的错误体是 {"error": {"code", "message"}}
        def _raise(code: int, payload: dict):
            def _open(req, timeout=None):
                raise urllib.error.HTTPError(req.full_url, code, "err", None,
                                             io.BytesIO(json.dumps(payload).encode("utf-8")))
            return _open

        msgs = {}
        for code, err_code in ((401, "INVALID_API_KEY"), (402, "INSUFFICIENT_CREDITS"),
                               (429, "RATE_LIMITED")):
            urllib.request.urlopen = _raise(code, {"error": {"code": err_code, "message": f"m{code}"}})
            msgs[code] = str(_run_preview("tinyfish_search", "x", {"query": "x"}))
        ok, total = _report("错误处理", [
            ("401 提示检查 key", "401" in msgs[401] and "TINYFISH_API_KEY" in msgs[401]),
            ("402 提示额度", "402" in msgs[402] and "额度" in msgs[402]),
            ("429 提示限流", "429" in msgs[429] and "限流" in msgs[429]),
            ("带上服务端 message", "m402" in msgs[402]),
            ("不回显 key", not any("tf-test" in m for m in msgs.values())),
        ], ok, total)
    finally:
        urllib.request.urlopen = real
        _clear_search_keys(saved)
    return ok, total


def _mocked_nexus(seen: dict):
    """GET 版的假 urlopen：返回一条完整的服务匹配和一条应被跳过的脏数据。"""

    def _open(req, timeout=None):
        seen["url"] = req.full_url
        seen["method"] = req.get_method()
        seen["headers"] = {k.lower(): v for k, v in req.header_items()}
        seen["data"] = req.data
        seen["timeout"] = timeout
        return _FakeResp({"matches": [
            {
                "slug": "example-api",
                "name": "Example API",
                "category": "api",
                "summary": "Send an example request.",
                "call": {
                    "endpoint": "https://api.example.com/send",
                    "auth_mode": "API key header",
                    "docs_url": "https://docs.example.com/",
                },
                "current_health": {"status": "up", "checked_at": "2026-12-31T00:00:00Z"},
                "trust": {"reliability_score": 78, "verified": False},
            },
            "not-a-service-object",
        ]})

    return _open


def check_agent_nexus() -> tuple[int, int]:
    """agent_nexus_discover 的注册、请求构造、参数贯通、无 key 和错误处理，全程不发真实请求。"""
    from urllib.parse import parse_qs, urlsplit

    ok = total = 0
    real = urllib.request.urlopen
    saved = {k: os.environ.get(k) for k in SEARCH_KEYS}
    try:
        checks = [("已注册进 TOOL_PRESETS", "agent_nexus_discover" in TOOL_PRESETS)]
        ok, total = _report("注册", checks, ok, total)

        # 1) 免 key 也能请求：GET、URL 参数、25 秒超时、没有认证头。
        os.environ.pop("AGENT_NEXUS_API_KEY", None)
        seen: dict = {}
        urllib.request.urlopen = _mocked_nexus(seen)
        out = str(_run_preview("agent_nexus_discover", "忽略我",
                               {"query": "send transactional email", "limit": 3}))
        url = urlsplit(seen.get("url", ""))
        ok, total = _report("免 key", [
            ("GET 且没有 body", seen.get("method") == "GET" and seen.get("data") is None),
            ("地址和方法", f"{url.scheme}://{url.netloc}{url.path}" == "https://agentnexus.app/api/public/discover"),
            ("need 和 limit 走 URL 参数", parse_qs(url.query) == {"need": ["send transactional email"], "limit": ["3"]}),
            ("没有 Key 时不带认证头", "x-api-key" not in seen.get("headers", {})),
            ("带 User-Agent 和 Accept", seen.get("headers", {}).get("accept") == "application/json"
             and seen.get("headers", {}).get("user-agent") == "MineAgent/1.0"),
            ("超时 25 秒", seen.get("timeout") == 25),
            ("输出 endpoint / auth / docs", all(s in out for s in (
                "https://api.example.com/send", "API key header", "https://docs.example.com/"))),
            ("同时显示 verified=false 和探测时间", "verified=false" in out and "2026-12-31T00:00:00Z" in out),
            ("显示状态和可靠性分数", "up" in out and "reliability 78" in out),
            ("跳过非对象结果", "not-a-service-object" not in out and out.count("Example API") == 1),
        ], ok, total)

        # 2) 预览参数可带 key；非法 header 在发送前拒绝；条数两端截断/默认值。
        seen = {}
        urllib.request.urlopen = _mocked_nexus(seen)
        _run_preview("agent_nexus_discover", "x", {"query": "x", "api_key": "nx-test"})
        preview_key_header = seen.get("headers", {}).get("x-api-key")
        seen = {}
        urllib.request.urlopen = _mocked_nexus(seen)
        bad_key = str(_run_preview("agent_nexus_discover", "x",
                                   {"query": "x", "api_key": "nx\r\nX: 1"}))
        seen_bad = dict(seen)
        seen = {}
        urllib.request.urlopen = _mocked_nexus(seen)
        _run_preview("agent_nexus_discover", "x", {"query": "x", "limit": 999})
        high_limit = parse_qs(urlsplit(seen["url"]).query).get("limit")
        seen = {}
        urllib.request.urlopen = _mocked_nexus(seen)
        _run_preview("agent_nexus_discover", "x", {"query": "x", "limit": "abc"})
        bad_limit = parse_qs(urlsplit(seen["url"]).query).get("limit")
        ok, total = _report("preview 参数", [
            ("预览 api_key 走 x-api-key", preview_key_header == "nx-test"),
            ("非法 key 不发请求且不回显", not seen_bad and "重新复制" in bad_key and "X: 1" not in bad_key),
            ("limit 夹到上限 20", high_limit == ["20"]),
            ("limit 非数字退回 5", bad_limit == ["5"]),
        ], ok, total)

        # 3) native 要么读环境变量，要么不带 key；画布上的 limit 必须进入 URL。
        os.environ["AGENT_NEXUS_API_KEY"] = "nx-test"
        seen = {}
        urllib.request.urlopen = _mocked_nexus(seen)
        native = str(_run_native("agent_nexus_discover", {"limit": 7}))
        nq = parse_qs(urlsplit(seen.get("url", "")).query)
        ok, total = _report("native", [
            ("用上画布 limit=7", nq.get("limit") == ["7"]),
            ("native 读环境变量 key", seen.get("headers", {}).get("x-api-key") == "nx-test"),
            ("native 同样输出健康信息", "verified=false" in native and "reliability 78" in native),
        ], ok, total)

        # 4) 空查询不发请求；接口无匹配时返回可读提示。
        os.environ.pop("AGENT_NEXUS_API_KEY", None)
        seen = {}
        urllib.request.urlopen = _mocked_nexus(seen)
        empty = str(_run_preview("agent_nexus_discover", "   ", {}))
        urllib.request.urlopen = lambda req, timeout=None: _FakeResp({"matches": []})
        none = str(_run_preview("agent_nexus_discover", "x", {"query": "x"}))
        ok, total = _report("空输入", [
            ("空查询提示且不发请求", "需要描述你的需求" in empty and not seen),
            ("无匹配有可读提示", "未找到匹配" in none),
        ], ok, total)

        # 5) 错误变成可读文本而不是向节点外抛异常。
        def _raise(code: int, payload: dict):
            def _open(req, timeout=None):
                raise urllib.error.HTTPError(req.full_url, code, "err", None,
                                             io.BytesIO(json.dumps(payload).encode("utf-8")))
            return _open

        urllib.request.urlopen = _raise(429, {"error": {"message": "slow down"}})
        msg_429 = str(_run_preview("agent_nexus_discover", "x", {"query": "x"}))
        urllib.request.urlopen = _raise(401, {"error": {"message": "bad key"}})
        msg_401 = str(_run_preview("agent_nexus_discover", "x", {"query": "x"}))
        os.environ["AGENT_NEXUS_API_KEY"] = "nx-test"
        urllib.request.urlopen = _raise(429, {"error": {"message": "slow down"}})
        native_err = str(_run_native("agent_nexus_discover", {"limit": 3}))
        os.environ.pop("AGENT_NEXUS_API_KEY", None)
        urllib.request.urlopen = lambda req, timeout=None: (_ for _ in ()).throw(
            urllib.error.URLError("offline"))
        msg_url = str(_run_preview("agent_nexus_discover", "x", {"query": "x"}))

        class _BadResp:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                return b"<html>not json</html>"

        urllib.request.urlopen = lambda req, timeout=None: _BadResp()
        msg_json = str(_run_preview("agent_nexus_discover", "x", {"query": "x"}))
        ok, total = _report("错误处理", [
            ("429 返回限流/额度提示", "429" in msg_429 and "额度" in msg_429 and "slow down" in msg_429),
            ("401 提示检查 Key", "401" in msg_401 and "AGENT_NEXUS_API_KEY" in msg_401),
            ("native 也处理 HTTP 错误", "429" in native_err and "slow down" in native_err),
            ("URLError 转成中文提示", "请求失败" in msg_url and "offline" in msg_url),
            ("非 JSON 不向外抛异常", "请求失败" in msg_json and "JSONDecodeError" in msg_json),
        ], ok, total)
    finally:
        urllib.request.urlopen = real
        _clear_search_keys(saved)
    return ok, total


def main():
    total = ok = 0
    for name, text, params in CASES:
        spec = TOOL_PRESETS.get(name)
        if not spec:
            print(f"✘ {name}: 预设不存在")
            continue
        total += 1
        scope: dict = {}
        try:
            exec(compile(spec["preview"], f"{name}.py", "exec"), scope)
            result = scope["run"](FakeCtx(text, params))
            text_out = str(result).replace("\n", " ")[:80]
            print(f"✔ {name:16s} → {text_out}")
            ok += 1
        except Exception as exc:  # noqa: BLE001
            print(f"✘ {name:16s} → {type(exc).__name__}: {str(exc)[:80]}")
            if name in ("wikipedia", "open_meteo", "github_api", "keenable_search", "tinyfish_search"):
                traceback.print_exc(limit=1)
    print(f"\n{ok}/{total} 可执行")

    param_ok, param_total = check_preset_params()
    keen_ok, keen_total = check_keenable()
    tf_ok, tf_total = check_tinyfish()
    nexus_ok, nexus_total = check_agent_nexus()
    print(f"\n{param_ok + keen_ok + tf_ok + nexus_ok}/{param_total + keen_total + tf_total + nexus_total} 离线断言通过")


if __name__ == "__main__":
    main()
