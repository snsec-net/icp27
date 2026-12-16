<script setup lang="ts">
/**
 * CONTENTS. 표지와 학습 목표 다음에 한 장 넣는다. 머리말 sections에서 절과 꼭지를 읽어 그린다.
 *   layout: contents
 * 본문에 `# 목차`처럼 제목을 적으면 CONTENTS 대신 그 글자가 나온다.
 * 바탕과 왼쪽 막대는 간지(divider.vue)와 같은 모양이다.
 */
defineProps<{ id?: string }>()
</script>

<template>
  <div class="ctn">
    <div class="ctn-label">
      <slot>
        <h1>CONTENTS</h1>
      </slot>
    </div>
    <div class="ctn-bar" />
    <SectionList expand="all" />
  </div>
</template>

<style>
.ctn {
  position: absolute;
  inset: 0;
  background: #eeeeee;
  color: var(--ink);
  font-family: var(--sans);
  word-break: keep-all;
}
.ctn-bar {
  position: absolute;
  left: 0;
  top: 184px;
  width: 440px;
  height: 14px;
  background: #595959;
}
/* 왼쪽 막대 위에 얹는 글자. 막대의 오른쪽 끝에 맞춘다. */
.ctn-label {
  position: absolute;
  left: 0;
  top: 100px;
  width: 424px;
  text-align: right;
  color: #595959;
}
.ctn-label h1 {
  margin: 0;
  font-size: calc(var(--fs-title) * 1.4);
  line-height: 72px;
  font-weight: 700;
  letter-spacing: 0.02em;
}
</style>
