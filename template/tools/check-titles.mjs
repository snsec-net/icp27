// 간지의 꼭지와 슬라이드 제목을 대조한다. 기준은 ppt-writeup 스킬의 "간지의 꼭지와 제목 묶기"이다.
//   npm run check -- week_01            걸린 곳만 알려 준다 (없으면 종료 코드 0, 있으면 1). 덱을 적지 않으면 모든 덱
//   npm run check -- week_01 --list     절, 꼭지, 번호를 채운 제목을 쪽 번호와 함께 모두 적는다
//   node template/tools/check-titles.mjs week_01/slides.md   덱 파일을 바로 줄 때 (tools/cli.mjs가 이렇게 부른다)
//
// 찾는 것
//   [꼭지]      절의 꼭지 목록(머리말 sections의 items)에 없는 앞머리로 시작하는 제목
//   [빈 꼭지]   그 앞머리로 시작하는 제목이 하나도 없는 꼭지
//   [절]        section이 없거나 머리말 sections에 없는 번호인 본문 슬라이드
//   [긴 번호]   한 번호가 7장 이상 이어지는 꼭지
//   [한 장 번호] 장이 하나뿐인데 (#)가 붙은 제목 (화면에는 번호 없이 나온다)
//   [줄표]      em dash가 둘 이상인 제목
//   [쪽 번호]   가리키는 id가 없는 <PageRef>, 여러 장에 붙은 같은 id
//   [용어]      쓰지 않기로 한 말 (tools/terms.json의 avoid: 2026년 덱의 쓰임새에 맞춘 목록),
//               영어를 두 번 붙인 용어 (영어 병기는 첫 등장에만: <Term en="variable">변수</Term>, 부품 속성 안에서는 {변수|variable})
//
// 대조에서 빼는 장: 표지, 학습 목표, CONTENTS, 간지, 맺음, 공지, 부록(맺음 뒤의 장).
// exercise 레이아웃은 배지(Exercise, Quiz)가 앞머리 구실을 하므로 꼭지 목록에 없어도 알리지 않는다.
// 꼭지를 적지 않은 절(문자열만 적은 절)은 대조하지 않는다.
import { existsSync, readFileSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import process from 'node:process'
import { fileURLToPath } from 'node:url'
import { load } from '@slidev/parser/fs'
import { describe, norm, plain, sectionList, titleHead } from './deck.mjs'

const args = process.argv.slice(2)
const list = args.includes('--list')
const files = args.filter(a => !a.startsWith('--'))
if (!files.length) {
  console.error('사용법: node template/tools/check-titles.mjs <덱 파일> ... [--list]   (보통은 npm run check -- <덱>)')
  process.exit(1)
}

/** 앞머리를 견줄 때 쓰는 글자. 끝에 붙은 괄호 풀이는 한쪽에만 있어도 같은 꼭지로 본다: `크리덴셜 스터핑 (Credential stuffing)` */
function keys(title) {
  const head = norm(titleHead(title))
  return [head, head.replace(/\s*\([^()]*\)\s*$/, '').trim()].filter(Boolean)
}
const same = (a, b) => keys(a).some(k => keys(b).includes(k))

/** 쓰지 않기로 한 말과 그 자리에 쓸 말 */
const AVOID = Object.entries(JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'terms.json'), 'utf8')).avoid)

async function check(file) {
  const path = resolve(file)
  if (!existsSync(path)) {
    console.error(`${file}: 파일이 없습니다`)
    return 1
  }
  const root = dirname(path)
  const deck = await load({ userRoot: root, roots: [root] }, path)
  const head = deck.headmatter ?? {}
  const sections = sectionList(head)
  const slides = deck.slides.map(s => ({ title: s.title, frontmatter: s.frontmatter, file: s.source.filepath }))
  const info = describe(slides, head)
  const where = i => `${i + 1}쪽 (${relative(process.cwd(), deck.slides[i].source.filepath)}:${deck.slides[i].source.start + 1})`
  const found = []
  const add = (kind, i, text) => found.push({ kind, i, text })

  const ids = new Map()
  deck.slides.forEach((s, i) => {
    const id = s.frontmatter?.id
    if (id != null)
      ids.set(String(id), [...(ids.get(String(id)) ?? []), i])
  })
  for (const [id, at] of ids) {
    if (at.length > 1)
      add('쪽 번호', at[1], `id "${id}"가 ${at.map(i => `${i + 1}쪽`).join(', ')}에 함께 붙어 있음. <PageRef>는 앞 장을 가리킴`)
  }

  // 용어: 쓰지 않기로 한 말, 영어를 두 번 붙인 용어
  const glossed = new Map()
  deck.slides.forEach((s, i) => {
    const text = `${s.title ?? ''}\n${String(s.content ?? '').replace(/<!--[\s\S]*?-->/g, '')}`
    for (const [bad, good] of AVOID) {
      if (text.includes(bad))
        add('용어', i, `"${bad}": 이 과목에서는 "${good}"`)
    }
    const terms = [
      ...[...text.matchAll(/<Term\s+en="([^"]+)"\s*>([^<]+)<\/Term>/g)].map(m => ({ ko: m[2].trim(), en: m[1] })),
      ...[...text.matchAll(/\{([^{}|\n]+)\|([^{}|\n]+)\}/g)].map(m => ({ ko: m[1].trim(), en: m[2].trim() })),
    ]
    // 제목은 title과 content에 함께 들어 있어 한 장에서 두 번 잡힌다. 장마다 용어 하나는 한 번만 센다.
    for (const t of new Map(terms.map(t => [t.ko, t])).values()) {
      const first = glossed.get(t.ko)
      if (first)
        add('용어', i, `"${t.ko}": 영어를 ${first.i + 1}쪽에서 이미 붙임${first.en === t.en ? '' : ` (${first.en}와 ${t.en}로 서로 다름)`}`)
      else
        glossed.set(t.ko, { i, en: t.en })
    }
  })

  // 꼭지마다 그 앞머리로 시작하는 장의 수
  const used = new Map()
  info.forEach((d, i) => {
    const s = deck.slides[i]
    const shown = plain(d.title)

    for (const m of String(s.content ?? '').matchAll(/<PageRef\b[^>]*?\bto=(["'])(.*?)\1/g)) {
      if (!ids.has(m[2]))
        add('쪽 번호', i, `<PageRef to="${m[2]}" />가 가리키는 id가 없음`)
    }
    if ((shown.match(/—/g) ?? []).length > 1)
      add('줄표', i, `"${shown}": em dash가 ${(shown.match(/—/g) ?? []).length}개. 제목 안의 em dash는 꼭지와 세부를 가르는 하나만`)
    if (d.mark && d.n === 1)
      add('한 장 번호', i, `"${shown}": 같은 꼭지로 이어지는 장이 없어 번호 없이 나옴. (#)를 빼거나 이어지는 장의 제목을 맞춤`)
    if (d.mark && d.n >= 7 && d.k === 1)
      add('긴 번호', i, `"${plain(d.filled)}": 한 번호가 ${d.n}장 이어짐. 꼭지를 나누고 간지에도 꼭지를 더함`)

    if (d.appendix || !['body', 'exercise'].includes(d.kind) || !sections.length)
      return
    if (!d.section) {
      if (d.kind === 'body')
        add('절', i, `"${shown}": section이 ${s.frontmatter?.section == null ? '없음' : `${s.frontmatter.section}인데 머리말 sections는 ${sections.length}개`}`)
      return
    }
    if (!d.section.items.length)
      return
    // exercise 레이아웃의 앞머리는 배지다. 꼭지 목록에 Exercise나 Quiz를 적어 두었으면 그 꼭지의 장으로 센다.
    const title = d.kind === 'exercise' ? (s.frontmatter?.kind === 'quiz' ? 'Quiz' : 'Exercise') : d.title
    const item = d.section.items.find(it => same(it, title))
    if (item)
      used.set(`${d.section.index}\u0000${item}`, (used.get(`${d.section.index}\u0000${item}`) ?? 0) + 1)
    else if (d.kind === 'body')
      add('꼭지', i, `"${shown}": ${d.section.no}절 "${d.section.title}"의 꼭지에 없는 앞머리. 꼭지: ${d.section.items.join(' / ')}`)
  })
  for (const sec of sections) {
    for (const it of sec.items) {
      if (!used.has(`${sec.index}\u0000${it}`)) {
        const at = info.findIndex(d => d.kind === 'divider' && d.section?.index === sec.index)
        add('빈 꼭지', at < 0 ? 0 : at, `${sec.no}절 "${sec.title}"의 꼭지 "${it}": 이 앞머리로 시작하는 제목 없음`)
      }
    }
  }

  const name = relative(process.cwd(), path)
  console.log(`${name}: ${info.length}장, 절 ${sections.length}개, 꼭지 ${sections.reduce((n, s) => n + s.items.length, 0)}개`)
  if (list) {
    let last
    info.forEach((d, i) => {
      const part = d.appendix ? '부록' : d.section ? `${d.section.no}. ${d.section.title}` : ''
      if (part !== last && ['body', 'exercise', 'divider'].includes(d.kind)) {
        console.log(`\n  ${part || '(절 없음)'}${d.section?.items.length && !d.appendix ? `: ${d.section.items.join(' / ')}` : ''}`)
        last = part
      }
      const tag = d.kind === 'body' ? '' : ` [${d.kind}]`
      console.log(`  ${String(i + 1).padStart(4)}  ${plain(d.filled) || '(제목 없음)'}${tag}`)
    })
    console.log('')
  }
  found.sort((a, b) => a.i - b.i)
  for (const f of found)
    console.log(`  [${f.kind}] ${where(f.i)} ${f.text}`)
  console.log(found.length ? `  걸린 곳 ${found.length}건` : '  걸린 곳 없음')
  return found.length ? 1 : 0
}

let code = 0
for (const f of files)
  code = Math.max(code, await check(f))
process.exit(code)
