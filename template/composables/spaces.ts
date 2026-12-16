/** 띄어쓰기 표시 방식. indent는 줄 앞 들여쓰기만, all은 모든 공백 */
export type SpaceMode = 'indent' | 'all'

export interface Piece { t: string, sp: boolean }

/**
 * 글자열을 보통 글자 조각과 공백 하나짜리 조각으로 나눈다.
 * start는 이 글자열이 줄의 몇 번째 칸에서 시작하는지, indent는 그 줄의 들여쓰기 칸 수이다.
 */
export function splitSpaces(text: string, mode: SpaceMode | undefined, start = 0, indent = 0): Piece[] {
  if (!mode || !text.includes(' '))
    return [{ t: text, sp: false }]
  const out: Piece[] = []
  let run = ''
  for (let k = 0; k < text.length; k++) {
    const marked = text[k] === ' ' && (mode === 'all' || start + k < indent)
    if (marked) {
      if (run)
        out.push({ t: run, sp: false })
      run = ''
      out.push({ t: ' ', sp: true })
    }
    else {
      run += text[k]
    }
  }
  if (run)
    out.push({ t: run, sp: false })
  return out
}
