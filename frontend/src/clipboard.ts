/**
 * 画布节点的复制 / 剪切 / 粘贴。
 *
 * 剪贴板走「应用内」那一份（内存 + localStorage），不碰系统剪贴板：
 * 1. 不需要 clipboard 权限，也不会弹授权框；
 * 2. 不会把节点 JSON 覆盖掉用户正在复制的文字——在代码框里 Ctrl+V 仍是原样粘贴。
 * 代价是跨浏览器/跨设备用不了，但对画布内复制粘贴足够。
 */
import type { AgentNode, AgentOrg, FlowEdge } from './types'

const MAGIC = 'mineagent.nodes.v1'
const STORAGE_KEY = 'mineagent.canvas.clipboard'

export type ClipPayload = {
  magic: string
  nodes: AgentNode[]
  edges: FlowEdge[]
}

/** 连续粘贴时依次错开的距离，复制时归零 */
const OFFSET_STEP = 32
let pasteSeq = 0

export function resetPasteOffset(): void {
  pasteSeq = 0
}

/** 当前选中的节点 id：多选优先，没多选就退回单选的那个。 */
export function selectionIds(nodes: AgentNode[], selectedNodeId: string | null): string[] {
  const picked = nodes.filter((n) => n.selected).map((n) => n.id)
  if (picked.length) return picked
  return selectedNodeId ? [selectedNodeId] : []
}

/** 挑出选中的节点，以及两端都在选区里的连线（一头在外面的线不带）。 */
export function buildPayload(
  nodes: AgentNode[],
  edges: FlowEdge[],
  ids: string[],
): ClipPayload | null {
  if (!ids.length) return null
  const picked = new Set(ids)
  const pickedNodes = nodes.filter((n) => picked.has(n.id))
  if (!pickedNodes.length) return null
  return {
    magic: MAGIC,
    nodes: pickedNodes,
    edges: edges.filter((e) => picked.has(e.source) && picked.has(e.target)),
  }
}

export function serialize(payload: ClipPayload): string {
  return JSON.stringify(payload)
}

export function parse(text: string | null): ClipPayload | null {
  if (!text) return null
  try {
    const data = JSON.parse(text)
    if (!data || data.magic !== MAGIC) return null
    if (!Array.isArray(data.nodes) || !data.nodes.length) return null
    return {
      magic: MAGIC,
      nodes: data.nodes as AgentNode[],
      edges: Array.isArray(data.edges) ? (data.edges as FlowEdge[]) : [],
    }
  } catch {
    return null
  }
}

/* ------------------------------------------------------------------ */
/* 读写                                                               */
/* ------------------------------------------------------------------ */
let memory: string | null = null

export function write(payload: ClipPayload): void {
  const text = serialize(payload)
  memory = text
  try {
    localStorage.setItem(STORAGE_KEY, text)
  } catch {
    /* 隐私模式 / 配额满：只留内存里的这份 */
  }
  resetPasteOffset()
}

export function read(): ClipPayload | null {
  if (memory) return parse(memory)
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) {
      memory = stored
      return parse(stored)
    }
  } catch {
    /* 读不到就当没有 */
  }
  return null
}

/* ------------------------------------------------------------------ */
/* 粘贴时换新 id / 新名字                                              */
/* ------------------------------------------------------------------ */
const nameOf = (n: AgentNode) => String(n.data?.name || '')

function uniqueName(base: string, used: Set<string>): string {
  const root = `${base || 'node'}_copy`
  if (!used.has(root)) {
    used.add(root)
    return root
  }
  let i = 2
  while (used.has(`${root}${i}`)) i += 1
  used.add(`${root}${i}`)
  return `${root}${i}`
}

function remapOrg(org: AgentOrg | undefined, idMap: Map<string, string>): AgentOrg {
  return {
    superior: idMap.get(org?.superior || '') || '',
    subordinates: (org?.subordinates || []).map((x) => idMap.get(x)).filter((x): x is string => !!x),
    peers: (org?.peers || []).map((x) => idMap.get(x)).filter((x): x is string => !!x),
  }
}

/**
 * 把剪贴板里的节点实例化到当前画布：换 id、错开位置、名字去重、
 * 组织关系只保留选区内互指的边（指向选区外的悬空引用清掉）。
 */
export function instantiate(
  payload: ClipPayload,
  existing: AgentNode[],
): { nodes: AgentNode[]; edges: FlowEdge[] } {
  const offset = OFFSET_STEP * (pasteSeq + 1)
  pasteSeq += 1

  const idMap = new Map<string, string>()
  payload.nodes.forEach((n, i) => {
    idMap.set(
      n.id,
      `n_${Date.now().toString(36)}_${i}_${Math.random().toString(36).slice(2, 6)}`,
    )
  })

  const used = new Set(existing.map(nameOf))
  const nodes = payload.nodes.map((n) => {
    const id = idMap.get(n.id) as string
    return {
      ...n,
      id,
      position: {
        x: (n.position?.x || 0) + offset,
        y: (n.position?.y || 0) + offset,
      },
      selected: true,
      dragging: false,
      data: {
        ...n.data,
        name: uniqueName(nameOf(n), used),
        status: 'idle' as const,
        org: remapOrg(n.data?.org as AgentOrg | undefined, idMap),
      },
    } as AgentNode
  })

  const edges = payload.edges.map((e, i) => {
    const source = idMap.get(e.source) as string
    const target = idMap.get(e.target) as string
    return {
      ...e,
      id: `e_${source}_${e.sourceHandle || 'out'}_${target}_${i}`,
      source,
      target,
      selected: false,
    } as FlowEdge
  })

  return { nodes, edges }
}
