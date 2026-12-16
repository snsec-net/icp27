<script setup lang="ts">
import { computed } from 'vue'

/**
 * 속성으로 받은 글 안의 `{용어|english}`를 <Term>으로 그린다. 부품의 속성에는 태그를 적을 수 없어서 쓴다.
 *   <TermText text="오른쪽 {표현식|expression}을 먼저 계산" />
 * 용어 정리(Glossary)도 이 표기를 찾아 모은다.
 */
const props = defineProps<{ text: string }>()

const parts = computed(() => {
  const out: { t: string, en?: string }[] = []
  let last = 0
  for (const m of props.text.matchAll(/\{([^{}|]+)\|([^{}|]+)\}/g)) {
    if (m.index! > last)
      out.push({ t: props.text.slice(last, m.index) })
    out.push({ t: m[1], en: m[2] })
    last = m.index! + m[0].length
  }
  if (last < props.text.length)
    out.push({ t: props.text.slice(last) })
  return out
})
</script>

<template>
  <template v-for="(p, i) in parts" :key="i">
    <Term v-if="p.en" :en="p.en">{{ p.t }}</Term><template v-else>{{ p.t }}</template>
  </template>
</template>
