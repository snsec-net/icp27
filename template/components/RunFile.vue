<script setup lang="ts">
import type { FileOut } from '../composables/pyRunner'
import { computed, ref, watch } from 'vue'
import { elideLabel, elideRows } from '../composables/elide'
import { splitSpaces } from '../composables/spaces'

/**
 * 프로그램이 만들거나 바꾼 파일 하나의 내용. 출력 상자 안에 밝은 종이로 놓인다 (RunCode의 결과 파일 탭).
 * 글은 줄마다, 그림은 그림으로 보인다. 바뀐 파일은 before를 주면 달라진 줄에 바탕색을 칠한다.
 */
const props = defineProps<{
  file: FileOut
  /** 공백을 ␣로 표시 */
  spaces?: boolean
  /** 긴 내용 줄이기: [앞, 끝]. 정적인 모습에만 적용한다. */
  elide?: number[]
  /** 페이지에서 실행한 결과: 줄이지 않고, 넘치면 상자 안에서 굴린다 */
  live?: boolean
  /** 실행 전의 내용 */
  before?: string
}>()

const TYPES: Record<string, string> = { png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', gif: 'image/gif', webp: 'image/webp' }

/** 그림의 주소. 빌드 때 만든 그림은 public/rec 아래의 파일이고, 페이지에서 실행해 만든 그림은 내용을 바로 싣는다. */
const src = computed(() => {
  const f = props.file
  if (f.image)
    return `${import.meta.env.BASE_URL}${f.image}`
  const type = TYPES[f.name.split('.').pop()!.toLowerCase()]
  return f.b64 && type ? `data:${type};base64,${f.b64}` : undefined
})

// 그림을 다 불러온 뒤에 내보낸다.
const loading = ref(false)
watch(src, v => (loading.value = !!v), { immediate: true })

const note = computed(() => {
  const f = props.file
  if (f.change === 'deleted')
    return '삭제된 파일'
  if (f.text == null)
    return `글이 아닌 파일 (${(f.size ?? 0).toLocaleString()}바이트)`
  return f.text === '' ? '빈 파일' : ''
})

function split(s: string) {
  const t = s.replace(/\n$/, '')
  return t === '' ? [] : t.split('\n')
}

interface Row { key: string | number, text: string, add: boolean, gap?: string }

const rows = computed<Row[]>(() => {
  const lines = split(props.file.text ?? '')
  // 앞뒤로 처음 내용과 같은 줄을 빼고 남는 가운데가 달라진 줄이다.
  let from = lines.length
  let to = lines.length
  if (props.before != null && props.file.change === 'changed') {
    const old = split(props.before)
    from = 0
    while (from < lines.length && from < old.length && lines[from] === old[from])
      from++
    let tail = 0
    while (tail < lines.length - from && tail < old.length - from && lines[lines.length - 1 - tail] === old[old.length - 1 - tail])
      tail++
    to = lines.length - tail
  }
  const body = lines.map((text, i) => ({ key: i, text: text || ' ', add: i >= from && i < to }))
  const cut = elideRows(body, props.live ? undefined : props.elide)
  return cut.hidden
    ? [...cut.head, { key: 'gap', text: '', add: false, gap: elideLabel(cut.hidden) }, ...cut.tail]
    : body
})
</script>

<template>
  <div class="rf" :class="{ 'rf-live': live }" :data-slidev-export-pending="loading ? '' : undefined">
    <img v-if="src" class="rf-img" :src="src" :alt="file.name" @load="loading = false" @error="loading = false">
    <div v-else-if="note" class="rf-note">
      {{ note }}
    </div>
    <template v-else>
      <div v-for="r in rows" :key="r.key" class="rf-line" :class="{ 'rf-add': r.add, 'rf-gap': r.gap }">
        <template v-if="r.gap">{{ r.gap }}</template><template v-for="(pc, j) in (r.gap ? [] : splitSpaces(r.text, spaces ? 'all' : undefined))" :key="j"><span v-if="pc.sp" class="sp">␣</span><template v-else>{{ pc.t }}</template></template>
      </div>
      <div v-if="file.cut" class="rf-note">
        뒷부분 생략
      </div>
    </template>
  </div>
</template>

<style>
/*
 * 어두운 출력 상자 안의 밝은 종이. 글의 왼쪽 끝은 출력 줄과 같은 자리에 온다 (상자 여백 18px = 바깥 여백 10px + 안 여백 8px).
 * 글 크기와 줄 높이는 출력과 같다.
 */
.rf {
  /* 높이 제한(--ob-max)은 줄 높이의 배수이다. 안 여백을 빼고 글에만 걸리게 한다. */
  box-sizing: content-box;
  margin: 6px -8px -4px;
  padding: 6px 8px;
  border-radius: var(--r-sm);
  background: var(--paper);
  color: var(--ink);
  font-family: var(--mono);
  font-size: var(--fs-out);
  font-weight: 500;
  line-height: var(--lh-out);
  white-space: pre;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
  overflow: hidden;
}
/* 실행한 결과는 다 싣고, RunCode가 잰 높이(--ob-max)를 넘으면 안에서 굴린다. */
.rf.rf-live {
  max-height: var(--ob-max, calc(4 * var(--lh-out)));
  overflow-y: auto;
  white-space: pre-wrap;
  word-break: break-all;
  scrollbar-width: thin;
  scrollbar-color: var(--lnum) transparent;
}
/* 달라진 줄. 종이의 좌우 끝까지 칠한다. */
.rf-line.rf-add {
  margin: 0 -8px;
  padding: 0 8px;
  background: var(--chg-bg);
}
.rf-line.rf-gap,
.rf-note {
  font-family: var(--sans);
  font-size: var(--fs-small);
  color: var(--muted);
  white-space: normal;
}
.rf-img {
  display: block;
  max-width: 100%;
  max-height: var(--ob-max, 300px);
  margin: 0 auto;
}
/* 출력 상자 안의 ␣는 어두운 바탕용 색이다. 종이 위에서는 밝은 바탕용 색으로 되돌린다. */
.ob .rf .sp {
  color: var(--sp);
}
</style>
