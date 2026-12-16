<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { deckData } from '../composables/deckData'
import { useSteps } from '../composables/useSteps'

interface Arrow { from: number, to: number, label?: string }

const props = withDefaults(defineProps<{
  /** data/<name>.json (토큰이 든 파일) */
  name: string
  /** from 줄에서 to 줄로 가는 화살표 */
  arrows: Arrow[]
  /** 클릭마다 화살표 하나씩. 앞의 화살표는 흐려진다. */
  step?: boolean
  /** 상자의 너비(px). 없으면 화살표까지 들어가는 너비 */
  width?: number
  /** 긴 코드용 작은 크기 */
  dense?: boolean
}>(), { step: true, dense: false })

// 치수(px): 화살촉 길이, 줄 끝과 화살표 사이, 세로 길 사이, 알약 좌우 여백, 같은 줄에 닿는 화살표 사이
const HEAD = 11
const LEAD = 12
const LANE = 24
const ROOM = 22
const NUDGE = 9
const RADIUS = 10

const data = deckData(`${props.name}.json`)
if (!data)
  throw new Error(`CodeArrows: data/${props.name}.json이 없다`)

const state = useSteps(() => props.step ? props.arrows.length + 1 : 1)

// 줄의 자리는 그려진 뒤에 잰다: 줄마다 세로 가운데와 글자가 끝나는 곳, 알약마다 너비
const root = ref<HTMLElement>()
const geo = reactive({
  ready: false,
  rows: {} as Record<number, { mid: number, end: number }>,
  pills: [] as number[],
  h: 0,
})

function measure() {
  const lines = root.value?.querySelector<HTMLElement>('.cb-lines')
  if (!lines)
    return
  const rows: Record<number, { mid: number, end: number }> = {}
  lines.querySelectorAll<HTMLElement>('[data-line]').forEach((row) => {
    const code = row.querySelector<HTMLElement>('.cb-code')!
    rows[Number(row.dataset.line)] = { mid: row.offsetTop + row.offsetHeight / 2, end: code.offsetLeft + code.offsetWidth }
  })
  geo.rows = rows
  const pills: number[] = props.arrows.map(() => 0)
  lines.querySelectorAll<HTMLElement>('.ca-pill').forEach(el => (pills[Number(el.dataset.i)] = el.offsetWidth))
  geo.pills = pills
  geo.h = lines.offsetHeight
  geo.ready = geo.h > 0
}

// 가려진 채로 놓인 슬라이드는 크기가 0이다. 보이게 되거나 크기가 바뀌면 다시 잰다.
let watcher: ResizeObserver | undefined
onMounted(() => {
  measure()
  document.fonts?.ready.then(measure)
  if (typeof ResizeObserver !== 'undefined') {
    watcher = new ResizeObserver(measure)
    watcher.observe(root.value!)
  }
})
onUnmounted(() => watcher?.disconnect())
watch(state, measure, { flush: 'post' })

// 세로 길은 짧은 화살표가 안쪽이다. 긴 화살표가 짧은 화살표를 바깥으로 감싼다.
const lanes = computed(() => {
  const order = props.arrows.map((a, i) => ({ i, span: Math.abs(a.to - a.from) })).sort((p, q) => p.span - q.span || p.i - q.i)
  const lane: number[] = []
  order.forEach((o, k) => (lane[o.i] = k))
  return lane
})

const plan = computed(() => {
  if (!geo.ready)
    return null
  const textRight = Math.max(...Object.values(geo.rows).map(r => r.end))
  const zone = Math.max(0, ...geo.pills) + 2 * ROOM // 알약이 놓이는 기둥
  const zoneLeft = textRight + LEAD + HEAD
  const laneX = (k: number) => zoneLeft + zone + k * LANE
  // 같은 줄에 닿는 끝점들은 서로 겹치지 않게 위아래로 벌린다.
  // 위로 가는 선을 위쪽에(안쪽 길부터), 아래로 가는 선을 아래쪽에(바깥 길부터) 두면 서로 엇갈리지 않는다.
  const ends = new Map<number, { i: number, up: boolean }[]>()
  props.arrows.forEach((a, i) => {
    for (const [line, other] of [[a.from, a.to], [a.to, a.from]] as const)
      ends.set(line, [...(ends.get(line) ?? []), { i, up: other < line }])
  })
  const offset: Record<string, number> = {}
  ends.forEach((list, line) => {
    list.sort((p, q) => p.up !== q.up ? (p.up ? -1 : 1) : p.up ? lanes.value[p.i] - lanes.value[q.i] : lanes.value[q.i] - lanes.value[p.i])
    list.forEach((e, j) => (offset[`${e.i}:${line}`] = (j - (list.length - 1) / 2) * NUDGE))
  })
  const items = props.arrows.map((a, i) => {
    const from = geo.rows[a.from]
    const to = geo.rows[a.to]
    if (!from || !to)
      return null
    const x = laneX(lanes.value[i])
    const y1 = from.mid + offset[`${i}:${a.from}`]
    const y2 = to.mid + offset[`${i}:${a.to}`]
    const tip = to.end + LEAD
    const pillW = geo.pills[i] ?? 0
    const pillX = zoneLeft + zone / 2
    // 알약 자리에서는 선을 끊는다. 흐려진 알약 뒤로 선이 비치지 않는다.
    const cut = a.label ? [pillX + pillW / 2 + 5, pillX - pillW / 2 - 5] : null
    const dir = Math.sign(y2 - y1) || 1
    const r = Math.min(RADIUS, Math.abs(y2 - y1) / 2)
    let d = `M${from.end + LEAD} ${y1}H${x - r}Q${x} ${y1} ${x} ${y1 + dir * r}V${y2 - dir * r}Q${x} ${y2} ${x - r} ${y2}`
    d += cut ? `H${cut[0]}M${cut[1]} ${y2}H${tip + HEAD - 3}` : `H${tip + HEAD - 3}`
    return { d, head: `M${tip} ${y2}l${HEAD} -5.5v11Z`, pillX, y2 }
  })
  return { items, width: laneX(props.arrows.length - 1) + ROOM + 6 }
})

/** 화살표 i의 모습: 지금 것, 지나간 것(흐림), 아직 안 나온 것 */
function tone(i: number) {
  if (!props.step)
    return 'ca-now'
  return i === state.value - 1 ? 'ca-now' : i < state.value - 1 ? 'ca-past' : 'ca-later'
}

const boxWidth = computed(() => props.width ?? plan.value?.width)
</script>

<template>
  <div ref="root" class="ca" :style="boxWidth ? { width: `${boxWidth}px` } : undefined">
    <CodeBox :lines="data.tokens" :file="data.file" :dense="dense">
      <template #overlay>
        <svg class="ca-svg" :height="geo.h">
          <template v-for="(a, i) in arrows" :key="i">
            <g v-if="plan?.items[i]" class="ca-arrow" :class="tone(i)">
              <path class="ca-line" :d="plan.items[i]!.d" />
              <path class="ca-head" :d="plan.items[i]!.head" />
            </g>
          </template>
        </svg>
        <template v-for="(a, i) in arrows" :key="i">
          <span
            v-if="a.label" class="ca-pill" :class="plan ? tone(i) : 'ca-later'" :data-i="i"
            :style="{ left: `${plan?.items[i]?.pillX ?? 0}px`, top: `${plan?.items[i]?.y2 ?? 0}px` }"
          >{{ a.label }}</span>
        </template>
      </template>
    </CodeBox>
  </div>
</template>

<style>
.ca-svg {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  overflow: visible;
  pointer-events: none;
}
.ca-arrow,
.ca-pill {
  transition: opacity 0.35s;
}
.ca-line {
  fill: none;
  stroke: var(--accent);
  stroke-width: 2.5;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.ca-head {
  fill: var(--accent);
  stroke: var(--accent);
  stroke-width: 1;
  stroke-linejoin: round;
}
.ca-pill {
  position: absolute;
  transform: translate(-50%, -50%);
  padding: 0 13px;
  border: 1.5px solid var(--accent);
  border-radius: var(--r-tag);
  background: var(--accent-soft);
  font-family: var(--mono);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: calc(var(--lh-small) - 2px);
  color: var(--accent);
  white-space: nowrap;
}
.ca-past {
  opacity: 0.35;
}
.ca-later {
  opacity: 0;
}
</style>
