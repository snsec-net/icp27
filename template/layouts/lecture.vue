<script setup lang="ts">
import { useNav } from '@slidev/client'
import { computed } from 'vue'
import { useAppendix } from '../components/Roadmap.vue'
import { course } from '../composables/course'

/**
 * 본문 슬라이드의 틀: 위쪽 절 표시, 제목과 그 아래의 가는 줄, 본문, 과목 이름과 쪽 번호.
 *   section: 2          위쪽 절 표시에서 진하게 할 절 (머리말 sections의 순서)
 *   id: range-table     다른 장에서 <PageRef to="range-table" />로 이 장의 쪽 번호를 적을 때 쓰는 이름
 * 맺음 슬라이드(layout: closing) 뒤에 오는 장은 부록이다. 절 표시 자리에 '부록'만 보인다.
 * label은 이 틀을 감싸는 레이아웃(notice, goals)이 절 표시 자리에 넣는 글자다.
 * sections와 sectionStart는 덱이 표지 없이 본문 슬라이드로 시작할 때 머리말의 값이 요소의 속성으로 새지 않도록 받아 둔다.
 */
const props = defineProps<{ section?: number, handout?: unknown, id?: string, label?: string, sections?: unknown, sectionStart?: unknown }>()
const { isPrintMode } = useNav()
const appendix = useAppendix()
const label = computed(() => props.label ?? (appendix.value ? '부록' : undefined))
</script>

<template>
  <div class="lec" :class="{ 'is-print': isPrintMode }">
    <Roadmap :current="label === undefined ? section : undefined" :label="label" />
    <div class="lec-rule" />
    <div class="lec-body">
      <slot />
    </div>
    <div class="lec-foot">
      <span>{{ course.code }} {{ course.name }}</span>
      <SlideCurrentNo />
    </div>
  </div>
</template>

<style>
/* 자리와 글자 크기는 styles/index.css의 변수를 쓴다. exercise.vue도 같은 변수로 제목 자리를 잡는다. */
.lec {
  /* 본문 위쪽에서 제목 줄 위쪽까지의 거리 */
  --title-rise: calc(var(--body-top) - var(--title-top));
  position: absolute;
  inset: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: var(--sans);
  font-weight: 500;
  font-size: var(--fs-body);
  line-height: var(--lh-body);
  word-break: keep-all;
}
.lec-body {
  position: absolute;
  left: var(--pad-x);
  right: var(--pad-x);
  top: var(--body-top);
  bottom: var(--body-bottom);
}
.lec-body > h1 {
  position: absolute;
  left: 0;
  top: calc(-1 * var(--title-rise));
  margin: 0;
  font-size: var(--fs-title);
  line-height: var(--lh-title);
  font-weight: 600;
  letter-spacing: -0.01em;
}
/* 제목 아래의 가는 줄. 본문 너비만큼 긋는다. */
.lec-rule {
  position: absolute;
  left: var(--pad-x);
  right: var(--pad-x);
  top: calc(var(--title-top) + var(--lh-title) + 5px);
  border-top: 1.5px solid var(--title-rule);
}
.lec-body > ul {
  list-style: none;
  margin: 0;
  padding: 0;
}
.lec-body > ul > li {
  position: relative;
  padding-left: 28px;
  text-wrap: pretty;
}
.lec-body > ul > li::before {
  content: '';
  position: absolute;
  left: 2px;
  top: calc((var(--lh-body) - 11px) / 2);
  width: 11px;
  height: 11px;
  background: var(--ink);
}
/* 둘째 수준: 속이 빈 네모 */
.lec-body > ul > li > ul,
.col-l > ul > li > ul {
  list-style: none;
  margin: 0;
  padding: 0;
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
}
.lec-body > ul > li > ul > li,
.col-l > ul > li > ul > li {
  position: relative;
  padding-left: 24px;
}
.lec-body > ul > li > ul > li::before,
.col-l > ul > li > ul > li::before {
  content: '';
  position: absolute;
  left: 2px;
  top: calc((var(--lh-sub) - 10px) / 2);
  box-sizing: border-box;
  width: 10px;
  height: 10px;
  border: 1.5px solid var(--ink);
}
.lec-foot {
  position: absolute;
  right: var(--pad-x);
  bottom: 18px;
  display: flex;
  gap: 14px;
  font-size: var(--fs-foot);
  line-height: 1;
  color: var(--faint);
  font-variant-numeric: tabular-nums;
}
</style>
