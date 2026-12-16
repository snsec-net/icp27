import type { HighlighterCore } from 'shiki/core'
import { createHighlighterCore } from 'shiki/core'
import { createOnigurumaEngine } from 'shiki/engine/oniguruma'
import { shallowRef } from 'vue'
import { SHIKI_OPTIONS, toParts } from '../tools/classify.mjs'

export interface Tok { t: string, c: string }

// 편집 중인 코드를 브라우저에서 다시 색칠한다. 빌드 때와 같은 문법, 같은 분류 함수를 쓴다.
const highlighter = shallowRef<HighlighterCore>()
let loading: Promise<void> | undefined

export function loadPyTokenizer() {
  loading ??= createHighlighterCore({
    themes: [import('shiki/themes/github-light.mjs')],
    langs: [import('shiki/langs/python.mjs')],
    engine: createOnigurumaEngine(import('shiki/wasm')),
  }).then((h) => {
    highlighter.value = h
  })
  return loading
}

/** 줄마다 [{ t, c }]. 문법을 아직 불러오지 못했으면 undefined. */
export function tokenizePython(code: string): Tok[][] | undefined {
  const h = highlighter.value
  if (!h)
    return undefined
  return toParts(h.codeToTokensBase(code, SHIKI_OPTIONS as any))
}
