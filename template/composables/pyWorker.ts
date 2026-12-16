/// <reference lib="webworker" />
// Python을 화면과 다른 스레드에서 돌린다. 무한 반복 중에도 화면의 중지 버튼이 눌린다.
import helper from './python_runner.py?raw'
import envSource from './run_env.py?raw'

const STOP = '\u0000STOP'
const NOINPUT = '\u0000NOINPUT'

let py: any
// 화면 스레드와 함께 쓰는 메모리 (교차 출처 격리가 된 환경에서만 있다)
let interrupt: Uint8Array | null = null // [0]에 2를 쓰면 KeyboardInterrupt
let ctl: Int32Array | null = null // [0] 0 대기, 1 입력 도착, 2 취소 / [1] 입력 바이트 수
let data: Uint8Array | null = null // 입력 글자 (UTF-8)

// 출력 전달: 보통은 줄마다 바로 보내고, 한꺼번에 쏟아질 때만 50ms 단위로 묶는다.
let runId = 0
let pending: { text: string, err: boolean }[] = []
let dropped = 0
let windowStart = 0
let budget = 0

function flush() {
  if (!pending.length && !dropped)
    return
  postMessage({ type: 'out', id: runId, lines: pending, dropped })
  pending = []
  dropped = 0
}

function emit(text: string, err: boolean) {
  const now = performance.now()
  if (now - windowStart > 50) {
    flush()
    windowStart = now
    budget = 100
  }
  pending.push({ text, err })
  if (pending.length > 2000)
    dropped += pending.splice(0, pending.length - 500).length
  if (budget > 0) {
    budget--
    flush()
  }
}

async function init(m: any) {
  try {
    const { loadPyodide } = await import(/* @vite-ignore */ `${m.base}pyodide.mjs`)
    py = await loadPyodide({ indexURL: m.base })
    py.setStdout({ batched: (s: string) => emit(s, false) })
    py.setStderr({ batched: (s: string) => emit(s, true) })
    if (m.interrupt) {
      interrupt = new Uint8Array(m.interrupt)
      ctl = new Int32Array(m.ctl)
      data = new Uint8Array(m.data)
      py.setInterruptBuffer(interrupt)
    }
    // 실행 환경(작업 폴더, 모듈, 시계)을 run_env 모듈로 올려 둔다. 생성기(tools/trace.py)와 같은 파일이다.
    const load = py.runPython(`
def _load(name, source):
    import sys, types
    module = types.ModuleType(name)
    exec(compile(source, name + ".py", "exec"), module.__dict__)
    sys.modules[name] = module
_load`)
    load('run_env', envSource)
    load.destroy()
    py.runPython(helper)
    postMessage({ type: 'ready' })
  }
  catch (e) {
    postMessage({ type: 'fail', message: String(e) })
  }
}

interface RunMessage {
  id: number
  code: string
  stdin: string[] | null
  /** 주 프로그램의 파일 이름 */
  name?: string
  /** 작업 폴더에 둘 파일 */
  files?: unknown[]
  /** 난수 시드와 현재 시각을 고정할 때 */
  fixed?: { seed?: number, now?: string } | null
}

/** time.sleep()이 쓰는 잠. 중지 버튼이 눌리면 바로 깨어 true를 돌려준다. */
function nap(seconds: number) {
  if (!ctl || !interrupt)
    return false
  if (interrupt[0] === 2 || Atomics.load(ctl, 0) === 2) {
    interrupt[0] = 0
    return true
  }
  // 자기 전에 나온 출력을 화면에 보낸다.
  flush()
  // 앞선 input()이 남긴 '입력 도착' 표시를 지운다. 0일 때만 잠든다.
  Atomics.compareExchange(ctl, 0, 1, 0)
  Atomics.wait(ctl, 0, 0, seconds * 1000)
  if (Atomics.load(ctl, 0) !== 2)
    return false
  // 중지는 여기서 KeyboardInterrupt로 바꿔 전하므로 남은 신호는 지운다.
  interrupt[0] = 0
  return true
}

function run(m: RunMessage) {
  runId = m.id
  pending = []
  dropped = 0
  windowStart = 0
  if (interrupt)
    interrupt[0] = 0
  if (ctl)
    Atomics.store(ctl, 0, 0)

  let at = 0
  const read = (prompt: string) => {
    if (m.stdin)
      return at < m.stdin.length ? m.stdin[at++] : undefined
    if (!ctl || !data)
      return NOINPUT
    // 화면에 입력 칸을 띄우게 하고, 값이 올 때까지 이 스레드를 멈춘다.
    flush()
    Atomics.store(ctl, 0, 0)
    postMessage({ type: 'input', id: m.id, prompt })
    Atomics.wait(ctl, 0, 0)
    if (Atomics.load(ctl, 0) !== 1)
      return STOP
    return new TextDecoder().decode(data.slice(0, Atomics.load(ctl, 1)))
  }

  let result = 'error'
  let files: unknown[] = []
  const options = JSON.stringify({ name: m.name, files: m.files ?? [], fixed: m.fixed ?? null })
  const fn = py.globals.get('run_code')
  try {
    const done = JSON.parse(fn(m.code, read, options, ctl ? nap : undefined))
    result = done.result
    files = done.files
  }
  catch (e) {
    // 도우미 밖에서 난 KeyboardInterrupt는 중지로 본다
    if (String(e).includes('KeyboardInterrupt'))
      result = 'stopped'
    else
      emit(String(e), true)
  }
  finally {
    fn.destroy()
  }
  flush()
  postMessage({ type: 'done', id: m.id, result, files })
}

globalThis.onmessage = (e: MessageEvent) => {
  if (e.data.type === 'init')
    init(e.data)
  else if (e.data.type === 'run')
    run(e.data)
}
