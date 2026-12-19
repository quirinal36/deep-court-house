// The floor plan in the corner: drawn from the model itself, with the stops and where one looks.
import { HOUSE } from './data.js'

const NS = 'http://www.w3.org/2000/svg'
const el = (name, attrs, parent) => {
  const e = document.createElementNS(NS, name)
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v)
  parent?.append(e)
  return e
}
const path = (loops) => loops.map((l) => 'M' + l.map(([x, y]) => `${+x.toFixed(2)} ${+(-y).toFixed(2)}`).join('L') + 'Z').join('')
const box = ([a, b, c, d]) => `M${a} ${-b}H${c}V${-d}H${a}Z`

const KERB = 6.65 // the edge of the road, metres south of the house

export function makePlan(root, { onStop, onFloor, onShow, onSeek }) {
  const svg = el('svg', { viewBox: '-1.4 -16.6 22 25.2', role: 'group', 'aria-label': '평면도' }, root)
  const floors = HOUSE.plans.map((p) => {
    const g = el('g', {}, svg)
    el('path', { d: p.things.map((h) => path([h])).join(''), class: 'things' }, g)
    el('path', { d: p.steps.map(box).join(''), class: 'steps' }, g)
    el('path', { d: p.glass.map(box).join(''), class: 'glass' }, g)
    el('path', { d: path(p.walls), class: 'walls', 'fill-rule': 'evenodd' }, g)
    return g
  })
  el('path', { d: `M-1.4 ${KERB}H20.6`, class: 'kerb' }, floors[0])
  const cone = el('path', { d: 'M0 0L-1.15 -2.3A2.6 2.6 0 0 1 1.15 -2.3Z', class: 'cone' }, svg)
  const dots = new Map()
  for (const s of HOUSE.stops) {
    if (!HOUSE.panos[s.id]) continue
    const g = el('g', { class: 'dot', tabindex: 0, role: 'button', 'aria-label': s.name, transform: `translate(${s.foot[0].toFixed(2)} ${(-s.foot[1]).toFixed(2)})` }, svg)
    el('circle', { r: 0.9, class: 'reach' }, g)
    el('circle', { r: 0.24, class: 'point' }, g)
    el('title', {}, g).textContent = s.name
    const go = (e) => (e.stopPropagation(), onStop(s.id))
    g.addEventListener('click', go)
    g.addEventListener('keydown', (e) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), go(e)))
    dots.set(s.id, [g, s])
  }
  const routes = HOUSE.plans.map((_, i) => ['whole', 'flown'].map((c) => el('path', { class: 'route ' + c }, svg)))
  const me = el('circle', { r: 0.34, class: 'me' }, svg)
  svg.addEventListener('click', (e) => {
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse())
    if (flying) {
      const [, , t, off] = lines[floor].map((q) => [...q, Math.hypot(q[0] - p.x, q[1] + p.y)]).reduce((a, b) => (b[3] < a[3] ? b : a))
      return void (off < 1.6 && onSeek(t))
    }
    if (!touring) return onFloor(p.x, -p.y, floor)
    // In the photo tour the nearest stop is meant: the points themselves are small for a finger.
    let best = null, near = 3
    for (const [id, [g, s]] of dots) {
      const d = Math.hypot(s.foot[0] - p.x, -s.foot[1] - p.y)
      if (g.style.display !== 'none' && d < near) (best = id), (near = d)
    }
    if (best) onStop(best)
  })
  let floor = 0, touring = true, flying = false, lines = []
  const draw = (line) => line.map(([x, y], i) => `${i && line[i][2] - line[i - 1][2] < 0.5 ? 'L' : 'M'}${x.toFixed(2)} ${(-y).toFixed(2)}`).join('')
  const plan = {
    floor: () => floor,
    show(n) {
      floor = n
      floors.forEach((g, i) => (g.style.display = i === n ? '' : 'none'))
      for (const [g, s] of dots.values()) g.style.display = (s.floor === 2 ? 1 : 0) === n ? '' : 'none'
      routes.forEach((r, i) => r.forEach((e) => (e.style.display = i === n ? '' : 'none')))
      onShow?.(n)
      plan.place()
    },
    // Where the visitor is, in metres; yaw clockwise from north.
    place(x = plan.x, y = plan.y, yaw = plan.yaw, here = plan.here) {
      Object.assign(plan, { x, y, yaw, here })
      const on = here === floor && x !== undefined
      for (const e of [me, cone]) e.style.display = on ? '' : 'none'
      if (!on) return
      me.setAttribute('cx', x.toFixed(2))
      me.setAttribute('cy', (-y).toFixed(2))
      cone.setAttribute('transform', `translate(${x.toFixed(2)} ${(-y).toFixed(2)}) rotate(${((yaw * 180) / Math.PI).toFixed(1)})`)
    },
    current(id) {
      for (const [k, [g]] of dots) g.classList.toggle('on', k === id)
    },
    // The drone's line: [[x, y, seconds], ...] for each floor, and how much of it is flown.
    route(on, given = lines) {
      flying = on
      lines = given
      svg.classList.toggle('flying', on)
      lines.forEach((l, i) => routes[i][0].setAttribute('d', draw(l)))
    },
    flown(t) {
      lines.forEach((l, i) => routes[i][1].setAttribute('d', draw(l.filter((q) => q[2] <= t))))
    },
    stops(on) {
      touring = on
      svg.classList.toggle('quiet', !on)
    },
  }
  plan.show(0)
  return plan
}
