<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { elideLabel, elideRows } from '../composables/elide'
import { splitSpaces } from '../composables/spaces'

/**
 * 출력 상자.
 * 슬롯: label은 머리줄 왼쪽(기본 '출력')을, pane은 출력 줄 영역을 통째로 바꾼다 (RunCode의 결과 파일 탭).
 */
interface Line { text: string, err?: boolean }

const props = defineProps<{
  /** 지금까지의 출력 전체 */
  text?: string
  /** 그중 방금 나온 부분 */
  fresh?: string
  /** 줄 단위로 직접 줄 때 (실행기). text 대신 쓴다. */
  lines?: Line[]
  /** 머리줄 오른쪽에 적는 상태 */
  status?: string
  /** 지금 코드의 출력이 아님 (흐리게) */
  stale?: boolean
  /** 실행 중 출력: 등장 효과 없이 그리고 맨 아래를 따라간다 */
  live?: boolean
  /** 너무 많아 버린 앞쪽 줄 수 */
  omitted?: number
  /** 공백을 ␣로 표시 */
  spaces?: boolean
  /** 머리줄 왼쪽 글자. 기본은 '출력' */
  label?: string
  /** text 안에서 사용자가 입력한 부분의 [시작, 끝) 위치 */
  inputSpans?: [number, number][]
  /** 출력 뒤에 붙일 오류 메시지 (traceback) */
  error?: string
  /**
   * 긴 출력 줄이기: [앞, 끝]. 줄 수가 넘으면 앞 몇 줄과 끝 몇 줄만 보이고 가운데는 '… (86줄 생략) …' 한 줄로 줄인다.
   * 정적인 출력에만 적용한다. 실행 중 출력(live)은 다 보이고 상자 안에서 굴러간다.
   */
  elide?: number[]
}>()

const mode = computed(() => props.spaces ? 'all' as const : undefined)

interface Piece { t: string, sp: boolean, inp: boolean }

/** 한 줄을 입력한 부분과 아닌 부분으로 자르고, 다시 공백 표시 조각으로 나눈다. */
function pieces(text: string, from: number): Piece[] {
  const cuts = new Set<number>([0, text.length])
  for (const [a, b] of props.inputSpans ?? []) {
    for (const x of [a - from, b - from]) {
      if (x > 0 && x < text.length)
        cuts.add(x)
    }
  }
  const at = [...cuts].sort((x, y) => x - y)
  const out: Piece[] = []
  for (let k = 0; k + 1 < at.length; k++) {
    const mid = from + at[k]
    const inp = (props.inputSpans ?? []).some(([a, b]) => mid >= a && mid < b)
    for (const pc of splitSpaces(text.slice(at[k], at[k + 1]), mode.value))
      out.push({ ...pc, inp })
  }
  return out
}

function split(s: string) {
  const t = s.replace(/\n$/, '')
  return t === '' ? [] : t.split('\n')
}

/** key는 출력에서 몇 번째 줄인지이다. 가운데를 줄여도 남은 줄의 key는 그대로여서 등장 효과가 새 줄에만 붙는다. */
interface Row { key: string | number, cls: string, parts: Piece[], gap?: string }

const rows = computed<Row[]>(() => {
  if (props.lines)
    return props.lines.map((l, i) => ({ key: i, cls: l.err ? 'err' : '', parts: pieces(l.text || ' ', -1e9) }))
  const all = split(props.text ?? '')
  const nFresh = split(props.fresh ?? '').length
  let offset = 0
  const body = all.map((text, i) => {
    const row: Row = { key: i, cls: i >= all.length - nFresh ? 'fresh' : '', parts: pieces(text || ' ', offset) }
    offset += text.length + 1
    return row
  })
  const cut = elideRows(body, props.live ? undefined : props.elide)
  const out = cut.hidden
    ? [...cut.head, { key: 'gap', cls: 'ob-gap', parts: [], gap: elideLabel(cut.hidden) }, ...cut.tail]
    : body
  // 오류 메시지의 마지막 줄(예외 이름과 설명)은 따로 강조한다.
  const err = split(props.error ?? '')
  err.forEach((text, i) => out.push({ key: `e${i}`, cls: i === err.length - 1 ? 'err last' : 'err', parts: pieces(text || ' ', -1e9) }))
  return out
})

const box = ref<HTMLElement>()
watch(rows, () => {
  if (props.live) {
    nextTick(() => {
      if (box.value)
        box.value.scrollTop = box.value.scrollHeight
    })
  }
})
</script>

<template>
  <div class="ob" :class="{ stale }">
    <div class="ob-h">
      <slot name="label">
        <span>{{ label ?? '출력' }}</span>
      </slot>
      <span v-if="status" class="ob-status">{{ status }}</span>
    </div>
    <slot v-if="$slots.pane" name="pane" />
    <div v-else-if="live" ref="box" class="ob-lines live">
      <div v-if="omitted" class="ob-line omitted">
        앞의 {{ omitted.toLocaleString() }}줄 생략
      </div>
      <div v-for="r in rows" :key="r.key" class="ob-line" :class="r.cls">
        <template v-for="(pc, j) in r.parts" :key="j"><span v-if="pc.sp" class="sp">␣</span><span v-else-if="pc.inp" class="ob-in">{{ pc.t }}</span><template v-else>{{ pc.t }}</template></template>
      </div>
      <slot />
    </div>
    <TransitionGroup v-else name="ob-line" tag="div" class="ob-lines">
      <div v-for="r in rows" :key="r.key" class="ob-line" :class="r.cls">
        <template v-if="r.gap">{{ r.gap }}</template><template v-for="(pc, j) in r.parts" :key="j"><span v-if="pc.sp" class="sp">␣</span><span v-else-if="pc.inp" class="ob-in">{{ pc.t }}</span><template v-else>{{ pc.t }}</template></template>
      </div>
    </TransitionGroup>
  </div>
</template>

<style>
/* 머리줄과 출력 두 줄이 들어가는 높이를 늘 차지한다. */
.ob {
  min-height: calc(var(--lh-label) + 2 * var(--lh-out) + 28px);
  padding: 10px 18px 14px;
  background: var(--out-bg);
  border-radius: var(--r-box);
  color: var(--out-fg);
}
.ob-h {
  display: flex;
  justify-content: space-between;
  font-family: var(--sans);
  font-size: var(--fs-label);
  font-weight: 700;
  line-height: var(--lh-label);
  color: #a6a6a6;
}
.ob-status {
  color: #cfcfcf;
  font-variant-numeric: tabular-nums;
}
.ob-lines {
  margin-top: 4px;
  font-family: var(--mono);
  font-size: var(--fs-out);
  font-weight: 500;
  line-height: var(--lh-out);
  white-space: pre;
  font-variant-ligatures: none;
  transition: opacity 0.3s;
}
/* 실행 중 출력은 정한 높이를 넘으면 상자 안에서 굴린다. RunCode는 남은 자리를 재어 --ob-max로 높이를 준다. */
.ob-lines.live {
  max-height: var(--ob-max, calc(4 * var(--lh-out)));
  overflow-y: auto;
  white-space: pre-wrap;
  word-break: break-all;
  scrollbar-width: thin;
  scrollbar-color: #595959 transparent;
}
.ob.stale .ob-lines {
  opacity: 0.4;
}
.ob-line {
  transition: color 0.4s;
}
.ob-line.fresh {
  color: var(--out-new);
}
/* 오류 메시지(traceback)는 줄이 길어 작은 글 크기로 적는다. */
.ob-line.err {
  color: #fca5a5;
  font-size: var(--fs-small);
  line-height: var(--lh-small);
  white-space: pre-wrap;
}
.ob-line.err.last {
  color: #fecaca;
  font-weight: 700;
}
/* 사용자가 입력한 값 */
.ob-in {
  color: #7dd3fc;
  font-weight: 700;
  border-bottom: 2px solid #38bdf8;
}
.ob-line.omitted,
.ob-line.ob-gap {
  font-family: var(--sans);
  font-size: var(--fs-small);
  color: #a6a6a6;
}
.ob-line-enter-active {
  transition: opacity 0.3s, transform 0.3s;
}
/* 빠지는 줄은 바로 없앤다. .ob-line의 색 전환이 남아 있으면 그 시간만큼 줄이 자리를 차지한 채 머문다. */
.ob-line-leave-active {
  display: none;
  transition: none;
}
.ob-line-enter-from {
  opacity: 0;
  transform: translateY(8px);
}
</style>
