<script setup lang="ts">
import { useNav } from '@slidev/client'
import { computed } from 'vue'

/**
 * 다른 슬라이드의 쪽 번호. 쪽 번호를 손으로 적지 않기 위해 쓴다.
 *   가리킬 슬라이드의 머리말:  id: range-table
 *   본문:                     <PageRef to="range-table" />쪽
 * 그런 id가 없으면 ?가 나온다 (tools/check-titles.mjs가 찾아 준다).
 */
const props = defineProps<{ to: string }>()

const { slides } = useNav()
const no = computed(() => slides.value.find(s => s.meta?.slide?.frontmatter?.id === props.to)?.no)
</script>

<template>
  <span class="pgref" :class="{ 'pgref-none': !no }">{{ no ?? '?' }}</span>
</template>

<style>
.pgref {
  font-variant-numeric: tabular-nums;
}
.pgref-none {
  color: var(--red);
  font-weight: 700;
}
</style>
