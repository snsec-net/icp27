<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { deckData } from '../composables/deckData'
import { useSteps } from '../composables/useSteps'

/**
 * 반복 추적 표. 정한 줄을 실행할 때마다 그 직후의 변수 값을 한 행으로 적는다.
 *   <TraceTable name="sum_for" :line="3" :vars="['i', 'total']" caption="[합계가 쌓이는 과정]" />
 */
const props = withDefaults(defineProps<{
  /** data/<name>.json (tools/trace.py의 결과) */
  name: string
  /** 이 줄을 한 번 실행할 때마다 한 행 */
  line: number
  /** 열로 둘 변수 이름 */
  vars: string[]
  /** 표 아래의 대괄호 캡션 */
  caption?: string
  /** 클릭마다 한 행씩 보인다 */
  step?: boolean
}>(), { step: true })

interface Var { name: string, value: string }
interface Frame { vars: Var[] }

const data = deckData(`${props.name}.json`)

/** 가장 안쪽 프레임부터 찾아 변수 값을 돌려준다. 없으면 빈 글자열 */
function lookup(frames: Frame[], name: string) {
  for (let k = frames.length - 1; k >= 0; k--) {
    const v = frames[k].vars.find(x => x.name === name)
    if (v)
      return v.value
  }
  return ''
}

/**
 * 줄을 한 번 실행할 때마다 그 직후의 단계 하나를 고른다.
 * 함수를 부르는 줄은 호출 단계와 복귀 단계로 나뉘므로, 같은 깊이에서 돌아온 마지막 복귀 단계를 쓴다.
 */
function pickSteps() {
  const picked: { frames: Frame[] }[] = []
  const open = new Map<number, number>()
  for (const s of data.steps as any[]) {
    if (s.line !== props.line || s.kind === 'start')
      continue
    if (s.kind === 'call') {
      open.set(s.frames.length - 1, picked.length)
      picked.push(s)
    }
    else if (s.kind === 'resume' && open.has(s.frames.length)) {
      picked[open.get(s.frames.length)!] = s
    }
    else {
      open.delete(s.frames.length)
      picked.push(s)
    }
  }
  return picked
}

const rows = computed(() => {
  const picked = pickSteps()
  let before: string[] | null = null
  return picked.map((s) => {
    const values = props.vars.map(name => lookup(s.frames, name))
    // 앞 행과 값이 달라진 칸을 표시한다.
    const cells = values.map((value, k) => ({ value, changed: before != null && before[k] !== value }))
    before = values
    return cells
  })
})

// 상태 k에서 k행까지 보인다. step이 없으면 처음부터 모두 보인다.
const state = useSteps(() => props.step ? rows.value.length + 1 : 1)
const shown = computed(() => props.step ? state.value : rows.value.length)

// 방금 나온 행만 잠깐 바탕색을 넣는다.
const fresh = ref(-1)
watch(shown, (now, before) => {
  fresh.value = now === before + 1 ? now - 1 : -1
})
</script>

<template>
  <div class="tt">
    <table>
      <thead>
        <tr>
          <th>회차</th>
          <th v-for="v in vars" :key="v" class="tt-var">
            {{ v }}
          </th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(cells, r) in rows" :key="r" :class="{ 'tt-off': r >= shown, 'tt-new': r === fresh }" @animationend="fresh = -1">
          <td class="tt-no">
            {{ r + 1 }}
          </td>
          <td v-for="(c, k) in cells" :key="k">
            <span class="tt-val" :class="{ 'tt-chg': c.changed }">{{ c.value }}</span>
          </td>
        </tr>
      </tbody>
    </table>
    <div v-if="caption" class="figcap">
      {{ caption }}
    </div>
  </div>
</template>

<style>
.tt {
  margin-top: 8px;
}
.lec-body > ul + .tt,
.lec-body > p + .tt {
  margin-top: 20px;
}
/* 모양은 Tbl과 같다: 위아래 굵은 줄, 머리 띠, 행 사이 가는 줄 */
.tt table {
  margin: 0 auto;
  border-collapse: separate;
  border-spacing: 0;
  border-top: 2px solid var(--ink);
  border-bottom: 2px solid var(--ink);
  font-family: var(--sans);
  color: var(--ink);
}
.tt th,
.tt td {
  box-sizing: border-box;
  min-width: 168px;
  text-align: left;
  vertical-align: baseline;
}
.tt th {
  height: 46px;
  padding: 9px 28px 7px;
  border-bottom: 1px solid var(--ink);
  background: #f0f0f0;
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: var(--lh-small);
  white-space: nowrap;
}
.tt th.tt-var {
  font-family: var(--mono);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.tt td {
  height: 56px;
  padding: 10px 28px 10px;
  font-family: var(--mono);
  font-size: var(--fs-sub);
  font-weight: 500;
  line-height: var(--lh-sub);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
  white-space: nowrap;
  transition: opacity 0.3s;
}
.tt td.tt-no {
  min-width: 120px;
  font-variant-numeric: tabular-nums;
}
.tt th:first-child {
  min-width: 120px;
}
.tt tbody > tr + tr > td {
  border-top: 1px solid var(--rule);
}
/* 값은 글자 자리를 바꾸지 않고 바탕만 덧댄다 */
.tt-val {
  display: inline-block;
  margin: 0 -9px;
  padding: 0 9px;
  border-radius: var(--r-sm);
}
.tt-val.tt-chg {
  color: var(--chg);
  background: var(--chg-bg);
  font-weight: 700;
}
.tt tr.tt-off {
  visibility: hidden;
}
.tt tr.tt-off > td {
  opacity: 0;
  transition: none;
}
.tt tr.tt-new > td {
  animation: tt-new 1.2s ease-out;
}
@keyframes tt-new {
  from {
    background-color: var(--band);
  }
  to {
    background-color: transparent;
  }
}
</style>
