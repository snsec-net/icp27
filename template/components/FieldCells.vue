<script setup lang="ts">
import { computed } from 'vue'
import { deckData } from '../composables/deckData'
import { useSteps } from '../composables/useSteps'

/**
 * 포맷 칸. 형식 지정 결과를 한 글자씩 칸에 넣어 출력 폭과 정렬을 보인다.
 *   <FieldCells name="fmt_demo" />
 *   <FieldCells :rows="[{ code: `'{:>5}'.format('ab')`, text: '   ab' }]" />
 */
const props = withDefaults(defineProps<{
  /** data/<name>.json (tools/fmt_demo.py의 결과) */
  name?: string
  /** 직접 줄 때: 코드와 그 결과 글자열 */
  rows?: Row[]
  /** 클릭마다 한 행씩 보인다 */
  step?: boolean
}>(), { step: true })

/** 형식 지정 하나: 결과 글자열에서 시작하는 칸, 적힌 폭, 실제로 차지한 글자 수 */
interface Field { start: number, width: number | null, len: number }
interface Row { code: string, text: string, fields?: Field[] }

/** 형식 문자열 속 글자 수. {{, }}, %%와 역슬래시 표기는 한 글자로 센다 */
function litLen(s: string) {
  return s.replace(/\{\{|\}\}|%%|\\./g, 'x').length
}

/**
 * fields가 없는 행은 코드의 첫 형식 지정에서 자리와 폭을 읽는다. 예: '{:10.3f}', f'{x:>8}', '%5d'
 * 형식 지정이 둘 이상이면 첫째만 읽는다.
 */
function fieldsOf(code: string, text: string): Field[] {
  const lit = /(['"])((?:\\.|(?!\1).)*)\1/.exec(code)
  if (!lit)
    return []
  const body = lit[2]
  const masked = body.replace(/\{\{|\}\}|%%/g, '\u0001\u0001')
  const spec = /\{([^{}]*)\}|%[-+ #0]*(\d+)?(?:\.\d+)?[a-z]/i
  const m = spec.exec(masked)
  if (!m)
    return []
  const w = m[0][0] === '{'
    ? /^(?:.?[<>=^])?[-+ ]?z?#?0?(\d+)?/.exec(m[1].includes(':') ? m[1].slice(m[1].indexOf(':') + 1) : '')?.[1]
    : m[2]
  const width = w ? Number(w) : null
  const start = litLen(body.slice(0, m.index))
  const after = m.index + m[0].length
  const len = spec.test(masked.slice(after)) ? (width ?? 0) : text.length - litLen(body.slice(after)) - start
  return [{ start, width, len: Math.max(len, 0) }]
}

/** 코드 조각에 색을 입힌다 */
function toks(src: string) {
  return [...src.matchAll(/[A-Z]?'[^']*'|[A-Z]?"[^"]*"|[A-Z_]\w*|\d+(?:\.\d+)?|\s+|./gi)].map((m) => {
    const t = m[0]
    const c = /^[A-Z]?['"]/i.test(t) ? 'str' : /^[A-Z_]/i.test(t) ? (src[m.index! + t.length] === '(' ? 'fn' : 'id') : /^\d/.test(t) ? 'num' : 'op'
    return { t, c }
  })
}

const list = computed(() => (props.rows ?? deckData(`${props.name}.json`)?.rows ?? []).map((r: Row) => {
  const chars = [...r.text]
  // 폭을 적은 형식 지정에만 꺾쇠를 단다.
  const fields = (r.fields ?? fieldsOf(r.code, r.text)).filter(f => f.width != null) as (Field & { width: number })[]
  const cols = Math.max(chars.length, ...fields.map(f => f.start + f.width))
  return {
    code: toks(r.code),
    cols,
    cells: Array.from({ length: cols }, (_, k) => ({
      ch: chars[k] ?? '',
      // 폭을 넘쳐 나온 글자
      over: fields.some(f => k >= f.start + f.width && k < f.start + f.len),
    })),
    fields,
  }
}))

// 상태 0에서 첫 행이 보이고, 클릭마다 한 행씩 더 보인다.
const state = useSteps(() => props.step ? Math.max(list.value.length, 1) : 1)
const shown = computed(() => props.step ? state.value + 1 : list.value.length)

/** 꺾쇠의 자리. 줄의 양 끝에서는 굵은 틀까지 덮는다 */
function span(f: { start: number, width: number }, cols: number) {
  const a = f.start === 0 ? 0 : 2
  const b = f.start + f.width >= cols ? 4 : 2
  return { left: `calc(${f.start} * var(--fwc-w) + ${a}px)`, width: `calc(${f.width} * var(--fwc-w) + ${b - a}px)` }
}
</script>

<template>
  <div class="fwc">
    <template v-for="(r, i) in list" :key="i">
      <div class="fwc-code" :class="{ 'fwc-off': i >= shown }">
        <span v-for="(t, k) in r.code" :key="k" :class="`tok-${t.c}`">{{ t.t }}</span>
      </div>
      <div class="fwc-arrow" :class="{ 'fwc-off': i >= shown }">
        →
      </div>
      <div class="fwc-out" :class="{ 'fwc-off': i >= shown }">
        <div class="fwc-cells">
          <span v-for="(c, k) in r.cells" :key="k" class="fwc-cell" :class="{ 'fwc-over': c.over }"><span v-if="c.ch === ' '" class="sp">␣</span><template v-else>{{ c.ch }}</template></span>
        </div>
        <!-- 출력 폭을 재는 꺾쇠 -->
        <div class="fwc-spans">
          <div v-for="(f, k) in r.fields" :key="k" class="fwc-span" :style="span(f, r.cols)">
            <span class="fwc-label">폭 {{ f.width }}</span>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style>
.fwc {
  --fwc-w: 46px;
  --fwc-h: 48px;
  display: grid;
  grid-template-columns: max-content max-content max-content;
  justify-content: center;
  column-gap: 22px;
  row-gap: 28px;
  margin-top: 4px;
  font-family: var(--mono);
  font-size: var(--fs-code);
  font-weight: 500;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.fwc-code,
.fwc-arrow {
  height: calc(var(--fwc-h) + 4px);
  line-height: calc(var(--fwc-h) + 4px);
  white-space: pre;
  transition: opacity 0.35s;
}
.fwc-arrow {
  color: var(--muted);
}
.fwc-out {
  transition: opacity 0.35s;
}
.fwc-off {
  opacity: 0;
  visibility: hidden;
  transition: none;
}
/* 한 글자가 한 칸. 모든 행의 칸이 같은 격자에 놓인다 */
.fwc-cells {
  display: inline-flex;
  border: 2px solid var(--ink);
  border-radius: var(--r-sm);
  overflow: hidden;
  vertical-align: top;
}
.fwc-cell + .fwc-cell {
  border-left: 1px solid var(--ink);
}
.fwc-cell {
  flex: none;
  box-sizing: border-box;
  width: var(--fwc-w);
  height: var(--fwc-h);
  display: flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
  background: var(--paper);
  color: var(--ink);
}
.fwc-cell.fwc-over {
  background: var(--chg-bg);
  color: var(--chg);
}
.fwc-spans {
  position: relative;
  height: 11px;
  margin-top: 5px;
}
.fwc-span {
  position: absolute;
  top: 0;
  box-sizing: border-box;
  height: 11px;
  border: 2px solid var(--accent);
  border-top: 0;
  border-radius: 0 0 var(--r-sm) var(--r-sm);
}
.fwc-label {
  position: absolute;
  left: 50%;
  top: -3px;
  transform: translateX(-50%);
  padding: 0 12px;
  background: var(--paper);
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: 26px;
  white-space: nowrap;
  color: var(--accent);
}
</style>
