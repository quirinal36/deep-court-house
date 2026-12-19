// Packs the raw data of export.py into classic script files that a page opened from disk can load.
//   node web/pack.mjs draft|final <output folder> [raw folder]
// Every file calls H(name, base64) once per item. data/house.js says which items live where.
import { deflateRawSync } from 'node:zlib'
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { join, basename, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'
import { MeshoptEncoder } from 'meshoptimizer'

const here = dirname(fileURLToPath(import.meta.url))
const studio = join(here, '..')
const [quality = 'draft', target = join(studio, 'out', 'web-' + quality), raw = join(studio, 'out', 'web-raw', quality)] = process.argv.slice(2)
const final = quality === 'final'
const house = JSON.parse(readFileSync(join(raw, 'house.json'), 'utf8'))
const data = join(target, 'data')
rmSync(data, { recursive: true, force: true })
mkdirSync(data, { recursive: true })
await MeshoptEncoder.ready

const files = {} // group: [{ file, bytes }]
const mb = (n) => (n / 1e6).toFixed(1) + ' MB'

// A group of items becomes files of about 6 MB, so that the progress bar moves and no string grows huge.
function write(group, items) {
  files[group] = []
  let part = [], size = 0
  const flush = () => {
    if (!part.length) return
    const file = `${group}-${files[group].length}.js`
    writeFileSync(join(data, file), part.join('\n'))
    files[group].push({ file: 'data/' + file, bytes: size })
    part = []
    size = 0
  }
  const limit = 6e6
  for (const [name, buffer] of items) {
    const text = buffer.toString('base64')
    const pieces = Math.max(1, Math.ceil(text.length / limit))
    for (let i = 0; i < pieces; i++) {
      const s = text.slice(i * limit, (i + 1) * limit)
      part.push(`H(${JSON.stringify(name)},${i},${pieces},"${s}")`)
      size += s.length
      if (size > limit) flush()
    }
  }
  flush()
  console.log(group.padEnd(14), mb(files[group].reduce((a, f) => a + f.bytes, 0)), 'in', files[group].length, 'files')
}

const deflate = (b) => deflateRawSync(b, { level: 9 })

// ---------------------------------------------------------------- geometry
const bin = readFileSync(join(raw, 'geometry.bin'))
const types = { uint32: Uint32Array, uint16: Uint16Array, int8: Int8Array, uint8: Uint8Array, float32: Float32Array }
const slice = (id) => {
  const b = house.buffers[id]
  const bytes = new Uint8Array(b.bytes)
  bytes.set(bin.subarray(b.at, b.at + b.bytes))
  return { ...b, bytes, array: new types[b.type](bytes.buffer) }
}

class Blob_ {
  constructor() {
    this.parts = []
    this.size = 0
  }
  // Returns [offset, coded length]; the count and stride travel with the item.
  add(bytes) {
    this.parts.push(bytes)
    const at = this.size
    this.size += bytes.length
    return [at, bytes.length]
  }
  done() {
    return Buffer.concat(this.parts)
  }
}

const COLUMNS = ['position', 'normal', 'uv', 'uv1', 'tint']
const geometry = new Blob_()
const orders = new Map() // index buffer id -> how its vertices were put in a better order

function packPart(p) {
  if (orders.has(p.index)) return { ...p, ...orders.get(p.index).coded }
  const index = slice(p.index).array.slice()
  const [remap, unique] = MeshoptEncoder.reorderMesh(index, true, true)
  const coded = { verts: unique, index: geometry.add(MeshoptEncoder.encodeIndexBuffer(new Uint8Array(index.buffer), index.length, 4)) }
  const move = (bytes, stride) => {
    const out = new Uint8Array(unique * stride)
    for (let i = 0; i < remap.length; i++) {
      if (remap[i] === 0xffffffff) continue
      out.set(bytes.subarray(i * stride, (i + 1) * stride), remap[i] * stride)
    }
    return out
  }
  for (const c of COLUMNS) {
    if (p[c] === undefined) continue
    const b = slice(p[c])
    const stride = b.bytes.length / b.n
    coded[c] = [...geometry.add(MeshoptEncoder.encodeVertexBuffer(move(b.bytes, stride), unique, stride)), stride]
  }
  orders.set(p.index, { coded, move, unique })
  return { ...p, ...coded }
}

const round = (v) => +v.toPrecision(7)
const tidy = ({ index, light, kind, layer, room, mat, page, door, count, verts, origin, step, spread, position, normal, uv, uv1, tint, far }) => ({
  kind, layer, room, mat, page, door, count, verts, origin: origin?.map(round), step, spread: spread?.map(round), index, position, normal, uv, uv1, tint, light, far,
})
const chunks = house.chunks.map((c) => ({ raw: c, ...packPart(c) }))
const sets = house.sets.map((s) => {
  const m = slice(s.matrix)
  return { layer: s.layer, room: s.room, n: s.n, far: s.far, matrix: geometry.add(MeshoptEncoder.encodeVertexBuffer(m.bytes, s.n, 48)), parts: s.parts.map((p) => tidy(packPart(p))) }
})

// ---------------------------------------------------------------- light
const half = (h) => {
  const e = (h >> 10) & 31, m = h & 1023
  return (h & 0x8000 ? -1 : 1) * (e ? 2 ** (e - 15) * (1 + m / 1024) : (2 ** -14 * m) / 1024)
}
const floats = (file) => {
  if (!existsSync(file)) return null
  const b = readFileSync(file)
  const u = new Uint16Array(b.buffer, b.byteOffset, b.length / 2)
  return Float32Array.from(u, half)
}
const rgb = (file, w, h) => sharp(readFileSync(file), { raw: { width: w, height: h, channels: 3 } })
const page = house.page

async function packLight(name) {
  const folder = join(raw, 'light', name)
  const light = house.lights[name]
  const items = []
  const lit = new Blob_()
  const out = { dots: {}, copies: null, probes: [], sky: light.sky }
  for (let p = 0; p < (light.pages?.length ?? 0); p++) {
    items.push([`${name}/map${p}`, await rgb(join(folder, `map${p}.rgb`), page, page).webp({ quality: 93, smartSubsample: true, effort: 5 }).toBuffer()])
    items.push([`${name}/bend${p}`, await rgb(join(folder, `bend${p}.rgb`), page / 4, page / 4).webp({ quality: 86, smartSubsample: true }).toBuffer()])
    items.push([`${name}/gain${p}`, deflate(readFileSync(join(folder, `gain${p}.r`)))])
  }
  const dots = floats(join(folder, 'dots.f16'))
  chunks.forEach((c, i) => {
    if (c.kind !== 'dots') return
    // sqrt(light / brightest of the chunk) in 11 bits
    const { move, unique } = orders.get(c.raw.index)
    const n = c.raw.verts, at = c.raw.light * 3
    let top = 1e-4
    for (let k = 0; k < n * 3; k++) top = Math.max(top, dots[at + k])
    const q = new Uint16Array(n * 4)
    for (let v = 0; v < n; v++) for (let k = 0; k < 3; k++) q[v * 4 + k] = Math.round(Math.sqrt(dots[at + v * 3 + k] / top) * 2047) << 5
    out.dots[i] = [...lit.add(MeshoptEncoder.encodeVertexBuffer(move(new Uint8Array(q.buffer), 8), unique, 8)), round(top)]
  })
  const copies = floats(join(folder, 'copies.f16'))
  if (copies) out.copies = lit.add(new Uint8Array(copies.buffer))
  items.push([`${name}/lit`, deflate(lit.done())])
  for (const r of house.rooms) {
    const size = light.probes?.[r.id]
    if (!size) continue
    items.push([`${name}/probe-${r.id}`, await rgb(join(folder, `probe-${r.id}.rgb`), ...size).webp({ quality: 88, smartSubsample: true }).toBuffer()])
    items.push([`${name}/probe-${r.id}-gain`, deflate(readFileSync(join(folder, `probe-${r.id}.r`)))])
    out.probes.push({ room: r.id, size })
  }
  if (light.sky) {
    items.push([`${name}/sky`, await rgb(join(folder, 'sky.rgb'), ...light.sky).webp({ quality: 88 }).toBuffer()])
    items.push([`${name}/sky-gain`, deflate(readFileSync(join(folder, 'sky.r')))])
  }
  // Everything beyond the model's rim: its light, and how much of each texel it covers.
  if (light.far && existsSync(join(folder, 'far.rgb'))) {
    const [width, height] = light.far.size
    items.push([`${name}/far`, await rgb(join(folder, 'far.rgb'), width, height).webp({ quality: 88, smartSubsample: true, effort: 5 }).toBuffer()])
    items.push([`${name}/far-mask`, await sharp(readFileSync(join(folder, 'far.r')), { raw: { width, height, channels: 1 } }).toColourspace('b-w').webp({ quality: 90 }).toBuffer()])
    out.far = light.far
  }
  write(name, items)
  return out
}

// ---------------------------------------------------------------- finishes
// Colour (with alpha where a leaf needs it), and normal x, normal y, roughness in one picture.
const pictures = new Map()
async function picture(key, make) {
  if (!pictures.has(key)) pictures.set(key, { name: 't' + pictures.size, buffer: await make() })
  return pictures.get(key).name
}
async function packFinish(m) {
  const { name, kind, color, mean, size, turn, flat, contrast, rough, normal, metal, coat, sheen, thin, bump, frosted } = m
  const out = { name, kind, color, mean, size, turn, flat, contrast, rough, normal, metal, coat, sheen, thin, bump, frosted }
  const edge = kind === 'scan' || final ? 1024 : 512
  if (m.diff) {
    out.map = await picture(m.diff + '|' + (m.alpha ?? '') + edge + !!m.plain_diff, async () => {
      if (m.plain_diff) {
        // Blender reads this picture as linear numbers: encoded once more, the viewer gets the same.
        const { data: d, info } = await sharp(m.diff).resize(edge, edge, { fit: 'inside' }).removeAlpha().raw().toBuffer({ resolveWithObject: true })
        const code = Uint8Array.from({ length: 256 }, (_, i) => Math.round(255 * (i / 255 <= 0.0031308 ? (i / 255) * 12.92 : 1.055 * (i / 255) ** (1 / 2.4) - 0.055)))
        return sharp(d.map((v) => code[v]), { raw: info }).webp({ quality: 84, smartSubsample: true }).toBuffer()
      }
      const a = sharp(m.diff).resize(edge, edge, { fit: 'inside', withoutEnlargement: true })
      if (!m.alpha) return a.removeAlpha().webp({ quality: 80, smartSubsample: true }).toBuffer()
      const { data: d, info } = await a.clone().ensureAlpha().raw().toBuffer({ resolveWithObject: true })
      if (m.alpha !== m.diff) {
        const mask = await sharp(m.alpha).resize(info.width, info.height, { fit: 'fill' }).removeAlpha().toColourspace('srgb').raw().toBuffer({ resolveWithObject: true })
        for (let i = 0; i < info.width * info.height; i++) d[i * 4 + 3] = mask.data[i * mask.info.channels]
      }
      return sharp(d, { raw: info }).webp({ quality: 80, alphaQuality: 80 }).toBuffer()
    })
    out.alpha = !!m.alpha
  }
  if (m.nor_gl || m.rough_file) {
    out.relief = await picture('n|' + m.nor_gl + '|' + m.rough_file + edge, async () => {
      const read = (f) => f && sharp(f).resize(edge, edge, { fit: 'fill' }).removeAlpha().toColourspace('srgb').raw().toBuffer({ resolveWithObject: true })
      const [n, r] = [await read(m.nor_gl), await read(m.rough_file)]
      const d = Buffer.alloc(edge * edge * 3)
      for (let i = 0; i < edge * edge; i++) {
        d[i * 3] = n ? n.data[i * n.info.channels] : 128
        d[i * 3 + 1] = n ? n.data[i * n.info.channels + 1] : 128
        d[i * 3 + 2] = r ? r.data[i * r.info.channels + Math.min(m.rough_channel ?? 0, r.info.channels - 1)] : 128
      }
      return sharp(d, { raw: { width: edge, height: edge, channels: 3 } }).webp({ quality: 84, smartSubsample: true }).toBuffer()
    })
    if (!m.nor_gl) out.normal = 0
    if (!m.rough_file && !Array.isArray(rough)) out.rough = [rough, rough]
  }
  return out
}

// ---------------------------------------------------------------- all together
const materials = []
for (const m of house.materials) materials.push(await packFinish(m))
const lights = {}
// An hour whose light is only half baked is left out; the tour does without it.
for (const [name, l] of Object.entries(house.lights)) if (l.pages?.length === house.pages && l.sky) lights[name] = await packLight(name)
write('finishes', [...pictures.values()].map((p) => [p.name, p.buffer]))
write('model', [
  ['geometry', deflate(geometry.done())],
  ['nav.height', deflate(readFileSync(join(raw, 'nav.height')))],
  ['nav.room', deflate(readFileSync(join(raw, 'nav.room')))],
  ['grade', deflate(readFileSync(join(raw, 'grade.u16')))],
])
const panos = {}
const folder = join(raw, 'panos')
for (const s of house.stops) {
  const items = []
  for (const name of ['day', 'dusk']) {
    const file = join(folder, `${s.id}-${name}.jpg`)
    if (!existsSync(file)) continue
    const picture = sharp(file)
    const { width } = await picture.metadata()
    ;(panos[s.id] ??= {})[name] = width
    write(`pano-${s.id}-${name}`, [[`pano/${s.id}/${name}`, await picture.jpeg({ quality: width > 4000 ? 86 : 90, mozjpeg: true }).toBuffer()]])
    // Something to look at while the large one loads, and the picture on the stop's card.
    items.push([`small/${s.id}/${name}`, await sharp(file).resize(768).jpeg({ quality: 72 }).toBuffer()])
  }
  if (existsSync(join(folder, s.id + '.depth'))) items.push([`depth/${s.id}`, deflate(readFileSync(join(folder, s.id + '.depth')))])
  if (items.length) write('near-' + s.id, items)
}

// ---------------------------------------------------------------- gallery: the final stills, if there are any
const gallery = []
const titles = JSON.parse(readFileSync(join(here, 'gallery.json'), 'utf8'))
for (const [k, t] of Object.entries(titles)) titles[k + '-dusk'] ??= t + ', 해질녘'
const stills = ['stills', 'final'].map((f) => join(studio, 'out', f)).find(existsSync) ?? ''
const inside = join(target, 'gallery')
rmSync(inside, { recursive: true, force: true })
if (existsSync(stills)) {
  const found = readdirSync(stills).filter((f) => /\.(png|jpe?g)$/i.test(f))
  const name = (f) => basename(f).replace(/\.\w+$/, '')
  const rank = (f) => Object.keys(titles).indexOf(name(f))
  mkdirSync(inside, { recursive: true })
  for (const f of found.filter((f) => name(f) in titles).sort((a, b) => rank(a) - rank(b))) {
    const still = sharp(join(stills, f))
    const { width, height } = await still.metadata()
    await still.clone().resize(Math.min(width, 2880)).jpeg({ quality: 88, mozjpeg: true }).toFile(join(inside, name(f) + '.jpg'))
    await still.clone().resize(720).jpeg({ quality: 80, mozjpeg: true }).toFile(join(inside, name(f) + '-s.jpg'))
    gallery.push({ id: name(f), title: titles[name(f)], width, height })
  }
}

const pick = ({ id, name, box, owns, probe, ev, dusk, wb, wb_dusk, outside }) => ({ id, name, box, owns, probe, ev, dusk, wb, wb_dusk, outside })
const manifest = {
  quality, rooms: house.rooms.map(pick), stops: house.stops, plans: house.plans, hinges: house.hinges, open: house.open, block: house.block, nav: house.nav, grade: house.grade, balance: house.balance, page,
  pages: house.pages, far: house.far, materials, chunks: chunks.map(tidy), sets, lights, panos, gallery, files,
}
const text = JSON.stringify(manifest)
writeFileSync(join(data, 'house.js'), 'window.HOUSE=' + text)
const walk = ['model', 'finishes', ...Object.keys(lights)].flatMap((g) => files[g]).reduce((a, f) => a + f.bytes, 0)
console.log('manifest', mb(text.length), '| free walk data', mb(walk), '| everything', mb(readdirSync(data).reduce((a, f) => a + statSync(join(data, f)).size, 0)))
