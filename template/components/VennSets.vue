<script setup lang="ts">
import { computed } from 'vue'
import { useSteps } from '../composables/useSteps'

type Op = '|' | '&' | '-' | '^'
type Region = 'left' | 'both' | 'right'
type Pt = [number, number]

const props = withDefaults(defineProps<{
  a: number[]
  b: number[]
  /** 두 집합의 변수 이름 */
  names?: [string, string]
  /** 클릭마다 차례로 보일 연산 */
  ops?: Op[]
  caption?: string
}>(), {
  names: () => ['s1', 's2'],
  ops: () => [],
})

// 그림의 치수(px): 원의 반지름, 두 중심 사이, 이름 줄의 높이, 원소 글자 크기
const R = 160
const D = 184
const TOP = 46
const PAD = 6
const FS = 26
const W = 2 * R + D + 2 * PAD
const H = TOP + 2 * R + PAD
const ax = PAD + R
const bx = ax + D
const cy = TOP + R

/** 연산마다 결과에 드는 구역 */
const PARTS: Record<Op, Region[]> = {
  '|': ['left', 'both', 'right'],
  '&': ['both'],
  '-': ['left'],
  '^': ['left', 'right'],
}

const REGIONS: Region[] = ['left', 'both', 'right']

const state = useSteps(() => props.ops.length + 1)
const op = computed<Op | null>(() => state.value > 0 ? props.ops[state.value - 1] : null)
const lit = computed(() => new Set<Region>(op.value ? PARTS[op.value] : []))

const sorted = (xs: Iterable<number>) => [...new Set(xs)].sort((x, y) => x - y)
const sets = computed(() => {
  const a = sorted(props.a)
  const b = sorted(props.b)
  const inA = new Set(a)
  const inB = new Set(b)
  return {
    left: a.filter(x => !inB.has(x)),
    both: a.filter(x => inB.has(x)),
    right: b.filter(x => !inA.has(x)),
  } as Record<Region, number[]>
})

// 구역의 테두리. 두 원이 만나는 점은 (mx, cy ± dy)이다.
const mx = (ax + bx) / 2
const dy = Math.sqrt(R * R - (D / 2) ** 2)
const top = `${mx} ${cy - dy}`
const bottom = `${mx} ${cy + dy}`
const arc = (large: 0 | 1, sweep: 0 | 1, to: string) => `A${R} ${R} 0 ${large} ${sweep} ${to}`
const SHAPES: Record<Region | 'all', string> = {
  left: `M${top}${arc(1, 0, bottom)}${arc(0, 1, top)}Z`,
  both: `M${top}${arc(0, 1, bottom)}${arc(0, 1, top)}Z`,
  right: `M${top}${arc(1, 1, bottom)}${arc(0, 0, top)}Z`,
  all: `M${top}${arc(1, 0, bottom)}${arc(1, 0, top)}Z`,
}
/** 연산마다 결과의 바깥 테두리 */
const OUTLINES: Record<Op, string> = {
  '|': SHAPES.all,
  '&': SHAPES.both,
  '-': SHAPES.left,
  '^': SHAPES.left + SHAPES.right,
}

/**
 * 구역 안에 원소 n개를 고르게 놓는다. 두 원의 테두리에서 margin 이상 떨어진 격자점만 후보로 삼고,
 * 서로 가장 먼 점들에서 시작해 각자 가까운 후보들의 가운데로 옮기기를 되풀이한다.
 */
function spread(region: Region, n: number, margin: number): Pt[] {
  if (!n)
    return []
  const cand: Pt[] = []
  for (let y = TOP; y <= H; y += 4) {
    for (let x = 0; x <= W; x += 4) {
      const da = Math.hypot(x - ax, y - cy)
      const db = Math.hypot(x - bx, y - cy)
      const inA = da <= R - margin
      const inB = db <= R - margin
      const ok = region === 'both'
        ? inA && inB
        : region === 'left' ? inA && db >= R + margin : inB && da >= R + margin
      if (ok)
        cand.push([x, y])
    }
  }
  if (!cand.length)
    return []
  const dist = (p: Pt, q: Pt) => Math.hypot(p[0] - q[0], p[1] - q[1])
  const mean = (ps: Pt[]): Pt => [ps.reduce((s, p) => s + p[0], 0) / ps.length, ps.reduce((s, p) => s + p[1], 0) / ps.length]
  const nearest = (to: Pt) => cand.reduce((best, p) => dist(p, to) < dist(best, to) ? p : best)
  let pts: Pt[] = [nearest(mean(cand))]
  while (pts.length < n)
    pts.push(cand.reduce((best, p) => Math.min(...pts.map(q => dist(p, q))) > Math.min(...pts.map(q => dist(best, q))) ? p : best))
  for (let round = 0; round < 40; round++) {
    const groups: Pt[][] = pts.map(() => [])
    for (const p of cand) {
      let k = 0
      for (let i = 1; i < pts.length; i++) {
        if (dist(p, pts[i]) < dist(p, pts[k]))
          k = i
      }
      groups[k].push(p)
    }
    pts = groups.map((g, i) => g.length ? nearest(mean(g)) : pts[i])
  }
  // 위에서 아래로, 같은 높이에서는 왼쪽에서 오른쪽으로 번호를 준다.
  return pts.sort((p, q) => Math.abs(p[1] - q[1]) > FS * 0.6 ? p[1] - q[1] : p[0] - q[0])
}

const items = computed(() => {
  const all = [...props.a, ...props.b]
  const widest = Math.max(1, ...all.map(x => String(x).length)) * FS * 0.6
  const margin = Math.max(22, Math.hypot(widest / 2, FS * 0.36) + 8)
  return REGIONS.flatMap((region) => {
    const values = sets.value[region]
    const pts = spread(region, values.length, margin)
    return values.map((v, i) => ({ v, region, x: pts[i]?.[0] ?? 0, y: pts[i]?.[1] ?? 0 }))
  })
})

/** 결과를 집합 리터럴로 적는다. 원소는 오름차순이고, 빈 집합은 Python처럼 set()이다. */
function result(o: Op) {
  const values = sorted(PARTS[o].flatMap(r => sets.value[r]))
  return values.length ? `{${values.join(', ')}}` : 'set()'
}
const kinds = computed(() => [...new Set(props.ops)])
const lines = computed(() => props.ops.map(o => ({ expr: `${props.names[0]} ${o} ${props.names[1]}`, value: result(o) })))
</script>

<template>
  <div class="vs">
    <svg class="vs-pic" :width="W" :height="H" :viewBox="`0 0 ${W} ${H}`">
      <path v-for="r in REGIONS" :key="r" class="vs-fill" :class="{ 'vs-on': lit.has(r) }" :d="SHAPES[r]" />
      <circle class="vs-ring" :cx="ax" :cy="cy" :r="R" />
      <circle class="vs-ring" :cx="bx" :cy="cy" :r="R" />
      <path v-for="o in kinds" :key="o" class="vs-edge" :class="{ 'vs-on': op === o }" :d="OUTLINES[o]" />
      <text class="vs-name" :x="ax - D / 4" :y="TOP - 18">{{ names[0] }}</text>
      <text class="vs-name" :x="bx + D / 4" :y="TOP - 18">{{ names[1] }}</text>
      <text
        v-for="it in items" :key="`${it.region}${it.v}`" class="vs-item" :class="{ 'vs-out': op !== null && !lit.has(it.region) }"
        :x="it.x" :y="it.y"
      >{{ it.v }}</text>
    </svg>
    <!-- 모든 줄을 같은 칸에 겹쳐 두어 자리가 바뀌지 않는다. -->
    <div class="vs-lines">
      <div v-for="(line, i) in lines" :key="i" class="vs-line" :class="{ 'vs-on': state === i + 1 }">
        <span class="vs-expr">{{ line.expr }}</span><span class="vs-to">→</span><span class="vs-value">{{ line.value }}</span>
      </div>
    </div>
    <div v-if="caption" class="figcap">
      {{ caption }}
    </div>
  </div>
</template>

<style>
.vs {
  width: max-content;
  margin: 4px auto 0;
}
.vs-pic {
  display: block;
  margin: 0 auto;
  overflow: visible;
}
.vs-ring {
  fill: none;
  stroke: var(--muted);
  stroke-width: 2;
}
.vs-fill {
  fill: var(--accent-soft);
  opacity: 0;
  transition: opacity 0.35s;
}
.vs-fill.vs-on {
  opacity: 1;
}
.vs-edge {
  fill: none;
  stroke: var(--accent);
  stroke-width: 3.5;
  stroke-linejoin: round;
  opacity: 0;
  transition: opacity 0.35s;
}
.vs-edge.vs-on {
  opacity: 1;
}
.vs-name,
.vs-item {
  font-family: var(--mono);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
  text-anchor: middle;
  fill: var(--ink);
}
.vs-name {
  font-size: var(--fs-code);
  font-weight: 700;
}
.vs-item {
  font-size: var(--fs-code);
  font-weight: 500;
  dominant-baseline: central;
  transition: opacity 0.35s;
}
.vs-item.vs-out {
  opacity: 0.25;
}
.vs-lines {
  display: grid;
  justify-items: center;
  min-height: var(--lh-code);
  margin-top: 22px;
  font-family: var(--mono);
  font-size: var(--fs-code);
  font-weight: 500;
  line-height: var(--lh-code);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
  white-space: pre;
}
/* 앞 줄이 먼저 사라지고 다음 줄이 나온다. 두 줄의 글자가 겹쳐 보이지 않는다. */
.vs-line {
  grid-area: 1 / 1;
  opacity: 0;
  transition: opacity 0.12s;
}
.vs-line.vs-on {
  opacity: 1;
  transition: opacity 0.25s 0.12s;
}
.vs-to {
  margin: 0 18px;
  font-family: var(--sans);
  color: var(--muted);
}
.vs-value {
  color: var(--accent);
  font-weight: 700;
}
</style>
