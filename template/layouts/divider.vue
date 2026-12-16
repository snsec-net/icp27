<script setup lang="ts">
/**
 * 간지. 절이 바뀌는 자리에 넣는다.
 *   layout: divider, section: 2    2번째 절의 간지. 그 절의 꼭지(머리말 sections의 items)를 함께 보인다
 *   layout: divider                절 목록만 (꼭지 없음)
 * 절 이름이 슬라이드 제목이 되므로 본문에는 아무것도 적지 않는다.
 */
defineProps<{ section?: number, id?: string }>()
</script>

<template>
  <div class="divider">
    <div class="divider-bar" />
    <SectionList :current="section" />
  </div>
</template>

<style>
.divider {
  position: absolute;
  inset: 0;
  background: #eeeeee;
  color: var(--ink);
  font-family: var(--sans);
  word-break: keep-all;
}
.divider-bar {
  position: absolute;
  left: 0;
  top: 184px;
  width: 440px;
  height: 14px;
  background: #595959;
}
</style>
