import type { Plugin } from 'vite'
import { createReadStream, readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, extname, join } from 'node:path'
import { defineConfig } from 'vite'

// Pyodide(브라우저에서 도는 CPython) 파일을 node_modules에서 바로 내준다.
// 개발 서버와 PDF 내보내기에서는 /pyodide/로 응답하고, 정적 빌드에서는 dist/pyodide/로 복사한다.
// 발표 중 인터넷이 필요 없다.
const pyodideDir = dirname(createRequire(import.meta.url).resolve('pyodide'))
const FILES = ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']
const TYPES: Record<string, string> = {
  '.mjs': 'text/javascript',
  '.wasm': 'application/wasm',
  '.zip': 'application/zip',
  '.json': 'application/json',
}

function pyodideFiles(): Plugin {
  return {
    name: 'pyodide-files',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const m = /\/pyodide\/([\w.-]+)(?:\?.*)?$/.exec(req.url ?? '')
        if (!m || !FILES.includes(m[1]))
          return next()
        res.setHeader('Content-Type', TYPES[extname(m[1])])
        res.setHeader('Cross-Origin-Resource-Policy', 'same-origin')
        createReadStream(join(pyodideDir, m[1])).pipe(res)
      })
    },
    generateBundle() {
      for (const f of FILES)
        this.emitFile({ type: 'asset', fileName: `pyodide/${f}`, source: readFileSync(join(pyodideDir, f)) })
    },
  }
}

// 교차 출처 격리. 화면 스레드와 Python 워커가 메모리를 함께 써서 중지 신호와 input() 입력을 주고받는다.
const isolation = {
  'Cross-Origin-Opener-Policy': 'same-origin',
  'Cross-Origin-Embedder-Policy': 'credentialless',
}

export default defineConfig({
  plugins: [pyodideFiles()],
  server: { headers: isolation },
  preview: { headers: isolation },
})
