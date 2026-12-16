<script setup lang="ts">
import { useSlideContext } from '@slidev/client'
import { computed, inject, onMounted, onUnmounted, ref } from 'vue'

/**
 * 클릭하기 전까지 내용을 가린다.
 *   <Cover>5, 4, 3, 2, 1</Cover>     글 안의 빈칸. 다음 클릭에 나타난다
 *   <Cover at="3">512</Cover>         3번째 클릭에 나타난다
 *   <Cover block>풀이</Cover>         '답' 상자
 * 가려진 동안에도 내용만큼 자리를 차지해 주변 글이 움직이지 않는다.
 */
const props = withDefaults(defineProps<{
  at?: number | string
  block?: boolean
}>(), { at: '+1' })

const id = `cover-${Math.random().toString(36).slice(2, 9)}`

const { $clicksContext: clicks } = useSlideContext()
// 표(Tbl) 안에서는 표가 행 클릭을 먼저 등록한 뒤에 등록한다.
const defer = inject<((fn: () => void) => void) | null>('tbl-defer', null)

const root = ref<HTMLElement>()
const start = ref(Number.POSITIVE_INFINITY)
const first = ref(false)
const last = ref(false)
const shown = computed(() => clicks.current >= start.value)

function register() {
  const info = clicks.calculateSince(props.at, 1)
  if (info) {
    start.value = info.start
    clicks.register(id, info)
  }
  else {
    start.value = 0
  }
}

/** 빈 글자와 주석을 건너뛰고, 그쪽 옆에 다른 내용이 없는지 본다. */
function alone(step: 'previousSibling' | 'nextSibling') {
  let node = root.value?.[step] ?? null
  while (node && (node.nodeType === Node.COMMENT_NODE || (node.nodeType === Node.TEXT_NODE && !node.textContent?.trim())))
    node = node[step]
  return !node
}

onMounted(() => {
  // 칸이나 줄의 맨 앞, 맨 뒤에 있으면 바탕을 바깥으로 내어 글자를 다른 줄과 맞춘다.
  const parent = root.value?.parentElement
  if (parent && getComputedStyle(parent).display !== 'inline') {
    first.value = alone('previousSibling')
    last.value = alone('nextSibling')
  }

  if (defer)
    defer(register)
  else
    register()
})
onUnmounted(() => clicks.unregister(id))
</script>

<template>
  <div v-if="block" class="cvb" :class="{ on: shown }">
    <span class="cvb-label">A.</span>
    <p class="cvb-body">
      <slot />
    </p>
  </div>
  <span v-else ref="root" class="cv" :class="{ on: shown, first, last }"><span class="cv-line"><span class="cv-in"><slot /></span></span></span>
</template>

<style>
/* 글 안의 빈칸: 밑줄만 보이다가 클릭하면 내용이 나타난다. */
.cv {
  padding: 1px 6px;
  border-radius: var(--r-sm);
  transition: background-color 0.3s;
}
.cv.first {
  margin-left: -6px;
}
.cv.last {
  margin-right: -6px;
}
.cv-line {
  border-bottom: 2px solid var(--muted);
  transition: border-color 0.2s;
}
.cv-in {
  visibility: hidden;
  opacity: 0;
  transition: opacity 0.3s;
}
.cv.on {
  background: var(--chg-bg);
  color: var(--chg);
}
.cv.on .cv-line {
  border-bottom-color: transparent;
}
.cv.on .cv-in {
  visibility: visible;
  opacity: 1;
}

/* 답 상자: 점선 테두리 안이 비어 있다가 클릭하면 내용이 나타나고 테두리가 실선이 된다. */
.cvb {
  display: grid;
  grid-template-columns: max-content 1fr;
  column-gap: 14px;
  align-items: baseline;
  box-sizing: border-box;
  margin-top: 18px;
  padding: 12px 20px;
  border: 1.5px dashed var(--faint);
  border-radius: var(--r-box);
  color: var(--ink);
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  text-align: left;
}
.cvb.on {
  border-style: solid;
  border-color: var(--accent);
}
.cvb-label {
  font-weight: 700;
  color: var(--accent);
}
/* 본문을 p로 두어 글 속 코드 조각이 본문과 같은 모양으로 나온다. */
.cvb-body {
  margin: 0;
  visibility: hidden;
  opacity: 0;
  transition: opacity 0.3s;
}
.cvb.on .cvb-body {
  visibility: visible;
  opacity: 1;
}
.cvb-body p,
.cvb-body ul {
  margin: 0;
}
</style>
