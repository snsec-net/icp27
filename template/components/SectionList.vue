<script setup lang="ts">
import { computed } from 'vue'
import { useSections } from './Roadmap.vue'

/**
 * 번호가 붙은 절 목록. 간지(layouts/divider.vue)와 CONTENTS(layouts/contents.vue)가 쓴다.
 *   <SectionList />                         절 이름만
 *   <SectionList expand="all" />            절마다 꼭지를 함께 (CONTENTS)
 *   <SectionList :current="2" />            2번째 절만 진하게, 그 절의 꼭지를 함께 (간지)
 * 줄이 많아 자리를 넘으면 간격과 글자를 줄이고, 그래도 넘으면 간지는 지금 절만, CONTENTS는 절 이름만 보인다.
 */
const props = withDefaults(defineProps<{
  /** 지금 절. 머리말 sections의 순서(1부터) */
  current?: number
  /** 꼭지를 보일 절. 기본값은 current가 있으면 그 절, 없으면 보이지 않음 */
  expand?: 'all' | 'current' | 'none'
}>(), {})

const sections = useSections()
const expand = computed(() => props.expand ?? (props.current ? 'current' : 'none'))

/** 목록이 놓이는 자리 (.secl: x 560~1224, y 72~676). 높이는 어림이 빗나갈 때를 대비해 8px 덜 잡는다. */
const WIDTH = 664
const HEIGHT = 596

/** 글자 너비 어림. 한글은 0.92em, 영문과 숫자는 0.62em으로 넉넉히 잡는다. */
function ems(s: string) {
  let w = 0
  for (const ch of s)
    w += /[\u1100-\u11FF\u3000-\u9FFF\uAC00-\uD7AF\uFF00-\uFFEF]/.test(ch) ? 0.92 : ch === ' ' ? 0.3 : /[A-Z]/.test(ch) ? 0.72 : 0.62
  return w
}
function lines(s: string, fs: number, width: number) {
  return Math.max(1, Math.ceil(ems(s) * fs / width))
}

interface Mode {
  name: 'roomy' | 'tight' | 'flow'
  /** 절 이름: 글자 크기, 줄 높이, 위아래 여백의 합, 번호 칸 너비 */
  fs: number
  lh: number
  pad: number
  num: number
  /** 꼭지: 글자 크기, 줄 높이 */
  ifs: number
  ilh: number
}
// 글자 크기는 styles/index.css의 토큰 값이다 (.secl-* 클래스가 같은 토큰을 쓴다).
const ROOMY: Mode = { name: 'roomy', fs: 40, lh: 50, pad: 34, num: 68, ifs: 28, ilh: 42 }
const TIGHT: Mode = { name: 'tight', fs: 40, lh: 50, pad: 14, num: 68, ifs: 24, ilh: 36 }
const FLOW: Mode = { name: 'flow', fs: 28, lh: 42, pad: 10, num: 48, ifs: 20, ilh: 32 }

/** 두 자리 번호가 있으면 번호 칸을 넓힌다 (.secl-row의 --secl-wide). */
const wide = computed(() => sections.value.some(s => s.no > 9) ? 28 : 0)

function height(mode: Mode, shown: typeof sections.value, withItems: (index: number) => boolean) {
  let h = 0
  const num = mode.num + wide.value * (mode.name === 'flow' ? 0.6 : 1)
  for (const s of shown) {
    h += lines(s.title, mode.fs, WIDTH - num) * mode.lh + mode.pad
    if (!withItems(s.index) || !s.items.length)
      continue
    if (mode.name === 'flow') {
      // 꼭지를 옆으로 이어 적는다. 꼭지 사이 간격 34px, 줄바꿈으로 남는 자리를 15% 더한다.
      const total = s.items.reduce((sum, it) => sum + ems(it) * mode.ifs + 34, 0) * 1.15
      h += Math.max(1, Math.ceil(total / (WIDTH - num))) * mode.ilh + 6
    }
    else {
      h += s.items.reduce((sum, it) => sum + lines(it, mode.ifs, WIDTH - num - 23) * mode.ilh, 0) + 10
    }
  }
  return h
}

const view = computed(() => {
  const all = sections.value
  const cur = all.find(s => s.index === props.current)
  const open = (index: number) => expand.value === 'all' || (expand.value === 'current' && index === props.current)
  const tries: { mode: Mode, shown: typeof all, items: boolean }[] = expand.value === 'none'
    ? [{ mode: ROOMY, shown: all, items: false }, { mode: TIGHT, shown: all, items: false }]
    : expand.value === 'all'
      ? [
          // CONTENTS의 꼭지는 절 이름보다 한 단계 작게 적는다.
          { mode: { ...ROOMY, ifs: 24, ilh: 36 }, shown: all, items: true },
          { mode: TIGHT, shown: all, items: true },
          { mode: FLOW, shown: all, items: true },
          { mode: ROOMY, shown: all, items: false },
          { mode: TIGHT, shown: all, items: false },
        ]
      : [
          { mode: ROOMY, shown: all, items: true },
          { mode: TIGHT, shown: all, items: true },
          { mode: ROOMY, shown: cur ? [cur] : all, items: true },
          { mode: TIGHT, shown: cur ? [cur] : all, items: true },
        ]
  const fit = tries.find(t => height(t.mode, t.shown, i => t.items && open(i)) <= HEIGHT) ?? tries[tries.length - 1]
  return {
    mode: fit.mode.name,
    small: expand.value === 'all' && fit.mode.name === 'roomy',
    rows: fit.shown.map(s => ({ ...s, items: fit.items && open(s.index) ? s.items : [] })),
  }
})
</script>

<template>
  <ol class="secl" :class="[`secl-${view.mode}`, { 'secl-small': view.small }]" :style="wide ? { '--secl-wide': `${wide}px` } : undefined">
    <li v-for="s in view.rows" :key="s.index" class="secl-row" :class="{ 'secl-dim': current && current !== s.index }">
      <span class="secl-n">{{ s.no }}.</span>
      <span class="secl-title">{{ s.title }}</span>
      <ul v-if="s.items.length" class="secl-items">
        <li v-for="(it, i) in s.items" :key="i">
          {{ it }}
        </li>
      </ul>
    </li>
  </ol>
</template>

<style>
/*
 * 목록은 y 72~676에 놓인다. 위쪽 여백(::before)은 118px이었다가 줄이 많으면 줄어들어,
 * 줄이 적을 때는 첫 줄이 왼쪽 막대와 같은 높이(y 190)에서 시작하고 많을 때는 위로 올라간다.
 */
.secl {
  position: absolute;
  left: 560px;
  right: var(--pad-x);
  top: 72px;
  bottom: var(--body-bottom);
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: 0;
  list-style: none;
  color: #595959;
  font-family: var(--sans);
  word-break: keep-all;
}
.secl::before {
  content: '';
  flex: 0 1 118px;
}
.secl-row {
  flex: none;
  display: grid;
  grid-template-columns: calc(68px + var(--secl-wide, 0px)) 1fr;
  align-items: baseline;
  padding: 17px 0;
  font-size: var(--fs-title);
  line-height: var(--lh-title);
  font-weight: 700;
  transition: opacity 0.3s;
}
.secl-dim {
  opacity: 0.35;
}
.secl-n {
  font-size: calc(var(--fs-title) * 1.15);
  color: var(--accent);
}
.secl-title {
  text-wrap: balance;
}
/* 꼭지: 절 이름 아래에 한 줄씩 */
.secl-items {
  grid-column: 2;
  margin: 8px 0 2px;
  padding: 0 0 0 20px;
  border-left: 3px solid var(--rule);
  list-style: none;
  color: var(--ink);
  font-size: var(--fs-body);
  line-height: var(--lh-body);
  font-weight: 500;
}
.secl-small .secl-items,
.secl-tight .secl-items {
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
}
.secl-tight .secl-row {
  padding: 7px 0;
}
/* 꼭지가 많을 때: 절 이름을 본문 크기로 줄이고 꼭지를 옆으로 이어 적는다. */
.secl-flow .secl-row {
  grid-template-columns: calc(48px + var(--secl-wide, 0px) * 0.6) 1fr;
  padding: 5px 0;
  font-size: var(--fs-body);
  line-height: var(--lh-body);
}
.secl-flow .secl-n {
  font-size: var(--fs-body);
}
.secl-flow .secl-items {
  display: flex;
  flex-wrap: wrap;
  column-gap: 20px;
  margin: 0 0 6px;
  padding: 0;
  border-left: 0;
  font-size: var(--fs-small);
  line-height: calc(var(--lh-small) + 2px);
}
.secl-flow .secl-items > li {
  position: relative;
  padding-left: 14px;
  white-space: nowrap;
}
.secl-flow .secl-items > li::before {
  content: '';
  position: absolute;
  left: 0;
  top: calc((var(--lh-small) + 2px - 6px) / 2);
  width: 6px;
  height: 6px;
  background: var(--faint);
}
</style>
