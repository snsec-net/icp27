<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { deckData } from '../composables/deckData'
import { useSteps } from '../composables/useSteps'

const props = withDefaults(defineProps<{
  /** data/<name>.json (실행 추적)과 data/<name>.flow.json (tools/flow.py의 결과) */
  name: string
  /** 코드 상자의 너비(px) */
  codeWidth?: number
  /** 긴 코드용 작은 크기 */
  dense?: boolean
}>(), { codeWidth: 520, dense: false })

const GAP = 24

const data = deckData(`${props.name}.json`)
const flow = deckData(`${props.name}.flow.json`)
if (!data || !flow)
  throw new Error(`FlowTrace: data/${props.name}.json과 data/${props.name}.flow.json이 있어야 한다`)
const total = data.steps.length - 1

const state = useSteps(() => data.steps.length)
const step = computed(() => data.steps[state.value])
/** 지금까지 실행한 줄 */
const visited = computed<number[]>(() => data.steps.slice(1, state.value + 1).map((s: any) => s.line).filter((l: number | null) => l != null))

const pills = computed(() => {
  const s = step.value
  if (s.cond)
    return { [s.line]: { text: `→ ${s.cond.value ? 'True' : 'False'}`, tone: s.cond.value ? 'true' : 'false' } }
  if (s.loop?.done)
    return { [s.line]: { text: '반복 종료', tone: 'neutral' } }
  return {}
})

// 순서도는 코드 상자 오른쪽의 남은 자리를 다 쓴다. 본문 크기는 놓인 뒤에 잰다.
const root = ref<HTMLElement>()
const size = reactive({ w: 1168, h: 520 })
function measure() {
  const el = root.value
  // 가려진 슬라이드는 크기가 0이다. 그때는 본문의 기본 크기를 그대로 쓴다.
  if (el?.clientWidth && el.clientHeight) {
    size.w = el.clientWidth
    size.h = el.clientHeight
  }
}
let watcher: ResizeObserver | undefined
onMounted(() => {
  measure()
  if (typeof ResizeObserver !== 'undefined') {
    watcher = new ResizeObserver(measure)
    watcher.observe(root.value!)
  }
})
onUnmounted(() => watcher?.disconnect())
const chartW = computed(() => size.w - props.codeWidth - GAP)

// 출력 상자는 마지막 출력의 줄 수만큼 처음부터 자리를 잡는다. (머리줄 + 줄 + 위아래 여백)
const outLines = Math.max(2, data.steps[total].stdout.replace(/\n$/, '').split('\n').length)
const outStyle = { minHeight: `calc(var(--lh-label) + ${outLines} * var(--lh-out) + 28px)` }
</script>

<template>
  <div ref="root" class="ft">
    <div class="ft-cap">
      <span class="ft-step">단계 {{ state }}/{{ total }}</span>
      <span>{{ step.caption }}</span>
    </div>
    <div class="ft-left" :style="{ width: `${codeWidth}px` }">
      <CodeBox :lines="data.tokens" :file="data.file" :active="step.line" :pills="pills" :dense="dense" />
      <OutputBox :text="step.stdout" :fresh="step.stdout_new" :input-spans="data.inputs" :style="outStyle" />
    </div>
    <div class="ft-right" :style="{ left: `${codeWidth + GAP}px` }">
      <Flowchart
        :flow="flow" :width="chartW" :height="size.h" :tokens="data.tokens"
        :active="step.line" :visited="visited" :done="state === total"
      />
    </div>
  </div>
</template>

<style>
.ft {
  position: absolute;
  inset: 0;
}
/* 단계 설명 띠. TraceViewer와 같은 자리(제목 줄과 본문 사이)에 놓는다. */
.ft-cap {
  position: absolute;
  left: 0;
  top: calc(-8px - var(--lh-sub));
  height: var(--lh-sub);
  display: flex;
  align-items: center;
  gap: 14px;
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  white-space: nowrap;
}
.ft-step {
  padding: 0 13px;
  border-radius: var(--r-tag);
  background: var(--accent);
  color: #fff;
  font-size: var(--fs-label);
  font-weight: 700;
  line-height: calc(var(--lh-label) + 4px);
  font-variant-numeric: tabular-nums;
}
.ft-left {
  position: absolute;
  left: 0;
  top: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.ft-right {
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
}
</style>
