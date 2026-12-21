// Goes through the viewer as a visitor would and says what does not work.
//   node web/try.mjs <folder of the viewer> <folder for pictures> [--soft]
// --soft draws with the processor, for when the graphics card is busy. It is too slow to walk with: the walk and the
// model are then only looked at.
import { chromium } from 'playwright'
import { mkdirSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const soft = process.argv.includes('--soft')
const [site, out] = process.argv.slice(2).filter((a) => a !== '--soft')
mkdirSync(out, { recursive: true })
const url = pathToFileURL(resolve(site, 'index.html')).href
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, args: soft ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu'] : ['--use-angle=d3d11', '--ignore-gpu-blocklist'] })
const bad = []
const open = async (options) => {
  const page = await (await browser.newContext(options)).newPage()
  page.setDefaultTimeout(240000)
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/GL Driver Message|KHR_parallel/.test(m.text()) && bad.push(m.text().slice(0, 500)))
  page.on('pageerror', (e) => bad.push('page: ' + e.stack))
  page.on('requestfailed', (r) => bad.push('failed: ' + r.url()))
  await page.goto(url)
  await page.waitForFunction(() => document.querySelector('#wait').hidden, null, { timeout: 240000 })
  await page.waitForTimeout(800)
  return page
}
const say = (ok, what, more = '') => (console.log(ok ? 'ok  ' : 'BAD ', what, more), ok || bad.push(what))

const page = await open({ viewport: soft ? { width: 960, height: 600 } : { width: 1280, height: 800 } })
const shot = (name, p = page) => p.screenshot({ path: join(out, name + '.png') })
const tab = async (mode, p = page) => {
  await p.click(`#tabs [data-mode=${mode}]`)
  await p.waitForFunction(() => document.querySelector('#wait').hidden, null, { timeout: 240000 })
  await p.waitForTimeout(900)
}
const me = () => page.evaluate(() => ({ ...VIEW.me, yaw: VIEW.look.yaw, pitch: VIEW.look.pitch }))
const at = (x, y, z, to) => page.evaluate((a) => VIEW.enter(a.slice(0, 3), a[3]), [x, y, z, to])
const hold = async (key, ms) => {
  await page.keyboard.down(key)
  await page.waitForTimeout(ms)
  await page.keyboard.up(key)
  await page.waitForTimeout(500)
}

// Photo tour: every stop can be reached, every link leads back or on
const stops = await page.evaluate(() => [...VIEW.tour.stops.values()].map((s) => ({ id: s.id, links: s.links })))
if (stops.length) {
  await shot('tour')
  for (const s of stops) {
    await page.evaluate((id) => VIEW.open(id), s.id)
    await page.waitForTimeout(250)
    // Every way on can be seen and pressed: in the picture, or waiting at its edge.
    const n = await page.evaluate(() => {
      const open = (e) => e && (e.closest('.mark') ?? e)
      return [...document.querySelectorAll('.mark')].filter((b) => {
        const r = b.lastChild.getBoundingClientRect()
        return r.width && open(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)) === b
      }).length
    })
    say(n === s.links.filter((l) => stops.some((o) => o.id === l)).length, 'stop ' + s.id, n + ' ways on within reach')
    await shot('tour-' + s.id)
  }
  await page.evaluate((id) => VIEW.tour.go(id, true), stops[0].id)
  await page.waitForTimeout(600)
  await page.evaluate(() => document.querySelector('.mark').click())
  await page.waitForTimeout(450)
  await shot('tour-moving')
  await page.waitForTimeout(soft ? 5000 : 2200)
  say((await page.evaluate(() => VIEW.tour.at.id)) !== stops[0].id, 'marker walks to the next stop')
}

// Free walk
await tab('walk')
await at(3, 1.2, 0, [3, 5])
await shot('walk')
if (!soft) await walkAbout()
async function walkAbout() {
  let a = await me()
  await hold('KeyW', 1500)
  let b = await me()
  say(b.y - a.y > 1.2, 'W walks', (b.y - a.y).toFixed(2) + ' m')
  await at(3, 4.2, 0, [0, 4.2])
  await hold('KeyW', 4000)
  b = await me()
  say(b.x > 0.3, 'the wall stops one', 'x = ' + b.x.toFixed(2))
  await page.mouse.move(700, 400)
  await page.mouse.down()
  await page.mouse.move(500, 430, { steps: 8 })
  await page.mouse.up()
  a = await me()
  say(Math.abs(a.yaw - b.yaw) > 0.2, 'dragging turns', (a.yaw - b.yaw).toFixed(2))
  await at(6.1, 6, 0, [6.1, 11])
  await page.evaluate(() => (VIEW.look.pitch = -0.35))
  await page.waitForTimeout(300)
  await page.mouse.click(640, 420)
  await page.waitForTimeout(3500)
  b = await me()
  say(b.y > 7.2, 'a click on the floor walks there', 'y = ' + b.y.toFixed(2))
  await at(7.43, 11, 0, [7.43, 5])
  await hold('KeyW', 8000)
  b = await me()
  say(b.z > 2.9, 'the stair leads up', 'z = ' + b.z.toFixed(2))
  await shot('walk-up')
  await at(7.43, 6.1, 2.9, [7.43, 11])
  await hold('KeyW', 7000)
  b = await me()
  say(b.z < 0.1, 'and down', 'z = ' + b.z.toFixed(2))
  await at(11.6, 13.5, -0.1, [15, 13.5])
  await hold('KeyW', 2000)
  b = await me()
  say(b.z > 0.1, 'the step of the study', 'z = ' + b.z.toFixed(2) + ' x = ' + b.x.toFixed(2))
  await at(12.9, 8.2, -0.12, [11.3, 11.2])
  await hold('KeyW', 1000)
  await at(11.28, 10.2, -0.12, [11.28, 14])
  await page.waitForTimeout(900)
  await shot('walk-door')
  await hold('KeyW', 2200)
  b = await me()
  say(b.y > 11.6, 'the entrance door opens', 'y = ' + b.y.toFixed(2))
  // From the street, as a visitor comes: through the gate under the house and on into the court.
  await at(12.55, -2.5, -0.12, [12.55, 6])
  await hold('KeyW', 1800)
  await shot('walk-gate')
  await hold('KeyW', 3600)
  b = await me()
  say(b.y > 4, 'the gate opens from the street', 'y = ' + b.y.toFixed(2))
  await shot('walk-entry')
}

// The whole model, its storeys lifted off
await tab('model')
for (const top of [3, 2, 1]) {
  await page.evaluate((t) => document.querySelector(`#lift [data-top="${t}"]`).click(), top)
  await page.waitForTimeout(700)
  await shot('model-' + top)
}
if (await page.isVisible('#tabs [data-mode=gallery]')) {
  await tab('gallery')
  await shot('gallery')
  await page.click('.grid button')
  await page.waitForTimeout(500)
  await shot('gallery-one')
  await page.keyboard.press('Escape')
}
await tab('about')
await shot('about')

// By keyboard alone
await page.keyboard.press("Shift+Tab")
say(await page.evaluate(() => document.activeElement !== document.body), 'the keyboard reaches the page')

// A phone
const phone = await open({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true, userAgent: 'Mozilla/5.0 (Linux; Android 14) Mobile' })
await shot('phone', phone)
await tab('walk', phone)
await shot('phone-walk', phone)
const s = await phone.locator('#stick').boundingBox()
const before = await phone.evaluate(() => ({ ...VIEW.me }))
await phone.mouse.move(s.x + s.width / 2, s.y + s.height / 2)
await phone.mouse.down()
await phone.mouse.move(s.x + s.width / 2, s.y + 8, { steps: 4 })
await phone.waitForTimeout(soft ? 6000 : 1200)
await phone.mouse.up()
const after = await phone.evaluate(() => ({ ...VIEW.me }))
say(Math.hypot(after.x - before.x, after.y - before.y) > (soft ? 0.02 : 0.5), 'the stick walks')
await tab('model', phone)
await shot('phone-model', phone)
await tab('about', phone)
await shot('phone-about', phone)
console.log(bad.length ? 'PROBLEMS\n' + [...new Set(bad)].join('\n') : 'everything works')
await browser.close()
process.exit(bad.length ? 1 : 0)
