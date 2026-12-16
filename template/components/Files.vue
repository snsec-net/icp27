<script setup lang="ts">
import type { Tok } from '../composables/pyTokens'
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { offsetWithin } from '../composables/offsetWithin'
import { loadPyTokenizer, tokenizePython } from '../composables/pyTokens'
import { useSteps } from '../composables/useSteps'

/**
 * 여러 파일을 나란히 놓고, 한 파일의 줄에서 다른 파일의 줄로 화살표를 긋는다.
 *   <Files :files="[{ name: 'main.py', code: '...' }, { name: 'calc.py', code: '...' }]"
 *          :tree="['project/', '  calc.py', '  main.py']"
 *          :links="[{ from: [0, 1], to: [1, 0], label: 'import' }]" step :output="'5\n4'" />
 * links의 자리는 [파일 번호(0부터), 줄 번호(1부터)]이다. 줄 번호 0은 파일 이름 탭을 가리킨다.
 * 화살표는 이웃한 두 파일 사이의 빈 자리에 그린다.
 */
interface FileItem { name: string, code: string }
interface Link { from: [number, number], to: [number, number], label?: string }

const props = withDefaults(defineProps<{
  files: FileItem[]
  /** 폴더 구조. 두 칸 들여쓰기가 한 단계이고, /로 끝나면 폴더이다. */
  tree?: string[]
  links?: Link[]
  /** 클릭마다 화살표를 하나씩 보인다 */
  step?: boolean
  /** 실행 결과. 주면 파일 아래에 출력 상자를 둔다. */
  output?: string
}>(), { links: () => [], step: false })

// 상태 k는 k번째 화살표까지 나온 모습이다.
const state = useSteps(() => props.step ? props.links.length + 1 : 1)
const shown = (k: number) => !props.step || k < state.value
const current = (k: number) => !props.step || k === state.value - 1

// ---- 코드 색칠. 문법을 불러오기 전에는 색 없이 그린다.
const ready = ref(false)
const tokens = computed<Tok[][][]>(() => props.files.map((f) => {
  const code = f.code.replace(/\n$/, '')
  return tokenizePython(code) ?? code.split('\n').map(t => [{ t, c: 'id' }])
}))

// ---- 폴더 구조
const treeRows = computed(() => {
  const items = (props.tree ?? []).map((line) => {
    const raw = line.trim()
    return { depth: Math.round(/^ */.exec(line)![0].length / 2), dir: raw.endsWith('/'), name: raw.replace(/\/$/, '') }
  })
  return items.map((it, i) => {
    // 단계마다 이어지는 세로선(bar), 갈림(tee), 마지막 갈림(end)을 정한다.
    const guides: string[] = []
    for (let j = 1; j <= it.depth; j++) {
      let more = false
      for (let k = i + 1; k < items.length && items[k].depth >= j; k++) {
        if (items[k].depth === j) {
          more = true
          break
        }
      }
      guides.push(j === it.depth ? (more ? 'tee' : 'end') : (more ? 'bar' : 'none'))
    }
    return { ...it, guides }
  })
})

// ---- 격자: [폴더 구조] 파일 (사이) 파일 ...
const hasTree = computed(() => treeRows.value.length > 0)
const fileCol = (i: number) => (hasTree.value ? 2 : 1) + i * 2
const columns = computed(() => `${hasTree.value ? 'max-content ' : ''}${props.files.map(() => 'max-content').join(' auto ')}`)
/** 파일 i와 i+1 사이를 지나는 화살표의 꼬리표. 사이 칸의 너비를 정한다. */
function labelsAt(i: number) {
  return props.links.filter(l => Math.min(l.from[0], l.to[0]) === i).map(l => l.label ?? '')
}

/** 파일마다 띠를 그릴 줄 */
const bands = computed(() => props.files.map((_, fi) => {
  const out: { line: number, link: number }[] = []
  props.links.forEach((l, k) => {
    for (const [f, line] of [l.from, l.to]) {
      if (f === fi && line > 0)
        out.push({ line, link: k })
    }
  })
  return out
}))

// ---- 화살표. 줄과 상자의 자리를 재어 겹쳐 그린다.
const root = ref<HTMLElement>()
const geo = reactive<{ x1: number, y1: number, x2: number, y2: number, dir: number, ok: boolean }[]>([])
const tabs = reactive<{ x: number, y: number, w: number, h: number, link: number }[]>([])
const size = reactive({ w: 0, h: 0 })

function measure() {
  const el = root.value
  if (!el)
    return
  size.w = el.offsetWidth
  size.h = el.offsetHeight
  tabs.length = 0
  const anchor = ([fi, line]: [number, number], k: number) => {
    const box = el.querySelector<HTMLElement>(`[data-file="${fi}"] .cb`)
    // 줄 번호 0은 이름 탭이다. 탭은 상자의 첫 요소이다.
    const target = line > 0
      ? box?.querySelector<HTMLElement>(`[data-line="${line}"]`)
      : (box?.querySelector<HTMLElement>('.cb-tab') ?? box?.firstElementChild as HTMLElement | null)
    if (!box || !target)
      return undefined
    const b = offsetWithin(box, el)
    const t = offsetWithin(target, el)
    if (line === 0)
      tabs.push({ x: t.x, y: t.y, w: target.offsetWidth, h: target.offsetHeight, link: k })
    return { left: b.x, right: b.x + box.offsetWidth, y: t.y + target.offsetHeight / 2 }
  }
  geo.length = props.links.length
  props.links.forEach((l, k) => {
    const a = anchor(l.from, k)
    const b = anchor(l.to, k)
    const g = geo[k] ?? (geo[k] = { x1: 0, y1: 0, x2: 0, y2: 0, dir: 1, ok: false })
    if (!a || !b) {
      g.ok = false
      return
    }
    g.dir = l.to[0] >= l.from[0] ? 1 : -1
    g.x1 = g.dir > 0 ? a.right + 7 : a.left - 7
    g.x2 = g.dir > 0 ? b.left - 5 : b.right + 5
    g.y1 = a.y
    g.y2 = b.y
    g.ok = true
  })
}

/** 가로로 나가서 가로로 들어가는 S자 곡선. 끝은 화살촉 밑변까지만 긋는다. */
function curve(g: { x1: number, y1: number, x2: number, y2: number, dir: number }) {
  const end = g.x2 - g.dir * 9
  const mid = (g.x1 + end) / 2
  return `M${g.x1} ${g.y1}C${mid} ${g.y1} ${mid} ${g.y2} ${end} ${g.y2}`
}
function head(g: { x2: number, y2: number, dir: number }) {
  const back = g.x2 - g.dir * 12
  return `M${g.x2} ${g.y2}L${back} ${g.y2 - 6.5}L${back} ${g.y2 + 6.5}Z`
}

let ro: ResizeObserver | undefined
let giveUp: ReturnType<typeof setTimeout> | undefined
onMounted(() => {
  measure()
  document.fonts?.ready.then(measure)
  if (root.value && typeof ResizeObserver !== 'undefined') {
    ro = new ResizeObserver(measure)
    ro.observe(root.value)
  }
  // 색칠을 기다리느라 내보내기가 멈추지 않게, 문법을 못 불러와도 얼마 뒤에는 기다림을 푼다.
  loadPyTokenizer().catch(() => {}).finally(() => (ready.value = true))
  giveUp = setTimeout(() => (ready.value = true), 8000)
})
onUnmounted(() => {
  ro?.disconnect()
  clearTimeout(giveUp)
})
watch([tokens, () => props.links, () => props.tree, () => props.output], measure, { flush: 'post', deep: true })
</script>

<template>
  <div
    ref="root" class="fs" :class="{ 'fs-linked': links.length > 0 }"
    :style="{ gridTemplateColumns: columns }" :data-slidev-export-pending="ready ? undefined : ''"
  >
    <div v-if="hasTree" class="fs-tree" :style="{ gridColumn: 1 }">
      <div v-for="(r, i) in treeRows" :key="i" class="fs-node" :class="{ 'fs-dir': r.dir }">
        <span v-for="(g, j) in r.guides" :key="j" class="fs-guide" :class="`fs-${g}`" />
        <svg v-if="r.dir" class="fs-ico" viewBox="0 0 20 20" aria-hidden="true"><path d="M2 5.2c0-.9.7-1.6 1.6-1.6h4l1.9 2.1h6.9c.9 0 1.6.7 1.6 1.6v7.5c0 .9-.7 1.6-1.6 1.6H3.6c-.9 0-1.6-.7-1.6-1.6z" /></svg>
        <svg v-else class="fs-ico" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 2.4h6.6l3.6 3.6v11.6H5z M11.4 2.4v3.8h3.8" /></svg>
        <span class="fs-name">{{ r.name }}</span>
      </div>
    </div>
    <template v-for="(f, i) in files" :key="i">
      <div class="fs-file" :data-file="i" :style="{ gridColumn: fileCol(i) }">
        <CodeBox :lines="tokens[i]" :file="f.name">
          <template #overlay>
            <div
              v-for="(b, k) in bands[i]" :key="k" class="fs-band"
              :class="{ 'fs-on': shown(b.link) && current(b.link) }" :style="{ '--fs-line': b.line }"
            />
          </template>
        </CodeBox>
      </div>
      <!-- 사이 칸의 너비는 가장 긴 꼬리표에 맞춘다. -->
      <div v-if="i < files.length - 1" class="fs-gap" :style="{ gridColumn: fileCol(i) + 1 }">
        <span v-for="(t, k) in labelsAt(i)" :key="k" class="fs-label">{{ t }}</span>
      </div>
    </template>
    <OutputBox
      v-if="output != null" class="fs-out" :text="output"
      :style="{ gridColumn: `${fileCol(0)} / ${fileCol(files.length - 1) + 1}` }"
    />
    <div
      v-for="(t, k) in tabs" :key="`tab-${k}`" class="fs-tabring" :class="{ 'fs-on': shown(t.link) && current(t.link) }"
      :style="{ left: `${t.x}px`, top: `${t.y}px`, width: `${t.w}px`, height: `${t.h}px` }"
    />
    <svg class="fs-links" :width="size.w" :height="size.h" :viewBox="`0 0 ${size.w} ${size.h}`" aria-hidden="true">
      <g v-for="(g, k) in geo" :key="k" class="fs-link" :class="{ 'fs-on': g.ok && shown(k), 'fs-past': !current(k) }">
        <path class="fs-line" :d="curve(g)" />
        <circle class="fs-dot" :cx="g.x1" :cy="g.y1" r="4.5" />
        <path class="fs-head" :d="head(g)" />
      </g>
    </svg>
    <template v-for="(g, k) in geo" :key="`label-${k}`">
      <span
        v-if="links[k]?.label" class="fs-label fs-tag" :class="{ 'fs-on': g.ok && shown(k), 'fs-past': !current(k) }"
        :style="{ left: `${(g.x1 + g.x2) / 2}px`, top: `${(g.y1 + g.y2) / 2}px` }"
      >{{ links[k].label }}</span>
    </template>
  </div>
</template>

<style>
.fs {
  position: relative;
  font-family: var(--sans);
  font-weight: 500;
  display: grid;
  grid-template-rows: auto auto;
  justify-content: start;
  align-items: stretch;
}
/* ---- 폴더 구조 */
.fs-tree {
  grid-row: 1 / span 2;
  align-self: start;
  margin-right: 28px;
  padding: 12px 20px 12px 16px;
  background: var(--paper);
  border: 1px solid var(--rule);
  border-radius: var(--r-box);
}
.fs-node {
  display: flex;
  align-items: center;
  height: var(--lh-code-s);
  font-family: var(--mono);
  font-size: var(--fs-small);
  font-weight: 500;
  line-height: var(--lh-code-s);
  color: var(--ink);
  white-space: nowrap;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.fs-node.fs-dir {
  font-weight: 700;
}
.fs-ico {
  flex: none;
  width: 20px;
  height: 20px;
  margin-right: 8px;
  fill: var(--paper);
  stroke: var(--muted);
  stroke-width: 1.4;
  stroke-linejoin: round;
}
.fs-dir > .fs-ico {
  fill: var(--accent-soft);
  stroke: var(--accent);
}
/* 가지 선: 부모 아이콘의 가운데에서 내려와 이름 쪽으로 꺾인다. */
.fs-guide {
  position: relative;
  flex: none;
  width: 24px;
  height: 100%;
}
.fs-guide::before,
.fs-guide::after {
  content: '';
  position: absolute;
  background: var(--faint);
}
.fs-guide.fs-bar::before,
.fs-guide.fs-tee::before {
  left: 9px;
  top: 0;
  bottom: 0;
  width: 1.5px;
}
.fs-guide.fs-end::before {
  left: 9px;
  top: 0;
  height: 50%;
  width: 1.5px;
}
.fs-guide.fs-tee::after,
.fs-guide.fs-end::after {
  left: 9px;
  top: calc(50% - 0.75px);
  width: 11px;
  height: 1.5px;
}
/* ---- 파일 */
.fs-file {
  grid-row: 1;
  display: flex;
  min-width: 320px;
}
.fs-file > .cb {
  flex: 1;
}
/* 가장 긴 줄과 오른쪽 테두리 사이를 띄운다. */
.fs .cb-code {
  padding-right: 28px;
}
.fs-gap {
  grid-row: 1;
  display: flex;
  flex-direction: column;
  min-width: 24px;
  height: 0;
  overflow: hidden;
}
.fs.fs-linked .fs-gap {
  min-width: 88px;
}
/* 꼬리표 양옆에 선이 보일 자리를 남긴다. */
.fs-gap > .fs-label {
  margin: 0 36px;
}
.fs-out {
  grid-row: 2;
  margin-top: 16px;
}
.fs .fs-out {
  min-height: 0;
}
/* 이어진 줄의 띠. CodeBox가 내보내는 줄 높이와 여백 변수로 자리를 잡는다. */
.fs-band {
  position: absolute;
  z-index: -1;
  left: 0;
  right: 0;
  top: calc(var(--cb-pad, 12px) + (var(--fs-line) - 1) * var(--cb-lh, 38px));
  height: var(--cb-lh, 38px);
  background: var(--accent-soft);
  border-left: 4px solid var(--accent);
  opacity: 0;
  transition: opacity 0.35s;
}
.fs-band.fs-on {
  opacity: 1;
}
/* 파일 전체를 가리킬 때는 이름 탭에 테를 두른다. */
.fs-tabring {
  position: absolute;
  box-sizing: border-box;
  border: 2px solid var(--accent);
  border-radius: var(--r-box) 0 var(--r-box) 0;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.35s;
}
.fs-tabring.fs-on {
  opacity: 1;
}
/* ---- 화살표 */
.fs-links {
  position: absolute;
  left: 0;
  top: 0;
  overflow: visible;
  pointer-events: none;
}
.fs-link {
  opacity: 0;
  transition: opacity 0.35s;
}
.fs-link.fs-on {
  opacity: 1;
}
.fs-link.fs-on.fs-past {
  opacity: 0.3;
}
.fs-line {
  fill: none;
  stroke: var(--accent);
  stroke-width: 2.5;
  stroke-linecap: round;
}
.fs-dot,
.fs-head {
  fill: var(--accent);
}
.fs-label {
  padding: 0 10px;
  border: 1.5px solid var(--accent);
  border-radius: var(--r-tag);
  background: var(--paper);
  color: var(--accent);
  font-family: var(--sans);
  font-size: var(--fs-small);
  font-weight: 700;
  line-height: 28px;
  white-space: nowrap;
}
.fs-tag {
  position: absolute;
  transform: translate(-50%, -50%);
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.35s;
}
.fs-tag.fs-on {
  opacity: 1;
}
/* 지난 화살표의 꼬리표는 선과 같은 만큼 옅게 한다. 바탕은 불투명하게 두어 선을 가린다. */
.fs-tag.fs-on.fs-past {
  border-color: color-mix(in srgb, var(--accent) 30%, var(--paper));
  color: color-mix(in srgb, var(--accent) 30%, var(--paper));
}
</style>
