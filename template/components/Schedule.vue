<script setup lang="ts">
import { computed } from 'vue'

/**
 * 주차별 일정표. 두 단으로 나누어 적는다.
 *   <Schedule :weeks="[{ n: 1, topic: 'OT' }, { n: 8, topic: '중간고사', note: '시험' }]" :current="4" />
 * current보다 앞선 주는 흐리게, current 주는 띠로 강조한다. split 주차까지가 왼쪽 단이다.
 */
interface Week { n: number, topic: string, note?: string }

const props = withDefaults(defineProps<{
  weeks: Week[]
  current?: number
  split?: number
}>(), { split: 8 })

const columns = computed(() => [
  props.weeks.filter(w => w.n <= props.split),
  props.weeks.filter(w => w.n > props.split),
].filter(c => c.length))
</script>

<template>
  <div class="sc">
    <div v-for="(col, i) in columns" :key="i" class="sc-col">
      <div
        v-for="w in col" :key="w.n" class="sc-row"
        :class="{ 'sc-now': current === w.n, 'sc-past': current != null && w.n < current }"
      >
        <span class="sc-week">{{ w.n }}주</span>
        <span class="sc-topic">{{ w.topic }}</span>
        <span v-if="w.note" class="sc-note">{{ w.note }}</span>
      </div>
    </div>
  </div>
</template>

<style>
.sc {
  font-family: var(--sans);
  font-weight: 500;
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(0, 1fr);
  column-gap: 48px;
  align-items: start;
}
.sc-col {
  border-top: 2px solid var(--ink);
}
/* 15주를 두 단에 넣으면 왼쪽 단이 8줄이다. 본문 높이 520px 안에 들어가는 줄 높이를 쓴다. */
.sc-row {
  display: flex;
  align-items: center;
  gap: 16px;
  box-sizing: border-box;
  height: 58px;
  padding: 0 16px 0 12px;
  border-bottom: 1px solid var(--rule);
  border-left: 4px solid transparent;
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  color: var(--ink);
}
.sc-week {
  flex: none;
  box-sizing: border-box;
  width: 64px;
  border-radius: var(--r-sm);
  background: var(--accent-soft);
  color: var(--accent);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: 32px;
  text-align: center;
  font-variant-numeric: tabular-nums;
}
.sc-topic {
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.sc-note {
  flex: none;
  padding: 0 12px;
  border-radius: var(--r-tag);
  background: var(--accent);
  color: var(--paper);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: 30px;
}
/* 이번 주 */
.sc-row.sc-now {
  background: var(--band);
  border-left-color: var(--band-bar);
}
.sc-row.sc-now .sc-topic {
  font-weight: 700;
}
.sc-row.sc-now .sc-week {
  background: var(--accent);
  color: var(--paper);
}
/* 지난 주 */
.sc-row.sc-past > * {
  opacity: 0.55;
}
</style>
