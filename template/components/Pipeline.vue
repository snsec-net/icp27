<script setup lang="ts">
import { useSteps } from '../composables/useSteps'

/**
 * 왼쪽에서 오른쪽으로 이어지는 처리 과정. 칸마다 머리말과 내용을 적고 칸 사이를 화살표로 잇는다.
 *   <Pipeline :stages="[
 *     { label: '소스 코드', body: 'print(1 + 2)', kind: 'code', sub: 'hello.py' },
 *     { label: 'Python 인터프리터', body: '한 줄씩 읽어 실행' },
 *     { label: '실행 결과', body: '3', kind: 'out' },
 *   ]" :links="['읽기', '출력']" />
 * kind: code는 코드 글꼴, out은 출력 상자 색. 없으면 본문 글꼴.
 */
interface Stage { label: string, body: string, kind?: 'code' | 'out', sub?: string }

const props = withDefaults(defineProps<{
  stages: Stage[]
  /** 화살표 위에 적는 말. 칸 사이마다 하나 */
  links?: string[]
  /** 클릭마다 칸을 하나씩 보인다 */
  step?: boolean
  caption?: string
}>(), { links: () => [], step: false })

const state = useSteps(() => props.step ? props.stages.length : 1)
const shown = (i: number) => !props.step || i <= state.value
</script>

<template>
  <div class="pl">
    <div class="pl-row">
      <template v-for="(s, i) in stages" :key="i">
        <div v-if="i > 0" class="pl-link" :class="{ 'pl-off': !shown(i) }">
          <span class="pl-link-text">{{ links[i - 1] ?? '' }}</span>
          <svg viewBox="0 0 72 20"><path class="pl-shaft" d="M4 10H58" /><path class="pl-tip" d="M68 10L55 4V16Z" /></svg>
        </div>
        <div class="pl-stage" :class="[s.kind ? `pl-${s.kind}` : 'pl-plain', { 'pl-off': !shown(i) }]">
          <div class="pl-label">
            {{ s.label }}
          </div>
          <div class="pl-body">{{ s.body }}</div>
          <div v-if="s.sub" class="pl-sub">
            {{ s.sub }}
          </div>
        </div>
      </template>
    </div>
    <div v-if="caption" class="figcap">
      {{ caption }}
    </div>
  </div>
</template>

<style>
.pl {
  margin: 26px auto 0;
  width: max-content;
  max-width: 100%;
}
/* 칸의 높이를 맞추고 내용은 칸 안에서 세로 가운데에 둔다. */
.pl-row {
  display: flex;
  align-items: stretch;
}
.pl-stage {
  position: relative;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  min-width: 220px;
  border: 1.5px solid var(--rule);
  border-radius: var(--r-box);
  background: var(--paper);
  overflow: hidden;
  transition: opacity 0.3s;
}
.pl-label {
  padding: 4px 18px;
  border-bottom: 1px solid var(--rule);
  background: var(--accent-soft);
  color: var(--accent);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: var(--lh-small);
  white-space: nowrap;
}
.pl-body {
  flex: 1;
  display: flex;
  align-items: center;
  padding: 18px 20px;
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  white-space: pre;
}
.pl-code .pl-body,
.pl-out .pl-body {
  font-family: var(--mono);
  font-weight: 500;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.pl-code .pl-body {
  background: var(--code-bg);
}
.pl-out .pl-body {
  background: var(--out-bg);
  color: var(--out-fg);
}
.pl-sub {
  padding: 3px 18px;
  border-top: 1px solid var(--rule);
  color: var(--muted);
  font-family: var(--mono);
  font-size: var(--fs-small);
  line-height: var(--lh-small);
}
.pl-link {
  flex: none;
  align-self: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 96px;
  transition: opacity 0.3s;
}
.pl-link svg {
  width: 72px;
  height: 20px;
}
.pl-link-text {
  min-height: var(--lh-small);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: var(--lh-small);
  color: var(--muted);
  white-space: nowrap;
}
.pl-shaft {
  fill: none;
  stroke: var(--muted);
  stroke-width: 2.5;
  stroke-linecap: round;
}
.pl-tip {
  fill: var(--muted);
}
.pl-off {
  opacity: 0;
}
</style>
