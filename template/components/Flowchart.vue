<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

interface FlowNode {
  kind: 'process' | 'io' | 'decision' | 'loop'
  line: number
  text: string
  /** text가 그 줄에서 놓인 [시작, 끝) 칸 */
  cols?: [number, number]
  then?: FlowNode[]
  else?: FlowNode[]
  elif?: boolean
  body?: FlowNode[]
  loop?: 'for' | 'while'
  test?: string
}
interface Tok { t: string, c: string }

const props = withDefaults(defineProps<{
  /** tools/flow.py의 결과 */
  flow: { nodes: FlowNode[] }
  width: number
  height: number
  /** 지금 실행한 줄 */
  active?: number | null
  /** 지금까지 실행한 줄 (실행한 순서대로) */
  visited?: number[]
  /** 실행이 끝났다. 마지막 마디에서 '끝'까지도 지나온 길로 그린다 */
  done?: boolean
  /** 줄마다의 토큰 (data/<name>.json의 tokens). 주면 마디 글자를 코드와 같은 색으로 칠한다 */
  tokens?: Tok[][]
  /** for 문 마디의 두 출구에 적을 말 */
  forLabels?: [string, string]
}>(), {
  active: null,
  visited: () => [],
  done: false,
  forLabels: () => ['반복', '종료'],
})

// 마디 글자 크기의 범위. 그림이 상자에 들어가는 가장 큰 크기를 고른다.
// 가장 작은 크기는 읽는 글의 하한(--fs-small, 20px)과 같다. 그래도 넘치면 전체를 줄이고 콘솔에 알린다.
const FS_MAX = 22
const FS_MIN = 20
const GAP_MIN = 16
const MARGIN = 3

type Pt = [number, number]
interface Shape { id: string, kind: string, line: number | null, text: string, cols?: [number, number], x: number, y: number, w: number, h: number }
interface Label { text: string, x: number, y: number, sans: boolean, above: boolean }
interface Wire { from: string, to: string, pts: Pt[], arrow: boolean, label?: Label }
/** 그림 조각. 들어오는 점이 (0, 0), 나가는 점이 (0, h)이고 좌우로 l, r만큼 차지한다. */
interface Frag { l: number, r: number, h: number, shapes: Shape[], wires: Wire[], entry: string, exit: string }

// 글자 너비는 canvas로 잰다. 글꼴을 불러온 뒤 다시 잰다.
const svg = ref<SVGSVGElement>()
const tick = ref(0)
let ctx: CanvasRenderingContext2D | null = null
let mono = 'monospace'
let sans = 'sans-serif'

function textW(text: string, fs: number, kind: 'mono' | 'sans' = 'mono', weight = 500) {
  if (!ctx) {
    // 재기 전의 어림값: 코드 글꼴의 로마자는 0.6em, 한글은 0.92em
    let em = 0
    for (const ch of text)
      em += ch.charCodeAt(0) < 0x2E80 ? (kind === 'mono' ? 0.6 : 0.56) : 0.92
    return em * fs
  }
  ctx.font = `${weight} ${fs}px ${kind === 'mono' ? mono : sans}`
  return ctx.measureText(text).width
}

/**
 * 글자가 세로 가운데에서 위아래로 차지하는 높이 중 큰 쪽. 대괄호나 g, p처럼 길게 뻗는 글자가 있으면 커진다.
 * 가운데 맞춤(dominant-baseline: central)에서 기준선은 가운데보다 0.36em 아래에 있다.
 */
function inkHalf(text: string, fs: number) {
  if (!ctx)
    return 0.45 * fs
  ctx.font = `500 ${fs}px ${mono}`
  const m = ctx.measureText(text)
  return Math.max(m.actualBoundingBoxAscent - 0.36 * fs, m.actualBoundingBoxDescent + 0.36 * fs, 0.3 * fs)
}

onMounted(() => {
  const css = getComputedStyle(svg.value!)
  mono = css.getPropertyValue('--mono').trim() || mono
  sans = css.getPropertyValue('--sans').trim() || sans
  ctx = document.createElement('canvas').getContext('2d')
  tick.value++
  const again = () => tick.value++
  document.fonts?.ready.then(again)
  // canvas만 쓰는 글꼴 굵기는 화면에 없을 수 있어 따로 불러온다.
  Promise.all([`500 20px ${mono}`, `700 20px ${mono}`, `700 20px ${sans}`].map(f => document.fonts?.load(f, '가a'))).then(again, again)
})

function shift(f: Frag, dx: number, dy: number) {
  for (const s of f.shapes) {
    s.x += dx
    s.y += dy
  }
  for (const w of f.wires) {
    for (const p of w.pts) {
      p[0] += dx
      p[1] += dy
    }
    if (w.label) {
      w.label.x += dx
      w.label.y += dy
    }
  }
  return f
}

/** 글자 크기 fs, 세로 간격 gap으로 전체를 배치한다. */
function layout(fs: number, gap: number): Frag {
  let count = 0
  const nodeH = Math.round(fs * 1.75)
  const termH = Math.round(fs * 1.6)
  const decH = Math.round(fs * 2.5)
  const padX = Math.round(fs * 0.62)
  const lfs = labelSize(fs)
  const lane = Math.round(fs * 1.1) // 돌아가는 선과 마디 사이
  const gapX = Math.round(fs * 0.75) // 옆 가지와의 사이
  const turn = Math.max(14, Math.round(gap * 0.55)) // 합류선, 되돌아가는 선까지의 세로 거리
  // 말을 적는 출구 아래의 세로 간격. 마름모는 아래가 뾰족해 말이 바짝 붙어도 되고, 육각형은 아래가 평평해 더 띄운다.
  const drop = Math.max(gap, lfs + 8)
  const dropFlat = Math.max(gap, lfs + 16)
  const [forBody, forExit] = props.forLabels
  /** 마름모 옆으로 나가는 선에 말을 적을 자리 */
  const room = (text: string, isSans: boolean) => textW(text, lfs, isSans ? 'sans' : 'mono', 700) + 14

  const blank = (): Frag => ({ l: 0, r: 0, h: 0, shapes: [], wires: [], entry: '', exit: '' })
  const add = (out: Frag, f: Frag) => {
    out.shapes.push(...f.shapes)
    out.wires.push(...f.wires)
  }
  /** 마름모의 너비. 글자가 차지하는 상자의 네 귀가 변에 닿지 않게 잡는다. */
  const decW = (text: string) => Math.round((textW(text, fs) + 20) / (1 - 2 * inkHalf(text, fs) / decH))
  const label = (text: string, x: number, y: number, above: boolean, isSans = false): Label => ({ text, x, y, sans: isSans, above })

  function simple(kind: string, line: number | null, text: string, cols?: [number, number], id = `n${count++}`): Frag {
    const skew = Math.round(nodeH * 0.25)
    const w = kind === 'start' || kind === 'end'
      ? Math.max(textW(text, fs, 'sans', 700) + 2 * padX + 12, fs * 4.4)
      : Math.max(textW(text, fs) + 2 * padX + (kind === 'io' ? 2 * skew : 0), fs * 4)
    const h = kind === 'start' || kind === 'end' ? termH : nodeH
    return { l: w / 2, r: w / 2, h, shapes: [{ id, kind, line, text, cols, x: 0, y: 0, w, h }], wires: [], entry: `${id}:in`, exit: `${id}:out` }
  }

  /** 위에서 아래로 차례로 잇는다. */
  function seq(list: Frag[]): Frag {
    const out = blank()
    let y = 0
    list.forEach((f, i) => {
      if (i)
        out.wires.push({ from: list[i - 1].exit, to: f.entry, pts: [[0, y - gap], [0, y]], arrow: true })
      add(out, shift(f, 0, y))
      out.l = Math.max(out.l, f.l)
      out.r = Math.max(out.r, f.r)
      y += f.h + gap
    })
    out.h = y - gap
    out.entry = list[0].entry
    out.exit = list[list.length - 1].exit
    return out
  }

  const block = (nodes: FlowNode[] | undefined) => nodes?.length ? seq(nodes.map(one)) : null
  const one = (node: FlowNode): Frag => node.kind === 'decision'
    ? decision(node)
    : node.kind === 'loop' ? loop(node) : simple(node.kind, node.line, node.text, node.cols)

  /**
   * if-elif-else. True 가지는 마름모 아래에, False 가지는 오른쪽에 둔다.
   * elif는 한 칸 아래, 한 칸 오른쪽으로 내려가고, 모든 가지가 맨 아래의 합류선 하나로 모인다.
   */
  function decision(first: FlowNode): Frag {
    const chain = [first]
    let tail = first.else ?? []
    while (tail.length === 1 && tail[0].kind === 'decision') {
      chain.push(tail[0])
      tail = tail[0].else ?? []
    }
    const out = blank()
    const cols: { x: number, bottom: number, exit: string }[] = []
    let prev: { id: string, x: number, y: number, w: number, r: number } | null = null
    const falseWire = (p: NonNullable<typeof prev>, to: string, pts: Pt[], arrow: boolean): Wire => ({
      from: `${p.id}:F`,
      to,
      pts: [[p.x + p.w / 2, p.y + decH / 2], ...pts],
      arrow,
      label: label('False', p.x + p.w / 2 + 6, p.y + decH / 2 - 7, true),
    })
    for (const d of chain) {
      const id = `n${count++}`
      const w = decW(d.text)
      const body = block(d.then)!
      let x = 0
      let y = 0
      if (prev) {
        x = prev.x + Math.max(prev.w / 2 + room('False', false), prev.r + gapX + Math.max(w / 2, body.l))
        y = prev.y + decH + drop
        out.wires.push(falseWire(prev, `${id}:in`, [[x, prev.y + decH / 2], [x, y]], true))
      }
      else {
        out.entry = `${id}:in`
        out.l = Math.max(w / 2, body.l)
      }
      out.shapes.push({ id, kind: 'decision', line: d.line, text: d.text, cols: d.cols, x, y, w, h: decH })
      const top = y + decH + drop
      out.wires.push({ from: `${id}:T`, to: body.entry, pts: [[x, y + decH], [x, top]], arrow: true, label: label('True', x + 9, y + decH + (drop - HEAD) / 2, false) })
      add(out, shift(body, x, top))
      cols.push({ x, bottom: top + body.h, exit: body.exit })
      out.r = Math.max(out.r, x + Math.max(w / 2, body.r))
      prev = { id, x, y, w, r: body.r }
    }
    const p = prev!
    const rest = block(tail)
    let side = 0 // else가 없을 때 False 선이 내려가는 자리
    if (rest) {
      const x = p.x + Math.max(p.w / 2 + room('False', false), p.r + gapX + rest.l)
      const top = p.y + decH + drop
      out.wires.push(falseWire(p, rest.entry, [[x, p.y + decH / 2], [x, top]], true))
      add(out, shift(rest, x, top))
      cols.push({ x, bottom: top + rest.h, exit: rest.exit })
      out.r = Math.max(out.r, x + rest.r)
    }
    else {
      side = p.x + Math.max(p.w / 2 + room('False', false), p.r + lane)
      out.r = Math.max(out.r, side)
    }
    // 합류선: 가지마다 아래로 내려와 왼쪽으로 모인다.
    const my = Math.max(...cols.map(c => c.bottom)) + turn
    const joints = cols.map(() => `j${count++}`)
    cols.forEach((c, k) => out.wires.push({ from: c.exit, to: joints[k], pts: [[c.x, c.bottom], [c.x, my]], arrow: false }))
    const lastCol = cols.length - 1
    if (!rest)
      out.wires.push(falseWire(p, joints[lastCol], [[side, p.y + decH / 2], [side, my], [cols[lastCol].x, my]], lastCol === 0))
    for (let k = lastCol; k >= 1; k--)
      out.wires.push({ from: joints[k], to: joints[k - 1], pts: [[cols[k].x, my], [cols[k - 1].x, my]], arrow: k === 1 })
    out.h = my
    out.exit = joints[0]
    return out
  }

  /** 반복문. 본문 끝에서 왼쪽으로 돌아 올라가고, 끝나면 오른쪽으로 돌아 내려간다. */
  function loop(node: FlowNode): Frag {
    const isFor = node.loop === 'for'
    const id = `n${count++}`
    let text = node.text
    let cols = node.cols
    if (!isFor && node.test) {
      // while은 조건식만 마름모에 적는다.
      const at = node.text.indexOf(node.test)
      if (cols && at >= 0)
        cols = [cols[0] + at, cols[0] + at + node.test.length]
      text = node.test
    }
    const h = isFor ? nodeH : decH
    const cut = Math.round(nodeH * 0.42)
    const w = isFor ? Math.round(textW(text, fs) + padX + 2 * cut) : decW(text)
    const [bodyText, exitText] = isFor ? [forBody, forExit] : ['True', 'False']
    const body = block(node.body)!
    const out = blank()
    out.shapes.push({ id, kind: isFor ? 'for' : 'decision', line: node.line, text, cols, x: 0, y: 0, w, h })
    const fall = isFor ? dropFlat : drop
    const top = h + fall
    add(out, shift(body, 0, top))
    const bottom = top + body.h
    const backY = bottom + turn
    const exitY = backY + turn
    const xl = -(Math.max(w / 2, body.l) + lane)
    const xr = Math.max(w / 2 + room(exitText, isFor), body.r + lane)
    const joint = `j${count++}`
    out.wires.push(
      { from: `${id}:T`, to: body.entry, pts: [[0, h], [0, top]], arrow: true, label: label(bodyText, 9, h + (fall - HEAD) / 2, false, isFor) },
      { from: body.exit, to: `${id}:in`, pts: [[0, bottom], [0, backY], [xl, backY], [xl, h / 2], [-w / 2, h / 2]], arrow: true },
      { from: `${id}:F`, to: joint, pts: [[w / 2, h / 2], [xr, h / 2], [xr, exitY], [0, exitY]], arrow: false, label: label(exitText, w / 2 + 6, h / 2 - 7, true, isFor) },
    )
    out.l = -xl
    out.r = xr
    out.h = exitY
    out.entry = `${id}:in`
    out.exit = joint
    return out
  }

  return seq([
    simple('start', null, '시작', undefined, 'start'),
    ...props.flow.nodes.map(one),
    simple('end', null, '끝', undefined, 'end'),
  ])
}

/** 출구에 적는 말의 글자 크기 */
const labelSize = (fs: number) => Math.max(FS_MIN, fs - 2)

// 세로 간격이 넉넉하게 나오는 가장 큰 글자를 고른다. 없으면 가장 작은 글자에서 간격을 좁힌다.
const chart = computed(() => {
  void tick.value
  const W = props.width - 2 * MARGIN
  const H = props.height - 2 * MARGIN
  const widest = (fs: number) => Math.round(fs * 1.7)
  let fs = FS_MIN
  let frag: Frag | null = null
  let scale = 1
  search: for (const roomy of [true, false]) {
    for (fs = roomy ? FS_MAX : FS_MIN; fs >= FS_MIN; fs--) {
      const least = roomy ? Math.round(fs * 0.9) : GAP_MIN
      for (let gap = widest(fs); gap >= least; gap--) {
        const f = layout(fs, gap)
        if (f.l + f.r > W)
          break // 너비는 간격과 상관없다. 글자를 줄인다.
        if (f.h <= H) {
          frag = f
          break search
        }
      }
    }
  }
  if (!frag) {
    // 가장 작은 글자로도 넘친다. 너비에 맞춰 전체를 줄이고, 그 배율에서 들어가는 가장 넓은 간격을 쓴다.
    fs = FS_MIN
    for (let gap = widest(fs); gap >= GAP_MIN && !frag; gap--) {
      const f = layout(fs, gap)
      scale = Math.min(1, W / (f.l + f.r))
      if (f.h * scale <= H)
        frag = f
    }
    if (!frag) {
      frag = layout(fs, GAP_MIN)
      scale = Math.min(W / (frag.l + frag.r), H / frag.h)
    }
    if (ctx)
      console.warn(`Flowchart: ${props.width}x${props.height}에 다 들어가지 않아 ${Math.round(scale * 100)}%로 줄였다 (글자 ${Math.round(fs * scale)}px)`)
  }
  const ox = MARGIN + (W - (frag.l + frag.r) * scale) / 2 + frag.l * scale
  const oy = MARGIN + (H - frag.h * scale) / 2
  return { frag, fs, lfs: labelSize(fs), scale, ox, oy }
})

const shapes = computed(() => chart.value.frag.shapes.map(s => ({ ...s, d: outline(s), parts: parts(s) })))
const wires = computed(() => chart.value.frag.wires.map(w => ({ ...w, d: route(w), head: w.arrow ? head(w.pts) : '' })))

function outline(s: Shape) {
  const l = s.x - s.w / 2
  const r = s.x + s.w / 2
  const t = s.y
  const b = s.y + s.h
  const m = s.y + s.h / 2
  if (s.kind === 'decision')
    return `M${s.x} ${t}L${r} ${m}L${s.x} ${b}L${l} ${m}Z`
  if (s.kind === 'io') {
    const k = Math.round(s.h * 0.25)
    return `M${l + k} ${t}H${r}L${r - k} ${b}H${l}Z`
  }
  if (s.kind === 'for') {
    const k = Math.round(s.h * 0.42)
    return `M${l + k} ${t}H${r - k}L${r} ${m}L${r - k} ${b}H${l + k}L${l} ${m}Z`
  }
  const rad = s.kind === 'start' || s.kind === 'end' ? s.h / 2 : 5
  return `M${l + rad} ${t}H${r - rad}A${rad} ${rad} 0 0 1 ${r} ${t + rad}V${b - rad}A${rad} ${rad} 0 0 1 ${r - rad} ${b}H${l + rad}A${rad} ${rad} 0 0 1 ${l} ${b - rad}V${t + rad}A${rad} ${rad} 0 0 1 ${l + rad} ${t}Z`
}

/** 마디 글자를 토큰 색 조각으로 나눈다. 토큰이 없으면 한 조각이다. */
function parts(s: Shape): Tok[] {
  const toks = s.line != null && s.cols ? props.tokens?.[s.line - 1] : undefined
  if (!toks)
    return [{ t: s.text, c: 'id' }]
  const [a, b] = s.cols!
  const out: Tok[] = []
  let col = 0
  for (const tok of toks) {
    const from = Math.max(a, col)
    const to = Math.min(b, col + tok.t.length)
    if (from < to)
      out.push({ t: tok.t.slice(from - col, to - col), c: tok.c })
    col += tok.t.length
  }
  return out.map(p => p.t).join('') === s.text ? out : [{ t: s.text, c: 'id' }]
}

const HEAD = 10

/** 꺾이는 곳을 둥글린 직각 선. 화살촉이 있으면 촉 길이만큼 덜 긋는다. */
function route(w: Wire) {
  const pts = w.pts.map(p => [...p] as Pt)
  const n = pts.length
  if (w.arrow) {
    const [ax, ay] = pts[n - 2]
    const [bx, by] = pts[n - 1]
    const len = Math.hypot(bx - ax, by - ay) || 1
    const cutBy = Math.min(HEAD - 3, len - 1)
    pts[n - 1] = [bx - (bx - ax) / len * cutBy, by - (by - ay) / len * cutBy]
  }
  let d = `M${pts[0][0]} ${pts[0][1]}`
  for (let i = 1; i < n - 1; i++) {
    const [px, py] = pts[i - 1]
    const [x, y] = pts[i]
    const [nx, ny] = pts[i + 1]
    const a = Math.hypot(x - px, y - py)
    const b = Math.hypot(nx - x, ny - y)
    const r = Math.min(7, a / 2, b / 2)
    d += `L${x - (x - px) / a * r} ${y - (y - py) / a * r}Q${x} ${y} ${x + (nx - x) / b * r} ${y + (ny - y) / b * r}`
  }
  return `${d}L${pts[n - 1][0]} ${pts[n - 1][1]}`
}

function head(pts: Pt[]) {
  const [ax, ay] = pts[pts.length - 2]
  const [bx, by] = pts[pts.length - 1]
  const len = Math.hypot(bx - ax, by - ay) || 1
  const ux = (bx - ax) / len
  const uy = (by - ay) / len
  const cx = bx - ux * HEAD
  const cy = by - uy * HEAD
  return `M${bx} ${by}L${cx - uy * 5} ${cy + ux * 5}L${cx + uy * 5} ${cy - ux * 5}Z`
}

// 지나온 길: 실행한 줄의 마디와, 이어서 실행한 두 마디 사이의 선
const seen = computed(() => {
  const nodes = new Set<string>()
  const lines = new Set<number>()
  const list = wires.value
  const from = new Map<string, number[]>()
  list.forEach((w, i) => from.set(w.from, [...(from.get(w.from) ?? []), i]))
  const ids = (line: number) => shapes.value.filter(s => s.line === line).map(s => s.id)

  /** a의 출구에서 b의 입구까지, 합류점만 거쳐 가는 선들 */
  function path(a: string, b: string) {
    for (const port of ['out', 'T', 'F']) {
      const stack: [string, number[]][] = [[`${a}:${port}`, []]]
      const been = new Set<string>()
      while (stack.length) {
        const [at, trail] = stack.pop()!
        if (been.has(at))
          continue
        been.add(at)
        for (const i of from.get(at) ?? []) {
          const to = list[i].to
          if (to === `${b}:in`)
            return [...trail, i]
          if (to.startsWith('j'))
            stack.push([to, [...trail, i]])
        }
      }
    }
    return []
  }
  const walk = (a: string[], b: string[]) => a.forEach(x => b.forEach(y => path(x, y).forEach(i => lines.add(i))))

  const v = props.visited
  if (v.length) {
    nodes.add('start')
    walk(['start'], ids(v[0]))
  }
  v.forEach((line, k) => {
    ids(line).forEach(id => nodes.add(id))
    if (k)
      walk(ids(v[k - 1]), ids(line))
  })
  if (props.done && v.length) {
    nodes.add('end')
    walk(ids(v[v.length - 1]), ['end'])
  }
  return { nodes, lines }
})
</script>

<template>
  <svg
    ref="svg" class="fc" :width="width" :height="height" :viewBox="`0 0 ${width} ${height}`"
    :style="{ '--fc-fs': `${chart.fs}px`, '--fc-lfs': `${chart.lfs}px` }"
  >
    <g :transform="`translate(${chart.ox} ${chart.oy}) scale(${chart.scale})`">
      <g class="fc-wires">
        <g v-for="(w, i) in wires" :key="i">
          <path class="fc-line" :d="w.d" />
          <path v-if="w.arrow" class="fc-head" :d="w.head" />
        </g>
      </g>
      <!-- 지나온 길은 같은 선을 한 번 더 겹쳐 그린다. 그리는 순서가 바뀌지 않아 전환이 끊기지 않는다. -->
      <g class="fc-wires fc-top">
        <g v-for="(w, i) in wires" :key="i" :class="{ 'fc-seen': seen.lines.has(i) }">
          <path class="fc-line" :d="w.d" />
          <path v-if="w.arrow" class="fc-head" :d="w.head" />
        </g>
      </g>
      <g
        v-for="s in shapes" :key="s.id" class="fc-node"
        :class="[`fc-${s.kind}`, { 'fc-seen': seen.nodes.has(s.id), 'fc-active': active != null && s.line === active }]"
      >
        <path :d="s.d" />
        <text :x="s.x" :y="s.y + s.h / 2"><tspan v-for="(p, k) in s.parts" :key="k" :class="`tok-${p.c}`">{{ p.t }}</tspan></text>
      </g>
      <template v-for="(w, i) in wires" :key="i">
        <text
          v-if="w.label" class="fc-label" :class="{ 'fc-sans': w.label.sans, 'fc-above': w.label.above, 'fc-seen': seen.lines.has(i) }"
          :x="w.label.x" :y="w.label.y"
        >{{ w.label.text }}</text>
      </template>
    </g>
  </svg>
</template>

<style>
.fc {
  display: block;
  overflow: visible;
}
.fc-line {
  fill: none;
  stroke: var(--muted);
  stroke-width: 1.5;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.fc-head {
  fill: var(--muted);
}
.fc-top .fc-line {
  stroke: var(--accent);
  stroke-width: 3.5;
}
.fc-top .fc-head {
  fill: var(--accent);
  stroke: var(--accent);
  stroke-width: 1;
  stroke-linejoin: round;
}
.fc-top > g {
  opacity: 0;
  transition: opacity 0.3s;
}
.fc-top > g.fc-seen {
  opacity: 1;
}
.fc-node > path {
  fill: var(--paper);
  stroke: var(--muted);
  stroke-width: 1.5;
  stroke-linejoin: round;
  transition: fill 0.3s, stroke 0.3s, stroke-width 0.3s;
}
.fc-node.fc-seen > path {
  fill: var(--accent-soft);
  stroke: var(--accent);
  stroke-width: 2.5;
}
/* 지금 실행한 마디는 코드 상자의 실행 줄 띠와 같은 색 */
.fc-node.fc-active > path {
  fill: var(--band);
  stroke: var(--band-bar);
  stroke-width: 3;
}
.fc-node > text {
  font-family: var(--mono);
  font-size: var(--fc-fs);
  font-weight: 500;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
  white-space: pre;
  text-anchor: middle;
  dominant-baseline: central;
  color: var(--ink);
}
.fc-node > text > tspan {
  fill: currentColor;
}
.fc-start > text,
.fc-end > text {
  font-family: var(--sans);
  font-weight: 700;
}
/* 출구에 적는 말. 글자에 테(stroke)를 두르지 않는다. 테가 있으면 PDF에 Type 3 글꼴로 들어간다. */
.fc-label {
  font-family: var(--mono);
  font-size: var(--fc-lfs);
  font-weight: 700;
  font-variant-ligatures: none;
  fill: var(--muted);
  dominant-baseline: central;
  transition: fill 0.3s;
}
.fc-label.fc-above {
  dominant-baseline: auto;
}
.fc-label.fc-sans {
  font-family: var(--sans);
}
.fc-label.fc-seen {
  fill: var(--accent);
}
</style>
