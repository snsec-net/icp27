<script setup lang="ts">
import { computed } from 'vue'
import { deckData } from '../composables/deckData'
import { useSteps } from '../composables/useSteps'

/**
 * 입력이 든 실행 예. 같은 코드를 입력값을 바꿔 가며 실행한 결과를 나란히 보여 준다.
 * 입력 묶음은 examples/<name>.in에 "---"로 나눠 적고, 출력은 실제 실행에서 온다.
 * 사용자가 입력한 값은 출력 안에서 다른 색으로 표시한다.
 */
const props = withDefaults(defineProps<{
  name: string
  /** 클릭마다 실행 하나씩 등장 (기본) */
  step?: boolean
  spaces?: 'indent' | 'all'
  outSpaces?: boolean
  /** 긴 코드용 작은 크기. 코드 칸을 좁히고 출력 칸을 넓힌다. */
  dense?: boolean
  /** 긴 출력 줄이기: [앞, 끝]. 없으면 실행 설정(.run.json)의 elide */
  elide?: number[]
}>(), { step: true })

const data = deckData(`${props.name}.json`)
const runs: { stdin: string[], stdout: string, inputs: [number, number][], error?: { line: number, traceback: string } }[] = data.runs

// 상태 k는 실행 k+1개까지 보인 모습이다. 첫 실행은 처음부터 보인다.
const state = useSteps(() => props.step ? runs.length : 1)
const shown = computed(() => props.step ? state.value + 1 : runs.length)
// 방금 나타난 실행이 오류로 끝났으면 코드에서 그 줄을 짚는다.
const bad = computed(() => runs[shown.value - 1]?.error?.line ?? null)
const elideSpec = computed<number[] | undefined>(() => props.elide ?? data.run?.elide)
</script>

<template>
  <div class="rn" :class="{ 'rn-dense': dense }">
    <div class="rn-left">
      <CodeBox :lines="data.tokens" :file="data.file" :spaces="spaces" :bad="bad" :dense="dense" />
      <div class="rn-legend">
        <span class="rn-key">입력한 값</span>은 밑줄과 하늘색으로 표시
      </div>
    </div>
    <TransitionGroup name="rn-run" tag="div" class="rn-right">
      <OutputBox
        v-for="(r, i) in runs.slice(0, shown)" :key="i" :label="`실행 ${i + 1}`"
        :text="r.stdout" :input-spans="r.inputs" :error="r.error?.traceback" :spaces="outSpaces" :elide="elideSpec"
      />
    </TransitionGroup>
  </div>
</template>

<style>
/* 왼쪽 코드, 오른쪽 실행 결과. dense이면 코드 칸이 좁아지고 그만큼 결과 칸이 넓어진다. */
.rn {
  --rn-l: var(--col-l);
  position: absolute;
  inset: 0;
}
.rn.rn-dense {
  --rn-l: 540px;
}
.rn-left {
  position: absolute;
  left: 0;
  top: 0;
  width: var(--rn-l);
}
.rn-right {
  position: absolute;
  left: calc(var(--rn-l) + var(--col-gap));
  right: 0;
  top: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.rn-right .ob {
  min-height: 0;
  padding: 6px 16px 8px;
}
.rn-right .ob-lines {
  margin-top: 0;
}
.rn-legend {
  margin-top: 12px;
  font-size: var(--fs-small);
  line-height: var(--lh-small);
  color: var(--muted);
}
.rn-key {
  margin-right: 2px;
  padding: 1px 7px;
  border-radius: var(--r-sm);
  background: var(--out-bg);
  color: #7dd3fc;
  font-weight: 700;
  border-bottom: 2px solid #38bdf8;
}
.rn-run-enter-active {
  transition: opacity 0.35s, transform 0.35s;
}
.rn-run-enter-from {
  opacity: 0;
  transform: translateY(10px);
}
</style>
