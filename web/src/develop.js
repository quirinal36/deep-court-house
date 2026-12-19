// Develops the linear picture like the camera in Blender does: exposure, a little glare around
// bright windows, then Blender's own AgX table.
import * as T from 'three'
import { HOUSE, inflate } from './data.js'

const flat = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }'

export async function developer(renderer) {
  const { n, low, high } = HOUSE.grade
  const raw = await inflate('grade')
  const from = new Uint16Array(raw.buffer)
  const to = new Uint16Array(n * n * n * 4)
  for (let b = 0; b < n; b++)
    for (let g = 0; g < n; g++)
      for (let r = 0; r < n; r++) {
        const s = (b * n * n + g * n + r) * 3, d = (b * n * n + g * n + r) * 4
        for (let k = 0; k < 3; k++) to[d + k] = T.DataUtils.toHalfFloat(from[s + k] / 65535)
        to[d + 3] = 15360
      }
  const table = new T.Data3DTexture(to, n, n, n)
  table.type = T.HalfFloatType
  table.format = T.RGBAFormat
  table.minFilter = table.magFilter = T.LinearFilter
  table.needsUpdate = true

  const target = new T.WebGLRenderTarget(4, 4, { type: T.HalfFloatType, samples: 4 })
  const soft = [0, 1].map(() => new T.WebGLRenderTarget(4, 4, { type: T.HalfFloatType, depthBuffer: false }))
  const camera = new T.Camera()
  const scene = new T.Scene()
  const quad = new T.Mesh(new T.PlaneGeometry(2, 2))
  quad.frustumCulled = false
  scene.add(quad)
  const pass = (fragmentShader, uniforms) => new T.ShaderMaterial({ vertexShader: flat, fragmentShader, uniforms, depthTest: false, depthWrite: false })
  const blur = pass(
    `varying vec2 vUv; uniform sampler2D uFrom; uniform vec2 uStep; uniform float uTop;
     void main() {
       vec3 c = vec3(0.0);
       float w = 0.0;
       for (int i = -6; i <= 6; i++) {
         float k = exp(-float(i * i) / 14.0);
         c += min(texture2D(uFrom, vUv + uStep * float(i)).rgb, vec3(uTop)) * k;
         w += k;
       }
       gl_FragColor = vec4(c / w, 1.0);
     }`,
    { uFrom: { value: null }, uStep: { value: new T.Vector2() }, uTop: { value: 1e9 } },
  )
  const grade = pass(
    `varying vec2 vUv; uniform sampler2D uFrom, uSoft; uniform highp sampler3D uTable; uniform float uGain, uGlare; uniform mat3 uWhite;
     float noise(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
     void main() {
       vec3 c = uWhite * mix(texture2D(uFrom, vUv).rgb, texture2D(uSoft, vUv).rgb, uGlare) * uGain;
       vec3 at = clamp((log2(max(c, vec3(1e-6))) - ${low.toFixed(1)}) / ${(high - low).toFixed(1)}, 0.0, 1.0);
       c = texture(uTable, (at * ${(n - 1).toFixed(1)} + 0.5) / ${n.toFixed(1)}).rgb;
       gl_FragColor = vec4(c + (noise(gl_FragCoord.xy) - 0.5) / 255.0, 1.0);
     }`,
    { uFrom: { value: target.texture }, uSoft: { value: soft[0].texture }, uTable: { value: table }, uGain: { value: 1 }, uGlare: { value: 0.035 }, uWhite: { value: new T.Matrix3() } },
  )
  // What Blender does for a white balance, told for a few colour temperatures; between them it is blended.
  const known = Object.entries(HOUSE.balance ?? { 6500: [1, 0, 0, 0, 1, 0, 0, 0, 1] }).map(([k, m]) => [+k, m]).sort((a, b) => a[0] - b[0])
  function balance(kelvin) {
    const k = T.MathUtils.clamp(kelvin, known[0][0], known.at(-1)[0])
    const i = Math.max(1, known.findIndex((e) => e[0] >= k))
    const [a, b] = [known[i - 1], known[i] ?? known[i - 1]]
    const t = b[0] > a[0] ? (k - a[0]) / (b[0] - a[0]) : 0
    grade.uniforms.uWhite.value.set(...a[1].map((v, j) => v + (b[1][j] - v) * t))
  }
  const draw = (material, to) => {
    quad.material = material
    renderer.setRenderTarget(to)
    renderer.render(scene, camera)
  }
  return {
    glare(on) {
      grade.uniforms.uGlare.value = on ? 0.035 : 0
    },
    resize(w, h) {
      target.setSize(w, h)
      for (const s of soft) s.setSize(Math.ceil(w / 5), Math.ceil(h / 5))
    },
    // ev: stops, wb: the colour temperature that is to look white, as in house/stops.py
    render(world, eye, ev, wb = 6500) {
      balance(wb)
      renderer.setRenderTarget(target)
      renderer.render(world, eye)
      if (grade.uniforms.uGlare.value) {
        const b = blur.uniforms, [w, h] = [soft[0].width, soft[0].height]
        b.uTop.value = 12 / 2 ** ev
        b.uFrom.value = target.texture
        b.uStep.value.set(1.5 / w, 0)
        draw(blur, soft[1])
        b.uFrom.value = soft[1].texture
        b.uStep.value.set(0, 1.5 / h)
        draw(blur, soft[0])
      }
      grade.uniforms.uGain.value = 2 ** ev
      draw(grade, null)
    },
  }
}
