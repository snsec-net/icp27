<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { CODE, codeVars, SYNTAX_LH } from '../composables/metrics'
import { offsetWithin } from '../composables/offsetWithin'
import { useSteps } from '../composables/useSteps'

interface Note { slot: string, desc: string }
/** sp 들여쓰기 한 칸 / slot 채울 자리 / opt 생략 표시 대괄호 / code 그대로 적는 코드 */
type Seg = { k: 'sp' } | { k: 'slot', name: string } | { k: 'opt', t: string } | { k: 'code', t: string, c: string }

const props = withDefaults(defineProps<{
  /** 틀의 줄. {이름}은 채울 자리, [ ]는 생략할 수 있는 부분. 대괄호와 중괄호를 글자 그대로 적으려면 앞에 \를 붙인다. */
  lines: string[]
  /** 채울 자리마다의 설명. slot은 {이름}의 이름과 같게 적는다. */
  notes?: Note[]
  /** 상자 왼쪽 위 꼬리표 */
  label?: string
  /** 설명을 클릭마다 하나씩 보임. false이면 처음부터 전부 */
  step?: boolean
  /** 상자 너비(px). 없으면 본문의 왼쪽 칸 너비 */
  width?: number
  /** 설명을 상자 아래에 둠 */
  below?: boolean
}>(), {
  notes: () => [],
  label: '문법',
  step: true,
  below: false,
})

// 글자 크기와 위아래 여백은 CodeBox와 같고, 줄 간격만 칩이 들어갈 만큼 넓다.
const vars = { ...codeVars(CODE), '--sf-lh': `${SYNTAX_LH}px` }

const KEYWORDS = new Set([
  'for', 'in', 'if', 'elif', 'else', 'while', 'def', 'return', 'class', 'import', 'from', 'as',
  'try', 'except', 'finally', 'with', 'not', 'and', 'or', 'break', 'continue', 'pass',
  'is', 'lambda', 'raise', 'global', 'del',
])
const CONSTANTS = new Set(['True', 'False', 'None'])

// 그대로 적는 코드를 색 분류(kw, fn, num, str, op, id)로 나눈다.
function tokenize(text: string): Seg[] {
  const out: Seg[] = []
  const re = /(\s+)|("[^"]*"|'[^']*')|(\d+(?:\.\d+)?)|([A-Z_a-z가-힣][\w가-힣]*)|(.)/gu
  for (const m of text.matchAll(re)) {
    let c = 'op'
    if (m[1])
      c = 'id'
    else if (m[2])
      c = 'str'
    else if (m[3])
      c = 'num'
    else if (m[4])
      c = KEYWORDS.has(m[4]) ? 'kw' : CONSTANTS.has(m[4]) ? 'num' : text[m.index + m[4].length] === '(' ? 'fn' : 'id'
    const last = out[out.length - 1]
    if (last && last.k === 'code' && (last.c === c || m[1]))
      last.t += m[0]
    else
      out.push({ k: 'code', t: m[0], c })
  }
  return out
}

function parse(line: string): Seg[] {
  const out: Seg[] = []
  const indent = /^ */.exec(line)![0].length
  for (let k = 0; k < indent; k++)
    out.push({ k: 'sp' })
  let lit = ''
  const flush = () => {
    if (lit)
      out.push(...tokenize(lit))
    lit = ''
  }
  for (let i = indent; i < line.length; i++) {
    const ch = line[i]
    // 닫는 중괄호가 없거나 이름이 비면 글자 그대로 둔다.
    const end = ch === '{' ? line.indexOf('}', i) : -1
    if (ch === '\\' && i + 1 < line.length) {
      lit += line[++i]
    }
    else if (end > i + 1) {
      flush()
      out.push({ k: 'slot', name: line.slice(i + 1, end).trim() })
      i = end
    }
    else if (ch === '[' || ch === ']') {
      flush()
      out.push({ k: 'opt', t: ch })
    }
    else {
      lit += ch
    }
  }
  flush()
  return out
}

const rows = computed(() => props.lines.map(parse))
const N = computed(() => props.notes.length)

// 상태: 0 틀만 / k k번째 설명과 빨간 상자 / N+1 상자와 흐림을 걷고 전체
const clicked = useSteps(() => props.step && N.value ? N.value + 2 : 1)
const state = computed(() => props.step ? clicked.value : N.value + 1)
/** 지금 설명하는 자리의 이름 */
const focus = computed(() => state.value >= 1 && state.value <= N.value ? props.notes[state.value - 1].slot : null)

// 빨간 상자는 칩 위치를 재어 겹쳐 그린다. 같은 이름의 칩이 여럿이면 상자도 그만큼 둔다.
const body = ref<HTMLElement>()
const nBoxes = computed(() => {
  const names = rows.value.flat().flatMap(s => s.k === 'slot' ? [s.name] : [])
  return Math.max(0, ...props.notes.map(n => names.filter(x => x === n.slot).length))
})
const boxes = reactive<{ x: number, y: number, w: number, h: number, on: boolean, jump: boolean }[]>([])

function measure() {
  const el = body.value
  if (!el)
    return
  const chips = focus.value == null
    ? []
    : [...el.querySelectorAll<HTMLElement>('.sf-chip')].filter(c => c.dataset.slot === focus.value)
  boxes.length = Math.min(boxes.length, nBoxes.value)
  for (let j = 0; j < nBoxes.value; j++) {
    if (!boxes[j])
      boxes[j] = { x: 0, y: 0, w: 0, h: 0, on: false, jump: true }
    const box = boxes[j]
    const chip = chips[j]
    if (!chip || !chip.offsetWidth) {
      box.on = false
      continue
    }
    const at = offsetWithin(chip, el)
    box.jump = !box.on
    box.x = at.x
    box.y = at.y
    box.w = chip.offsetWidth
    box.h = chip.offsetHeight
    box.on = true
  }
  requestAnimationFrame(() => boxes.forEach(b => (b.jump = false)))
}

let observer: ResizeObserver | undefined
onMounted(() => {
  measure()
  document.fonts?.ready.then(measure)
  // 가려진 채로 만들어진 슬라이드는 화면에 나올 때 다시 잰다.
  if (typeof ResizeObserver !== 'undefined' && body.value) {
    observer = new ResizeObserver(measure)
    observer.observe(body.value)
  }
})
onUnmounted(() => observer?.disconnect())
watch([focus, rows], measure, { flush: 'post' })
</script>

<template>
  <div class="sf" :class="{ 'sf-below': below, 'sf-bare': !label }" :style="vars">
    <div class="sf-box" :style="width ? { width: `${width}px` } : undefined">
      <div v-if="label" class="box-tab sf-tab">
        {{ label }}
      </div>
      <div ref="body" class="sf-lines">
        <div v-for="(segs, i) in rows" :key="i" class="sf-row">
          <template v-for="(s, k) in segs" :key="k">
            <span v-if="s.k === 'sp'" class="sp">␣</span><span
              v-else-if="s.k === 'slot'" class="sf-chip" :data-slot="s.name"
              :class="{ on: focus === s.name, dimmed: focus != null && focus !== s.name }"
            >{{ s.name }}</span><span v-else-if="s.k === 'opt'" class="sf-opt">{{ s.t }}</span><span v-else :class="`tok-${s.c}`">{{ s.t }}</span>
          </template>
        </div>
        <div
          v-for="(b, j) in boxes" :key="`mark-${j}`" class="sf-mark" :class="{ on: b.on, jump: b.jump }"
          :style="{ left: `${b.x - 2}px`, top: `${b.y - 2}px`, width: `${b.w + 4}px`, height: `${b.h + 4}px` }"
        />
      </div>
    </div>
    <div v-if="notes.length" class="sf-notes">
      <div
        v-for="(n, j) in notes" :key="j" class="sf-note"
        :class="{ shown: state >= j + 1, dimmed: focus != null && state !== j + 1 }"
      >
        <b>{{ n.slot }}</b>—{{ n.desc }}
      </div>
    </div>
  </div>
</template>

<style>
/* --cb-fs, --cb-pad, --sf-lh는 composables/metrics.ts의 값이다. */
.sf {
  display: flex;
  align-items: flex-start;
  gap: 32px;
}
.sf.sf-below {
  flex-direction: column;
  gap: 22px;
}
/* 앞뒤에 글이 오면 사이를 띄운다. */
.sf:not(:last-child) {
  margin-bottom: 20px;
}
ul + .sf,
ol + .sf,
p + .sf {
  margin-top: 20px;
}
.sf-box {
  flex: none;
  width: var(--col-l);
  background: var(--code-bg);
  border: 1px solid var(--rule);
  border-radius: var(--r-box);
  overflow: hidden;
}
.sf-lines {
  position: relative;
  padding: var(--cb-pad) 0;
  font-family: var(--mono);
  font-size: var(--cb-fs);
  font-weight: 500;
  line-height: var(--sf-lh);
  color: var(--ink);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.sf-row {
  height: var(--sf-lh);
  padding: 0 24px;
  white-space: pre;
}
.sf-opt {
  color: var(--faint);
}
/* 채울 자리. 글자는 코드와 같은 기준선에 놓이고 줄 높이를 바꾸지 않는다. */
.sf-chip {
  position: relative;
  display: inline-block;
  margin: 0 3px;
  padding: 0 10px;
  border-radius: var(--r-sm);
  background: var(--accent-soft);
  color: var(--accent);
  font-family: var(--sans);
  font-size: var(--fs-sub);
  font-weight: 700;
  line-height: var(--lh-sub);
  white-space: nowrap;
  transition: opacity 0.3s;
}
/* 1.5px 점선 테두리. 소수 굵기는 화면 배율에 따라 1px로 깎이므로 3px로 그려 절반으로 줄인다. */
.sf-chip::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  box-sizing: border-box;
  width: 200%;
  height: 200%;
  border: 3px dashed var(--accent);
  border-radius: var(--r-box);
  transform: scale(0.5);
  transform-origin: 0 0;
  pointer-events: none;
  transition: opacity 0.3s;
}
.sf-chip.dimmed {
  opacity: 0.45;
}
/* 빨간 상자가 테두리 자리에 놓인다. */
.sf-chip.on::before {
  opacity: 0;
}
.sf-mark {
  position: absolute;
  box-sizing: border-box;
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
.sf-mark.jump {
  transition: opacity 0.25s;
}
.sf-mark.on {
  opacity: 1;
}
/* 설명은 처음부터 자리를 차지하고 있어서 나타날 때 다른 것을 밀지 않는다. */
.sf-notes {
  flex: 1;
  min-width: 0;
  /* 첫 설명의 첫 줄을 틀의 첫 줄과 같은 높이에 둔다: 탭 + 테두리 1 + 안쪽 여백 */
  margin-top: calc(var(--tab-h) + 1px + var(--cb-pad) + (var(--sf-lh) - var(--lh-sub)) / 2);
}
.sf.sf-bare .sf-notes {
  margin-top: calc(1px + var(--cb-pad) + (var(--sf-lh) - var(--lh-sub)) / 2);
}
.sf.sf-below .sf-notes {
  flex: none;
  margin-top: 0;
}
.sf-note {
  padding-left: 16px;
  border-left: 4px solid var(--accent);
  font-size: var(--fs-sub);
  line-height: var(--lh-sub);
  text-wrap: pretty;
  opacity: 0;
  visibility: hidden;
  transform: translateX(-10px);
  transition: opacity 0.15s, visibility 0s 0.15s, transform 0s 0.15s;
}
.sf-note + .sf-note {
  margin-top: 22px;
}
.sf-note b {
  font-weight: 700;
}
.sf-note.shown {
  opacity: 1;
  visibility: visible;
  transform: none;
  transition: opacity 0.35s, transform 0.35s;
}
.sf-note.shown.dimmed {
  opacity: 0.45;
}
</style>
