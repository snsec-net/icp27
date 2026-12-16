// 덱(slides.md)에서 배포용 덱의 내용을 만든다. tools/export.mjs가 이것을 덱 폴더의 임시 파일로 써서 내보낸 뒤 지운다.
// 배포용 덱은 덱 폴더 안에 있어야 한다. Slidev가 덱 파일이 있는 폴더에서 data, public, 머리말의 addons 경로를 찾기 때문이다.
// 슬라이드 frontmatter의 `handout: [..]` 또는 `handout: last`를 Slidev의 `export.clicks`로 옮긴다.
// handout이 없는 슬라이드는 마지막 상태 한 쪽만 나간다 (--with-clicks 없이 내보내므로).
// 고치는 곳은 슬라이드 frontmatter 안의 handout 줄뿐이다. 머리말(sections 등), 본문, 제목의 (#)는 그대로 두므로
// 배포용 덱의 번호와 쪽 번호도 Slidev가 덱을 읽을 때 같은 규칙(setup/preparser.ts)으로 채워진다.
import { readFileSync } from 'node:fs'
import { basename } from 'node:path'
import { parseSync } from '@slidev/parser'

/**
 * @param {string} input 덱 파일의 경로
 * @returns {{ text: string, count: number }} 배포용 덱의 내용과, handout 상태를 옮긴 슬라이드의 수
 */
export function makeHandout(input) {
  const lines = readFileSync(input, 'utf8').split(/\r?\n/)
  let count = 0
  // 뒤에서부터 고쳐야 앞 슬라이드의 줄 번호가 밀리지 않는다.
  for (const slide of parseSync(lines.join('\n'), input).slides.reverse()) {
    const value = slide.frontmatter?.handout
    if (slide.frontmatterStyle !== 'frontmatter' || value == null || value === false)
      continue
    if (slide.frontmatter.export != null) {
      console.warn(`${basename(input)}:${slide.start + 1} export가 이미 있어 handout을 옮기지 않았습니다`)
      continue
    }
    // frontmatter는 여는 --- 다음 줄부터 닫는 --- 앞 줄까지다.
    const at = lines.findIndex((line, i) => i > slide.start && i < slide.contentStart - 1 && /^handout:/.test(line))
    if (at < 0)
      continue
    // handout 값이 여러 줄에 걸쳐 있으면 그 끝 다음에 넣는다.
    let end = at + 1
    while (end < slide.contentStart - 1 && /^\s+\S/.test(lines[end]))
      end++
    const inline = /^handout:\s*(\S.*)$/.exec(lines[at])?.[1]
    lines.splice(end, 0, 'export:', `  clicks: ${inline ?? JSON.stringify(value)}`)
    count++
  }
  // 배포용 덱 표시. 부품이 이 값을 보고 "지목 → 공개" 두 박자를 한 박자로 합친다 (composables/useSteps.ts).
  // 그래서 handout의 번호는 ask를 쓰든 안 쓰든 같다.
  if (lines[0] === '---' && !lines.some((line, i) => i < 40 && /^handoutMode:/.test(line)))
    lines.splice(1, 0, 'handoutMode: true')
  return { text: lines.join('\n'), count }
}
