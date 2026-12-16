// 덱 하나의 예제(examples/)에서 그 덱의 슬라이드가 읽는 데이터(data/)를 모두 다시 만든다.
//   npm run data -- week_01        (tools/cli.mjs가 덱마다 buildData를 부른다)
//
// 무엇을 만들지는 덱이 정한다. 도구에는 덱 이름도 예제 이름도 적지 않는다.
//   1. examples에 든 예제의 종류. 확장자로 가리고, 종류마다 생성기가 하나씩 있다 (KINDS).
//   2. slides.md가 쓰는 부품. 예제를 한 번 더 읽어 제 데이터를 따로 만드는 부품이 있다 (PARTS의 extra).
// 덱이 <부품 name="x">로 가리키는 예제가 examples에 없으면 아무것도 만들지 않고 멈춘다.
//
// 생성기는 예제를 실제로 실행하는 Python 프로그램이다 (python3). 예제의 경로를 받아 JSON을 표준 출력에 쓴다.
// 결과는 모두 tokens.mjs를 거쳐 한 줄짜리 JSON으로 쓴다. 코드가 든 데이터에는 그때 색 분류가 붙는다.
// 모두 성공한 뒤에 덱으로 옮긴다. 하나라도 실패하면 앞서 만든 데이터를 그대로 둔다.
//   <덱>/data/*.json    부품이 읽는 데이터. 통째로 다시 쓰므로 예제가 없어진 데이터는 지워진다.
//   <덱>/public/rec/    예제 프로그램이 만든 그림. 통째로 다시 쓴다.
// 예제의 모양(폴더 예제, .in, .run.json, .rec.json)은 tools/trace.py의 머리말에 있다.
import { spawnSync } from 'node:child_process'
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, unlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, relative } from 'node:path'
import process from 'node:process'
import { fileURLToPath } from 'node:url'
import { load } from '@slidev/parser/fs'
import { addTokens } from './tokens.mjs'

const TOOLS = dirname(fileURLToPath(import.meta.url))

/**
 * 예제의 종류. ext는 예제 파일의 확장자, tool은 생성기, out은 data에 놓이는 파일 이름의 끝이다.
 * 폴더(examples/<name>/)는 py 종류이다. 예제의 종류를 새로 만들면 여기에 한 줄을 더한다.
 */
const KINDS = {
  py: { ext: '.py', tool: 'trace.py', out: '.json', what: '프로그램' },
  repl: { ext: '.repl', tool: 'session.py', out: '.json', what: '대화창에 칠 줄' },
  expr: { ext: '.expr', tool: 'expr_steps.py', out: '.json', what: '산술식' },
  eval: { ext: '.eval', tool: 'eval_steps.py', out: '.eval.json', what: '준비 코드와 식' },
  fmt: { ext: '.fmt', tool: 'fmt_demo.py', out: '.json', what: '형식 지정 코드' },
  read: { ext: '.read', tool: 'file_read_demo.py', out: '.json', what: '파일 내용과 읽기 연산' },
}

/**
 * 데이터를 읽는 부품. 덱에 <부품 name="x">가 있으면 kind 종류의 예제 x가 examples에 있어야 한다.
 * extra가 있는 부품은 그 예제를 생성기 하나에 더 돌려 data/x<out>을 따로 만든다.
 * 데이터를 읽는 부품을 새로 만들면 여기에 한 줄을 더한다.
 */
const PARTS = {
  ArrayTrace: { kind: 'py' },
  CodeArrows: { kind: 'py' },
  CodeNotes: { kind: 'py' },
  Compare: { kind: 'py' },
  ErrorCase: { kind: 'py' },
  IoSample: { kind: 'py' },
  RunCode: { kind: 'py' },
  Runs: { kind: 'py' },
  TraceTable: { kind: 'py' },
  TraceViewer: { kind: 'py' },
  RefTrace: { kind: 'py', extra: { tool: 'objgraph.py', out: '.refs.json' } },
  CallTree: { kind: 'py', extra: { tool: 'calltree.py', out: '.calls.json' } },
  FlowTrace: { kind: 'py', extra: { tool: 'flow.py', out: '.flow.json' } },
  Repl: { kind: 'repl' },
  ExprLadder: { kind: 'expr' },
  EvalSteps: { kind: 'eval' },
  FieldCells: { kind: 'fmt' },
  FileBox: { kind: 'read' },
}

/** 예제 옆에 두는 파일. 예제가 아니라 그 이름의 예제에 딸린 것이다. */
const SIDECARS = ['.in', '.run.json', '.rec.json']

/** examples 폴더를 읽어 예제를 이름순으로 돌려준다: [{ name, kind, path }]. 모르는 파일은 notes에 적는다. */
function listExamples(dir, notes) {
  if (!existsSync(dir))
    return []
  const found = []
  const sidecars = []
  for (const entry of readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name < b.name ? -1 : 1)) {
    const name = entry.name
    if (name.startsWith('.') || name === '__pycache__')
      continue
    if (entry.isDirectory()) {
      found.push({ name, kind: 'py', path: join(dir, name) })
      continue
    }
    const side = SIDECARS.find(s => name.endsWith(s))
    if (side) {
      sidecars.push({ file: name, name: name.slice(0, -side.length) })
      continue
    }
    const kind = Object.keys(KINDS).find(k => name.endsWith(KINDS[k].ext))
    if (kind)
      found.push({ name: name.slice(0, -KINDS[kind].ext.length), kind, path: join(dir, name) })
    else
      notes.push(`examples/${name}: 모르는 종류의 파일이라 건너뛴다`)
  }
  for (const s of sidecars) {
    if (!found.some(e => e.name === s.name))
      notes.push(`examples/${s.file}: 같은 이름의 예제가 없다`)
  }
  return found
}

/** 부품 태그의 속성 글에서 예제 이름을 꺼낸다. Compare는 :panes="[{ name: 'x' }]"에, 나머지는 name="x"에 적는다. */
function namesIn(part, attrs) {
  if (part === 'Compare')
    return [...attrs.matchAll(/\bname:\s*(['"`])(.*?)\1/g)].map(m => m[2])
  return [...attrs.matchAll(/(?:^|\s)name=(["'])(.*?)\1/g)].map(m => m[2])
}

/** 덱이 쓰는 데이터 부품을 찾는다: [{ part, name, where }]. 코드 블록과 주석 안은 보지 않는다. */
async function listUses(deckDir, notes) {
  const deck = await load({ userRoot: deckDir, roots: [deckDir] }, join(deckDir, 'slides.md'))
  const uses = []
  deck.slides.forEach((s, i) => {
    const text = String(s.content ?? '')
      .replace(/^(`{3,}|~{3,})[\s\S]*?^\1[ \t]*$/gm, '')
      .replace(/<!--[\s\S]*?-->/g, '')
    const where = `${relative(deckDir, s.source.filepath)}의 ${i + 1}쪽`
    for (const m of text.matchAll(/<([A-Z][A-Za-z0-9]*)\b((?:[^>"'`]|"[^"]*"|'[^']*'|`[^`]*`)*)>/g)) {
      const [, part, attrs] = m
      if (!PARTS[part])
        continue
      const names = namesIn(part, attrs)
      if (!names.length && /(?:^|\s)(?::|v-bind:)name=/.test(attrs))
        notes.push(`${where} <${part}>: name을 식으로 주어 어느 예제인지 읽지 못했다`)
      for (const name of names)
        uses.push({ part, name, where })
    }
  })
  return uses
}

/** 생성기를 돌려 표준 출력을 돌려준다. 실패하면 무엇을 돌리다 멈췄는지 알리고 예외를 던진다. */
function generate(tool, example, args = []) {
  const r = spawnSync('python3', [join(TOOLS, tool), example.path, ...args], {
    encoding: 'utf8',
    maxBuffer: 1 << 28,
    stdio: ['ignore', 'pipe', 'inherit'],
    // 문자열 해시를 고정한다. 집합을 출력하는 예제의 순서가 빌드마다 같다.
    env: { ...process.env, PYTHONHASHSEED: '0' },
  })
  if (r.error)
    throw new Error(`python3를 실행하지 못했다: ${r.error.message}`)
  if (r.status !== 0)
    throw new Error(`${tool}가 ${relative(dirname(dirname(example.path)), example.path)}에서 실패했다 (종료 코드 ${r.status})`)
  return r.stdout
}

/**
 * 덱 하나의 데이터를 다시 만든다.
 * @param {string} deckDir 덱 폴더의 절대 경로
 * @param {string} label 알림에 적을 덱 이름 (week_01)
 * @returns {Promise<boolean>} 성공했는지
 */
export async function buildData(deckDir, label) {
  const notes = []
  const examples = listExamples(join(deckDir, 'examples'), notes)
  const uses = await listUses(deckDir, notes)

  // 만들 것을 먼저 모두 정한다: data에 놓일 파일 이름 -> { tool, example }
  const jobs = new Map()
  const problems = []
  const add = (file, job) => {
    const before = jobs.get(file)
    if (before && (before.tool !== job.tool || before.example !== job.example))
      problems.push(`data/${file}을 만드는 예제가 둘이다: ${relative(deckDir, before.example.path)}, ${relative(deckDir, job.example.path)}`)
    else
      jobs.set(file, job)
  }
  for (const example of examples)
    add(example.name + KINDS[example.kind].out, { tool: KINDS[example.kind].tool, example })
  const used = new Set()
  for (const use of uses) {
    const { kind, extra } = PARTS[use.part]
    const example = examples.find(e => e.name === use.name && e.kind === kind)
    if (!example) {
      const wanted = `examples/${use.name}${KINDS[kind].ext}${kind === 'py' ? ` 또는 examples/${use.name}/` : ''}`
      problems.push(`${use.where} <${use.part} name="${use.name}">: 예제가 없다. 있어야 할 것: ${wanted} (${KINDS[kind].what})`)
      continue
    }
    used.add(example)
    if (extra)
      add(example.name + extra.out, { tool: extra.tool, example })
  }
  if (problems.length) {
    console.error(`${label}: 데이터를 만들 수 없다. 고친 뒤 다시 돌린다`)
    for (const p of [...new Set(problems)])
      console.error(`  ${p}`)
    return false
  }
  for (const example of examples) {
    if (!used.has(example))
      notes.push(`${relative(deckDir, example.path)}: 이 예제를 쓰는 부품이 덱에 없다`)
  }

  const tmp = mkdtempSync(join(tmpdir(), 'deck-data-'))
  try {
    const made = new Map()
    for (const [file, job] of jobs) {
      // 그림을 만드는 예제는 trace.py가 임시 public 폴더의 rec/<name>/에 그림을 쓴다.
      const out = generate(job.tool, job.example, job.tool === 'trace.py' ? ['--public', join(tmp, 'public')] : [])
      made.set(file, JSON.stringify(addTokens(JSON.parse(out))))
    }

    const dataDir = join(deckDir, 'data')
    if (made.size)
      mkdirSync(dataDir, { recursive: true })
    const count = { same: 0, changed: 0, added: 0, removed: 0 }
    for (const old of existsSync(dataDir) ? readdirSync(dataDir).filter(f => f.endsWith('.json')) : []) {
      if (!made.has(old)) {
        unlinkSync(join(dataDir, old))
        count.removed++
      }
    }
    for (const [file, text] of made) {
      const path = join(dataDir, file)
      const before = existsSync(path) ? readFileSync(path, 'utf8') : null
      if (before === text) {
        count.same++
        continue
      }
      writeFileSync(path, text)
      count[before === null ? 'added' : 'changed']++
    }

    const rec = join(deckDir, 'public', 'rec')
    rmSync(rec, { recursive: true, force: true })
    if (existsSync(join(tmp, 'public', 'rec')))
      cpSync(join(tmp, 'public', 'rec'), rec, { recursive: true })

    const changes = [['새로', count.added], ['바뀜', count.changed], ['지움', count.removed]].filter(c => c[1]).map(c => `${c[0]} ${c[1]}`)
    console.log(`${label}: 예제 ${examples.length}개, 데이터 ${made.size}개 (${changes.length ? changes.join(', ') : '바뀐 것 없음'})`)
    for (const n of notes)
      console.log(`  [알림] ${n}`)
    return true
  }
  catch (e) {
    console.error(`${label}: ${e.message}. 덱의 data는 그대로 두었다`)
    return false
  }
  finally {
    rmSync(tmp, { recursive: true, force: true })
  }
}
