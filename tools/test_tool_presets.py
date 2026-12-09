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
SEARCH_KEYS = ("TAVILY_API_KEY", "SERPER_API_KEY", "KEENABLE_API_KEY")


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
            if name in ("wikipedia", "open_meteo", "github_api", "keenable_search"):
                traceback.print_exc(limit=1)
    print(f"\n{ok}/{total} 可执行")

    param_ok, param_total = check_preset_params()
    keen_ok, keen_total = check_keenable()
    print(f"\n{param_ok + keen_ok}/{param_total + keen_total} 离线断言通过")


if __name__ == "__main__":
    main()
