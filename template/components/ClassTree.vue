<script setup lang="ts">
import { computed } from 'vue'
import { useSteps } from '../composables/useSteps'

/**
 * 클래스 트리. 클래스를 UML 상자(이름, 속성, 메소드)로 그리고 자식에서 부모로 상속 화살표를 긋는다.
 * lookup을 주면 from 클래스에서 시작해 부모 쪽으로 올라가며 이름을 찾는 순서를 한 상태씩 보인다.
 *   상태 0은 그림만, 상태 k는 k번째로 찾아보는 클래스. 이름이 정의된 클래스에서 끝난다.
 */
interface ClassSpec { name: string, attrs?: string[], methods?: string[], parent?: string }

const props = defineProps<{
  classes: ClassSpec[]
  lookup?: { from: string, name: string }
  /** 그림 아래의 캡션 */
  caption?: string
}>()

// 치수(px). CSS가 같은 값을 변수로 받아 쓴다.
const FS = 26
const CH = FS * 0.6
const ROW = 38
const HEAD = 50
const PADX = 20
const SEC_PAD = 10
const EDGE = 2
const GAP_X = 72
const GAP_Y = 96
const TRI_W = 26
const TRI_H = 20
const CHIP_GAP = 18

function units(s: string) {
  let n = 0
  for (const ch of s)
    n += ch.charCodeAt(0) < 0x2E80 ? 1 : 1.45
  return n
}

const byName = computed(() => new Map(props.classes.map(c => [c.name, c])))

const boxW = computed(() => {
  const texts = props.classes.flatMap(c => [c.name, ...(c.attrs ?? []), ...(c.methods ?? []).map(m => `${m}()`)])
  return Math.max(200, Math.ceil(Math.max(...texts.map(units)) * CH + 2 * PADX + 2 * EDGE))
})

function boxH(c: ClassSpec) {
  const sec = (n: number) => n ? 2 * SEC_PAD + n * ROW + EDGE : 0
  return EDGE + HEAD + sec(c.attrs?.length ?? 0) + sec(c.methods?.length ?? 0) + EDGE
}

// 가지런한 배치. 잎은 왼쪽부터 한 칸씩, 부모는 자식들의 가운데 위에 둔다.
const layout = computed(() => {
  const kids = new Map<string | undefined, ClassSpec[]>()
  for (const c of props.classes) {
    const p = c.parent && byName.value.has(c.parent) ? c.parent : undefined
    kids.set(p, [...(kids.get(p) ?? []), c])
  }
  const col = new Map<string, number>()
  const depth = new Map<string, number>()
  const next: number[] = []
  function shift(c: ClassSpec, by: number) {
    col.set(c.name, col.get(c.name)! + by)
    const d = depth.get(c.name)!
    next[d] = Math.max(next[d] ?? 0, col.get(c.name)! + 1)
    for (const k of kids.get(c.name) ?? [])
      shift(k, by)
  }
  function place(c: ClassSpec, d: number) {
    depth.set(c.name, d)
    const cs = kids.get(c.name) ?? []
    cs.forEach(k => place(k, d + 1))
    const at = cs.length ? (col.get(cs[0].name)! + col.get(cs[cs.length - 1].name)!) / 2 : (next[d] ?? 0)
    col.set(c.name, at)
    if (at < (next[d] ?? 0))
      shift(c, next[d] - at)
    else
      next[d] = at + 1
  }
  for (const r of kids.get(undefined) ?? [])
    place(r, 0)

  // 깊이마다 가장 높은 상자에 맞춰 줄을 잡는다.
  const rowH: number[] = []
  for (const c of props.classes) {
    const d = depth.get(c.name)!
    rowH[d] = Math.max(rowH[d] ?? 0, boxH(c))
  }
  const rowY: number[] = []
  let y = 0
  rowH.forEach((h, d) => {
    rowY[d] = y
    y += h + GAP_Y
  })
  const unit = boxW.value + GAP_X
  const boxes = new Map(props.classes.map(c => [c.name, {
    x: col.get(c.name)! * unit,
    y: rowY[depth.get(c.name)!],
    h: boxH(c),
  }]))
  return {
    kids,
    boxes,
    width: Math.max(0, ...col.values()) * unit + boxW.value,
    height: y - GAP_Y,
  }
})

// 이름을 찾아 올라가는 길
const path = computed(() => {
  const out: { cls: string, found: boolean }[] = []
  if (!props.lookup)
    return out
  let c = byName.value.get(props.lookup.from)
  while (c) {
    const found = !!c.attrs?.includes(props.lookup.name) || !!c.methods?.includes(props.lookup.name)
    out.push({ cls: c.name, found })
    if (found)
      break
    c = c.parent ? byName.value.get(c.parent) : undefined
  }
  return out
})

const state = useSteps(() => path.value.length + 1)
const here = computed(() => state.value > 0 ? path.value[state.value - 1] : null)

const isMethod = computed(() => props.classes.some(c => c.methods?.includes(props.lookup?.name ?? '')))
const needle = computed(() => props.lookup ? `${props.lookup.name}${isMethod.value ? '()' : ''}` : '')

/** 클래스 상자 안에서 이름이 적힌 줄의 가운데 높이. 그 이름이 없으면 메소드 칸(없으면 상자)의 가운데. */
function rowCenter(c: ClassSpec, name: string) {
  const na = c.attrs?.length ?? 0
  const nm = c.methods?.length ?? 0
  const attrsTop = EDGE + HEAD
  const methodsTop = attrsTop + (na ? 2 * SEC_PAD + na * ROW + EDGE : 0)
  const ia = c.attrs?.indexOf(name) ?? -1
  const im = c.methods?.indexOf(name) ?? -1
  if (ia >= 0)
    return { y: attrsTop + SEC_PAD + ia * ROW + ROW / 2, hit: true }
  if (im >= 0)
    return { y: methodsTop + SEC_PAD + im * ROW + ROW / 2, hit: true }
  if (nm)
    return { y: methodsTop + SEC_PAD + nm * ROW / 2, hit: false }
  return { y: boxH(c) / 2, hit: false }
}

// 찾는 이름을 적은 표지. 지금 찾아보는 클래스 옆에 붙어 길을 따라 올라간다.
// 놓는 쪽은 출발한 클래스가 그림의 왼쪽 절반에 있으면 왼쪽, 아니면 오른쪽이다.
const chipW = computed(() => Math.ceil(units(needle.value) * 22 * 0.6 + 12 + 64 + 2 * 12 + 4))
const chipSide = computed(() => {
  const b = props.lookup && layout.value.boxes.get(props.lookup.from)
  return b && b.x + boxW.value / 2 < layout.value.width / 2 ? 'left' : 'right'
})
const chip = computed(() => {
  // 클릭 전에는 출발할 자리에 숨겨 둔다.
  const at = here.value ?? path.value[0]
  if (!at)
    return null
  const b = layout.value.boxes.get(at.cls)!
  const r = rowCenter(byName.value.get(at.cls)!, props.lookup!.name)
  return {
    x: chipSide.value === 'left' ? b.x - CHIP_GAP - chipW.value : b.x + boxW.value + CHIP_GAP,
    y: b.y + r.y,
    found: at.found,
    shown: !!here.value,
  }
})

// 찾은 줄에 치는 빨간 상자
const hit = computed(() => {
  const at = here.value
  if (!at?.found)
    return null
  const b = layout.value.boxes.get(at.cls)!
  const r = rowCenter(byName.value.get(at.cls)!, props.lookup!.name)
  return { x: b.x + 8, y: b.y + r.y - ROW / 2 + 1, w: boxW.value - 16, h: ROW - 2 }
})

// 상속 화살표. 부모 아래에 속이 빈 삼각형을 두고, 자식들은 가로줄 하나에 모여 올라간다.
const wires = computed(() => {
  const L = layout.value
  const visited = path.value.slice(0, state.value).map(p => p.cls)
  const tris: { key: string, d: string }[] = []
  const lines: { key: string, d: string, on: boolean }[] = []
  for (const [pname, cs] of L.kids) {
    if (!pname)
      continue
    const p = L.boxes.get(pname)!
    const px = p.x + boxW.value / 2
    const py = p.y + p.h
    const busY = py + TRI_H + (GAP_Y - TRI_H) / 2
    tris.push({ key: pname, d: `M${px} ${py}L${px + TRI_W / 2} ${py + TRI_H}H${px - TRI_W / 2}Z` })
    for (const c of cs) {
      const b = L.boxes.get(c.name)!
      const cx = b.x + boxW.value / 2
      // 이 자식에서 부모로 이미 올라갔으면 길을 표시한다.
      const on = visited.includes(c.name) && visited.includes(pname)
      lines.push({ key: c.name, d: `M${cx} ${b.y}V${busY}H${px}V${py + TRI_H}`, on })
    }
  }
  // 표시한 길이 위에 오도록 뒤에 그린다.
  lines.sort((a, b) => Number(a.on) - Number(b.on))
  return { tris, lines }
})

// 표지가 놓일 자리만큼 양옆을 비워 그림 전체를 가운데에 둔다.
const margin = computed(() => props.lookup ? chipW.value + CHIP_GAP : 0)

const cssVars = computed(() => ({
  '--kt-fs': `${FS}px`,
  '--kt-row': `${ROW}px`,
  '--kt-head': `${HEAD}px`,
  '--kt-padx': `${PADX}px`,
  '--kt-sec': `${SEC_PAD}px`,
  '--kt-w': `${boxW.value}px`,
}))
</script>

<template>
  <div class="kt" :style="cssVars">
    <div class="kt-stage" :style="{ width: `${layout.width}px`, height: `${layout.height}px`, margin: `0 ${margin}px` }">
      <svg class="kt-wires" :width="layout.width" :height="layout.height">
        <path v-for="l in wires.lines" :key="l.key" class="kt-line" :class="{ 'kt-on': l.on }" :d="l.d" />
        <path v-for="t in wires.tris" :key="t.key" class="kt-tri" :d="t.d" />
      </svg>
      <div
        v-for="c in classes" :key="c.name" class="kt-box" :class="{ 'kt-here': here?.cls === c.name }" :data-class="c.name"
        :style="{ left: `${layout.boxes.get(c.name)!.x}px`, top: `${layout.boxes.get(c.name)!.y}px` }"
      >
        <div class="kt-name">
          {{ c.name }}
        </div>
        <div v-if="c.attrs?.length" class="kt-sec">
          <div v-for="a in c.attrs" :key="a" class="kt-row">
            {{ a }}
          </div>
        </div>
        <div v-if="c.methods?.length" class="kt-sec">
          <div v-for="m in c.methods" :key="m" class="kt-row">
            {{ m }}()
          </div>
        </div>
      </div>
      <div
        v-if="hit" class="kt-hit"
        :style="{ left: `${hit.x}px`, top: `${hit.y}px`, width: `${hit.w}px`, height: `${hit.h}px` }"
      />
      <div
        v-if="chip" class="kt-chip" :class="[`kt-${chipSide}`, { 'kt-shown': chip.shown }]"
        :style="{ left: `${chip.x}px`, top: `${chip.y}px`, width: `${chipW}px` }"
      >
        <span class="kt-needle">{{ needle }}</span>
        <span :key="String(chip.found)" class="kt-pill" :class="chip.found ? 'kt-found' : 'kt-none'">{{ chip.found ? '찾음' : '없음' }}</span>
      </div>
    </div>
    <div v-if="caption" class="figcap">
      {{ caption }}
    </div>
  </div>
</template>

<style>
/* --kt-*는 위 script의 치수이다. */
.kt {
  display: flex;
  flex-direction: column;
  align-items: center;
  font-family: var(--mono);
  font-size: var(--kt-fs);
  font-weight: 500;
  line-height: var(--kt-row);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.kt-stage {
  position: relative;
  flex: none;
}
.kt-wires {
  position: absolute;
  left: 0;
  top: 0;
  overflow: visible;
}
.kt-line {
  fill: none;
  stroke: var(--ink);
  stroke-width: 2;
  transition: stroke 0.3s, stroke-width 0.3s;
}
.kt-line.kt-on {
  stroke: var(--band-bar);
  stroke-width: 4;
}
.kt-tri {
  fill: var(--paper);
  stroke: var(--ink);
  stroke-width: 2;
  stroke-linejoin: round;
}
.kt-box {
  position: absolute;
  box-sizing: border-box;
  width: var(--kt-w);
  border: 2px solid var(--ink);
  border-radius: var(--r-box);
  overflow: hidden;
  background: var(--paper);
  white-space: nowrap;
  transition: box-shadow 0.3s;
}
.kt-name {
  height: var(--kt-head);
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 700;
  line-height: var(--kt-head);
  text-align: center;
  transition: background-color 0.3s, color 0.3s;
}
.kt-sec {
  padding: var(--kt-sec) 0;
  border-top: 2px solid var(--ink);
}
.kt-row {
  height: var(--kt-row);
  padding: 0 var(--kt-padx);
}
/* 지금 찾아보는 클래스 */
.kt-box.kt-here {
  box-shadow: 0 0 0 4px var(--band-bar);
}
.kt-box.kt-here .kt-name {
  background: var(--band);
  color: var(--ink);
}
.kt-hit {
  position: absolute;
  border: 3px solid var(--red);
  border-radius: var(--r-sm);
  pointer-events: none;
}
/* 찾는 이름과 결과 표지 */
.kt-chip {
  position: absolute;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-sizing: border-box;
  height: 48px;
  margin-top: -24px;
  padding: 0 10px 0 12px;
  border: 2px solid var(--band-bar);
  border-radius: var(--r-box);
  background: var(--paper);
  font-size: var(--fs-code-s);
  font-weight: 700;
  line-height: 44px;
  white-space: nowrap;
  opacity: 0;
  transition: left 0.45s cubic-bezier(0.3, 0.7, 0.2, 1), top 0.45s cubic-bezier(0.3, 0.7, 0.2, 1), opacity 0.3s;
}
.kt-chip.kt-shown {
  opacity: 1;
}
.kt-pill {
  padding: 0 12px;
  border-radius: var(--r-tag);
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: var(--lh-small);
}
.kt-pill.kt-none {
  background: #e6e6e6;
  color: #404040;
}
.kt-pill.kt-found {
  background: #dcfce7;
  color: #166534;
}
</style>
