// Flat mirrors show the house itself: it is drawn once more from behind the glass, for the one mirror
// in sight that is nearest. From elsewhere they make do with the room's reflection picture.
import * as T from 'three'
import { HOUSE, phone } from './data.js'

const NEAR = 8 // metres

export function makeMirrors(renderer, scene) {
  const all = []
  const target = new T.WebGLRenderTarget(4, 4, { type: T.HalfFloatType, samples: phone ? 0 : 4 })
  const eye = new T.PerspectiveCamera()
  const frustum = new T.Frustum(), m4 = new T.Matrix4(), v3 = new T.Vector3(), plane = new T.Plane(), clip = new T.Vector4(), far = new T.Vector4()
  const half = new T.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1)

  // Notes a mirror if most of it lies in one plane. The mesh must stand in its place already.
  function add(mesh, room) {
    const { index, attributes } = mesh.geometry
    const corner = (i) => new T.Vector3().fromBufferAttribute(attributes.position, index.getX(i)).applyMatrix4(mesh.matrixWorld)
    const sides = []
    for (let i = 0; i < index.count; i += 3) {
      const [a, b, c] = [corner(i), corner(i + 1), corner(i + 2)]
      const n = b.clone().sub(a).cross(c.sub(a)), area = n.length()
      if (area < 1e-9) continue
      n.divideScalar(area)
      let side = sides.find((s) => s.n.dot(n) > 0.9995 && Math.abs(s.n.dot(a) - s.n.dot(s.at)) < 0.004)
      if (!side) sides.push((side = { n, at: a, area: 0 }))
      side.area += area
    }
    // The back of a mirror is as large as its face: the face is the one that looks into the room.
    const centre = v3.fromArray(HOUSE.rooms[room].probe).clone()
    const best = sides.filter((s) => centre.clone().sub(s.at).dot(s.n) > 0).sort((a, b) => b.area - a.area)[0]
    if (!best || best.area < 0.2) return
    all.push({ mesh, room, ...best, box: new T.Box3().setFromObject(mesh) })
  }

  // Draws what the mirror shows to this camera. room: where the camera is.
  function update(camera, room, width, height) {
    frustum.setFromProjectionMatrix(m4.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse))
    let best = null, near = NEAR
    for (const m of all) {
      m.mesh.material.uniforms.uGlassSide.value.w = 0
      const beside = room === m.room || (HOUSE.open?.[m.room] ?? []).some(([i]) => i === room)
      const d = m.box.distanceToPoint(camera.position)
      if (beside && d < near && v3.subVectors(camera.position, m.at).dot(m.n) > 0.02 && frustum.intersectsBox(m.box)) (best = m), (near = d)
    }
    if (!best) return
    const scale = phone ? 0.5 : 0.8
    target.setSize(Math.round(width * scale), Math.round(height * scale))
    const { at, n, mesh } = best
    const over = (p) => p.addScaledVector(n, -2 * (p.dot(n) - at.dot(n)))
    const flip = (d) => d.addScaledVector(n, -2 * d.dot(n))
    eye.position.copy(over(v3.copy(camera.position)))
    eye.up.copy(flip(v3.set(0, 1, 0).transformDirection(camera.matrixWorld)))
    eye.lookAt(flip(v3.set(0, 0, -1).transformDirection(camera.matrixWorld)).add(eye.position))
    eye.updateMatrixWorld()
    eye.projectionMatrix.copy(camera.projectionMatrix)
    const u = mesh.material.uniforms
    u.uGlassView.value.copy(half).multiply(eye.projectionMatrix).multiply(eye.matrixWorldInverse)
    u.uGlassSide.value.set(...n, 1)
    u.uGlass.value = target.texture
    // Nothing between the eye and the glass may be drawn: the near plane is laid into the mirror (Lengyel).
    plane.setFromNormalAndCoplanarPoint(n, at).applyMatrix4(eye.matrixWorldInverse)
    clip.set(...plane.normal, plane.constant)
    const e = eye.projectionMatrix.elements
    far.set((Math.sign(clip.x) + e[8]) / e[0], (Math.sign(clip.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14])
    clip.multiplyScalar(2 / clip.dot(far))
    ;[e[2], e[6], e[10], e[14]] = [clip.x, clip.y, clip.z + 1, clip.w]
    eye.projectionMatrixInverse.copy(eye.projectionMatrix).invert()
    mesh.visible = false
    renderer.setRenderTarget(target)
    renderer.render(scene, eye)
    renderer.setRenderTarget(null)
    mesh.visible = true
  }
  return { add, update, all }
}
