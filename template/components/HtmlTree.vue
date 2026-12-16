<script setup lang="ts">
import { computed } from 'vue'
import { useSteps } from '../composables/useSteps'

/**
 * HTML 조각을 들여쓴 나무 모양으로 그린다. 태그 하나가 한 줄이다.
 *   <HtmlTree :html="'<ul><li>...</li></ul>'" :selectors="['li.song', 'li.song a']" />
 * selectors를 주면 상태 k에서 k번째 선택자에 맞는 태그의 줄에 띠를 그리고, 위에 선택자와 맞은 개수를 적는다.
 * 맞은 태그에 속한 줄은 그대로 두고 그 밖의 줄을 흐리게 한다. 마지막 상태는 처음과 같이 아무것도 강조하지 않는다.
 * 맞는 태그는 브라우저의 querySelectorAll로 찾는다.
 */
const props = withDefaults(defineProps<{
  html: string
  selectors?: string[]
  /** 상자 너비(px). 없으면 본문 왼쪽 단의 너비(--col-l) */
  width?: number | string
  /** 긴 문서용 작은 글자 */
  dense?: boolean
}>(), { selectors: () => [] })

interface Node {
  depth: number
  tag: string
  attrs: { name: string, value: string }[]
  text: string
  /** 같은 줄에서 닫는 태그까지 적는다 */
  closed: boolean
  el: Element
}

/** 닫는 태그가 없는 태그 */
const VOID = new Set(['area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'])

const doc = computed(() => new DOMParser().parseFromString(`<body>${props.html}</body>`, 'text/html'))

const nodes = computed(() => {
  const list: Node[] = []
  const walk = (el: Element, depth: number) => {
    // 태그 바로 아래의 글자만 이 줄에 적는다.
    const text = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent!.trim()).filter(Boolean).join(' ')
    const tag = el.tagName.toLowerCase()
    list.push({
      depth,
      tag,
      attrs: [...el.attributes].map(a => ({ name: a.name, value: a.value })),
      text,
      closed: el.children.length === 0 && !VOID.has(tag),
      el,
    })
    for (const c of el.children)
      walk(c, depth + 1)
  }
  for (const c of doc.value.body.children)
    walk(c, 0)
  return list
})

// 상태: 0 처음, 1..n 선택자, n+1 강조 없음
const n = computed(() => props.selectors.length)
const state = useSteps(() => n.value ? n.value + 2 : 1)
const active = computed(() => state.value >= 1 && state.value <= n.value ? state.value - 1 : -1)

/** 선택자마다 맞은 태그 */
const hits = computed(() => props.selectors.map((sel) => {
  try {
    return new Set<Element>(doc.value.body.querySelectorAll(sel))
  }
  catch {
    return new Set<Element>()
  }
}))

function lineClass(node: Node) {
  const set = hits.value[active.value]
  if (!set)
    return undefined
  if (set.has(node.el))
    return 'ht-hit'
  // 맞은 태그 안에 든 줄
  for (let p = node.el.parentElement; p; p = p.parentElement) {
    if (set.has(p))
      return 'ht-in'
  }
  return 'ht-dim'
}
</script>

<template>
  <div class="ht" :class="{ 'ht-dense': dense }" :style="width ? { width: `${width}px` } : undefined">
    <div v-if="n" class="ht-heads">
      <div v-for="(sel, k) in selectors" :key="k" class="ht-head" :class="{ 'ht-on': k === active }">
        <code class="ht-sel">{{ sel }}</code>
        <span class="ht-arrow">→</span>
        <span class="ht-count">{{ hits[k].size }}개</span>
      </div>
    </div>
    <div class="ht-box">
      <div v-for="(node, i) in nodes" :key="i" class="ht-line" :class="lineClass(node)">
        <span v-for="d in node.depth" :key="d" class="ht-guide" />
        <span class="ht-code"><span class="ht-p">&lt;</span><span class="ht-tag">{{ node.tag }}</span><template v-for="a in node.attrs" :key="a.name">{{ ' ' }}<span class="ht-attr">{{ a.name }}</span><span class="ht-p">=</span><span class="ht-val">"{{ a.value }}"</span></template><span class="ht-p">&gt;</span><span v-if="node.text" class="ht-text">{{ node.text }}</span><template v-if="node.closed"><span class="ht-p">&lt;/</span><span class="ht-tag">{{ node.tag }}</span><span class="ht-p">&gt;</span></template></span>
      </div>
    </div>
  </div>
</template>

<style>
.ht {
  font-family: var(--sans);
  font-weight: 500;
  --ht-fs: var(--fs-code);
  --ht-lh: var(--lh-code);
  width: var(--col-l, 664px);
}
.ht.ht-dense {
  --ht-fs: var(--fs-code-s);
  --ht-lh: var(--lh-code-s);
}
/* 선택자와 맞은 개수. 선택자마다 한 줄씩 같은 자리에 겹쳐 두고 지금 것만 보인다.
   앞 줄이 먼저 빠진 뒤에 새 줄이 나와서 두 줄의 글자가 겹쳐 보이지 않는다. */
.ht-heads {
  position: relative;
  height: 44px;
  margin-bottom: 14px;
}
.ht-head {
  position: absolute;
  left: 0;
  top: 0;
  display: flex;
  align-items: center;
  gap: 16px;
  height: 44px;
  opacity: 0;
  visibility: hidden;
  transition: opacity 0.12s, visibility 0s 0.12s;
}
.ht-head.ht-on {
  opacity: 1;
  visibility: visible;
  transition: opacity 0.25s 0.12s;
}
.ht .ht-sel {
  padding: 0 14px 0 12px;
  border-left: 4px solid var(--band-bar);
  border-radius: 0 var(--r-box) var(--r-box) 0;
  background: var(--band);
  color: var(--ink);
  font-family: var(--mono);
  font-size: var(--fs-code);
  font-weight: 700;
  line-height: 44px;
  white-space: pre;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.ht-arrow {
  color: var(--muted);
  font-family: var(--mono);
  font-size: var(--fs-code);
  line-height: 44px;
}
.ht-count {
  font-family: var(--sans);
  font-size: var(--fs-body);
  font-weight: 700;
  line-height: 44px;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.ht-box {
  padding: 12px 0;
  background: var(--code-bg);
  border: 1px solid var(--rule);
  border-radius: var(--r-box);
  overflow: hidden;
  font-family: var(--mono);
  font-size: var(--ht-fs);
  font-weight: 500;
  line-height: var(--ht-lh);
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.ht-line {
  display: flex;
  height: var(--ht-lh);
  padding: 0 24px 0 20px;
  border-left: 4px solid transparent;
  white-space: pre;
  transition: background-color 0.3s, border-color 0.3s;
}
.ht-line.ht-hit {
  background: var(--band);
  border-left-color: var(--band-bar);
}
/* 안쪽 단계마다 가는 세로선을 긋는다. 줄이 맞닿아 있어 위아래로 이어진다. */
.ht-guide {
  flex: none;
  width: 32px;
  height: 100%;
  box-shadow: inset 1px 0 0 var(--rule);
  margin-left: 7px;
  margin-right: -7px;
}
.ht-code {
  transition: opacity 0.3s;
}
.ht-line.ht-dim .ht-code {
  opacity: 0.3;
}
.ht-tag {
  color: var(--t-kw);
}
.ht-attr {
  color: var(--t-fn);
}
.ht-val {
  color: var(--t-str);
}
.ht-p {
  color: var(--t-op);
}
.ht-text {
  color: var(--ink);
  font-family: var(--mono);
}
</style>
