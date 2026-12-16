import type { MarkdownTransformContext } from '@slidev/types'
import { parseSync } from '@slidev/parser'
import { defineTransformersSetup } from '@slidev/types'
import { findTitleLine, planFile, RE_MARK } from '../tools/deck.mjs'

/**
 * 화면에 그리는 제목 줄의 (#)를 번호로 바꾼다. 번호는 setup/preparser.ts와 같은 규칙(tools/deck.mjs)으로 센다.
 * 장을 화면용으로 바꾸는 단계에서만 고치므로 덱 파일과 편집기에는 (#)가 그대로 남는다.
 */
const plans = new Map<string, { raw: string, plan: ReturnType<typeof planFile> }>()

function fillTitleNumber({ s, slide, options }: MarkdownTransformContext) {
  const title = findTitleLine(s.original)
  if (!title || !RE_MARK.test(title.line))
    return
  const source = slide.source
  const raw = options.data.markdownFiles[source.filepath]?.raw ?? ''
  let cached = plans.get(source.filepath)
  if (cached?.raw !== raw) {
    cached = { raw, plan: planFile(parseSync(raw, source.filepath).slides, options.data.headmatter, source.filepath === options.entry) }
    plans.set(source.filepath, cached)
  }
  const d = cached.plan[source.index]
  s.overwrite(title.start, title.end, title.line.replace(RE_MARK, d && d.n > 1 ? ` (${d.k}/${d.n})` : ''))
}

export default defineTransformersSetup(() => ({
  pre: [fillTitleNumber],
  preCodeblock: [],
  postCodeblock: [],
  post: [],
}))
