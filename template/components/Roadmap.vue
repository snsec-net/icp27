<script lang="ts">
import { useNav, useSlideContext } from '@slidev/client'
import { computed } from 'vue'
import { sectionList } from '../tools/deck.mjs'

/**
 * 절 목록. 덱 머리말(첫 슬라이드 frontmatter)의 sections와 sectionStart를 읽는다.
 * 절마다 { index, no, title, items }이다. index는 슬라이드의 section 값(1부터), no는 화면에 보이는 번호(sectionStart부터),
 * items는 그 절의 꼭지다. 규칙은 tools/deck.mjs에 있다. 간지와 CONTENTS(components/SectionList.vue)도 이 함수를 쓴다.
 */
export function useSections() {
  const { slides } = useNav()
  return computed(() => {
    const head = slides.value[0]?.meta?.slide?.frontmatter ?? {}
    return sectionList(head)
  })
}

/** 이 슬라이드가 부록인지. 맺음 슬라이드(layout: closing) 뒤에 오는 장이 부록이다. */
export function useAppendix() {
  const { slides } = useNav()
  const { $page } = useSlideContext()
  return computed(() => {
    const closing = slides.value.find(s => s.meta?.slide?.frontmatter?.layout === 'closing')
    return !!closing && $page.value > closing.no
  })
}
</script>

<script setup lang="ts">
/**
 * 슬라이드 위쪽의 절 표시.
 *   <Roadmap :current="2" />    절 목록에서 2번째 절을 진하게
 *   <Roadmap label="부록" />    절 목록 대신 표지 하나 (부록, 공지)
 *   <Roadmap label="" />        아래 줄만 (학습 목표)
 */
defineProps<{ current?: number, label?: string }>()

const sections = useSections()
</script>

<template>
  <nav class="roadmap">
    <span v-if="label" class="roadmap-item on">{{ label }}</span>
    <span
      v-for="s in label === undefined ? sections : []" :key="s.index"
      class="roadmap-item" :class="{ on: current === s.index }"
    >{{ s.no }}. {{ s.title }}</span>
  </nav>
</template>

<style>
/* 제목 위의 작은 절 표시. 절을 모두 적고 지금 절만 진하게 둔다. */
.roadmap {
  position: absolute;
  left: var(--pad-x);
  right: var(--pad-x);
  top: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  gap: 26px;
  font-size: var(--fs-nav);
  line-height: 1;
  color: var(--faint);
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}
.roadmap-item.on {
  color: var(--ink);
  font-weight: 700;
}
</style>
