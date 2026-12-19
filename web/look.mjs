// Pictures of the real-time house from eye height at some stops, by day and at dusk, drawn by the processor:
//   node web/look.mjs <folder> <out> [stops] [lights]
import { chromium } from 'playwright'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const [folder, out, stops = 'living,kitchen,hall,upper', lights = 'day,dusk'] = process.argv.slice(2).filter((a) => a !== '--gpu')
mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, args: ['--allow-file-access-from-files', ...(process.argv.includes('--gpu') ? ['--use-angle=d3d11', '--ignore-gpu-blocklist'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu'])] })
const page = await browser.newPage({ viewport: { width: 960, height: 600 } })
const errors = []
page.on('pageerror', (e) => errors.push(e.message))
page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
await page.goto(pathToFileURL(resolve(folder, 'index.html')).href + '#walk')
await page.waitForFunction(() => document.documentElement.dataset.ready, null, { timeout: 150000 })
for (const light of lights.split(',')) {
  await page.evaluate((l) => window.VIEW.setLight(l), light)
  for (const id of stops.split(',')) {
    // Drawn and read in one go, so that nothing is swept away in between.
    const url = await page.evaluate(async ([id, light]) => {
      const s = window.HOUSE.stops.find((s) => s.id === id), r = window.HOUSE.rooms.find((r) => r.id === id) ?? { ev: s.ev, wb: s.wb, dusk: s.ev + 2, wb_dusk: 5000 }
      await window.VIEW.at(s.eye, s.look, 84, light === 'dusk' ? r.dusk : r.ev, false, light === 'dusk' ? r.wb_dusk : r.wb)
      window.VIEW.time(1)
      return document.querySelector('#view').toDataURL('image/jpeg', 0.9)
    }, [id, light])
    const { writeFileSync } = await import('node:fs')
    writeFileSync(`${out}/${id}-${light}.jpg`, Buffer.from(url.split(',')[1], 'base64'))
  }
}
console.log(errors.length ? errors : 'no errors')
await browser.close()
