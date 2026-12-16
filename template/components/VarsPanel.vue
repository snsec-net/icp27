<script setup lang="ts">
interface Var { name: string, value: string, type: string, change?: string }
interface Frame { id: string, name: string, kind: 'global' | 'local', vars: Var[] }

defineProps<{
  frames: Frame[]
  /** return 단계에서 가장 안쪽 프레임에 보일 반환값 */
  retval?: string | null
}>()

function typeLabel(t: string) {
  return t === 'function' ? '함수' : t
}
</script>

<template>
  <div class="vp">
    <div class="vp-h">
      변수
    </div>
    <TransitionGroup name="vp-frame" tag="div" class="vp-frames">
      <div v-for="(f, fi) in frames" :key="f.id" class="vp-frame" :class="f.kind" :data-frame="f.kind === 'global' ? 'global' : f.name">
        <div class="vp-frame-h">
          {{ f.kind === 'global' ? '전역 변수' : `${f.name}()의 지역 변수` }}
        </div>
        <TransitionGroup name="vp-var" tag="div" class="vp-rows">
          <div v-for="v in f.vars" :key="v.name" class="vp-var" :data-var="v.name">
            <span class="vp-name">{{ v.name }}</span>
            <span :key="v.value" class="vp-value" :class="{ chg: !!v.change }">{{ v.value }}</span>
            <span class="vp-type">{{ typeLabel(v.type) }}</span>
          </div>
          <div v-if="retval != null && fi === frames.length - 1" key="__return" class="vp-var ret" data-var="return">
            <span class="vp-name">반환값</span>
            <span class="vp-value chg">{{ retval }}</span>
          </div>
        </TransitionGroup>
      </div>
    </TransitionGroup>
  </div>
</template>

<style>
.vp-h {
  margin-bottom: 6px;
  font-size: var(--fs-label);
  font-weight: 700;
  line-height: var(--lh-label);
  color: var(--muted);
}
.vp-frames {
  position: relative;
  font-variant-ligatures: none;
}
.vp-frame {
  margin-bottom: 14px;
  border: 1.5px solid;
  border-radius: var(--r-box);
  overflow: hidden;
  background: var(--paper);
}
.vp-frame.global {
  border-color: var(--global);
}
.vp-frame.local {
  border-color: var(--local);
}
.vp-frame-h {
  padding: 6px 16px;
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: var(--lh-small);
}
.vp-frame.global .vp-frame-h {
  background: var(--global-soft);
  color: var(--global);
}
.vp-frame.local .vp-frame-h {
  background: var(--local-soft);
  color: var(--local);
}
.vp-rows {
  position: relative;
  min-height: calc(var(--lh-sub) + 20px);
  padding: 6px 0;
}
.vp-var {
  display: grid;
  grid-template-columns: 132px 1fr auto;
  align-items: center;
  gap: 8px;
  height: calc(var(--lh-sub) + 8px);
  padding: 0 16px;
}
.vp-name {
  font-family: var(--mono);
  font-size: var(--fs-sub);
  font-weight: 700;
  line-height: var(--lh-sub);
  white-space: nowrap;
}
.vp-var.ret .vp-name {
  font-family: var(--sans);
  font-size: var(--fs-small);
  color: var(--local);
}
.vp-value {
  justify-self: start;
  padding: 0 9px;
  border-radius: var(--r-sm);
  font-family: var(--mono);
  font-size: var(--fs-sub);
  font-weight: 500;
  line-height: var(--lh-sub);
  white-space: nowrap;
  transition: background-color 0.5s, color 0.5s;
}
.vp-value.chg {
  color: var(--chg);
  background: var(--chg-bg);
  animation: vp-pop 0.5s cubic-bezier(0.2, 0.9, 0.3, 1.2);
}
.vp-type {
  padding: 0 10px;
  border: 1px solid var(--rule);
  border-radius: var(--r-tag);
  font-size: var(--fs-label);
  font-weight: 700;
  line-height: var(--lh-label);
  color: var(--muted);
}
@keyframes vp-pop {
  0% {
    transform: scale(0.6);
    opacity: 0;
  }
  60% {
    transform: scale(1.12);
    opacity: 1;
  }
  100% {
    transform: scale(1);
  }
}
.vp-var-enter-active {
  transition: opacity 0.3s, transform 0.3s;
}
.vp-var-enter-from {
  opacity: 0;
  transform: translateX(-10px);
}
.vp-var-leave-active {
  transition: opacity 0.2s;
}
.vp-var-leave-to {
  opacity: 0;
}
.vp-frame-enter-active {
  transition: opacity 0.35s, transform 0.35s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.vp-frame-enter-from {
  opacity: 0;
  transform: translateY(-16px) scale(0.97);
}
.vp-frame-leave-active {
  transition: opacity 0.4s, transform 0.4s;
}
.vp-frame-leave-to {
  opacity: 0;
  transform: translateY(-10px) scale(0.97);
}
</style>
