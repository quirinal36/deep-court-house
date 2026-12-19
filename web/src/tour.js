// 사진 투어: path-traced panoramas. Each is laid over the rough shape of its surroundings, so that
// walking from one to the next moves through the room instead of only fading.
import * as T from 'three'
import { HOUSE, load, has, forget, phone, bitmap, inflate } from './data.js'

const W = 256, H = 128

const material = () =>
  new T.ShaderMaterial({
    side: T.DoubleSide,
    transparent: true,
    depthTest: false,
    depthWrite: false,
    uniforms: { uFrom: { value: null }, uNext: { value: null }, uBlend: { value: 0 }, uShow: { value: 1 } },
    vertexShader: 'varying vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec3 vD; uniform sampler2D uFrom, uNext; uniform float uBlend, uShow;
      void main() {
        vec3 d = normalize(vD);
        vec2 uv = vec2(atan(d.x, d.y) / 6.2831853 + 0.5, 0.5 - asin(clamp(d.z, -1.0, 1.0)) / 3.1415927);
        vec3 c = textureLod(uFrom, uv, 0.0).rgb;
        if (uBlend > 0.0) c = mix(c, textureLod(uNext, uv, 0.0).rgb, uBlend);
        gl_FragColor = vec4(c, uShow);
      }`,
  })

function shell(depth) {
  const at = (i, j) => depth[Math.min(H - 1, Math.max(0, j)) * W + ((i + W) % W)] / 1000
  const position = new Float32Array((W + 1) * (H + 1) * 3)
  for (let j = 0; j <= H; j++)
    for (let i = 0; i <= W; i++) {
      const r = Math.max(0.15, Math.min(at(i, j), at(i - 1, j), at(i, j - 1), at(i - 1, j - 1)))
      const v = (0.5 - j / H) * Math.PI, a = (i / W - 0.5) * 2 * Math.PI
      position.set([Math.sin(a) * Math.cos(v) * r, Math.cos(a) * Math.cos(v) * r, Math.sin(v) * r], (j * (W + 1) + i) * 3)
    }
  // Farthest faces first, so that near things cover far ones without a depth buffer.
  const faces = []
  for (let j = 0; j < H; j++)
    for (let i = 0; i < W; i++) {
      const k = j * (W + 1) + i
      faces.push([at(i, j), k, k + 1, k + W + 1, k + 1, k + W + 2, k + W + 1])
    }
  faces.sort((a, b) => b[0] - a[0])
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.BufferAttribute(position, 3))
  g.setIndex(faces.flatMap((f) => f.slice(1)))
  return g
}

// Large pictures held at once; one of 6144 x 3072 takes 75 MB of the card.
const LARGE = phone ? 2 : 3

export function makeTour(renderer) {
  const scene = new T.Scene()
  const stops = new Map(HOUSE.stops.filter((s) => HOUSE.panos[s.id]).map((s) => [s.id, s]))
  const views = new Map() // id/light: { mesh, depth, large, ... }
  const limit = Math.min(phone ? 4096 : 16384, renderer.capabilities.maxTextureSize)
  const texture = (image) => {
    const t = new T.Texture(image)
    t.flipY = false
    t.colorSpace = T.NoColorSpace
    t.minFilter = t.magFilter = T.LinearFilter
    t.wrapS = T.RepeatWrapping
    t.generateMipmaps = false
    t.needsUpdate = true
    return t
  }
  let light = 'day', changed = true, clock = 0
  const shapes = new Map()
  const ready = new Set() // the views that are there
  const lit = (id) => (HOUSE.panos[id][light] ? light : 'day')

  // The small picture of a stop on the shape of its surroundings. What cannot be read is asked for again next time.
  function near(id, name) {
    const key = id + '/' + name
    if (!views.has(key))
      views.set(
        key,
        open(id, name).catch((e) => {
          views.delete(key)
          forget('near-' + id)
          throw e
        }),
      )
    return views.get(key)
  }
  async function open(id, name) {
    await load(['near-' + id])
    if (!shapes.has(id)) {
      const depth = has('depth/' + id) ? new Uint16Array((await inflate('depth/' + id)).buffer) : new Uint16Array(W * H).fill(4000)
      shapes.set(id, { depth, geometry: shell(depth) })
    }
    const { depth, geometry } = shapes.get(id)
    const small = await bitmap(`small/${id}/${name}`, { type: 'image/jpeg' })
    const mesh = new T.Mesh(geometry, material())
    mesh.frustumCulled = false
    mesh.visible = false
    mesh.material.uniforms.uFrom.value = texture(small)
    scene.add(mesh)
    const v = { id, name, mesh, depth, large: null, blend: 0, used: 0 }
    ready.add(v)
    return v
  }
  // Adds the large picture.
  async function sharpen(id, name) {
    const v = await near(id, name)
    v.used = ++clock
    if (!v.large) {
      makeRoom()
      const mine = (v.large = (async () => {
        await load([`pano-${id}-${name}`])
        const width = HOUSE.panos[id][name]
        const fit = width > limit ? { width: limit, height: limit / 2 } : {}
        const t = texture(await bitmap(`pano/${id}/${name}`, { type: 'image/jpeg', ...fit }))
        if (v.large !== mine) return void t.image.close() // no longer wanted
        renderer.initTexture(t) // uploaded now, not in the middle of a move
        t.image.close() // the card has it; a second copy in memory is of no use
        v.mesh.material.uniforms.uNext.value = t
        v.blend = 0.001
        changed = true
      })().catch((e) => {
        blur(v)
        throw e
      }))
    }
    return v.large
  }
  // Lets the large picture of a stop go.
  function blur(v) {
    const u = v.mesh.material.uniforms
    v.large = null
    v.blend = u.uBlend.value = 0
    u.uNext.value?.dispose()
    u.uNext.value = null
    forget(`pano-${v.id}-${v.name}`)
  }
  const large = () => [...ready].filter((v) => v.large)
  function makeRoom() {
    const idle = large().filter((v) => !v.mesh.visible).sort((a, b) => a.used - b.used)
    for (const v of idle.slice(0, Math.max(0, large().length - LARGE + 1))) blur(v)
  }

  const ease = (t) => t * t * (3 - 2 * t)
  const t = {
    scene,
    stops,
    at: null,
    moving: false,
    asleep: false, // another page is open: moves end at once
    eye: new T.Vector3(),
    // How far the first solid thing is from the current stop in direction d.
    distance(d) {
      const view = t.view
      if (!view) return 99
      const i = Math.floor((Math.atan2(d.x, d.y) / (2 * Math.PI) + 0.5) * W) % W
      const j = Math.min(H - 1, Math.floor((0.5 - Math.asin(Math.max(-1, Math.min(1, d.z))) / Math.PI) * H))
      return view.depth[j * W + i] / 1000
    },
    // The hour the pictures are from, from the next move on.
    use(name) {
      light = name
    },
    // Whether the picture one sees is from another hour than the one asked for.
    stale: () => !!t.view && t.view.name !== lit(t.at.id),
    // Goes to a stop: by walking there if it can be seen from here, else by a dissolve. Fails if its picture cannot be read.
    go(id, still = false) {
      if (!stops.has(id) || t.moving) return Promise.resolve(false)
      t.moving = true
      const done = move(stops.get(id), still).finally(() => {
        t.moving = false
        changed = true
      })
      t.done = done.catch(() => {})
      return done
    },
    done: Promise.resolve(),
    // Another page is opened: a move under way ends now, and the large pictures are let go if memory is needed.
    async sleep(needed) {
      t.asleep = true
      t.tick?.(0, true)
      await t.done
      if (t.asleep && needed) for (const v of large()) blur(v)
    },
    // Reads the picture of a stop ahead of a move that is likely to come.
    async expect(id) {
      if (!t.moving && !t.asleep && stops.has(id)) await sharpen(id, lit(id)).catch(() => {})
    },
    // Advances fades; returns whether anything is still changing.
    update(now, seconds) {
      let busy = t.moving || changed
      changed = false
      t.tick?.(now)
      const v = t.view
      if (v && v.blend > 0 && v.blend < 1) {
        v.blend = Math.min(1, v.blend + seconds * 3)
        v.mesh.material.uniforms.uBlend.value = v.blend
        busy = true
      }
      return busy
    },
  }
  async function move(stop, still) {
    const from = t.view, last = t.at, name = lit(stop.id)
    const to = await near(stop.id, name)
    const sharp = sharpen(stop.id, name).catch((e) => (console.warn(e.message), t.onSoft?.()))
    // A moment's patience saves a soft picture; a slow disk does not hold the visitor up.
    await Promise.race([sharp, new Promise((r) => setTimeout(r, 900))])
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    const walk = !still && !!last?.links.includes(stop.id)
    const eye = new T.Vector3(...stop.eye), start = t.eye.clone()
    const long = !from || from === to || t.asleep ? 0 : calm ? 250 : walk ? 900 + 90 * start.distanceTo(eye) : 600
    t.at = stop
    t.view = to
    to.mesh.visible = true
    to.mesh.position.copy(eye)
    to.mesh.renderOrder = 0
    to.mesh.material.uniforms.uShow.value = 1
    t.onArrive?.(stop, walk, calm ? 0 : long)
    if (long) {
      from.mesh.renderOrder = 1
      if (!walk || calm) from.mesh.position.copy(eye)
      await new Promise((done) => {
        let begin = 0
        t.tick = (now, end) => {
          begin ||= now
          const k = end ? 1 : Math.min(1, (now - begin) / long)
          t.eye.lerpVectors(walk && !calm ? start : eye, eye, ease(k))
          from.mesh.material.uniforms.uShow.value = 1 - ease(Math.min(1, Math.max(0, (k - 0.15) / 0.7)))
          if (k === 1) (t.tick = null), done()
        }
      })
    }
    if (from && from !== to) {
      from.mesh.visible = false
      from.mesh.material.uniforms.uShow.value = 1
    }
    t.eye.copy(eye)
    // The neighbours, so that the next step is immediate: small pictures of all, the large one of the likeliest.
    const idle = window.requestIdleCallback ?? ((f) => setTimeout(f, 300))
    idle(async () => {
      for (const n of stop.links) if (stops.has(n) && t.at === stop) await near(n, lit(n)).catch(() => {})
      const next = t.likely?.(stop)
      if (next && !phone && t.at === stop) await t.expect(next)
      trim()
    })
    return true
  }
  // Keeps the pictures of this stop and its neighbours; others are read again when needed.
  async function trim() {
    const keep = new Set([t.at.id, ...t.at.links])
    for (const [key, p] of views) {
      const v = await p.catch(() => null)
      if (!v || v.mesh.visible || v === t.view || t.moving || (keep.has(v.id) && v.name === lit(v.id))) continue
      views.delete(key)
      blur(v)
      const small = v.mesh.material.uniforms.uFrom.value
      small.image.close()
      small.dispose()
      v.mesh.material.dispose()
      scene.remove(v.mesh)
      ready.delete(v)
      forget('near-' + v.id)
    }
  }
  return t
}
