// Where one can walk: layers of floor heights and distances to the nearest obstacle on a 5 cm grid.
import { HOUSE, inflate } from './data.js'

const RADIUS = 0.2

export async function walkableFloor() {
  const { x: X, y: Y, cell, w, h, deep } = HOUSE.nav
  const height = new Uint16Array((await inflate('nav.height')).buffer)
  const room = await inflate('nav.room')

  // The cell of floor nearest in height to z, or -1.
  function cellAt(x, y, z, reach = 0.4) {
    const i = Math.round((x - X) / cell), j = Math.round((y - Y) / cell)
    if (i < 0 || j < 0 || i >= w || j >= h) return -1
    let best = -1, off = reach
    for (let k = 0; k < deep; k++) {
      const c = k * w * h + j * w + i
      const d = height[c] && Math.abs(height[c] / 1000 - 2 - z)
      if (height[c] && d < off) (best = c), (off = d)
    }
    return best
  }
  const level = (c) => height[c] / 1000 - 2
  const free = (x, y, z) => {
    const c = cellAt(x, y, z)
    return c < 0 ? 0 : room[c] / 400
  }

  // Moves p = {x, y, z} by (dx, dy), sliding along walls. Returns whether it got anywhere.
  function step(p, dx, dy) {
    const n = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 0.04))
    const from = { ...p }
    for (let s = 0; s < n; s++) {
      const here = free(p.x, p.y, p.z)
      // Narrow places, such as beside a chair, still let one through, only slower to turn in.
      const want = Math.min(RADIUS, Math.max(here, 0.1))
      let x = p.x + dx / n, y = p.y + dy / n
      for (let pass = 0; pass < 3; pass++) {
        const d = free(x, y, p.z)
        if (d >= want) break
        const e = cell
        let gx = free(x + e, y, p.z) - free(x - e, y, p.z), gy = free(x, y + e, p.z) - free(x, y - e, p.z)
        const l = Math.hypot(gx, gy)
        if (l < 1e-4) break
        x += (gx / l) * Math.min(want - d + 0.002, 0.06)
        y += (gy / l) * Math.min(want - d + 0.002, 0.06)
      }
      const d = free(x, y, p.z)
      if (d <= 0 || d < Math.min(want, here) - 0.03) break
      p.x = x
      p.y = y
      p.z = level(cellAt(x, y, p.z))
    }
    return Math.hypot(p.x - from.x, p.y - from.y) > 1e-4
  }

  // The floor a ray from the eye meets, for walking by clicking on it.
  function pick(eye, dir) {
    if (dir.z > -0.03) return null
    for (let t = 0.3; t < 22; t += 0.04) {
      const x = eye.x + dir.x * t, y = eye.y + dir.y * t, z = eye.z + dir.z * t
      const c = cellAt(x, y, z, 0.05)
      if (c >= 0) return { x, y, z: level(c) }
    }
    return null
  }
  return { step, pick, free, height: (x, y, z) => (cellAt(x, y, z, 1.5) < 0 ? z : level(cellAt(x, y, z, 1.5))) }
}
