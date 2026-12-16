<script setup lang="ts">
import { computed } from 'vue'
import { deckData } from '../composables/deckData'
import { useSteps } from '../composables/useSteps'

interface Pane { name: string, label: string, tone?: 'bad' | 'good' }

const props = withDefaults(defineProps<{
  /** name은 data/<name>.json */
  panes: Pane[]
  /** 칸마다 실행 결과를 아래에 둠 */
  output?: boolean
  /** 첫 칸과 다른 줄에 띠를 그림 */
  diff?: boolean
  /** 둘째 칸부터 클릭마다 하나씩 보임 */
  step?: boolean
  /** 긴 코드용 작은 크기. 적지 않으면 칸이 셋 이상일 때 켠다. */
  dense?: boolean
}>(), {
  output: true,
  diff: true,
  step: false,
  dense: undefined,
})

const TAGS = { bad: '고칠 코드', good: '고친 코드' }

const state = useSteps(() => props.step ? props.panes.length : 1)
/** 첫 칸의 띠는 견줄 둘째 칸이 나온 뒤에 그린다. */
const banded = (k: number) => !props.step || k > 0 || state.value >= 1
/** 칸이 셋이면 코드를 작은 크기로 그린다. */
const isDense = computed(() => props.dense ?? props.panes.length >= 3)

/** a의 줄 가운데 b에 짝이 없는 줄(0부터). 줄 단위 LCS로 짝을 찾는다. */
function unmatched(a: string[], b: string[]) {
  const n = a.length
  const m = b.length
  const L = Array.from({ length: n + 1 }, () => Array.from<number>({ length: m + 1 }).fill(0))
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--)
      L[i][j] = a[i] === b[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1])
  }
  const out: number[] = []
  let i = 0
  let j = 0
  while (i < n && j < m) {
    if (a[i] === b[j]) {
      i++
      j++
    }
    else if (L[i + 1][j] >= L[i][j + 1]) {
      out.push(i++)
    }
    else {
      j++
    }
  }
  while (i < n)
    out.push(i++)
  // 빈 줄은 표시하지 않는다.
  return out.filter(k => a[k] !== '')
}

const items = computed(() => {
  const loaded = props.panes.map((p) => {
    const data = deckData(`${p.name}.json`)
    if (!data)
      throw new Error(`Compare: data/${p.name}.json이 없다`)
    return {
      ...p,
      data,
      text: (data.source as string).replace(/\n$/, '').split('\n').map(s => s.trim()),
      out: data.steps[data.steps.length - 1].stdout as string,
    }
  })
  return loaded.map((it, k) => {
    // 첫 칸은 둘째 칸과, 나머지는 첫 칸과 견준다.
    const other = loaded[k === 0 ? 1 : 0]
    return { ...it, changed: props.diff && other ? unmatched(it.text, other.text) : [] }
  })
})
</script>

<template>
  <div class="cp" :style="{ gridTemplateColumns: `repeat(${panes.length}, minmax(0, 1fr))` }">
    <template v-for="(it, k) in items" :key="k">
      <div class="cp-label" :class="{ 'cp-off': step && k > state }" :style="{ gridColumn: k + 1 }">
        <span v-if="it.tone" class="cp-tag" :class="it.tone">{{ TAGS[it.tone] }}</span>
        <span>{{ it.label }}</span>
      </div>
      <CodeBox
        class="cp-code" :class="{ 'cp-off': step && k > state }" :style="{ gridColumn: k + 1 }"
        :lines="it.data.tokens" :file="it.data.file" :dense="isDense"
      >
        <!-- 다른 줄의 띠. 자리는 CodeBox가 내보낸 줄 높이와 여백 변수로 잡는다. -->
        <template #overlay>
          <div
            v-for="ln in it.changed" :key="ln" class="cp-band" :class="{ on: banded(k) }"
            :style="{ '--cp-ln': ln }"
          />
        </template>
      </CodeBox>
      <OutputBox
        v-if="output" class="cp-out" :class="{ 'cp-off': step && k > state }" :style="{ gridColumn: k + 1 }"
        :text="it.out"
      />
    </template>
  </div>
</template>

<style>
/* 꼬리표, 코드, 출력을 한 격자에 놓아 칸끼리 높이를 맞춘다. */
.cp {
  display: grid;
  grid-template-rows: auto auto auto;
  column-gap: var(--col-gap);
}
/* 앞뒤에 글이 오면 사이를 띄운다. */
.cp:not(:last-child) {
  margin-bottom: 20px;
}
ul + .cp,
ol + .cp,
p + .cp {
  margin-top: 20px;
}
.cp-label {
  grid-row: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: var(--lh-small);
}
.cp-tag {
  padding: 0 8px;
  border-radius: var(--r-sm);
  font-size: var(--fs-label);
  line-height: var(--lh-label);
}
.cp-tag.bad {
  background: #fef2f2;
  color: #b91c1c;
}
.cp-tag.good {
  background: #dcfce7;
  color: #166534;
}
.cp-code {
  grid-row: 2;
}
.cp-out {
  grid-row: 3;
  margin-top: 16px;
}
.cp .cp-out {
  min-height: 0;
}
.cp-label,
.cp-code,
.cp-out {
  transition: opacity 0.35s;
}
/* 아직 나오지 않은 칸. 자리는 처음부터 차지한다. */
.cp .cp-off {
  opacity: 0;
  visibility: hidden;
}
/* --cp-ln은 줄 번호(0부터), --cb-pad와 --cb-lh는 CodeBox의 변수 */
.cp-band {
  position: absolute;
  z-index: -1;
  left: 0;
  right: 0;
  top: calc(var(--cb-pad) + var(--cp-ln) * var(--cb-lh));
  height: var(--cb-lh);
  background: #e8edf4;
  border-left: 4px solid var(--accent);
  opacity: 0;
  transition: opacity 0.35s;
}
.cp-band.on {
  opacity: 1;
}
</style>
