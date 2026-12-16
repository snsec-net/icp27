<script setup lang="ts">
import { deckData } from '../composables/deckData'
/**
 * 문제에 붙이는 실행 예. 정답 코드를 실제로 실행한 결과에서 가져오며, 입력한 값은 다른 색으로 표시한다.
 *   <IoSample name="gugudan" />          첫 번째 입력 묶음
 *   <IoSample name="gugudan" :run="1" /> 두 번째 입력 묶음
 */
const props = withDefaults(defineProps<{
  name: string
  run?: number
  label?: string
  /** 너비(px). 없으면 놓인 칸의 너비 */
  width?: number
  spaces?: boolean
  /** 보여 줄 최대 줄 수. 넘으면 뒤를 줄인다. */
  max?: number
}>(), { run: 0, label: '실행 예' })

const data = deckData(`${props.name}.json`)
// 입력이 없는 프로그램은 runs가 없다. 추적의 마지막 단계에서 출력을 가져온다.
const r: { stdout: string, inputs: [number, number][], error?: { traceback: string } } = data.runs?.[props.run]
  ?? { stdout: data.steps[data.steps.length - 1].stdout, inputs: data.inputs ?? [], error: data.error }

const lines = r.stdout.replace(/\n$/, '').split('\n')
const cut = props.max != null && lines.length > props.max
const text = cut ? lines.slice(0, props.max).join('\n') : r.stdout
</script>

<template>
  <div class="ios" :style="width ? { width: `${width}px` } : undefined">
    <OutputBox :label="label" :text="text" :input-spans="r.inputs" :error="r.error?.traceback" :spaces="spaces" :status="cut ? `이하 ${lines.length - max!}줄 생략` : ''" />
  </div>
</template>

<style>
.ios .ob {
  min-height: 0;
}
</style>
