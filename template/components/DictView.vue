<script setup lang="ts">
import { computed } from 'vue'
import { useAskSteps } from '../composables/useSteps'

type Pair = [string, string]

const props = defineProps<{
  /** 변수 이름 */
  name: string
  /** 상태마다의 키와 값 목록. Python의 repr 글자 그대로 적는다. */
  states: Pair[][]
  /**
   * 상태 k에서 그림 위에 보일 코드 한 줄.
   * 상태 수와 같으면 ops[k], 하나 적으면 첫 상태를 비우고 ops[k - 1]을 쓴다.
   */
  ops?: string[]
  caption?: string
  /**
   * 코드 줄을 먼저 보이고 한 번 더 눌러야 그림이 바뀐다 (지목 → 공개).
   * 값 없이 쓰면 모든 상태, `:ask="[2, 3]"`이면 그 번호의 상태만 나눈다.
   */
  ask?: boolean | number[]
}>()

// 치수(px): 상자 높이, 줄 사이
const BOX = 56
const GAP = 16
const PITCH = BOX + GAP

const frame = useAskSteps(() => props.states.length, () => props.ask)
const state = computed(() => frame.value.k)
const pending = computed(() => frame.value.pending)

const allKeys = computed(() => [...new Set(props.states.flatMap(s => s.map(p => p[0])))])
const allValues = computed(() => [...new Set(props.states.flatMap(s => s.map(p => p[1])))])
const maxRows = computed(() => Math.max(1, ...props.states.map(s => s.length)))

// 바로 앞 상태와 견주어 새로 생긴 쌍과 값이 바뀐 쌍을 가린다.
// 지목 단계에서는 앞 상태를 바뀐 곳 표시 없이 그대로 둔다.
const rows = computed(() => {
  const k = pending.value ? state.value - 1 : state.value
  const before = k > 0 && !pending.value ? new Map(props.states[k - 1]) : null
  return props.states[k].map(([key, value]) => ({
    key,
    value,
    fresh: !!before && !before.has(key),
    changed: !!before && before.has(key) && before.get(key) !== value,
  }))
})

const height = computed(() => Math.max(1, rows.value.length) * PITCH - GAP)

const opLines = computed(() => props.ops ?? [])
const opAt = computed(() => opLines.value.length >= props.states.length ? state.value : state.value - 1)

const KEYWORDS = new Set(['del', 'in', 'not', 'and', 'or', 'if', 'else', 'for'])
const CONSTS = new Set(['True', 'False', 'None'])
const TOKEN = /(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|\d[\d_]*(?:\.\d*)?|[A-Z_\u00A1-\uFFFF][\w\u00A1-\uFFFF]*|\s+|./gi

/** 코드 한 줄을 색 분류가 붙은 조각으로 나눈다. */
function tokens(text: string) {
  const toks = [...text.matchAll(TOKEN)].map(m => m[0])
  return toks.map((t, i) => {
    let c = 'op'
    if (/^["']/.test(t))
      c = 'str'
    else if (/^\d/.test(t) || CONSTS.has(t))
      c = 'num'
    else if (KEYWORDS.has(t))
      c = 'kw'
    else if (/^[A-Z_\u00A1-\uFFFF]/i.test(t))
      c = toks[i + 1] === '(' ? 'fn' : 'id'
    return { t, c }
  })
}

/** 높이 h인 여는 중괄호. 닫는 중괄호는 좌우로 뒤집어 쓴다. */
function brace(h: number) {
  const m = h / 2
  return `M20 1C12 1 11 5 11 13V${m - 13}C11 ${m - 4} 8 ${m} 2 ${m}C8 ${m} 11 ${m + 4} 11 ${m + 13}V${h - 13}C11 ${h - 5} 12 ${h - 1} 20 ${h - 1}`
}
const braceStyle = computed(() => ({ d: `path('${brace(height.value)}')` }))
</script>

<template>
  <div class="dv">
    <!-- 모든 줄을 같은 칸에 겹쳐 두어 가장 긴 줄만큼 자리를 잡는다. -->
    <div v-if="opLines.length" class="dv-op" :class="{ 'dv-ask': pending }">
      <span v-for="(line, i) in opLines" :key="i" class="dv-op-line" :class="{ 'dv-on': i === opAt }"><span v-for="(tk, j) in tokens(line)" :key="j" :class="`tok-${tk.c}`">{{ tk.t }}</span><span class="ask-pill" :class="{ 'ask-on': pending && i === opAt }">?</span></span>
    </div>
    <div class="dv-pic" :style="{ height: `${maxRows * PITCH - GAP}px` }">
      <div class="dv-frame">
        <span class="dv-name">{{ name }}</span>
        <span class="dv-brace"><svg :height="height" width="22"><path :d="brace(height)" :style="braceStyle" /></svg></span>
        <div class="dv-rows" :style="{ height: `${height}px` }">
          <!-- 줄의 너비를 잡는 보이지 않는 줄 -->
          <div class="dv-row dv-sizer">
            <span class="dv-box"><span v-for="k in allKeys" :key="k" class="dv-ghost">{{ k }}</span></span>
            <span class="dv-arrow" />
            <span class="dv-box"><span v-for="v in allValues" :key="v" class="dv-ghost">{{ v }}</span></span>
          </div>
          <TransitionGroup name="dv-row">
            <div
              v-for="(row, i) in rows" :key="row.key" class="dv-row"
              :class="{ 'dv-fresh': row.fresh, 'dv-changed': row.changed }" :style="{ top: `${i * PITCH}px` }"
            >
              <span class="dv-box dv-key">
                <span class="dv-text"><span v-for="(tk, j) in tokens(row.key)" :key="j" :class="`tok-${tk.c}`">{{ tk.t }}</span></span>
                <span v-for="k in allKeys" :key="k" class="dv-ghost">{{ k }}</span>
              </span>
              <svg class="dv-arrow" viewBox="0 0 72 20"><path class="dv-shaft" d="M7 10H56" /><path class="dv-tip" d="M65 10L53 4.5V15.5Z" /></svg>
              <span class="dv-box dv-value">
                <span :key="row.value" class="dv-text"><span v-for="(tk, j) in tokens(row.value)" :key="j" :class="`tok-${tk.c}`">{{ tk.t }}</span></span>
                <span v-for="v in allValues" :key="v" class="dv-ghost">{{ v }}</span>
              </span>
            </div>
          </TransitionGroup>
        </div>
        <span class="dv-brace dv-close"><svg :height="height" width="22"><path :d="brace(height)" :style="braceStyle" /></svg></span>
      </div>
    </div>
    <div v-if="caption" class="figcap">
      {{ caption }}
    </div>
  </div>
</template>

<style>
.dv {
  width: max-content;
  margin: 26px auto 0;
  font-family: var(--mono);
  font-size: var(--fs-code);
  font-weight: 500;
  line-height: var(--lh-code);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
  white-space: pre;
}
.dv-op {
  display: grid;
  width: max-content;
  min-width: 100%;
  box-sizing: border-box;
  margin-bottom: 34px;
  padding: 10px 24px;
  background: var(--code-bg);
  border: 1px solid var(--rule);
  border-radius: var(--r-box);
}
/* 지목 단계: 아직 실행하지 않은 코드 */
.dv-op {
  transition: border-color 0.25s, box-shadow 0.25s;
}
.dv-op.dv-ask {
  border-color: var(--band-bar);
  box-shadow: 0 0 0 2px var(--band-bar);
}
/* 앞 줄이 먼저 사라지고 다음 줄이 나온다. 두 줄의 글자가 겹쳐 보이지 않는다. */
.dv-op-line {
  grid-area: 1 / 1;
  opacity: 0;
  transition: opacity 0.12s;
}
.dv-op-line.dv-on {
  opacity: 1;
  transition: opacity 0.25s 0.12s;
}
.dv-frame {
  display: flex;
  align-items: center;
  width: max-content;
}
.dv-name {
  margin-right: 18px;
  font-weight: 700;
}
.dv-brace {
  flex: none;
  align-self: flex-start;
  width: 22px;
}
.dv-brace svg {
  display: block;
  overflow: visible;
  transition: height 0.4s cubic-bezier(0.3, 0.7, 0.2, 1);
}
.dv-brace path {
  fill: none;
  stroke: var(--ink);
  stroke-width: 2.5;
  stroke-linecap: round;
  transition: d 0.4s cubic-bezier(0.3, 0.7, 0.2, 1);
}
.dv-brace.dv-close {
  transform: scaleX(-1);
}
.dv-rows {
  position: relative;
  margin: 0 12px;
  transition: height 0.4s cubic-bezier(0.3, 0.7, 0.2, 1);
}
.dv-row {
  position: absolute;
  left: 0;
  display: flex;
  align-items: center;
  height: 56px;
  transition: top 0.4s cubic-bezier(0.3, 0.7, 0.2, 1), opacity 0.3s;
}
.dv-row.dv-sizer {
  position: static;
  height: 0;
  overflow: hidden;
  visibility: hidden;
}
/* 상자마다 모든 키(값)를 보이지 않게 겹쳐 넣어, 어느 상태에서나 같은 너비가 된다. */
.dv-box {
  display: inline-grid;
  align-items: center;
  box-sizing: border-box;
  height: 56px;
  padding: 0 20px;
  border: 1.5px solid var(--muted);
  border-radius: var(--r-box);
  background: var(--paper);
  transition: background-color 0.45s, border-color 0.45s;
}
.dv-box > * {
  grid-area: 1 / 1;
}
.dv-ghost {
  visibility: hidden;
}
.dv-key {
  background: var(--accent-soft);
  border-color: var(--accent);
}
.dv-arrow {
  flex: none;
  width: 72px;
  height: 20px;
}
.dv-shaft {
  fill: none;
  stroke: var(--muted);
  stroke-width: 2;
  stroke-linecap: round;
}
.dv-tip {
  fill: var(--muted);
}
/* 새로 넣은 쌍과 바뀐 값은 바뀐 값의 색으로 칠한다. */
.dv-fresh .dv-box,
.dv-changed .dv-value {
  background: var(--chg-bg);
  border-color: var(--chg);
}
/* 굵게 하지 않는다. 굵기가 바뀌면 한글의 너비가 달라져 상자가 움직인다. */
.dv-fresh .dv-text > span,
.dv-changed .dv-value .dv-text > span {
  color: var(--chg);
}
.dv-fresh .dv-shaft {
  stroke: var(--chg);
}
.dv-fresh .dv-tip {
  fill: var(--chg);
}
.dv-row-enter-active {
  transition: opacity 0.35s 0.1s, transform 0.35s 0.1s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.dv-row-enter-from {
  opacity: 0;
  transform: translateX(-28px);
}
.dv-row-leave-active {
  transition: opacity 0.25s;
}
.dv-row-leave-to {
  opacity: 0;
}
</style>
