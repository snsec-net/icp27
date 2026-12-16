import { parseSync } from '@slidev/parser'
import { definePreparserSetup } from '@slidev/types'
import { planFile } from '../tools/deck.mjs'

/**
 * 제목의 (#) 번호를 Slidev가 덱을 읽는 단계에서 센다 (규칙은 tools/deck.mjs).
 * 채운 제목을 장의 title로 넘기므로 이동 대화상자, 전체 보기, <Toc>, PDF 책갈피가 모두 번호가 든 제목을 쓴다.
 * 본문의 `# 제목 (#)` 줄은 바꾸지 않는다. 화면의 제목은 setup/transformers.ts가 채운다.
 * 본문을 여기서 바꾸면 발표자 화면에서 노트를 저장할 때 (#)가 숫자로 굳어 원본에 적힌다.
 */
export default definePreparserSetup(({ headmatter }) => {
  let plan: ReturnType<typeof planFile> = []
  let at = 0
  let files = 0
  return [{
    name: 'deck-titles',
    // 파일 하나를 자르기 전에 불린다. 파일 전체를 보고 장마다 채울 제목을 정해 둔다.
    transformRawLines(lines) {
      plan = planFile(parseSync(lines.join('\n'), '').slides, headmatter, files++ === 0)
      at = 0
    },
    // 잘라 낸 장마다 파일에 적힌 순서대로 불린다.
    async transformSlide(_content, frontmatter) {
      const d = plan[at++]
      if (d && d.filled && d.filled !== d.title)
        frontmatter.title = d.filled
      return undefined
    },
  }]
})
