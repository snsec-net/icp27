<script setup lang="ts">
import Lecture from './lecture.vue'

/**
 * 공지. 과제, 시험, 휴강 안내에 쓴다. 절 표시 자리에 '공지'가 나오고 꼭지 대조에서 빠진다.
 *   layout: notice
 *
 *   # 과제 2 안내
 *
 *   - 본문은 높임말로 적습니다.
 *   - 마감은 ~3/28 23:59처럼 적습니다.
 *
 *   - [ ] 준비물과 점검 항목은 □ 목록으로 적는다 (`- [ ]`)
 */
defineProps<{ id?: string }>()
</script>

<template>
  <Lecture class="ntc" label="공지">
    <slot />
  </Lecture>
</template>

<style>
/* 안내 글 다음에 오는 문단(점검 목록을 여는 한 줄)은 위를 띄우고, 바로 아래 목록과는 붙인다. */
.ntc .lec-body > p {
  margin: 30px 0 8px;
}
</style>
