// Looking around by dragging, with a little inertia; shared by the photo tour and the walk.
const STEEP = 1.45
const level = (p) => Math.max(-STEEP, Math.min(STEEP, p))
const ease = (t) => t * t * (3 - 2 * t)

// grip: radians one pixel of dragging turns.
export function looker(element, { onTap, grip }) {
  // turn, tilt: how fast the view glides on, in radians per second. max: the widest view there is, see widest().
  const s = { yaw: 0, pitch: 0, fov: 72, max: 96, turn: 0, tilt: 0, held: false }
  const down = new Map()
  let moved = 0, spread = 0, last = 0, way = null
  element.addEventListener('pointerdown', (e) => {
    if (e.button > 0) return
    down.set(e.pointerId, [e.clientX, e.clientY])
    element.setPointerCapture(e.pointerId)
    moved = 0
    s.held = true
    s.halt()
  })
  element.addEventListener('pointermove', (e) => {
    const from = down.get(e.pointerId)
    if (!from) return
    const dx = e.clientX - from[0], dy = e.clientY - from[1]
    down.set(e.pointerId, [e.clientX, e.clientY])
    if (down.size === 2) {
      const [a, b] = [...down.values()]
      const now = Math.hypot(a[0] - b[0], a[1] - b[1])
      if (spread) s.zoom((spread - now) * 0.12)
      spread = now
      moved = 99
      return
    }
    moved += Math.abs(dx) + Math.abs(dy)
    const yaw = -dx * grip(), pitch = dy * grip()
    s.yaw += yaw
    s.pitch = level(s.pitch + pitch)
    const seconds = Math.max(0.004, (e.timeStamp - last) / 1000)
    last = e.timeStamp
    const k = Math.min(1, seconds / 0.04) // the speed of about the last 40 ms
    s.turn += (yaw / seconds - s.turn) * k
    s.tilt += (pitch / seconds - s.tilt) * k
  })
  const up = (e) => {
    if (!down.delete(e.pointerId)) return
    spread = 0
    s.held = down.size > 0
    if (moved > 90 && down.size) s.turn = s.tilt = 0
    if (e.timeStamp - last > 60) s.turn = s.tilt = 0 // the hand had come to rest
    if (moved < 6 && e.type === 'pointerup') onTap?.(e)
  }
  element.addEventListener('pointerup', up)
  element.addEventListener('pointercancel', up)
  element.addEventListener('wheel', (e) => (e.preventDefault(), s.zoom(e.deltaY * 0.03)), { passive: false })
  s.zoom = (d) => (s.fov = Math.max(32, Math.min(s.max, s.fov + d)))
  s.halt = () => {
    s.turn = s.tilt = 0
    way = null
  }
  // Turns the view by itself to a direction, the short way round, within so many milliseconds.
  s.swing = (yaw, pitch, long) => {
    s.halt()
    const d = yaw - s.yaw
    way = { yaw: s.yaw, pitch: s.pitch, by: Math.atan2(Math.sin(d), Math.cos(d)), to: pitch, begin: performance.now(), long: Math.max(1, long) }
  }
  // Called for every frame; returns whether the view is still turning.
  s.settle = (seconds) => {
    if (way) {
      const k = Math.min(1, (performance.now() - way.begin) / way.long)
      s.yaw = way.yaw + way.by * ease(k)
      s.pitch = way.pitch + (way.to - way.pitch) * ease(k)
      if (k === 1) way = null
      return true
    }
    if (s.held) return true
    const speed = Math.abs(s.turn) + Math.abs(s.tilt)
    if (speed < 2e-3) return false
    s.yaw += s.turn * seconds
    s.pitch = level(s.pitch + s.tilt * seconds)
    const k = Math.exp(-seconds * 7)
    s.turn *= k
    s.tilt *= k
    return true
  }
  return s
}

// Yaw 0 looks north, clockwise positive.
export const heading = (from, to) => Math.atan2(to[0] - from[0], to[1] - from[1])
export function aim(camera, { yaw, pitch }) {
  const c = Math.cos(pitch)
  camera.up.set(0, 0, 1)
  camera.lookAt(camera.position.x + Math.sin(yaw) * c, camera.position.y + Math.cos(yaw) * c, camera.position.z + Math.sin(pitch))
}

const TALLEST = 88, NARROW = 0.72 // degrees from top to bottom; on tall phones the view is wider than the screen is
const wide = (aspect) => (aspect >= 1 ? aspect : Math.max(aspect, NARROW))
// The widest horizontal field of view this shape of window can show.
export const widest = (aspect) => Math.min(96, (360 / Math.PI) * Math.atan(Math.tan((TALLEST * Math.PI) / 360) * wide(aspect)))
// Vertical field of view for a horizontal one, held sensible on tall phones.
export function setFov(camera, fov, aspect) {
  camera.fov = Math.min(TALLEST, (360 / Math.PI) * Math.atan(Math.tan((fov * Math.PI) / 360) / wide(aspect)))
  camera.aspect = aspect
  camera.updateProjectionMatrix()
}
