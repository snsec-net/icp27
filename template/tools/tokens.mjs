// 생성기가 낸 데이터의 코드를 Shiki로 토큰화해 색 분류를 붙인다. tools/data.mjs가 실행 추적과 대화창 세션마다 부른다.
import { createHighlighter } from 'shiki'
import { SHIKI_OPTIONS, toParts } from './classify.mjs'

const hl = await createHighlighter({ themes: ['github-light'], langs: ['python'] })

/** data에 tokens를 더해 돌려준다. 대상은 source, 대화창의 entries, 폴더 예제의 옆 모듈이다. */
export function addTokens(data) {
  if (data.source)
    data.tokens = toParts(hl.codeToTokensBase(data.source.replace(/\n$/, ''), SHIKI_OPTIONS))
  for (const entry of data.entries ?? [])
    entry.tokens = toParts(hl.codeToTokensBase(entry.src.join('\n'), SHIKI_OPTIONS))
  // 폴더 예제의 옆 모듈. RunCode가 파일 탭에서 색칠해 보인다.
  for (const file of data.files ?? []) {
    if (file.name.endsWith('.py') && typeof file.text === 'string')
      file.tokens = toParts(hl.codeToTokensBase(file.text.replace(/\n$/, ''), SHIKI_OPTIONS))
  }
  return data
}
