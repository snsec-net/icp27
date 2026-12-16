<script setup lang="ts">
import { deckData } from '../composables/deckData'
import type { FileIn, FileOut, OutLine, RunResult } from '../composables/pyRunner'
import type { Tok } from '../composables/pyTokens'
import type { RecLine } from '../composables/replay'
import { useNav } from '@slidev/client'
import { computed, nextTick, onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import { offsetWithin } from '../composables/offsetWithin'
import { answer, canShare, preload, run as pyRun, stop as pyStop } from '../composables/pyRunner'
import { loadPyTokenizer, tokenizePython } from '../composables/pyTokens'
import { replay } from '../composables/replay'
import { useSteps } from '../composables/useSteps'

/**
 * 코드 실행 상자. 실행 전에는 빌드 때 실제로 실행해 둔 출력을 보이고, 실행하면 페이지 안의 Python으로 돌린 출력으로 바꾼다.
 *   <RunCode name="loop_sum" />
 * 예제가 폴더(examples/<name>/)이면 그 안의 파일이 작업 폴더에 놓인다.
 *   코드 상자의 탭   주 프로그램, 옆 모듈, 데이터 파일. 편집은 보고 있는 탭에 하고, 실행은 늘 주 프로그램으로 한다.
 *   출력 상자의 탭   '출력'과 프로그램이 만들거나 바꾼 파일. 실행할 때마다 파일은 탭에 보이는 처음 내용에서 시작한다.
 * 탭은 클릭 단계이기도 하다 (step). 상태 0은 주 프로그램과 출력이고, 클릭마다 다음 탭을 보인다.
 * 실행 설정(examples/<name>.run.json)의 live가 false이면 페이지에서 실행하지 않고 빌드 때 녹화한 출력을 재생한다.
 */
const props = withDefaults(defineProps<{
  /** data/<name>.json: 코드, 색칠한 토큰, 미리 실행해 둔 출력 */
  name: string
  /** input()에 차례로 줄 값 ('3\n5'). 주면 실행 중에 묻지 않는다. */
  stdin?: string
  /** 너비(px). 없으면 본문의 왼쪽 칸 너비 */
  width?: number
  /** 코드의 공백을 ␣로 표시: indent 또는 all */
  spaces?: 'indent' | 'all'
  /** 출력과 결과 파일의 공백을 ␣로 표시 */
  outSpaces?: boolean
  /** 출력 상자를 코드 오른쪽에 둔다 (출력이 길 때) */
  side?: boolean
  /** 긴 코드용 작은 크기 */
  dense?: boolean
  /** 페이지에서 실행할 때도 난수 시드와 현재 시각을 기본 출력을 만들 때와 같게 고정한다. 없으면 실행할 때마다 다르다. */
  fixed?: boolean
  /** 긴 출력 줄이기: [앞, 끝]. 정적인 모습에만 적용한다. 없으면 실행 설정의 elide */
  elide?: number[]
  /** 클릭마다 다음 탭을 보인다 (기본). 탭이 하나뿐이면 단계도 없다. */
  step?: boolean
  /** 처음에 보일 코드 탭의 파일 이름. 없으면 주 프로그램 */
  tab?: string
  /** 처음에 보일 결과 탭의 파일 이름. 없으면 출력 */
  outTab?: string
}>(), { step: true })

const data = deckData(`${props.name}.json`)
if (!data)
  throw new Error(`RunCode: data/${props.name}.json이 없다`)
const defaultOut: string = data.steps[data.steps.length - 1].stdout
const cfg: { seed?: number, now?: string, live?: boolean, elide?: number[] } = data.run ?? {}
/** 페이지 안에서 실행할 수 없는 프로그램이면 빌드 때 녹화한 출력 */
const recording: { duration: number, lines: RecLine[] } | undefined = cfg.live === false ? data.recording : undefined
const elideSpec = computed(() => props.elide ?? cfg.elide)

const { isPrintMode } = useNav()

// ---- 파일 탭: 주 프로그램, 옆 모듈, 데이터 파일
interface Tab {
  name: string
  /** 처음 내용. 맨 끝의 줄바꿈은 떼어 두고 tail로 기억한다. */
  text: string
  tail: boolean
  py: boolean
  tokens?: Tok[][]
}
function tabOf(name: string, text: string, tokens?: Tok[][]): Tab {
  return { name, text: text.replace(/\n$/, ''), tail: text.endsWith('\n'), py: name.endsWith('.py'), tokens }
}
const given: { name: string, text?: string, b64?: string, tokens?: Tok[][] }[] = data.files ?? []
const tabs: Tab[] = [
  { ...tabOf(data.file, data.source, data.tokens), py: true },
  ...[...given.filter(f => f.name.endsWith('.py')), ...given.filter(f => !f.name.endsWith('.py'))]
    .filter(f => typeof f.text === 'string')
    .map(f => tabOf(f.name, f.text!, f.tokens)),
]
/** 프로그램이 만들거나 바꾼 파일. 빌드 때 실행해 얻은 것 */
const defaultFiles: FileOut[] = data.outFiles ?? []

// ---- 코드와 편집
const texts = ref(tabs.map(t => t.text))
const editing = ref(false)
const modified = computed(() => texts.value.some((t, i) => t !== tabs[i].text))
const ta = ref<HTMLTextAreaElement>()

// ---- 보고 있는 탭. 클릭 단계가 정하고, 탭을 직접 누르면 다음 단계로 갈 때까지 그쪽을 따른다.
const firstTab = Math.max(0, tabs.findIndex(t => t.name === props.tab))
const firstOut = defaultFiles.some(f => f.name === props.outTab) ? props.outTab! : null
const codeTour = [firstTab, ...tabs.map((_, i) => i).filter(i => i !== firstTab)]
const outTour = [firstOut, ...[null, ...defaultFiles.map(f => f.name)].filter(n => n !== firstOut)]
const state = useSteps(() => props.step ? codeTour.length + outTour.length - 1 : 1)
const toured = computed(() => {
  const k = state.value
  if (k < codeTour.length)
    return { code: codeTour[k], out: firstOut }
  return { code: firstTab, out: outTour[k - codeTour.length + 1] }
})
const picked = ref<{ code?: number, out?: string | null }>({})
watch(state, () => (picked.value = {}))
function pick(choice: { code?: number, out?: string | null }) {
  picked.value = { ...picked.value, ...choice }
  nextTick(fit)
}
const tabNo = computed(() => picked.value.code ?? toured.value.code)

const code = computed({
  get: () => texts.value[tabNo.value],
  set: (v: string) => {
    const next = texts.value.slice()
    next[tabNo.value] = v
    texts.value = next
  },
})

const plain = (text: string): Tok[][] => text.split('\n').map(t => [{ t, c: 'id' }])
const tokens = computed<Tok[][]>(() => {
  const tab = tabs[tabNo.value]
  const text = texts.value[tabNo.value]
  if (text === tab.text && tab.tokens)
    return tab.tokens
  return tab.py ? tokenizePython(text) ?? plain(text) : plain(text)
})

function toggleEdit() {
  editing.value = !editing.value
  if (editing.value) {
    loadPyTokenizer()
    nextTick(() => ta.value?.focus())
  }
}

function insert(text: string) {
  // execCommand는 실행 취소 기록을 남긴다. 안 되면 직접 넣는다.
  if (!document.execCommand('insertText', false, text)) {
    const el = ta.value!
    el.setRangeText(text, el.selectionStart, el.selectionEnd, 'end')
    code.value = el.value
  }
}

function onKey(e: KeyboardEvent) {
  const el = e.target as HTMLTextAreaElement
  if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
    e.preventDefault()
    start()
    return
  }
  if (e.key === 'Escape') {
    e.preventDefault()
    editing.value = false
    el.blur()
    return
  }
  if (e.isComposing || e.metaKey || e.ctrlKey || e.altKey)
    return
  const before = el.value.slice(0, el.selectionStart)
  const line = before.slice(before.lastIndexOf('\n') + 1)
  if (e.key === 'Tab') {
    e.preventDefault()
    insert(' '.repeat(4 - (line.length % 4)))
  }
  else if (e.key === 'Enter') {
    // 들여쓰기를 이어 가고, 콜론으로 끝난 줄 다음은 한 단계 더 들인다.
    e.preventDefault()
    insert(`\n${/^ */.exec(line)![0]}${tabs[tabNo.value].py && /:\s*$/.test(line) ? '    ' : ''}`)
  }
  else if (e.key === 'Backspace' && el.selectionStart === el.selectionEnd && line.length > 0 && /^ +$/.test(line)) {
    // 들여쓰기 안에서는 한 단계씩 지운다.
    e.preventDefault()
    const n = line.length % 4 || 4
    el.setSelectionRange(el.selectionStart - n, el.selectionStart)
    insert('')
  }
}

function reset() {
  if (busy.value)
    halt()
  texts.value = tabs.map(t => t.text)
  phase.value = 'default'
  lines.value = []
  omitted.value = 0
  ask.value = null
  ranFiles.value = []
}

// ---- 실행
type Phase = 'default' | 'loading' | 'running' | 'waiting' | RunResult
const phase = ref<Phase>('default')
const lines = shallowRef<OutLine[]>([])
const omitted = ref(0)
const elapsed = ref(0)
const ranKey = ref('')
const ask = ref<string | null>(null) // input()이 기다리는 동안의 안내 문구
const reply = ref('')
const replyEl = ref<HTMLInputElement>()
/** 방금 실행에서 달라진 파일과, 그 실행이 시작할 때 작업 폴더에 있던 글 */
const ranFiles = shallowRef<FileOut[]>([])
const sent = shallowRef<Record<string, string>>({})

const busy = computed(() => phase.value === 'loading' || phase.value === 'running' || phase.value === 'waiting')
const seconds = computed(() => `${elapsed.value.toFixed(1)}s`)
const textsKey = computed(() => JSON.stringify(texts.value))
const stale = computed(() => !busy.value && (phase.value === 'default' ? modified.value : ranKey.value !== textsKey.value))
const status = computed(() => {
  if (stale.value)
    return '수정됨, 실행 전'
  if (recording) {
    switch (phase.value) {
      case 'default': return ''
      case 'running': return `녹화 재생 중... (${seconds.value})`
      case 'stopped': return `재생 중단됨 (${seconds.value})`
      default: return `녹화한 출력 (${seconds.value})`
    }
  }
  switch (phase.value) {
    case 'default': return ''
    case 'loading': return 'Python 준비 중...'
    case 'running': return `실행 중... (${seconds.value})`
    case 'waiting': return '입력 대기 중'
    case 'stopped': return `중단됨 (${seconds.value})`
    case 'error': return `오류 (${seconds.value})`
    default: return `실행 완료 (${seconds.value})`
  }
})
const shown = computed<OutLine[] | undefined>(() => phase.value === 'default' ? undefined : lines.value)

// ---- 결과 파일 탭
const CHANGE = { new: '새 파일', changed: '수정됨', deleted: '삭제됨' }
const outFiles = computed<FileOut[]>(() => phase.value === 'default' ? defaultFiles : busy.value ? [] : ranFiles.value)
const outFile = computed(() => {
  const name = picked.value.out !== undefined ? picked.value.out : toured.value.out
  return name == null ? undefined : outFiles.value.find(f => f.name === name)
})
/** 그 파일의 실행 전 내용. 바뀐 줄을 가려내는 데 쓴다. */
function beforeRun(f: FileOut) {
  if (phase.value !== 'default')
    return sent.value[f.name]
  const tab = tabs.find(t => t.name === f.name)
  return tab ? tab.text + (tab.tail ? '\n' : '') : undefined
}

// 출력이 쏟아질 때 화면 갱신은 프레임마다 한 번만 한다.
const KEEP = 400
let buffer: OutLine[] = []
let lost = 0
let frame = 0
function paint() {
  frame = 0
  if (buffer.length > KEEP)
    lost += buffer.splice(0, buffer.length - KEEP).length
  lines.value = buffer.slice()
  omitted.value = lost
}
function schedule() {
  if (!frame)
    frame = requestAnimationFrame(paint)
}

let t0 = 0
let idle = 0 // 입력을 기다린 시간
let askedAt = 0
let timer: ReturnType<typeof setInterval> | undefined
function tick() {
  const waiting = askedAt ? performance.now() - askedAt : 0
  elapsed.value = (performance.now() - t0 - idle - waiting) / 1000
}

function start() {
  if (busy.value)
    return
  const src = texts.value[0]
  buffer = []
  lost = 0
  t0 = 0
  idle = 0
  askedAt = 0
  lines.value = []
  omitted.value = 0
  elapsed.value = 0
  ask.value = null
  ranKey.value = textsKey.value
  ranFiles.value = []
  // 실행하는 동안에는 출력을 본다.
  pick({ out: null })
  if (recording)
    return play(recording)
  phase.value = 'loading'

  // 작업 폴더에 둘 파일: 탭에 보이는 내용 그대로. 프로그램이 지난 실행에서 쓴 것은 남지 않는다.
  const files: FileIn[] = []
  const texted: Record<string, string> = {}
  tabs.forEach((t, i) => {
    if (i === 0 && !data.folder)
      return
    const text = texts.value[i] + (t.tail ? '\n' : '')
    files.push({ name: t.name, text })
    texted[t.name] = text
  })
  for (const f of given) {
    if (f.b64)
      files.push({ name: f.name, b64: f.b64 })
  }
  sent.value = texted

  const input = props.stdin != null ? props.stdin.split('\n') : (!canShare && data.stdin ? data.stdin : null)
  pyRun(src, input, {
    onStart() {
      phase.value = 'running'
      t0 = performance.now()
      timer = setInterval(tick, 100)
    },
    onOut(ls, dropped) {
      buffer.push(...ls)
      lost += dropped
      schedule()
    },
    onInput(prompt) {
      paint()
      askedAt = performance.now()
      ask.value = prompt
      reply.value = ''
      phase.value = 'waiting'
      nextTick(() => replyEl.value?.focus())
    },
    onDone(result, changed) {
      clearInterval(timer)
      endWait()
      if (t0)
        tick()
      cancelAnimationFrame(frame)
      paint()
      ask.value = null
      ranFiles.value = changed
      phase.value = result
    },
  }, {
    name: data.file,
    files,
    fixed: props.fixed ? { seed: cfg.seed, now: cfg.now } : null,
  })
}

// ---- 녹화한 출력의 재생
let stopReplay: (() => void) | undefined
function play(rec: { duration: number, lines: RecLine[] }) {
  phase.value = 'running'
  t0 = performance.now()
  timer = setInterval(tick, 100)
  stopReplay = replay(rec.lines, rec.duration, {
    onOut(ls) {
      buffer.push(...ls.map(l => ({ text: l.text, err: !!l.err })))
      schedule()
    },
    onDone(finished) {
      clearInterval(timer)
      stopReplay = undefined
      // 끝까지 재생했으면 녹화한 실행 시간을 그대로 적는다.
      if (finished)
        elapsed.value = rec.duration
      else
        tick()
      cancelAnimationFrame(frame)
      paint()
      ranFiles.value = finished ? defaultFiles : []
      phase.value = finished ? (data.error ? 'error' : 'ok') : 'stopped'
    },
  })
}

/** 중지 버튼 */
function halt() {
  if (stopReplay)
    stopReplay()
  else
    pyStop()
}

function endWait() {
  if (askedAt)
    idle += performance.now() - askedAt
  askedAt = 0
}

function submit(e: KeyboardEvent) {
  if (e.isComposing || ask.value == null)
    return
  endWait()
  ask.value = null
  phase.value = 'running'
  answer(reply.value)
}

// ---- 실행 중 출력의 높이
// 출력 줄 영역이 본문 아래쪽을 넘지 않게, 남은 자리를 재어 --ob-max로 준다. 넘는 출력은 상자 안에서 굴린다.
// 결과 파일을 보는 동안에는 그 종이(.rf)의 자리를 잰다.
const root = ref<HTMLElement>()
const outMax = ref<number>()
let observer: ResizeObserver | undefined

function fit() {
  const el = root.value
  const body = el?.closest<HTMLElement>('.lec-body')
  const ob = el?.querySelector<HTMLElement>('.ob')
  const area = el?.querySelector<HTMLElement>('.ob-lines, .rf')
  // 가려진 슬라이드에서는 크기가 0이다. 화면에 나올 때 다시 잰다.
  if (!el || !body || !ob || !area || !el.offsetWidth)
    return
  const cs = getComputedStyle(area)
  const lh = Number.parseFloat(cs.lineHeight)
  const px = (v: string) => Number.parseFloat(v) || 0
  // 영역 아래에 남는 것: 영역 자신의 안팎 여백과 상자의 아래 여백
  const below = px(getComputedStyle(ob).paddingBottom) + px(cs.paddingTop) + px(cs.paddingBottom) + px(cs.marginBottom)
  const room = body.clientHeight - offsetWithin(area, body).y - below
  // 줄이 반만 보이지 않게 줄 높이의 배수로 맞춘다. 적어도 두 줄은 보인다.
  outMax.value = Math.max(Math.floor(room / lh), 2) * lh
}

onMounted(() => {
  fit()
  document.fonts?.ready.then(fit)
  if (isPrintMode.value)
    return
  if (!recording)
    preload()
  // 코드 줄 수가 바뀌면 출력 상자의 자리도 바뀐다.
  if (typeof ResizeObserver !== 'undefined' && root.value) {
    observer = new ResizeObserver(fit)
    observer.observe(root.value)
  }
})
watch([outFile, tabNo], () => nextTick(fit))
onUnmounted(() => {
  observer?.disconnect()
  clearInterval(timer)
  cancelAnimationFrame(frame)
  if (busy.value)
    halt()
})
</script>

<template>
  <div
    ref="root" class="rc" :class="{ editing, 'rc-side': side }"
    :style="{ 'width': !side && width ? `${width}px` : undefined, '--ob-max': outMax ? `${outMax}px` : undefined }"
  >
    <CodeBox :lines="tokens" :file="data.file" :spaces="spaces" :dense="dense" :class="{ 'rc-doc': !tabs[tabNo].py }">
      <template v-if="tabs.length > 1" #tab>
        <div class="rc-tabs">
          <button
            v-for="(t, i) in tabs" :key="t.name" class="rc-tab" :class="{ 'rc-on': i === tabNo, 'rc-mod': texts[i] !== t.text }"
            :title="i === 0 ? '주 프로그램. 실행은 늘 이 파일로 한다' : t.py ? '옆 모듈' : '데이터 파일'" @click="pick({ code: i })"
          >
            <svg v-if="!t.py" class="rc-ico" viewBox="0 0 14 16" aria-hidden="true"><path d="M2.2 1h6.2l3.4 3.4V15H2.2z M8.2 1v3.6h3.6" /></svg>
            {{ t.name }}
          </button>
        </div>
      </template>
      <template v-if="!isPrintMode" #tools>
        <button v-if="modified" class="rc-btn" title="처음 코드로 되돌리기" @click="reset">
          <svg viewBox="0 0 16 16"><path d="M3.2 8a4.8 4.8 0 1 0 1.5-3.5M3 2.6v2.6h2.6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" /></svg>
          원래대로
        </button>
        <!-- 녹화한 출력은 코드를 고쳐도 달라지지 않으므로 편집 단추를 두지 않는다. -->
        <button v-if="!recording" class="rc-btn" :class="{ on: editing }" title="코드 고치기" @click="toggleEdit">
          <svg viewBox="0 0 16 16"><path d="M10.9 2.6l2.5 2.5-7.6 7.6-3.1.6.6-3.1z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" /></svg>
          편집
        </button>
        <button
          v-if="!busy" class="rc-btn run"
          :title="recording ? '녹화한 출력 재생. 이 프로그램은 페이지 안에서 실행할 수 없다' : '실행 (편집 중에는 ⌘ Enter)'" @click="start"
        >
          <svg viewBox="0 0 16 16"><path d="M4.5 2.8v10.4L13 8z" fill="currentColor" /></svg>
          {{ recording ? '재생' : '실행' }}
        </button>
        <button v-else class="rc-btn stop" :title="recording ? '재생 중지' : '실행 중지'" @click="halt">
          <svg viewBox="0 0 16 16"><rect x="3.5" y="3.5" width="9" height="9" rx="1.2" fill="currentColor" /></svg>
          중지
        </button>
      </template>
      <template #overlay>
        <textarea
          v-show="editing" ref="ta" v-model="code" class="rc-ta" wrap="off"
          spellcheck="false" autocapitalize="off" autocomplete="off" autocorrect="off"
          @keydown.stop="onKey" @keyup.stop @keypress.stop
          @scroll="($event.target as HTMLTextAreaElement).scrollLeft = 0"
        />
      </template>
    </CodeBox>
    <OutputBox
      :text="defaultOut" :lines="shown" :status="status" :stale="stale"
      :live="phase !== 'default'" :omitted="omitted" :spaces="outSpaces" :elide="elideSpec"
      :input-spans="phase === 'default' ? data.inputs : undefined"
      :error="phase === 'default' ? data.error?.traceback : undefined"
    >
      <template v-if="outFiles.length" #label>
        <div class="rc-otabs">
          <button class="rc-otab" :class="{ 'rc-on': !outFile }" @click="pick({ out: null })">
            출력
          </button>
          <button
            v-for="f in outFiles" :key="f.name" class="rc-otab rc-ofile" :class="{ 'rc-on': outFile === f }"
            title="프로그램이 만들거나 바꾼 파일" @click="pick({ out: f.name })"
          >
            <svg class="rc-ico" viewBox="0 0 14 16" aria-hidden="true"><path d="M2.2 1h6.2l3.4 3.4V15H2.2z M8.2 1v3.6h3.6" /></svg>
            <span class="rc-oname">{{ f.name }}</span>
            <span class="rc-chg">{{ CHANGE[f.change] }}</span>
          </button>
        </div>
      </template>
      <template v-if="outFile" #pane>
        <RunFile :file="outFile" :spaces="outSpaces" :elide="elideSpec" :live="phase !== 'default'" :before="beforeRun(outFile)" />
      </template>
      <div v-if="ask !== null" class="rc-ask">
        <span>{{ ask }}</span><input
          ref="replyEl" v-model="reply" class="rc-reply" spellcheck="false" autocomplete="off"
          @keydown.stop @keyup.stop @keypress.stop @keydown.enter.prevent="submit"
        >
      </div>
    </OutputBox>
  </div>
</template>

<style>
.rc {
  display: flex;
  flex-direction: column;
  gap: 16px;
  width: var(--col-l);
}
.rc.rc-side {
  flex-direction: row;
  align-items: flex-start;
  gap: var(--col-gap);
  width: auto;
}
.rc.rc-side > .cb {
  flex: none;
  width: var(--col-l);
}
.rc.rc-side > .ob {
  flex: 1;
  min-width: 0;
}
.rc.editing .cb {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--accent-soft);
}
/*
 * 편집 중에는 색칠한 코드 위에 투명한 입력 칸을 겹친다. 글자는 아래 층이, 커서와 선택은 위 층이 그린다.
 * 자리와 줄 높이는 CodeBox가 내보낸 변수를 그대로 써서 아래 층의 글자와 어긋나지 않는다.
 */
.rc-ta {
  position: absolute;
  left: var(--cb-gut);
  top: var(--cb-pad);
  right: 0;
  bottom: var(--cb-pad);
  margin: 0;
  padding: 0;
  border: 0;
  outline: 0;
  resize: none;
  overflow: hidden;
  background: transparent;
  color: transparent;
  caret-color: var(--ink);
  font: inherit;
  line-height: var(--cb-lh);
  letter-spacing: inherit;
  white-space: pre;
  tab-size: 4;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
.rc-ta::selection {
  background: rgba(31, 78, 121, 0.22);
}
/* 상자 머리의 단추. 탭과 같은 표지 글자 크기 */
.rc-btn {
  display: flex;
  align-items: center;
  gap: 5px;
  height: 27px;
  padding: 0 10px 0 8px;
  border: 1px solid var(--rule);
  border-radius: var(--r-box);
  background: var(--paper);
  color: var(--muted);
  font-family: var(--sans);
  font-size: var(--fs-label);
  font-weight: 700;
  line-height: 1;
  cursor: pointer;
  transition: background-color 0.15s, color 0.15s, border-color 0.15s;
}
.rc-btn svg {
  width: 14px;
  height: 14px;
}
.rc-btn:hover {
  color: var(--ink);
  border-color: var(--lnum);
}
.rc-btn.on {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
}
.rc-btn.run {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}
.rc-btn.run:hover {
  background: #17365d;
}
.rc-btn.stop {
  background: var(--red);
  border-color: var(--red);
  color: #fff;
}
.rc-ask {
  display: flex;
  white-space: pre;
}
.rc-reply {
  flex: 1;
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
  border-bottom: 2px solid var(--out-new);
  outline: 0;
  background: transparent;
  color: var(--out-new);
  caret-color: var(--out-new);
  font: inherit;
  line-height: calc(var(--lh-out) - 4px);
}
/*
 * 파일 탭. 파일이 여럿인 예제에서 코드 상자의 이름 탭 자리에 놓인다. 높이와 글자는 이름 탭(.box-tab)과 같다.
 * 보고 있는 탭은 아래 코드와 이어지고 위에 띠를 얹는다. 글자 굵기는 같게 두어 탭을 바꿔도 너비가 변하지 않는다.
 */
.rc-tabs {
  display: flex;
  width: max-content;
  height: var(--tab-h);
}
.rc-tab {
  box-sizing: border-box;
  display: flex;
  align-items: center;
  gap: 7px;
  height: var(--tab-h);
  margin: 0;
  padding: 0 14px;
  border: 0;
  border-right: 1px solid var(--rule);
  border-bottom: 1px solid var(--rule);
  background: #ebebeb;
  color: var(--muted);
  font-family: var(--mono);
  font-size: var(--fs-label);
  font-weight: 500;
  line-height: var(--lh-label);
  white-space: nowrap;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
  cursor: pointer;
  transition: background-color 0.15s, color 0.15s;
}
.rc-tab:last-child {
  border-bottom-right-radius: var(--r-box);
}
.rc-tab:hover {
  color: var(--ink);
}
.rc-tab.rc-on {
  background: transparent;
  border-bottom-color: transparent;
  border-bottom-right-radius: 0;
  color: var(--ink);
  box-shadow: inset 0 3px 0 var(--accent);
}
/* 고친 파일의 탭에는 점을 찍는다. */
.rc-tab.rc-mod::after {
  content: '';
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--chg);
}
.rc-ico {
  flex: none;
  width: 14px;
  height: 16px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.3;
  stroke-linejoin: round;
}
/* 데이터 파일을 보는 동안에는 코드가 아니라 파일 내용임을 흰 바탕으로 알린다. */
.cb.rc-doc {
  background: var(--paper);
}
/*
 * 출력 상자 머리줄의 탭: '출력'과 프로그램이 만들거나 바꾼 파일. 머리줄의 높이(--lh-label)를 넘지 않는다.
 */
.rc-otabs {
  display: flex;
  gap: 6px;
  min-width: 0;
  margin-left: -8px;
  overflow: hidden;
}
/* 탭이 많아도 오른쪽의 상태 글은 줄지 않는다. */
.rc .ob-status {
  flex: none;
  margin-left: 12px;
}
.rc-otab {
  display: flex;
  align-items: center;
  gap: 6px;
  height: var(--lh-label);
  margin: 0;
  padding: 0 8px;
  border: 0;
  border-radius: var(--r-sm);
  background: transparent;
  color: #a6a6a6;
  font-family: var(--sans);
  font-size: var(--fs-label);
  font-weight: 700;
  line-height: var(--lh-label);
  white-space: nowrap;
  cursor: pointer;
  transition: background-color 0.15s, color 0.15s;
}
.rc-otab:hover {
  color: #e6e6e6;
}
.rc-otab.rc-on {
  background: #404040;
  color: #fafafa;
}
.rc-oname {
  font-family: var(--mono);
  font-weight: 500;
  font-variant-ligatures: none;
  font-feature-settings: 'liga' 0, 'calt' 0;
}
/* 새 파일, 수정됨, 삭제됨 */
.rc-chg {
  color: var(--out-new);
}
.ob.stale .rf {
  opacity: 0.4;
}
.is-print .rc-tab,
.is-print .rc-otab {
  cursor: default;
}
</style>
