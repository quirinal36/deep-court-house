// The drone: one smooth line through the house, from the entrance court over both floors, and a last look from the street.
import * as T from 'three'
import { heading } from './look.js'

const PACE = 1.1 // metres a second where it goes straight on
const TURN = 0.42 // radians a second at most, as it turns
const RATE = 60 // samples a second
const CALM = 0.75 // seconds over which every change of speed and direction is spread
const REST = 1.8 // seconds it hovers at either end, so that it sets off and stops gently

// Where it is (x, y, z), what it looks at (x, y, z), and the chapter that begins there.
const HOUSE_LINE = [
  [13.5, 5.9, 1.6, 10.8, 10.2, 1.45, '진입 마당'],
  [12.5, 7.9, 1.6, 11.0, 11.2, 1.4],
  [11.5, 9.7, 1.55, 11.3, 13.0, 1.35],
  [11.34, 11.5, 1.5, 12.6, 13.6, 1.3, '현관'],
  [11.15, 12.85, 1.5, 12.0, 14.6, 1.3],
  [10.1, 13.2, 1.5, 7.4, 13.5, 1.35],
  [8.0, 12.95, 1.5, 5.6, 11.6, 1.35, '복도'],
  [6.5, 12.1, 1.5, 5.9, 8.0, 1.4],
  [5.97, 10.2, 1.5, 6.0, 4.0, 1.4],
  [6.1, 6.9, 1.55, 5.7, 1.0, 1.45],
  [5.55, 4.95, 1.7, 2.6, 0.9, 1.55, '거실'],
  [3.9, 4.35, 2.1, 1.0, 1.2, 1.7],
  [2.2, 3.8, 2.35, 1.5, 0.3, 1.8],
  [1.5, 2.8, 2.35, 4.2, 0.6, 1.75],
  [2.2, 1.7, 2.2, 6.6, 2.0, 1.6],
  [3.6, 2.0, 1.95, 8.0, 2.8, 1.4],
  [4.9, 3.7, 1.8, 9.5, 2.6, 1.15, '식당과 주방'],
  [6.6, 4.4, 1.65, 10.4, 2.7, 1.15],
  [8.4, 3.85, 1.55, 10.9, 2.3, 1.15],
  [9.1, 3.7, 1.5, 11.0, 2.3, 1.1],
  [7.5, 4.35, 1.55, 10.3, 3.6, 1.2],
  [6.2, 5.5, 1.55, 7.6, 8.4, 1.3],
  [5.9, 7.6, 1.5, 8.4, 9.4, 1.0],
  [5.95, 9.7, 1.5, 7.9, 10.6, 1.2],
  [6.45, 11.2, 1.5, 7.8, 9.4, 1.9, '계단'],
  [7.35, 11.1, 1.55, 7.5, 8.0, 2.4],
  [7.45, 9.6, 1.85, 7.45, 5.5, 3.6],
  [7.45, 7.5, 3.1, 7.45, 3.4, 4.3],
  [7.4, 5.6, 4.25, 8.6, 3.2, 4.4, '2층'],
  [7.6, 4.25, 4.5, 11.5, 3.9, 4.3],
  [9.6, 3.75, 4.5, 12.6, 4.2, 4.2, '세면 공간'],
  [12.0, 3.55, 4.5, 15.5, 3.0, 4.2],
  [13.75, 3.55, 4.5, 17.2, 2.7, 4.0],
  [14.75, 2.6, 4.6, 18.0, 2.6, 3.9, '부부 침실'],
  [14.7, 1.7, 4.65, 17.6, 3.4, 4.0],
  [14.5, 2.7, 4.6, 17.4, 3.0, 4.0],
  [13.75, 3.5, 4.5, 16.6, 3.2, 4.1],
  [12.2, 3.5, 4.5, 13.9, 4.9, 4.1],
  [10.2, 3.5, 4.5, 11.9, 5.2, 4.1],
  [8.0, 4.0, 4.5, 8.7, 8.0, 4.4],
  [6.35, 4.9, 4.5, 6.05, 10.0, 4.4, '2층 홀'],
  [5.95, 7.0, 4.5, 6.6, 10.0, 4.6],
  [5.95, 8.8, 4.6, 7.6, 9.9, 4.85, '아내 서재'],
  [5.97, 10.2, 4.55, 7.0, 13.2, 4.3],
  [6.15, 11.35, 4.5, 7.3, 14.6, 4.1, '가족실'],
  [7.4, 11.75, 4.45, 9.0, 13.6, 4.2],
  [8.9, 11.68, 4.4, 13.0, 11.8, 4.3, '목재 복도'],
  [11.4, 11.66, 4.38, 16.0, 11.9, 4.3],
  [13.8, 11.7, 4.4, 17.2, 12.8, 4.2],
  [15.0, 11.85, 4.5, 17.2, 13.9, 4.1, '딸 방'],
  [16.2, 11.95, 4.6, 16.4, 14.6, 4.1],
  [16.8, 12.1, 4.7, 14.9, 14.4, 4.1],
]
const STREET_LINE = [
  [16.8, -9.6, 1.9, 9.6, 0, 3.2, '집 앞 전경'],
  [12.2, -11.4, 2.8, 9.4, 0, 3.2],
  [7.2, -12.6, 4.2, 9.2, 0, 3.2],
]

function sampled(keys, pace) {
  const points = keys.map((k) => new T.Vector3(k[0], k[1], k[2]))
  const curve = new T.CatmullRomCurve3(points, false, 'centripetal')
  let last = null
  const yaws = keys.map((k) => {
    const yaw = heading(k, k.slice(3, 5))
    return (last = last === null ? yaw : last + Math.atan2(Math.sin(yaw - last), Math.cos(yaw - last)))
  })
  const pitches = keys.map((k) => Math.atan2(k[5] - k[2], Math.hypot(k[3] - k[0], k[4] - k[1])))
  const times = [REST]
  for (let i = 1; i < keys.length; i++) times.push(times[i - 1] + Math.max(points[i].distanceTo(points[i - 1]) / pace, Math.abs(yaws[i] - yaws[i - 1]) / TURN, 0.5))
  const n = Math.ceil((times.at(-1) + REST) * RATE) + 1
  const rows = [0, 1, 2, 3, 4].map(() => new Float32Array(n))
  for (let s = 0, i = 0; s < n; s++) {
    const t = Math.max(REST, Math.min(times.at(-1), s / RATE))
    while (i < keys.length - 2 && t > times[i + 1]) i++
    const u = (t - times[i]) / (times[i + 1] - times[i])
    const p = curve.getPoint(Math.min(1, (i + u) / (keys.length - 1)))
    const row = [p.x, p.y, p.z, yaws[i] + (yaws[i + 1] - yaws[i]) * u, pitches[i] + (pitches[i + 1] - pitches[i]) * u]
    row.forEach((v, k) => (rows[k][s] = v))
  }
  const smooth = (row, spread) => {
    const reach = Math.ceil(spread * RATE * 2.6), out = new Float32Array(n)
    const weigh = Array.from({ length: reach * 2 + 1 }, (_, j) => Math.exp(-0.5 * ((j - reach) / (spread * RATE)) ** 2))
    const all = weigh.reduce((a, b) => a + b)
    for (let s = 0; s < n; s++) {
      let v = 0
      for (let j = -reach; j <= reach; j++) v += row[Math.max(0, Math.min(n - 1, s + j))] * weigh[j + reach]
      out[s] = v / all
    }
    return out
  }
  const [x, y, z, yaw, pitch] = rows.map((r, k) => smooth(r, k < 3 ? CALM : CALM * 1.5))
  // It leans a little into its turns.
  const lean = new Float32Array(n)
  for (let s = 1; s < n - 1; s++) {
    const fast = Math.hypot(x[s + 1] - x[s - 1], y[s + 1] - y[s - 1]) * RATE * 0.5
    lean[s] = Math.max(-0.02, Math.min(0.02, (yaw[s + 1] - yaw[s - 1]) * RATE * 0.5 * fast * 0.05))
  }
  return { n, long: (n - 1) / RATE, rows: [x, y, z, yaw, pitch, smooth(lean, 0.5)], chapters: keys.map((k, i) => k[6] && [k[6], i ? times[i] : 0]).filter(Boolean) }
}

const FADE = 0.9
const house = sampled(HOUSE_LINE, PACE), street = sampled(STREET_LINE, PACE * 0.9)

export const flight = {
  long: house.long + street.long,
  chapters: [...house.chapters, ...street.chapters.map(([name, t]) => [name, house.long + t])],
  // Writes into `out` where the drone is after so many seconds; veil: how dark the picture is, 0..1.
  at(t, out) {
    const outside = t >= house.long
    const part = outside ? street : house
    const s = Math.max(0, Math.min(part.n - 1.001, (outside ? t - house.long : t) * RATE))
    const i = Math.floor(s), u = s - i
    ;['x', 'y', 'z', 'yaw', 'pitch', 'lean'].forEach((k, j) => (out[k] = part.rows[j][i] + (part.rows[j][i + 1] - part.rows[j][i]) * u))
    out.outside = outside
    out.veil = Math.max(0, 1 - Math.abs(t - house.long) / FADE, 1 - t / (FADE * 1.3))
    return out
  },
  chapter: (t) => flight.chapters.findLast(([, from]) => t >= from - 0.01)[0],
  // The line on each floor for the plan: [[x, y, t], ...]
  line(floor) {
    const out = []
    for (let s = 0; s < house.n; s += 12) {
      const up = house.rows[2][s] > 2.9 ? 1 : 0
      if (up === floor) out.push([house.rows[0][s], house.rows[1][s], s / RATE])
    }
    return out
  },
}
