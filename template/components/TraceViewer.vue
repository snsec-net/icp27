<script setup lang="ts">
import { computed } from 'vue'
import { deckData } from '../composables/deckData'
import { useAskSteps } from '../composables/useSteps'

const props = defineProps<{
  /** data/<name>.json */
  name: string
  /** 코드의 공백을 ␣로 표시: indent 또는 all */
  spaces?: 'indent' | 'all'
  /** 출력의 공백을 ␣로 표시 */
  outSpaces?: boolean
  /** 긴 코드용 작은 크기 */
  dense?: boolean
  /** 긴 출력 줄이기: [앞, 끝]. 없으면 실행 설정(.run.json)의 elide */
  elide?: number[]
  /**
   * 실행할 줄을 먼저 가리키고, 한 번 더 눌러야 변수와 출력이 바뀐다 (지목 → 공개).
   * 값 없이 쓰면 모든 단계, `:ask="[1, 2, 6]"`이면 그 번호의 단계만 나눈다.
   * 배포용 덱에서는 나누지 않으므로 `handout: [..]`의 번호는 늘 단계 번호이다.
   */
  ask?: boolean | number[]
  /** 변수 칸을 그리지 않는다 (변수를 배우기 전의 예제). 오른쪽 칸에는 슬라이드가 `<div class="run-side">`로 글을 둘 수 있다. */
  noVars?: boolean
}>()

const data = deckData(`${props.name}.json`)
const total = data.steps.length - 1

// 함수에서 돌아오는 단계는 가리킬 "실행할 줄"이 따로 없으므로 나누지 않는다.
const frame = useAskSteps(() => data.steps.length, () => props.ask, k => data.steps[k].kind === 'resume' || data.steps[k].line == null)
const state = computed(() => frame.value.k)
const pending = computed(() => frame.value.pending)
/** 지금 가리키는 줄의 단계 */
const cur = computed(() => data.steps[state.value])
/** 화면에 보이는 변수와 출력의 단계. 지목 단계에서는 앞 단계에 머문다. */
const step = computed(() => {
  if (!pending.value)
    return cur.value
  const prev = data.steps[state.value - 1]
  return {
    ...prev,
    kind: 'line',
    line: cur.value.line,
    stdout_new: '',
    cond: undefined,
    loop: undefined,
    caption: `${cur.value.line}행을 실행하면?`,
    frames: prev.frames.map((f: any) => ({ ...f, vars: f.vars.map((v: any) => ({ ...v, change: undefined })) })),
  }
})

// 가장 안쪽을 뺀 프레임은 호출한 줄에서 멈춰 기다린다.
const waiting = computed<number[]>(() => step.value.frames
  .slice(0, -1)
  .map((f: any) => f.line)
  .filter((l: number | null) => l != null && l !== step.value.line))

const entered = computed(() => step.value.kind === 'call' ? step.value.callee_line : null)

const pills = computed(() => {
  const s = step.value
  if (pending.value)
    return { [s.line]: { text: '?', tone: 'ask' } }
  if (s.cond)
    return { [s.line]: { text: `→ ${s.cond.value ? 'True' : 'False'}`, tone: s.cond.value ? 'true' : 'false' } }
  if (s.loop?.done)
    return { [s.line]: { text: '반복 종료', tone: 'neutral' } }
  return {}
})

const retval = computed(() => step.value.kind === 'return' ? step.value.retval : null)
const elideSpec = computed<number[] | undefined>(() => props.elide ?? data.run?.elide)
</script>

<template>
  <div class="tv">
    <div class="tv-cap">
      <span class="tv-step">단계 {{ state }}/{{ total }}</span>
      <span class="tv-text">{{ step.caption }}</span>
    </div>
    <div class="tv-left">
      <CodeBox
        :lines="data.tokens" :file="data.file" :active="step.line"
        :waiting="waiting" :entered="entered" :pills="pills" :spaces="spaces" :dense="dense" :pending="pending"
      />
      <OutputBox :text="step.stdout" :fresh="step.stdout_new" :spaces="outSpaces" :input-spans="data.inputs" :elide="elideSpec" />
    </div>
    <div v-if="!noVars" class="tv-right">
      <VarsPanel :frames="step.frames" :retval="retval" />
    </div>
  </div>
</template>

<style>
.tv {
  position: absolute;
  inset: 0;
}
/* 단계 설명 띠. 제목 줄과 본문 사이에 놓인다. */
.tv-cap {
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
.tv-step {
  padding: 0 13px;
  border-radius: var(--r-tag);
  background: var(--accent);
  color: #fff;
  font-size: var(--fs-label);
  font-weight: 700;
  line-height: calc(var(--lh-label) + 4px);
  font-variant-numeric: tabular-nums;
}
.tv-left {
  position: absolute;
  left: 0;
  top: 0;
  width: var(--col-l);
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.tv-right {
  position: absolute;
  left: calc(var(--col-l) + var(--col-gap));
  top: 0;
  width: var(--col-r);
}
</style>
