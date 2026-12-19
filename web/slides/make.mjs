// The presentation's page:  node web/slides/make.mjs <web folder> [pictures: day,dusk | none] [--soft]
// Writes slide.html, slide.js, slide.css and the photographs of every stop (slide/NN-day.jpg) into a built web folder.
// deck.py then makes the PowerPoint file from them. --soft draws with the processor, beside other work; --again takes every picture anew.
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url)), folder = resolve(process.argv[2]), lights = (process.argv[3] ?? 'day,dusk').split(',')
const stops = JSON.parse(readFileSync(join(here, 'stops.json'), 'utf8'))
let page = readFileSync(join(folder, 'index.html'), 'utf8')
const cut = (from, to, by) => {
  const a = page.indexOf(from), b = page.indexOf(to, a)
  if (a < 0 || b < 0) throw new Error('index.html has changed: ' + from)
  page = page.slice(0, a) + by + page.slice(b)
}
// Office.js takes the page's history away; the house needs it.
cut('<link rel="stylesheet" href="app.css">', '</head>', `<link rel="stylesheet" href="app.css">
<link rel="stylesheet" href="slide.css">
<script>window.PAST = [history.pushState, history.replaceState]</script>
<script src="https://appsforoffice.microsoft.com/lib/1/hosted/office.js"></script>
<script>[history.pushState, history.replaceState] = window.PAST</script>
`)
const arrow = (d) => `<svg viewBox="0 0 20 20"><path d="${d}"/></svg>`
cut('<div id="lost"', '</body>', `<img id="still" alt="">
<div id="room"><small></small><strong></strong><p></p></div>
<div id="turn"><button id="back" aria-label="이전 방">${arrow('M12 4l-6 6 6 6')}</button><button id="on" aria-label="다음 방">${arrow('M8 4l6 6-6 6')}</button></div>
<script>window.STOPS = ${JSON.stringify(stops)}</script>
<script src="slide.js"></script>
`)
writeFileSync(join(folder, 'slide.html'), page)
for (const f of ['slide.js', 'slide.css']) copyFileSync(join(here, f), join(folder, f))
mkdirSync(join(folder, 'slide'), { recursive: true })

if (lights[0] !== 'none') {
  const { chromium } = await import('playwright')
  const soft = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu']
  const file = (i, light) => join(folder, 'slide', `${String(i + 1).padStart(2, '0')}-${light}.jpg`)
  // Only what is missing, unless --again; a few at a time, since the processor's renderer gives up after many.
  const take = async (light, some) => {
    const b = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, args: ['--allow-file-access-from-files', ...(process.argv.includes('--soft') ? soft : [])] })
    const p = await b.newPage({ viewport: { width: 1600, height: 900 } })
    p.on('pageerror', (e) => console.log('ERR', e.message))
    await p.goto(pathToFileURL(join(folder, 'index.html')).href + '#flight')
    await p.waitForFunction(() => document.documentElement.dataset.ready, null, { timeout: 150000 })
    await p.evaluate((l) => (VIEW.fly(false), VIEW.setLight(l)), light)
    for (const i of some) {
      const t = stops[i][1]
      const url = await p.evaluate((t) => {
        VIEW.seek(t); VIEW.glide(0)
        const { model, camera } = VIEW.house(), c = camera.position
        model.moveDoors(t < 30 && t > 2 ? { x: 11.28, y: 11, z: 1.4 } : { x: 0, y: 0, z: 0 }, 9)
        const r = HOUSE.rooms.find((r) => r.owns.some((a) => c.x >= a[0] && c.y >= a[1] && c.z >= a[2] && c.x < a[3] && c.y < a[4] && c.z < a[5])), dusk = model.lit === 'dusk'
        VIEW.state.ev = dusk ? r.dusk : r.ev; VIEW.state.wb = (dusk ? r.wb_dusk : r.wb) ?? 6500
        camera.updateMatrixWorld(); VIEW.shoot()
        return document.querySelector('#view').toDataURL('image/jpeg', 0.9)
      }, t)
      writeFileSync(file(i, light), Buffer.from(url.split(',')[1], 'base64'))
    }
    await b.close()
  }
  await Promise.all(lights.map(async (light) => {
    const todo = stops.map((_, i) => i).filter((i) => process.argv.includes('--again') || !existsSync(file(i, light)))
    while (todo.length) await take(light, todo.splice(0, 4))
    console.log(light, 'pictures done')
  }))
}
console.log('slide.html written in', folder)
