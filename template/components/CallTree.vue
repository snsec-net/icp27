<script setup lang="ts">
import { computed } from 'vue'
import { deckData } from '../composables/deckData'
import { useSteps } from '../composables/useSteps'

/**
 * 호출 트리. data/<name>.calls.json(tools/calltree.py)을 읽어 재귀 호출이 뻗고 돌아오는 과정을 그린다.
 * 상태 0은 빈 자리, 그 뒤로 호출이나 반환이 하나 일어날 때마다 한 상태이다.
 * 노드의 자리는 트리 전체를 보고 처음부터 정해 두어서, 노드가 늘어도 먼저 그린 것이 움직이지 않는다.
 */
interface CallNode { id: number, parent: number | null, func: string, args: string, ret: string | null, raised?: string }
interface CallEvent { type: 'call' | 'return', id: number }

const props = withDefaults(defineProps<{
  /** data/<name>.calls.json */
  name: string
  /** false면 클릭 없이 다 그린 트리만 보인다 */
  step?: boolean
  width?: number
  height?: number
}>(), {
  step: true,
  width: 1168,
  height: 520,
})

const data = deckData(`${props.name}.calls.json`) as { nodes: CallNode[], events: CallEvent[] }

const clicks = useSteps(() => props.step ? data.events.length + 1 : 1)
const state = computed(() => props.step ? clicks.value : data.events.length)

// 노드가 나타나는 상태와 반환하는 상태
const callAt = new Map<number, number>()
const retAt = new Map<number, number>()
data.events.forEach((e, i) => (e.type === 'call' ? callAt : retAt).set(e.id, i + 1))

function callText(n: CallNode) {
  return `${n.func}(${n.args})`
}
function retText(n: CallNode) {
  return `→ ${n.ret ?? n.raised ?? ''}`
}
function units(s: string) {
  let n = 0
  for (const ch of s)
    n += ch.charCodeAt(0) < 0x2E80 ? 1 : 1.45
  return n
}

// 가지런한 배치. 잎은 왼쪽부터 한 칸씩 놓고, 부모는 자식들의 가운데 위에 둔다.
// 같은 깊이의 앞 노드와 겹치면 그 부분 트리를 통째로 오른쪽으로 민다. 단위는 노드 한 칸이다.
const tree = (() => {
  const kids = new Map<number | null, CallNode[]>()
  for (const n of data.nodes)
    kids.set(n.parent, [...(kids.get(n.parent) ?? []), n])
  const x = new Map<number, number>()
  const depth = new Map<number, number>()
  const next: number[] = []
  function shift(n: CallNode, by: number) {
    x.set(n.id, x.get(n.id)! + by)
    const d = depth.get(n.id)!
    next[d] = Math.max(next[d] ?? 0, x.get(n.id)! + 1)
    for (const c of kids.get(n.id) ?? [])
      shift(c, by)
  }
  function place(n: CallNode, d: number) {
    depth.set(n.id, d)
    const cs = kids.get(n.id) ?? []
    cs.forEach(c => place(c, d + 1))
    const at = cs.length ? (x.get(cs[0].id)! + x.get(cs[cs.length - 1].id)!) / 2 : (next[d] ?? 0)
    x.set(n.id, at)
    if (at < (next[d] ?? 0))
      shift(n, next[d] - at)
    else
      next[d] = at + 1
  }
  for (const r of kids.get(null) ?? [])
    place(r, 0)
  const span = Math.max(0, ...x.values())
  const levels = Math.max(0, ...depth.values()) + 1
  return { x, depth, span, levels }
})()

// 글자 크기는 트리가 주어진 자리에 들어가는 가장 큰 것을 고른다.
const SIZES = [
  { fs: 26, h: 56, padX: 14, retPad: 10 },
  { fs: 22, h: 50, padX: 12, retPad: 8 },
  { fs: 20, h: 46, padX: 10, retPad: 7 },
]
const callCh = Math.max(...data.nodes.map(n => units(callText(n))))
const retCh = Math.max(...data.nodes.map(n => units(retText(n))))

const geo = computed(() => {
  let pick = null as null | { s: typeof SIZES[0], callW: number, retW: number, boxW: number, unit: number, gapY: number }
  for (const s of SIZES) {
    const ch = s.fs * 0.6
    const callW = Math.ceil(callCh * ch + 2 * s.padX)
    const retW = Math.ceil(retCh * ch + 2 * s.retPad)
    const boxW = callW + retW + 4
    const unit = tree.span ? Math.min((props.width - boxW) / tree.span, boxW + 64) : 0
    const gapY = tree.levels > 1 ? Math.min((props.height - s.h) / (tree.levels - 1), 168) : 0
    pick = { s, callW, retW, boxW, unit, gapY }
    if ((!tree.span || unit >= boxW + 14) && (tree.levels < 2 || gapY >= s.h + 22))
      break
  }
  const g = pick!
  const left = (props.width - (tree.span * g.unit + g.boxW)) / 2
  const pos = new Map<number, { x: number, y: number }>()
  for (const n of data.nodes)
    pos.set(n.id, { x: Math.round(left + tree.x.get(n.id)! * g.unit), y: Math.round(tree.depth.get(n.id)! * g.gapY) })
  return { ...g, pos }
})

const nodes = computed(() => data.nodes
  .filter(n => state.value >= callAt.get(n.id)!)
  .map((n) => {
    const p = geo.value.pos.get(n.id)!
    const from = n.parent == null ? p : geo.value.pos.get(n.parent)!
    const done = retAt.has(n.id) && state.value >= retAt.get(n.id)!
    return {
      id: n.id,
      call: callText(n),
      ret: retText(n),
      x: p.x,
      y: p.y,
      dx: from.x - p.x,
      dy: from.y - p.y,
      done,
      // 호출되었고 아직 돌아오지 않은 노드가 뿌리에서 지금 호출까지의 길이다.
      on: !done,
      fresh: state.value === retAt.get(n.id),
    }
  }))

const edges = computed(() => nodes.value
  .filter(n => data.nodes[n.id].parent != null)
  .map((n) => {
    const g = geo.value
    const p = g.pos.get(data.nodes[n.id].parent!)!
    return {
      id: n.id,
      d: `M${p.x + g.boxW / 2} ${p.y + g.s.h}L${n.x + g.boxW / 2} ${n.y}`,
      on: n.on,
    }
  }))

const rootStyle = computed(() => ({
  'width': `${props.width}px`,
  'height': `${props.height}px`,
  '--ct-fs': `${geo.value.s.fs}px`,
  '--ct-h': `${geo.value.s.h}px`,
  '--ct-call': `${geo.value.callW}px`,
  '--ct-ret': `${geo.value.retW}px`,
}))
</script>

<template>
  <div class="ct" :style="rootStyle">
    <svg class="ct-edges" :width="width" :height="height">
      <TransitionGroup name="ct-edge" tag="g">
        <path v-for="e in edges" :key="e.id" class="ct-edge" :class="{ 'ct-on': e.on }" :d="e.d" pathLength="1" />
      </TransitionGroup>
    </svg>
    <TransitionGroup name="ct-node" tag="div" class="ct-nodes">
      <div
        v-for="n in nodes" :key="n.id" class="ct-node" :class="{ 'ct-on': n.on, 'ct-done': n.done }" :data-call="n.call"
        :style="{ 'left': `${n.x}px`, 'top': `${n.y}px`, '--ct-dx': `${n.dx}px`, '--ct-dy': `${n.dy}px` }"
      >
        <span class="ct-call">{{ n.call }}</span>
        <span class="ct-ret"><span v-if="n.done" class="ct-val" :class="{ 'ct-fresh': n.fresh }">{{ n.ret }}</span></span>
      </div>
    </TransitionGroup>
  </div>
</template>

<style>
.ct {
  position: relative;
  font-family: var(--mono);
  font-size: var(--ct-fs);
  font-weight: 500;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.ct-edges {
  position: absolute;
  left: 0;
  top: 0;
  overflow: visible;
}
.ct-edge {
  fill: none;
  stroke: var(--accent);
  stroke-width: 2;
  transition: stroke 0.3s, stroke-width 0.3s;
}
.ct-edge.ct-on {
  stroke: var(--band-bar);
  stroke-width: 3.5;
}
/* 노드 하나: 왼쪽에 호출, 오른쪽에 반환값이 들어갈 칸 */
.ct-node {
  position: absolute;
  display: flex;
  box-sizing: border-box;
  height: var(--ct-h);
  border: 2px solid var(--accent);
  border-radius: var(--r-box);
  overflow: hidden;
  background: var(--paper);
  line-height: calc(var(--ct-h) - 4px);
  white-space: nowrap;
  transition: background-color 0.35s, border-color 0.35s;
}
.ct-call {
  width: var(--ct-call);
  text-align: center;
}
.ct-ret {
  display: flex;
  align-items: center;
  justify-content: center;
  width: var(--ct-ret);
  border-left: 2px solid var(--accent);
  transition: border-color 0.35s;
}
/* 뿌리에서 지금 호출까지의 길 */
.ct-node.ct-on {
  border-color: var(--band-bar);
  background: var(--band);
}
.ct-node.ct-on .ct-ret {
  border-left-color: var(--band-bar);
}
/* 반환을 마친 호출 */
.ct-node.ct-done {
  background: var(--accent-soft);
}
.ct-val {
  padding: 0 6px;
  border-radius: var(--r-sm);
  color: var(--chg);
  font-weight: 700;
  line-height: calc(var(--ct-h) - 20px);
  transition: background-color 0.5s;
}
.ct-val.ct-fresh {
  background: var(--chg-bg);
  animation: ct-pop 0.5s cubic-bezier(0.2, 0.9, 0.3, 1.2);
}
@keyframes ct-pop {
  0% {
    transform: scale(0.6);
    opacity: 0;
  }
  60% {
    transform: scale(1.12);
    opacity: 1;
  }
  100% {
    transform: scale(1);
  }
}
/* 새 노드는 부모 자리에서 가지를 따라 내려온다. */
.ct-node-enter-active {
  transition: transform 0.4s cubic-bezier(0.2, 0.8, 0.2, 1), opacity 0.3s, background-color 0.35s, border-color 0.35s;
}
.ct-node-enter-from {
  opacity: 0;
  transform: translate(var(--ct-dx), var(--ct-dy)) scale(0.7);
}
.ct-edge-enter-active {
  stroke-dasharray: 1;
  transition: stroke-dashoffset 0.4s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.ct-edge-enter-from {
  stroke-dashoffset: 1;
}
</style>
