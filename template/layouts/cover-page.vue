<script setup lang="ts">
import logo from '../assets/smu_logo.svg'
import { course } from '../composables/course'

/**
 * 표지. 덱의 첫 장이며 머리말(sections, sectionStart 등)을 함께 적는다.
 * 목차, 간지와 같은 회색 바탕과 왼쪽 막대를 쓰고, 아래 흰 띠에 교표와 소속을 둔다.
 * 과목 이름과 소속은 composables/course.ts에서 가져온다. 슬라이드에는 `# 주차 제목`만 적는다.
 * 교표는 assets/smu_logo.pdf를 SVG로 바꾼 것이다 (브라우저는 PDF를 그림으로 그리지 못한다).
 * 맺음 장(closing.vue)도 이 틀을 쓴다.
 * 머리말의 값이 표지 요소의 속성으로 새지 않도록 여기서 받아 둔다.
 */
defineProps<{ sections?: unknown, sectionStart?: unknown, id?: string }>()
</script>

<template>
  <div class="cover">
    <div class="cover-bar" />
    <div class="cover-course">
      <span class="cover-code">{{ course.code }} {{ course.name }}</span>
      <span class="cover-en">{{ course.en }}</span>
    </div>
    <div class="cover-text">
      <slot />
    </div>
    <div class="cover-foot">
      <img class="cover-logo" :src="logo" alt="">
      <div class="cover-who">
        <span>{{ course.school }} {{ course.dept }}</span>
        <span class="cover-name">{{ course.author }}</span>
      </div>
    </div>
  </div>
</template>

<style>
.cover {
  position: absolute;
  inset: 0;
  background: #eeeeee;
  color: var(--ink);
  font-family: var(--sans);
  word-break: keep-all;
}
/* 목차, 간지와 같은 왼쪽 막대 */
.cover-bar {
  position: absolute;
  left: 0;
  top: 184px;
  width: 440px;
  height: 14px;
  background: #595959;
}
.cover-course {
  position: absolute;
  left: 96px;
  right: 72px;
  top: 236px;
  display: flex;
  align-items: baseline;
  gap: 18px;
  white-space: nowrap;
}
.cover-code {
  font-size: var(--fs-body);
  line-height: var(--lh-body);
  font-weight: 700;
  color: var(--accent);
}
.cover-en {
  font-size: var(--fs-small);
  line-height: var(--lh-small);
  font-weight: 500;
  color: var(--muted);
}
.cover-text {
  position: absolute;
  left: 96px;
  right: 72px;
  top: 292px;
}
/* 주차 제목은 슬라이드 제목보다 크게 */
.cover-text h1 {
  margin: 0;
  font-size: calc(var(--fs-title) * 1.5);
  line-height: 1.25;
  font-weight: 600;
  letter-spacing: -0.02em;
}
.cover-text p {
  margin: 14px 0 0;
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  font-weight: 500;
  color: var(--muted);
}
/* 아래 흰 띠: 교표와 소속 */
.cover-foot {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 164px;
  box-sizing: border-box;
  padding: 0 72px 0 96px;
  display: flex;
  align-items: center;
  gap: 28px;
  background: var(--paper);
}
.cover-logo {
  width: 104px;
  height: 104px;
}
.cover-who {
  display: flex;
  flex-direction: column;
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  font-weight: 500;
  color: var(--muted);
  white-space: nowrap;
}
.cover-name {
  font-size: var(--fs-body);
  line-height: var(--lh-body);
  font-weight: 700;
  color: var(--ink);
}
</style>
