<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { deckData } from '../composables/deckData'
import { useSteps } from '../composables/useSteps'

/**
 * 배열 추적. 리스트를 칸으로 그리고 정렬이나 탐색이 진행되는 모습을 실행 기록에서 뽑아 보인다.
 *   <ArrayTrace name="bubble_sort" list="data" :pointers="['j', 'j+1']" :lines="[5, 6]" pass-var="i" />
 *   <ArrayTrace name="bubble_sort" list="data" :pointers="['j', 'j+1']" :lines="[5, 6]" pass-var="i" mode="passes" />
 */
const props = withDefaults(defineProps<{
  /** data/<name>.json (tools/trace.py의 결과) */
  name: string
  /** 리스트 변수 이름 */
  list: string
  /** 칸을 가리키는 식. 예: ['j', 'j+1'] */
  pointers?: string[]
  /** 이 줄들을 실행할 때마다 상태 하나 */
  lines?: number[]
  /** row: 한 줄에서 비교와 교환을 따라간다. passes: 회전이 끝날 때마다 한 줄씩 쌓는다 */
  mode?: 'row' | 'passes'
  /** 회전을 세는 변수. 예: 'i' */
  passVar?: string
  /** 클릭마다 한 단계씩 보인다 */
  step?: boolean
}>(), { pointers: () => [], lines: () => [], mode: 'row', step: true })

type Vars = Record<string, string>
interface Cmp { code: string, values: string | null, value: boolean, at: number[] }
interface State {
  kind: 'init' | 'step' | 'end'
  list: unknown[]
  vars: Vars
  pass: number | null
  /** 이 상태에서 평가한 조건, 또는 바로 앞 비교에서 이어받은 조건 */
  cmp: Cmp | null
  /** 조건을 이 상태에서 평가했는가 */
  own: boolean
  /** 화살표가 가리키는 칸. 가리킬 수 없으면 null */
  ptr: (number | null)[]
  /** 살펴보는 칸 */
  focus: number[]
}

const data = deckData(`${props.name}.json`)

function parseList(text: string | undefined): unknown[] | null {
  for (const src of [text, text?.replace(/'/g, '"')]) {
    try {
      const v = JSON.parse(src ?? '')
      if (Array.isArray(v))
        return v
    }
    catch {}
  }
  return null
}

/** 그 줄이 속한 프레임까지의 변수. 같은 이름은 안쪽 프레임의 값이 이긴다 */
function varsOf(step: any): Vars {
  const out: Vars = {}
  // 호출 단계에는 막 불린 함수의 프레임이 맨 안쪽에 있다. 부른 줄의 변수만 본다.
  for (const f of step.kind === 'call' ? step.frames.slice(0, -1) : step.frames) {
    for (const v of f.vars)
      out[v.name] = v.value
  }
  return out
}

/** 정수 식을 계산한다: 변수, 정수, + - * // %, 괄호. 계산할 수 없으면 null */
function evalInt(src: string, vars: Vars): number | null {
  const t = src.match(/\d+|[A-Z_]\w*|\/\/|[-+*%()]/gi) ?? []
  if (t.join('') !== src.replace(/\s+/g, ''))
    return null
  let p = 0
  function atom(): number {
    const x = t[p++]
    if (x === '(') {
      const v = sum()
      p++
      return v
    }
    if (x === '-')
      return -atom()
    if (/^\d/.test(x))
      return Number(x)
    if (!/^-?\d+$/.test(vars[x] ?? ''))
      throw new Error(x)
    return Number(vars[x])
  }
  function term(): number {
    let v = atom()
    while (t[p] === '*' || t[p] === '//' || t[p] === '%') {
      const op = t[p++]
      const r = atom()
      v = op === '*' ? v * r : op === '//' ? Math.floor(v / r) : v - Math.floor(v / r) * r
    }
    return v
  }
  function sum(): number {
    let v = term()
    while (t[p] === '+' || t[p] === '-')
      v = t[p++] === '+' ? v + term() : v - term()
    return v
  }
  try {
    const v = sum()
    return p === t.length && Number.isInteger(v) ? v : null
  }
  catch {
    return null
  }
}

function repr(v: unknown) {
  return typeof v === 'string' ? `'${v}'` : typeof v === 'boolean' ? (v ? 'True' : 'False') : v == null ? 'None' : String(v)
}

const WORDS = new Set(['and', 'or', 'not', 'in', 'is', 'True', 'False', 'None'])

/** 조건식을 읽어 가리키는 칸과, 번호를 넣은 식(data[1] > data[2]), 값을 넣은 식(9 > 5)을 만든다 */
function readCond(cond: { expr: string, value: boolean }, list: unknown[], vars: Vars): Cmp {
  const at: number[] = []
  const code = cond.expr.replace(/\[([^[\]]+)\]/g, (m, inner) => {
    const v = evalInt(inner, vars)
    return v == null ? m : `[${v}]`
  })
  let ok = true
  // 리스트의 칸은 그 값으로, 다른 변수는 변수의 값으로 바꾼다. 함수 호출처럼 바꿀 수 없는 것이 있으면 값 식을 만들지 않는다.
  const part = new RegExp(`\\b${props.list}\\[([^\\[\\]]+)\\]|[A-Za-z_]\\w*(\\s*[([])?`, 'g')
  const values = cond.expr.replace(part, (m, inner, call) => {
    if (inner != null) {
      let v = evalInt(inner, vars)
      if (v != null && v < 0)
        v += list.length
      if (v == null || v < 0 || v >= list.length) {
        ok = false
        return m
      }
      at.push(v)
      return repr(list[v])
    }
    if (WORDS.has(m))
      return m
    if (call || !(m in vars))
      ok = false
    return vars[m] ?? m
  })
  return { code, values: ok ? values : null, value: cond.value, at: [...new Set(at)] }
}

/** 상태 목록: 처음, lines의 줄을 실행할 때마다 하나, 회전이 끝날 때마다 하나 */
const states = computed<State[]>(() => {
  const steps: any[] = data.steps
  const listAt = (s: number) => parseList(varsOf(steps[s])[props.list])
  const passAt = (s: number) => props.passVar ? evalInt(props.passVar, varsOf(steps[s])) : null
  const first = steps.findIndex((_, s) => listAt(s) != null)
  if (first < 0)
    return []
  const out: State[] = [{ kind: 'init', list: listAt(first)!, vars: {}, pass: null, cmp: null, own: false, ptr: props.pointers.map(() => null), focus: [] }]
  // 함수를 부르는 줄은 호출 단계와 복귀 단계로 나뉜다. 조건을 평가한 호출 단계와, 리스트가 바뀐 복귀 단계만 상태로 삼는다.
  let seen = JSON.stringify(out[0].list)
  const picked = steps.map((s, k) => k).filter((k) => {
    const s = steps[k]
    const list = listAt(k)
    if (!props.lines.includes(s.line) || s.kind === 'start' || !list)
      return false
    if ((s.kind === 'call' && !s.cond) || (s.kind === 'resume' && JSON.stringify(list) === seen))
      return false
    seen = JSON.stringify(list)
    return true
  })
  picked.forEach((idx, k) => {
    const list = listAt(idx)!
    const vars = varsOf(steps[idx])
    const pass = passAt(idx)
    const ptr = props.pointers.map((e) => {
      const v = evalInt(e, vars)
      return v != null && v >= 0 && v < list.length ? v : null
    })
    const prev = out[out.length - 1]
    let cmp: Cmp | null = null
    const own = !!steps[idx].cond
    if (own)
      cmp = readCond(steps[idx].cond, list, vars)
    else if (prev.kind === 'step' && prev.own && prev.ptr.join() === ptr.join())
      cmp = prev.cmp
    const pointed = ptr.filter((v): v is number => v != null)
    out.push({ kind: 'step', list, vars, pass, cmp, own, ptr, focus: cmp?.at.length ? cmp.at : pointed })
    // 회전 변수의 값이 바뀌기 직전(또는 실행 끝)의 리스트가 그 회전의 결과이다.
    const next = picked[k + 1]
    if (pass != null && (next == null || passAt(next) !== pass)) {
      let end = idx
      for (let s = idx + 1; s < (next ?? steps.length) && passAt(s) === pass; s++)
        end = s
      out.push({ kind: 'end', list: listAt(end) ?? list, vars, pass, cmp: null, own: false, ptr: props.pointers.map(() => null), focus: [] })
    }
  })
  return out
})

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)

/**
 * 값마다 번호표를 붙여 상태 사이에서 어느 칸이 어디로 갔는지 따라간다.
 * 바뀐 자리의 값들이 서로 자리만 바꾼 것이면 번호표가 함께 옮겨 가고, 아니면 그 자리의 값만 바뀐다.
 */
const tracks = computed(() => {
  let nextId = 0
  let ids: number[] = []
  return states.value.map((st, k) => {
    const prev = k ? states.value[k - 1].list : []
    const was = ids
    ids = st.list.map((_, p) => p < was.length ? was[p] : nextId++)
    const diff = st.list.map((v, p) => p).filter(p => p >= prev.length || !same(prev[p], st.list[p]))
    const moved = diff.filter(p => p < prev.length)
    const used = new Set<number>()
    const from = moved.map((p) => {
      const q = moved.find(x => !used.has(x) && same(prev[x], st.list[p]))
      if (q != null)
        used.add(q)
      return q
    })
    if (moved.length && from.every(q => q != null))
      moved.forEach((p, j) => (ids[p] = was[from[j]!]))
    return { ids: [...ids], changed: k ? diff : [], swap: moved.length === 2 && from.every(q => q != null) }
  })
})
const nIds = computed(() => Math.max(0, ...tracks.value.flatMap(t => t.ids)) + 1)
const hasChanges = computed(() => tracks.value.some(t => t.changed.length > 0))

/** 상태 k의 뒤로 값이 바뀌지도, 다시 살펴보지도 않는 칸 */
const settled = computed(() => states.value.map((st, k) => {
  const later = states.value.slice(k + 1)
  return st.list.map((v, p) => p).filter(p =>
    later.every(s => same(s.list[p], st.list[p]) && !s.focus.includes(p) && !s.ptr.includes(p)))
}))

const isRow = computed(() => props.mode === 'row')
const ends = computed(() => states.value.map((s, k) => k).filter(k => states.value[k].kind !== 'step'))

// row: 상태마다 클릭 하나. passes: 처음 줄이 먼저 보이고 클릭마다 회전 한 줄.
const count = computed(() => !props.step ? 1 : isRow.value ? states.value.length : ends.value.length)
const state = useSteps(() => count.value)
/** 지금 그리는 상태의 번호. step이 없으면 마지막 상태 */
const k = computed(() => !isRow.value ? 0 : props.step ? Math.min(state.value, states.value.length - 1) : states.value.length - 1)
const cur = computed(() => states.value[k.value])
const track = computed(() => tracks.value[k.value])

/** 자리가 굳은 칸은 회전이 끝날 때 한꺼번에 표시한다 */
const done = computed(() => {
  const last = ends.value.filter(e => e <= k.value && states.value[e].kind === 'end').pop()
  return last == null ? [] : settled.value[last]
})

// 칸의 치수(px)
const n = computed(() => Math.max(...states.value.map(s => s.list.length)))
const W = computed(() => Math.min(isRow.value ? 104 : 96, Math.floor(880 / Math.max(n.value, 1))))
const H = computed(() => isRow.value ? 80 : 60)
const nameW = computed(() => isRow.value ? props.list.length * 26 * 0.6 + 24 : 112)

/** 번호표 id가 지금 놓인 자리와 값 */
const cells = computed(() => Array.from({ length: nIds.value }, (_, id) => {
  const pos = track.value.ids.indexOf(id)
  return {
    id,
    pos,
    value: pos < 0 ? '' : repr(cur.value.list[pos]),
    changed: pos >= 0 && track.value.changed.includes(pos),
    focus: pos >= 0 && cur.value.focus.includes(pos),
    done: pos >= 0 && done.value.includes(pos),
  }
}))

// 자리를 바꾸는 칸은 하나는 위로, 하나는 아래로 비켜 지나간다. 앞으로 가든 뒤로 가든 같다.
const hops = ref<Record<number, string>>({})
const tick = ref(0)
const lastPos = ref<number[]>([])
watch(k, (now, before) => {
  const a = tracks.value[before]?.ids ?? []
  const b = tracks.value[now]?.ids ?? []
  const out: Record<number, string> = {}
  b.forEach((id, pos) => {
    const was = a.indexOf(id)
    if (was >= 0 && was !== pos)
      out[id] = pos > was ? 'up' : 'down'
  })
  tick.value++
  hops.value = out
})
watch(track, (t) => {
  // 사라진 칸은 마지막 자리에서 흐려진다.
  t.ids.forEach((id, pos) => (lastPos.value[id] = pos))
}, { immediate: true })

/** 화살표 이름표. 코드와 같이 연산자 양쪽을 띄운다 */
const ptrLabels = computed(() => props.pointers.map(e => e.replace(/\s*(\/\/|[-+*%])\s*/g, ' $1 ')))
const ptrSeen = ref<number[]>([])
watch(cur, (c) => {
  c.ptr.forEach((v, j) => {
    if (v != null)
      ptrSeen.value[j] = v
  })
}, { immediate: true })
/** 같은 칸을 가리키는 화살표는 이름표를 아래로 쌓는다 */
const ptrs = computed(() => cur.value.ptr.map((v, j) => ({
  label: ptrLabels.value[j],
  on: v != null,
  pos: v ?? ptrSeen.value[j] ?? 0,
  level: v == null ? 0 : cur.value.ptr.slice(0, j).filter(x => x === v).length,
})))
const levels = computed(() => Math.max(1, ...states.value.map(s =>
  Math.max(0, ...s.ptr.map((v, j) => v == null ? 0 : s.ptr.slice(0, j).filter(x => x === v).length + 1)))))

// 비교 풍선은 살펴보는 칸들의 가운데 위에 뜬다.
const cmpSeen = ref<{ x: number, cmp: Cmp } | null>(null)
watch(cur, (c) => {
  if (c.cmp && c.focus.length)
    cmpSeen.value = { x: (c.focus.reduce((a, b) => a + b, 0) / c.focus.length + 0.5) * W.value, cmp: c.cmp }
}, { immediate: true })
const hasCmp = computed(() => states.value.some(s => s.cmp))

/** 줄 아래의 한 줄 설명 */
const caption = computed(() => {
  const c = cur.value
  if (c.kind === 'end')
    return { code: '', value: null as boolean | null, text: `${c.pass! + 1}회전 끝` }
  const change = track.value.changed.length ? (track.value.swap ? '교환' : '값 변경') : ''
  if (c.cmp) {
    // 비교한 상태에서는 거짓일 때만 덧붙인다. 교환은 비교를 이어받은 다음 상태에서 적는다.
    const tail = c.own ? (!c.cmp.value && hasChanges.value ? '그대로' : '') : change
    return { code: c.cmp.code, value: c.cmp.value, text: tail ? `, ${tail}` : '' }
  }
  return { code: '', value: null, text: change }
})

/** passes: 처음과 회전마다의 결과 */
const passRows = computed(() => ends.value.map(e => ({
  label: states.value[e].kind === 'init' ? '처음' : `${states.value[e].pass! + 1}회전`,
  cells: states.value[e].list.map((v, p) => ({ value: repr(v), done: states.value[e].kind === 'end' && settled.value[e].includes(p) })),
})))
const shownRows = computed(() => props.step ? state.value + 1 : passRows.value.length)
</script>

<template>
  <div class="at" :class="isRow ? 'at-rowmode' : 'at-passes'" :style="{ '--at-w': `${W}px`, '--at-h': `${H}px`, '--at-name': `${nameW}px` }">
    <!-- 한 줄에서 따라가기 -->
    <div v-if="isRow && cur" class="at-box" :style="{ width: `${nameW + n * W}px` }">
      <div v-if="passVar" class="at-top">
        <span class="at-pass" :class="{ 'at-on': cur.pass != null }">{{ (cur.pass ?? 0) + 1 }}회전</span>
      </div>
      <div class="at-fig">
        <div v-if="hasCmp" class="at-cmpzone at-in">
          <div
            class="at-cmp" :class="{ 'at-on': !!cur.cmp }"
            :style="{ left: `${cmpSeen?.x ?? 0}px` }"
          >
            <span v-if="cmpSeen?.cmp.values" class="at-cmpval">{{ cmpSeen.cmp.values }}</span>
            <span v-if="cmpSeen" :key="`${cmpSeen.cmp.value}`" class="at-pill" :class="[cmpSeen.cmp.value ? 'at-true' : 'at-false', { 'at-side': !!cmpSeen.cmp.values }]">{{ cmpSeen.cmp.value ? 'True' : 'False' }}</span>
          </div>
        </div>
        <div class="at-idxrow at-in">
          <span v-for="p in n" :key="p" class="at-idx" :class="{ 'at-used': cur.focus.includes(p - 1) }">{{ p - 1 }}</span>
        </div>
        <div class="at-name">
          {{ list }}
        </div>
        <div class="at-cells at-in" :style="{ width: `${n * W}px` }">
          <div class="at-frame" />
          <div
            v-for="c in cells" :key="c.id" class="at-cell"
            :class="{ 'at-gone': c.pos < 0, 'at-chg': c.changed, 'at-focus': c.focus, 'at-done': c.done, 'at-moving': hops[c.id] }"
            :style="{ left: `${(c.pos < 0 ? lastPos[c.id] ?? 0 : c.pos) * W}px`, animationName: hops[c.id] ? `at-${hops[c.id]}-${tick % 2}` : undefined }"
          >
            {{ c.value }}
          </div>
        </div>
        <div class="at-ptrs at-in" :style="{ height: `${24 + levels * 30}px` }">
          <div
            v-for="(p, j) in ptrs" :key="j" class="at-ptr" :class="{ 'at-on': p.on }"
            :style="{ left: `${p.pos * W}px` }"
          >
            <svg v-if="p.level === 0" class="at-arrow" viewBox="0 0 16 22"><path d="M8 1.5 L14.5 11 H10 V21 H6 V11 H1.5 Z" /></svg>
            <span class="at-plabel" :style="{ top: `${24 + p.level * 30}px` }">{{ p.label }}</span>
          </div>
        </div>
      </div>
      <div class="at-cap">
        <template v-if="caption.code">
          <code>{{ caption.code }}</code><span class="at-to">→</span><b :class="caption.value ? 'at-t' : 'at-f'">{{ caption.value ? 'True' : 'False' }}</b>
        </template>
        <span>{{ caption.text }}</span>
      </div>
    </div>

    <!-- 회전마다의 결과를 쌓기 -->
    <div v-else-if="!isRow" class="at-box" :style="{ width: `${nameW + n * W + 4}px` }">
      <div class="at-idxrow at-in">
        <span v-for="p in n" :key="p" class="at-idx">{{ p - 1 }}</span>
      </div>
      <div v-for="(r, i) in passRows" :key="i" class="at-prow" :class="{ 'at-off': i >= shownRows }">
        <div class="at-rlabel">
          {{ r.label }}
        </div>
        <div class="at-strip">
          <span v-for="(c, p) in r.cells" :key="p" class="at-pcell" :class="{ 'at-done': c.done }">{{ c.value }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style>
.at {
  margin-top: 6px;
  font-family: var(--mono);
  font-weight: 500;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.at-box {
  margin: 0 auto;
}
.at-fig {
  position: relative;
}
/* 칸의 왼쪽 끝에 맞추는 줄 */
.at-in {
  margin-left: var(--at-name);
}
/* 몇 번째 회전인지 */
.at-top {
  height: 36px;
  padding-left: var(--at-name);
  margin-bottom: 10px;
}
.at-pass {
  display: inline-block;
  padding: 0 16px;
  border-radius: var(--r-tag);
  background: var(--accent);
  color: #fff;
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: 36px;
  font-variant-numeric: tabular-nums;
  opacity: 0;
  transition: opacity 0.3s;
}
.at-pass.at-on {
  opacity: 1;
}
/* 비교 풍선: 값을 넣은 식과 결과 */
.at-cmpzone {
  position: relative;
  height: 46px;
}
.at-cmp {
  position: absolute;
  top: 0;
  transform: translateX(-50%);
  height: 40px;
  font-size: var(--fs-code);
  line-height: 40px;
  white-space: pre;
  opacity: 0;
  transition: left 0.45s cubic-bezier(0.3, 0.7, 0.2, 1), opacity 0.25s;
}
.at-cmp.at-on {
  opacity: 1;
}
.at-cmpval {
  font-weight: 700;
}
.at-pill {
  display: inline-block;
  padding: 0 13px;
  border-radius: var(--r-tag);
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: 30px;
  vertical-align: 2px;
  animation: at-pop 0.3s 0.1s both;
}
/* 값을 넣은 식이 있으면 식을 칸 가운데에 맞추고 알약은 그 오른쪽에 둔다 */
.at-pill.at-side {
  position: absolute;
  left: 100%;
  top: 5px;
  margin-left: 14px;
}
.at-pill.at-true {
  background: #dcfce7;
  color: #166534;
}
.at-pill.at-false {
  background: #fee2e2;
  color: #991b1b;
}
/* 칸 번호 */
.at-idxrow {
  display: flex;
  height: 30px;
}
.at-passes .at-idxrow {
  padding-left: 2px;
}
.at-idx {
  flex: none;
  width: var(--at-w);
  text-align: center;
  font-size: var(--fs-small);
  line-height: 30px;
  color: var(--muted);
  transition: color 0.3s;
}
.at-idx.at-used {
  color: var(--ink);
  font-weight: 700;
}
.at-name {
  position: absolute;
  left: 0;
  width: var(--at-name);
  box-sizing: border-box;
  padding-right: 24px;
  text-align: right;
  font-size: var(--fs-code);
  line-height: calc(var(--at-h) + 4px);
}
/* 칸. 하나씩 따로 놓여 있어 자리를 바꿀 때 따로 움직인다 */
.at-cells {
  position: relative;
  height: var(--at-h);
  margin-top: 2px;
  margin-bottom: 2px;
  isolation: isolate;
}
/* 줄 전체의 굵은 틀. 칸이 빠져나간 자리는 옅은 바탕이 보인다 */
.at-frame {
  position: absolute;
  inset: -2px;
  border: 2px solid var(--ink);
  border-radius: var(--r-sm);
  background: var(--code-bg);
}
.at-cell {
  position: absolute;
  top: 0;
  z-index: 1;
  width: var(--at-w);
  height: var(--at-h);
  box-shadow: 0 0 0 1px var(--ink);
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--paper);
  color: var(--ink);
  font-size: var(--fs-code);
  line-height: 1;
  transition:
    left 0.6s cubic-bezier(0.45, 0, 0.3, 1),
    background-color 0.3s,
    color 0.3s,
    opacity 0.3s;
  animation-duration: 0.6s;
  animation-timing-function: ease-in-out;
}
.at-cell.at-gone {
  opacity: 0;
}
.at-cell.at-done {
  background: var(--accent-soft);
  color: var(--accent);
}
.at-cell.at-focus {
  background: var(--band);
  color: var(--ink);
  font-weight: 700;
}
.at-cell.at-chg {
  background: var(--chg-bg);
  color: var(--chg);
  font-weight: 700;
}
.at-cell.at-moving {
  z-index: 2;
}
/* 같은 움직임을 이름만 달리해 둘씩 둔다. 이름이 바뀌어야 다음 교환에서 다시 재생된다 */
@keyframes at-up-0 {
  50% {
    transform: translateY(-22px);
    box-shadow: 0 0 0 1px var(--ink), 0 8px 16px rgba(31, 35, 40, 0.22);
  }
}
@keyframes at-up-1 {
  50% {
    transform: translateY(-22px);
    box-shadow: 0 0 0 1px var(--ink), 0 8px 16px rgba(31, 35, 40, 0.22);
  }
}
@keyframes at-down-0 {
  50% {
    transform: translateY(22px);
    box-shadow: 0 0 0 1px var(--ink), 0 8px 16px rgba(31, 35, 40, 0.22);
  }
}
@keyframes at-down-1 {
  50% {
    transform: translateY(22px);
    box-shadow: 0 0 0 1px var(--ink), 0 8px 16px rgba(31, 35, 40, 0.22);
  }
}
@keyframes at-pop {
  from {
    opacity: 0;
    transform: scale(0.8);
  }
}
/* 칸을 가리키는 화살표 */
.at-ptrs {
  position: relative;
  margin-top: 8px;
}
.at-ptr {
  position: absolute;
  top: 0;
  width: var(--at-w);
  opacity: 0;
  transition: left 0.45s cubic-bezier(0.3, 0.7, 0.2, 1), opacity 0.25s;
}
.at-ptr.at-on {
  opacity: 1;
}
.at-arrow {
  position: absolute;
  left: 50%;
  top: 0;
  width: 16px;
  height: 22px;
  margin-left: -8px;
}
.at-arrow path {
  fill: var(--band-bar);
}
.at-plabel {
  position: absolute;
  left: 0;
  width: 100%;
  text-align: center;
  font-size: var(--fs-code-s);
  font-weight: 700;
  line-height: 30px;
  white-space: pre;
  color: var(--ink);
}
/* 한 줄 설명 */
.at-cap {
  display: flex;
  align-items: baseline;
  height: var(--lh-sub);
  margin-top: 18px;
  padding-left: var(--at-name);
  font-family: var(--sans);
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  white-space: pre;
  color: var(--ink);
}
.at-cap code {
  font-family: var(--mono);
  font-size: var(--fs-code-s);
}
.at-to {
  margin: 0 12px;
  color: var(--muted);
}
.at-cap b {
  font-weight: 700;
}
.at-cap .at-t {
  color: #166534;
}
.at-cap .at-f {
  color: #991b1b;
}
/* 회전마다의 결과 */
.at-prow {
  display: flex;
  align-items: center;
  margin-top: 14px;
  transition: opacity 0.35s;
}
.at-idxrow + .at-prow {
  margin-top: 2px;
}
.at-prow.at-off {
  opacity: 0;
  visibility: hidden;
  transition: none;
}
.at-rlabel {
  flex: none;
  width: var(--at-name);
  font-family: var(--sans);
  font-size: var(--fs-sub);
  font-weight: 700;
  line-height: var(--lh-sub);
  color: var(--ink);
}
.at-strip {
  display: flex;
  border: 2px solid var(--ink);
  border-radius: var(--r-sm);
  overflow: hidden;
}
.at-pcell + .at-pcell {
  border-left: 1px solid var(--ink);
}
.at-pcell {
  flex: none;
  box-sizing: border-box;
  width: var(--at-w);
  height: var(--at-h);
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--paper);
  font-size: var(--fs-code);
  line-height: 1;
}
.at-pcell.at-done {
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 700;
}
</style>
