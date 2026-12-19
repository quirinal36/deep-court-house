// The finishes: one shader for everything, the same sums as house/mats.py makes in Blender.
// World axes are those of the house: x east, y north, z up. All light is baked.
import * as T from 'three'
import { HOUSE } from './data.js'

// light = rgb^2 * 2^(LOW + SPAN * gain), see bake.encode()
const LIGHT = /* glsl */ `
uniform sampler2D uMap, uGain, uBend;
vec3 stored(sampler2D map, sampler2D gain, vec2 uv) {
  vec3 c = texture2D(map, uv).rgb;
  return c * c * exp2(-12.0 + 18.0 * texture2D(gain, uv).r);
}`

const vertex = /* glsl */ `
uniform vec3 uSpread;
varying vec2 vUv;
varying vec3 vPos;
// Read inside the triangle: on slivers the pixel's middle may lie far outside it.
centroid varying vec3 vNormal;
#ifdef HAS_TINT
attribute vec4 tint;
centroid varying vec3 vTint;
#endif
#ifdef LIT_MAP
attribute vec2 uv1;
centroid varying vec2 vUv1;
#endif
#ifdef LIT_DOTS
attribute vec4 light;
uniform float uTop;
centroid varying vec3 vLight;
#endif
#ifdef LIT_COPIES
attribute vec3 copyLight, copyFrom;
centroid varying vec3 vLight;
varying vec3 vFrom;
#endif
invariant gl_Position;
void main() {
  vUv = uSpread.xy + uv * uSpread.z;
  mat4 m = modelMatrix;
#ifdef USE_INSTANCING
  m = m * instanceMatrix;
#endif
  vec4 p = m * vec4(position, 1.0);
#ifndef USE_INSTANCING
  // Each chunk counts from its own corner, and rounding leaves neighbours a hair apart: light dots along their seam.
  // All lie on one grid of a quarter of a millimetre; back onto it.
  p.xyz = floor(p.xyz * 4000.0 + 0.5) / 4000.0;
#endif
  vPos = p.xyz;
  vNormal = mat3(m) * normal;
#ifdef HAS_TINT
  vTint = tint.rgb * 2.0;
#endif
#ifdef LIT_MAP
  vUv1 = uv1;
#endif
#ifdef LIT_DOTS
  vLight = light.rgb * light.rgb * uTop;
#endif
#ifdef LIT_COPIES
  vLight = copyLight;
  vFrom = copyFrom;
#endif
  gl_Position = projectionMatrix * viewMatrix * p;
}`

// In the whole model the ground loses itself in an even haze before it ends.
const HAZE = /* glsl */ `
uniform vec4 uEdge; // middle, where the haze begins, where it is all there is (0: no haze)
uniform vec3 uHaze;
float haze() { return uEdge.w > 0.0 ? smoothstep(uEdge.z, uEdge.w, distance(vPos.xy, uEdge.xy)) : 0.0; }`

const fragment = /* glsl */ `
#define ENVMAP_TYPE_CUBE_UV
varying vec2 vUv;
varying vec3 vPos;
// Read inside the triangle: on slivers the pixel's middle may lie far outside it.
centroid varying vec3 vNormal;
uniform vec3 uColor, uMean, uBoxLow, uBoxHigh, uProbe;
${HAZE}
uniform vec4 uLay;       // turn (cos, sin), repeats per metre, strength of the relief
uniform vec4 uLook;      // flat, contrast, metal, coat
uniform vec3 uRough;     // low, high, sheen
uniform float uDeep;   // 1 on a coarse render: its hollows shade each other and mirror little
uniform sampler2D uEnv;
#ifdef HAS_MAP
uniform sampler2D uPicture;
#endif
#ifdef HAS_RELIEF
uniform sampler2D uRelief;
#endif
#ifdef HAS_TINT
centroid varying vec3 vTint;
#endif
#ifdef LIT_MAP
centroid varying vec2 vUv1;
${LIGHT}
#endif
#if defined(LIT_DOTS) || defined(LIT_COPIES)
centroid varying vec3 vLight;
#endif
#ifdef LIT_COPIES
varying vec3 vFrom;
#endif
#include <cube_uv_reflection_fragment>

const vec3 GREY = vec3(0.2126, 0.7152, 0.0722);

// A room's reflection picture, seen from this point and not from where it was taken.
vec3 seen(sampler2D env, vec3 low, vec3 high, vec3 probe, vec3 d, float rough) {
  if (high.x > low.x) {
    vec3 far = max((high - vPos) / d, (low - vPos) / d);
    float t = max(min(min(far.x, far.y), far.z), 0.0);
    vec3 hit = vPos + d * t - probe;
    // Rough reflections gather from all around and need the correction less.
    d = mix(normalize(hit), d, rough * rough);
    // What is farther from here than from where the picture was taken is blurred more than the picture says.
    rough = min(1.0, rough * sqrt(clamp(t / max(length(hit), 0.05), 0.5, 6.0)));
  }
  return textureCubeUV(env, vec3(d.x, d.z, -d.y), rough).rgb;
}
#ifdef MIRROR
uniform sampler2D uGlass;  // the house as this mirror shows it, see mirror.js
uniform mat4 uGlassView;
uniform vec4 uGlassSide;   // the way it faces; w: 1 while the picture is up to date
#endif
#if NEXT > 0
uniform sampler2D uEnv0;
uniform vec3 uLow0, uHigh0, uProbe0;
#endif
#if NEXT > 1
uniform sampler2D uEnv1;
uniform vec3 uLow1, uHigh1, uProbe1;
#endif
#if NEXT > 2
uniform sampler2D uEnv2;
uniform vec3 uLow2, uHigh2, uProbe2;
#endif
#if NEXT > 0
uniform vec3 uPlane[NEXT]; // axis, where, side: towards an open neighbour its picture takes over
float nextTo(vec3 plane) {
  float d = ((plane.x < 0.5 ? vPos.x : vPos.y) - plane.y) * plane.z;
  return 0.5 * (1.0 - smoothstep(0.0, 1.5, d));
}
#endif
vec3 surroundings(vec3 d, float rough) {
  vec3 c = seen(uEnv, uBoxLow, uBoxHigh, uProbe, d, rough);
#if NEXT > 0
  float w0 = nextTo(uPlane[0]);
  if (w0 > 0.004) c = mix(c, seen(uEnv0, uLow0, uHigh0, uProbe0, d, rough), w0);
#endif
#if NEXT > 1
  float w1 = nextTo(uPlane[1]);
  if (w1 > 0.004) c = mix(c, seen(uEnv1, uLow1, uHigh1, uProbe1, d, rough), w1);
#endif
#if NEXT > 2
  float w2 = nextTo(uPlane[2]);
  if (w2 > 0.004) c = mix(c, seen(uEnv2, uLow2, uHigh2, uProbe2, d, rough), w2);
#endif
  return c;
}

// How much of the surroundings a surface mirrors (Karis' fit).
vec2 share(float rough, float nv) {
  vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
  float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
  return vec2(-1.04, 1.04) * a + r.zw;
}

void main() {
  vec3 base = uColor;
  vec2 uv = mat2(uLay.x, uLay.y, -uLay.y, uLay.x) * vUv * uLay.z;
#ifdef HAS_MAP
  vec4 texel = texture2D(uPicture, uv);
  #ifdef LEAF
    texel.a = (texel.a - 0.45) / max(fwidth(texel.a), 1e-4) + 0.5;
    if (texel.a < 0.02) discard;
  #endif
  #ifdef RECOLOR
    float level = pow(max(dot(texel.rgb, GREY), 1e-4) / max(dot(uMean, GREY), 0.02), uLook.y);
    base = mix(texel.rgb * uColor / max(uMean, vec3(0.02)), uColor * level, uLook.x);
  #else
    base = texel.rgb * uColor;
  #endif
#endif
#ifdef HAS_TINT
  base *= vTint;
#endif
#ifdef GLOW
  gl_FragColor = vec4(base, 1.0);
  return;
#endif
  vec3 view = normalize(cameraPosition - vPos);
  vec3 N = normalize(vNormal);
  if (!gl_FrontFacing) N = -N;
  vec3 n = N;
  float rough = uRough.x;
#if defined(HAS_RELIEF) || defined(LIT_MAP)
  vec3 px = dFdx(vPos), py = dFdy(vPos);
#endif
#ifdef HAS_RELIEF
  vec3 relief = texture2D(uRelief, uv).rgb;
  rough = mix(uRough.x, uRough.y, relief.z);
  // The finish's own axes on this surface, from how its uvs change across the screen.
  vec2 ux = dFdx(uv), uy = dFdy(uv);
  vec3 cx = cross(N, px), cy = cross(py, N);
  vec3 tu = cy * ux.x + cx * uy.x, tv = cy * ux.y + cx * uy.y;
  float size = inversesqrt(max(max(dot(tu, tu), dot(tv, tv)), 1e-20));
  vec2 slope = (relief.xy * 2.0 - 1.0) * uLay.w;
  n = normalize(N * sqrt(max(0.05, 1.0 - min(0.95, dot(slope, slope)))) + (tu * slope.x + tv * slope.y) * size);
#endif

  vec3 light;
#ifdef LIT_MAP
  light = stored(uMap, uGain, vUv1);
  #ifdef HAS_RELIEF
    // Where the light comes from along the page's two axes: the relief turns towards it or away.
    vec2 lx = dFdx(vUv1), ly = dFdy(vUv1);
    vec3 bu = cross(py, N) * lx.x + cross(N, px) * ly.x, bv = cross(py, N) * lx.y + cross(N, px) * ly.y;
    vec2 bend = texture2D(uBend, vUv1).xy * 2.0 - 1.0;
    vec3 turn = n - N;
    float more = dot(turn, bu) * inversesqrt(max(dot(bu, bu), 1e-20)) * bend.x + dot(turn, bv) * inversesqrt(max(dot(bv, bv), 1e-20)) * bend.y;
    light *= clamp(1.0 + more * 1.2 + (dot(n, N) - 1.0) * 0.5, 0.15, 2.2);
  #endif
#endif
#ifdef LIT_DOTS
  light = vLight * clamp(1.0 + dot(n - N, vec3(-0.1, -0.2, 0.55)), 0.2, 2.0);
#endif
#ifdef LIT_COPIES
  light = vLight * max(0.08, 1.0 + dot(vFrom, n));
#endif
#ifdef UNLIT
  light = vec3(0.6);
#endif

  float metal = uLook.z;
  vec3 color = base * (1.0 - metal) * light;
  float nv = clamp(dot(n, view), 0.02, 1.0);
  vec3 f0 = mix(vec3(0.04), base, metal);
  vec2 ab = share(rough, nv);
  vec3 r = reflect(-view, n);
  // The picture was taken in the middle of the room; under a table there is less to mirror.
  float here = dot(light, GREY), there = dot(surroundings(N, 1.0), GREY);
  float open = mix(1.0, clamp(here / max(there, 1e-3), 0.0, 1.4), smoothstep(0.04, 0.34, rough) * 0.95) * (1.0 - 0.65 * uDeep);
  color *= 1.0 - 0.22 * uDeep;
  vec3 mirrored = surroundings(r, rough) * open;
#ifdef MIRROR
  if (uGlassSide.w > 0.5 && dot(N, uGlassSide.xyz) > 0.999) mirrored = texture2DProj(uGlass, uGlassView * vec4(vPos, 1.0)).rgb;
#endif
  color += mirrored * (f0 * ab.x + ab.y);
  if (uLook.w > 0.0) {
    vec2 c = share(0.25, nv);
    color += surroundings(reflect(-view, N), 0.25) * (0.04 * c.x + c.y) * uLook.w * open;
  }
  // The pale bloom of cloth: a little from everywhere, more at the edges. On dark cloth it is most of what one sees.
  if (uRough.z > 0.0) color += light * uRough.z * (0.14 + 0.5 * pow(1.0 - nv, 3.0));
  color = mix(clamp(color, vec3(0.0), vec3(64.0)), uHaze, haze()); // slivers may turn out negative, and the bloom would spread that
#ifdef LEAF
  gl_FragColor = vec4(color, clamp(texel.a, 0.0, 1.0));
#else
  gl_FragColor = vec4(color, 1.0);
#endif
}`

// Panes: what lies behind is dimmed by the glass, the room's reflection is added on top.
const pane = /* glsl */ `
#define ENVMAP_TYPE_CUBE_UV
varying vec3 vPos;
centroid varying vec3 vNormal;
uniform vec3 uColor, uBoxLow, uBoxHigh, uProbe;
uniform float uFrost;
${HAZE}
uniform sampler2D uEnv;
#include <cube_uv_reflection_fragment>
vec3 surroundings(vec3 d, float rough) {
  if (uBoxHigh.x > uBoxLow.x) {
    vec3 far = max((uBoxHigh - vPos) / d, (uBoxLow - vPos) / d);
    d = normalize(vPos + d * max(min(min(far.x, far.y), far.z), 0.0) - uProbe);
  }
  return textureCubeUV(uEnv, vec3(d.x, d.z, -d.y), rough).rgb;
}
void main() {
  vec3 view = normalize(cameraPosition - vPos), N = normalize(vNormal);
  if (!gl_FrontFacing) N = -N;
  float nv = clamp(dot(N, view), 0.0, 1.0);
  float f = 0.04 + 0.96 * pow(1.0 - nv, 5.0);
  f = 2.0 * f / (1.0 + f); // both faces of the pane
  vec3 color = surroundings(reflect(-view, N), uFrost > 0.5 ? 0.35 : 0.0) * f;
  float through = dot(uColor * uColor, vec3(0.2126, 0.7152, 0.0722)) * (1.0 - f);
  if (uFrost > 0.5) {
    color += textureCubeUV(uEnv, vec3(N.x, N.z, -N.y), 1.0).rgb * 0.5 * (1.0 - f);
    through *= 0.35;
  }
  float h = haze();
  gl_FragColor = vec4(mix(clamp(color, vec3(0.0), vec3(64.0)), uHaze, h), through * (1.0 - h));
}`

const COLUMNS = new Map()
const blank = { value: null }
// Before the house is built once more.
export const clearFinishes = () => COLUMNS.clear()

const v = (a) => new T.Vector3(...a)
// A room's or a yard's box, or an empty one for the open street, where the surroundings are far away.
const open = (r) => r.box[3] - r.box[0] > 60
const boxOf = (r, low, high, probe) => ({
  [low]: { value: open(r) ? new T.Vector3(1, 1, 1) : v(r.box.slice(0, 3)) },
  [high]: { value: open(r) ? new T.Vector3() : v(r.box.slice(3)) },
  [probe]: { value: v(r.probe) },
})

export const isMirror = (m) => m?.kind === 'plain' && m.metal === 1 && m.rough < 0.04

// One material per finish, kind of light, page and room; the programs behind them are few.
export function finish(m, { lit, page, room, tint }, shared) {
  const key = [m ? HOUSE.materials.indexOf(m) : -1, lit, page, room, tint].join()
  if (COLUMNS.has(key)) return COLUMNS.get(key)
  const r = HOUSE.rooms[room]
  const common = {
    uSpread: { value: new T.Vector3(0, 0, 1) },
    uEnv: shared.env[room] ?? blank,
    uEdge: shared.edge,
    uHaze: shared.haze,
    ...boxOf(r, 'uBoxLow', 'uBoxHigh', 'uProbe'),
  }
  const defines = { ...shared.pmrem }
  let out
  if (!m) {
    out = new T.MeshBasicMaterial({ color: 0x05060a })
  } else if (m.kind === 'glass') {
    out = new T.ShaderMaterial({
      vertexShader: vertex,
      fragmentShader: pane,
      defines,
      uniforms: { ...common, uColor: { value: v(m.color) }, uFrost: { value: m.frosted ? 1 : 0 } },
      transparent: true,
      depthWrite: false,
      blending: T.CustomBlending,
      blendSrc: T.OneFactor,
      blendDst: T.SrcAlphaFactor,
      blendSrcAlpha: T.ZeroFactor,
      blendDstAlpha: T.OneFactor,
    })
  } else {
    const turn = ((m.turn ?? 0) * Math.PI) / 180
    const rough = Array.isArray(m.rough) ? m.rough : [m.rough ?? 0.6, m.rough ?? 0.6]
    if (m.kind === 'glow') defines.GLOW = ''
    else defines[{ map: 'LIT_MAP', dots: 'LIT_DOTS', copies: 'LIT_COPIES' }[lit] ?? 'UNLIT'] = ''
    if (m.map) defines.HAS_MAP = ''
    const next = HOUSE.open?.[room] ?? []
    defines.NEXT = next.length
    next.forEach(([i], k) => Object.assign(common, { ['uEnv' + k]: shared.env[i] ?? blank }, boxOf(HOUSE.rooms[i], 'uLow' + k, 'uHigh' + k, 'uProbe' + k)))
    if (next.length) common.uPlane = { value: next.map((n) => v(n.slice(1))) }
    if (m.relief) defines.HAS_RELIEF = ''
    if (m.mean && m.color) defines.RECOLOR = ''
    if (tint) defines.HAS_TINT = ''
    if (m.alpha) defines.LEAF = ''
    if (isMirror(m)) defines.MIRROR = ''
    out = new T.ShaderMaterial({
      vertexShader: vertex,
      fragmentShader: fragment,
      defines,
      uniforms: {
        ...common,
        uColor: { value: v(m.color ?? [1, 1, 1]) },
        uMean: { value: v(m.mean ?? [1, 1, 1]) },
        uLay: { value: new T.Vector4(Math.cos(turn), Math.sin(turn), 1 / (m.size ?? 1), (m.normal ?? 1) * (1 + 28 * Math.min(m.bump ?? 0, 0.03))) },
        uDeep: { value: Math.min(1, (m.bump ?? 0) / 0.012) },
        uLook: { value: new T.Vector4(m.flat ?? 0, m.contrast ?? 1, m.metal ?? 0, m.coat ?? 0) },
        uRough: { value: new T.Vector3(...rough, m.sheen ?? 0) },
        uPicture: { value: shared.pictures[m.map] },
        uRelief: { value: shared.pictures[m.relief] },
        uTop: { value: 1 },
        ...(lit === 'map' ? shared.pages[page] : {}),
        ...(isMirror(m) && { uGlass: { value: null }, uGlassView: { value: new T.Matrix4() }, uGlassSide: { value: new T.Vector4() } }),
      },
      side: m.alpha || m.thin || lit !== 'map' ? T.DoubleSide : T.FrontSide,
      alphaToCoverage: !!m.alpha,
    })
  }
  COLUMNS.set(key, out)
  return out
}

// Takes an equirectangular picture of bake.encode() apart into a linear one that PMREM understands.
// Ours looks north in its middle, three's looks east.
export function unpack(renderer, picture, gain, [w, h]) {
  const target = new T.WebGLRenderTarget(w, h, { type: T.HalfFloatType, depthBuffer: false, wrapS: T.RepeatWrapping, generateMipmaps: false })
  const quad = new T.Mesh(
    new T.PlaneGeometry(2, 2),
    new T.ShaderMaterial({
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: `varying vec2 vUv; ${LIGHT} void main() { gl_FragColor = vec4(stored(uMap, uGain, vec2(fract(vUv.x + 0.25), 1.0 - vUv.y)), 1.0); }`,
      uniforms: { uMap: { value: picture }, uGain: { value: gain } },
      depthTest: false,
      toneMapped: false,
    }),
  )
  const scene = new T.Scene()
  scene.add(quad)
  renderer.setRenderTarget(target)
  renderer.render(scene, new T.Camera())
  renderer.setRenderTarget(null)
  quad.geometry.dispose()
  quad.material.dispose()
  target.texture.mapping = T.EquirectangularReflectionMapping
  return target
}

export const storedLight = LIGHT
