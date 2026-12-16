// 빌드 때 녹화한 출력을 녹화한 속도대로 다시 내보낸다. 페이지 안에서 실행할 수 없는 프로그램에 쓴다.

/** 녹화한 줄. t는 실행을 시작한 뒤 그 줄이 나온 때(초) */
export interface RecLine { t: number, text: string, err?: boolean }

export interface ReplayHandlers {
  onOut: (lines: RecLine[]) => void
  /** finished가 false이면 도중에 멈춘 것이다. */
  onDone: (finished: boolean) => void
}

/** 재생을 시작하고, 멈추는 함수를 돌려준다. */
export function replay(lines: RecLine[], duration: number, handlers: ReplayHandlers) {
  const t0 = performance.now()
  let next = 0
  let timer: ReturnType<typeof setTimeout> | undefined
  let over = false

  function step() {
    const now = (performance.now() - t0) / 1000
    const due: RecLine[] = []
    while (next < lines.length && lines[next].t <= now)
      due.push(lines[next++])
    if (due.length)
      handlers.onOut(due)
    // 다음 줄이 나올 때, 줄이 더 없으면 프로그램이 끝난 때에 다시 깬다.
    const wake = next < lines.length ? lines[next].t : duration
    if (next >= lines.length && now >= duration) {
      over = true
      handlers.onDone(true)
      return
    }
    timer = setTimeout(step, Math.max(0, wake * 1000 - (performance.now() - t0)))
  }
  step()

  return () => {
    if (over)
      return
    over = true
    clearTimeout(timer)
    handlers.onDone(false)
  }
}
