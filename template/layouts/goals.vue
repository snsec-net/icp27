<script setup lang="ts">
import Lecture from './lecture.vue'

/**
 * 학습 목표. 표지 다음에 한 장 넣는다. 목표는 `~한다.`로 적는다.
 *   layout: goals
 *
 *   # 학습 목표
 *
 *   - for 문의 구조를 이해한다.
 */
defineProps<{ id?: string }>()
</script>

<template>
  <Lecture class="goals" label="">
    <slot />
  </Lecture>
</template>

<style>
/* 목표는 몇 줄뿐이므로 줄 사이를 넓게 둔다. */
.goals .lec-body > ul > li + li {
  margin-top: 22px;
}
</style>
