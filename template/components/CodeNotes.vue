<script setup lang="ts">
import { computed } from 'vue'
import { deckData } from '../composables/deckData'
import { useSteps } from '../composables/useSteps'

/** 칸 번호로 직접 주거나, 그 줄에서 찾을 글자로 준다. */
type MarkSpec = [number, number, number] | { line: number, find: string, nth?: number }
interface Note { term: string, desc: string, marks: MarkSpec[] }

const props = defineProps<{
  /** data/<name>.json */
  name: string
  notes: Note[]
  /** 코드의 공백을 ␣로 표시: indent 또는 all */
  spaces?: 'indent' | 'all'
  /** 긴 코드용 작은 크기 */
  dense?: boolean
}>()

const data = deckData(`${props.name}.json`)
const src: string[] = data.source.split('\n')
const N = props.notes.length

// 상태: 0 코드만 / k k번째 설명과 빨간 상자 / N+1 상자와 흐림을 걷고 전체 정리
const state = useSteps(() => N + 2)

function resolve(m: MarkSpec): [number, number, number] {
  if (Array.isArray(m))
    return m
  const text = src[m.line - 1]
  let at = -1
  for (let k = 0; k <= (m.nth ?? 0); k++)
    at = text.indexOf(m.find, at + 1)
  return [m.line, at, at + m.find.length]
}
const markSets = [[], ...props.notes.map(n => n.marks.map(resolve)), []]
const output = computed(() => data.steps[data.steps.length - 1].stdout)
</script>

<template>
  <div class="cn">
    <div class="cn-left">
      <CodeBox :lines="data.tokens" :file="data.file" :mark-sets="markSets" :state="state" :spaces="spaces" :dense="dense" dim />
      <OutputBox :text="output" />
    </div>
    <div class="cn-right">
      <TransitionGroup name="cn-note">
        <template v-for="(n, j) in notes" :key="j">
          <div v-if="state >= j + 1" class="cn-note" :class="{ dimmed: state <= N && state !== j + 1 }">
            <b><TermText :text="n.term" /></b>—<TermText :text="n.desc" />
          </div>
        </template>
      </TransitionGroup>
    </div>
  </div>
</template>

<style>
.cn {
  position: absolute;
  inset: 0;
}
.cn-left {
  position: absolute;
  left: 0;
  top: 0;
  width: var(--col-l);
  display: flex;
  flex-direction: column;
  gap: 16px;
}
/* 첫 설명을 코드 첫 줄 높이에 둔다: 탭과 줄 영역의 위쪽 여백만큼 내린다. */
.cn-right {
  position: absolute;
  left: calc(var(--col-l) + var(--col-gap));
  top: calc(var(--tab-h) + 14px);
  width: var(--col-r);
}
.cn-note {
  margin-bottom: 22px;
  padding-left: 16px;
  border-left: 4px solid var(--accent);
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  text-wrap: pretty;
  transition: opacity 0.35s;
}
.cn-note b {
  font-weight: 700;
}
.cn-note.dimmed {
  opacity: 0.45;
}
.cn-note-enter-active {
  transition: opacity 0.35s 0.1s, transform 0.35s 0.1s;
}
.cn-note-enter-from {
  opacity: 0;
  transform: translateX(-10px);
}
.cn-note-leave-active {
  transition: opacity 0.15s;
}
.cn-note-leave-to {
  opacity: 0;
}
</style>
