<script setup lang="ts">
import { computed } from 'vue'
import { useSteps } from '../composables/useSteps'

/**
 * 화면 캡쳐 틀. 그림 위에 번호 붙인 빨간 상자를 얹고, 오른쪽에 번호별 설명을 둔다.
 *   <Shot src="/demo-shot.png" :width="720" browser url="localhost:3030/16"
 *         :marks="[{ x: 10, y: 20, w: 30, h: 8, label: '설명' }]" />
 * marks의 x, y, w, h는 그림 크기에 대한 백분율이다.
 * 상태 0은 그림만, 상태 k는 k번째 표시만 남기고 나머지를 어둡게, 마지막 상태는 모든 표시를 보인다.
 * step을 false로 주면 처음부터 마지막 상태이다.
 */
interface Mark { x: number, y: number, w: number, h: number, label: string }

const props = withDefaults(defineProps<{
  src: string
  /** 그림 너비(px) */
  width?: number | string
  marks?: Mark[]
  step?: boolean
  /** 브라우저 창 모양의 틀 */
  browser?: boolean
  url?: string
}>(), { width: 640, marks: () => [], step: true })

// public 폴더의 그림은 배포 경로를 앞에 붙인다.
const source = computed(() => props.src.startsWith('/') ? `${import.meta.env.BASE_URL.replace(/\/$/, '')}${props.src}` : props.src)

const n = computed(() => props.marks.length)
const state = useSteps(() => props.step && n.value ? n.value + 2 : 1)
const last = computed(() => !props.step || state.value > n.value)
/** 지금 하나만 가리키는 표시의 번호(0부터). 없으면 -1 */
const focus = computed(() => props.step && state.value >= 1 && state.value <= n.value ? state.value - 1 : -1)
const visible = (k: number) => last.value || focus.value === k
const listed = (k: number) => last.value || k <= focus.value

// 가림막의 구멍은 한 요소가 표시에서 표시로 옮겨 간다. 가림막이 없을 때는 가장 가까운 표시 자리에서 기다린다.
const spot = computed(() => props.marks[Math.min(Math.max(state.value - 1, 0), n.value - 1)])
const rect = (m: Mark) => ({ left: `${m.x}%`, top: `${m.y}%`, width: `${m.w}%`, height: `${m.h}%` })
</script>

<template>
  <div class="sh">
    <div class="sh-frame" :class="{ 'sh-browser': browser }" :style="{ width: `${width}px` }">
      <div v-if="browser" class="sh-bar">
        <span class="sh-dots"><i /><i /><i /></span>
        <span class="sh-url">{{ url }}</span>
      </div>
      <div class="sh-pic">
        <img class="sh-img" :src="source" alt="">
        <div v-if="spot" class="sh-veil" :class="{ 'sh-on': focus >= 0 }">
          <div class="sh-hole" :style="rect(spot)" />
        </div>
        <div
          v-for="(m, k) in marks" :key="k" class="sh-mark" :class="{ 'sh-on': visible(k) }" :style="rect(m)"
        >
          <span class="sh-no">{{ k + 1 }}</span>
        </div>
      </div>
    </div>
    <ol v-if="n" class="sh-legend">
      <li
        v-for="(m, k) in marks" :key="k" class="sh-item"
        :class="{ 'sh-off': !listed(k), 'sh-now': focus === k, 'sh-past': focus > k }"
      >
        <span class="sh-no">{{ k + 1 }}</span>
        <span class="sh-label">{{ m.label }}</span>
      </li>
    </ol>
  </div>
</template>

<style>
.sh {
  font-family: var(--sans);
  font-weight: 500;
  display: flex;
  align-items: flex-start;
  gap: 32px;
}
/* 틀이 테두리와 둥근 모서리를 갖고, 그림은 그 안에서 비율대로 놓인다. */
.sh-frame {
  flex: none;
  box-sizing: content-box;
  border: 1px solid var(--rule);
  border-radius: var(--r-box);
  background: var(--paper);
}
.sh-bar {
  display: flex;
  align-items: center;
  gap: 16px;
  height: 44px;
  padding: 0 12px 0 14px;
  background: var(--code-bg);
  border-bottom: 1px solid var(--rule);
  border-radius: var(--r-box) var(--r-box) 0 0;
}
.sh-dots {
  flex: none;
  display: flex;
  gap: 7px;
}
.sh-dots i {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  background: var(--rule);
}
.sh-url {
  flex: 1;
  min-width: 0;
  box-sizing: border-box;
  height: 30px;
  padding: 0 16px;
  border: 1px solid var(--rule);
  border-radius: var(--r-tag);
  background: var(--paper);
  color: var(--muted);
  font-family: var(--mono);
  font-size: var(--fs-small);
  font-weight: 500;
  line-height: 28px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.sh-pic {
  position: relative;
}
.sh-img {
  display: block;
  width: 100%;
  height: auto;
  border-radius: var(--r-box);
}
.sh-browser .sh-img {
  border-radius: 0 0 var(--r-box) var(--r-box);
}
/* 가림막: 구멍 요소의 큰 그림자가 그림을 덮고, 그림 밖으로 나간 그림자는 잘린다. */
.sh-veil {
  position: absolute;
  inset: 0;
  overflow: hidden;
  border-radius: var(--r-box);
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.3s;
}
.sh-browser .sh-veil {
  border-radius: 0 0 var(--r-box) var(--r-box);
}
.sh-veil.sh-on {
  opacity: 1;
}
.sh-hole {
  position: absolute;
  border-radius: var(--r-sm);
  box-shadow: 0 0 0 3000px color-mix(in srgb, var(--out-bg) 45%, transparent);
  transition:
    left 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    top 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    width 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    height 0.4s cubic-bezier(0.3, 0.7, 0.2, 1);
}
.sh-mark {
  position: absolute;
  box-sizing: border-box;
  border: 3px solid var(--red);
  border-radius: var(--r-sm);
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.3s;
}
.sh-mark.sh-on {
  opacity: 1;
}
/* 번호: 강조색 동그라미에 흰 숫자 */
.sh-no {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--accent);
  color: var(--paper);
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
/* 상자의 왼쪽 위 모서리 바깥에 붙인다. 상자 안쪽과 바로 옆의 내용을 가리지 않는다. */
.sh-mark > .sh-no {
  position: absolute;
  left: -25px;
  top: -25px;
  box-shadow: 0 0 0 2px var(--paper);
}
.sh-legend {
  flex: 1;
  min-width: 0;
  margin: 0;
  padding: 0;
  list-style: none;
}
.sh-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin: 0 0 8px;
  padding: 8px 14px 8px 10px;
  border-left: 4px solid transparent;
  border-radius: 0;
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  color: var(--ink);
  transition: opacity 0.3s, background-color 0.3s, border-color 0.3s;
}
.sh-item > .sh-no {
  margin-top: 3px;
}
/* 지금 가리키는 항목 */
.sh-item.sh-now {
  background: var(--band);
  border-left-color: var(--band-bar);
}
.sh-item.sh-past {
  opacity: 0.45;
}
/* 아직 나오지 않은 항목. 자리는 처음부터 차지한다. */
.sh-item.sh-off {
  opacity: 0;
  visibility: hidden;
  transition: none;
}
</style>
