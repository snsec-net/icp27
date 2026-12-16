<script setup lang="ts">
import { computed } from 'vue'

/**
 * 본문 사이에 두는 알림 상자. <Note kind="주의">내용</Note>
 * kind에 적은 글자가 그대로 머리말이 된다.
 */
type Kind = 'NOTE' | '주의' | 'Tip' | '참고' | '잠깐'

const props = withDefaults(defineProps<{
  kind?: Kind
  /** 상자 너비(px). 없으면 본문 너비 */
  width?: number | string
}>(), { kind: 'NOTE' })

const tone = computed(() => props.kind === '주의' ? 'warn' : props.kind === '잠깐' ? 'hold' : 'info')
</script>

<template>
  <div class="note" :class="`note-${tone}`" :style="width ? { width: `${width}px` } : undefined">
    <span class="note-kind">{{ kind }}</span>
    <p class="note-body">
      <slot />
    </p>
  </div>
</template>

<style>
/* 상자 없이 색이 든 머리말과 글 한 줄로 적는다. */
.note {
  --note-tone: var(--accent);
  display: grid;
  grid-template-columns: max-content 1fr;
  column-gap: 14px;
  align-items: baseline;
  box-sizing: border-box;
  margin-top: 16px;
  color: var(--ink);
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  text-align: left;
}
.note + .note {
  margin-top: 6px;
}
.note-warn {
  --note-tone: #c00000;
}
.note-hold {
  --note-tone: #c55a11;
}
.note-kind {
  font-weight: 700;
  color: var(--note-tone);
}
/* 본문을 p로 두어 글 속 코드 조각이 본문과 같은 모양으로 나온다. */
.note-body {
  min-width: 0;
  margin: 0;
}
.note-body p,
.note-body ul {
  margin: 0;
}
</style>
