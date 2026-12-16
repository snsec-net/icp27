/**
 * 긴 출력의 가운데를 줄인다. spec은 [앞에 남길 줄 수, 끝에 남길 줄 수]이다.
 * OutputBox와 RunFile이 정적인 모습에서 쓴다. RunCode, Runs, TraceViewer는 elide 속성을 그대로 넘긴다.
 */
export interface Elided<T> { head: T[], hidden: number, tail: T[] }

export function elideRows<T>(rows: T[], spec?: number[] | null): Elided<T> {
  if (!spec || !spec.length)
    return { head: rows, hidden: 0, tail: [] }
  const head = Math.max(0, Math.floor(spec[0] ?? 0))
  const tail = Math.max(0, Math.floor(spec[1] ?? 0))
  const hidden = rows.length - head - tail
  // 한 줄을 줄이면 생략 표시가 그 자리를 차지한다. 두 줄 이상 줄어들 때만 줄인다.
  if (hidden < 2)
    return { head: rows, hidden: 0, tail: [] }
  return { head: rows.slice(0, head), hidden, tail: tail ? rows.slice(rows.length - tail) : [] }
}

/** 줄인 자리에 적는 한 줄 */
export function elideLabel(hidden: number) {
  return `… (${hidden.toLocaleString()}줄 생략) …`
}
