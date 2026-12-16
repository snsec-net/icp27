<script setup lang="ts">
import type { HlItem } from '../composables/hl'
import { useSlideContext } from '@slidev/client'
import { computed, inject, onMounted, onUnmounted, ref } from 'vue'
import { hlGroupKey } from '../composables/hl'

/**
 * 빨간 상자 하이라이트. 정한 클릭 동안만 나타났다가 사라진다.
 *   <Hl at="2">내용</Hl>            2번째 클릭 동안
 *   <Hl at="[2,4]">내용</Hl>        2번째부터 4번째 직전까지
 *   <Hl at="3" target=".vp-frame"/> 다른 부품 안의 요소를 선택자로 가리킴 (HlGroup 안에서)
 * HlGroup 안에 두면 하이라이트가 켜진 동안 나머지가 흐려진다.
 */
const props = withDefaults(defineProps<{
  at: number | string | [number, number]
  target?: string
  block?: boolean
  pad?: number
}>(), { pad: 5 })

let uid = 0
const id = `hl-${uid++}-${Math.random().toString(36).slice(2, 7)}`

const { $clicksContext: clicks } = useSlideContext()
const group = inject(hlGroupKey, null)
const root = ref<HTMLElement>()

const range = computed<[number, number]>(() => {
  const v = typeof props.at === 'string' ? JSON.parse(props.at) : props.at
  return Array.isArray(v) ? [Number(v[0]), Number(v[1])] : [Number(v), Number(v) + 1]
})
const on = computed(() => clicks.current >= range.value[0] && clicks.current < range.value[1])

const item: HlItem = {
  el: () => props.target ? (group?.root()?.querySelector<HTMLElement>(props.target) ?? null) : (root.value ?? null),
  on,
  pad: props.pad,
}

onMounted(() => {
  // 사라지는 클릭까지 이 슬라이드의 단계에 넣는다.
  clicks.register(id, { max: range.value[1], delta: 0 })
  group?.add(item)
})
onUnmounted(() => {
  clicks.unregister(id)
  group?.remove(item)
})
</script>

<template>
  <component :is="block ? 'div' : 'span'" v-if="!target" ref="root" class="hl" :class="{ on, solo: !group }">
    <slot />
  </component>
</template>

<style>
/* 묶음 밖에서 혼자 쓰면 자기 테두리로 그린다. */
.hl.solo {
  border-radius: var(--r-sm);
  outline: 3px solid transparent;
  outline-offset: 4px;
  transition: outline-color 0.25s;
}
.hl.solo.on {
  outline-color: var(--red);
}
</style>
