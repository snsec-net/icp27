<script setup lang="ts">
import { computed } from 'vue'
import { deckData } from '../composables/deckData'
import { codeMetrics } from '../composables/metrics'
import { useSteps } from '../composables/useSteps'
import { planRefs, textUnits } from './RefView.vue'
// 단계 설명 띠와 좌우 칸의 스타일(.tv-*)을 TraceViewer와 함께 쓴다.
import './TraceViewer.vue'

/**
 * 실행 과정 보기에 참조 그림을 붙인 것. 왼쪽은 TraceViewer와 같고(코드, 출력), 오른쪽이 RefView이다.
 * data/<name>.json(tools/trace.py)과 data/<name>.refs.json(tools/objgraph.py)을 읽는다. 클릭 한 번이 한 단계이다.
 */
const props = withDefaults(defineProps<{
  name: string
  /** 코드의 공백을 ␣로 표시: indent 또는 all */
  spaces?: 'indent' | 'all'
  /** 긴 코드용 작은 크기. 주지 않으면 코드의 줄 수와 길이를 보고 정한다. */
  dense?: boolean
  /** 왼쪽 칸(코드와 출력)의 너비. 주지 않으면 540px에서 시작해 코드와 출력이 들어갈 만큼 넓힌다. */
  codeWidth?: number
}>(), {
  dense: undefined,
})

const data = deckData(`${props.name}.json`)
const refs = deckData(`${props.name}.refs.json`)
const total = data.steps.length - 1

const state = useSteps(() => data.steps.length)
const step = computed(() => data.steps[state.value])
const pic = computed(() => refs.steps[state.value])

// 가장 안쪽을 뺀 프레임은 호출한 줄에서 멈춰 기다린다.
const waiting = computed<number[]>(() => step.value.frames
  .slice(0, -1)
  .map((f: any) => f.line)
  .filter((l: number | null) => l != null && l !== step.value.line))

const entered = computed(() => step.value.kind === 'call' ? step.value.callee_line : null)

const pills = computed(() => {
  const s = step.value
  if (s.cond)
    return { [s.line]: { text: `→ ${s.cond.value ? 'True' : 'False'}`, tone: s.cond.value ? 'true' : 'false' } }
  if (s.loop?.done)
    return { [s.line]: { text: '반복 종료', tone: 'neutral' } }
  return {}
})

// 배치에 쓰는 치수(px). styles/index.css의 변수에서 읽어 다른 부품과 같은 값을 쓴다.
function px(name: string, fallback: number) {
  if (typeof document === 'undefined')
    return fallback
  const v = Number.parseFloat(getComputedStyle(document.documentElement).getPropertyValue(name))
  return Number.isFinite(v) ? v : fallback
}
const BODY_W = 1280 - 2 * px('--pad-x', 56)
const BODY_H = 720 - px('--body-top', 156) - px('--body-bottom', 44)
const COL_L = px('--col-l', 664)
const COL_GAP = px('--col-gap', 24)
const TAB_H = px('--tab-h', 33)
const STACK_GAP = 16 // 코드와 출력 사이 (.tv-left의 gap)
const OUT_FS = px('--fs-out', 24)
const OUT_LH = px('--lh-out', 36)
const OUT_PAD = 36 // 출력 상자의 좌우 여백
const OUT_FIXED = px('--lh-label', 24) + 28 // 출력 상자의 머리줄과 위아래 여백

const source: string[] = data.source.replace(/\n$/, '').split('\n')
const longest = Math.max(...source.map(textUnits))
const outText: string = data.steps[total].stdout.replace(/\n$/, '')
const outLines = outText === '' ? 0 : outText.split('\n').length

function codeHeight(dense: boolean, tab: boolean) {
  const m = codeMetrics(dense)
  return (tab ? TAB_H : 0) + 2 * m.pad + source.length * m.lh + 2
}
function codeWidthOf(dense: boolean) {
  const m = codeMetrics(dense)
  return Math.ceil(m.gutter + longest * m.fs * 0.6 + 16)
}

// 코드와 출력이 본문 높이에 들어가게 크기를 고른다.
// 보통 크기 → 작은 크기 → 출력 상자를 실제 줄 수만큼만 → 파일 이름 탭을 뺌
const fit = (() => {
  const exact = OUT_FIXED + Math.max(1, outLines) * OUT_LH
  const roomy = Math.max(exact, OUT_FIXED + 2 * OUT_LH)
  const tries = [
    { dense: false, tab: true, out: roomy },
    { dense: true, tab: true, out: roomy },
    { dense: true, tab: true, out: exact },
    { dense: true, tab: false, out: exact },
  ].filter(t => props.dense == null || t.dense === props.dense)
  const ok = tries.find(t =>
    codeHeight(t.dense, t.tab) + STACK_GAP + t.out <= BODY_H
    && (t.dense || codeWidthOf(false) <= COL_L))
  return ok ?? tries[tries.length - 1]
})()

const leftWidth = computed(() => {
  if (props.codeWidth)
    return props.codeWidth
  const outNeed = Math.ceil(Math.max(0, ...outText.split('\n').map(textUnits)) * OUT_FS * 0.6 + OUT_PAD + 2)
  return Math.min(COL_L + 36, Math.max(540, codeWidthOf(fit.dense), outNeed))
})

// 그림이 오른쪽 칸에 들어가지 않으면 작은 크기로 그린다.
const picDense = computed(() => planRefs(refs.steps).minWidth > BODY_W - COL_GAP - leftWidth.value)

function cellsOf(o: any): [string, any][] {
  return o.items ? o.items.map((c: any, i: number) => [String(i), c]) : (o.pairs ?? o.attrs ?? [])
}
function same(a: any, b: any) {
  return !!a && !!b && a.value === b.value && a.ref === b.ref
}

// 앞 단계와 견주어 이번 단계에 바뀐 것. 이름은 가리키는 대상이 바뀌었을 때만 표시한다.
const changed = computed(() => {
  const k = state.value
  const out: string[] = []
  if (k === 0)
    return out
  const prev = refs.steps[k - 1]
  const cur = refs.steps[k]
  for (const f of cur.frames) {
    const before = prev.frames.find((p: any) => p.id === f.id)
    for (const v of f.vars) {
      if (!same(v, before?.vars.find((p: any) => p.name === v.name)))
        out.push(`${f.id}.${v.name}`)
    }
  }
  for (const [id, o] of Object.entries<any>(cur.heap)) {
    const before = prev.heap[id]
    if (!before) {
      out.push(`#${id}`)
      continue
    }
    const old = new Map(cellsOf(before))
    for (const [key, c] of cellsOf(o)) {
      if (!same(c, old.get(key)))
        out.push(`${id}.${key}`)
    }
  }
  return out
})

const rootStyle = computed(() => ({
  '--rt-left': `${leftWidth.value}px`,
  '--rt-out': `${fit.out}px`,
}))
</script>

<template>
  <div class="tv rt" :style="rootStyle">
    <div class="tv-cap">
      <span class="tv-step">단계 {{ state }}/{{ total }}</span>
      <span class="tv-text">{{ pic.caption ?? step.caption }}</span>
    </div>
    <div class="tv-left">
      <CodeBox
        :lines="data.tokens" :file="fit.tab ? data.file : undefined" :active="step.line"
        :waiting="waiting" :entered="entered" :pills="pills" :spaces="spaces" :dense="fit.dense"
      />
      <OutputBox :text="step.stdout" :fresh="step.stdout_new" :input-spans="data.inputs" />
    </div>
    <div class="tv-right">
      <RefView
        :frames="pic.frames" :heap="pic.heap" :order="refs.order" :changed="changed"
        :steps="refs.steps" :dense="picDense"
      />
    </div>
  </div>
</template>

<style>
/* 왼쪽 칸을 좁히고 남는 자리를 모두 그림에 준다. */
.rt .tv-left {
  width: var(--rt-left);
}
.rt .tv-right {
  left: calc(var(--rt-left) + var(--col-gap));
  right: 0;
  width: auto;
}
.rt .tv-left .ob {
  min-height: var(--rt-out);
}
</style>
