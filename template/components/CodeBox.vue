<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import type { SpaceMode } from '../composables/spaces'
import { checkCodeTokens, codeMetrics, codeVars } from '../composables/metrics'
import { offsetWithin } from '../composables/offsetWithin'
import { splitSpaces } from '../composables/spaces'

interface Tok { t: string, c: string }
/** [줄 번호(1부터), 시작 칸, 끝 칸) */
type Mark = [number, number, number]

const props = withDefaults(defineProps<{
  lines: Tok[][]
  file?: string
  /** 지금 실행한 줄 */
  active?: number | null
  /** active 줄이 아직 실행 전이다 (지목 단계). 띠를 테두리만 그리고 표지를 비운다. */
  pending?: boolean
  /** 바깥 프레임이 멈춰 기다리는 줄 */
  waiting?: number[]
  /** 방금 호출된 함수의 def 줄 */
  entered?: number | null
  pills?: Record<number, { text: string, tone: string }>
  /** 상태마다의 빨간 상자 목록 */
  markSets?: Mark[][]
  state?: number
  /** 빨간 상자가 있을 때 나머지를 흐리게 */
  dim?: boolean
  /** 공백을 ␣로 표시: indent는 들여쓰기만, all은 전부 */
  spaces?: SpaceMode
  /** 오류가 난 줄 */
  bad?: number | null
  /** 긴 코드용 작은 크기 (22px, 줄 높이 34px) */
  dense?: boolean
}>(), {
  active: null,
  waiting: () => [],
  entered: null,
  markSets: () => [],
  state: 0,
  dim: false,
  dense: false,
})

// 글자 크기, 줄 높이, 여백, 줄 번호 칸의 너비. 맨 바깥 요소의 CSS 변수로 내보내서
// 아래 스타일과 이 상자에 겹쳐 그리는 부품(RunCode, Compare)이 같은 값을 쓴다.
const m = computed(() => codeMetrics(props.dense))
const vars = computed(() => codeVars(m.value))

const marks = computed<Mark[]>(() => props.markSets[props.state] ?? [])
const dimming = computed(() => props.dim && marks.value.length > 0)

// 모든 상태의 상자 경계에서 미리 잘라 둔다. 상태가 바뀌어도 DOM 구조가 같아 CSS 전환이 끊기지 않는다.
const rows = computed(() => props.lines.map((toks, idx) => {
  const ln = idx + 1
  const cuts = new Set<number>()
  for (const set of props.markSets) {
    for (const [l, a, b] of set) {
      if (l === ln) {
        cuts.add(a)
        cuts.add(b)
      }
    }
  }
  const segs: { t: string, c: string, a: number, b: number }[] = []
  let col = 0
  for (const tok of toks) {
    let start = 0
    for (let i = 1; i <= tok.t.length; i++) {
      if (i === tok.t.length || cuts.has(col + i)) {
        segs.push({ t: tok.t.slice(start, i), c: tok.c, a: col + start, b: col + i })
        start = i
      }
    }
    col += tok.t.length
  }
  return segs
}))

const indents = computed(() => props.lines.map(toks => /^ */.exec(toks.map(t => t.t).join(''))![0].length))

function isMarked(ln: number, a: number, b: number) {
  return marks.value.some(([l, x, y]) => l === ln && a >= x && b <= y)
}

// 실행 줄 띠는 사라질 때 제자리에서 흐려지도록 마지막 위치를 기억한다.
const bandLine = ref(props.active ?? 1)
watch(() => props.active, (v) => {
  if (v != null)
    bandLine.value = v
})

// 빨간 상자는 글자 위치를 재어 겹쳐 그린다. 상자 하나가 다음 대상으로 미끄러져 간다.
const body = ref<HTMLElement>()
const nBoxes = computed(() => Math.max(0, ...props.markSets.map(s => s.length)))
const boxes = reactive<{ x: number, y: number, w: number, h: number, on: boolean, jump: boolean }[]>([])

function measure() {
  const el = body.value
  if (!el)
    return
  for (let j = 0; j < nBoxes.value; j++) {
    if (!boxes[j])
      boxes[j] = { x: 0, y: 0, w: 0, h: 0, on: false, jump: true }
    const box = boxes[j]
    const mk = marks.value[j]
    const segs = mk
      ? [...el.querySelectorAll<HTMLElement>(`[data-l="${mk[0]}"]`)]
          .filter(s => Number(s.dataset.a) >= mk[1] && Number(s.dataset.b) <= mk[2])
      : []
    if (!segs.length) {
      box.on = false
      continue
    }
    const first = segs[0]
    const last = segs[segs.length - 1]
    const a = offsetWithin(first, el)
    const b = offsetWithin(last, el)
    box.jump = !box.on
    box.x = a.x
    box.y = a.y
    box.w = b.x + last.offsetWidth - a.x
    box.h = first.offsetHeight
    box.on = true
  }
  requestAnimationFrame(() => boxes.forEach(b => (b.jump = false)))
}

onMounted(() => {
  checkCodeTokens()
  measure()
  document.fonts?.ready.then(measure)
})
watch([marks, rows, m], measure, { flush: 'post' })
</script>

<template>
  <div class="cb" :class="{ 'cb-dense': dense }" :style="vars">
    <!-- tab 슬롯: 파일이 여럿일 때 이름 탭 대신 탭 줄을 둔다 (RunCode) -->
    <slot name="tab">
      <div v-if="file" class="box-tab cb-tab">
        {{ file }}
      </div>
    </slot>
    <div v-if="$slots.tools" class="cb-tools">
      <slot name="tools" />
    </div>
    <div ref="body" class="cb-lines">
      <div class="cb-band" :class="{ on: active != null, ask: pending }" :style="{ top: `${m.pad + (bandLine - 1) * m.lh}px` }" />
      <div
        v-for="(segs, i) in rows" :key="i" class="cb-row" :data-line="i + 1"
        :class="{ active: active === i + 1, waiting: waiting.includes(i + 1), entered: entered === i + 1, bad: bad === i + 1 }"
      >
        <span class="cb-gut">
          <svg class="cb-mk" viewBox="0 0 10 12" :class="{ solid: active === i + 1 && !pending, hollow: (active === i + 1 && pending) || (active !== i + 1 && waiting.includes(i + 1)) }">
            <path d="M1.2 1.2 L8.8 6 L1.2 10.8 Z" />
          </svg>
          <span class="cb-no">{{ i + 1 }}</span>
        </span>
        <span class="cb-code"><span v-for="(s, k) in segs" :key="k" :class="[`tok-${s.c}`, { dimmed: dimming && !isMarked(i + 1, s.a, s.b) }]" :data-l="i + 1" :data-a="s.a" :data-b="s.b"><template v-for="(pc, j) in splitSpaces(s.t, spaces, s.a, indents[i])" :key="j"><span v-if="pc.sp" class="sp">␣</span><template v-else>{{ pc.t }}</template></template></span><Transition name="cb-pill"><span v-if="pills?.[i + 1]" :key="pills[i + 1].text" class="cb-pill" :class="pills[i + 1].tone">{{ pills[i + 1].text }}</span></Transition></span>
      </div>
      <!-- 상자의 위아래 여백은 글자 영역과 줄 높이의 차이보다 작게 둔다. 이웃한 줄의 상자와 겹치지 않는다. -->
      <div
        v-for="(b, j) in boxes" :key="`box-${j}`" class="cb-box" :class="{ on: b.on, jump: b.jump }"
        :style="{ left: `${b.x - 4}px`, top: `${b.y - 2}px`, width: `${b.w + 8}px`, height: `${b.h + 4}px` }"
      />
      <slot name="overlay" />
    </div>
  </div>
</template>

<style>
/* --cb-fs, --cb-lh, --cb-pad, --cb-gut은 composables/metrics.ts의 값이다. 위 script가 맨 바깥 요소에 넣는다. */
.cb {
  position: relative;
  background: var(--code-bg);
  border: 1px solid var(--rule);
  border-radius: var(--r-box);
  overflow: hidden;
}
.cb-tab {
  font-family: var(--mono);
  font-weight: 500;
}
.cb-tools {
  position: absolute;
  top: 3px;
  right: 6px;
  display: flex;
  gap: 6px;
}
.cb-lines {
  position: relative;
  isolation: isolate;
  padding: var(--cb-pad) 0;
  font-family: var(--mono);
  font-size: var(--cb-fs);
  font-weight: 500;
  line-height: var(--cb-lh);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.cb-band {
  position: absolute;
  z-index: -1;
  left: 0;
  right: 0;
  height: var(--cb-lh);
  background: var(--band);
  border-left: 4px solid var(--band-bar);
  opacity: 0;
  transition: top 0.32s cubic-bezier(0.3, 0.7, 0.2, 1), opacity 0.25s;
}
.cb-band.on {
  opacity: 1;
}
/* 지목 단계: 실행하기 전의 줄. 칠하지 않고 테두리만 두른다. */
.cb-band {
  box-shadow: inset 0 0 0 2px transparent;
  transition: top 0.32s cubic-bezier(0.3, 0.7, 0.2, 1), opacity 0.25s, background-color 0.25s, box-shadow 0.25s;
}
.cb-band.ask {
  background: transparent;
  box-shadow: inset 0 0 0 2px var(--band-bar);
}
.cb-row {
  display: flex;
  height: var(--cb-lh);
  outline: 1px dashed transparent;
  outline-offset: -1px;
  transition: outline-color 0.25s;
}
.cb-row.waiting {
  outline-color: var(--band-bar);
}
.cb-row.bad {
  background: #fee2e2;
  box-shadow: inset 4px 0 0 #dc2626;
}
.cb-row.bad .cb-no {
  color: #b91c1c;
  font-weight: 700;
}
.cb-row.entered {
  outline: 1.5px solid var(--accent);
  outline-offset: -2px;
}
.cb-gut {
  flex: none;
  width: var(--cb-gut);
  padding-right: 18px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  color: var(--lnum);
  font-size: var(--fs-small);
  user-select: none;
}
.cb-dense .cb-gut {
  padding-right: 14px;
}
.cb-mk {
  width: 10px;
  height: 12px;
  opacity: 0;
  transition: opacity 0.2s;
}
.cb-mk path {
  fill: var(--band-bar);
  stroke: var(--band-bar);
  stroke-width: 1.4;
  stroke-linejoin: round;
}
.cb-mk.solid {
  opacity: 1;
}
.cb-mk.hollow {
  opacity: 1;
}
.cb-mk.hollow path {
  fill: none;
}
.cb-row.active .cb-no {
  color: var(--ink);
  font-weight: 700;
}
.cb-code {
  white-space: pre;
}
.cb-code > span {
  transition: opacity 0.3s;
}
.cb-code > span.dimmed {
  opacity: 0.35;
}
/* 줄 끝의 알약 표지: → True, 반복 종료. 줄 높이보다 낮아 줄을 밀지 않는다. */
.cb-pill {
  display: inline-block;
  margin-left: 18px;
  padding: 0 12px;
  border-radius: var(--r-tag);
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: calc(var(--cb-lh) - 8px);
  vertical-align: 1px;
  opacity: 1 !important;
}
.cb-pill.true {
  background: #dcfce7;
  color: #166534;
}
.cb-pill.false {
  background: #fee2e2;
  color: #991b1b;
}
.cb-pill.ask {
  background: var(--band-bar);
  color: var(--ink);
}
.cb-pill.neutral {
  background: #e6e6e6;
  color: #404040;
}
.cb-pill-enter-active {
  transition: opacity 0.25s 0.15s, transform 0.25s 0.15s;
}
.cb-pill-enter-from {
  opacity: 0 !important;
  transform: translateX(-6px);
}
.cb-box {
  position: absolute;
  border: 3px solid var(--red);
  border-radius: var(--r-sm);
  opacity: 0;
  pointer-events: none;
  transition:
    left 0.38s cubic-bezier(0.3, 0.7, 0.2, 1),
    top 0.38s cubic-bezier(0.3, 0.7, 0.2, 1),
    width 0.38s cubic-bezier(0.3, 0.7, 0.2, 1),
    height 0.38s cubic-bezier(0.3, 0.7, 0.2, 1),
    opacity 0.25s;
}
.cb-box.jump {
  transition: opacity 0.25s;
}
.cb-box.on {
  opacity: 1;
}
</style>
