// Loads the data files as classic scripts: the page must work when opened from disk, where
// neither fetch nor modules are allowed.
export const HOUSE = window.HOUSE

// What places are called on the page, where that differs from house/stops.py.
const NAMES = { street: '집 앞 길', vanity: '세면 공간' }
for (const place of [...HOUSE.stops, ...HOUSE.rooms]) place.name = NAMES[place.id] ?? place.name

const parts = new Map()
const buffers = new Map()
const asked = new Map()

// Each data file calls this once per item.
window.H = (name, i, n, text) => {
  const list = parts.get(name) ?? []
  list[i] = text
  if (list.filter(Boolean).length < n) return void parts.set(name, list)
  parts.delete(name)
  buffers.set(name, list)
}

function script(src) {
  if (!asked.has(src))
    asked.set(
      src,
      new Promise((done, fail) => {
        const s = document.createElement('script')
        s.src = src
        s.onload = () => (s.remove(), done())
        s.onerror = () => (asked.delete(src), s.remove(), fail(new Error('could not read ' + src)))
        document.head.append(s)
      }),
    )
  return asked.get(src)
}

// Loads whole groups; progress(0..1) counts bytes.
export async function load(groups, progress = () => {}) {
  const files = groups.flatMap((g) => HOUSE.files[g] ?? [])
  const total = files.reduce((a, f) => a + f.bytes, 0) || 1
  let done = 0
  const queue = [...files]
  // Waits for what is under way even if one file fails, so that a second try begins with a clean slate.
  const ends = await Promise.allSettled(
    [0, 1, 2].map(async () => {
      for (let f; (f = queue.shift()); ) {
        await script(f.file)
        progress((done += f.bytes) / total)
      }
    }),
  )
  const bad = ends.find((e) => e.reason)
  if (bad) throw bad.reason
}

// Lets a group be read from disk again after its items were used and thrown away.
export const forget = (group) => (HOUSE.files[group] ?? []).forEach((f) => asked.delete(f.file))

// Phones and tablets, and computers with very little memory: smaller pictures, fewer of them at once.
// The size of the screen says nothing: a laptop scaled to 175 % has fewer points than a tablet.
export const touch = matchMedia('(pointer: coarse)').matches
export const phone = touch || (navigator.deviceMemory ?? 8) < 4

export const has = (name) => buffers.has(name)

function decode(list) {
  if (Uint8Array.fromBase64) {
    const out = list.map((t) => Uint8Array.fromBase64(t))
    return out.length === 1 ? out[0] : new Uint8Array(join(out))
  }
  const out = list.map((t) => {
    const s = atob(t), b = new Uint8Array(s.length)
    for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i)
    return b
  })
  return out.length === 1 ? out[0] : new Uint8Array(join(out))
}
function join(list) {
  const out = new Uint8Array(list.reduce((a, b) => a + b.length, 0))
  let at = 0
  for (const b of list) out.set(b, at), (at += b.length)
  return out.buffer
}

// The bytes of an item; its text is let go, so each item is read once.
export function bytes(name) {
  const list = buffers.get(name)
  if (!list) throw new Error('no data for ' + name)
  buffers.delete(name)
  return decode(list)
}

export async function inflate(name) {
  const stream = new Blob([bytes(name)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))
  return new Uint8Array(await new Response(stream).arrayBuffer())
}

// flip: rows from the bottom, as Blender and the finishes' uvs count them.
export function bitmap(name, { flip = false, type = 'image/webp', width, height } = {}) {
  const blob = new Blob([bytes(name)], { type })
  const resize = width ? { resizeWidth: width, resizeHeight: height, resizeQuality: 'high' } : {}
  return createImageBitmap(blob, { imageOrientation: flip ? 'flipY' : 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none', ...resize })
}
