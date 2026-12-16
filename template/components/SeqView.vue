<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { useSteps } from '../composables/useSteps'

/**
 * 순서열 그림. 리스트, 튜플, 문자열을 번호가 붙은 칸으로 그리고, 인덱싱과 슬라이싱을 한 단계씩 보인다.
 *   <SeqView :values="[10, 20, 30]" name="a_list" neg :exprs="['[1]', '[0:2]']" />
 * range를 주면 수직선 위에 range()가 만드는 값을 그린다.
 *   <SeqView range="0, 10, 2" />
 */
const props = defineProps<{
  /** 칸에 넣을 값. 문자열을 주면 한 글자가 한 칸 */
  values?: unknown[] | string
  /** 칸 왼쪽에 코드 글꼴로 적는 이름 */
  name?: string
  /** 음수 인덱스 줄 표시 */
  neg?: boolean
  /** 차례로 보일 인덱싱, 슬라이싱 식. 예: ['[2]', '[1:5]', '[::-1]'] */
  exprs?: string[]
  /** range() 인수. 예: "0, 10, 2". 주면 range 그림이 된다 */
  range?: string
  /** values를 튜플로 표시 (결과를 괄호로 적는다) */
  tuple?: boolean
}>()

// py-seq:begin Python의 인덱싱, 슬라이싱, range 규칙. 이 구간은 실제 Python 결과와 대조한다.
type Sub
  = | { kind: 'index', i: number }
    | { kind: 'slice', start: number | null, stop: number | null, step: number | null }
type SeqKind = 'list' | 'tuple' | 'str'

interface Applied {
  kind: 'index' | 'slice'
  /** 고른 칸 번호. 고른 순서대로 */
  picks: number[]
  /** Python이 돌려주는 값 (repr) 또는 오류 메시지 */
  result: string
  error: boolean
  /** 슬라이스일 때 잘라 맞춘 시작, 끝, 간격 */
  start?: number
  stop?: number
  step?: number
}

function parseSub(expr: string): Sub {
  const inner = expr.trim().replace(/^\[/, '').replace(/\]$/, '')
  const parts = inner.split(':').map(p => p.trim())
  const num = (p: string) => p === '' ? null : Number.parseInt(p, 10)
  if (parts.length === 1)
    return { kind: 'index', i: Number.parseInt(parts[0], 10) }
  return { kind: 'slice', start: num(parts[0]), stop: num(parts[1]), step: parts.length > 2 ? num(parts[2]) : null }
}

/** slice(start, stop, step).indices(n)과 같은 값 */
function sliceIndices(s: { start: number | null, stop: number | null, step: number | null }, n: number) {
  const step = s.step ?? 1
  const fit = (v: number | null, omitted: number) => {
    if (v == null)
      return omitted
    if (v < 0) {
      v += n
      if (v < 0)
        v = step < 0 ? -1 : 0
    }
    else if (v >= n) {
      v = step < 0 ? n - 1 : n
    }
    return v
  }
  return { start: fit(s.start, step < 0 ? n - 1 : 0), stop: fit(s.stop, step < 0 ? -1 : n), step }
}

/** range(start, stop, step)이 만드는 값 */
function rangeValues(start: number, stop: number, step: number) {
  const out: number[] = []
  if (step > 0) {
    for (let v = start; v < stop; v += step)
      out.push(v)
  }
  else if (step < 0) {
    for (let v = start; v > stop; v += step)
      out.push(v)
  }
  return out
}

/** "0, 10, 2"를 range()의 시작, 끝, 간격으로 읽는다 */
function parseRange(text: string) {
  const a = text.split(',').map(p => Number.parseInt(p.trim(), 10))
  if (a.length === 1)
    return { start: 0, stop: a[0], step: 1, args: a }
  return { start: a[0], stop: a[1], step: a.length > 2 ? a[2] : 1, args: a }
}

function pyRepr(v: unknown): string {
  if (typeof v === 'string') {
    const q = v.includes('\'') && !v.includes('"') ? '"' : '\''
    const body = v.replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/\t/g, '\\t').replace(/\r/g, '\\r')
    return q + (q === '\'' ? body.replace(/'/g, '\\\'') : body) + q
  }
  if (typeof v === 'boolean')
    return v ? 'True' : 'False'
  if (v == null)
    return 'None'
  if (Array.isArray(v))
    return `[${v.map(pyRepr).join(', ')}]`
  return String(v)
}

function seqRepr(items: unknown[], kind: SeqKind) {
  if (kind === 'str')
    return pyRepr(items.join(''))
  const body = items.map(pyRepr).join(', ')
  if (kind === 'tuple')
    return items.length === 1 ? `(${body},)` : `(${body})`
  return `[${body}]`
}

/** 순서열에 식 하나를 적용한다. Python과 같은 결과를 낸다 */
function applySub(items: unknown[], kind: SeqKind, sub: Sub): Applied {
  const n = items.length
  if (sub.kind === 'index') {
    const i = sub.i < 0 ? sub.i + n : sub.i
    if (i < 0 || i >= n) {
      const what = kind === 'str' ? 'string' : kind
      return { kind: 'index', picks: [], result: `IndexError: ${what} index out of range`, error: true }
    }
    return { kind: 'index', picks: [i], result: pyRepr(items[i]), error: false }
  }
  if (sub.step === 0)
    return { kind: 'slice', picks: [], result: 'ValueError: slice step cannot be zero', error: true }
  const { start, stop, step } = sliceIndices(sub, n)
  const picks = rangeValues(start, stop, step)
  return { kind: 'slice', picks, result: seqRepr(picks.map(i => items[i]), kind), error: false, start, stop, step }
}
// py-seq:end

const isRange = computed(() => props.range != null)
const kind = computed<SeqKind>(() => typeof props.values === 'string' ? 'str' : props.tuple ? 'tuple' : 'list')
const rng = computed(() => isRange.value ? parseRange(props.range!) : null)

/** 칸에 넣는 값 */
const items = computed<unknown[]>(() => {
  if (rng.value) {
    const lo = Math.min(rng.value.start, rng.value.stop)
    const hi = Math.max(rng.value.start, rng.value.stop)
    return Array.from({ length: hi - lo + 1 }, (_, k) => lo + k)
  }
  return typeof props.values === 'string' ? [...props.values] : (props.values ?? [])
})
const n = computed(() => items.value.length)
const lo = computed(() => rng.value ? Math.min(rng.value.start, rng.value.stop) : 0)

const subs = computed(() => isRange.value ? [] : (props.exprs ?? []).map(parseSub))
const applied = computed(() => subs.value.map(s => applySub(items.value, kind.value, s)))

// 상태 0은 칸만, 상태 k는 k번째 식을 적용한 모습이다. range 그림은 상태 1이 결과이다.
const state = useSteps(() => isRange.value ? 2 : subs.value.length + 1)
const on = computed(() => state.value > 0)
const sub = computed(() => on.value ? subs.value[state.value - 1] ?? null : null)
const cur = computed(() => on.value ? applied.value[state.value - 1] ?? null : null)

const rangeCode = computed(() => rng.value ? `range(${rng.value.args.join(', ')})` : '')
const rangePicks = computed(() => rng.value ? rangeValues(rng.value.start, rng.value.stop, rng.value.step) : [])
/** range 그림에서 끝 값이 놓인 칸 */
const stopCell = computed(() => rng.value ? rng.value.stop - lo.value : -1)

/** 지금 고른 칸 번호 */
const picks = computed(() => {
  if (isRange.value)
    return on.value ? rangePicks.value.map(v => v - lo.value) : []
  return cur.value?.picks ?? []
})
/** 범위를 한 칸 벗어난 인덱스는 줄 밖에 빈칸을 그려 보인다 */
function ghostOf(s: Sub | null, a: Applied | null) {
  if (!s || !a || s.kind !== 'index' || !a.error)
    return null
  return s.i === n.value ? n.value : s.i === -n.value - 1 ? -1 : null
}
const ghost = computed(() => ghostOf(sub.value, cur.value))

// 그림 안의 좌표(px). 글자 폭은 코드 글꼴의 0.6em이다.
const CH = 26 * 0.6
const G = computed(() => {
  const label = isRange.value ? rangeCode.value : (props.name ?? '')
  // range 그림은 이름 칸을 넉넉히 잡아, 위아래로 놓은 그림의 칸이 같은 자리에서 시작한다.
  const nameW = isRange.value ? Math.max(292, label.length * CH + 26) : label ? label.length * CH + 22 : 0
  const ghosts = subs.value.map((s, k) => ghostOf(s, applied.value[k]))
  const ghostL = ghosts.includes(-1)
  const ghostR = ghosts.includes(n.value)
  const W = isRange.value
    ? Math.min(72, Math.floor((1168 - nameW - 40) / Math.max(n.value, 1)))
    : Math.min(96, Math.floor(880 / (n.value + 1)))
  const H = isRange.value ? 56 : 72
  const hasArcs = isRange.value || applied.value.some(a => a.kind === 'slice' && a.step !== 1 && a.picks.length > 1)
  const hasMarks = isRange.value || applied.value.some(a => a.kind === 'slice' && !a.error)
  const arcH = hasArcs ? 64 : 0
  const idxH = isRange.value ? 0 : 30
  const negH = props.neg && !isRange.value ? 30 : 0
  const x0 = nameW + (ghostL ? W : 0)
  const yIdx = arcH
  const yCell = yIdx + idxH
  const yNeg = yCell + H + 4
  const yLab = yNeg + negH + (isRange.value ? 2 : 6)
  const labH = hasMarks ? 32 : 0
  const figW = x0 + n.value * W + (ghostR ? W : 0)
  // 가장 긴 결과 줄까지 들어가는 너비를 잡아 둔다. 상태가 바뀌어도 그림이 옆으로 밀리지 않는다.
  const lineW = (expr: string, res: string) => (expr.length + res.length + 1) * CH + 64
  const lines = isRange.value
    ? [lineW(`list(${rangeCode.value})`, pyRepr(rangePicks.value))]
    : applied.value.map((a, k) => lineW(`${props.name ?? ''}${props.exprs![k]}`, a.result))
  return { label, nameW, W, H, x0, yIdx, yCell, yNeg, yLab, figW, figH: yLab + labH, hasArcs, boxW: Math.max(figW, x0 + Math.max(0, ...lines)) }
})

/** 뛰어넘는 걸음을 잇는 호 */
const arcs = computed(() => {
  const g = G.value
  const p = picks.value
  const step = isRange.value ? rng.value!.step : cur.value?.step ?? 1
  if (p.length < 2 || (!isRange.value && step === 1))
    return []
  const y0 = g.yIdx + (isRange.value ? -5 : 1)
  const text = step > 0 ? `+${step}` : `${step}`
  return p.slice(0, -1).map((a, k) => {
    const dir = Math.sign(p[k + 1] - a)
    const xa = g.x0 + (a + 0.5) * g.W + dir * 7
    const xb = g.x0 + (p[k + 1] + 0.5) * g.W - dir * 7
    const dx = Math.abs(xb - xa)
    const h = Math.min(30, 12 + dx * 0.1)
    const cy = y0 - h / 0.75
    const bend = (xb - xa) * 0.12
    return {
      d: `M${xa} ${y0} C${xa + bend} ${cy} ${xb - bend} ${cy} ${xb} ${y0}`,
      lx: (xa + xb) / 2,
      ly: y0 - h - 9,
      label: text,
    }
  })
})

// 강조 칸과 경계 표시는 상태가 바뀌면 다음 자리로 미끄러져 간다. 꺼져 있던 것은 새 자리에서 바로 나타난다.
interface Chip { i: number, on: boolean, jump: boolean, bad: boolean }
interface Mark { b: number, on: boolean, jump: boolean, text: string, num: string, tail: string }
const nChips = computed(() => Math.max(1, rangePicks.value.length, ...applied.value.map(a => Math.max(a.picks.length, 1))))
const chips = reactive<Chip[]>([])
const marks = reactive<{ start: Mark, stop: Mark }>({
  start: { b: 0, on: false, jump: false, text: '', num: '', tail: '' },
  stop: { b: 0, on: false, jump: false, text: '', num: '', tail: '' },
})

function place(m: Mark, b: number, text: string, num = '', tail = '') {
  m.jump = !m.on
  Object.assign(m, { b, text, num, tail, on: true })
}

function sync() {
  const shown = ghost.value != null ? [ghost.value] : picks.value
  for (let j = 0; j < nChips.value; j++) {
    const c = chips[j] ?? (chips[j] = { i: 0, on: false, jump: false, bad: false })
    if (j < shown.length) {
      c.jump = !c.on
      c.i = shown[j]
      c.bad = ghost.value != null
      c.on = true
    }
    else {
      c.on = false
    }
  }
  const a = cur.value
  const s = sub.value
  if (a && s && s.kind === 'slice' && !a.error) {
    // 간격이 양수이면 칸의 왼쪽 경계, 음수이면 오른쪽 경계가 시작과 끝이다.
    const back = a.step! < 0
    const shift = back ? 1 : 0
    if (s.start == null)
      place(marks.start, a.start! + shift, back ? '끝부터' : '처음부터')
    else
      place(marks.start, a.start! + shift, '시작', String(s.start))
    if (s.stop == null)
      place(marks.stop, a.stop! + shift, back ? '처음까지' : '끝까지')
    else
      place(marks.stop, a.stop! + shift, '끝', String(s.stop), '제외')
  }
  else {
    marks.start.on = false
    marks.stop.on = false
  }
  requestAnimationFrame(() => requestAnimationFrame(() => {
    chips.forEach(c => (c.jump = false))
    marks.start.jump = false
    marks.stop.jump = false
  }))
}
sync()
watch([state, () => props.exprs, () => props.values, () => props.range], sync)

/** 시작과 끝이 같은 경계에 놓이면 이름표를 양쪽으로 벌린다 */
const sameEdge = computed(() => marks.start.on && marks.stop.on && marks.start.b === marks.stop.b)

/** 코드 조각에 색을 입힌다 */
function toks(src: string) {
  return [...src.matchAll(/[A-Z_]\w*|\d+|\s+|./gi)].map((m) => {
    const t = m[0]
    const c = /^[A-Z_]/i.test(t) ? (src[m.index! + t.length] === '(' ? 'fn' : 'id') : /^\d/.test(t) ? 'num' : 'op'
    return { t, c }
  })
}

const exprCode = computed(() => {
  if (isRange.value)
    return `list(${rangeCode.value})`
  return `${props.name ?? ''}${(props.exprs ?? [])[state.value - 1] ?? ''}`
})
const result = computed(() => isRange.value ? pyRepr(rangePicks.value) : cur.value?.result ?? '')

function cellText(v: unknown) {
  return kind.value === 'str' && !isRange.value ? String(v) : pyRepr(v)
}
/** 인덱스 하나를 골랐을 때 그 번호를 강조한다 */
function usedIdx(i: number, negative: boolean) {
  const s = sub.value
  if (!s || s.kind !== 'index' || cur.value?.error)
    return false
  return negative ? s.i < 0 && s.i + n.value === i : s.i >= 0 && s.i === i
}

let seq = 0
const uid = `sv${seq++}-${Math.random().toString(36).slice(2, 7)}`
</script>

<template>
  <div class="sv" :class="{ 'sv-range': isRange, 'sv-tight': G.W < 52 }" :style="{ '--sv-w': `${G.W}px`, '--sv-h': `${G.H}px` }">
    <div class="sv-box" :style="{ width: `${G.boxW}px` }">
      <div class="sv-fig" :style="{ height: `${G.figH}px` }">
        <svg v-if="G.hasArcs" class="sv-arcs" :width="G.figW" :height="G.figH" :viewBox="`0 0 ${G.figW} ${G.figH}`">
          <defs>
            <marker :id="uid" viewBox="0 0 12 12" refX="10.4" refY="6" markerWidth="12" markerHeight="12" markerUnits="userSpaceOnUse" orient="auto">
              <path d="M1 1.2 L11 6 L1 10.8 Z" />
            </marker>
          </defs>
          <g :key="state" class="sv-arcset">
            <template v-for="(a, k) in arcs" :key="k">
              <path :d="a.d" :marker-end="`url(#${uid})`" />
              <text :x="a.lx" :y="a.ly">{{ a.label }}</text>
            </template>
          </g>
        </svg>

        <div v-if="G.label" class="sv-name" :style="{ width: `${G.nameW}px`, top: `${G.yCell}px` }">
          <span v-for="(t, k) in toks(G.label)" :key="k" :class="`tok-${t.c}`">{{ t.t }}</span>
        </div>

        <template v-if="!isRange">
          <div
            v-for="(_, i) in items" :key="`p${i}`" class="sv-idx" :class="{ 'sv-used': usedIdx(i, false) }"
            :style="{ left: `${G.x0 + i * G.W}px`, top: `${G.yIdx}px` }"
          >
            {{ i }}
          </div>
          <template v-if="neg">
            <div
              v-for="(_, i) in items" :key="`n${i}`" class="sv-idx" :class="{ 'sv-used': usedIdx(i, true) }"
              :style="{ left: `${G.x0 + i * G.W}px`, top: `${G.yNeg}px` }"
            >
              {{ i - n }}
            </div>
          </template>
          <!-- 범위를 벗어난 번호 -->
          <div
            v-if="G.figW > G.x0 + n * G.W || G.x0 > G.nameW" class="sv-idx sv-ghost" :class="{ 'sv-on': ghost != null }"
            :style="{ left: `${G.x0 + (ghost ?? n) * G.W}px`, top: `${ghost === -1 ? G.yNeg : G.yIdx}px` }"
          >
            {{ sub?.kind === 'index' && ghost != null ? sub.i : '' }}
          </div>
        </template>

        <div
          v-for="(c, j) in chips" :key="`c${j}`" class="sv-chip" :class="{ 'sv-on': c.on, 'sv-jump': c.jump, 'sv-bad': c.bad }"
          :style="{ left: `${G.x0 + c.i * G.W + 5}px`, top: `${G.yCell + 5}px` }"
        />
        <div
          v-if="isRange" class="sv-chip sv-stop" :class="{ 'sv-on': on }"
          :style="{ left: `${G.x0 + stopCell * G.W + 5}px`, top: `${G.yCell + 5}px` }"
        />

        <div class="sv-row" :style="{ left: `${G.x0 - 2}px`, top: `${G.yCell - 2}px`, width: `${n * G.W + 4}px` }">
          <div
            v-for="(v, i) in items" :key="i" class="sv-cell"
            :class="{ 'sv-pick': picks.includes(i), 'sv-faded': isRange && on && i === stopCell }"
          >
            <span v-if="v === ' ' && kind === 'str'" class="sp">␣</span>
            <template v-else>
              {{ cellText(v) }}
            </template>
          </div>
        </div>

        <template v-if="!isRange">
          <div
            v-for="(m, key) in marks" :key="key" class="sv-mark" :class="[`sv-${key}`, { 'sv-on': m.on, 'sv-jump': m.jump }]"
            :style="{ left: `${G.x0 + m.b * G.W - 1.5}px`, top: `${G.yCell - 9}px`, height: `${G.yLab - G.yCell + 9}px` }"
          >
            <span class="sv-tag" :class="sameEdge ? `sv-side-${key}` : ''">{{ m.text }}<template v-if="m.num">{{ ' ' }}<code>{{ m.num }}</code></template><template v-if="m.tail">{{ ` ${m.tail}` }}</template></span>
          </div>
        </template>
        <div
          v-else class="sv-end" :class="{ 'sv-on': on }"
          :style="{ left: `${G.x0 + (stopCell + 0.5) * G.W}px`, top: `${G.yLab}px` }"
        >
          끝 값 제외
        </div>
      </div>

      <div class="sv-res" :style="{ paddingLeft: `${G.x0}px` }">
        <div v-if="on" :key="state" class="sv-line" :class="{ 'sv-bad': cur?.error }">
          <span class="sv-expr"><span v-for="(t, k) in toks(exprCode)" :key="k" :class="`tok-${t.c}`">{{ t.t }}</span></span>
          <span class="sv-arrow">→</span>
          <span class="sv-val">{{ result }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style>
.sv {
  margin-top: 6px;
  font-family: var(--mono);
  font-weight: 500;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.sv + .sv {
  margin-top: 26px;
}
.sv-box {
  margin: 0 auto;
}
.sv-range .sv-box {
  margin: 0;
}
.sv-fig {
  position: relative;
  isolation: isolate;
}
.sv-name {
  position: absolute;
  left: 0;
  height: var(--sv-h);
  padding-right: 22px;
  box-sizing: border-box;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  font-size: var(--fs-code);
  white-space: pre;
}
.sv-range .sv-name {
  justify-content: flex-start;
}
/* 칸 번호 */
.sv-idx {
  position: absolute;
  width: var(--sv-w);
  height: 30px;
  text-align: center;
  font-size: var(--fs-small);
  line-height: 30px;
  color: var(--muted);
  transition: color 0.3s;
}
.sv-idx.sv-used {
  color: var(--accent);
  font-weight: 700;
}
.sv-idx.sv-ghost {
  color: #b91c1c;
  font-weight: 700;
  opacity: 0;
  transition: opacity 0.25s;
}
.sv-idx.sv-ghost.sv-on {
  opacity: 1;
}
/* 칸 */
.sv-row {
  position: absolute;
  z-index: 1;
  display: flex;
  box-sizing: border-box;
  height: calc(var(--sv-h) + 4px);
  border: 2px solid var(--ink);
  border-radius: var(--r-sm);
}
.sv-cell {
  flex: none;
  box-sizing: border-box;
  width: var(--sv-w);
  height: var(--sv-h);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: var(--fs-code);
  line-height: 1;
  white-space: pre;
  color: var(--ink);
  transition: color 0.3s, opacity 0.3s;
}
.sv-cell + .sv-cell {
  border-left: 1px solid var(--ink);
}
/* 칸이 좁으면 작은 코드 글자 */
.sv-tight .sv-cell {
  font-size: var(--fs-code-s);
}
.sv-cell.sv-pick {
  font-weight: 700;
  color: var(--accent);
}
.sv-cell.sv-faded {
  color: var(--faint);
}
/* 고른 칸의 바탕. 칸 안쪽에 그려 옆 칸과 붙지 않는다 */
.sv-chip {
  position: absolute;
  z-index: 0;
  box-sizing: border-box;
  width: calc(var(--sv-w) - 9px);
  height: calc(var(--sv-h) - 10px);
  border: 2px solid var(--accent);
  border-radius: var(--r-box);
  background: var(--accent-soft);
  opacity: 0;
  transition:
    left 0.45s cubic-bezier(0.3, 0.7, 0.2, 1),
    opacity 0.25s,
    background-color 0.25s,
    border-color 0.25s;
}
.sv-chip.sv-jump {
  transition: opacity 0.25s;
}
.sv-chip.sv-on {
  opacity: 1;
}
.sv-chip.sv-bad {
  border: 2px dashed #dc2626;
  background: #fee2e2;
}
.sv-chip.sv-stop {
  border: 2px dashed var(--faint);
  background: none;
}
/* 시작과 끝 경계 */
.sv-mark {
  position: absolute;
  z-index: 2;
  width: 4px;
  border-radius: 2px;
  background: var(--accent);
  opacity: 0;
  transition: left 0.45s cubic-bezier(0.3, 0.7, 0.2, 1), opacity 0.25s;
}
.sv-mark.sv-jump {
  transition: opacity 0.25s;
}
.sv-mark.sv-on {
  opacity: 1;
}
/* 끝 경계는 점선: 그 칸은 들어가지 않는다 */
.sv-mark.sv-stop {
  background: repeating-linear-gradient(to bottom, var(--accent) 0 8px, transparent 8px 13px);
}
.sv-tag {
  position: absolute;
  left: 50%;
  top: 100%;
  transform: translateX(-50%);
  padding-top: 2px;
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: 30px;
  white-space: nowrap;
  color: var(--accent);
}
.sv-tag code {
  font-family: var(--mono);
  font-size: inherit;
}
.sv-tag.sv-side-start {
  transform: translateX(calc(-100% - 6px));
}
.sv-tag.sv-side-stop {
  transform: translateX(6px);
}
/* range 그림의 끝 값 */
.sv-end {
  position: absolute;
  transform: translateX(-50%);
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: 30px;
  white-space: nowrap;
  color: var(--ink);
  opacity: 0;
  transition: opacity 0.3s;
}
.sv-end.sv-on {
  opacity: 1;
}
/* 걸음 */
.sv-arcs {
  position: absolute;
  left: 0;
  top: 0;
  z-index: 2;
  overflow: visible;
  pointer-events: none;
}
.sv-arcs path {
  fill: none;
  stroke: var(--accent);
  stroke-width: 2.5;
  stroke-linecap: round;
}
.sv-arcs marker path {
  fill: var(--accent);
  stroke: none;
}
.sv-arcs text {
  fill: var(--accent);
  font-size: var(--fs-small);
  font-weight: 700;
  text-anchor: middle;
}
.sv-arcset {
  animation: sv-fade 0.45s 0.15s both;
}
/* 식과 결과 */
.sv-res {
  height: 46px;
  margin-top: 20px;
}
.sv-line {
  display: flex;
  align-items: center;
  gap: 16px;
  height: 46px;
  font-size: var(--fs-code);
  white-space: pre;
  animation: sv-fade 0.35s both;
}
.sv-expr {
  padding: 0 14px;
  border-radius: var(--r-box);
  background: var(--code-bg);
  box-shadow: inset 0 0 0 1px var(--rule);
  line-height: 46px;
}
.sv-arrow {
  color: var(--muted);
}
.sv-val {
  font-weight: 700;
  color: var(--ink);
}
.sv-line.sv-bad .sv-val {
  color: #b91c1c;
}
@keyframes sv-fade {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}
</style>
