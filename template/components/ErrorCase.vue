<script setup lang="ts">
import { computed } from 'vue'
import { deckData } from '../composables/deckData'
import { useSteps } from '../composables/useSteps'

/**
 * 오류 상자. 오류가 나는 코드와, 실제로 실행해 얻은 오류 메시지를 함께 보여 준다.
 * 상태 0은 코드만, 상태 1은 오류가 난 줄 표시와 메시지, 그리고 설명(기본 슬롯)이다.
 */
const props = withDefaults(defineProps<{
  name: string
  step?: boolean
  spaces?: 'indent' | 'all'
  /** 긴 코드용 작은 크기 */
  dense?: boolean
}>(), { step: true })

const data = deckData(`${props.name}.json`)
const error: { type: string, message: string, line: number, traceback: string } = data.error
const stdout: string = data.steps[data.steps.length - 1].stdout

const state = useSteps(() => props.step ? 2 : 1)
const revealed = computed(() => !props.step || state.value >= 1)
</script>

<template>
  <div class="ec">
    <div class="ec-left">
      <CodeBox :lines="data.tokens" :file="data.file" :spaces="spaces" :dense="dense" :bad="revealed ? error.line : null" />
      <Transition name="ec-fade">
        <OutputBox v-if="revealed" :text="stdout" :input-spans="data.inputs" :error="error.traceback" />
      </Transition>
    </div>
    <Transition name="ec-fade">
      <div v-if="revealed" class="ec-right">
        <div class="ec-type">
          {{ error.type }}
        </div>
        <div class="ec-msg">
          {{ error.message }}
        </div>
        <div class="ec-note side-list">
          <slot />
        </div>
      </div>
    </Transition>
  </div>
</template>

<style>
.ec {
  position: absolute;
  inset: 0;
}
.ec-left {
  position: absolute;
  left: 0;
  top: 0;
  width: var(--col-l);
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.ec-left .ob {
  min-height: 0;
}
.ec-right {
  position: absolute;
  left: calc(var(--col-l) + var(--col-gap));
  top: 0;
  width: var(--col-r);
}
.ec-type {
  display: inline-block;
  padding: 2px 16px;
  border-radius: var(--r-tag);
  background: #fee2e2;
  color: #b91c1c;
  font-family: var(--mono);
  font-size: var(--fs-sub);
  font-weight: 700;
  line-height: var(--lh-sub);
}
.ec-msg {
  margin: 12px 0 20px;
  font-family: var(--mono);
  font-size: var(--fs-small);
  line-height: var(--lh-small);
  color: var(--muted);
  font-variant-ligatures: none;
}
/* 글머리표 모양은 styles/index.css의 .side-list */
.ec-note {
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
}
.ec-fade-enter-active {
  transition: opacity 0.35s 0.1s;
}
.ec-fade-enter-from {
  opacity: 0;
}
</style>
