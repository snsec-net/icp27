<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { deckData } from '../composables/deckData'
import { LADDER_LH } from '../composables/metrics'
import { offsetWithin } from '../composables/offsetWithin'
import { useSteps } from '../composables/useSteps'

const props = defineProps<{
  /** data/<name>.eval.json (tools/eval_steps.py의 결과) */
  name: string
  caption?: string
  /** 새로 나온 값 뒤에 자료형 표지를 붙인다 */
  showTypes?: boolean
}>()

type Span = [number, number]
interface Line {
  text: string
  span: Span | null
  from?: Span
  type?: string
  skipped?: Span[]
  out?: string
  error?: { type: string, message: string }
  /** 오류 메시지를 적은 마지막 줄 */
  failed?: boolean
}

const data = deckData(`${props.name}.eval.json`)
if (!data)
  throw new Error(`EvalSteps: data/${props.name}.eval.json이 없다`)
const lines: Line[] = [...data.steps]
// 오류로 끝난 식은 오류 메시지를 결과 줄 자리에 적는다.
const last = lines[lines.length - 1]
if (last.error)
  lines.push({ text: `${last.error.type}: ${last.error.message}`, span: null, failed: true })

const R = lines.length - 1 // 평가 횟수
const LH = LADDER_LH

// 상태: 0 처음 식 / 2i+1 i번째 줄의 평가할 부분에 상자 / 2i+2 평가 결과 줄 추가 / 마지막 전체 정리
const state = useSteps(() => 2 * R + 2)
const isFinal = computed(() => state.value === 2 * R + 1)
const phase = computed(() => (state.value === 0 || isFinal.value) ? -1 : (state.value - 1) % 2)
const boxed = computed(() => phase.value < 0 ? -1 : Math.floor((state.value - 1) / 2))
const shown = computed(() => isFinal.value ? R + 1 : state.value === 0 ? 1 : boxed.value + 1 + phase.value)

const KEYWORDS = new Set(['and', 'or', 'not', 'in', 'is', 'if', 'else', 'for', 'lambda'])
const TOKEN = /(?:[rbfu]{1,2})?(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|\d[\d_]*(?:\.\d*)?(?:e[+-]?\d+)?j?|\.\d+|[A-Z_\u00A1-\uFFFF][\w\u00A1-\uFFFF]*|\*\*|\/\/|[=!<>]=|\s+|./gi

function classify(t: string, next: string) {
  if (/^(?:[rbfu]{1,2})?["']/i.test(t))
    return 'str'
  if (/^\.?\d/.test(t))
    return 'num'
  if (/^[A-Z_\u00A1-\uFFFF]/i.test(t))
    return KEYWORDS.has(t) ? 'kw' : next === '(' ? 'fn' : 'id'
  return 'op'
}

interface Seg { t: string, c: string, a: number, b: number, val: boolean, skip: boolean, chip: boolean, pill: boolean }

// 상자, 새 값, 평가하지 않는 부분의 경계에서 미리 잘라 둔다.
const rows = lines.map((line, i) => {
  if (line.failed)
    return [{ t: line.text, c: 'err', a: 0, b: line.text.length, val: false, skip: false, chip: false, pill: false }]
  const skipped = line.skipped ?? []
  const cuts = new Set<number>([...(line.span ?? []), ...(line.from ?? []), ...skipped.flat()])
  const segs: Seg[] = []
  const toks = [...line.text.matchAll(TOKEN)].map(m => m[0])
  let col = 0
  toks.forEach((t, k) => {
    const c = classify(t, toks[k + 1] ?? '')
    let start = 0
    for (let j = 1; j <= t.length; j++) {
      if (j === t.length || cuts.has(col + j)) {
        const a = col + start
        const b = col + j
        segs.push({
          t: t.slice(start, j),
          c,
          a,
          b,
          val: !!line.from && a >= line.from[0] && b <= line.from[1],
          skip: skipped.some(([x, y]) => a >= x && b <= y),
          chip: !!line.from && b === line.from[1] && !!lines[i - 1]?.type,
          pill: skipped.some(([, y]) => b === y),
        })
        start = j
      }
    }
    col += t.length
  })
  return segs
})

/** i번째 줄의 평가하지 않는 부분은 그 줄을 평가할 차례부터 표시한다. */
const skipOn = (i: number) => isFinal.value || state.value >= 2 * i + 1

// 평가하면서 나온 출력. 결과 줄이 나올 때 함께 쌓인다.
const hasOut = lines.some(l => l.out)
const outText = computed(() => lines.slice(0, shown.value - 1).map(l => l.out ?? '').join(''))
const outFresh = computed(() => phase.value === 1 ? lines[boxed.value].out ?? '' : '')

const body = ref<HTMLElement>()
const box = reactive({ x: 0, y: 0, w: 0, h: 0, on: false, jump: true })

function measure() {
  const el = body.value
  const span = boxed.value >= 0 ? lines[boxed.value].span : null
  const segs = el && span
    ? [...el.querySelectorAll<HTMLElement>(`[data-l="${boxed.value}"]`)]
        .filter(s => Number(s.dataset.a) >= span[0] && Number(s.dataset.b) <= span[1])
    : []
  if (!segs.length) {
    box.on = false
    return
  }
  const first = segs[0]
  const last = segs[segs.length - 1]
  const a = offsetWithin(first, el!)
  const b = offsetWithin(last, el!)
  box.jump = !box.on
  box.x = a.x
  box.y = a.y
  box.w = b.x + last.offsetWidth - a.x
  box.h = first.offsetHeight
  box.on = true
  requestAnimationFrame(() => (box.jump = false))
}

onMounted(() => {
  measure()
  document.fonts?.ready.then(measure)
})
watch(state, measure, { flush: 'post' })
</script>

<template>
  <div class="es" :style="{ '--es-lh': `${LH}px` }">
    <div class="es-main">
      <!-- 모든 줄이 처음부터 자리를 차지한다. 아직 나오지 않은 줄은 보이지 않을 뿐이다. -->
      <div ref="body" class="es-lines">
        <div
          v-for="(segs, i) in rows" :key="i" class="es-line"
          :class="{ 'es-on': i < shown, 'es-dim': !isFinal && boxed >= 0 && i < boxed }"
        ><template v-for="(s, k) in segs" :key="k"><span
          class="es-seg" :class="[`es-${s.c}`, { 'es-val': s.val, 'es-fresh': s.val && phase === 1 && i === shown - 1, 'es-skip': s.skip && skipOn(i) }]"
          :data-l="i" :data-a="s.a" :data-b="s.b"
        >{{ s.t }}</span><span v-if="s.chip && showTypes" class="es-type">{{ lines[i - 1].type }}</span><span v-if="s.pill" class="es-pill" :class="{ 'es-on': skipOn(i) }">평가하지 않음</span></template></div>
        <div
          class="es-box" :class="{ 'es-on': box.on, 'es-jump': box.jump }"
          :style="{ left: `${box.x - 5}px`, top: `${box.y - 3}px`, width: `${box.w + 10}px`, height: `${box.h + 6}px` }"
        />
      </div>
      <div v-if="caption" class="figcap">
        {{ caption }}
      </div>
    </div>
    <OutputBox v-if="hasOut" class="es-out" :text="outText" :fresh="outFresh" />
  </div>
</template>

<style>
.es {
  display: flex;
  align-items: flex-start;
  gap: 40px;
  margin: 22px 0 0 72px;
}
.es-main {
  flex: none;
}
/* ExprLadder와 같은 크기와 줄 간격 (composables/metrics.ts의 LADDER_LH) */
.es-lines {
  position: relative;
  font-family: var(--mono);
  font-size: calc(var(--fs-code) + 8px);
  font-weight: 500;
  line-height: var(--es-lh);
  white-space: pre;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.es-line {
  height: var(--es-lh);
  opacity: 0;
  visibility: hidden;
  transform: translateY(-14px);
  transition: opacity 0.15s, transform 0s 0.15s, visibility 0s 0.15s;
}
.es-line.es-on {
  opacity: 1;
  visibility: visible;
  transform: none;
  transition: opacity 0.35s 0.1s, transform 0.35s 0.1s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.es-line.es-on.es-dim {
  opacity: 0.45;
  transition: opacity 0.35s;
}
.es-seg {
  border-radius: var(--r-sm);
  transition: background-color 0.45s, color 0.3s, box-shadow 0.45s, opacity 0.35s;
}
.es-num,
.es-id {
  color: var(--ink);
}
.es-op {
  color: var(--t-op);
}
.es-str {
  color: var(--t-str);
}
.es-kw {
  color: var(--t-kw);
}
.es-fn {
  color: var(--t-fn);
}
.es-err {
  color: #b91c1c;
  font-weight: 700;
}
.es-seg.es-val {
  color: var(--chg);
  font-weight: 700;
}
.es-seg.es-fresh {
  background: var(--chg-bg);
  box-shadow: 0 0 0 4px var(--chg-bg);
}
/* 평가하지 않는 부분: 흐리게 하고 줄을 긋는다. */
.es-seg.es-skip {
  opacity: 0.45;
  text-decoration: line-through;
  text-decoration-thickness: 3px;
  text-decoration-color: var(--muted);
}
/* 자료형 표지. 줄과 함께 나와 자리를 지킨다. */
.es-type {
  display: inline-block;
  margin-left: 14px;
  padding: 0 10px;
  border: 1px solid var(--rule);
  border-radius: var(--r-tag);
  background: var(--paper);
  font-family: var(--sans);
  font-size: var(--fs-label);
  font-weight: 700;
  line-height: 24px;
  color: var(--muted);
  vertical-align: 0.22em;
}
/* 자리는 처음부터 차지하고, 평가할 차례가 되면 보인다. */
.es-pill {
  display: inline-block;
  margin-left: 18px;
  padding: 0 14px;
  border-radius: var(--r-tag);
  background: #e6e6e6;
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: var(--lh-small);
  color: #404040;
  vertical-align: 0.2em;
  opacity: 0;
  transition: opacity 0.3s;
}
.es-pill.es-on {
  opacity: 1;
}
.es-box {
  position: absolute;
  border: 3px solid var(--red);
  border-radius: var(--r-sm);
  opacity: 0;
  pointer-events: none;
  transition:
    left 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    top 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    width 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    height 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    opacity 0.25s;
}
.es-box.es-jump {
  transition: opacity 0.25s;
}
.es-box.es-on {
  opacity: 1;
}
.es-out {
  flex: none;
  width: var(--col-r);
  margin-left: auto;
  margin-right: 0;
}
</style>
