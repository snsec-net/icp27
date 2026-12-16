<script lang="ts">
/**
 * 참조 그림. 왼쪽에 이름(프레임 카드), 오른쪽에 객체를 두고 이름에서 객체로 화살표를 긋는다.
 * 한 단계의 frames와 heap을 받아 그린다. 자료는 tools/objgraph.py가 만든다.
 */
export interface RefCell { value?: string, ref?: number }
export interface RefVar extends RefCell { name: string }
export interface RefFrame { id: string, name: string, kind: 'global' | 'local' | 'class', vars: RefVar[] }
export interface RefObj {
  kind: 'list' | 'tuple' | 'dict' | 'set' | 'instance' | 'class' | 'other'
  type: string
  items?: RefCell[]
  pairs?: [string, RefCell][]
  attrs?: [string, RefCell][]
  cls?: number
  bases?: number[]
  repr?: string
}
export interface RefStep { frames: RefFrame[], heap: Record<string, RefObj>, caption?: string }
/** 객체가 처음과 마지막으로 나타난 단계, 가장 클 때의 칸 수 */
export interface RefSlot { id: number, kind: string, type: string, first: number, last: number, size: number }

// 치수(px). CSS는 이 값을 변수로 받아 쓴다. dense는 그림이 넓어 자리가 모자랄 때 쓰는 작은 크기이다.
const HEAD = 42 // 프레임 카드 머리말
const PADY = 6 // 카드 안 위아래 여백
const PADX = 14 // 프레임 카드 안 좌우 여백
const CARD_PADX = 12 // 객체 카드 안 좌우 여백
const VAL_GAP = 10 // 이름과 값 사이
const VAL_PAD = 8 // 값 좌우 여백
const DOT = 12 // 참조를 나타내는 점
const EDGE = 3 // 테두리 두 줄
const LABEL = 24 // 객체 위의 자료형 표지
const IDX = 22 // 리스트 칸 위의 인덱스
const FRAME_GAP = 14
const LANE_GAP = 24
const GAP_MIN = 56 // 이름 칸과 객체 칸 사이. 화살표가 지나는 자리
const GAP_MAX = 112
const TIP = 11 // 화살촉 길이
const BUS = 18 // 클래스 연결선이 상자 오른쪽으로 나가는 거리

function dims(dense?: boolean) {
  return dense ? { fs: 20, row: 34, cell: 40 } : { fs: 22, row: 38, cell: 44 }
}

/** 글자 너비를 코드 글꼴의 글자 수로 어림한다. 한글은 본문 글꼴로 그려져 1.45자쯤 차지한다. */
export function textUnits(s: string) {
  let n = 0
  for (const ch of s)
    n += ch.charCodeAt(0) < 0x2E80 ? 1 : 1.45
  return n
}

export function frameTitle(f: RefFrame) {
  if (f.kind === 'global')
    return '전역 변수'
  if (f.kind === 'class')
    return `${f.name} 클래스 정의`
  return `${f.name}()의 지역 변수`
}

/** 머리말 너비 어림 (본문 글꼴 20px 굵게). 글자 종류별 너비는 Pretendard Bold에서 쟀다. */
function titleWidth(text: string) {
  let em = 0
  for (const c of text) {
    if (c.charCodeAt(0) >= 0x2E80)
      em += 0.864
    else if (c === ' ')
      em += 0.23
    else if ('ijl'.includes(c))
      em += 0.27
    else if ('frt()[]'.includes(c))
      em += 0.39
    else if (c === '_')
      em += 0.46
    else if (/[A-Z0-9mw]/.test(c))
      em += 0.72
    else
      em += 0.58
  }
  return 2 * PADX + em * 20 + 4
}

export interface RefPlan {
  /** 호출 깊이별로 잡아 둘 변수 줄 수 */
  frameRows: number[]
  /** 프레임별 이름 칸 너비(글자 수) */
  frameNch: Record<string, number>
  /** 이름 칸(프레임 카드)의 너비 */
  namesWidth: number
  /** 객체 카드별 이름 칸과 값 칸 너비(글자 수) */
  cols: Record<number, { nch: number, vch: number }>
  /** 객체 칸의 너비 */
  heapWidth: number
  /** 그림 전체가 차지하는 가장 좁은 너비 */
  minWidth: number
}

/** 이름 칸과 값 칸이 주어진 글자 수일 때 객체 카드의 너비 */
function cardWidth(c: { nch: number, vch: number } | undefined, ch: number) {
  return Math.max(132, Math.ceil(2 * CARD_PADX + (c?.nch ?? 0) * ch + VAL_GAP + (c?.vch ?? 0) * ch + 2 * VAL_PAD + EDGE))
}

/** 실행 전체를 보고 자리를 미리 잡는다. 단계가 바뀌어도 카드와 객체의 자리와 너비가 그대로이다. */
export function planRefs(steps: RefStep[], dense?: boolean): RefPlan {
  const ch = dims(dense).fs * 0.6
  const cell = dims(dense).cell
  const frameRows: number[] = []
  const frameNch: Record<string, number> = {}
  const cols: Record<number, { nch: number, vch: number }> = {}
  let namesWidth = 150
  let heapWidth = 0
  let linked = false
  for (const s of steps) {
    s.frames.forEach((f, d) => {
      frameRows[d] = Math.max(frameRows[d] ?? 0, f.vars.length)
      frameNch[f.id] = Math.max(frameNch[f.id] ?? 0, ...f.vars.map(v => textUnits(v.name)))
      namesWidth = Math.max(namesWidth, titleWidth(frameTitle(f)) + EDGE)
    })
    for (const [id, o] of Object.entries(s.heap)) {
      const c = cols[Number(id)] ??= { nch: 0, vch: 0 }
      for (const [k, v] of o.pairs ?? o.attrs ?? []) {
        c.nch = Math.max(c.nch, textUnits(k))
        c.vch = Math.max(c.vch, v.value != null ? textUnits(v.value) : 0)
      }
      linked ||= o.cls != null || !!o.bases?.length
    }
  }
  for (const s of steps) {
    for (const f of s.frames) {
      for (const v of f.vars) {
        const value = v.value != null ? textUnits(v.value) * ch + 2 * VAL_PAD : DOT
        namesWidth = Math.max(namesWidth, 2 * PADX + frameNch[f.id] * ch + VAL_GAP + value + EDGE)
      }
    }
    for (const [id, o] of Object.entries(s.heap)) {
      let w = textUnits(o.repr ?? '') * ch + 2 * CARD_PADX + EDGE
      if (o.items)
        w = o.items.reduce((a, c) => a + Math.max(cell, c.value != null ? textUnits(c.value) * ch + 20 + EDGE : 0) - 1.5, 1.5)
      else if (o.kind !== 'other')
        w = cardWidth(cols[Number(id)], ch)
      heapWidth = Math.max(heapWidth, w)
    }
  }
  namesWidth = Math.ceil(namesWidth)
  heapWidth = Math.ceil(heapWidth + (linked ? BUS + 2 : 0))
  return { frameRows, frameNch, namesWidth, cols, heapWidth, minWidth: namesWidth + GAP_MIN + heapWidth }
}
</script>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, useId, watch } from 'vue'
import { offsetWithin } from '../composables/offsetWithin'

const props = withDefaults(defineProps<{
  frames: RefFrame[]
  heap: Record<string, RefObj>
  /** 객체를 처음 나타난 순서로. 객체마다 자리를 하나씩 정해 준다. */
  order: RefSlot[]
  /** 이번 단계에 바뀐 것: '프레임id.이름', '#객체번호'(새 객체), '객체번호.칸'(인덱스, 속성 이름, 키) */
  changed?: string[]
  /** 실행 전체의 단계. 주면 카드의 줄 수와 너비를 미리 잡아 단계가 바뀌어도 자리가 움직이지 않는다. */
  steps?: RefStep[]
  /** 작은 크기 (글자 20px) */
  dense?: boolean
}>(), {
  changed: () => [],
})

const m = computed(() => dims(props.dense))
const plan = computed(() => planRefs(props.steps ?? [{ frames: props.frames, heap: props.heap }], props.dense))

const cssVars = computed(() => ({
  '--rv-fs': `${m.value.fs}px`,
  '--rv-row': `${m.value.row}px`,
  '--rv-cell': `${m.value.cell}px`,
  '--rv-head': `${HEAD}px`,
  '--rv-pady': `${PADY}px`,
  '--rv-padx': `${PADX}px`,
  '--rv-card-padx': `${CARD_PADX}px`,
  '--rv-val-gap': `${VAL_GAP}px`,
  '--rv-val-pad': `${VAL_PAD}px`,
  '--rv-dot': `${DOT}px`,
  '--rv-label': `${LABEL}px`,
  '--rv-idx': `${IDX}px`,
  '--rv-names': `${plan.value.namesWidth}px`,
  '--rv-heap': `${plan.value.heapWidth}px`,
  '--rv-gap-min': `${GAP_MIN}px`,
  '--rv-gap-max': `${GAP_MAX}px`,
}))

const changedSet = computed(() => new Set(props.changed))

function cardHeight(rows: number) {
  return PADY * 2 + Math.max(1, rows) * m.value.row + EDGE
}

// 프레임은 호출 깊이마다 자리가 하나씩 있다. 바깥 프레임의 변수가 늘어도 안쪽 카드가 밀리지 않는다.
const frameSlots = computed(() => {
  return plan.value.frameRows.map(rows => HEAD + cardHeight(rows) + FRAME_GAP)
})

function objHeight(o: RefSlot) {
  if (o.kind === 'list' || o.kind === 'tuple')
    return LABEL + IDX + m.value.cell
  if (o.kind === 'set' || o.kind === 'other')
    return LABEL + m.value.cell
  return LABEL + cardHeight(o.size)
}

// 객체는 처음 나타난 순서대로 위에서부터 한 줄씩 차지한다.
// 사는 기간이 겹치지 않는 객체는 같은 줄을 물려받고, 줄의 높이는 거기 놓일 가장 큰 객체에 맞춘다.
const lanes = computed(() => {
  const ends: number[] = []
  const heights: number[] = []
  const laneOf = new Map<number, number>()
  for (const o of props.order) {
    let k = ends.findIndex(e => e < o.first)
    if (k < 0) {
      k = ends.length
      heights.push(0)
    }
    ends[k] = o.last
    heights[k] = Math.max(heights[k], objHeight(o))
    laneOf.set(o.id, k)
  }
  const tops: number[] = []
  let y = 0
  for (const h of heights) {
    tops.push(y)
    y += h + LANE_GAP
  }
  return { laneOf, tops, height: Math.max(0, y - LANE_GAP) }
})

const slotOf = computed(() => new Map(props.order.map(o => [o.id, o])))

const objects = computed(() => Object.entries(props.heap).map(([key, o]) => {
  const id = Number(key)
  const slot = slotOf.value.get(id)
  const rows: [string, RefCell][] = o.kind === 'dict' ? (o.pairs ?? []) : (o.attrs ?? [])
  return {
    id,
    o,
    rows,
    top: lanes.value.tops[lanes.value.laneOf.get(id) ?? 0] ?? 0,
    minHeight: cardHeight(slot?.size ?? rows.length),
    minWidth: cardWidth(plan.value.cols[id], m.value.fs * 0.6),
    nch: plan.value.cols[id]?.nch ?? 0,
    fresh: changedSet.value.has(`#${id}`),
  }
}))

const height = computed(() => Math.max(
  frameSlots.value.reduce((a, b) => a + b, 0) - FRAME_GAP,
  lanes.value.height,
))

function typeLabel(o: RefObj) {
  if (o.kind === 'instance')
    return `${o.type} 객체`
  if (o.kind === 'class')
    return `${o.type} 클래스`
  return o.type
}

// 화살표와 연결선은 그린 뒤의 자리를 재어 겹쳐 그린다.
// 잰 직후에 한꺼번에 만들어 두어야, 단계가 바뀔 때 같은 화살표가 사라졌다 다시 생기지 않고 새 자리로 움직인다.
interface Rect { x: number, y: number, w: number, h: number }
interface Geo { dots: Record<string, { x: number, y: number }>, boxes: Record<string, Rect>, heapX: number }
interface Wire { key: string, d: string, hot?: boolean }
const root = ref<HTMLElement>()
const arrows = shallowRef<Wire[]>([])
const links = shallowRef<Wire[]>([])

function measure() {
  const el = root.value
  if (!el || !el.offsetWidth)
    return
  const geo: Geo = { dots: {}, boxes: {}, heapX: el.querySelector<HTMLElement>('.rv-heap')?.offsetLeft ?? 0 }
  el.querySelectorAll<HTMLElement>('[data-src]').forEach((d) => {
    const p = offsetWithin(d, el)
    geo.dots[d.dataset.src!] = { x: p.x + d.offsetWidth / 2, y: p.y + d.offsetHeight / 2 }
  })
  el.querySelectorAll<HTMLElement>('[data-box]').forEach((b) => {
    const p = offsetWithin(b, el)
    geo.boxes[b.dataset.box!] = { x: p.x, y: p.y, w: b.offsetWidth, h: b.offsetHeight }
  })
  arrows.value = drawArrows(geo)
  links.value = drawLinks(geo)
}

let observer: ResizeObserver | undefined
onMounted(() => {
  measure()
  document.fonts?.ready.then(measure)
  // 가려져 있던 슬라이드가 보이게 될 때도 다시 잰다.
  observer = new ResizeObserver(measure)
  observer.observe(root.value!)
})
onBeforeUnmount(() => observer?.disconnect())
watch(() => [props.frames, props.heap, props.order, props.changed, plan.value, props.dense], measure, { flush: 'post' })

function n(v: number) {
  return Math.round(v * 10) / 10
}

/** 꺾인 선. 모서리를 둥글게 돌린다. 점의 개수가 같으면 명령의 개수도 같아 선이 바뀔 때 이어서 움직인다. */
function bent(pts: [number, number][], r = 7) {
  let d = `M${n(pts[0][0])} ${n(pts[0][1])}`
  for (let i = 1; i < pts.length - 1; i++) {
    const [x, y] = pts[i]
    const ends = [pts[i - 1], pts[i + 1]].map(([qx, qy]) => {
      const len = Math.hypot(qx - x, qy - y)
      const k = len ? Math.min(r, len / 2) / len : 0
      return `${n(x + (qx - x) * k)} ${n(y + (qy - y) * k)}`
    })
    d += `L${ends[0]}Q${n(x)} ${n(y)} ${ends[1]}`
  }
  const last = pts[pts.length - 1]
  return `${d}L${n(last[0])} ${n(last[1])}`
}

// 화살표는 모두 대상 상자의 왼쪽 변 한가운데에서 끝난다. 같은 객체를 가리키는 화살표는 한 점에 모인다.
//   이름에서 나가는 것은 두 칸 사이를 곡선으로 건넌다.
//   객체 안의 칸에서 나가는 것은 그 상자 아래로 내려와 객체 칸 왼쪽의 빈 자리를 따라 대상까지 간다.
//   다른 상자를 가로지르지 않도록 화살표마다 내려오는 높이와 세로로 가는 자리를 조금씩 달리한다.
function drawArrows({ dots, boxes, heapX }: Geo) {
  const out: Wire[] = []
  for (const f of props.frames) {
    for (const v of f.vars) {
      const key = `${f.id}.${v.name}`
      const s = dots[key]
      const b = v.ref != null && boxes[v.ref]
      if (!s || !b)
        continue
      const ex = b.x - TIP
      const ey = b.y + b.h / 2
      const k = Math.min(90, Math.max(28, (ex - s.x) * 0.5))
      out.push({
        key,
        d: `M${n(s.x)} ${n(s.y)}C${n(s.x + k)} ${n(s.y)} ${n(ex - k)} ${n(ey)} ${n(ex)} ${n(ey)}`,
        hot: changedSet.value.has(key),
      })
    }
  }
  let lane = 0
  for (const [id, o] of Object.entries(props.heap)) {
    const own = boxes[id]
    const cells: [string | number, RefCell][] = o.items ? o.items.map((c, i) => [i, c]) : (o.pairs ?? o.attrs ?? [])
    let turn = 0
    for (const [k, c] of cells) {
      const key = `${id}.${k}`
      const s = dots[key]
      const b = c.ref != null && boxes[c.ref]
      if (!s || !b || !own)
        continue
      const below = own.y + own.h + 9 + 7 * turn++
      const gutter = heapX - 22 - 8 * lane++
      const ey = b.y + b.h / 2
      // 카드의 줄에서는 아래 줄을 지나지 않도록 먼저 오른쪽으로 나간다.
      const side = o.items ? s.x : own.x + own.w + 2 + 7 * turn
      out.push({
        key,
        d: bent([[s.x, s.y], [side, s.y], [side, below], [gutter, below], [gutter, ey], [b.x - TIP, ey]]),
        hot: changedSet.value.has(key),
      })
    }
  }
  return out
}

// 객체와 그 클래스(클래스와 부모 클래스)를 잇는 점선. 상자 오른쪽으로 나가 세로줄 하나에 모인다.
function drawLinks({ boxes }: Geo) {
  const groups = new Map<string, number[]>()
  for (const [key, o] of Object.entries(props.heap)) {
    const id = Number(key)
    if (o.cls != null)
      groups.set(`c${o.cls}`, [...(groups.get(`c${o.cls}`) ?? [o.cls]), id])
    for (const b of o.bases ?? [])
      groups.set(`b${b}`, [...(groups.get(`b${b}`) ?? [b]), id])
  }
  const out: Wire[] = []
  for (const [g, ids] of groups) {
    const rs = ids.map(id => boxes[id]).filter(Boolean)
    if (rs.length < 2)
      continue
    const bus = Math.max(...rs.map(r => r.x + r.w)) + BUS + (g[0] === 'b' ? 12 : 0)
    const ys = rs.map(r => r.y + r.h / 2)
    out.push({ key: `${g}-bus`, d: `M${n(bus)} ${n(Math.min(...ys))}V${n(Math.max(...ys))}` })
    for (const id of ids) {
      const r = boxes[id]
      if (r)
        out.push({ key: `${g}-${id}`, d: `M${n(r.x + r.w)} ${n(r.y + r.h / 2)}H${n(bus)}` })
    }
  }
  return out
}

// 화살촉 marker의 id. 한 문서에 그림이 여럿 있어도 겹치지 않는다.
const headId = `rv-head-${useId()}`
</script>

<template>
  <div ref="root" class="rv" :style="[cssVars, { height: `${height}px` }]">
    <div class="rv-frames">
      <div v-for="(h, d) in frameSlots" :key="d" class="rv-slot" :style="{ height: `${h}px` }">
        <Transition name="rv-frame">
          <div
            v-if="frames[d]" :key="frames[d].id" class="rv-frame" :class="`rv-${frames[d].kind}`"
            :data-frame="frames[d].kind === 'global' ? 'global' : frames[d].name"
            :style="{ '--rv-nch': `${plan.frameNch[frames[d].id] ?? 0}ch` }"
          >
            <div class="rv-frame-h">
              {{ frameTitle(frames[d]) }}
            </div>
            <TransitionGroup name="rv-var" tag="div" class="rv-rows">
              <div v-for="v in frames[d].vars" :key="v.name" class="rv-var" :data-var="v.name">
                <span class="rv-name">{{ v.name }}</span>
                <span
                  v-if="v.ref != null" class="rv-dot" :class="{ 'rv-hot': changedSet.has(`${frames[d].id}.${v.name}`) }"
                  :data-src="`${frames[d].id}.${v.name}`"
                />
                <span v-else :key="v.value" class="rv-val" :class="{ 'rv-chg': changedSet.has(`${frames[d].id}.${v.name}`) }">{{ v.value }}</span>
              </div>
            </TransitionGroup>
          </div>
        </Transition>
      </div>
    </div>

    <TransitionGroup name="rv-obj" tag="div" class="rv-heap">
      <div
        v-for="x in objects" :key="x.id" class="rv-obj" :class="[`rv-k-${x.o.kind}`, { 'rv-new': x.fresh }]"
        :data-obj="x.id" :style="{ top: `${x.top}px` }"
      >
        <div class="rv-label">
          {{ typeLabel(x.o) }}
        </div>
        <!-- 리스트, 튜플, 집합: 칸을 옆으로 늘어놓는다 -->
        <TransitionGroup
          v-if="x.o.items" name="rv-cell" tag="div" class="rv-cells"
          :class="{ 'rv-indexed': x.o.kind !== 'set', 'rv-empty': !x.o.items.length }" :data-box="x.id"
        >
          <div v-for="(c, i) in x.o.items" :key="i" class="rv-cell" :class="{ 'rv-chg': changedSet.has(`${x.id}.${i}`) }">
            <span v-if="x.o.kind !== 'set'" class="rv-idx">{{ i }}</span>
            <span v-if="c.ref != null" class="rv-dot" :data-src="`${x.id}.${i}`" />
            <span v-else :key="c.value" class="rv-item">{{ c.value }}</span>
          </div>
        </TransitionGroup>
        <!-- 딕셔너리, 객체, 클래스: 이름과 값을 한 줄씩 적은 카드 -->
        <div
          v-else-if="x.o.kind !== 'other'" class="rv-card" :data-box="x.id"
          :style="{ 'minWidth': `${x.minWidth}px`, 'minHeight': `${x.minHeight}px`, '--rv-knch': `${x.nch}ch` }"
        >
          <TransitionGroup name="rv-var" tag="div">
            <div v-for="[k, c] in x.rows" :key="k" class="rv-row">
              <span class="rv-key">{{ k }}</span>
              <span v-if="c.ref != null" class="rv-dot" :data-src="`${x.id}.${k}`" />
              <span v-else :key="c.value" class="rv-val" :class="{ 'rv-chg': changedSet.has(`${x.id}.${k}`) }">{{ c.value }}</span>
            </div>
          </TransitionGroup>
        </div>
        <div v-else class="rv-other" :data-box="x.id">
          {{ x.o.repr }}
        </div>
      </div>
    </TransitionGroup>

    <svg class="rv-wires">
      <defs>
        <marker :id="headId" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="10" refX="0" refY="5" orient="auto">
          <path class="rv-head" d="M0 0.4L11 5L0 9.6Z" />
        </marker>
        <marker :id="`${headId}-hot`" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="10" refX="0" refY="5" orient="auto">
          <path class="rv-head rv-hot" d="M0 0.4L11 5L0 9.6Z" />
        </marker>
      </defs>
      <TransitionGroup name="rv-wire" tag="g">
        <path v-for="l in links" :key="l.key" class="rv-link" :d="l.d" :style="{ d: `path('${l.d}')` }" />
      </TransitionGroup>
      <TransitionGroup name="rv-wire" tag="g">
        <path
          v-for="a in arrows" :key="a.key" class="rv-arrow" :class="{ 'rv-hot': a.hot }" :d="a.d" :style="{ d: `path('${a.d}')` }"
          :marker-end="`url(#${a.hot ? `${headId}-hot` : headId})`"
        />
      </TransitionGroup>
    </svg>
  </div>
</template>

<style>
/* --rv-*는 위 script의 치수이다. */
.rv {
  position: relative;
  display: flex;
  align-items: flex-start;
  font-family: var(--mono);
  font-size: var(--rv-fs);
  font-weight: 500;
  line-height: var(--rv-row);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}

/* 왼쪽: 프레임 카드 */
.rv-frames {
  flex: none;
  width: var(--rv-names);
}
.rv-slot {
  position: relative;
}
.rv-frame {
  border: 1.5px solid var(--local);
  border-radius: var(--r-box);
  overflow: hidden;
  background: var(--paper);
}
.rv-frame.rv-global {
  border-color: var(--global);
}
.rv-frame-h {
  height: var(--rv-head);
  padding: 6px var(--rv-padx);
  background: var(--local-soft);
  color: var(--local);
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: var(--lh-small);
  white-space: nowrap;
}
.rv-global .rv-frame-h {
  background: var(--global-soft);
  color: var(--global);
}
.rv-rows {
  min-height: calc(var(--rv-row) + 2 * var(--rv-pady));
  padding: var(--rv-pady) 0;
}
.rv-var,
.rv-row {
  display: flex;
  align-items: center;
  height: var(--rv-row);
  padding: 0 var(--rv-padx);
  white-space: nowrap;
}
.rv-name,
.rv-key {
  flex: none;
  min-width: var(--rv-nch);
  font-weight: 700;
}
.rv-val {
  margin-left: var(--rv-val-gap);
  padding: 0 var(--rv-val-pad);
  border-radius: var(--r-sm);
  line-height: calc(var(--rv-row) - 8px);
  transition: background-color 0.5s, color 0.5s;
}
.rv-chg {
  color: var(--chg);
  background: var(--chg-bg);
}
.rv-val.rv-chg {
  animation: rv-pop 0.5s cubic-bezier(0.2, 0.9, 0.3, 1.2);
}
/* 참조를 나타내는 점. 여기서 화살표가 나간다. */
.rv-dot {
  flex: none;
  width: var(--rv-dot);
  height: var(--rv-dot);
  border-radius: 50%;
  background: var(--ink);
  transition: background-color 0.5s;
}
.rv-var .rv-dot,
.rv-row .rv-dot {
  margin-left: auto;
}
.rv-dot.rv-hot {
  background: var(--chg);
}

/* 오른쪽: 객체 */
/* 두 칸 사이는 남는 너비만큼 벌리되 너무 좁거나 넓지 않게 한다. */
.rv-heap {
  position: relative;
  flex: none;
  align-self: stretch;
  width: var(--rv-heap);
  margin-left: clamp(var(--rv-gap-min), calc(100% - var(--rv-names) - var(--rv-heap)), var(--rv-gap-max));
}
.rv-obj {
  position: absolute;
  left: 0;
}
.rv-label {
  height: var(--rv-label);
  font-family: var(--sans);
  font-size: var(--fs-label);
  font-weight: 700;
  line-height: var(--rv-label);
  color: var(--muted);
  white-space: nowrap;
}
.rv-cells {
  display: flex;
  width: max-content;
  height: var(--rv-cell);
}
.rv-cells.rv-indexed {
  margin-top: var(--rv-idx);
}
.rv-cells.rv-empty {
  width: 26px;
  border: 1.5px solid var(--ink);
  background: var(--paper);
}
.rv-cell {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: var(--rv-cell);
  padding: 0 10px;
  border: 1.5px solid var(--ink);
  background: var(--paper);
  white-space: nowrap;
  transition: background-color 0.5s, color 0.5s;
}
.rv-cell + .rv-cell {
  margin-left: -1.5px;
}
.rv-idx {
  position: absolute;
  left: 0;
  right: 0;
  top: calc(-1.5px - var(--rv-idx));
  height: var(--rv-idx);
  text-align: center;
  font-size: var(--fs-label);
  line-height: var(--rv-idx);
  color: var(--muted);
}
.rv-new .rv-cell,
.rv-new .rv-card,
.rv-new .rv-other,
.rv-new .rv-cells.rv-empty {
  color: var(--chg);
  background: var(--chg-bg);
}
.rv-card {
  box-sizing: border-box;
  width: max-content;
  padding: var(--rv-pady) 0;
  border: 1.5px solid var(--ink);
  border-radius: var(--r-box);
  background: var(--paper);
  transition: background-color 0.5s, color 0.5s;
}
.rv-k-class .rv-card {
  background: var(--code-bg);
}
.rv-row {
  padding: 0 var(--rv-card-padx);
}
.rv-key {
  min-width: var(--rv-knch);
}
.rv-k-dict .rv-key {
  font-weight: 500;
}
.rv-other {
  width: max-content;
  height: var(--rv-cell);
  padding: 0 var(--rv-card-padx);
  border: 1.5px solid var(--ink);
  border-radius: var(--r-box);
  background: var(--paper);
  line-height: calc(var(--rv-cell) - 3px);
  white-space: nowrap;
}

/* 화살표와 연결선 */
.rv-wires {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  height: 100%;
  overflow: visible;
  pointer-events: none;
}
.rv-arrow {
  fill: none;
  stroke: var(--ink);
  stroke-width: 2;
  transition: d 0.45s cubic-bezier(0.3, 0.7, 0.2, 1), stroke 0.5s, opacity 0.3s;
}
.rv-arrow.rv-hot {
  stroke: var(--chg);
}
.rv-head {
  fill: var(--ink);
}
.rv-head.rv-hot {
  fill: var(--chg);
}
.rv-link {
  fill: none;
  stroke: var(--muted);
  stroke-width: 1.5;
  stroke-dasharray: 5 4;
  transition: d 0.45s cubic-bezier(0.3, 0.7, 0.2, 1), opacity 0.3s;
}

@keyframes rv-pop {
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
.rv-var-enter-active {
  transition: opacity 0.3s, transform 0.3s;
}
.rv-var-enter-from {
  opacity: 0;
  transform: translateX(-10px);
}
.rv-frame-enter-active {
  transition: opacity 0.35s, transform 0.35s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.rv-frame-enter-from {
  opacity: 0;
  transform: translateY(-14px) scale(0.97);
}
.rv-frame-leave-active {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  transition: opacity 0.3s;
}
.rv-frame-leave-to {
  opacity: 0;
}
.rv-obj-enter-active {
  transition: opacity 0.4s, transform 0.4s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.rv-obj-enter-from {
  opacity: 0;
  transform: scale(0.92);
}
.rv-obj-leave-active {
  transition: opacity 0.3s;
}
.rv-obj-leave-to {
  opacity: 0;
}
.rv-cell-enter-active {
  transition: opacity 0.35s, transform 0.35s cubic-bezier(0.2, 0.9, 0.3, 1.2);
}
.rv-cell-enter-from {
  opacity: 0;
  transform: scale(0.6);
}
.rv-wire-enter-active {
  transition: opacity 0.35s 0.15s;
}
.rv-wire-enter-from,
.rv-wire-leave-to {
  opacity: 0;
}
.rv-wire-leave-active {
  transition: opacity 0.2s;
}
</style>
