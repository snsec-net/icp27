/**
 * 덱의 짜임 규칙. 절과 꼭지, 제목의 (#) 번호, 꼭지 대조에서 빼는 장을 한곳에서 정한다.
 * setup/preparser.ts와 setup/transformers.ts (Slidev가 덱을 읽을 때), tools/check-titles.mjs (Node),
 * components/Roadmap.vue (브라우저)가 함께 쓴다. 양쪽에서 읽히도록 다른 모듈을 import하지 않는다.
 *
 * 머리말
 *   sections:
 *     - title: 반복문                      절 이름
 *       items: [for 문의 구조, for 문의 실행 과정]   그 절의 꼭지
 *     - 함수                               꼭지를 적지 않는 절은 이름만
 *   sectionStart: 4                        첫 절의 번호 (없으면 1)
 *
 * 제목
 *   # 꼭지 (#)             같은 꼭지로 이어지는 장을 세어 (1/3), (2/3)...
 *   # 꼭지 (#)—그 장의 주제
 *   # 꼭지—세부 (#)        세부까지 같은 장끼리 센다
 *   장이 하나뿐이면 번호를 붙이지 않는다.
 */

/** 제목에 적는 번호 자리 */
export const MARK = '(#)'
const RE_MARK = /\s*\(#\)/
const RE_NUMBER = /\s*\(\d+\s*\/\s*\d+\)/

/** 틀을 이루는 장의 레이아웃. 절 번호와 꼭지 대조에서 빠진다. */
const FRAME = {
  'cover-page': 'cover',
  'cover': 'cover',
  'goals': 'goals',
  'contents': 'contents',
  'divider': 'divider',
  'closing': 'closing',
  'notice': 'notice',
}

/**
 * 머리말의 sections를 절 목록으로 바꾼다. 문자열만 적은 절은 꼭지가 없는 절이다.
 * @returns {{ index: number, no: number, title: string, items: string[] }[]} index는 슬라이드의 section 값(1부터), no는 화면에 보이는 번호
 */
export function sectionList(head) {
  const raw = Array.isArray(head?.sections) ? head.sections : []
  const start = Number.isFinite(Number(head?.sectionStart)) && head?.sectionStart != null ? Math.trunc(Number(head.sectionStart)) : 1
  return raw.map((s, i) => {
    const o = s && typeof s === 'object' && !Array.isArray(s) ? s : { title: s }
    return {
      index: i + 1,
      no: start + i,
      title: text(o.title),
      items: Array.isArray(o.items) ? o.items.map(text) : [],
    }
  })
}

function text(v) {
  return v == null ? '' : String(v).trim()
}

/** 제목에서 태그를 걷어 낸 글자. `<Term en="loop">루프</Term> 제어변수` → `루프 제어변수` */
export function plain(title) {
  return text(title).replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim()
}

/** 앞머리끼리 견줄 때 쓰는 글자. 코드 표시(`)와 강조 표시(*)는 있든 없든 같은 것으로 본다. */
export function norm(title) {
  return plain(title).replace(/[`*]/g, '').replace(/\s+/g, ' ').trim()
}

/** 앞머리: 제목에서 번호와 세부를 뺀 부분. `꼭지 (2/3)—세부`, `꼭지—세부 (#)`, `꼭지 (#)` → `꼭지` */
export function titleHead(title) {
  return plain(plain(title).split('—')[0].replace(RE_MARK, '').replace(RE_NUMBER, ''))
}

/** 번호를 함께 세는 묶음의 이름: (#) 앞까지의 글자. (#)가 없으면 null */
export function titleKey(title) {
  const m = RE_MARK.exec(text(title))
  return m ? norm(text(title).slice(0, m.index)) : null
}

/** (#) 자리에 번호를 채운다. 장이 하나뿐이면 자리를 지운다. */
export function fillTitle(title, k, n) {
  return text(title).replace(RE_MARK, n > 1 ? ` (${k}/${n})` : '')
}

/**
 * 장마다 무슨 장인지와 (#) 번호를 정한다.
 * @param {{ title?: string, frontmatter?: Record<string, any>, file?: string }[]} slides 화면에 나오는 장을 덱 순서대로
 * @param {Record<string, any>} head 덱 머리말
 * @param {boolean} entry 덱의 첫 파일인지. 첫 장에 레이아웃이 없으면 표지로 본다.
 */
export function describe(slides, head = {}, entry = true) {
  const sections = sectionList(head)
  const runs = new Map()
  let appendix = false
  let segment = 0
  const out = slides.map((s, i) => {
    const fm = s.frontmatter ?? {}
    const layout = text(fm.layout ?? head?.defaults?.layout) || (entry && i === 0 ? 'cover' : 'default')
    const frame = FRAME[layout]
    // 간지, 표지 같은 틀 장을 지나면 번호 묶음이 끊긴다. 공지는 끊지 않는다.
    if (frame && frame !== 'notice')
      segment++
    const section = sections[Number(fm.section) - 1]
    const title = text(s.title)
    const key = titleKey(title)
    const d = {
      layout,
      /** cover, goals, contents, divider, closing, notice, exercise, body */
      kind: frame ?? (layout === 'exercise' ? 'exercise' : 'body'),
      /** Thank you 뒤에 오는 장 */
      appendix,
      section,
      title,
      head: titleHead(title),
      mark: key !== null,
      k: 0,
      n: 0,
      /** (#)를 채운 제목. 제목이 없는 간지와 CONTENTS에는 절 이름과 'CONTENTS'를 준다. */
      filled: title,
    }
    if (!title && frame === 'divider' && section)
      d.filled = section.title
    if (!title && frame === 'contents')
      d.filled = 'CONTENTS'
    if (key !== null) {
      const run = [s.file ?? '', appendix ? 'appendix' : 'body', segment, fm.section ?? '', key].join('\u0000')
      if (!runs.has(run))
        runs.set(run, [])
      runs.get(run).push(d)
    }
    if (frame === 'closing')
      appendix = true
    return d
  })
  for (const run of runs.values()) {
    run.forEach((d, i) => {
      d.k = i + 1
      d.n = run.length
      d.filled = fillTitle(d.title, d.k, d.n)
    })
  }
  return out
}

/**
 * Slidev 파서가 한 파일에서 잘라 낸 장들(숨긴 장 포함)에 describe의 결과를 맞춰 준다.
 * 숨긴 장(hide, disabled)과 다른 파일을 끌어오는 장(src)의 자리는 null이다.
 */
export function planFile(parsed, head = {}, entry = true) {
  const shown = parsed.filter(s => !s.frontmatter?.disabled && !s.frontmatter?.hide && !s.frontmatter?.src)
  const described = describe(shown, head, entry)
  return parsed.map(s => described[shown.indexOf(s)] ?? null)
}

/**
 * 장의 본문에서 제목 줄을 찾는다. 코드 블록 밖의 첫 제목 줄이며 Slidev가 제목으로 삼는 줄과 같다.
 * @returns {{ start: number, end: number, line: string } | null} start와 end는 본문 안의 글자 위치
 */
export function findTitleLine(content) {
  let fence = null
  let pre = false
  let at = 0
  for (const line of content.split('\n')) {
    const start = at
    at += line.length + 1
    if (pre) {
      pre = !/<\/pre\s*>/i.test(line)
      continue
    }
    const open = /^\s*(`{3,}|~{3,})/.exec(line)
    if (fence) {
      if (open && open[1][0] === fence[0] && open[1].length >= fence.length && line.trim() === open[1])
        fence = null
      continue
    }
    if (open) {
      fence = open[1]
      continue
    }
    if (/^\s*<pre(?:[\t >]|$)/i.test(line)) {
      pre = !/<\/pre\s*>/i.test(line)
      continue
    }
    if (/^#+ .*$/.test(line))
      return { start, end: start + line.length, line }
  }
  return null
}

export { RE_MARK }
