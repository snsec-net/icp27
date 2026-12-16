<script setup lang="ts">
import { onMounted, provide, ref, watch } from 'vue'
import { useSteps } from '../composables/useSteps'

/**
 * Markdown 표를 감싸 모양을 입힌다. 여는 태그 다음에 빈 줄을 두고 표를 적는다.
 *   <Tbl mono="1" caption="[표 설명]">
 *
 *   | 호출 | 값 |
 *   |---|---|
 *   | `range(5)` | 0, 1, 2, 3, 4 |
 *
 *   </Tbl>
 */
const props = defineProps<{
  /** 코드 글꼴로 쓸 열 번호(1부터). "1" 또는 "1,3" */
  mono?: string | number
  /** 표 아래의 대괄호 캡션 */
  caption?: string
  /** 본문 행을 클릭마다 한 줄씩 보인다 */
  reveal?: boolean
  /** 표 너비(px). 없으면 내용 너비 */
  width?: number | string
}>()

const root = ref<HTMLElement>()

function bodyRows() {
  return [...(root.value?.querySelectorAll<HTMLTableRowElement>('tbody > tr') ?? [])]
}

// 상태 k에서 본문 행 k줄이 보인다. reveal이 없으면 클릭을 쓰지 않는다.
const state = useSteps(() => props.reveal ? bodyRows().length + 1 : 1)

// 표 안의 Cover는 행이 모두 나온 다음 클릭을 쓰도록 표보다 늦게 등록한다.
const waiting: (() => void)[] = []
let mounted = false
provide('tbl-defer', (fn: () => void) => {
  if (mounted)
    fn()
  else
    waiting.push(fn)
})

/** 코드 글꼴 열 표시 */
function markColumns() {
  const cols = new Set(String(props.mono ?? '').split(/[\s,]+/).filter(Boolean).map(Number))
  for (const tr of bodyRows())
    [...tr.cells].forEach((cell, i) => cell.classList.toggle('tbl-mono', cols.has(i + 1)))
}

// 슬라이드를 열 때 한꺼번에 나타나는 행에는 강조를 넣지 않는다.
let settled = false

/** 아직 차례가 아닌 행은 자리만 차지하게 숨긴다. */
function showRows(now: number, before?: number) {
  bodyRows().forEach((tr, i) => {
    tr.classList.toggle('tbl-off', !!props.reveal && i >= now)
    tr.classList.toggle('tbl-new', !!props.reveal && settled && before === now - 1 && i === now - 1)
  })
}

onMounted(() => {
  mounted = true
  waiting.splice(0).forEach(fn => fn())
  markColumns()
  showRows(state.value)
  setTimeout(() => (settled = true), 300)
  // 강조가 끝나면 표시를 지운다. 남겨 두면 슬라이드로 돌아올 때 다시 깜빡인다.
  root.value?.addEventListener('animationend', (e) => {
    (e.target as HTMLElement).closest('tr')?.classList.remove('tbl-new')
  })
})
watch(state, (now, before) => showRows(now, before), { flush: 'post' })
watch(() => [props.mono, props.reveal], () => {
  markColumns()
  showRows(state.value)
}, { flush: 'post' })
</script>

<template>
  <div class="tbl" :style="width ? { '--tbl-w': `${width}px` } : undefined">
    <div ref="root" class="tbl-wrap">
      <slot />
    </div>
    <div v-if="caption" class="figcap">
      {{ caption }}
    </div>
  </div>
</template>

<style>
.tbl {
  margin-top: 8px;
}
.lec-body > ul + .tbl,
.lec-body > p + .tbl {
  margin-top: 20px;
}
/* 칸마다 제 테두리를 그리게 해서, 숨긴 행의 줄이 남지 않는다. */
.tbl table {
  width: var(--tbl-w, auto);
  max-width: 100%;
  margin: 0 auto;
  border-collapse: separate;
  border-spacing: 0;
  border-top: 2px solid var(--ink);
  border-bottom: 2px solid var(--ink);
  font-family: var(--sans);
  color: var(--ink);
}
/* 한 행의 칸들은 글꼴이 달라도 첫 줄의 밑선을 맞춘다. 위아래 여백으로 한 줄짜리 행의 글이 가운데에 온다. */
.tbl th,
.tbl td {
  box-sizing: border-box;
  text-align: left;
  vertical-align: baseline;
}
.tbl th {
  padding: 9px 24px 8px;
  border-bottom: 1px solid var(--ink);
  background: var(--th-bg);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: var(--lh-small);
  white-space: nowrap;
}
.tbl td {
  padding: 11px 24px 9px;
  font-size: var(--fs-sub);
  font-weight: 500;
  line-height: var(--lh-sub);
  transition: opacity 0.3s;
}
.tbl tbody > tr + tr > td {
  border-top: 1px solid var(--rule);
}
/* 표 속의 코드는 본문 글자색으로 둔다. 칸마다 빨간 글자가 들면 표가 어수선하다. */
.lec-body .tbl :is(td, th) > code,
.tbl code {
  padding: 0;
  background: none;
  color: inherit;
  font-family: var(--mono);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
  white-space: nowrap;
}
.tbl td.tbl-mono {
  font-family: var(--mono);
  font-weight: 700;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
  white-space: nowrap;
}
/* 열 전체가 코드이면 코드 조각의 바탕을 빼고 칸의 글자 크기와 굵기를 따른다. */
.tbl td.tbl-mono > code {
  padding: 0;
  border-radius: 0;
  background: none;
  font-size: inherit;
  font-weight: inherit;
}
.tbl tr.tbl-off {
  visibility: hidden;
}
.tbl tr.tbl-off > td {
  opacity: 0;
  transition: none;
}
/* 방금 나온 행은 잠깐 바탕색이 들어왔다가 빠진다. */
.tbl tr.tbl-new > td {
  animation: tbl-new 1.2s ease-out;
}
@keyframes tbl-new {
  from {
    background-color: var(--chg-bg);
  }
  to {
    background-color: transparent;
  }
}
</style>
