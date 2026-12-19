import * as T from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { HOUSE, phone, touch } from './data.js'
import { looker, heading, aim, setFov, widest } from './look.js'
import { makeTour } from './tour.js'
import { makePlan } from './plan.js'
import { album, onlyPaper, turnTo } from './paper.js'
import { buildModel, roomAt } from './model.js'
import { developer } from './develop.js'
import { walkableFloor } from './floor.js'
import { flight } from './flight.js'

const $ = (s) => document.querySelector(s)
const $$ = (s) => [...document.querySelectorAll(s)]
const canvas = $('#view')
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
const EYE = 1.65
const PANOS = Object.keys(HOUSE.panos)

album()
$('#full').onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen())
$('#full').hidden = !document.documentElement.requestFullscreen
let renderer
try {
  if (!window.DecompressionStream) throw new Error('this browser is too old')
  renderer = new T.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' })
} catch (e) {
  onlyPaper(
    window.DecompressionStream
      ? '이 컴퓨터에서는 3차원 화면을 열 수 없어 사진첩을 보여 드립니다. 브라우저 설정에서 하드웨어 가속을 켜고 다시 열면 집 안을 둘러볼 수 있습니다.'
      : '이 브라우저는 오래되어 3차원 화면을 열 수 없습니다. 크롬이나 엣지를 새 버전으로 바꾸고 다시 열면 집 안을 둘러볼 수 있습니다.',
  )
  throw e
}
renderer.debug.checkShaderErrors = location.hash === '#check' // otherwise only a pause at the start
renderer.toneMapping = T.NoToneMapping
renderer.outputColorSpace = T.LinearSRGBColorSpace // every picture is developed before it reaches the canvas
renderer.setClearColor(0x17191b)
const camera = new T.PerspectiveCamera(60, 1, 0.05, 2000)
camera.up.set(0, 0, 1)

const state = { mode: '', light: 'day', dirty: true, ev: 0, wb: 6500, top: 3 }
const wake = () => (state.dirty = true)
const inHouse = () => state.mode === 'walk' || state.mode === 'model' || state.mode === 'flight' || state.mode === 'test'

// ---------------------------------------------------------------- words on the screen
let silence = 0
function help(text) {
  $('#help').textContent = text
  $('#help').classList.add('on')
  clearTimeout(silence)
  silence = setTimeout(() => $('#help').classList.remove('on'), 6500)
}
function caption(floor, name) {
  const small = ['마당과 길', '1층', '2층'][floor]
  if ($('#caption strong').textContent === name && $('#caption small').textContent === small) return
  $('#caption small').textContent = small
  $('#caption strong').textContent = name
}
// The curtain in front of the picture. Tour and house each have their own: how much is loaded, 0..1,
// null when nothing is in the way, or a sentence about what went wrong.
const behind = { tour: null, house: null }
let lost = '' // what to say while the graphics card has let go of the page
function waiting(whose, f) {
  behind[whose] = f
  curtain()
}
function curtain() {
  const w = $('#wait'), f = lost || behind[inHouse() ? 'house' : 'tour']
  w.hidden = f === null || state.mode === 'gallery' || state.mode === 'about'
  if (w.hidden) return
  const text = typeof f === 'string'
  w.classList.toggle('text', text)
  w.querySelector('p').textContent = text ? f : '집을 불러오는 중'
  w.querySelector('button').hidden = !text || f === LOST
  if (text) return w.removeAttribute('aria-valuenow')
  w.setAttribute('aria-valuenow', Math.round(f * 100))
  w.querySelector('b').style.width = (f * 100).toFixed(1) + '%'
}
const press = (buttons, on) => buttons.forEach((b) => b.setAttribute('aria-pressed', on(b)))

// ---------------------------------------------------------------- the card may let go of the page
const LOST = '화면을 다시 준비하고 있습니다'
let reload = false
canvas.addEventListener('webglcontextlost', () => {
  lost = LOST
  curtain()
  setTimeout(() => {
    if (lost === LOST && !reload) (lost = '화면이 멈췄습니다. 페이지를 다시 열어 주세요.'), curtain()
  }, 8000)
})
// Much was computed on the card and is gone: the page starts anew, where one was.
canvas.addEventListener('webglcontextrestored', () => {
  reload = true
  if ($('#paper').hidden) startAnew()
})
function startAnew() {
  if (inHouse()) history.replaceState(null, '', '#' + state.mode)
  location.reload()
}

// ---------------------------------------------------------------- photo tour
const tour = makeTour(renderer)
const look = looker(canvas, {
  onTap: tapped,
  // A little more than the picture under the hand moves; more for a finger, which has less way to go.
  grip: () => ((2 * Math.tan((camera.fov * Math.PI) / 360)) / innerHeight) * (touch ? 1.6 : 1.2),
})
const marks = new Map()
const upstairs = (stop) => (stop.floor === 2 ? 1 : 0)
const NO_PICTURE = '이 자리의 사진을 열지 못했습니다. 폴더가 모두 복사되었는지 확인해 주세요.'

// Which way to look on arrival: 'own' the stop's own view, 'open' the same with a slow turn at the very start,
// 'keep' as now, 'walk' as one came, 'plan' turning to the stop's own view on the way.
let arrival = 'own', bearing = null
tour.onArrive = (stop, walked, long) => {
  caption(stop.floor, stop.name)
  plan.show(upstairs(stop))
  plan.current(stop.id)
  const [a, b] = [stop.eye, stop.look]
  const own = { yaw: heading(a, b), pitch: Math.atan2(b[2] - a[2], Math.hypot(b[0] - a[0], b[1] - a[1])) * 0.6 }
  // Out on the street the house is what there is to see, though one leaves it with one's back to it.
  if (arrival === 'walk' && walked && stop.id !== 'street') {
    const to = clearView(bearing ?? look.yaw, own)
    look.swing(to.yaw, to.pitch, long)
  } else if (walked && arrival !== 'keep') look.swing(own.yaw, own.pitch, long)
  else if (arrival !== 'keep') {
    look.halt()
    Object.assign(look, own)
    if (arrival === 'open' && !calm) {
      look.yaw -= 0.2
      look.swing(own.yaw, own.pitch, 4200)
    }
  }
  makeMarks(stop)
}
tour.onSoft = () => help('이 자리의 큰 사진을 열지 못해 작은 사진으로 보여 드립니다. 폴더가 모두 복사되었는지 확인해 주세요.')
// The way on one is most likely to take: the one nearest to the middle of the view, but not back.
tour.likely = (stop) => {
  const off = (id) => Math.abs(apart(heading(stop.eye, tour.stops.get(id).eye), look.yaw))
  return stop.links.filter((id) => tour.stops.has(id) && id !== came).sort((a, b) => off(a) - off(b))[0]
}
const apart = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b))
// Looking the same way as before may end at a wall: then the view turns towards the stop's own until there is room.
function clearView(yaw, own) {
  const d = apart(own.yaw, yaw), steps = Math.ceil(Math.abs(d) / 0.15)
  const room = (yaw) => [-0.3, 0, 0.3].map((o) => tour.distance(q.set(Math.sin(yaw + o), Math.cos(yaw + o), 0))).sort((a, b) => a - b)[1]
  for (let k = 0; k < steps; k++) if (room(yaw + (d * k) / steps) > 4) return { yaw: yaw + (d * k) / steps, pitch: look.pitch + ((own.pitch - look.pitch) * k) / steps }
  return own
}
function makeMarks(stop) {
  coverUp()
  $('#marks').replaceChildren()
  marks.clear()
  for (const id of stop.links) {
    const to = tour.stops.get(id)
    if (!to) continue
    const b = document.createElement('button')
    b.className = 'mark'
    b.innerHTML = '<i></i><span></span>'
    const other = stop.floor && to.floor && stop.floor !== to.floor ? `${to.floor}층으로 · ` : ''
    b.lastChild.textContent = other + (other ? to.name.replace(/^\d층 /, '') : to.name)
    b.setAttribute('aria-label', other + to.name + ' 쪽으로 가기')
    b.onclick = () => travel(id)
    b.onpointerenter = () => tour.expect(id)
    // If its floor can be seen from here, a ring lies there. Behind a wall or on another storey: only its name.
    const way = new T.Vector3(...to.foot).sub(new T.Vector3(...stop.eye))
    const far = tour.distance(way.clone().normalize()) < way.length() - 0.45
    $('#marks').append(b)
    marks.set(id, { b, far, foot: new T.Vector3(...to.foot), eye: new T.Vector3(...to.eye), half: b.lastChild.offsetWidth / 2 + 9 }) // 9: the dot before a name without a ring
  }
}
let came = null // the stop before this one
// Goes to a stop and stays there until its picture is from the hour asked for. Returns whether one got there.
async function arrive(id, how, still) {
  if (tour.moving) return false
  arrival = how
  came = tour.at?.id
  try {
    if (!(await tour.go(id, still))) return false
    arrival = 'keep'
    for (let n = 0; n < 3 && tour.stale(); n++) await tour.go(tour.at.id, true)
  } catch (e) {
    console.warn(e.message)
    help(NO_PICTURE)
    return tour.at?.id === id
  }
  return true
}
async function travel(id, how = 'walk') {
  if (tour.moving) return
  const held = $('#marks').contains(document.activeElement) || $('#sheet').contains(document.activeElement)
  // A way on that is not in view: one turns to it first.
  bearing = null
  if (how === 'walk' && tour.at?.links.includes(id)) {
    const to = heading(tour.eye.toArray(), tour.stops.get(id).eye)
    if (Math.abs(apart(to, look.yaw)) > 0.6) {
      bearing = to
      if (!calm) look.swing(to, look.pitch * 0.5, 550)
    }
  }
  $('#marks').classList.add('off')
  $('#help').classList.remove('on')
  await arrive(id, how)
  $('#marks').classList.remove('off')
  if (tour.at) history.replaceState(null, '', '#' + tour.at.id)
  if (held && state.mode === 'tour') canvas.focus({ preventScroll: true }) // from there, Tab leads to the new ways on
  wake()
}
const q = new T.Vector3()
let covers = [] // boxes on the page that no name may slip under: the plan and the caption
const coverUp = () => (covers = ['#plan', '#caption'].map((s) => $(s).getBoundingClientRect()))
function placeMarks() {
  const w = innerWidth, h = innerHeight, taken = [], aside = { left: [], right: [] }
  const [sheet, words] = covers
  const under = (c, x, y, half) => c.width && x + half > c.left - 8 && x - half < c.right + 8 && y > c.top - 20 && y < c.bottom + 20
  const wide = sheet.width && sheet.right > w - 180 // an open plan on a phone: names stay above it
  // The nearest height, upwards or downwards, where a name of this width covers no other.
  const clear = (x, y, half, step) => {
    for (let t, n = 0; n < 8 && (t = taken.find((t) => Math.abs(t[0] - x) < t[2] + half + 6 && Math.abs(t[1] - y) < 36)); n++) y = t[1] + step
    return y
  }
  const project = (m, far) => {
    q.copy(far ? m.eye : m.foot)
    if (far) q.z = tour.eye.z + (m.eye.z - tour.eye.z) * 0.25 - 0.25
    const dist = q.distanceTo(tour.eye)
    q.applyMatrix4(camera.matrixWorldInverse)
    const behind = q.z > -0.1
    q.applyMatrix4(camera.projectionMatrix)
    return { out: behind || Math.abs(q.x) > 0.98 || Math.abs(q.y) > 0.98, x: ((q.x + 1) / 2) * w, y: ((1 - q.y) / 2) * h, dist }
  }
  for (const m of marks.values()) {
    let far = m.far, p = project(m, far)
    // A ring below the picture or under the plan is of no use: then the name alone, at eye level.
    if (!far && (p.out || under(sheet, p.x, p.y, 0))) p = project(m, (far = true))
    const d = apart(heading(tour.eye.toArray(), m.eye.toArray()), look.yaw)
    const beside = p.out && (Math.abs(d) > 0.3 || p.x < 0 || p.x > w)
    m.b.classList.toggle('far', far)
    m.b.classList.toggle('left', beside && d < 0)
    m.b.classList.toggle('right', beside && d >= 0)
    if (beside) {
      aside[d < 0 ? 'left' : 'right'].push(m)
      continue
    }
    let { x, y } = p
    const { half } = m
    if (far) {
      x = Math.max(half + 10, Math.min(w - half - 10, x))
      y = Math.max(120, Math.min(h - 40, y))
      if (wide) y = Math.min(y, sheet.top - 26)
      if (!wide && under(sheet, x, y, half)) x = sheet.right + half + 10
      y = clear(x, y, half, wide ? -38 : 38)
      if (under(words, x, y, half)) y = words.top - 24
    }
    taken.push([x, y, half])
    m.b.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`
    m.b.lastChild.style.cssText = ''
    if (far) continue
    // A ring of 33 cm radius lying on the floor, drawn 50 px wide and scaled.
    const s = Math.max(0.16, ((0.33 / p.dist) * (h / 2) * camera.projectionMatrix.elements[5]) / 50)
    const flat = Math.max(0.14, (tour.eye.z - m.foot.z) / p.dist)
    m.b.firstChild.style.transform = `scale(${s.toFixed(3)}, ${(s * flat).toFixed(3)})`
    m.b.firstChild.style.borderWidth = Math.min(16, 3 / s).toFixed(1) + 'px'
    const below = s * flat * 50 + 8
    let shift = Math.max(half + 10, Math.min(w - half - 10, x)) - x
    if (under(sheet, x + shift, y + below + 12, half)) shift = sheet.right + half + 10 - x
    const up = y + below + 30 > h || under(words, x + shift, y + below + 12, half)
    m.b.lastChild.style.top = (up ? -below - 26 : below).toFixed(0) + 'px'
    m.b.lastChild.style.left = shift.toFixed(0) + 'px'
  }
  // Ways on out of view wait at the edge of the screen, with an arrow.
  for (const [side, list] of Object.entries(aside)) {
    const low = sheet.width && (side === 'left' || wide) ? sheet.top : words.top
    const top = Math.max(130, Math.min(h * 0.46, low - 30 - 42 * (list.length - 1)))
    list.forEach((m, i) => {
      const x = side === 'left' ? m.half + 17 : w - m.half - 17
      const y = clear(x, top + 42 * i, m.half + 3, -42)
      taken.push([x, y, m.half + 3])
      m.b.style.transform = `translate(${side === 'left' ? 14 : w - 14}px, ${y.toFixed(0)}px)`
      m.b.lastChild.style.cssText = ''
    })
  }
}

// ---------------------------------------------------------------- real-time house
const scene = new T.Scene()
let model, film, ground, opening
// The hours there is light for. Where one is missing, the house shows the other, whatever the tour shows.
const hours = new Set(Object.keys(HOUSE.lights))
const houseLight = () => (hours.has(state.light) ? state.light : [...hours][0])
function openModel() {
  let failed = false // files still on their way must not cover up the message
  opening ??= (async () => {
    const start = performance.now(), light = houseLight()
    waiting('house', 0)
    const m = await buildModel(renderer, light, (f) => failed || waiting('house', f))
    ;[film, ground] = [await developer(renderer), await walkableFloor()]
    film.glare(!phone)
    m.lit = light
    scene.add(m.house)
    model = m
    resize()
    await renderer.compileAsync(scene, camera)
    document.documentElement.dataset.ready = Math.round(performance.now() - start)
    waiting('house', null)
  })().catch((e) => {
    opening = null
    failed = true
    waiting('house', '집의 모형을 열지 못했습니다. 폴더가 모두 복사되었는지 확인해 주세요.')
    throw e
  })
  return opening
}
// Changes the light until it is the one asked for.
let relighting = null
function relight() {
  relighting ??= (async () => {
    await null // or, with nothing to change, it would end before it is noted above, and stay noted for ever
    while (model.lit !== houseLight()) {
      const name = houseLight()
      $('#hours').classList.add('busy')
      try {
        await model.prepare(name)
        keepPicture()
        await model.setLight(name)
        model.lit = name
      } catch (e) {
        console.warn(e.message)
        hours.delete(name)
        help('이 시간의 빛을 열지 못했습니다. 폴더가 모두 복사되었는지 확인해 주세요.')
      }
    }
    relighting = null
    $('#hours').classList.remove('busy')
    clock()
    wake()
    requestAnimationFrame(() => requestAnimationFrame(dissolve))
  })()
  return relighting
}
// The house in its old light stays before the new one and melts away.
const before = $('#before')
function keepPicture() {
  if (behind.house !== null || !drawn || !inHouse()) return
  before.width = canvas.width
  before.height = canvas.height
  shoot()
  before.getContext('2d').drawImage(canvas, 0, 0) // in the same breath: the canvas is swept after it
  before.className = 'on'
}
const dissolve = () => before.className === 'on' && (before.className = 'off')
let drawn = false
// One picture of the house, with what its mirrors show.
function shoot() {
  const { x, y } = renderer.getDrawingBufferSize(sizes)
  if (model.house.visible) model.mirrors.update(camera, HOUSE.rooms.indexOf(roomAt(camera.position)), x, y)
  model.haze.set(...(model.lit === 'dusk' ? [0.03, 0.04, 0.065] : [0.6, 0.63, 0.65])).divideScalar(2 ** state.ev) // looks the same at every exposure
  film.render(scene, camera, state.ev, state.wb)
  drawn = true
}
const sizes = new T.Vector2()
const me = { x: 0, y: 0, z: 0, eye: 0, known: false }
const speed = { x: 0, y: 0 }
const stick = { x: 0, y: 0 }
const keys = new Set()
const on = (k) => Number(keys.has(k))
let goal = null
// By the light that is there: a new one may still be on its way.
const shown = () => model?.lit ?? houseLight()
const ev = (room) => (shown() === 'dusk' ? room.dusk : room.ev)
const wb = (room) => (shown() === 'dusk' ? room.wb_dusk : room.wb) ?? 6500

// Stands the visitor at a place, facing `to`.
function enter([x, y, z], to) {
  Object.assign(me, { x, y, z: ground.height(x, y, z), known: true })
  me.eye = me.z
  if (to) {
    look.yaw = heading([x, y], to)
    look.pitch = look.turn = look.tilt = 0
  }
  const room = roomAt({ x, y, z: me.z + EYE })
  state.ev = ev(room)
  state.wb = wb(room)
  goal = null
  speed.x = speed.y = 0
  wake()
}

// Moves the visitor; returns whether anything changes.
function stroll(seconds) {
  look.yaw += (on('tr') - on('tl')) * 1.9 * seconds
  const x = on('r') - on('l') + stick.x, y = on('f') - on('b') + stick.y
  const s = Math.sin(look.yaw), c = Math.cos(look.yaw)
  let vx = x * c + y * s, vy = y * c - x * s
  if (x || y) goal = null
  else if (goal) {
    vx = goal.x - me.x
    vy = goal.y - me.y
    if (Math.hypot(vx, vy) < 0.12 || performance.now() > goal.until) goal = null
  }
  const l = Math.hypot(vx, vy)
  const pace = on('run') ? 3.1 : 1.55
  const want = l > 1e-3 ? (goal ? 1 : Math.min(1, l)) / l : 0
  const k = 1 - Math.exp(-seconds * 9)
  speed.x += (vx * want * pace - speed.x) * k
  speed.y += (vy * want * pace - speed.y) * k
  let moving = Math.hypot(speed.x, speed.y) > 0.01
  if (moving && !ground.step(me, speed.x * seconds, speed.y * seconds)) {
    if (goal && performance.now() > goal.until - 8000) goal = null // stuck behind something
    moving = l > 0
  }
  me.eye += (me.z - me.eye) * k
  return moving || !!goal || on('tr') + on('tl') > 0 || Math.abs(me.eye - me.z) > 1e-3
}

const KEYS = {
  KeyW: 'f', ArrowUp: 'f', KeyS: 'b', ArrowDown: 'b', KeyA: 'l', KeyD: 'r', ArrowLeft: 'tl', ArrowRight: 'tr', KeyQ: 'tl', KeyE: 'tr',
  ShiftLeft: 'run', ShiftRight: 'run',
}
addEventListener('keydown', (e) => {
  const k = KEYS[e.code]
  if (state.mode === 'flight' && !e.ctrlKey && !e.metaKey && !e.altKey) return steer(e)
  if (!k || e.ctrlKey || e.metaKey || e.altKey || (state.mode !== 'tour' && state.mode !== 'walk')) return
  if (!keys.has(k) && state.mode === 'tour' && k === 'f') ahead()
  keys.add(k)
  look.halt()
  if (k !== 'run') e.preventDefault()
  wake()
})
addEventListener('keyup', (e) => keys.delete(KEYS[e.code]))
addEventListener('blur', () => keys.clear())
// In the photo tour "forward" goes to the stop one looks at.
function ahead() {
  let best = null, near = 0.75
  for (const [id, m] of marks) {
    const off = Math.abs(apart(heading(tour.eye.toArray(), m.eye.toArray()), look.yaw))
    if (off < near) (near = off), (best = id)
  }
  if (best) travel(best)
}
// A tap on the floor walks there.
function tapped(e) {
  canvas.focus({ preventScroll: true })
  if (state.mode !== 'walk' || !ground) return
  q.set((e.clientX / innerWidth) * 2 - 1, 1 - (e.clientY / innerHeight) * 2, 0.5).unproject(camera).sub(camera.position).normalize()
  goal = ground.pick(camera.position, q)
  if (goal) goal.until = performance.now() + 9000
  wake()
}
{
  const s = $('#stick')
  const move = (e) => {
    const r = s.getBoundingClientRect()
    const x = ((e.clientX - r.left) / r.width) * 2 - 1, y = ((e.clientY - r.top) / r.height) * 2 - 1
    const l = Math.max(1, Math.hypot(x, y))
    stick.x = x / l
    stick.y = -y / l
    s.firstElementChild.style.transform = `translate(${stick.x * 36}px, ${-stick.y * 36}px)`
    wake()
  }
  const end = () => {
    stick.x = stick.y = 0
    s.firstElementChild.style.transform = ''
  }
  s.addEventListener('pointerdown', (e) => (s.setPointerCapture(e.pointerId), move(e)))
  s.addEventListener('pointermove', (e) => s.hasPointerCapture(e.pointerId) && move(e))
  s.addEventListener('pointerup', end)
  s.addEventListener('pointercancel', end)
}

// ---------------------------------------------------------------- the drone
const drone = { t: 0, on: false, at: {}, held: 0, turned: null }
const LAST = flight.long
const minutes = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`
$('#seek').max = LAST
$('#ticks').innerHTML = flight.chapters.slice(1).map(([, t]) => `<i style="left:${((t / LAST) * 100).toFixed(2)}%"></i>`).join('')
let alone = 0
// After a while without a hand on it, the page steps back behind the picture.
function company() {
  delete document.body.dataset.alone
  clearTimeout(alone)
  if (state.mode === 'flight' && drone.on) alone = setTimeout(() => (document.body.dataset.alone = ''), 2600)
}
for (const type of ['pointermove', 'pointerdown', 'keydown', 'focusin']) addEventListener(type, company, { passive: true })
function fly(on) {
  if (on && drone.t >= LAST) drone.t = 0
  drone.on = on
  const now = on ? 'fly' : drone.t >= LAST ? 'end' : ''
  if (now) $('#play').dataset.now = now
  else delete $('#play').dataset.now
  $('#play').setAttribute('aria-label', { fly: '멈춤', end: '처음부터 다시', '': '재생' }[now])
  company()
  wake()
}
function seek(t) {
  drone.t = Math.max(0, Math.min(LAST, t))
  look.halt()
  look.yaw = look.pitch = 0
  drone.jump = true
  if (!drone.on) fly(false)
  wake()
}
function steer(e) {
  if (e.target.closest?.('button') && (e.code === 'Space' || e.code === 'Enter')) return
  if (e.code === 'Space') fly(!drone.on)
  else if (e.code === 'ArrowRight' || e.code === 'ArrowLeft') seek(drone.t + (e.code === 'ArrowRight' ? 5 : -5))
  else return
  e.preventDefault()
}
$('#play').onclick = () => fly(!drone.on)
$('#seek').oninput = (e) => seek(+e.target.value)
// Moves the drone on and puts the camera there; returns whether anything changes.
function glide(seconds) {
  if (drone.on) {
    drone.t = Math.min(LAST, drone.t + seconds)
    if (drone.t >= LAST) fly(false)
  }
  const turning = look.settle(seconds)
  if (turning) drone.held = 1.6
  else if (drone.on && (drone.held -= seconds) < 0) {
    // Let go of, the view comes back to where the drone looks.
    const k = Math.exp(-seconds * 1.5)
    look.yaw = Math.atan2(Math.sin(look.yaw), Math.cos(look.yaw)) * k
    look.pitch *= k
  }
  const p = flight.at(drone.t, drone.at)
  camera.position.set(p.x, p.y, p.z)
  setFov(camera, look.fov, innerWidth / innerHeight)
  aim(camera, { yaw: p.yaw + look.yaw, pitch: Math.max(-1.45, Math.min(1.45, p.pitch + look.pitch)) })
  camera.rotateZ(-p.lean)
  $('#veil').style.opacity = p.veil.toFixed(3)
  $('#seek').value = drone.t
  $('#seek').style.setProperty('--at', ((drone.t / LAST) * 100).toFixed(2) + '%')
  $('#seek').setAttribute('aria-valuetext', flight.chapter(drone.t))
  $('#clock').textContent = `${minutes(drone.t)} / ${minutes(LAST)}`
  const up = p.z > 2.9 && !p.outside ? 1 : 0
  if (up !== plan.floor() && (drone.on || drone.jump)) plan.show(up)
  plan.place(p.x, p.y, p.yaw + look.yaw, up)
  const tenth = Math.floor(drone.t * 5)
  if (tenth !== drone.drawn) plan.flown(drone.t), (drone.drawn = tenth)
  const [name] = [flight.chapter(drone.t)]
  caption(p.outside || name === '진입 마당' ? 0 : up + 1, name)
  return drone.on || turning
}

// ---------------------------------------------------------------- whole model
const orbit = new OrbitControls(camera, canvas)
orbit.enabled = false
orbit.enableDamping = true
orbit.dampingFactor = 0.07
orbit.minDistance = 5
orbit.maxDistance = 70
orbit.maxPolarAngle = Math.PI * 0.49
orbit.addEventListener('change', wake)
const LIFTED = { 3: 0.1, 2: 0.95, 1: 1.1 } // exposure by the highest storey shown: rooms are darker than roofs
const WHITE = { 3: 6500, 2: 5800, 1: 5800 }
function showModel() {
  const back = innerWidth < innerHeight ? 1.7 : 1
  orbit.target.set(9.6, 6.2, 2.2)
  camera.position.set(9.6 + 17.4 * back, 6.2 - 27.2 * back, 2.2 + 15.8 * back)
  orbit.enabled = true
  orbit.update()
  state.ev = LIFTED[state.top]
  state.wb = WHITE[state.top]
}

// ---------------------------------------------------------------- modes
async function setMode(mode) {
  const last = state.mode
  if (last === mode) return
  if (reload && mode !== 'gallery' && mode !== 'about') {
    state.mode = mode
    return startAnew()
  }
  state.mode = mode
  const paper = turnTo(mode)
  $('#help').classList.remove('on')
  orbit.enabled = false
  keys.clear()
  look.halt()
  if (last === 'flight') {
    fly(false)
    Object.assign(look, drone.turned)
    $('#veil').style.opacity = 0
    plan.route(false)
  }
  before.className = ''
  company()
  curtain()
  clock()
  if (mode !== 'tour') tour.sleep(!paper)
  if (paper) return
  look.fov = Math.min(look.max, mode === 'tour' ? 88 : 72)
  plan.stops(mode === 'tour')
  if (mode === 'flight') plan.route(true, [flight.line(0), flight.line(1)])
  coverUp()
  if (mode === 'tour') return openTour(last === 'walk' && me.known)
  try {
    await openModel()
    await relight()
  } catch (e) {
    return console.warn(e.message)
  }
  if (state.mode !== mode) return
  model.setTop(mode === 'model' ? state.top : 3)
  model.stand(mode !== 'model')
  plan.current(null)
  if (mode === 'flight') {
    drone.turned = { yaw: look.yaw, pitch: look.pitch }
    look.yaw = look.pitch = 0
    look.fov = Math.min(look.max, 84)
    drone.jump = true
    if (drone.t >= LAST) drone.t = 0
    fly(!calm)
    help(touch ? '끌어서 둘러보고, 위의 단추로 낮과 해질녘을 바꿔 보세요' : '끌어서 둘러보고, 위의 단추로 낮과 해질녘을 바꿔 보세요. 스페이스 키로 멈춥니다')
    // The other hour is fetched meanwhile, so that its button answers at once.
    if (!phone) setTimeout(() => [...hours].forEach((h) => model.prepare(h).catch(() => {})), 4000)
    return wake()
  }
  if (mode === 'walk') {
    if (last === 'flight') flight.at(drone.t, drone.at)
    const under = last === 'flight' && !drone.at.outside && ground.height(drone.at.x, drone.at.y, drone.at.z - 1.5)
    if (under !== false && ground.free(drone.at.x, drone.at.y, under) > 0.15) {
      // One lands where the drone was.
      enter([drone.at.x, drone.at.y, under])
      look.yaw = drone.at.yaw
      look.pitch = 0
    } else if (last === 'tour' || !me.known) {
      const { yaw, pitch } = look
      const from = tour.at ?? HOUSE.stops.find((s) => s.id === 'court') ?? HOUSE.stops[0]
      enter(from.foot, from.look)
      if (tour.at) Object.assign(look, { yaw, pitch })
    }
    help(touch ? '왼쪽 원판으로 걷고, 화면을 끌어 둘러보세요' : 'W A S D 로 걷고, 끌어서 둘러보세요. 바닥을 누르면 그곳으로 갑니다')
  } else showModel()
  wake()
}
async function openTour(walked) {
  await tour.done
  tour.asleep = false
  tour.use(state.light)
  if (walked) await arrive(nearest(), 'keep', true)
  else if (tour.at) await arrive(tour.at.id, 'keep', true)
  else {
    waiting('tour', 0.4)
    // If the first stop cannot be read, another will do.
    for (const id of new Set([first, ...PANOS])) if (await arrive(id, 'open', true)) break
    if (!tour.at) return waiting('tour', NO_PICTURE)
    waiting('tour', null)
    if (!$('#help').classList.contains('on')) help('끌어서 둘러보고, 바닥의 원이나 이름을 누르면 그 자리로 갑니다')
  }
  wake()
}
function nearest() {
  let best = null, near = 1e9
  const room = roomAt({ x: me.x, y: me.y, z: me.z + 1.2 }).id
  for (const s of tour.stops.values()) {
    const d = Math.hypot(s.foot[0] - me.x, s.foot[1] - me.y) + Math.abs(s.foot[2] - me.z) * 6 - (room === s.id ? 2 : 0)
    if (d < near) (near = d), (best = s.id)
  }
  return best
}
// Shows which hours can be chosen here, and which one is on.
function clock() {
  const here = inHouse() ? hours : new Set(Object.values(HOUSE.panos).flatMap(Object.keys))
  $('#hours').hidden = here.size < 2
  press($$('#hours button'), (b) => b.dataset.light === (inHouse() ? houseLight() : state.light))
}
// During a move the new hour waits for its end, see arrive().
async function setLight(name) {
  state.light = name
  tour.use(name)
  clock()
  if (state.mode === 'tour') {
    if (tour.at && !tour.moving && tour.stale()) await arrive(tour.at.id, 'keep', true)
  } else if (model) await relight()
  wake()
}

// ---------------------------------------------------------------- page
const plan = makePlan($('#sheet'), {
  onShow: (n) => press($$('[data-floor]'), (b) => +b.dataset.floor === n),
  onStop(id) {
    if (state.mode === 'tour') {
      if (matchMedia('(max-width: 860px)').matches && !$('#plan').classList.contains('shut')) $('#fold').click() // it covers the picture
      return void travel(id, 'plan')
    }
    const s = tour.stops.get(id)
    enter(s.foot, s.look)
  },
  onSeek: seek,
  onFloor(x, y, floor) {
    if (state.mode !== 'walk') return
    const z = ground.height(x, y, floor ? 2.975 : 0)
    if (ground.free(x, y, z) > 0.05) enter([x, y, z])
  },
})
$$('[data-floor]').forEach((b) => (b.onclick = () => plan.show(+b.dataset.floor)))
$('#fold').onclick = () => {
  const open = !$('#plan').classList.toggle('shut')
  $('#fold').setAttribute('aria-expanded', open)
  $('#fold').setAttribute('aria-label', open ? '평면도 접기' : '평면도 펴기')
  coverUp()
  wake()
}
if (innerWidth < 600 || innerHeight < 480) $('#fold').click()
$$('#tabs button').forEach((b) => (b.onclick = () => setMode(b.dataset.mode)))
$$('#hours button').forEach((b) => (b.onclick = () => setLight(b.dataset.light)))
$$('#lift button').forEach((b) => {
  b.onclick = () => {
    state.top = +b.dataset.top
    press($$('#lift button'), (o) => o === b)
    model?.setTop(state.top)
    wake()
  }
})
press($$('#lift button'), (b) => b.dataset.top === '3')
if (!hours.size) for (const mode of ['flight', 'walk', 'model']) $(`#tabs [data-mode=${mode}]`).hidden = true // not baked yet
$('#home').onclick = (e) => (e.preventDefault(), setMode(PANOS.length ? 'tour' : 'walk'))
$('#tabs [data-mode=tour]').hidden = !PANOS.length
$('#again').onclick = () => {
  if (lost) return location.reload()
  const { mode } = state
  state.mode = ''
  setMode(mode)
}

function resize() {
  const w = innerWidth, h = innerHeight
  const ratio = Math.min(devicePixelRatio, phone ? 1.5 : 2, Math.sqrt(4.2e6 / (w * h)))
  renderer.setPixelRatio(ratio)
  renderer.setSize(w, h, false)
  film?.resize(Math.round(w * ratio), Math.round(h * ratio))
  look.max = widest(w / h)
  look.zoom(0)
  coverUp()
  wake()
}
addEventListener('resize', resize)
for (const type of ['pointermove', 'pointerdown', 'wheel']) canvas.addEventListener(type, wake, { passive: true })

// ---------------------------------------------------------------- every frame, if there is anything new
let then = performance.now()
function frame(now) {
  requestAnimationFrame(frame)
  const seconds = Math.min(0.05, Math.max(0, now - then) / 1000)
  then = now
  if (state.mode === 'tour') {
    const turning = on('tr') + on('r') - on('tl') - on('l')
    look.yaw += turning * 1.2 * seconds
    const gliding = look.settle(seconds), changing = tour.update(now, seconds)
    if (!tour.view || !(changing || gliding || turning || state.dirty)) return
    state.dirty = false
    camera.position.copy(tour.eye)
    setFov(camera, look.fov, innerWidth / innerHeight)
    aim(camera, look)
    camera.updateMatrixWorld()
    renderer.setRenderTarget(null)
    renderer.render(tour.scene, camera)
    placeMarks()
    plan.place(tour.eye.x, tour.eye.y, look.yaw, upstairs(tour.at))
    return
  }
  if (!model || behind.house !== null || !(state.mode === 'model' || state.mode === 'flight' || (state.mode === 'walk' && me.known))) return
  let busy = state.dirty, want, white
  if (state.mode === 'walk') {
    busy = stroll(seconds) || busy
    busy = look.settle(seconds) || busy
    camera.position.set(me.x, me.y, me.eye + EYE)
    const room = roomAt(camera.position)
    if (room.id === 'wife') camera.position.z = me.eye + 1.45 // its ceiling is only 1.80 m high
    busy = model.moveDoors(camera.position, seconds) || busy
    setFov(camera, look.fov, innerWidth / innerHeight)
    aim(camera, look)
    want = ev(room)
    white = wb(room)
    const up = me.z > 1.7 ? 1 : 0
    if (up !== plan.here) plan.show(up)
    plan.place(me.x, me.y, look.yaw, up)
    caption(room.outside || room.id === 'garage' ? 0 : up + 1, room.name)
  } else if (state.mode === 'flight') {
    busy = glide(seconds) || busy
    busy = model.moveDoors(camera.position, seconds, { reach: 2.6, only: 'entrance' }) || busy
    const room = roomAt(camera.position)
    want = ev(room)
    white = wb(room)
    if (drone.jump) (state.ev = want), (state.wb = white), (drone.jump = false)
  } else {
    orbit.update()
    setFov(camera, 46, innerWidth / innerHeight)
    want = LIFTED[state.top] + (shown() === 'dusk' ? 2 : 0)
    white = WHITE[state.top]
  }
  // The eye takes a moment to get used to a darker room.
  state.ev = calm || Math.abs(want - state.ev) < 0.004 ? want : state.ev + (want - state.ev) * (1 - Math.exp(-seconds * 3))
  state.wb = calm || Math.abs(white - state.wb) < 4 ? white : state.wb + (white - state.wb) * (1 - Math.exp(-seconds * 3))
  if (!busy && !state.dirty && state.ev === want && state.wb === white) return
  state.dirty = false
  shoot()
}

// For tests: the camera exactly where a Blender camera stood, told as in house/cameras.py.
window.VIEW = {
  async at(position, target, fov, stops, level, white = 6500) {
    await openModel()
    turnTo((state.mode = 'test'))
    curtain()
    model.setTop(3)
    model.stand(true)
    camera.position.set(...position)
    camera.lookAt(...(level ? [target[0], target[1], position[2]] : target))
    setFov(camera, fov, innerWidth / innerHeight)
    if (level) {
      const rise = (target[2] - position[2]) / Math.hypot(target[0] - position[0], target[1] - position[1])
      camera.projectionMatrix.elements[9] = rise * camera.projectionMatrix.elements[5]
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
    }
    camera.updateMatrixWorld()
    state.ev = stops
    state.wb = white
    shoot()
    await new Promise((r) => requestAnimationFrame(r))
  },
  // Milliseconds per picture, waiting for the card to finish.
  time(n = 60) {
    const gl = renderer.getContext(), px = new Uint8Array(4), start = performance.now()
    for (let i = 0; i < n; i++) shoot()
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px)
    return (performance.now() - start) / n
  },
  calls() {
    renderer.info.autoReset = false
    renderer.info.reset()
    shoot()
    const { calls, triangles } = renderer.info.render
    renderer.info.autoReset = true
    return { calls, triangles, programs: renderer.info.programs.length, ...renderer.info.memory }
  },
  // A stop as one finds it on first coming there.
  open: (id) => arrive(id, 'own', true),
  tour, look, me, state, enter, drone, flight, seek, fly, glide, shoot, setMode, travel, setLight, renderer, house: () => ({ model, ground, scene, camera }),
}

// ---------------------------------------------------------------- start
resize()
requestAnimationFrame(frame)
const hash = location.hash.slice(1)
const first = [hash, 'street', 'court'].find((id) => tour.stops.has(id)) ?? PANOS[0]
const real = hours.size && ['walk', 'model', 'flight'].includes(hash)
setMode(real ? hash : PANOS.length ? 'tour' : 'walk')
