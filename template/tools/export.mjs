// 덱 하나를 PDF 두 벌로 내보낸다. 결과는 덱 폴더 안에 덱 제목(머리말의 title)으로 둔다.
//   npm run export -- week_01          (tools/cli.mjs가 덱마다 exportDeck을 부른다)
//     week_01/<제목>.pdf               배포용. 슬라이드의 `handout: [..]`에 적은 상태만 실린다
//     week_01/<제목> (단계 포함).pdf    단계마다 한 쪽
//   npm run export -- week_01 --png
//     week_01/png/                     단계마다 그림 한 장도 함께. 폴더를 비우고 다시 쓴다
// 배포용은 tools/handout.mjs가 만든 내용을 덱 폴더의 임시 파일(.handout-<번호>.md)에 써서 내보내고, 끝나면 지운다.
import { readFileSync, rmSync, writeFileSync } from 'node:fs'
import { basename, join } from 'node:path'
import process from 'node:process'
import { parseSync } from '@slidev/parser'
import { makeHandout } from './handout.mjs'

/** 덱 제목을 파일 이름으로 쓸 수 있게 다듬는다. 제목이 없으면 덱 폴더의 이름이다. */
function fileTitle(deckDir) {
  const entry = join(deckDir, 'slides.md')
  const first = parseSync(readFileSync(entry, 'utf8'), entry).slides[0]
  const title = String(first?.frontmatter?.title ?? first?.title ?? '').replace(/<[^>]+>/g, '')
  // 파일 이름에 쓸 수 없는 글자(/ \ : * ? " < > |)는 -로 바꾼다.
  return title.replace(/[/\\:*?"<>|\p{Cc}]/gu, '-').replace(/\s+/g, ' ').trim() || basename(deckDir)
}

/**
 * @param {string} deckDir 덱 폴더의 절대 경로
 * @param {(args: string[], cwd: string) => void} slidev Slidev를 실행하는 함수. 실패하면 예외를 던진다.
 * @param {{ png?: boolean }} options
 */
export function exportDeck(deckDir, slidev, { png = false } = {}) {
  const title = fileTitle(deckDir)
  slidev(['export', 'slides.md', '--with-clicks', '--output', join(deckDir, `${title} (단계 포함).pdf`)], deckDir)

  const handout = `.handout-${process.pid}.md`
  const remove = () => rmSync(join(deckDir, handout), { force: true })
  // 내보내는 도중에 멈춰도 임시 파일을 남기지 않는다.
  const stop = () => {
    remove()
    process.exit(130)
  }
  process.once('SIGINT', stop)
  process.once('SIGTERM', stop)
  try {
    const { text, count } = makeHandout(join(deckDir, 'slides.md'))
    writeFileSync(join(deckDir, handout), text)
    console.log(`배포용: handout 상태를 고른 슬라이드 ${count}장`)
    slidev(['export', handout, '--output', join(deckDir, `${title}.pdf`)], deckDir)
  }
  finally {
    remove()
    process.off('SIGINT', stop)
    process.off('SIGTERM', stop)
  }

  if (png) {
    rmSync(join(deckDir, 'png'), { recursive: true, force: true })
    slidev(['export', 'slides.md', '--with-clicks', '--format', 'png', '--output', join(deckDir, 'png')], deckDir)
  }
}
