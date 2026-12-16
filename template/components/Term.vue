<script setup lang="ts">
/**
 * 용어 옆에 작은 영어를 붙인다. <Term en="loop">루프</Term>
 * 제목, 본문, 표 어디에 두어도 영어는 같은 굵기와 색으로 나온다.
 */
defineProps<{ en: string }>()
</script>

<template>
  <span class="term"><slot /><span class="term-up"><span class="term-en">{{ en }}</span></span></span>
</template>

<style>
/* 용어와 영어가 줄 끝에서 떨어지지 않는다. */
.term {
  white-space: nowrap;
}
/* 올리는 높이는 용어의 글자 크기를 따른다. 줄 높이에는 영향이 없다. */
.term-up {
  position: relative;
  top: -0.38em;
  margin: 0 0.07em 0 0.02em;
  line-height: 1;
}
/* 영어는 용어의 절반을 조금 넘는 크기로 적되, 표지 글 크기(16px) 아래로는 내리지 않는다. */
.term-en {
  font-family: var(--sans);
  font-size: max(0.56em, var(--fs-label));
  font-weight: 500;
  font-style: normal;
  line-height: 1;
  letter-spacing: 0;
  color: #0e7490;
}
</style>
