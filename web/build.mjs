// Bundles the viewer into <target>: one classic script, one style sheet, one page.
import { build } from 'vite'
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const target = process.argv[2] ? resolve(process.argv[2]) : join(here, '..', 'out', 'web-draft')
mkdirSync(target, { recursive: true })
await build({
  configFile: false,
  root: here,
  logLevel: 'warn',
  build: {
    outDir: target,
    emptyOutDir: false,
    target: 'es2022',
    lib: { entry: join(here, 'src', 'main.js'), formats: ['iife'], name: 'House', fileName: () => 'app.js' },
  },
})
// The minifier drops the notices that the MIT licence asks to keep with every copy: put them at the head of the script.
const three = readFileSync(['../node_modules', '../../../node_modules'].map((d) => join(here, d, 'three/LICENSE')).find(existsSync), 'utf8').trim()
const notice = `three.js\n\n${three}\n\nmeshoptimizer (decoder), under the same licence\nCopyright (c) 2016-2026, by Arseny Kapoulkine (arseny.kapoulkine@gmail.com)`
const script = join(target, 'app.js')
writeFileSync(script, `/*!\n${notice}\n*/\n` + readFileSync(script, 'utf8'))
copyFileSync(join(here, 'index.html'), join(target, 'index.html'))
copyFileSync(join(here, 'src', 'app.css'), join(target, 'app.css'))
// A note for whoever unpacks the folder, written the way every Windows editor reads it.
const note = '먼저 읽어 주세요.txt'
writeFileSync(join(target, note), '\uFEFF' + readFileSync(join(here, note), 'utf8').replace(/\r?\n/g, '\r\n'))
console.log('viewer built in', target)
