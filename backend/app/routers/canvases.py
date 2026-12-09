"""画布 CRUD + 保存落盘。"""
from __future__ import annotations

import json
import re
import shutil
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException

from ..codegen import generate_project, unique_slug
from ..codegen.native import TOOL_KINDS, node_block
from ..code_summary import summarize_code
from ..config import BACKGROUND_DIR, PROJECTS_DIR
from ..constraints import validate as validate_graph
from ..db import get_conn, get_setting, now_iso, set_setting
from ..framework_templates import FRAMEWORK_INDEX, auto_layout, build_graph
from ..node_registry import NODE_INDEX, get_node_type
from ..node_templates import CODE_TEMPLATES
from ..providers.bindings import resolve_runtime_providers
from ..schemas import (AgentNodeModel, ApplyDraftRequest, ApplyOpsRequest,
                       CanvasBackground, CanvasCreate, CanvasDetail,
                       CanvasSummary, CanvasUpdate, ConstraintReport,
                       GlobalSettings, Graph, ModelConfig, SaveResult)
from ..security import decrypt, encrypt, mask
from ..tool_presets import TOOL_PRESETS, get_summary

router = APIRouter(prefix="/api/canvases", tags=["canvases"])


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _row_to_config(row) -> Dict[str, Any]:
    try:
        raw = json.loads(row["model_config"] or "{}")
    except Exception:
        raw = {}
    cipher = raw.pop("api_key_cipher", "")
    return {
        "provider": raw.get("provider", "deepseek"),
        "base_url": raw.get("base_url", ""),
        "model": raw.get("model", ""),
        "temperature": raw.get("temperature", 0.3),
        "max_tokens": raw.get("max_tokens", 2048),
        "api_key": None,
        "api_key_mask": mask(decrypt(cipher)) if cipher else "",
    }


def _row_to_background(row) -> Dict[str, Any]:
    try:
        raw = json.loads(row["background"] or "{}")
    except Exception:
        raw = {}
    base = CanvasBackground().model_dump()
    base.update({k: v for k, v in raw.items() if k in base})
    return base


def _row_to_rules(row) -> List[Dict[str, Any]]:
    try:
        raw = json.loads(row["rules"] or "[]")
        return raw if isinstance(raw, list) else []
    except Exception:
        return []


def _node_key_env(node_id: str) -> str:
    """节点级 api key 的环境变量名（运行时注入，不落盘）。"""
    safe = re.sub(r"[^A-Za-z0-9]", "_", node_id or "").upper()[:40]
    return f"MINEAGENT_KEY_{safe or 'NODE'}"


def load_node_models(canvas_id: str) -> Dict[str, Dict[str, Any]]:
    """读这个画布所有节点级模型配置（key 只回显掩码）。"""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT node_id, config, api_key_cipher FROM agent_models WHERE canvas_id = ?",
            (canvas_id,),
        ).fetchall()
    out: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        try:
            cfg = json.loads(row["config"] or "{}")
        except Exception:
            cfg = {}
        key = decrypt(row["api_key_cipher"]) if row["api_key_cipher"] else ""
        cfg["api_key_env"] = _node_key_env(row["node_id"])
        cfg["api_key_mask"] = mask(key) if key else ""
        cfg["has_key"] = bool(key)
        out[row["node_id"]] = cfg
    return out


def _lib_label(lib: str) -> str:
    """库标识转可读名：public → 公共模板库，private:owner/repo → 私人库 owner/repo。"""
    lib = (lib or "").strip()
    if lib.startswith("private:"):
        repo = lib.split(":", 1)[1].strip()
        return f"私人库 {repo}" if repo else "私人库"
    return "公共模板库"


def _summary(row) -> CanvasSummary:
    graph = json.loads(row["graph"] or "{}")
    keys = row.keys() if hasattr(row, "keys") else []
    remote_slug = str(row["remote_slug"] or "") if "remote_slug" in keys else ""
    remote_lib = str(row["remote_lib"] or "") if "remote_lib" in keys else ""
    remote_rev = int(row["remote_rev"] or 0) if "remote_rev" in keys else 0
    remote_name = str(row["remote_name"] or "") if "remote_name" in keys else ""
    return CanvasSummary(
        id=row["id"], name=row["name"], slug=row["slug"], framework=row["framework"],
        node_count=len(graph.get("nodes", [])),
        created_at=row["created_at"], updated_at=row["updated_at"],
        remote_slug=remote_slug,
        remote_rev=remote_rev,
        remote_lib=remote_lib,
        remote_lib_label=_lib_label(remote_lib) if remote_slug else "",
        remote_name=remote_name,
    )


def _deep_merge(base: Dict[str, Any], patch: Dict[str, Any]) -> Dict[str, Any]:
    """按字段深合并（只用于服务设置这类两层结构的配置）。"""
    out = dict(base or {})
    for key, value in (patch or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def _detail(row) -> CanvasDetail:
    graph = json.loads(row["graph"] or "{}")
    models = load_node_models(row["id"])
    if models:
        for node in graph.get("nodes", []):
            cfg = models.get(node.get("id"))
            if cfg:
                node.setdefault("data", {})["model"] = cfg
    return CanvasDetail(
        **_summary(row).model_dump(),
        graph=Graph(**graph),
        llm_config=ModelConfig(**_row_to_config(row)),
        background=CanvasBackground(**_row_to_background(row)),
        rules=_row_to_rules(row),
        mode=(row["mode"] if "mode" in row.keys() else "") or "",
    )


def _fetch(conn, canvas_id: str):
    row = conn.execute("SELECT * FROM canvases WHERE id = ?", (canvas_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "画布不存在")
    return row


def _global_defaults() -> Dict[str, Any]:
    return {
        "provider": get_setting("orchestrator_provider", "deepseek"),
        "base_url": get_setting("orchestrator_base_url", ""),
        "model": get_setting("orchestrator_model", ""),
    }


def resolve_runtime_model(canvas_row) -> Dict[str, Any]:
    """运行/生成时用的模型配置：画布配置优先，缺的回退到全局。"""
    cfg = _row_to_config(canvas_row)
    glob = _global_defaults()
    try:
        raw = json.loads(canvas_row["model_config"] or "{}")
    except Exception:
        raw = {}
    api_key = decrypt(raw.get("api_key_cipher", ""))
    if not api_key:
        api_key = decrypt(get_setting("orchestrator_api_key_cipher", ""))
    return {
        "provider": cfg["provider"] if cfg.get("model") else glob["provider"],
        "base_url": cfg["base_url"] or glob["base_url"] or "https://api.deepseek.com/v1",
        "model": cfg["model"] or glob["model"] or "deepseek-chat",
        "temperature": cfg["temperature"],
        "max_tokens": cfg["max_tokens"],
        "api_key": api_key,
    }


def save_canvas(row, graph: Dict[str, Any]) -> tuple[str, List[str]]:
    """把图写入数据库并把代码落到 projects/<slug>/。"""
    cfg = resolve_runtime_model(row)
    # 向量模型 / 向量库 / 数据源：画布默认优先，兜底到全局
    providers = resolve_runtime_providers(row["id"])
    project_dir, files = generate_project(
        name=row["name"], slug=row["slug"], framework=row["framework"],
        graph=graph, model_config=cfg, providers=providers,
    )
    return str(project_dir), files


def _persist(conn, canvas_id: str, graph: Dict[str, Any], touch: bool = True) -> Dict[str, Any]:
    row = _fetch(conn, canvas_id)
    project_dir, files = save_canvas(row, graph)
    if touch:
        conn.execute("UPDATE canvases SET updated_at = ? WHERE id = ?", (now_iso(), canvas_id))
    return {"project_dir": project_dir, "files": files}


# --------------------------------------------------------------------------- #
# 接口
# --------------------------------------------------------------------------- #
@router.get("", response_model=List[CanvasSummary])
def list_canvases():
    with get_conn() as conn:
        # 最近改动过的排前面，打开应用就是上次在用的画布
        rows = conn.execute(
            "SELECT * FROM canvases ORDER BY updated_at DESC, created_at DESC"
        ).fetchall()
    return [_summary(r) for r in rows]


@router.post("", response_model=CanvasDetail)
def create_canvas(payload: CanvasCreate):
    framework = payload.framework if payload.framework in FRAMEWORK_INDEX else "langchain"
    name = (payload.name or "").strip() or "未命名画布"
    graph = build_graph(framework)
    graph["background"] = CanvasBackground().model_dump()
    canvas_id = __import__("uuid").uuid4().hex

    with get_conn() as conn:
        slug = unique_slug(name, lambda s: conn.execute(
            "SELECT 1 FROM canvases WHERE slug = ?", (s,)).fetchone() is not None)
        ts = now_iso()
        default_model = {
            "provider": get_setting("orchestrator_provider", "deepseek"),
            "base_url": get_setting("orchestrator_base_url", ""),
            "model": get_setting("orchestrator_model", ""),
            "temperature": 0.3,
            "max_tokens": 2048,
        }
        conn.execute(
            "INSERT INTO canvases(id,name,slug,framework,graph,model_config,background,"
            "created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (canvas_id, name, slug, framework, json.dumps(graph, ensure_ascii=False),
             json.dumps(default_model, ensure_ascii=False),
             json.dumps(graph["background"], ensure_ascii=False), ts, ts),
        )
        row = _fetch(conn, canvas_id)
        try:
            _persist(conn, canvas_id, graph, touch=False)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(500, f"生成项目代码失败：{exc}") from exc
        row = _fetch(conn, canvas_id)
    return _detail(row)


@router.get("/{canvas_id}", response_model=CanvasDetail)
def get_canvas(canvas_id: str):
    with get_conn() as conn:
        return _detail(_fetch(conn, canvas_id))


@router.post("/{canvas_id}/apply-draft")
def apply_draft(canvas_id: str, payload: ApplyDraftRequest):
    """把助手生成的画布草稿落成真正的画布。

    草稿只描述「有哪些节点、怎么连」，这里负责补全每个节点的类型默认值、
    默认代码、自动布局，然后整张替换当前画布的图。项目文件不会在这里生成，
    用户点保存或运行时再编译（和手动编辑的路径一致）。
    """
    draft = payload.draft
    if not draft.nodes:
        raise HTTPException(400, "草稿里没有节点")

    key_to_id: Dict[str, str] = {}
    nodes: List[Dict[str, Any]] = []
    unknown: List[str] = []
    for idx, item in enumerate(draft.nodes, 1):
        # 注意不能用 get_node_type：它对未知类型会兜底成 llm，校验就被绕过了
        meta = NODE_INDEX.get(item.kind)
        if not meta:
            unknown.append(item.kind)
            continue
        key = (item.key or f"k{idx}").strip() or f"k{idx}"
        if key in key_to_id:
            key = f"{key}_{idx}"
        node_id = f"n{idx}"
        key_to_id[key] = node_id

        # 参数默认值来自节点类型定义，草稿里给了就覆盖
        defaults = {p["key"]: p.get("default") for p in meta.get("params") or []}
        params = {**defaults, **(item.params or {})}
        code = (item.code or "").strip()

        nodes.append({
            "id": node_id,
            "type": "agent",
            "position": {"x": 0, "y": 0},
            "data": {
                "kind": item.kind,
                "label": item.label or meta["label"],
                "name": item.name or f"{item.kind}_{idx}",
                "description": meta["description"],
                "code": code or meta["default_code"],
                "language": meta["language"],
                "params": params,
                "status": "idle",
                # 助手写了代码就按「手改」保留，保存时不被重新生成覆盖
                "code_touched": bool(code) and payload.keep_code,
            },
        })

    if unknown:
        raise HTTPException(
            400, f"草稿里有不存在的节点类型：{'、'.join(sorted(set(unknown)))}")

    edges: List[Dict[str, Any]] = []
    for idx, edge in enumerate(draft.edges or [], 1):
        src = key_to_id.get(edge.source)
        dst = key_to_id.get(edge.target)
        if not src or not dst:
            raise HTTPException(
                400, f"连线引用了不存在的节点：{edge.source} → {edge.target}")
        handle = (edge.branch or "").strip() or None
        edges.append({
            "id": f"e{idx}__{src}__{dst}" + (f"__{handle}" if handle else ""),
            "source": src,
            "sourceHandle": handle,
            "target": dst,
            "targetHandle": "in",
            "label": handle,
            "data": {},
        })

    nodes = auto_layout(nodes, edges)

    # 还原某个架构时可以顺带把框架/模式切过去：只改列，不触发重建
    # （图已经被这份草稿整体替换了，再走 update_canvas 的 build_graph 会打架）
    target_framework = (payload.framework or "").strip()
    target_mode = (payload.mode or "").strip()
    if target_framework and target_framework not in FRAMEWORK_INDEX:
        raise HTTPException(400, f"没有这个框架：{target_framework}")

    with get_conn() as conn:
        row = _fetch(conn, canvas_id)
        old = json.loads(row["graph"] or "{}")
        graph_dict: Dict[str, Any] = {
            "nodes": nodes,
            "edges": edges,
            "viewport": {"x": 0, "y": 0, "zoom": 0.85},
        }
        # 背景和服务设置不属于「编排」，替换图时保留
        if old.get("background"):
            graph_dict["background"] = old["background"]
        if old.get("service"):
            graph_dict["service"] = old["service"]

        sets = ["graph = ?", "updated_at = ?"]
        values: List[Any] = [json.dumps(graph_dict, ensure_ascii=False), now_iso()]
        if target_framework:
            sets.append("framework = ?")
            values.append(target_framework)
        if target_mode:
            sets.append("mode = ?")
            values.append(target_mode)
        values.append(canvas_id)
        conn.execute(f"UPDATE canvases SET {', '.join(sets)} WHERE id = ?", values)
        try:
            rules = json.loads(row["rules"] or "[]")
        except Exception:  # noqa: BLE001
            rules = []

    report = validate_graph(graph_dict, rules)
    with get_conn() as conn:
        updated = _fetch(conn, canvas_id)
    return {"ok": True, "canvas": _detail(updated), "constraints": report}


@router.patch("/{canvas_id}/service")
def update_service(canvas_id: str, payload: Dict[str, Any]):
    """按字段深合并画布的「服务设置」（入口 / 会话并发 / 可观测 / 安全）。

    只传要改的那几个字段即可，没传的保持原样。
    """
    with get_conn() as conn:
        row = _fetch(conn, canvas_id)
        try:
            graph = json.loads(row["graph"] or "{}")
        except json.JSONDecodeError:
            graph = {}
        merged = _deep_merge(graph.get("service") or {}, payload or {})
        graph["service"] = merged
        conn.execute(
            "UPDATE canvases SET graph = ?, updated_at = ? WHERE id = ?",
            (json.dumps(graph, ensure_ascii=False), now_iso(), canvas_id))
        updated = _fetch(conn, canvas_id)
    return {"ok": True, "canvas": _detail(updated), "service": merged}


@router.post("/{canvas_id}/apply-ops")
def apply_ops(canvas_id: str, payload: ApplyOpsRequest):
    """增量修改画布：增删节点、改参数/代码、连线、挪位置。

    每条操作独立执行，单条失败不影响其它；最后统一跑一次约束检查。
    """
    if not payload.operations and not payload.relayout:
        raise HTTPException(400, "没有要执行的操作")

    with get_conn() as conn:
        row = _fetch(conn, canvas_id)
        try:
            graph = json.loads(row["graph"] or "{}")
        except json.JSONDecodeError:
            graph = {}
        try:
            rules = json.loads(row["rules"] or "[]")
        except Exception:  # noqa: BLE001
            rules = []

    node_map: Dict[str, Dict[str, Any]] = {n["id"]: n for n in graph.get("nodes") or []}
    edges: List[Dict[str, Any]] = list(graph.get("edges") or [])
    key_to_id: Dict[str, str] = {}

    def new_node_id() -> str:
        idx = 1
        while f"n{idx}" in node_map:
            idx += 1
        return f"n{idx}"

    def ref(value: str) -> str:
        return key_to_id.get(value, value)

    applied = 0
    errors: List[str] = []

    for index, op in enumerate(payload.operations, 1):
        try:
            name = (op.op or "").strip()
            if name == "add_node":
                meta = NODE_INDEX.get(op.kind)
                if not meta:
                    raise ValueError(f"未知节点类型 {op.kind}")
                nid = new_node_id()
                key_to_id[op.key or nid] = nid
                defaults = {p["key"]: p.get("default")
                            for p in meta.get("params") or []}
                code = (op.code or "").strip()
                node_map[nid] = {
                    "id": nid,
                    "type": "agent",
                    "position": {"x": float(op.x or 0), "y": float(op.y or 0)},
                    "data": {
                        "kind": op.kind,
                        "label": op.label or meta["label"],
                        "name": op.name or f"{op.kind}_{nid[1:]}",
                        "description": meta["description"],
                        "code": code or meta["default_code"],
                        "language": meta["language"],
                        "params": {**defaults, **(op.params or {})},
                        "status": "idle",
                        "code_touched": bool(code),
                    },
                }
                applied += 1

            elif name == "remove_node":
                nid = ref(op.id)
                if nid not in node_map:
                    raise ValueError(f"节点不存在：{op.id}")
                node_map.pop(nid)
                edges = [e for e in edges
                         if e.get("source") != nid and e.get("target") != nid]
                applied += 1

            elif name == "update_node":
                nid = ref(op.id)
                node = node_map.get(nid)
                if not node:
                    raise ValueError(f"节点不存在：{op.id}")
                data = node.setdefault("data", {})
                if op.label:
                    data["label"] = op.label
                if op.name:
                    data["name"] = op.name
                if op.params:
                    data["params"] = {**(data.get("params") or {}), **op.params}
                applied += 1

            elif name == "set_code":
                nid = ref(op.id)
                node = node_map.get(nid)
                if not node:
                    raise ValueError(f"节点不存在：{op.id}")
                if not (op.code or "").strip():
                    raise ValueError("code 为空")
                data = node.setdefault("data", {})
                data["code"] = op.code
                # 标记为手改，保存时不会被模板重新生成覆盖
                data["code_touched"] = True
                applied += 1

            elif name == "connect":
                src, dst = ref(op.source), ref(op.target)
                if src not in node_map or dst not in node_map:
                    raise ValueError(f"节点不存在：{op.source} → {op.target}")
                handle = (op.branch or "").strip() or None
                exists = any(
                    e.get("source") == src and e.get("target") == dst
                    and (e.get("sourceHandle") or None) == handle
                    for e in edges)
                if not exists:
                    edges.append({
                        "id": f"e{len(edges) + 1}__{src}__{dst}"
                              + (f"__{handle}" if handle else ""),
                        "source": src,
                        "sourceHandle": handle,
                        "target": dst,
                        "targetHandle": "in",
                        "label": handle,
                        "data": {},
                    })
                applied += 1

            elif name == "disconnect":
                src, dst = ref(op.source), ref(op.target)
                handle = (op.branch or "").strip() or None
                before = len(edges)
                edges = [e for e in edges if not (
                    e.get("source") == src and e.get("target") == dst
                    and (handle is None or (e.get("sourceHandle") or None) == handle))]
                if len(edges) == before:
                    raise ValueError(f"没有这条连线：{op.source} → {op.target}")
                applied += 1

            elif name == "move_node":
                nid = ref(op.id)
                node = node_map.get(nid)
                if not node:
                    raise ValueError(f"节点不存在：{op.id}")
                pos = dict(node.get("position") or {})
                if op.x is not None:
                    pos["x"] = float(op.x)
                if op.y is not None:
                    pos["y"] = float(op.y)
                node["position"] = pos
                applied += 1

            elif name == "relayout":
                applied += 0  # 统一在循环后处理

            else:
                raise ValueError(f"不支持的操作：{op.op}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"第 {index} 条（{op.op}）：{exc}")

    need_layout = payload.relayout or any(
        (op.op or "").strip() == "relayout" for op in payload.operations)

    nodes_list = list(node_map.values())
    if need_layout:
        nodes_list = auto_layout(nodes_list, edges)
        for node in nodes_list:
            node_map[node["id"]] = node

    graph_dict: Dict[str, Any] = {
        "nodes": nodes_list,
        "edges": edges,
        "viewport": graph.get("viewport") or {"x": 0, "y": 0, "zoom": 0.85},
    }
    if graph.get("background"):
        graph_dict["background"] = graph["background"]
    if graph.get("service"):
        graph_dict["service"] = graph["service"]

    with get_conn() as conn:
        conn.execute(
            "UPDATE canvases SET graph = ?, updated_at = ? WHERE id = ?",
            (json.dumps(graph_dict, ensure_ascii=False), now_iso(), canvas_id))

    report = validate_graph(graph_dict, rules)
    with get_conn() as conn:
        updated = _fetch(conn, canvas_id)
    return {
        "ok": not errors,
        "applied": applied,
        "errors": errors,
        "canvas": _detail(updated),
        "constraints": report,
    }


@router.patch("/{canvas_id}", response_model=CanvasDetail)
def update_canvas(canvas_id: str, payload: CanvasUpdate):
    with get_conn() as conn:
        row = _fetch(conn, canvas_id)
        fields: Dict[str, Any] = {}

        if payload.name is not None:
            new_name = payload.name.strip() or row["name"]
            if new_name != row["name"]:
                fields["name"] = new_name
                # 目录跟着改名
                old_dir = PROJECTS_DIR / row["slug"]
                new_slug = unique_slug(new_name, lambda s: s != row["slug"] and conn.execute(
                    "SELECT 1 FROM canvases WHERE slug = ?", (s,)).fetchone() is not None)
                if new_slug != row["slug"]:
                    new_dir = PROJECTS_DIR / new_slug
                    if old_dir.exists() and not new_dir.exists():
                        shutil.move(str(old_dir), str(new_dir))
                    fields["slug"] = new_slug

        graph_dict: Optional[Dict[str, Any]] = None
        if payload.framework is not None and payload.framework != row["framework"]:
            if payload.framework not in FRAMEWORK_INDEX:
                raise HTTPException(400, f"不支持的框架：{payload.framework}")
            fields["framework"] = payload.framework
            graph_dict = build_graph(payload.framework)
            fields["graph"] = json.dumps(graph_dict, ensure_ascii=False)

        if payload.graph is not None:
            graph_dict = payload.graph.model_dump()
            fields["graph"] = json.dumps(graph_dict, ensure_ascii=False)

        if payload.llm_config is not None:
            old = json.loads(row["model_config"] or "{}")
            new = payload.llm_config.model_dump()
            cipher = old.get("api_key_cipher", "")
            api_key = new.pop("api_key", None)
            new.pop("api_key_mask", None)
            if api_key is not None:
                cipher = encrypt(api_key) if api_key.strip() else ""
            new["api_key_cipher"] = cipher
            fields["model_config"] = json.dumps(new, ensure_ascii=False)

        if payload.background is not None:
            fields["background"] = json.dumps(payload.background.model_dump(), ensure_ascii=False)

        if payload.rules is not None:
            fields["rules"] = json.dumps(payload.rules, ensure_ascii=False)

        if payload.mode is not None:
            fields["mode"] = payload.mode.strip()

        if not fields:
            return _detail(row)

        sets = ", ".join(f"{k} = ?" for k in fields)
        conn.execute(f"UPDATE canvases SET {sets}, updated_at = ? WHERE id = ?",
                     (*fields.values(), now_iso(), canvas_id))
        row = _fetch(conn, canvas_id)

        if graph_dict is not None:
            try:
                _persist(conn, canvas_id, graph_dict, touch=False)
            except Exception as exc:  # noqa: BLE001
                raise HTTPException(500, f"落盘失败：{exc}") from exc
        elif "model_config" in fields or "name" in fields or "slug" in fields:
            graph_dict = json.loads(row["graph"] or "{}")
            try:
                _persist(conn, canvas_id, graph_dict, touch=False)
            except Exception:  # noqa: BLE001
                pass
        row = _fetch(conn, canvas_id)
    return _detail(row)


@router.post("/{canvas_id}/save", response_model=SaveResult)
def save_canvas_endpoint(canvas_id: str, graph: Graph, force: bool = False):
    with get_conn() as conn:
        row = _fetch(conn, canvas_id)
        rules = _row_to_rules(row)
        graph_dict = graph.model_dump()
        # 工类节点：说明还是通用占位文案时，按代码自动生成一句话介绍
        for node in graph_dict.get("nodes") or []:
            data = node.get("data") or {}
            if data.get("kind") not in TOOL_KINDS:
                continue
            desc = (data.get("description") or "").strip()
            if desc and not desc.startswith(("占位工具", "工具的通用节点", "工具的通用")):
                continue
            code = data.get("code") or data.get("preview_code") or ""
            data["description"] = summarize_code(code)
        # 保存不拦人（可能只是编辑中间态），但把违规项一并返回，前端据此提示
        report = validate_graph(graph_dict, rules)
        # 先生成代码：过程中会把每个节点在 agent.py 里的代码块写回 graph_dict，
        # 所以必须再落库，否则网页上看到的还是旧代码
        try:
            result = _persist(conn, canvas_id, graph_dict, touch=False)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(500, f"落盘失败：{exc}") from exc
        conn.execute(
            "UPDATE canvases SET graph = ?, background = ?, updated_at = ? WHERE id = ?",
            (json.dumps(graph_dict, ensure_ascii=False),
             json.dumps(graph.background.model_dump(), ensure_ascii=False),
             now_iso(), canvas_id),
        )
        row = _fetch(conn, canvas_id)
    return SaveResult(ok=True, canvas=_detail(row),
                      project_dir=result["project_dir"], written_files=result["files"],
                      constraints=ConstraintReport(**report))


@router.post("/{canvas_id}/validate", response_model=ConstraintReport)
def validate_canvas(canvas_id: str, graph: Optional[Graph] = None):
    """校验当前画布。

    传 graph 就校验这份（用于边编辑边检查，不用先保存）；
    不传或传空图则校验数据库里已保存的那份。
    """
    with get_conn() as conn:
        row = _fetch(conn, canvas_id)
        rules = _row_to_rules(row)
    if graph is not None and (graph.nodes or graph.edges):
        target = graph.model_dump()
    else:
        target = json.loads(row["graph"] or "{}")
    return ConstraintReport(**validate_graph(target, rules))


@router.put("/{canvas_id}/rules")
def set_canvas_rules(canvas_id: str, rules: List[Dict[str, Any]]):
    with get_conn() as conn:
        _fetch(conn, canvas_id)
        conn.execute("UPDATE canvases SET rules = ?, updated_at = ? WHERE id = ?",
                     (json.dumps(rules, ensure_ascii=False), now_iso(), canvas_id))
    return {"ok": True, "rules": rules}


@router.put("/{canvas_id}/nodes/{node_id}/model")
def set_node_model(canvas_id: str, node_id: str, payload: AgentNodeModel):
    """给单个 agent 节点配置模型与 key（key 加密入库，永不进画布 JSON）。"""
    with get_conn() as conn:
        _fetch(conn, canvas_id)
        existing = conn.execute(
            "SELECT * FROM agent_models WHERE canvas_id = ? AND node_id = ?",
            (canvas_id, node_id),
        ).fetchone()
        cipher = existing["api_key_cipher"] if existing else ""
        cfg = payload.model_dump()
        api_key = cfg.pop("api_key", None)
        cfg.pop("api_key_mask", None)
        cfg.pop("has_key", None)
        cfg["api_key_env"] = _node_key_env(node_id)
        if api_key is not None:
            cipher = encrypt(api_key.strip()) if api_key.strip() else ""
        conn.execute(
            "INSERT INTO agent_models(canvas_id,node_id,config,api_key_cipher,updated_at)"
            " VALUES(?,?,?,?,?)"
            " ON CONFLICT(canvas_id,node_id) DO UPDATE SET"
            " config=excluded.config, api_key_cipher=excluded.api_key_cipher,"
            " updated_at=excluded.updated_at",
            (canvas_id, node_id, json.dumps(cfg, ensure_ascii=False), cipher, now_iso()),
        )
        # 同时把"非密钥部分"写回画布图，这样保存时生成 agent.py 能拿到节点级模型
        _sync_node_model_into_graph(conn, canvas_id, node_id, cfg)
    key = decrypt(cipher) if cipher else ""
    return {**cfg, "api_key_mask": mask(key) if key else "", "has_key": bool(key)}


def _sync_node_model_into_graph(conn, canvas_id: str, node_id: str,
                                cfg: Dict[str, Any] | None) -> None:
    """把节点级模型配置写进 canvases.graph 里对应节点的 data.model。"""
    row = conn.execute("SELECT graph FROM canvases WHERE id = ?", (canvas_id,)).fetchone()
    if not row:
        return
    try:
        graph = json.loads(row["graph"] or "{}")
    except Exception:  # noqa: BLE001
        return
    changed = False
    for node in graph.get("nodes", []):
        if node.get("id") != node_id:
            continue
        data = node.setdefault("data", {})
        if cfg:
            data["model"] = dict(cfg)
        else:
            data.pop("model", None)
        changed = True
        break
    if changed:
        conn.execute("UPDATE canvases SET graph = ? WHERE id = ?",
                     (json.dumps(graph, ensure_ascii=False), canvas_id))


@router.delete("/{canvas_id}/nodes/{node_id}/model")
def clear_node_model(canvas_id: str, node_id: str):
    with get_conn() as conn:
        _fetch(conn, canvas_id)
        conn.execute("DELETE FROM agent_models WHERE canvas_id = ? AND node_id = ?",
                     (canvas_id, node_id))
        _sync_node_model_into_graph(conn, canvas_id, node_id, None)
    return {"ok": True}


@router.delete("/{canvas_id}")
def delete_canvas(canvas_id: str):
    with get_conn() as conn:
        row = _fetch(conn, canvas_id)
        conn.execute("DELETE FROM canvases WHERE id = ?", (canvas_id,))
        conn.execute("DELETE FROM runs WHERE canvas_id = ?", (canvas_id,))
        conn.execute("DELETE FROM agent_models WHERE canvas_id = ?", (canvas_id,))
        # 向量模型 / 向量库 / 数据源是画布级配置，跟着画布一起删
        conn.execute("DELETE FROM providers WHERE canvas_id = ?", (canvas_id,))
        # 助手对话和长期记忆也是画布级的，不删会留下孤儿记录
        conn.execute("DELETE FROM assistant_chats WHERE canvas_id = ?", (canvas_id,))
        conn.execute("DELETE FROM assistant_memories WHERE canvas_id = ?", (canvas_id,))
    target = (PROJECTS_DIR / row["slug"]).resolve()
    if target.parent == PROJECTS_DIR.resolve() and target.exists():
        shutil.rmtree(target, ignore_errors=True)
    remove_background_files(canvas_id)
    return {"ok": True}


@router.post("/{canvas_id}/nodes/{node_id}/describe")
def describe_node(canvas_id: str, node_id: str, payload: Optional[Dict[str, Any]] = None):
    """根据节点代码生成一句话介绍，写回节点说明。

    和 apply-tool 一样：节点还没保存过时，用前端带上来的 `node` 现算、不写库。
    """
    draft = (payload or {}).get("node")
    with get_conn() as conn:
        row = _fetch(conn, canvas_id)
        graph = json.loads(row["graph"] or "{}")
        node = next((n for n in graph.get("nodes") or [] if n["id"] == node_id), None)
        saved = node is not None
        if not saved:
            if not isinstance(draft, dict) or not draft:
                raise HTTPException(404, "节点不存在")
            node = {"id": node_id, "data": dict(draft)}
        data = node.setdefault("data", {})
        code = data.get("code") or data.get("preview_code") or ""
        summary = summarize_code(code)
        data["description"] = summary
        if saved:
            conn.execute(
                "UPDATE canvases SET graph = ?, updated_at = ? WHERE id = ?",
                (json.dumps(graph, ensure_ascii=False), now_iso(), canvas_id),
            )
    return {"ok": True, "description": summary}


@router.post("/{canvas_id}/nodes/{node_id}/apply-tool")
def apply_tool_preset(canvas_id: str, node_id: str, payload: Dict[str, Any]):
    """给 tool 节点套用内置工具：写入预览代码 + agent.py 原生代码。

    节点可能还没保存过（刚拖进画布就套工具），这时用前端带上来的 `node` 现算代码、
    不写库——套工具不该逼用户先存一次画布，下次保存时自然会落盘。
    """
    preset = str(payload.get("preset") or "")
    draft = payload.get("node")
    with get_conn() as conn:
        row = _fetch(conn, canvas_id)
        graph = json.loads(row["graph"] or "{}")
        node = next((n for n in graph.get("nodes") or [] if n["id"] == node_id), None)
        saved = node is not None
        if not saved:
            if not isinstance(draft, dict) or not draft:
                raise HTTPException(404, "节点不存在")
            node = {"id": node_id, "data": dict(draft)}
        data = node.setdefault("data", {})
        params = data.setdefault("params", {})
        params["preset"] = preset
        # 节点说明改成「这段代码实际干了什么」，替掉通用模板文案
        if preset in TOOL_PRESETS:
            data["description"] = get_summary(preset) or TOOL_PRESETS[preset]["description"]

        spec_node = {
            "id": node_id,
            "kind": data.get("kind") or "tool",
            "name": data.get("name") or node_id,
            "label": data.get("label") or "工具",
            "description": data.get("description") or "",
            "params": params,
            "model": data.get("model"),
        }
        block = node_block(spec_node).strip()
        data["code"] = block
        data["preview_code"] = (TOOL_PRESETS[preset]["preview"] if preset in TOOL_PRESETS
                                else CODE_TEMPLATES.get("tool", ""))
        data["code_touched"] = False
        data["code_generated"] = True
        if saved:
            conn.execute(
                "UPDATE canvases SET graph = ?, updated_at = ? WHERE id = ?",
                (json.dumps(graph, ensure_ascii=False), now_iso(), canvas_id),
            )
    return {
        "ok": True,
        "preset": preset,
        "label": TOOL_PRESETS.get(preset, {}).get("label", "自定义"),
        "code": block,
        "preview_code": data["preview_code"],
        "params": params,
    }


def remove_background_files(canvas_id: str) -> int:
    """删掉这个画布上传过的所有背景图（文件名以画布 id 开头）。"""
    if not BACKGROUND_DIR.exists():
        return 0
    removed = 0
    for path in BACKGROUND_DIR.glob(f"{canvas_id}_*"):
        try:
            path.unlink()
            removed += 1
        except OSError:
            pass
    return removed
