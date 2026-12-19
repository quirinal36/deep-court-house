// The drone's line:  node web/flight-check.mjs <folder> near | shots <seconds,...> [day|dusk]
// near: where it comes closer than 42 cm to anything (the entrance door opens before it). Pictures go to out/web/flight/.
import { chromium } from 'playwright'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { writeFileSync } from 'node:fs'
const [folder, what, times = '', light = 'day', size = '960x540'] = process.argv.slice(2).filter((a) => a !== '--gpu')
const [width, height] = size.split('x').map(Number)
const b = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, args: ['--allow-file-access-from-files', ...(process.argv.includes('--gpu') ? ['--use-angle=d3d11', '--ignore-gpu-blocklist'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu'])] })
const p = await b.newPage({ viewport: { width, height } })
p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => m.type() === 'error' && console.log('ERR', m.text()))
await p.goto(pathToFileURL(resolve(folder, 'index.html')).href + (what === 'near' ? '#model' : '#flight'))
await p.waitForFunction(() => document.documentElement.dataset.ready, null, { timeout: 150000 })
if (what === 'near') {
  const out = await p.evaluate(() => {
    const { model } = VIEW.house(), R = 0.6, pts = []
    for (let t = 0; t < VIEW.flight.long; t += 0.12) { const a = { ...VIEW.flight.at(t, {}) }; pts.push([a.x, a.y, a.z, t, 9, '']) }
    const G = 0.6, key = (x, y, z) => ((x + 60) / G | 0) * 1e6 + ((y + 60) / G | 0) * 1e3 + ((z + 9) / G | 0), grid = new Map()
    pts.forEach((q, i) => { for (let a = -1; a < 2; a++) for (let c = -1; c < 2; c++) for (let d = -1; d < 2; d++) { const k = key(q[0] + a * G, q[1] + c * G, q[2] + d * G); grid.has(k) ? grid.get(k).add(i) : grid.set(k, new Set([i])) } })
    const V = model.mirrors.all[0].at.constructor, A = new V(), B = new V(), C = new V(), P = new V(), q = new V()
    const closest = (p, a, b, c) => { // Ericson
      const ab = b.clone().sub(a), ac = c.clone().sub(a), ap = p.clone().sub(a), d1 = ab.dot(ap), d2 = ac.dot(ap); if (d1 <= 0 && d2 <= 0) return p.distanceTo(a)
      const bp = p.clone().sub(b), d3 = ab.dot(bp), d4 = ac.dot(bp); if (d3 >= 0 && d4 <= d3) return p.distanceTo(b)
      const vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) return p.distanceTo(a.clone().addScaledVector(ab, d1 / (d1 - d3)))
      const cp = p.clone().sub(c), d5 = ab.dot(cp), d6 = ac.dot(cp); if (d6 >= 0 && d5 <= d6) return p.distanceTo(c)
      const vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) return p.distanceTo(a.clone().addScaledVector(ac, d2 / (d2 - d6)))
      const va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) return p.distanceTo(b.clone().addScaledVector(c.clone().sub(b), (d4 - d3) / (d4 - d3 + d5 - d6)))
      const n = ab.cross(ac).normalize(); return Math.abs(ap.dot(n)) }
    const lids = []; let seen = 0
    model.house.traverse((m) => {
      if (!m.geometry?.index || m.geometry.type === 'SphereGeometry') return
      if (!m.visible) { lids.push(m); return }
      const pos = m.geometry.attributes.position, ix = m.geometry.index, n = m.isInstancedMesh ? m.count : 1, M = m.matrixWorld.clone()
      for (let k = 0; k < n; k++) {
        if (m.isInstancedMesh) { m.getMatrixAt(k, M); M.premultiply(m.matrixWorld) }
        const e = M.elements, w = new Float32Array(pos.count * 3)
        for (let i = 0; i < pos.count; i++) { const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i); for (let j = 0; j < 3; j++) w[i * 3 + j] = e[j] * x + e[4 + j] * y + e[8 + j] * z + e[12 + j] }
        for (let i = 0; i < ix.count; i += 3) {
          const a = ix.getX(i) * 3, c = ix.getX(i + 1) * 3, d = ix.getX(i + 2) * 3, lo = [0, 1, 2].map((j) => Math.min(w[a + j], w[c + j], w[d + j])), hi = [0, 1, 2].map((j) => Math.max(w[a + j], w[c + j], w[d + j]))
          const found = new Set()
          if ((hi[0] - lo[0]) * (hi[1] - lo[1]) + (hi[2] - lo[2]) > 20) pts.forEach((_, i) => found.add(i))
          else for (let x = lo[0]; ; x = Math.min(hi[0], x + G)) { for (let y = lo[1]; ; y = Math.min(hi[1], y + G)) { for (let z = lo[2]; ; z = Math.min(hi[2], z + G)) { grid.get(key(x, y, z))?.forEach((i) => found.add(i)); if (z >= hi[2]) break } if (y >= hi[1]) break } if (x >= hi[0]) break }
          if (!found.size) continue
          A.set(w[a], w[a + 1], w[a + 2]); B.set(w[c], w[c + 1], w[c + 2]); C.set(w[d], w[d + 1], w[d + 2])
          for (const i of found) { const t = pts[i]; if (t[0] < lo[0] - R || t[0] > hi[0] + R || t[1] < lo[1] - R || t[1] > hi[1] + R || t[2] < lo[2] - R || t[2] > hi[2] + R) continue; P.set(t[0], t[1], t[2]); const r = closest(P, A, B, C); seen++; if (r < t[4]) { t[4] = r; t[5] = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2].map((v) => v.toFixed(2)).join(' ') } }
        }
      }
    })
    return { seen, pts: pts.filter((q) => q[4] < 0.42).map((q) => [q[3].toFixed(1), ...q.slice(0, 3).map((v) => v.toFixed(2)), '->', q[4].toFixed(2), '@', q[5]].join(' ')) }
  })
  console.log(out.seen, out.pts.length); console.log(out.pts.filter((_, i) => i % 3 === 0).join('\n'))
} else {
  await p.evaluate((l) => (VIEW.fly(false), VIEW.setLight(l)), light)
  for (const t of times.split(',').map(Number)) {
    const url = await p.evaluate((t) => { VIEW.seek(t); VIEW.glide(0); const { model, camera } = VIEW.house(); model.moveDoors(t < 30 && t > 2 ? { x: 11.28, y: 11, z: 1.4 } : { x: 0, y: 0, z: 0 }, 9); const r = HOUSE.rooms.find((r) => r.owns.some((a) => camera.position.x >= a[0] && camera.position.y >= a[1] && camera.position.z >= a[2] && camera.position.x < a[3] && camera.position.y < a[4] && camera.position.z < a[5])); const dusk = model.lit === 'dusk'; VIEW.state.ev = dusk ? r.dusk : r.ev; VIEW.state.wb = (dusk ? r.wb_dusk : r.wb) ?? 6500; camera.updateMatrixWorld(); VIEW.shoot(); return document.querySelector('#view').toDataURL('image/jpeg', 0.9) }, t)
    writeFileSync(`out/web/flight/f-${light}-${String(t).padStart(3, '0')}.jpg`, Buffer.from(url.split(',')[1], 'base64'))
  }
  if (what === 'ui') { await p.evaluate(() => { VIEW.seek(28); VIEW.fly(true) }); await p.mouse.move(400, 300); await p.waitForTimeout(1500); await p.screenshot({ path: 'out/web/flight/ui.png' }) }
}
console.log('done'); await b.close()
