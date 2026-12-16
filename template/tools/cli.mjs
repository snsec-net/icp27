// 주차별 강의자료의 명령줄. package.json이 있는 폴더(template과 week_01의 위 폴더)에서 npm run으로 부른다.
// 덱은 slides.md가 든 폴더이고, 그 폴더의 경로를 적는다: week_01, template/catalog, template/sample.
// 덱마다 slides.md, examples/, data/, public/이 있고, 부품과 도구는 모두 template의 것을 쓴다.
// 새 덱은 week_01 폴더를 본떠 만든다. 덱은 머리말의 addons로 template을 불러 쓴다: '@/../template' (@/는 그 덱의 폴더).
import { spawnSync } from 'node:child_process'
import { existsSync, readdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { basename, dirname, join, relative, resolve, sep } from 'node:path'
import process from 'node:process'
import { fileURLToPath } from 'node:url'

const USAGE = `사용법
  npm run dev -- <덱> [Slidev 옵션]    개발 서버를 띄운다. 예: npm run dev -- week_01 --port 3031
  npm run data [-- <덱> ...]           예제(examples)에서 데이터(data)를 다시 만든다. 덱을 적지 않으면 모든 덱
  npm run check [-- <덱> ...] [--list] 간지의 꼭지와 제목, 용어를 점검한다. 덱을 적지 않으면 모든 덱
  npm run export -- <덱> ... [--png]   PDF 두 벌을 덱 폴더에 내보낸다. --png를 주면 단계마다 그림도 (<덱>/png/)
  npm run build -- <덱> ...            정적 사이트를 dist/<덱>/에 만든다. 주소는 /<덱>/
덱은 slides.md가 든 폴더이다. 예: week_01, template/catalog`

const TOOLS = dirname(fileURLToPath(import.meta.url))
/** package.json과 node_modules가 있는 폴더 */
const ROOT = resolve(TOOLS, '..', '..')
const SLIDEV = createRequire(import.meta.url).resolve('@slidev/cli/bin/slidev.mjs')

function fail(message) {
  console.error(`${message}\n\n${USAGE}`)
  process.exit(1)
}

/** ROOT 아래에서 slides.md가 든 폴더를 찾는다. 두 단계까지 내려가고, 덱 폴더 안으로는 들어가지 않는다. */
function findDecks(dir = ROOT, depth = 2) {
  const found = []
  for (const entry of readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name < b.name ? -1 : 1)) {
    if (!entry.isDirectory() || entry.name.startsWith('.') || ['node_modules', 'dist'].includes(entry.name))
      continue
    const sub = join(dir, entry.name)
    if (existsSync(join(sub, 'slides.md')))
      found.push(sub)
    else if (depth > 1)
      found.push(...findDecks(sub, depth - 1))
  }
  return found
}

/** 덱 폴더의 이름. ROOT에서 본 경로를 /로 이어 적는다: week_01, template/catalog */
const nameOf = dir => relative(ROOT, dir).split(sep).join('/')

/** 명령줄에 적은 덱을 폴더로 바꾼다. slides.md의 경로를 적어도 된다. */
function deckOf(arg) {
  // npm run은 ROOT에서 돌지만, 하위 폴더에서 불렀으면 그 폴더에서 본 경로도 받는다.
  for (const base of [ROOT, process.env.INIT_CWD].filter(Boolean)) {
    let dir = resolve(base, arg)
    if (basename(dir) === 'slides.md')
      dir = dirname(dir)
    if (existsSync(join(dir, 'slides.md')) && !relative(ROOT, dir).startsWith('..'))
      return dir
  }
  return fail(`${arg}: slides.md가 든 폴더가 아니다. 지금 있는 덱: ${findDecks().map(nameOf).join(', ')}`)
}

/**
 * Slidev가 덱 폴더에 만드는 작은 캐시(node_modules/.slidev)를 Finder에서 가린다.
 * 지우지는 않는다. 같은 덱의 개발 서버가 떠 있으면 그 폴더를 쓰고 있다.
 */
function hideCache(dir) {
  const cache = join(dir, 'node_modules')
  if (process.platform === 'darwin' && existsSync(cache))
    spawnSync('chflags', ['hidden', cache])
}

/** Slidev를 덱 폴더에서 실행한다. 실패하면 예외를 던진다. */
function slidev(args, cwd) {
  hideCache(cwd)
  const r = spawnSync(process.execPath, [SLIDEV, ...args], { cwd, stdio: 'inherit' })
  hideCache(cwd)
  if (r.status !== 0)
    throw new Error(`slidev ${args[0]}가 실패했다 (종료 코드 ${r.status ?? r.signal})`)
}

const [command, ...rest] = process.argv.slice(2)
const flags = rest.filter(a => a.startsWith('--'))
const named = rest.filter(a => !a.startsWith('--'))
/** 알 수 없는 옵션을 걸러 낸다. */
function allow(...known) {
  const unknown = flags.filter(f => !known.includes(f))
  if (unknown.length)
    fail(`${command}: 모르는 옵션 ${unknown.join(' ')}`)
}

let ok = true
try {
  if (command === 'dev') {
    // 덱 뒤에 적은 것은 모두 Slidev에 넘긴다 (--port 3031, --open, --remote).
    if (!rest.length || rest[0].startsWith('--'))
      fail('dev: 덱을 하나 적는다')
    slidev(['slides.md', ...rest.slice(1)], deckOf(rest[0]))
  }
  else if (command === 'data') {
    allow()
    const { buildData } = await import('./data.mjs')
    for (const dir of named.length ? named.map(deckOf) : findDecks())
      ok = await buildData(dir, nameOf(dir)) && ok
  }
  else if (command === 'check') {
    allow('--list')
    const files = (named.length ? named.map(deckOf) : findDecks()).map(dir => join(dir, 'slides.md'))
    ok = spawnSync(process.execPath, [join(TOOLS, 'check-titles.mjs'), ...files, ...flags], { cwd: ROOT, stdio: 'inherit' }).status === 0
  }
  else if (command === 'export') {
    allow('--png')
    if (!named.length)
      fail('export: 덱을 적는다')
    const { exportDeck } = await import('./export.mjs')
    for (const dir of named.map(deckOf))
      exportDeck(dir, slidev, { png: flags.includes('--png') })
  }
  else if (command === 'build') {
    allow()
    if (!named.length)
      fail('build: 덱을 적는다')
    for (const dir of named.map(deckOf)) {
      const name = nameOf(dir)
      slidev(['build', 'slides.md', '--base', `/${name.split('/').map(encodeURIComponent).join('/')}/`, '--out', join(ROOT, 'dist', name)], dir)
    }
  }
  else {
    fail(command ? `${command}: 모르는 명령` : '명령을 적는다')
  }
}
catch (e) {
  console.error(e.message)
  ok = false
}
process.exit(ok ? 0 : 1)
