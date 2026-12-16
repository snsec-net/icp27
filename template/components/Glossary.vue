<script setup lang="ts">
import { useNav } from '@slidev/client'
import { computed } from 'vue'

/**
 * 용어 정리. 덱에서 영어를 병기한 용어를 모두 모아 처음 나온 쪽과 함께 적는다.
 *   <Glossary />                       부록 장에 한 번 둔다. 용어가 10개를 넘으면 두 단으로 나눈다.
 *   <Glossary :from="1" :to="24" />    용어가 많아 한 장에 다 들지 않을 때 장마다 범위를 준다 (한 장에 24개까지)
 * 모으는 표기는 둘이다: 본문의 `<Term en="variable">변수</Term>`과 부품 속성 안의 `{변수|variable}`.
 * 같은 용어에 영어를 두 번 붙였으면 처음 나온 쪽만 적는다.
 */
const props = defineProps<{ from?: number, to?: number }>()

const { slides } = useNav()

const terms = computed(() => {
  const seen = new Map<string, { ko: string, en: string, page: number }>()
  for (const s of slides.value) {
    const text: string = s.meta?.slide?.content ?? ''
    const found: { at: number, ko: string, en: string }[] = []
    for (const m of text.matchAll(/<Term\s+en="([^"]+)"\s*>([^<]+)<\/Term>/g))
      found.push({ at: m.index!, en: m[1], ko: m[2].trim() })
    for (const m of text.matchAll(/\{([^{}|\n]+)\|([^{}|\n]+)\}/g))
      found.push({ at: m.index!, ko: m[1].trim(), en: m[2].trim() })
    for (const f of found.sort((a, b) => a.at - b.at)) {
      if (!seen.has(f.ko))
        seen.set(f.ko, { ko: f.ko, en: f.en, page: s.no })
    }
  }
  return [...seen.values()]
})

const shown = computed(() => terms.value.slice((props.from ?? 1) - 1, props.to ?? terms.value.length))
const groups = computed(() => {
  const cols = shown.value.length > 10 ? 2 : 1
  const per = Math.ceil(shown.value.length / cols)
  return Array.from({ length: cols }, (_, i) => shown.value.slice(i * per, (i + 1) * per)).filter(g => g.length)
})
</script>

<template>
  <div class="gl">
    <table v-for="(g, i) in groups" :key="i" class="gl-col">
      <thead>
        <tr><th>용어</th><th>영어</th><th class="gl-page">쪽</th></tr>
      </thead>
      <tbody>
        <tr v-for="t in g" :key="t.ko">
          <td>{{ t.ko }}</td><td class="gl-en">{{ t.en }}</td><td class="gl-page">{{ t.page }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style>
.gl {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: 48px;
  align-items: start;
}
.gl-col {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  border-top: 2px solid var(--ink);
  border-bottom: 2px solid var(--ink);
  font-family: var(--sans);
  color: var(--ink);
}
.gl-col th,
.gl-col td {
  box-sizing: border-box;
  padding: 5px 16px 4px;
  text-align: left;
  white-space: nowrap;
}
.gl-col th {
  border-bottom: 1px solid var(--ink);
  background: var(--th-bg);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: var(--lh-small);
}
.gl-col td {
  font-size: var(--fs-small);
  font-weight: 500;
  line-height: var(--lh-small);
}
.gl-col tbody > tr + tr > td {
  border-top: 1px solid var(--rule);
}
.gl-en {
  color: var(--muted);
}
.gl-col .gl-page {
  width: 1%;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
</style>
