// The real-time house: geometry, finishes, baked light and reflections.
import * as T from 'three'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { HOUSE, load, has, forget, inflate, bitmap, phone } from './data.js'
import { finish, unpack, isMirror, clearFinishes } from './finish.js'
import { makeMirrors } from './mirror.js'

export async function buildModel(renderer, light, progress) {
  try {
    return await build(renderer, light, progress)
  } catch (e) {
    // Everything is read from disk again if the visitor tries once more.
    for (const group of ['model', 'finishes', ...Object.keys(HOUSE.lights)]) forget(group)
    clearFinishes()
    throw e
  }
}

async function build(renderer, light, progress) {
  await load(['model', 'finishes', light], (f) => progress(f * 0.7))
  await MeshoptDecoder.ready
  const house = new T.Group()
  const layers = [0, 1, 2, 3].map((i) => {
    const g = new T.Group()
    house.add(g)
    return g
  })
  const anisotropy = Math.min(phone ? 2 : 8, renderer.capabilities.getMaxAnisotropy())

  // ---------------------------------------------------------------- pictures of the finishes
  const shared = { env: {}, pages: [], pictures: {}, pmrem: {}, edge: { value: new T.Vector4() }, haze: { value: new T.Vector3() } }
  const texture = (image, { srgb = false, repeat = false, mips = true } = {}) => {
    const t = new T.Texture(image)
    t.flipY = false
    t.premultiplyAlpha = false
    t.colorSpace = srgb ? T.SRGBColorSpace : T.NoColorSpace
    t.wrapS = t.wrapT = repeat ? T.RepeatWrapping : T.ClampToEdgeWrapping
    t.generateMipmaps = mips
    t.minFilter = mips ? T.LinearMipmapLinearFilter : T.LinearFilter
    t.anisotropy = mips ? anisotropy : 1
    t.needsUpdate = true
    return t
  }
  const gain = (data, w, h, repeat) => {
    const t = new T.DataTexture(data, w, h, T.RedFormat)
    t.magFilter = t.minFilter = T.LinearFilter
    if (repeat) t.wrapS = T.RepeatWrapping
    t.unpackAlignment = 1
    t.needsUpdate = true
    return t
  }
  let done = 0
  const wanted = HOUSE.materials.flatMap((m) => [m.map && [m.map, true], m.relief && [m.relief, false]].filter(Boolean))
  await Promise.all(
    [...new Map(wanted)].map(async ([name, srgb]) => {
      shared.pictures[name] = texture(await bitmap(name, { flip: true, ...(phone && { width: 512, height: 512 }) }), { srgb, repeat: true })
      progress(0.7 + (0.1 * ++done) / wanted.length)
    }),
  )

  // ---------------------------------------------------------------- baked light
  const pmrem = new T.PMREMGenerator(renderer)
  const lights = {}
  for (let p = 0; p < HOUSE.pages; p++) shared.pages.push({ uMap: { value: null }, uGain: { value: null }, uBend: { value: null } })
  for (let i = 0; i < HOUSE.rooms.length; i++) shared.env[i] = { value: null }

  const readLight = (name) =>
    (lights[name] ??= takeLight(name).catch((e) => {
      delete lights[name]
      forget(name)
      throw e
    }))
  async function takeLight(name) {
    await load([name])
    const l = HOUSE.lights[name]
    const out = { pages: [], env: {}, dots: {}, copies: null }
    for (let p = 0; p < HOUSE.pages; p++) {
      const [map, bend, g] = await Promise.all([bitmap(`${name}/map${p}`), bitmap(`${name}/bend${p}`), inflate(`${name}/gain${p}`)])
      out.pages.push([texture(map), gain(g, HOUSE.page / HOUSE.block, HOUSE.page / HOUSE.block), texture(bend, { mips: false })])
    }
    const open = async (key, [w, h]) => {
      const [image, g] = await Promise.all([bitmap(`${name}/${key}`), inflate(`${name}/${key}-gain`)])
      const t = texture(image, { mips: false })
      t.wrapS = T.RepeatWrapping
      return [t, gain(g, w / HOUSE.block, h / HOUSE.block, true)]
    }
    for (const { room, size } of l.probes) {
      const [a, b] = await open('probe-' + room, size)
      const flat = unpack(renderer, a, b, size)
      const env = pmrem.fromEquirectangular(flat.texture)
      out.env[HOUSE.rooms.findIndex((r) => r.id === room)] = env.texture
      for (const t of [flat, a, b]) t.dispose()
    }
    if (l.sky) out.sky = await open('sky', l.sky)
    if (l.far && has(`${name}/far`)) {
      const size = phone && { width: l.far.size[0] / 2, height: l.far.size[1] / 2 }
      out.far = (await Promise.all(['far', 'far-mask'].map((n) => bitmap(`${name}/${n}`, size || {})))).map((image) => {
        const t = texture(image, { mips: false })
        t.wrapS = T.RepeatWrapping
        return t
      })
    }
    const lit = await inflate(`${name}/lit`)
    for (const [i, [at, n, top]] of Object.entries(l.dots)) out.dots[i] = { code: lit.subarray(at, at + n), stride: 8, top }
    if (l.copies) out.copies = new Float32Array(lit.slice(l.copies[0], l.copies[0] + l.copies[1]).buffer)
    return out
  }
  const first = await readLight(light)
  progress(0.9)
  // The program must know the size of the reflection pictures.
  const env = first.env[0]
  const max = Math.log2(env.image.height) - 2
  shared.pmrem = {
    CUBEUV_TEXEL_HEIGHT: 1 / env.image.height,
    CUBEUV_TEXEL_WIDTH: 1 / (3 * Math.max(2 ** max, 7 * 16)),
    CUBEUV_MAX_MIP: max.toFixed(1),
  }

  // ---------------------------------------------------------------- geometry
  const data = await inflate('geometry')
  const read = (entry, count, stride) => {
    const out = new Uint8Array(count * stride)
    MeshoptDecoder.decodeVertexBuffer(out, count, stride, data.subarray(entry[0], entry[0] + entry[1]))
    return out.buffer
  }
  function geometry(p) {
    const g = new T.BufferGeometry()
    const index = new Uint8Array(p.count * 4)
    MeshoptDecoder.decodeIndexBuffer(index, p.count, 4, data.subarray(p.index[0], p.index[0] + p.index[1]))
    const i32 = new Uint32Array(index.buffer)
    g.setIndex(new T.BufferAttribute(p.verts < 65536 ? new Uint16Array(i32) : i32, 1))
    const add = (name, Type, size, normalized, interleaved) => {
      if (!p[name]) return
      const stride = p[name][2]
      const buffer = new T.InterleavedBuffer(new Type(read(p[name], p.verts, stride)), stride / Type.BYTES_PER_ELEMENT)
      g.setAttribute(name, new T.InterleavedBufferAttribute(buffer, size, 0, normalized))
    }
    add('position', Uint16Array, 3, false)
    add('normal', Int8Array, 3, true)
    add('uv', Uint16Array, 2, true)
    add('uv1', Uint16Array, 2, true)
    add('tint', Uint8Array, 3, true)
    return g
  }
  // Chunks share their material; what is particular to a chunk is set just before it is drawn.
  const perChunk = (mesh, spread, top = 1) => {
    const s = new T.Vector3(...spread)
    mesh.userData.top = top
    mesh.onBeforeRender = (r, sc, c, g, material) => {
      const u = material.uniforms
      if (!u) return
      u.uSpread.value.copy(s)
      if (u.uTop) u.uTop.value = mesh.userData.top
      material.uniformsNeedUpdate = true
    }
  }
  const base = (p) => new T.Matrix4().makeTranslation(...p.origin).scale(new T.Vector3(p.step, p.step, p.step))
  const doors = HOUSE.hinges.map((h) => {
    const g = new T.Group()
    g.position.set(...h.pivot)
    return { ...h, group: g, open: 0, goal: 0 }
  })
  const lids = [null, null]
  const dotted = []
  const meshes = []
  const country = [] // houses, trees and cars around: in the whole model they would stand before the house
  HOUSE.chunks.forEach((c, i) => {
    const m = HOUSE.materials[c.mat]
    const mesh = new T.Mesh(geometry(c), finish(m, { lit: c.kind, page: c.page, room: c.room, tint: !!c.tint }, shared))
    meshes.push(mesh)
    if (c.far) country.push(mesh)
    perChunk(mesh, c.spread)
    mesh.matrix = base(c)
    mesh.matrixAutoUpdate = false
    if (c.kind === 'dots') dotted.push([i, mesh])
    if (c.kind === 'lid') {
      mesh.visible = false
      lids[c.layer - 1] = mesh
    }
    const door = c.door && doors.find((d) => d.id === c.door)
    if (door) {
      mesh.matrix.premultiply(new T.Matrix4().makeTranslation(...door.pivot.map((v) => -v)))
      door.group.add(mesh)
      layers[c.layer].add(door.group)
    } else layers[c.layer].add(mesh)
  })
  let at = 0
  const copies = []
  const m4 = new T.Matrix4()
  const shapes = new Map()
  for (const s of HOUSE.sets) {
    const rows = new Float32Array(read(s.matrix, s.n, 48))
    const light1 = new T.InstancedBufferAttribute(new Float32Array(s.n * 3), 3)
    const light2 = new T.InstancedBufferAttribute(new Float32Array(s.n * 3), 3)
    copies.push({ at, n: s.n, light1, light2 })
    at += s.n
    for (const p of s.parts) {
      const m = HOUSE.materials[p.mat]
      const key = p.index[0]
      if (!shapes.has(key)) shapes.set(key, geometry(p))
      const g = new T.BufferGeometry()
      g.index = shapes.get(key).index
      Object.assign(g.attributes, shapes.get(key).attributes)
      g.setAttribute('copyLight', light1)
      g.setAttribute('copyFrom', light2)
      const mesh = new T.InstancedMesh(g, finish(m, { lit: 'copies', page: -1, room: s.room, tint: !!p.tint }, shared), s.n)
      const own = base(p)
      for (let i = 0; i < s.n; i++) {
        const r = rows.subarray(i * 12, i * 12 + 12)
        m4.set(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], 0, 0, 0, 1).multiply(own)
        mesh.setMatrixAt(i, m4)
      }
      perChunk(mesh, p.spread)
      mesh.computeBoundingSphere()
      if (s.far) country.push(mesh)
      layers[s.layer].add(mesh)
    }
  }

  // ---------------------------------------------------------------- sky
  const skyUniforms = { uMap: { value: null }, uGain: { value: null }, uEdge: shared.edge, uHaze: shared.haze }
  const sky = new T.Mesh(
    new T.SphereGeometry(900, 48, 24),
    new T.ShaderMaterial({
      side: T.BackSide,
      depthWrite: false,
      uniforms: skyUniforms,
      vertexShader: 'varying vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position.z = gl_Position.w * 0.99999; }',
      fragmentShader: `varying vec3 vD; uniform sampler2D uMap, uGain; uniform vec4 uEdge; uniform vec3 uHaze;
        void main() {
          if (uEdge.w > 0.0) {
            gl_FragColor = vec4(uHaze, 1.0);
            return;
          }
          vec3 d = normalize(vD);
          vec2 uv = vec2(atan(d.x, d.y) / 6.2831853 + 0.5, 0.5 - asin(d.z) / 3.1415927);
          vec3 c = textureLod(uMap, uv, 0.0).rgb;
          gl_FragColor = vec4(c * c * exp2(-12.0 + 18.0 * textureLod(uGain, uv, 0.0).r), 1.0);
        }`,
    }),
  )
  sky.frustumCulled = false
  sky.renderOrder = 10
  house.add(sky)

  // What lies beyond the modelled ground: one picture with a clear sky, moved a little as one walks.
  const farUniforms = { uPicture: { value: null }, uMask: { value: null }, uTop: { value: 1 }, uFarEye: { value: new T.Vector3() }, uFar: { value: new T.Vector4() } }
  const far = new T.Mesh(
    sky.geometry,
    new T.ShaderMaterial({
      side: T.BackSide,
      transparent: true,
      depthWrite: false,
      uniforms: farUniforms,
      vertexShader: 'varying vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position.z = gl_Position.w * 0.99998; }',
      fragmentShader: `varying vec3 vD; uniform sampler2D uPicture, uMask; uniform float uTop; uniform vec3 uFarEye;
        uniform vec4 uFar; // ground, reach, lowest and highest elevation in degrees
        void main() {
          vec3 d = normalize(vD);
          float flat_ = max(length(d.xy), 1e-4), s = d.z / flat_;
          float h = max(cameraPosition.z - uFar.x, 0.3), H = uFarEye.z - uFar.x;
          float D = s < 0.0 ? min(h / -s, uFar.y) : uFar.y; // how far off stands what one sees there
          vec2 to = cameraPosition.xy + d.xy / flat_ * D - uFarEye.xy;
          float slope = (s < 0.0 ? s * H / h : s) * D / length(to);
          vec2 uv = vec2(atan(to.x, to.y) / 6.2831853 + 0.5, (uFar.w - degrees(atan(slope))) / (uFar.w - uFar.z));
          if (uv.y < 0.0 || uv.y > 1.0) discard;
          vec3 c = textureLod(uPicture, uv, 0.0).rgb;
          gl_FragColor = vec4(c * c * uTop, textureLod(uMask, uv, 0.0).r);
        }`,
    }),
  )
  far.frustumCulled = false
  far.renderOrder = -1 // the first of the clear things: panes are laid over it
  far.visible = false
  house.add(far)

  let standing = true
  async function setLight(name) {
    const l = await readLight(name)
    l.pages.forEach(([map, g, bend], p) => {
      shared.pages[p].uMap.value = map
      shared.pages[p].uGain.value = g
      shared.pages[p].uBend.value = bend
    })
    for (const [i, t] of Object.entries(l.env)) shared.env[i].value = t
    for (const [i, mesh] of dotted) {
      const d = l.dots[i]
      const verts = HOUSE.chunks[i].verts
      const out = new Uint8Array(verts * d.stride)
      MeshoptDecoder.decodeVertexBuffer(out, verts, d.stride, d.code)
      mesh.geometry.setAttribute('light', new T.BufferAttribute(new Uint16Array(out.buffer), 4, true))
      mesh.userData.top = d.top
    }
    for (const c of copies) {
      for (let i = 0; i < c.n; i++) {
        const k = (c.at + i) * 6
        c.light1.array.set(l.copies.subarray(k, k + 3), i * 3)
        c.light2.array.set(l.copies.subarray(k + 3, k + 6), i * 3)
      }
      c.light1.needsUpdate = c.light2.needsUpdate = true
    }
    if (l.sky) [skyUniforms.uMap.value, skyUniforms.uGain.value] = l.sky
    const f = HOUSE.lights[name].far
    far.userData.there = !!l.far
    if (l.far) {
      ;[farUniforms.uPicture.value, farUniforms.uMask.value] = l.far
      farUniforms.uTop.value = f.top
      farUniforms.uFarEye.value.set(...f.eye)
      farUniforms.uFar.value.set(f.ground, f.reach, f.low, f.high)
    }
    far.visible = far.userData.there && standing
  }
  await setLight(light)
  house.updateMatrixWorld(true)
  const mirrors = makeMirrors(renderer, house)
  HOUSE.chunks.forEach((c, i) => isMirror(HOUSE.materials[c.mat]) && c.kind !== 'lid' && mirrors.add(meshes[i], c.room))
  progress(1)

  return {
    house,
    doors,
    mirrors,
    setLight,
    // Whether one stands on the ground; from high above, the far country does not hold.
    stand(on) {
      standing = on
      const { eye: [x, y] = [9.6, 6], radius = 45 } = HOUSE.far ?? HOUSE.lights[light].far ?? {}
      shared.edge.value.set(x, y, radius * 0.5, on ? 0 : radius * 0.96)
      far.visible = on && !!far.userData.there
      for (const m of country) m.visible = on
    },
    haze: shared.haze.value, // its light
    // Lifts storeys off: top is the highest layer still shown (3 the roof, 2 upper floor, 1 ground floor).
    setTop(top) {
      layers.forEach((g, i) => (g.visible = i <= top))
      lids.forEach((l, i) => l && (l.visible = top === i + 1))
    },
    // Reads an hour's light beforehand, so that setLight() has it at once.
    prepare: readLight,
    // reach: from how far off doors open; only: the one door that does.
    moveDoors(eye, seconds, { reach = 1.15, only } = {}) {
      let moving = false
      for (const d of doors) {
        if (eye) {
          const near = Math.hypot(eye.x - d.centre[0], eye.y - d.centre[1]) < reach + d.width * 0.5 && Math.abs(eye.z - 0.4 - d.centre[2]) < 1.4 && (!only || d.name === only)
          const away = Math.hypot(eye.x - d.centre[0], eye.y - d.centre[1]) > reach + 0.95 + d.width * 0.5
          if (near) d.goal = 1
          else if (away) d.goal = 0
        }
        if (Math.abs(d.open - d.goal) < 1e-4) continue
        moving = true
        d.open += T.MathUtils.clamp(d.goal - d.open, -seconds / 0.9, seconds / 0.9)
        const t = d.open * d.open * (3 - 2 * d.open)
        d.group.rotation.z = (d.angle * t * Math.PI) / 180
      }
      return moving
    },
  }
}

export function roomAt(p) {
  for (const r of HOUSE.rooms)
    for (const a of r.owns) if (p.x >= a[0] && p.y >= a[1] && p.z >= a[2] && p.x < a[3] && p.y < a[4] && p.z < a[5]) return r
  return HOUSE.rooms.at(-1)
}
