<script setup lang="ts">
import { useNav, useSlideContext } from '@slidev/client'
import { computed } from 'vue'
import Lecture from './lecture.vue'

/**
 * 연습문제, 퀴즈, 해설 슬라이드. lecture와 같은 틀에 제목 앞 배지를 더한다.
 *   layout: exercise                  Exercise N (번호는 자동)
 *   layout: exercise, kind: quiz      Quiz
 *   layout: exercise, kind: solution  바로 앞 연습문제의 번호와 '해설'
 */
type Kind = 'exercise' | 'quiz' | 'solution'

const props = withDefaults(defineProps<{
  section?: number
  kind?: Kind
  handout?: unknown
  frontmatter?: Record<string, unknown>
}>(), { kind: 'exercise' })

const { slides } = useNav()
const { $page } = useSlideContext()

// 이 슬라이드까지 나온 연습문제 수. 해설은 바로 앞 연습문제의 번호를 그대로 쓴다.
const no = computed(() => slides.value.filter((s) => {
  const fm = s.meta?.slide?.frontmatter ?? {}
  return s.no <= $page.value && fm.layout === 'exercise' && (fm.kind ?? 'exercise') === 'exercise'
}).length)

const label = computed(() => props.kind === 'quiz' ? 'Quiz' : no.value ? `Exercise ${no.value}` : 'Exercise')
</script>

<template>
  <Lecture :section="section" :handout="handout" class="exr">
    <div class="exr-top" />
    <div class="exr-badges">
      <span class="exr-badge" :class="{ quiz: kind === 'quiz' }">{{ label }}</span>
      <span v-if="kind === 'solution'" class="exr-tag">해설</span>
    </div>
    <slot />
  </Lecture>
</template>

<style>
/*
 * 배지를 제목 줄 왼쪽에 띄우고 제목 글자가 그 오른쪽에서 시작하게 한다.
 * 제목 줄의 자리는 lecture.vue가 정한 변수를 그대로 쓴다: 본문 위 --title-rise, 줄 높이 --lh-title.
 */
.exr-top {
  display: flow-root;
  height: 0;
  margin-top: calc(-1 * var(--title-rise));
}
.exr-badges {
  float: left;
  display: flex;
  align-items: center;
  gap: 8px;
  height: var(--lh-title);
  margin-right: 16px;
}
/* 제목을 흐름 안에 두되, 아래 본문은 lecture와 같은 자리에서 시작한다. */
.exr .lec-body > h1 {
  position: static;
  box-sizing: content-box;
  height: var(--lh-title);
  padding-bottom: calc(var(--title-rise) - var(--lh-title));
}
.exr-badge {
  padding: 0 16px;
  border-radius: var(--r-tag);
  background: var(--accent);
  color: #fff;
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: calc(var(--lh-small) + 2px);
  letter-spacing: 0;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}
.exr-badge.quiz {
  background: #c55a11;
}
.exr-tag {
  box-sizing: border-box;
  padding: 0 10px;
  border: 1.5px solid var(--accent);
  border-radius: var(--r-sm);
  color: var(--accent);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: calc(var(--lh-small) - 1px);
  white-space: nowrap;
}
</style>
