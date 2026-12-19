// Opens the finished viewer from disk in Chromium and looks at it.
//   node web/check.mjs <folder of the viewer> <folder for pictures> [cams: living,hall,...] [WxH] [--soft]
// --soft draws with the processor: slow, but takes nothing from a graphics card that is busy.
// Prints console errors and timings; saves a screenshot of each mode and of each camera of
// house/cameras.py and the modules, to lay beside the Cycles renders of shot.py.
import { chromium } from 'playwright'
import { mkdirSync, readFileSync } from 'node:fs'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const soft = process.argv.includes('--soft')
const [site, out, cams = '', size = '960x600'] = process.argv.slice(2).filter((a) => a !== '--soft')
mkdirSync(out, { recursive: true })
const [width, height] = size.split('x').map(Number)
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH,
  args: soft
    ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu']
    : ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--disable-gpu-vsync', '--disable-frame-rate-limit'],
})
const page = await browser.newPage({ viewport: { width, height } })
page.setDefaultTimeout(240000)
const bad = []
page.on('console', (m) => ['error', 'warning'].includes(m.type()) && bad.push(m.type() + ': ' + m.text().slice(0, 600)))
page.on('pageerror', (e) => bad.push('page: ' + e.stack))
page.on('requestfailed', (r) => bad.push('failed: ' + r.url()))
await page.goto(pathToFileURL(resolve(site, 'index.html')).href)
await page.waitForFunction(() => document.querySelector('#wait').hidden, null, { timeout: 60000 }).catch(async () => {
  console.log('still waiting after a minute\n' + bad.join('\n'))
  await page.screenshot({ path: join(out, 'stuck.png') })
  await browser.close()
  process.exit(1)
})
await page.waitForTimeout(700)
const shot = (name) => page.screenshot({ path: join(out, name + '.png') })
await shot('start')
// Python's table of cameras, read for its numbers.
const text = ['cameras', 'living', 'kitchen', 'entrance', 'upper', 'site'].map((m) => readFileSync(join(here, '..', 'house', m + '.py'), 'utf8')).join('\n')
const table = {}
for (const [, name, body] of text.matchAll(/'(\w+)': dict\((.*)\),/g)) {
  const v = (k) => body.match(new RegExp(k + '=\\(([^)]*)\\)'))?.[1].split(',').map(Number)
  const n = (k, d) => Number(body.match(new RegExp(k + '=([\\d.-]+)'))?.[1] ?? d)
  table[name] = [v('eye'), v('look'), n('fov', 70), n('ev', 0), /level=True/.test(body), n('wb', 6500)]
}
for (const name of cams.split(',').filter(Boolean)) {
  const t = Date.now()
  await page.evaluate((a) => VIEW.at(...a), table[name])
  await page.waitForTimeout(150)
  await shot(name)
  console.log(name, (await page.evaluate((n) => VIEW.time(n), soft ? 1 : 60)).toFixed(1), 'ms,', JSON.stringify(await page.evaluate(() => VIEW.calls())), Date.now() - t, 'ms in all')
}
console.log('model ready after', await page.evaluate(() => document.documentElement.dataset.ready), 'ms')
console.log(bad.length ? [...new Set(bad)].join('\n') : 'no errors')
await browser.close()
