// 화면 쪽에서 Python 워커를 다루는 창구. 워커는 덱 전체에 하나이고, 한 번에 코드 하나만 돈다.

export interface OutLine { text: string, err: boolean }
export type RunResult = 'ok' | 'error' | 'stopped'

/** 작업 폴더에 미리 둘 파일. 글이면 text, 아니면 base64 */
export interface FileIn { name: string, text?: string, b64?: string }
/** 실행 뒤에 달라진 파일 */
export interface FileOut {
  name: string
  change: 'new' | 'changed' | 'deleted'
  text?: string
  b64?: string
  /** 미리 만들어 둔 그림의 주소 (빌드 때 public/rec에 쓴 것) */
  image?: string
  size?: number
  binary?: boolean
  /** 너무 길어 앞부분만 실었다 */
  cut?: boolean
}

export interface RunOptions {
  /** 주 프로그램의 파일 이름. 오류 메시지에 나온다. */
  name?: string
  files?: FileIn[]
  /** 난수 시드와 현재 시각을 고정한다 */
  fixed?: { seed?: number, now?: string } | null
}

export interface RunHandlers {
  /** Python 준비가 끝나 실제로 실행을 시작한 때 */
  onStart: () => void
  onOut: (lines: OutLine[], dropped: number) => void
  /** input()이 값을 기다린다. answer()로 답한다. */
  onInput: (prompt: string) => void
  /** files는 실행 뒤에 달라진 파일. 워커를 없애 멈춘 때에는 비어 있다. */
  onDone: (result: RunResult, files: FileOut[]) => void
}

interface Job extends RunHandlers { id: number, started: boolean }

/** 교차 출처 격리가 되어 있으면 공유 메모리로 중지 신호와 입력을 주고받는다. */
export const canShare = typeof SharedArrayBuffer !== 'undefined' && globalThis.crossOriginIsolated === true

let worker: Worker | null = null
let ready: Promise<void> | null = null
let job: Job | null = null
let seq = 0
let killTimer: ReturnType<typeof setTimeout> | undefined

let interrupt: Uint8Array | null = null
let ctl: Int32Array | null = null
let data: Uint8Array | null = null

function spawn() {
  const w = new Worker(new URL('./pyWorker.ts', import.meta.url), { type: 'module' })
  worker = w
  ready = new Promise<void>((resolve, reject) => {
    w.onmessage = (e: MessageEvent) => {
      const m = e.data
      if (m.type === 'ready')
        return resolve()
      if (m.type === 'fail')
        return reject(new Error(m.message))
      if (!job || m.id !== job.id)
        return
      if (m.type === 'out') {
        job.onOut(m.lines, m.dropped)
      }
      else if (m.type === 'input') {
        job.onInput(m.prompt)
      }
      else if (m.type === 'done') {
        clearTimeout(killTimer)
        const done = job
        job = null
        done.onDone(m.result, m.files ?? [])
      }
    }
    w.onerror = e => reject(new Error(e.message || 'worker error'))
  })
  ready.catch(() => {})

  const msg: Record<string, unknown> = {
    type: 'init',
    base: new URL(`${import.meta.env.BASE_URL}pyodide/`, location.href).href,
  }
  if (canShare) {
    const a = new SharedArrayBuffer(1)
    const b = new SharedArrayBuffer(8)
    const c = new SharedArrayBuffer(64 * 1024)
    interrupt = new Uint8Array(a)
    ctl = new Int32Array(b)
    data = new Uint8Array(c)
    Object.assign(msg, { interrupt: a, ctl: b, data: c })
  }
  w.postMessage(msg)
}

/** 슬라이드가 뜰 때 미리 불러 두면 첫 실행이 바로 시작된다. */
export function preload() {
  if (!worker)
    spawn()
}

export async function run(code: string, stdin: string[] | null, handlers: RunHandlers, options: RunOptions = {}) {
  if (job)
    kill()
  preload()
  const mine: Job = { id: ++seq, started: false, ...handlers }
  job = mine
  try {
    await ready
  }
  catch (e) {
    if (job === mine) {
      job = null
      worker?.terminate()
      worker = null
      mine.onOut([{ text: `Python을 불러오지 못했습니다: ${(e as Error).message}`, err: true }], 0)
      mine.onDone('error', [])
    }
    return
  }
  if (job !== mine)
    return // 준비되는 동안 중지됨
  mine.started = true
  mine.onStart()
  worker!.postMessage({ type: 'run', id: mine.id, code, stdin, name: options.name, files: options.files, fixed: options.fixed })
}

/** 중지 버튼. 신호로 멈추지 않으면 워커를 없애고 새로 띄운다. */
export function stop() {
  if (!job)
    return
  if (canShare && job.started && interrupt && ctl) {
    interrupt[0] = 2
    Atomics.store(ctl, 0, 2) // 입력을 기다리는 중이면 깨운다
    Atomics.notify(ctl, 0)
    clearTimeout(killTimer)
    killTimer = setTimeout(kill, 700)
  }
  else {
    kill()
  }
}

function kill() {
  clearTimeout(killTimer)
  const dead = job
  job = null
  worker?.terminate()
  worker = null
  spawn()
  dead?.onDone('stopped', [])
}

/** onInput에 대한 답. */
export function answer(text: string) {
  if (!ctl || !data)
    return
  const bytes = new TextEncoder().encode(text).subarray(0, data.length)
  data.set(bytes)
  Atomics.store(ctl, 1, bytes.length)
  Atomics.store(ctl, 0, 1)
  Atomics.notify(ctl, 0)
}
