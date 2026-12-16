<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useSteps } from '../composables/useSteps'

/**
 * 터미널 상자. 명령과 그 출력을 적는다.
 *   <Terminal :lines="[{ cmd: 'python3 hello.py' }, { out: 'Hello World!' }]" step />
 * step을 주면 클릭마다 명령 하나와 그 뒤의 출력이 나온다. 다음 명령을 기다리는 프롬프트는 늘 보인다.
 * 출력은 실제로 실행해 얻은 것을 적는다.
 */
type Line = { cmd: string } | { out: string }

const props = withDefaults(defineProps<{
  lines: Line[]
  prompt?: string
  title?: string
  step?: boolean
  /** 창 너비(px). 없으면 본문 왼쪽 단의 너비(--col-l) */
  width?: number | string
}>(), { prompt: '$', title: '터미널', step: false })

/** 명령 하나와 그 뒤에 이어진 출력 줄 */
const groups = computed(() => {
  const out: { cmd: string | null, outs: string[] }[] = []
  for (const l of props.lines) {
    if ('cmd' in l)
      out.push({ cmd: l.cmd, outs: [] })
    else if (out.length)
      out[out.length - 1].outs.push(...l.out.split('\n'))
    else
      out.push({ cmd: null, outs: l.out.split('\n') })
  }
  return out
})

// 상태 k는 명령 k개까지 실행한 모습이다.
const state = useSteps(() => props.step ? groups.value.length + 1 : 1)
const done = computed(() => props.step ? state.value : groups.value.length)

// 방금 한 번 클릭해 나온 명령만 타자 치듯 나온다. 슬라이드를 열 때 이미 나와 있는 명령은 그대로 둔다.
const fresh = ref(-1)
watch(done, (now, before) => {
  fresh.value = now === before + 1 ? now - 1 : -1
})
const TYPE_MS = 40
const typeMs = (cmd: string | null) => (cmd?.length ?? 0) * TYPE_MS
/** 타자가 끝난 뒤에 출력과 다음 프롬프트가 나온다. */
const lag = computed(() => fresh.value >= 0 ? typeMs(groups.value[fresh.value].cmd) + 120 : 0)
</script>

<template>
  <div class="tm" :style="width ? { width: `${width}px` } : undefined">
    <div class="tm-bar">
      <span class="tm-dots"><i /><i /><i /></span>
      <span class="tm-title">{{ title }}</span>
    </div>
    <div class="tm-body">
      <template v-for="(g, i) in groups" :key="i">
        <div
          v-if="g.cmd !== null" class="tm-row" :class="{ 'tm-off': i > done }"
          :style="i === done && fresh === i - 1 ? { '--tm-lag': `${lag}ms` } : undefined"
        >
          <span class="tm-prompt">{{ prompt }}</span><span v-if="i === done" class="tm-cursor" /><span
            class="tm-cmd" :class="{ 'tm-off': i >= done }"
            :style="fresh === i ? { animation: `tm-type ${typeMs(g.cmd)}ms steps(${g.cmd.length}, end) both` } : undefined"
          >{{ g.cmd }}</span>
        </div>
        <div
          v-for="(o, k) in g.outs" :key="k" class="tm-row tm-out" :class="{ 'tm-off': i >= done }"
          :style="fresh === i ? { '--tm-lag': `${lag}ms` } : undefined"
        >{{ o || ' ' }}</div>
      </template>
      <!-- 마지막 명령 뒤의 프롬프트 -->
      <div
        class="tm-row" :class="{ 'tm-off': done < groups.length }"
        :style="fresh === groups.length - 1 ? { '--tm-lag': `${lag}ms` } : undefined"
      >
        <span class="tm-prompt">{{ prompt }}</span><span class="tm-cursor" />
      </div>
    </div>
  </div>
</template>

<style>
.tm {
  --tm-soft: color-mix(in srgb, var(--accent) 38%, var(--paper));
  width: var(--col-l, 664px);
  background: var(--out-bg);
  border-radius: var(--r-box);
  overflow: hidden;
  color: var(--out-fg);
}
/* 창 머리: 동그라미 셋과 가운데 제목 */
.tm-bar {
  position: relative;
  display: flex;
  align-items: center;
  height: 40px;
  padding: 0 16px;
  background: color-mix(in srgb, var(--out-bg) 82%, var(--paper));
  border-bottom: 1px solid color-mix(in srgb, var(--out-bg) 70%, var(--paper));
}
.tm-dots {
  display: flex;
  gap: 8px;
}
.tm-dots i {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: color-mix(in srgb, var(--out-bg) 50%, var(--paper));
}
.tm-title {
  position: absolute;
  left: 0;
  right: 0;
  text-align: center;
  font-family: var(--sans);
  font-size: var(--fs-label);
  font-weight: 700;
  line-height: var(--lh-label, 24px);
  color: color-mix(in srgb, var(--out-bg) 35%, var(--paper));
  pointer-events: none;
}
.tm-body {
  padding: 14px 22px 18px;
  font-family: var(--mono);
  font-size: var(--fs-out);
  font-weight: 500;
  line-height: var(--lh-out);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.tm-row {
  display: flex;
  align-items: center;
  min-height: var(--lh-out);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  transition: opacity 0.2s var(--tm-lag, 0s);
}
.tm-out {
  display: block;
}
.tm-prompt {
  flex: none;
  margin-right: 1ch;
  color: var(--tm-soft);
  user-select: none;
}
.tm-cmd {
  font-weight: 700;
  color: var(--paper);
}
/* 입력을 기다리는 네모 커서 */
.tm-cursor {
  flex: none;
  width: 0.6em;
  height: 1.1em;
  background: var(--tm-soft);
}
/* 아직 나오지 않은 줄과 글자. 자리는 처음부터 차지한다. */
.tm .tm-off {
  opacity: 0;
  visibility: hidden;
  transition: none;
}
@keyframes tm-type {
  from {
    clip-path: inset(0 100% 0 0);
  }
  to {
    clip-path: inset(0 0 0 0);
  }
}
</style>
