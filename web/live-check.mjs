import { chromium } from 'playwright'
const b = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, args: process.argv.includes('--gpu') ? ['--use-angle=d3d11', '--ignore-gpu-blocklist'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu'] })
const bad = []
for (const [name, o] of [['pc', { viewport: { width: 960, height: 600 } }], ['phone', { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }]]) {
  const p = await (await b.newContext(o)).newPage()
  p.on('pageerror', (e) => bad.push(name + ' ' + e.message)); p.on('response', (r) => r.status() >= 400 && bad.push(r.status() + ' ' + r.url()))
  const t = Date.now(); await p.goto(process.argv[2]); await p.waitForFunction(() => document.querySelector('#wait').hidden, null, { timeout: 60000 })
  console.log(name, 'open after', Date.now() - t, 'ms'); await p.waitForTimeout(3000); await p.screenshot({ path: `out/web/tmp2/live-${name}.png` })
  await p.click('#tabs [data-mode=gallery]'); await p.waitForTimeout(2500); console.log('photographs', await p.locator('#gallery img').count())
}
console.log(bad.length ? bad : 'no errors'); await b.close()
