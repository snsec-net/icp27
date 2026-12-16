/**
 * 코드 상자의 치수(px). CSS와 JS가 함께 쓰는 수는 이 파일에만 적는다.
 * CodeBox가 이 값을 --cb-fs, --cb-lh, --cb-pad, --cb-gut 변수로 내보내고,
 * 그 위에 겹쳐 그리는 것(실행 줄 띠, 편집 칸, 비교 띠)은 같은 값이나 그 변수를 쓴다.
 * fs와 lh는 styles/index.css의 글자 크기 변수와 같은 값이다.
 */
export interface CodeMetrics {
  /** 글자 크기 */
  fs: number
  /** 줄 높이 */
  lh: number
  /** 줄 영역의 위아래 여백 */
  pad: number
  /** 줄 번호 칸의 너비 */
  gutter: number
}

/** 보통 크기: --fs-code, --lh-code */
export const CODE: CodeMetrics = { fs: 26, lh: 38, pad: 12, gutter: 72 }
/** 긴 코드용 작은 크기: --fs-code-s, --lh-code-s */
export const CODE_DENSE: CodeMetrics = { fs: 22, lh: 34, pad: 10, gutter: 64 }

export function codeMetrics(dense = false): CodeMetrics {
  return dense ? CODE_DENSE : CODE
}

/** 부품의 맨 바깥 요소에 style로 넣을 CSS 변수 */
export function codeVars(m: CodeMetrics): Record<string, string> {
  return {
    '--cb-fs': `${m.fs}px`,
    '--cb-lh': `${m.lh}px`,
    '--cb-pad': `${m.pad}px`,
    '--cb-gut': `${m.gutter}px`,
  }
}

/** 상자 왼쪽 위 탭의 높이 (아래 테두리 포함): --tab-h */
export const TAB_H = 33

/** 계산 과정 사다리(ExprLadder)의 줄 간격. 빨간 상자가 줄 사이에 들어갈 만큼 넓다. */
export const LADDER_LH = CODE.lh + 16
/** 문법 틀(SyntaxForm)의 줄 간격. 채울 자리 칩이 들어갈 만큼 넓다. */
export const SYNTAX_LH = CODE.lh + 12

let checked = false

/** 개발 서버에서 한 번, CSS 변수와 이 파일의 값이 어긋났는지 본다. */
export function checkCodeTokens() {
  if (checked || !import.meta.env.DEV || typeof document === 'undefined')
    return
  checked = true
  const css = getComputedStyle(document.documentElement)
  const pairs: [string, number][] = [
    ['--fs-code', CODE.fs],
    ['--lh-code', CODE.lh],
    ['--fs-code-s', CODE_DENSE.fs],
    ['--lh-code-s', CODE_DENSE.lh],
    ['--tab-h', TAB_H],
  ]
  for (const [name, want] of pairs) {
    const got = Number.parseFloat(css.getPropertyValue(name))
    if (got !== want)
      console.warn(`metrics.ts: ${name}는 ${got}px인데 metrics.ts의 값은 ${want}px이다`)
  }
}
