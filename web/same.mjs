// Is what is public what lies in the folder?  node web/same.mjs <address> [out/web-publish]
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, relative, sep } from 'node:path'
const [address, folder = 'out/web-publish'] = process.argv.slice(2)
const all = (d) => readdirSync(d).flatMap((f) => (statSync(join(d, f)).isDirectory() ? all(join(d, f)) : [join(d, f)]))
const files = all(folder).map((f) => relative(folder, f).split(sep).join('/')).filter((f) => f !== '_headers'), count = files.length, wrong = []
let slow = 0
await Promise.all(Array.from({ length: 8 }, async () => {
  for (let f; (f = files.pop()); ) {
    for (let n = 0; ; n++) {
      try {
        const r = await fetch(new URL(encodeURI(f), address + '/'), { signal: AbortSignal.timeout(25000) })
        if (!r.ok || !Buffer.from(await r.arrayBuffer()).equals(readFileSync(join(folder, f)))) wrong.push(`${r.status} ${f}`)
        break
      } catch (e) { slow++; if (n === 2) { wrong.push(`${e.name} ${f}`); break } }
    }
  }
}))
console.log(count, 'files,', wrong.length ? wrong : 'all the same', slow ? `(${slow} taken again)` : '')
process.exit(wrong.length ? 1 : 0)
