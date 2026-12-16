<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { deckData } from '../composables/deckData'
import { LADDER_LH } from '../composables/metrics'
import { offsetWithin } from '../composables/offsetWithin'
import { useSteps } from '../composables/useSteps'

const props = defineProps<{
  /** data/<name>.json (tools/expr_steps.py의 결과) */
  name: string
  caption?: string
}>()

interface Line { text: string, span: [number, number] | null, from?: [number, number] }

const lines: Line[] = deckData(`${props.name}.json`).steps
const R = lines.length - 1 // 계산 횟수
// 줄 간격. 맨 바깥 요소의 --el-lh로 내보내 아래 스타일과 함께 쓴다.
const LH = LADDER_LH

// 상태: 0 처음 식 / 2i+1 i번째 줄의 계산할 부분에 상자 / 2i+2 계산 결과 줄 추가 / 마지막 전체 정리
const state = useSteps(() => 2 * R + 2)
const isFinal = computed(() => state.value === 2 * R + 1)
const phase = computed(() => (state.value === 0 || isFinal.value) ? -1 : (state.value - 1) % 2)
const boxed = computed(() => phase.value < 0 ? -1 : Math.floor((state.value - 1) / 2))
const shown = computed(() => isFinal.value ? R + 1 : state.value === 0 ? 1 : boxed.value + 1 + phase.value)

const rows = lines.map((line) => {
  const cuts = new Set<number>([...(line.span ?? []), ...(line.from ?? [])])
  const segs: { t: string, c: string, a: number, b: number }[] = []
  let col = 0
  for (const m of line.text.matchAll(/\d+(?:\.\d+)?|\*\*|\/\/|\s+|./g)) {
    const t = m[0]
    const c = /^\d/.test(t) ? 'num' : 'op'
    let start = 0
    for (let i = 1; i <= t.length; i++) {
      if (i === t.length || cuts.has(col + i)) {
        segs.push({ t: t.slice(start, i), c, a: col + start, b: col + i })
        start = i
      }
    }
    col += t.length
  }
  return segs
})

function isValue(i: number, a: number, b: number) {
  const f = lines[i].from
  return !!f && a >= f[0] && b <= f[1]
}

const body = ref<HTMLElement>()
const box = reactive({ x: 0, y: 0, w: 0, h: 0, on: false, jump: true })

function measure() {
  const el = body.value
  const span = boxed.value >= 0 ? lines[boxed.value].span : null
  const segs = el && span
    ? [...el.querySelectorAll<HTMLElement>(`[data-l="${boxed.value}"]`)]
        .filter(s => Number(s.dataset.a) >= span[0] && Number(s.dataset.b) <= span[1])
    : []
  if (!segs.length) {
    box.on = false
    return
  }
  const first = segs[0]
  const last = segs[segs.length - 1]
  const a = offsetWithin(first, el!)
  const b = offsetWithin(last, el!)
  box.jump = !box.on
  box.x = a.x
  box.y = a.y
  box.w = b.x + last.offsetWidth - a.x
  box.h = first.offsetHeight
  box.on = true
  requestAnimationFrame(() => (box.jump = false))
}

onMounted(() => {
  measure()
  document.fonts?.ready.then(measure)
})
watch(state, measure, { flush: 'post' })
</script>

<template>
  <div class="el" :style="{ '--el-lh': `${LH}px` }">
    <div ref="body" class="el-lines" :style="{ height: `${(R + 1) * LH}px` }">
      <TransitionGroup name="el-line">
        <div
          v-for="(segs, i) in rows.slice(0, shown)" :key="i" class="el-line"
          :class="{ dimmed: !isFinal && boxed >= 0 && i < boxed }"
        ><span v-for="(s, k) in segs" :key="k" :class="[`el-${s.c}`, { val: isValue(i, s.a, s.b), fresh: isValue(i, s.a, s.b) && phase === 1 && i === shown - 1 }]" :data-l="i" :data-a="s.a" :data-b="s.b">{{ s.t }}</span></div>
      </TransitionGroup>
      <div
        class="el-box" :class="{ on: box.on, jump: box.jump }"
        :style="{ left: `${box.x - 5}px`, top: `${box.y - 3}px`, width: `${box.w + 10}px`, height: `${box.h + 6}px` }"
      />
    </div>
    <div v-if="caption" class="figcap">
      {{ caption }}
    </div>
  </div>
</template>

<style>
.el {
  display: inline-block;
  margin: 22px 0 0 72px;
}
/* 식을 한 줄씩 크게 보인다. 글자는 코드보다 크게, 줄 간격은 --el-lh(composables/metrics.ts) */
.el-lines {
  position: relative;
  font-family: var(--mono);
  font-size: calc(var(--fs-code) + 8px);
  font-weight: 500;
  line-height: var(--el-lh);
  white-space: pre;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.el-num {
  color: var(--ink);
}
.el-op {
  color: var(--t-op);
}
.el-line {
  height: var(--el-lh);
  transition: opacity 0.35s;
}
.el-line.dimmed {
  opacity: 0.45;
}
.el-line > span {
  border-radius: var(--r-sm);
  transition: background-color 0.45s, color 0.3s, box-shadow 0.45s;
}
.el-line > span.val {
  color: var(--chg);
  font-weight: 700;
}
.el-line > span.fresh {
  background: var(--chg-bg);
  box-shadow: 0 0 0 4px var(--chg-bg);
}
.el-line-enter-active {
  transition: opacity 0.35s 0.1s, transform 0.35s 0.1s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.el-line-enter-from {
  opacity: 0;
  transform: translateY(-14px);
}
.el-line-leave-active {
  transition: opacity 0.15s;
}
.el-line-leave-to {
  opacity: 0;
}
.el-box {
  position: absolute;
  border: 3px solid var(--red);
  border-radius: var(--r-sm);
  opacity: 0;
  pointer-events: none;
  transition:
    left 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    top 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    width 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    height 0.4s cubic-bezier(0.3, 0.7, 0.2, 1),
    opacity 0.25s;
}
.el-box.jump {
  transition: opacity 0.25s;
}
.el-box.on {
  opacity: 1;
}
</style>
