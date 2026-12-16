<script setup lang="ts">
import CoverPage from './cover-page.vue'

/**
 * 맺음. 마지막 장이며, 이 뒤에 오는 장은 부록이 된다.
 *   layout: closing
 *
 *   # Thank you
 *
 *   다음 시간: Week 05—함수        (없어도 된다)
 */
defineProps<{ id?: string }>()
</script>

<template>
  <CoverPage class="closing">
    <slot />
  </CoverPage>
</template>

<style>
/* 표지와 같은 틀에 맺음말을 크게 적는다. 과목 이름 줄은 빼고, 다음 시간 안내를 제목 아래에 둔다. */
.closing .cover-course {
  display: none;
}
.closing .cover-text {
  top: 236px;
}
.closing .cover-text h1 {
  font-size: calc(var(--fs-title) * 1.8);
}
.closing .cover-text p {
  margin-top: 18px;
  font-size: var(--fs-body);
  line-height: var(--lh-body);
  color: var(--ink);
}
</style>
