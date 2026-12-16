<script setup lang="ts">
import type { HlItem } from '../composables/hl'
import { computed, onMounted, provide, reactive, ref, shallowReactive, watch } from 'vue'
import { hlGroupKey } from '../composables/hl'
import { offsetWithin } from '../composables/offsetWithin'

/**
 * 하이라이트 묶음. 안에 있는 Hl이 켜지면 그 자리만 남기고 나머지를 가린다.
 *   tone="light" 흐리게 (기본), tone="dark" 어둡게
 *   fill 슬라이드 본문 전체를 덮을 때
 * 가림막은 내용 위에 얹는 층이라, 안의 내용이 글이든 표든 다른 부품이든 상관없다.
 */
withDefaults(defineProps<{ tone?: 'light' | 'dark', fill?: boolean }>(), { tone: 'light' })

const root = ref<HTMLElement>()
const items = shallowReactive<HlItem[]>([])
const rects = reactive<{ x: number, y: number, w: number, h: number, on: boolean }[]>([])
const size = reactive({ w: 0, h: 0 })

function measure() {
  const el = root.value
  if (!el)
    return
  size.w = el.offsetWidth
  size.h = el.offsetHeight
  rects.length = items.length
  items.forEach((it, k) => {
    const r = rects[k] ?? (rects[k] = { x: 0, y: 0, w: 0, h: 0, on: false })
    const target = it.el()
    const on = it.on.value && !!target
    if (target && (on || !r.w)) {
      const p = offsetWithin(target, el)
      r.x = p.x - it.pad
      r.y = p.y - it.pad
      r.w = target.offsetWidth + it.pad * 2
      r.h = target.offsetHeight + it.pad * 2
    }
    r.on = on
  })
}

provide(hlGroupKey, {
  add: (item) => {
    items.push(item)
  },
  remove: (item) => {
    const i = items.indexOf(item)
    if (i >= 0)
      items.splice(i, 1)
  },
  root: () => root.value ?? null,
})

onMounted(() => {
  measure()
  document.fonts?.ready.then(measure)
})
watch(() => items.map(i => i.on.value), measure, { flush: 'post' })

const anyOn = computed(() => rects.some(r => r.on))

// 가림막에 뚫는 구멍. 하이라이트마다 자리를 하나씩 두고, 꺼진 것은 제자리에서 크기 0으로 줄인다.
// 명령 개수가 늘 같아서 브라우저가 구멍이 열리고 닫히는 모양을 이어 그린다.
const clip = computed(() => {
  let d = `M0 0H${size.w}V${size.h}H0Z`
  for (const r of rects) {
    const w = r.on ? r.w : 0
    const h = r.on ? r.h : 0
    const x = r.x + (r.w - w) / 2
    const y = r.y + (r.h - h) / 2
    const k = Math.min(8, w / 2, h / 2)
    d += `M${x + k} ${y}h${w - 2 * k}a${k} ${k} 0 0 1 ${k} ${k}v${h - 2 * k}a${k} ${k} 0 0 1 ${-k} ${k}h${-(w - 2 * k)}a${k} ${k} 0 0 1 ${-k} ${-k}v${-(h - 2 * k)}a${k} ${k} 0 0 1 ${k} ${-k}Z`
  }
  return `path(evenodd, "${d}")`
})
</script>

<template>
  <div ref="root" class="hlg" :class="{ fill }">
    <slot />
    <div class="hlg-veil" :class="[tone, { on: anyOn }]" :style="{ clipPath: clip }" />
    <div
      v-for="(r, i) in rects" :key="i" class="hlg-box" :class="{ on: r.on }"
      :style="{ left: `${r.x}px`, top: `${r.y}px`, width: `${r.w}px`, height: `${r.h}px` }"
    />
  </div>
</template>

<style>
.hlg {
  position: relative;
}
.hlg.fill {
  position: absolute;
  inset: 0;
}
.hlg-veil {
  position: absolute;
  inset: 0;
  z-index: 5;
  border-radius: var(--r-box);
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.3s, clip-path 0.35s cubic-bezier(0.3, 0.7, 0.2, 1);
}
.hlg-veil.light {
  background: rgba(255, 255, 255, 0.74);
}
.hlg-veil.dark {
  background: rgba(15, 23, 42, 0.5);
}
.hlg-veil.on {
  opacity: 1;
}
.hlg-box {
  position: absolute;
  z-index: 6;
  border: 3px solid var(--red);
  border-radius: var(--r-box);
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.25s;
}
.hlg-box.on {
  opacity: 1;
}
</style>
