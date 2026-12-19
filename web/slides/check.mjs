// The slide page with a stand-in for PowerPoint:  node web/slides/check.mjs <web folder> <leg> [--gpu]
// It must show a photograph while editing, fly from the last stop to this one in the show, and hand the keys on.
import { chromium } from 'playwright'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { readFileSync } from 'node:fs'
const folder = resolve(process.argv[2]), leg = +process.argv[3] || 4
const stops = JSON.parse(readFileSync(new URL('stops.json', import.meta.url), 'utf8'))
const soft = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu']
const b = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, args: ['--allow-file-access-from-files', ...(process.argv.includes('--gpu') ? [] : soft)] })
const p = await b.newPage({ viewport: { width: 640, height: 360 } })
let bad = 0
const say = (ok, what) => (console.log(ok ? 'ok  ' : 'BAD ', what), ok || (bad = 1))
p.on('pageerror', (e) => say(false, e.message))
p.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/GPU stall|swiftshader|WebGL/i.test(m.text()) && console.log('    page:', m.text().slice(0, 160)))
await p.route('**/office.js', (r) => r.fulfill({ contentType: 'text/javascript', body: `
  window.WENT = []; window.WHERE = sessionStorage.where ?? 'edit'; window.ON = +(sessionStorage.on ?? 0); history.replaceState = null
  const good = (f, value) => setTimeout(() => f({ status: 'succeeded', value }))
  window.Office = { Index: { Next: 'next', Previous: 'previous' }, GoToType: { Index: 'index' }, CoercionType: { SlideRange: 'slideRange' }, onReady: async () => ({ host: 'PowerPoint' }),
    context: { document: { settings: { get: (k) => k === 'leg' ? ${leg} : null }, getSelectedDataAsync: (k, f) => good(f, { slides: [{ id: 900, index: 1, title: window.ON ? ${JSON.stringify(stops)}[window.ON - 1][0] : '표지' }] }), getActiveViewAsync: (f) => good(f, window.WHERE), goToByIdAsync: (i, t, f) => (WENT.push(i), good(f)) } } }` }))
await p.goto(pathToFileURL(join(folder, 'slide.html')).href)
await p.waitForFunction(() => document.body.dataset.edit !== undefined)
say((await p.getAttribute('#still', 'src')).includes(`/${String(leg).padStart(2, '0')}-day`) && !(await p.evaluate(() => !!window.HOUSE)), 'while editing: the photograph of the room, the house not loaded')
say((await p.textContent('#room strong')) === stops[leg - 1][0], 'the name of the room')
const show = (on) => p.evaluate((on) => { sessionStorage.where = window.WHERE = 'read'; sessionStorage.on = window.ON = on }, on)
await show(leg - 1)
await p.waitForFunction(() => document.body.dataset.edit === undefined)
say((await p.getAttribute('#still', 'src')).includes(`/${String(Math.max(1, leg - 1)).padStart(2, '0')}-day`), 'the show begins with the picture of the last stop')
const waits = (t) => window.VIEW && document.documentElement.dataset.ready && !VIEW.drone.on && Math.abs(VIEW.drone.t - t) < 0.05 && !document.querySelector('#still').classList.contains('off')
await p.waitForFunction(waits, stops[Math.max(0, leg - 2)][1], { timeout: 150000 })
await p.waitForTimeout(3000)
say(await p.evaluate(waits, stops[Math.max(0, leg - 2)][1]), 'opened beforehand, it waits at the last stop')
await show(leg)
await p.waitForFunction(() => document.querySelector('#still').classList.contains('off'), null, { timeout: 150000 })
const t = await p.evaluate(() => VIEW.drone.t)
say(Math.abs(t - stops[Math.max(0, leg - 2)][1]) < 0.5, `it sets off at the last stop (${t.toFixed(1)} s)`)
if (leg > 1) { await p.waitForFunction((f) => VIEW.drone.t > f + 0.3, t, { timeout: 60000 }); say(true, 'the drone flies') }
// The processor draws slowly: jump near to the end of the leg.
await p.evaluate((t) => { VIEW.drone.t = Math.max(VIEW.drone.t, t) }, stops[leg - 1][1] - 0.04)
await p.waitForFunction(() => !VIEW.drone.on, null, { timeout: 90000 })
await p.waitForTimeout(1500)
say(Math.abs((await p.evaluate(() => VIEW.drone.t)) - stops[leg - 1][1]) < 0.05 && !(await p.evaluate(() => VIEW.drone.on)), 'and stays at this one')
await p.screenshot({ path: 'out/web/now/slide-there.png' })
await p.keyboard.press('PageDown'); await p.keyboard.press('ArrowLeft'); await p.keyboard.press('Space'); await p.click('#on')
say((await p.evaluate(() => WENT.join())) === 'next,previous,next,next', 'keys and buttons turn the slides')
const yaw = await p.evaluate(() => VIEW.look.yaw)
await p.mouse.move(320, 150); await p.mouse.down(); await p.mouse.move(220, 150, { steps: 4 }); await p.mouse.up()
say(Math.abs((await p.evaluate(() => VIEW.look.yaw)) - yaw) > 0.05, 'dragging looks around')
// Left and come back to from the next slide: the house is let go of, then the room itself is there without a flight.
await Promise.all([p.waitForEvent('load', { timeout: 60000 }), show(leg < stops.length ? leg + 1 : 1)])
await p.waitForTimeout(2500)
say(await p.evaluate((n) => !window.HOUSE && document.querySelector('#still').src.includes('/' + n + '-'), String(leg).padStart(2, '0')), 'left, it gives its memory back and shows its photograph')
await show(leg)
await p.waitForFunction(() => document.documentElement.dataset.there, null, { timeout: 150000 })
say(Math.abs((await p.evaluate(() => VIEW.drone.t)) - stops[leg - 1][1]) < 0.05, 'come back to, it is there at once')
console.log(bad ? 'something is wrong' : 'fine'); await b.close(); process.exit(bad)
