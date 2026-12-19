// The site to put on the web, at any moment of the production:  node web/site.mjs [out/web-draft] [out/web-publish]
// Takes a packed viewer, puts in every final panorama and photograph that is ready, and leaves out half-finished dusk.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { basename, dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { deflateRawSync } from 'node:zlib'
import sharp from 'sharp'

const here = dirname(fileURLToPath(import.meta.url)), studio = join(here, '..')
const from = join(studio, process.argv[2] ?? 'out/web-draft'), to = join(studio, process.argv[3] ?? 'out/web-publish')
const raw = join(studio, 'out/web-raw/final'), stills = join(studio, 'out/stills')
if (to === from) throw new Error('two different folders are needed')
for (const part of ['data', 'gallery', 'index.html', 'app.js', 'app.css']) rmSync(join(to, part), { recursive: true, force: true })
mkdirSync(to, { recursive: true })
for (const part of ['index.html', 'app.js', 'app.css', 'data']) cpSync(join(from, part), join(to, part), { recursive: true })
mkdirSync(join(to, 'gallery'))
const HEAD = 'window.HOUSE='
const house = JSON.parse(readFileSync(join(to, 'data/house.js'), 'utf8').slice(HEAD.length))
const then = JSON.parse(readFileSync(join(raw, 'house.json'), 'utf8')).stops
const write = (group, items) => {
  for (const f of house.files[group] ?? []) rmSync(join(to, f.file), { force: true })
  const file = `data/${group}-0.js`, text = items.map(([name, b]) => `H(${JSON.stringify(name)},0,1,"${b.toString('base64')}")`).join('\n')
  writeFileSync(join(to, file), text)
  house.files[group] = [{ file, bytes: text.length }]
}
const ready = (id, light) => { const f = join(raw, 'panos', `${id}-${light}.jpg`); return existsSync(f) && Date.now() - statSync(f).mtimeMs > 5000 ? f : null }
const dusk = house.stops.every((s) => ready(s.id, 'dusk'))
let done = 0
await Promise.all(house.stops.map(async (s) => {
  const old = then.find((x) => x.id === s.id)
  for (const k of ['eye', 'at']) if (s[k] && JSON.stringify(s[k]) !== JSON.stringify(old?.[k])) console.log('another standing place:', s.id, k, s[k], old?.[k])
  const day = ready(s.id, 'day')
  if (!dusk) {
    for (const f of house.files[`pano-${s.id}-dusk`] ?? []) rmSync(join(to, f.file), { force: true })
    delete house.files[`pano-${s.id}-dusk`], delete house.panos[s.id].dusk
  }
  if (!day) return console.log('still the draft panorama:', s.id)
  done++
  const near = []
  for (const [light, f] of [['day', day], ['dusk', dusk && ready(s.id, 'dusk')]]) {
    if (!f) continue
    const picture = sharp(f)
    house.panos[s.id][light] = (await picture.metadata()).width
    write(`pano-${s.id}-${light}`, [[`pano/${s.id}/${light}`, await picture.jpeg({ quality: 86, mozjpeg: true }).toBuffer()]])
    near.push([`small/${s.id}/${light}`, await sharp(f).resize(768).jpeg({ quality: 72 }).toBuffer()])
  }
  const depth = join(raw, 'panos', s.id + '.depth')
  if (existsSync(depth)) near.push([`depth/${s.id}`, deflateRawSync(readFileSync(depth), { level: 9 })])
  write('near-' + s.id, near)
}))
const titles = JSON.parse(readFileSync(join(here, 'gallery.json'), 'utf8'))
for (const [k, t] of Object.entries(titles)) titles[k + '-dusk'] ??= t + ', 해 질 녘'
const name = (f) => basename(f, '.jpg'), found = new Set(readdirSync(stills).map(name))
house.gallery = await Promise.all(Object.keys(titles).filter((k) => found.has(k)).map(async (id) => {
  const still = sharp(join(stills, id + '.jpg')), { width, height } = await still.metadata()
  await still.clone().resize(Math.min(width, 2880)).jpeg({ quality: 86, mozjpeg: true }).toFile(join(to, 'gallery', id + '.jpg'))
  await still.clone().resize(720).jpeg({ quality: 80, mozjpeg: true }).toFile(join(to, 'gallery', id + '-s.jpg'))
  return { id, title: titles[id], width, height }
}))
writeFileSync(join(to, 'data/house.js'), HEAD + JSON.stringify(house))
// Not for search engines: a link is needed to find it. Files keep their names between versions, so browsers ask for news.
writeFileSync(join(to, '_headers'), '/*\n  X-Robots-Tag: noindex, nofollow\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: same-origin\n  Cache-Control: public, max-age=0, must-revalidate\n')
console.log(`${done} of ${house.stops.length} final panoramas, dusk ${dusk ? 'in' : 'left out'}, ${house.gallery.length} photographs`)
