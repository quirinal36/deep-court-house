// The parts of the page one by one, drawn by the processor:  node web/parts.mjs <folder> <out> hours|paper|phone
import { chromium } from 'playwright'
import { mkdirSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
const [folder, out, part] = process.argv.slice(2)
mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu', '--allow-file-access-from-files'] })
const page = await browser.newPage(part === 'phone' ? { viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true } : { viewport: { width: 960, height: 600 } })
const bad = []
page.on('pageerror', (e) => bad.push(e.message))
page.on('console', (m) => m.type() === 'error' && bad.push(m.text()))
const say = (ok, what) => (console.log(ok ? 'ok  ' : 'BAD ', what), ok || bad.push(what))
const home = pathToFileURL(resolve(folder, 'index.html')).href
await page.goto(home + (part === 'hours' ? '#walk' : ''))
if (part === 'hours') {
  await page.waitForFunction(() => document.documentElement.dataset.ready, null, { timeout: 110000 })
  for (const light of ['dusk', 'day']) {
    await page.evaluate((l) => document.querySelector(`#hours [data-light=${l}]`).click(), light)
    const lit = await page.waitForFunction((l) => VIEW.house().model.lit === l, light, { timeout: 40000 }).then(() => true, () => false)
    say(lit, `the button lights the walk by ${light}`)
  }
} else {
  await page.waitForFunction(() => document.querySelector('#wait').hidden, null, { timeout: 60000 })
  await page.screenshot({ path: `${out}/${part}-tour.png` })
  await page.evaluate(() => document.querySelector('#hours [data-light=dusk]').click())
  const light = await page.waitForFunction(() => VIEW.tour.at && !VIEW.tour.moving && !VIEW.tour.stale(), null, { timeout: 40000 }).then(() => true, () => false)
  say(light, 'the button lights the photo tour at dusk')
  await page.waitForTimeout(800)
  await page.screenshot({ path: `${out}/${part}-dusk.png` })
  await page.click('#tabs [data-mode=gallery]')
  const n = await page.evaluate(async () => { const all = [...document.querySelectorAll('.grid img')]; await Promise.all(all.map((i) => ((i.loading = 'eager'), i.decode().catch(() => 0)))); return [all.length, all.filter((i) => i.naturalWidth).length] })
  say(n[0] && n[0] === n[1], `${n[1]} of ${n[0]} photographs open`)
  await page.screenshot({ path: `${out}/${part}-gallery.png` })
  await page.click('.grid button')
  say(await page.waitForFunction(() => document.querySelector('dialog').open && document.querySelector('dialog img').naturalWidth > 1000, null, { timeout: 9000 }).then(() => true, () => false), 'a photograph opens large')
  await page.keyboard.press('Escape')
  await page.click('#tabs [data-mode=about]')
  await page.screenshot({ path: `${out}/${part}-about.png` })
}
console.log(bad.length ? ['PROBLEMS', ...bad].join('\n') : 'fine')
await browser.close()
process.exit(bad.length ? 1 : 0)
