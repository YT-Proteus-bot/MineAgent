import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import { useStore } from '../store'
import { isAgentKind, type AgentOrg } from '../types'
import CodeEditor from './CodeEditor'
import DataRefField, { NEEDS_DATA } from './DataRefField'
import NodeModelModal from './NodeModelModal'

function ParamField({
  def,
  value,
  onChange,
  instances,
}: {
  def: {
    key: string
    label: string
    default: any
    placeholder: string
    options?: { value: string; label: string }[]
    help?: string
    /** 这个参数要选画布里的哪类实例（embedding / rerank / vector / data） */
    source?: 'embedding' | 'rerank' | 'vector' | 'data'
  }
  value: any
  onChange: (v: any) => void
  instances?: { name: string; is_default: boolean }[]
}) {
  // 画布实例选择：空值表示跟随画布默认
  if (def.source) {
    const list = instances || []
    return (
      <label className="field">
        <span>{def.label}</span>
        <select value={value ?? ''} onChange={(e) => onChange(e.target.value)}>
          <option value="">跟随画布默认</option>
          {list.map((it) => (
            <option key={it.name} value={it.name}>
              {it.name}
              {it.is_default ? '（默认）' : ''}
            </option>
          ))}
        </select>
        {list.length === 0 && (
          <div className="dim small" style={{ marginTop: 4, lineHeight: 1.5 }}>
            这张画布还没配对应的实例，打开右上角「模型」里的页签添加
          </div>
        )}
        {def.help && (
          <div className="dim small" style={{ marginTop: 4, lineHeight: 1.5 }}>
            {def.help}
          </div>
        )}
      </label>
    )
  }

  if (def.options && def.options.length) {
    return (
      <label className="field">
        <span>{def.label}</span>
        <select value={value ?? def.default ?? ''} onChange={(e) => onChange(e.target.value)}>
          {def.options.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        {def.help && (
          <div className="dim small" style={{ marginTop: 4, lineHeight: 1.5 }}>
            {def.help}
          </div>
        )}
      </label>
    )
  }

  const kind = Array.isArray(def.default)
    ? 'array'
    : typeof def.default === 'boolean'
      ? 'boolean'
      : typeof def.default === 'number'
        ? 'number'
        : def.default !== null && typeof def.default === 'object'
          ? 'json'
          : 'string'

  if (kind === 'json') {
    const current =
      typeof value === 'string' ? value : JSON.stringify(value ?? def.default ?? {}, null, 2)
    return (
      <label className="field">
        <span>{def.label}</span>
        <textarea
          key={current}
          rows={4}
          className="mono"
          defaultValue={current}
          onBlur={(e) => {
            try {
              onChange(JSON.parse(e.target.value))
            } catch {
              onChange(e.target.value)
            }
          }}
        />
      </label>
    )
  }

  if (kind === 'boolean') {
    return (
      <label className="field row" style={{ gap: 8 }}>
        <input
          type="checkbox"
          checked={!!value}
          onChange={(e) => onChange(e.target.checked)}
          style={{ width: 15, height: 15 }}
        />
        <span style={{ margin: 0 }}>{def.label}</span>
      </label>
    )
  }

  if (kind === 'number') {
    return (
      <label className="field">
        <span>{def.label}</span>
        <input
          type="number"
          value={value ?? def.default ?? 0}
          onChange={(e) => onChange(Number(e.target.value))}
        />
      </label>
    )
  }

  if (kind === 'array') {
    const text = Array.isArray(value) ? value.join(', ') : String(value ?? '')
    return (
      <label className="field">
        <span>{def.label}（逗号分隔）</span>
        <input
          value={text}
          placeholder={def.placeholder}
          onChange={(e) =>
            onChange(
              e.target.value
                .split(',')
                .map((s) => s.trim())
                .filter(Boolean),
            )
          }
        />
      </label>
    )
  }

  const long = /system|skill_text|text|description|persona|prompt/.test(def.key) || String(value ?? '').length > 60
  return (
    <label className="field">
      <span>{def.label}</span>
      {long ? (
        <textarea
          rows={3}
          value={value ?? ''}
          placeholder={def.placeholder}
          onChange={(e) => onChange(e.target.value)}
        />
      ) : (
        <input
          value={value ?? ''}
          placeholder={def.placeholder}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
    </label>
  )
}

export default function NodeInspector() {
  const node = useStore((s) => s.nodes.find((n) => n.id === s.selectedNodeId) || null)
  const allNodes = useStore((s) => s.nodes)
  const meta = useStore((s) => s.meta)
  const canvas = useStore((s) => s.canvas)
  const updateNode = useStore((s) => s.updateNode)
  const updateNodeOrg = useStore((s) => s.updateNodeOrg)
  const removeNode = useStore((s) => s.removeNode)
  const duplicateNode = useStore((s) => s.duplicateNode)
  const setSelected = useStore((s) => s.setSelected)
  const tab = useStore((s) => s.inspectorTab)
  const setTab = useStore((s) => s.setInspectorTab)
  const [showModel, setShowModel] = useState(false)
  // 画布里的 provider 实例：按类型缓存，供节点的「用哪一套」下拉使用
  const [providerNames, setProviderNames] = useState<
    Record<string, { name: string; is_default: boolean }[]>
  >({})

  const def = useMemo(
    () => meta?.nodes.find((n) => n.kind === node?.data.kind),
    [meta, node?.data.kind],
  )

  const canvasId = canvas?.id || ''
  const neededKinds = useMemo(() => {
    const kinds = new Set<string>()
    for (const p of (def?.params || []) as { source?: string }[]) {
      if (p.source) kinds.add(p.source)
    }
    return [...kinds].sort().join(',')
  }, [def])

  useEffect(() => {
    if (!canvasId || !neededKinds) return
    let alive = true
    const kinds = neededKinds.split(',')
    Promise.all(
      kinds.map((kind) =>
        api
          .listProviders({ kind, canvas_id: canvasId })
          .then(
            (list) =>
              [kind, list.map((r) => ({ name: r.name, is_default: r.is_default }))] as const,
          )
          .catch(() => [kind, []] as const),
      ),
    ).then((pairs) => {
      if (alive) setProviderNames(Object.fromEntries(pairs))
    })
    return () => {
      alive = false
    }
  }, [canvasId, neededKinds])

  if (!node) {
    return (
      <div className="inspector">
        <div className="inspector-head">
          <span className="dim">未选中节点</span>
        </div>
        <div className="inspector-body">
          <div className="hint-box" style={{ lineHeight: 1.9 }}>
            <b>快捷键</b>
            <br />· 右键画布：新增任意节点
            <br />· 右键节点：编辑 / 复制 / 删除
            <br />· 拖动节点右侧圆点连到另一个节点：编排流程
            <br />· 拖动节点本身：调整位置
            <br />· 选中节点或连线后按 Delete：删除
            <br />· Ctrl/Cmd + C / X / V：复制 / 剪切 / 粘贴节点
            <br />· Ctrl/Cmd + A：全选节点
            <br />· Ctrl/Cmd + Z：撤销，加 Shift 重做
            <br />· Ctrl/Cmd + S：保存并落盘
          </div>
          <div className="hint-box">
            <b>当前画布</b>
            <br />
            名称：{canvas?.name}
            <br />
            项目目录：projects/{canvas?.slug}
            <br />
            框架：{canvas?.framework}
          </div>
        </div>
      </div>
    )
  }

  const data = node.data
  const applyToolPreset = useStore((s) => s.applyToolPreset)
  const toast = useStore((s) => s.toast)
  const [describing, setDescribing] = useState(false)
  const describe = async () => {
    if (!canvas) return
    setDescribing(true)
    try {
      const res = await api.describeNode(canvas.id, node.id, node.data)
      updateNode(node.id, { description: res.description })
      toast('已根据代码生成介绍', 'ok')
    } catch (err: any) {
      toast(`生成失败：${err.message || err}`, 'err')
    } finally {
      setDescribing(false)
    }
  }
  const presetDef = (meta?.tool_presets || []).find(
    (t) => t.id === String(data.params?.preset || ''),
  )
  const isAgent = isAgentKind(data.kind)
  const rawOrg = (data.org || {}) as Partial<AgentOrg>
  const org: AgentOrg = {
    superior: rawOrg.superior || '',
    subordinates: rawOrg.subordinates || [],
    peers: rawOrg.peers || [],
  }
  const agentCandidates = allNodes.filter((n) => n.id !== node.id && isAgentKind(n.data.kind))
  const nodeModel = (data.model || {}) as Record<string, any>

  return (
    <div className="inspector">
      <div className="inspector-head">
        <div
          className="node-icon"
          style={{ background: def?.color || '#8b5cf6', width: 24, height: 24 }}
        >
          {def?.icon || '◆'}
        </div>
        <div style={{ flex: 1, overflow: 'hidden' }}>
          <input
            value={data.label}
            onChange={(e) => updateNode(node.id, { label: e.target.value })}
            style={{ border: 'none', background: 'transparent', padding: 0, fontSize: 13.5, fontWeight: 600 }}
          />
        </div>
        <button className="ghost icon" onClick={() => setSelected(null)} title="关闭">
          ✕
        </button>
      </div>

      <div className="inspector-tabs">
        <div className={`tab${tab === 'props' ? ' active' : ''}`} onClick={() => setTab('props')}>
          属性
        </div>
        <div className={`tab${tab === 'code' ? ' active' : ''}`} onClick={() => setTab('code')}>
          代码逻辑
        </div>
      </div>

      <div className="inspector-body">
        {tab === 'props' ? (
          <>
            <label className="field">
              <span>节点标识（生成 nodes/{data.name || 'xxx'}.py）</span>
              <input
                value={data.name}
                className="mono"
                onChange={(e) =>
                  updateNode(node.id, { name: e.target.value.replace(/[^\w\u4e00-\u9fff]/g, '_') })
                }
              />
            </label>
            <label className="field">
              <span>说明</span>
              <textarea
                rows={2}
                value={data.description}
                onChange={(e) => updateNode(node.id, { description: e.target.value })}
              />
            </label>
            <div className="row" style={{ marginTop: 2, gap: 8 }}>
              <button className="sm" onClick={describe} disabled={describing}>
                {describing ? '生成中…' : '⟳ 根据代码生成介绍'}
              </button>
              <span className="dim small">取代码里的 docstring / 用到的能力</span>
            </div>

            {isAgent && (
              <>
                <div className="dim small" style={{ margin: '14px 0 8px', letterSpacing: 0.4 }}>
                  模型
                </div>
                <div className="row">
                  <button className="sm" onClick={() => setShowModel(true)}>
                    ⚙ 配置这个 agent 的模型 / Key
                  </button>
                  {nodeModel.has_key ? (
                    <span className="badge ok">独立 Key</span>
                  ) : (
                    <span className="dim small">跟随画布 / 全局</span>
                  )}
                  <div style={{ flex: 1 }} />
                  {nodeModel.model && <span className="dim small mono">{nodeModel.model}</span>}
                </div>

                <div className="dim small" style={{ margin: '16px 0 8px', letterSpacing: 0.4 }}>
                  组织关系
                </div>
                <label className="field">
                  <span>上级 agent</span>
                  <select
                    value={org.superior}
                    onChange={(e) => updateNodeOrg(node.id, { superior: e.target.value })}
                  >
                    <option value="">（无，我是顶层）</option>
                    {agentCandidates.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.data.label}
                      </option>
                    ))}
                  </select>
                </label>

                <div className="field">
                  <span>下级 agent（可以被我分派任务）</span>
                  <div className="org-list">
                    {agentCandidates.length === 0 && (
                      <div className="dim small">画布上还没有其它 agent 节点</div>
                    )}
                    {agentCandidates.map((c) => (
                      <label key={c.id} className="org-item">
                        <input
                          type="checkbox"
                          checked={org.subordinates.includes(c.id)}
                          onChange={(e) =>
                            updateNodeOrg(node.id, {
                              subordinates: e.target.checked
                                ? [...org.subordinates, c.id]
                                : org.subordinates.filter((x) => x !== c.id),
                            })
                          }
                        />
                        <span className="org-name">{c.data.label}</span>
                        <span className="dim mono small">{c.data.name}</span>
                      </label>
                    ))}
                  </div>
                </div>

                <div className="field">
                  <span>平级 agent（同级协作 / 上下文互通）</span>
                  <div className="org-list">
                    {agentCandidates.map((c) => (
                      <label key={c.id} className="org-item">
                        <input
                          type="checkbox"
                          checked={org.peers.includes(c.id)}
                          onChange={(e) =>
                            updateNodeOrg(node.id, {
                              peers: e.target.checked
                                ? [...org.peers, c.id]
                                : org.peers.filter((x) => x !== c.id),
                            })
                          }
                        />
                        <span className="org-name">{c.data.label}</span>
                        <span className="dim mono small">{c.data.name}</span>
                      </label>
                    ))}
                  </div>
                </div>

                {(!!org.superior || org.subordinates.length > 0 || org.peers.length > 0) && (
                  <div className="hint-box">
                    在代码里可以用 <code className="mono">ctx.superior</code> /
                    <code className="mono"> ctx.subordinates</code> /
                    <code className="mono"> ctx.peers</code> 拿到这些关系，
                    用 <code className="mono">ctx.delegate(名字, 任务)</code> 把活派给下级。
                  </div>
                )}
              </>
            )}

            <div className="dim small" style={{ margin: '14px 0 8px', letterSpacing: 0.4 }}>
              节点参数
            </div>
            {(def?.params?.length || 0) === 0 && (
              <div className="hint-box">这个节点没有可调参数，逻辑全在「代码逻辑」里。</div>
            )}
            {(def?.params || []).map((p) => (
              <ParamField
                key={p.key}
                def={p}
                value={data.params?.[p.key]}
                instances={p.source ? providerNames[p.source] : undefined}
                onChange={(v) => {
                  if (p.key === 'preset') {
                    applyToolPreset(node.id, String(v || ''))
                    return
                  }
                  updateNode(node.id, { params: { ...(data.params || {}), [p.key]: v } })
                }}
              />
            ))}

            {NEEDS_DATA.has(String(data.kind || '')) && canvas && (
              <DataRefField
                canvasId={canvas.id}
                value={data.params?.data_ref}
                onChange={(v) =>
                  updateNode(node.id, {
                    params: { ...(data.params || {}), data_ref: v },
                  })
                }
              />
            )}

            {presetDef && presetDef.params.length > 0 && (
              <>
                <div className="dim small" style={{ margin: '10px 0 6px', letterSpacing: 0.4 }}>
                  {presetDef.label} 参数
                </div>
                {presetDef.params.map((p) => (
                  <ParamField
                    key={`preset-${p.key}`}
                    def={{ key: p.key, label: p.label, default: p.default, placeholder: '' }}
                    value={data.params?.[p.key]}
                    onChange={(v) =>
                      updateNode(node.id, { params: { ...(data.params || {}), [p.key]: v } })
                    }
                  />
                ))}
              </>
            )}

            <div className="dim small" style={{ margin: '16px 0 8px', letterSpacing: 0.4 }}>
              可靠性
            </div>
            <div className="row" style={{ gap: 10 }}>
              <label className="field" style={{ flex: 1 }}>
                <span>超时（秒，0 不限）</span>
                <input
                  type="number"
                  min={0}
                  value={Number(data.params?.timeout_s ?? 120)}
                  onChange={(e) =>
                    updateNode(node.id, {
                      params: { ...(data.params || {}), timeout_s: Number(e.target.value) },
                    })
                  }
                />
              </label>
              <label className="field" style={{ flex: 1 }}>
                <span>失败重试次数</span>
                <input
                  type="number"
                  min={0}
                  max={5}
                  value={Number(data.params?.max_retries ?? 0)}
                  onChange={(e) =>
                    updateNode(node.id, {
                      params: { ...(data.params || {}), max_retries: Number(e.target.value) },
                    })
                  }
                />
              </label>
              <label className="field" style={{ flex: 1 }}>
                <span>重试退避（秒）</span>
                <input
                  type="number"
                  min={0}
                  step={0.5}
                  value={Number(data.params?.retry_backoff_s ?? 2)}
                  onChange={(e) =>
                    updateNode(node.id, {
                      params: { ...(data.params || {}), retry_backoff_s: Number(e.target.value) },
                    })
                  }
                />
              </label>
            </div>
            <label className="field">
              <span>每分钟调用上限（0 不限）</span>
              <input
                type="number"
                min={0}
                value={Number(data.params?.rate_per_minute ?? 0)}
                onChange={(e) =>
                  updateNode(node.id, {
                    params: { ...(data.params || {}), rate_per_minute: Number(e.target.value) },
                  })
                }
              />
            </label>
            <label className="field">
              <span>失败策略</span>
              <select
                value={String(data.params?.on_error ?? 'block')}
                onChange={(e) =>
                  updateNode(node.id, {
                    params: { ...(data.params || {}), on_error: e.target.value },
                  })
                }
              >
                <option value="block">阻断流程（默认）</option>
                <option value="edge">走 error 连线（失败不中断，交给错误分支）</option>
              </select>
            </label>
            <label className="field">
              <span>执行沙箱</span>
              <select
                value={String(data.params?.sandbox ?? 'inherit')}
                onChange={(e) =>
                  updateNode(node.id, {
                    params: { ...(data.params || {}), sandbox: e.target.value },
                  })
                }
              >
                <option value="inherit">跟随画布默认</option>
                <option value="none">不限制</option>
                <option value="restricted">受限（目录白名单 + 资源限制）</option>
                <option value="container">容器隔离</option>
              </select>
            </label>
            <label className="row" style={{ gap: 8 }}>
              <input
                type="checkbox"
                checked={!!data.params?.idempotent}
                onChange={(e) =>
                  updateNode(node.id, {
                    params: { ...(data.params || {}), idempotent: e.target.checked },
                  })
                }
                style={{ width: 15, height: 15 }}
              />
              <span className="small">工具调用幂等（同一次运行内重复执行不产生重复副作用）</span>
            </label>
            <div className="hint-box">
              这些是「怎么跑」的执行约束，不改变流程本身；保存后写进生成项目的节点配置。
            </div>

            <div className="hint-box" style={{ marginTop: 14 }}>
              节点类型 <code className="mono">{data.kind}</code>
              <br />
              输出端口：{(def?.outputs || ['out']).join(' / ')}
              <br />
              保存后在 <code className="mono">projects/{canvas?.slug}/agent.py</code> 里生成这个节点的
              <strong> 框架原生写法</strong>（LangGraph / AutoGen / CrewAI 的真实代码）
            </div>
          </>
        ) : (
          <>
            <div className="hint-box" style={{ marginBottom: 10 }}>
              这段就是 <code className="mono">projects/{canvas?.slug}/agent.py</code> 里
              「{data.label}」对应的代码块——改这里，保存后项目里的同段代码会跟着改。
              <br />
              保存时会保留你的修改，只有节点参数变化时才会重新生成。
            </div>
            <div className="row" style={{ marginBottom: 8 }}>
              <span className="badge">{data.language === 'markdown' ? 'Markdown / Skill' : 'Python'}</span>
              {data.code_touched && (
                <span className="badge" style={{ color: 'var(--warn)' }}>
                  已手改
                </span>
              )}
              <div style={{ flex: 1 }} />
              <button
                className="sm"
                onClick={() =>
                  updateNode(node.id, {
                    code: (def as any)?.default_code || '',
                    code_touched: false,
                  })
                }
                title="丢弃手改，用该节点类型的默认模板重新生成"
              >
                恢复默认模板
              </button>
            </div>
            <CodeEditor
              value={data.code}
              language={data.language}
              height={430}
              onChange={(v) => updateNode(node.id, { code: v, code_touched: true })}
            />
            <div className="hint-box">
              保存后会原样写进 <code className="mono">agent.py</code>，直接
              <code className="mono"> python agent.py</code> 就能跑。
              ctx 提供 llm / agent / tool / http / search / skill / remember / retrieve 等能力，
              详见项目里的 <code className="mono">runtime_sdk.py</code>。
            </div>
          </>
        )}
      </div>

      <div className="inspector-foot">
        <button className="sm" onClick={() => duplicateNode(node.id)}>
          复制
        </button>
        <button className="sm danger" onClick={() => removeNode(node.id)}>
          删除
        </button>
        <div style={{ flex: 1 }} />
        <span className="dim small">改动会在点「保存」后落盘</span>
      </div>

      {showModel && <NodeModelModal nodeId={node.id} onClose={() => setShowModel(false)} />}
    </div>
  )
}
