<script setup lang="ts">
import { computed } from 'vue'
import { deckData } from '../composables/deckData'
import { codeMetrics, codeVars } from '../composables/metrics'
import { splitSpaces } from '../composables/spaces'
import { useSteps } from '../composables/useSteps'

/**
 * 대화창(파이썬 쉘) 상자. 입력과 결과를 번갈아 보여 준다.
 * 내용은 examples/<name>.repl을 실제로 실행해 만든 data/<name>.json에서 온다.
 */
const props = withDefaults(defineProps<{
  name: string
  title?: string
  /** 클릭마다 입력 하나씩 등장 (기본). false면 처음부터 전부 */
  step?: boolean
  /** 공백을 ␣로 표시 */
  spaces?: boolean
  /** 너비(px). 없으면 본문의 왼쪽 칸 너비 */
  width?: number
  /** 긴 코드용 작은 크기 */
  dense?: boolean
}>(), { title: '대화창', step: true })

interface Tok { t: string, c: string }
interface Entry { src: string[], out: string, err: boolean, tokens: Tok[][] }

const entries: Entry[] = deckData(`${props.name}.json`).entries

// 상태 k는 입력 k개까지 보인 모습이다.
const state = useSteps(() => props.step ? entries.length + 1 : 1)
const shown = computed(() => props.step ? state.value : entries.length)
const mode = computed(() => props.spaces ? 'all' as const : undefined)
// 글자 크기와 줄 높이, >>> 칸의 너비는 CodeBox와 같은 값을 쓴다.
const vars = computed(() => codeVars(codeMetrics(props.dense)))

function outLines(e: Entry) {
  return e.out === '' ? [] : e.out.split('\n')
}
</script>

<template>
  <div class="rp" :style="[vars, width ? { width: `${width}px` } : undefined]">
    <div class="box-tab rp-tab">
      {{ title }}
    </div>
    <TransitionGroup name="rp-entry" tag="div" class="rp-body">
      <div v-for="(e, i) in entries.slice(0, shown)" :key="i" class="rp-entry" :class="{ newest: step && i === shown - 1 }">
        <div v-for="(toks, k) in e.tokens" :key="`s${k}`" class="rp-row"><span class="rp-prompt">{{ k === 0 ? '>>>' : '...' }}</span><span class="rp-code"><span v-for="(t, j) in toks" :key="j" :class="`tok-${t.c}`"><template v-for="(pc, m) in splitSpaces(t.t, mode)" :key="m"><span v-if="pc.sp" class="sp">␣</span><template v-else>{{ pc.t }}</template></template></span></span></div>
        <div v-for="(line, k) in outLines(e)" :key="`o${k}`" class="rp-row out" :class="{ err: e.err, last: e.err && k === outLines(e).length - 1 }"><span class="rp-prompt" /><span class="rp-code"><template v-for="(pc, m) in splitSpaces(line, mode)" :key="m"><span v-if="pc.sp" class="sp">␣</span><template v-else>{{ pc.t }}</template></template></span></div>
      </div>
    </TransitionGroup>
  </div>
</template>

<style>
/* --cb-fs, --cb-lh, --cb-gut은 composables/metrics.ts의 값이다. */
.rp {
  width: var(--col-l);
  background: var(--code-bg);
  border: 1px solid var(--rule);
  border-radius: var(--r-box);
  overflow: hidden;
}
.rp-tab {
  color: #5b21b6;
  background: #ede9fe;
}
.rp-body {
  padding: 10px 0 12px;
  font-family: var(--mono);
  font-size: var(--cb-fs);
  font-weight: 500;
  line-height: var(--cb-lh);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.rp-entry {
  border-left: 4px solid transparent;
  transition: background-color 0.4s, border-color 0.4s;
}
.rp-entry.newest {
  background: var(--band);
  border-left-color: var(--band-bar);
}
.rp-row {
  display: flex;
  min-height: var(--cb-lh);
}
.rp-prompt {
  flex: none;
  width: calc(var(--cb-gut) - 4px);
  padding-right: 14px;
  text-align: right;
  color: #7c3aed;
  opacity: 0.75;
  user-select: none;
}
.rp-code {
  padding-right: 16px;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
/* 결과는 입력과 구별되게 짙은 파랑으로 */
.rp-row.out .rp-code {
  color: var(--accent);
}
/* 오류 메시지(traceback)는 줄이 길어 작은 코드 크기로 적는다. */
.rp-row.out.err {
  min-height: var(--lh-code-s);
}
.rp-row.out.err .rp-code {
  color: #b91c1c;
  font-size: var(--fs-code-s);
  line-height: var(--lh-code-s);
}
.rp-row.out.err.last .rp-code {
  font-weight: 700;
}
.rp-entry-enter-active {
  transition: opacity 0.3s, transform 0.3s;
}
.rp-entry-enter-from {
  opacity: 0;
  transform: translateY(8px);
}
</style>
