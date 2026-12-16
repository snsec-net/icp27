<script setup lang="ts">
import { deckData } from '../composables/deckData'
import type { Tok } from '../composables/pyTokens'
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { offsetWithin } from '../composables/offsetWithin'
import { loadPyTokenizer, tokenizePython } from '../composables/pyTokens'
import { useSteps } from '../composables/useSteps'

/**
 * 파일 내용 상자. 글자 하나가 한 칸이고, 읽는 위치를 칸 사이에 깃발로 그린다.
 *   <FileBox name="file_read" newlines />
 *     data/file_read.json을 읽는다. tools/file_read_demo.py가 파일을 실제로 읽어 만든 것이다.
 *     상태 0은 파일을 연 직후, 상태 k는 k번째 읽기를 마친 모습이다.
 *   <FileBox file="memo.txt" :text="'첫 줄\n둘째 줄\n'" />
 *     내용만 보일 때. cursors, ops, results를 직접 줄 수도 있다.
 * 위치는 글자 수로 센다. 줄바꿈 문자도 한 글자이다.
 * 실행한 코드는 상자 위에 한 줄로 적는다. history를 주면 지나간 줄도 남겨 둔다.
 */
const props = withDefaults(defineProps<{
  /** data/<name>.json: { file, text, open, steps: [{ op, result, pos }] } */
  name?: string
  file?: string
  text?: string
  /** 줄 끝에 ↵를 그린다 */
  newlines?: boolean
  /** 상태마다의 읽는 위치 */
  cursors?: number[]
  /** 상태마다 실행한 코드 */
  ops?: string[]
  /** 상태마다 돌려받은 값의 repr */
  results?: string[]
  /** 실행한 코드를 한 줄씩 쌓아 둔다. 마지막 상태에 모든 줄이 남는다. */
  history?: boolean
  /** 긴 파일용 작은 글자. 깃발 없이 위치 막대만 그린다. */
  dense?: boolean
  /** 상자 너비(px). 없으면 본문 왼쪽 단의 너비(--col-l) */
  width?: number | string
  /** 깃발에 적는 말 */
  caret?: string
}>(), { caret: '읽는 위치' })

const data = computed(() => {
  if (!props.name)
    return undefined
  const d = deckData(`${props.name}.json`)
  if (!d)
    throw new Error(`FileBox: data/${props.name}.json이 없다`)
  return d as { file: string, text: string, open?: string, steps: { op: string, result: string, pos: number }[] }
})

const fileName = computed(() => props.file ?? data.value?.file ?? '')
// 파이썬의 문자열 위치와 맞도록 코드 포인트 단위로 센다.
const chars = computed(() => Array.from(props.text ?? data.value?.text ?? ''))
const cursorList = computed(() => props.cursors ?? (data.value ? [0, ...data.value.steps.map(s => s.pos)] : []))
const opList = computed(() => props.ops ?? (data.value ? [data.value.open ?? '', ...data.value.steps.map(s => s.op)] : []))
const resultList = computed(() => props.results ?? (data.value ? ['', ...data.value.steps.map(s => s.result)] : []))

const hasCursor = computed(() => cursorList.value.length > 0)
const hasOps = computed(() => opList.value.length > 0)
const state = useSteps(() => Math.max(cursorList.value.length, 1))

const clamp = (p: number) => Math.min(Math.max(p, 0), chars.value.length)
const cur = computed(() => clamp(cursorList.value[state.value] ?? 0))
/** 방금 읽은 부분의 시작. 뒤로 돌아갔으면 방금 읽은 부분이 없다. */
const prev = computed(() => state.value > 0 ? Math.min(clamp(cursorList.value[state.value - 1] ?? 0), cur.value) : cur.value)

interface Cell { i: number, ch: string, nl: boolean }
const rows = computed(() => {
  const out: Cell[][] = [[]]
  chars.value.forEach((ch, i) => {
    const nl = ch === '\n'
    out[out.length - 1].push({ i, ch: nl ? '↵' : ch, nl })
    if (nl && i < chars.value.length - 1)
      out.push([])
  })
  return out
})

function kind(i: number) {
  if (!hasCursor.value || i >= cur.value)
    return ''
  return i >= prev.value ? 'new' : 'read'
}
/** 같은 색 칸이 이어진 덩어리의 양 끝을 둥글린다. */
function cellClass(row: Cell[], k: number) {
  const me = kind(row[k].i)
  if (!me)
    return { 'fb-nl': row[k].nl }
  return {
    'fb-nl': row[k].nl,
    [`fb-${me}`]: true,
    'fb-s': k === 0 || kind(row[k - 1].i) !== me,
    'fb-e': k === row.length - 1 || kind(row[k + 1].i) !== me,
  }
}

// ---- 실행한 코드 줄. 색칠은 문법을 불러온 뒤에 입힌다.
const ready = ref(false)
const opLines = computed(() => opList.value.map((op, k) => ({
  toks: (op ? tokenizePython(op)?.[0] : undefined) ?? [{ t: op, c: 'id' }] as Tok[],
  result: resultList.value[k] ?? '',
})))

// ---- 읽는 위치 표시. 칸의 자리를 재어 겹쳐 그리고, 상태가 바뀌면 미끄러져 간다.
const body = ref<HTMLElement>()
const caretPos = reactive({ x: 0, y: 0, ok: false })

function measure() {
  const el = body.value
  if (!el || !hasCursor.value)
    return
  // 아직 화면에 놓이지 않은 슬라이드에서는 재지 않는다. 놓인 뒤 첫 자리는 움직임 없이 잡는다.
  if (!el.offsetWidth) {
    caretPos.ok = false
    return
  }
  const n = chars.value.length
  // 파일 끝에서는 마지막 칸의 오른쪽에 둔다.
  const cell = el.querySelector<HTMLElement>(`[data-i="${n ? Math.min(cur.value, n - 1) : -1}"]`)
  if (!cell)
    return
  const p = offsetWithin(cell, el)
  caretPos.x = p.x + (n && cur.value >= n ? cell.offsetWidth : 0)
  caretPos.y = p.y
  requestAnimationFrame(() => (caretPos.ok = true))
}

let ro: ResizeObserver | undefined
let giveUp: ReturnType<typeof setTimeout> | undefined
onMounted(() => {
  measure()
  document.fonts?.ready.then(measure)
  if (body.value && typeof ResizeObserver !== 'undefined') {
    ro = new ResizeObserver(measure)
    ro.observe(body.value)
  }
  // 색칠을 기다리느라 내보내기가 멈추지 않게, 문법을 못 불러와도 얼마 뒤에는 기다림을 푼다.
  if (hasOps.value) {
    loadPyTokenizer().catch(() => {}).finally(() => (ready.value = true))
    giveUp = setTimeout(() => (ready.value = true), 8000)
  }
  else {
    ready.value = true
  }
})
onUnmounted(() => {
  ro?.disconnect()
  clearTimeout(giveUp)
})
watch([cur, rows, () => props.dense, () => props.newlines], measure, { flush: 'post' })
</script>

<template>
  <div
    class="fb" :class="{ 'fb-dense': dense, 'fb-cur': hasCursor, 'fb-marks': newlines }"
    :style="width ? { width: `${width}px` } : undefined"
    :data-slidev-export-pending="ready ? undefined : ''"
  >
    <div v-if="hasOps" class="fb-ops" :class="{ 'fb-hist': history }">
      <div
        v-for="(o, k) in opLines" :key="k" class="fb-op"
        :class="{ 'fb-on': history ? k <= state : k === state, 'fb-past': history && k < state }"
      >
        <span class="fb-op-code" :class="{ 'fb-wide': !o.result }"><span v-for="(t, j) in o.toks" :key="j" :class="`tok-${t.c}`">{{ t.t }}</span></span>
        <template v-if="o.result">
          <span class="fb-op-arrow">→</span>
          <span><span class="fb-op-val">{{ o.result }}</span></span>
        </template>
      </div>
    </div>
    <div class="fb-box">
      <div class="fb-tab">
        <svg viewBox="0 0 14 16" aria-hidden="true"><path d="M2.2 1h6.2l3.4 3.4V15H2.2z M8.2 1v3.6h3.6" /></svg>
        <span>{{ fileName }}</span>
      </div>
      <div ref="body" class="fb-text">
        <div v-for="(row, r) in rows" :key="r" class="fb-row">
          <span v-if="!chars.length" class="fb-ch" data-i="-1" />
          <span v-for="(c, k) in row" :key="c.i" class="fb-ch" :class="cellClass(row, k)" :data-i="c.i">{{ c.ch }}</span>
        </div>
        <div
          v-if="hasCursor" class="fb-caret" :class="{ 'fb-jump': !caretPos.ok }"
          :style="{ transform: `translate(${caretPos.x}px, ${caretPos.y}px)` }"
        >
          <span v-if="!dense && caret" class="fb-flag">{{ caret }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style>
.fb {
  font-family: var(--sans);
  font-weight: 500;
  --fb-fs: var(--fs-code);
  --fb-lh: var(--lh-code);
  /* 줄 위에 깃발이 들어갈 자리 */
  --fb-gap: 0px;
  width: var(--col-l, 664px);
}
.fb.fb-dense {
  --fb-fs: var(--fs-code-s);
  --fb-lh: var(--lh-code-s);
}
.fb.fb-cur:not(.fb-dense) {
  --fb-gap: 36px;
}
/* 실행한 코드와 돌려받은 값. 상태마다 한 줄씩 같은 자리에 겹쳐 두고 지금 것만 보인다.
   앞 줄이 먼저 빠진 뒤에 새 줄이 나와서 두 줄의 글자가 겹쳐 보이지 않는다. */
.fb-ops {
  position: relative;
  height: var(--fb-lh);
  margin-bottom: 16px;
}
.fb-op {
  position: absolute;
  left: 0;
  top: 0;
  display: flex;
  align-items: center;
  gap: 16px;
  height: var(--fb-lh);
  font-family: var(--mono);
  font-size: var(--fb-fs);
  font-weight: 500;
  line-height: var(--fb-lh);
  white-space: pre;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
  opacity: 0;
  visibility: hidden;
  transition: opacity 0.12s, visibility 0s 0.12s;
}
.fb-op.fb-on {
  opacity: 1;
  visibility: visible;
  transition: opacity 0.25s 0.12s;
}
.fb-op.fb-past {
  opacity: 0.45;
}
/* 쌓아 둘 때는 코드, 화살표, 값의 세로줄을 맞춘다. */
.fb-ops.fb-hist {
  display: grid;
  grid-template-columns: max-content max-content 1fr;
  column-gap: 16px;
  height: auto;
}
.fb-hist > .fb-op {
  position: static;
  display: grid;
  grid-template-columns: subgrid;
  grid-column: 1 / -1;
}
/* 돌려받은 값이 없는 줄은 칸을 넓히지 않게 줄 전체를 쓴다. */
.fb-hist .fb-op-code.fb-wide {
  grid-column: 1 / -1;
}
.fb-op-arrow {
  color: var(--muted);
}
.fb-op-val {
  padding: 0 10px;
  border-radius: var(--r-sm);
  background: var(--chg-bg);
  color: var(--chg);
}
.fb-box {
  position: relative;
  background: var(--paper);
  border: 1px solid var(--rule);
  border-radius: var(--r-box);
  overflow: hidden;
}
/* 다른 상자의 탭(.box-tab)과 같은 높이로 맞춘다. */
.fb-tab {
  display: flex;
  align-items: center;
  gap: 8px;
  width: max-content;
  box-sizing: border-box;
  height: var(--tab-h, 33px);
  padding: 0 16px 0 12px;
  font-family: var(--mono);
  font-size: var(--fs-label);
  font-weight: 500;
  line-height: var(--lh-label, 24px);
  color: var(--muted);
  white-space: nowrap;
  background: var(--code-bg);
  border-right: 1px solid var(--rule);
  border-bottom: 1px solid var(--rule);
  border-bottom-right-radius: var(--r-box);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.fb-tab svg {
  width: 14px;
  height: 16px;
  fill: var(--paper);
  stroke: currentColor;
  stroke-width: 1.3;
  stroke-linejoin: round;
}
.fb-text {
  position: relative;
  padding: 12px 28px 22px 24px;
  font-family: var(--mono);
  font-size: var(--fb-fs);
  font-weight: 500;
  line-height: var(--fb-lh);
  color: var(--ink);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
/* 파일 끝에 선 깃발이 상자 밖으로 나가지 않게 오른쪽을 비운다. */
.fb.fb-cur:not(.fb-dense) .fb-text {
  padding-right: 132px;
}
.fb-row {
  display: flex;
  height: var(--fb-lh);
  margin-top: var(--fb-gap);
  white-space: pre;
}
.fb-ch {
  flex: none;
  min-width: calc(1ch + 4px);
  height: var(--fb-lh);
  text-align: center;
  transition: background-color 0.3s, color 0.3s;
}
/* 읽는 위치를 그리지 않을 때는 글자 사이를 벌리지 않는다. */
.fb:not(.fb-cur) .fb-ch {
  min-width: 0;
}
/* 줄바꿈 문자. newlines가 없으면 자리만 둔다. */
.fb-ch.fb-nl {
  min-width: 0;
  width: 0;
  overflow: hidden;
  color: var(--faint);
}
.fb.fb-marks .fb-ch.fb-nl {
  min-width: calc(1ch + 4px);
  width: auto;
}
.fb-ch.fb-read {
  background: var(--accent-soft);
  color: var(--muted);
}
.fb-ch.fb-read.fb-nl {
  color: var(--faint);
}
.fb-ch.fb-new {
  background: var(--chg-bg);
  color: var(--chg);
}
.fb-ch.fb-s {
  border-top-left-radius: 6px;
  border-bottom-left-radius: 6px;
}
.fb-ch.fb-e {
  border-top-right-radius: 6px;
  border-bottom-right-radius: 6px;
}
/* 읽는 위치: 깃대와 깃발 */
.fb-caret {
  position: absolute;
  left: 0;
  top: 0;
  width: 0;
  height: var(--fb-lh);
  pointer-events: none;
  transition: transform 0.45s cubic-bezier(0.3, 0.7, 0.2, 1);
}
.fb-caret.fb-jump {
  transition: none;
}
.fb-caret::before {
  content: '';
  position: absolute;
  left: -1.5px;
  top: calc(4px - var(--fb-gap));
  bottom: -2px;
  width: 3px;
  border-radius: 2px;
  background: var(--accent);
}
.fb-flag {
  position: absolute;
  left: -1.5px;
  top: calc(4px - var(--fb-gap));
  padding: 0 10px 0 11px;
  border-radius: var(--r-sm);
  background: var(--accent);
  color: var(--paper);
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: 28px;
  white-space: nowrap;
}
/* 깃발이 없을 때는 막대 위에 작은 세모를 얹는다. */
.fb.fb-dense .fb-caret::before {
  top: -2px;
}
.fb.fb-dense .fb-caret::after {
  content: '';
  position: absolute;
  left: -6px;
  top: -5px;
  border-left: 6px solid transparent;
  border-right: 6px solid transparent;
  border-top: 7px solid var(--accent);
}
</style>
