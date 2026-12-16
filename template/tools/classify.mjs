// Shiki가 낸 토큰을 덱의 색 분류(kw, str, num, fn, com, op, id)로 바꾼다.
// 빌드 스크립트(tokens.mjs)와 브라우저의 편집 상자(RunCode)가 같은 함수를 써서 색이 어긋나지 않는다.
export const SHIKI_OPTIONS = { lang: 'python', theme: 'github-light', includeExplanation: true }

export function classify(text, scopes) {
  const has = s => scopes.some(x => x.includes(s))
  if (has('comment')) return 'com'
  if (has('string')) return 'str'
  if (has('constant.numeric') || has('constant.language')) return 'num'
  if (has('keyword.operator')) return /^[a-z]+$/.test(text.trim()) ? 'kw' : 'op'
  if (has('keyword') || has('storage.type')) return 'kw'
  if (has('entity.name.function') || has('support.function') || has('meta.function-call.generic')) return 'fn'
  if (has('punctuation')) return 'op'
  return 'id'
}

/** codeToTokensBase(code, SHIKI_OPTIONS)의 결과를 줄마다 [{ t, c }]로 바꾼다. */
export function toParts(lines) {
  return lines.map((line) => {
    const parts = []
    for (const tok of line) {
      for (const ex of tok.explanation ?? [{ content: tok.content, scopes: [] }]) {
        const c = classify(ex.content, ex.scopes.map(s => s.scopeName))
        const last = parts[parts.length - 1]
        if (last && (last.c === c || !ex.content.trim()))
          last.t += ex.content
        else
          parts.push({ t: ex.content, c })
      }
    }
    return parts
  })
}
