import * as T from 'three'
import type { Walker } from './player'
import type { Garden } from './world'
import { asset } from './data'
const V = T.Vector3,
  Q = T.Quaternion,
  Z = new V(0, 0, 1),
  X = new V(1, 0, 0)
const rad = Math.PI / 180,
  sun = new V(0.4646, 0.75076, 0.47004).normalize()
const vm = `
varying vec3 point,N,al;
attribute vec3 color;
void main(){
 point=(modelMatrix*vec4(position,1.)).xyz;
 al=color;N=transpose(inverse(mat3(modelMatrix)))*normal;
 gl_Position=projectionMatrix*viewMatrix*vec4(point,1.);
}`
const fm = `
precision highp sampler2DShadow;
uniform highp sampler2DShadow sunlight;
uniform mat4 lightVP;
varying vec3 point,N,al;
void main(){
 vec3 n=normalize(N);
 vec3 q=(lightVP*vec4(point+n*.003,1.)).xyz*.5+.5;
 float k=texture(sunlight,q);
 float inside=1.-smoothstep(-1.,1.7,point.y);
 vec3 fill=mix(vec3(.143,.150,.171),vec3(.009,.009,.009),inside);
 float fibers=fract(sin(dot(floor(point.xz*560.),vec2(27.53,4.296)))*159.13);
 vec3 rgb=al*(.88+.19*fibers)*(fill*(.87+.32*n.z)+k*max(0.,dot(n,vec3(.4646,.75076,.47004)))*vec3(1.45,1.26,.99));
 gl_FragColor=vec4(rgb,(log2(max(.000004,dot(rgb,vec3(.224,.692,.084))))+18.)/24.);
}`
export class Actor {
  objects: T.Mesh[] = []
  body = new T.Scene()
  shadowCam = new T.OrthographicCamera(-1.55, 1.55, 1.55, -1.55, 0.5, 14)
  map: T.WebGLRenderTarget
  track: Float32Array
  shadowMaterial = new T.MeshBasicMaterial({ colorWrite: false, side: T.DoubleSide })
  enabled = true
  constructor(
    private garden: Garden,
    private w: Walker,
  ) {}
  async load() {
    const [raw, names] = await Promise.all([asset('rig'), asset('body')])
    const layout = JSON.parse(new TextDecoder().decode(names))
    const mat = new T.ShaderMaterial({
      side: T.DoubleSide,
      vertexShader: vm,
      fragmentShader: fm,
      uniforms: { sunlight: this.garden.lights.sunlight, lightVP: this.garden.lights.lightVP },
    })
    let pos = 0
    for (const [name, count, length] of layout) {
      const g = new T.BufferGeometry()
      const b = new T.InterleavedBuffer(new Float32Array(raw.buffer, pos, count * 9), 9)
      pos += count * 36
      for (const [i, k] of ['position', 'normal', 'color'].entries())
        g.setAttribute(k, new T.InterleavedBufferAttribute(b, 3, i * 3))
      g.setIndex(new T.BufferAttribute(new Uint32Array(raw.buffer, pos, length), 1))
      pos += length * 4
      const m = new T.Mesh(g, mat)
      m.name = name
      this.objects.push(m)
      this.body.add(m)
      if (this.objects.length <= 6) {
        const visible = m.clone()
        visible.matrixAutoUpdate = false
        visible.renderOrder = 2
        this.garden.scene.add(visible)
        m.userData.visible = visible
      }
    }
    this.track = new Float32Array(raw.buffer, pos)
    if (this.track.length !== 692 * layout.length * 10 || layout.length !== 15)
      throw Error('动作数据不完整')
    const d = new T.DepthTexture(512, 512, T.UnsignedIntType)
    d.compareFunction = T.LessEqualCompare
    d.magFilter = d.minFilter = T.LinearFilter
    this.map = new T.WebGLRenderTarget(512, 512, {
      format: T.RedFormat,
      depthTexture: d,
      minFilter: T.NearestFilter,
      magFilter: T.NearestFilter,
    })
    this.garden.lights.actorMap.value = d
    this.shadowCam.up.copy(Z)
    this.body.overrideMaterial = this.shadowMaterial
  }
  authored(frame: number) {
    const k = Math.min(690.9999, frame * 0.5)
    const f = Math.floor(k),
      mix = k - f,
      size = this.objects.length * 10
    this.objects.forEach((m, i) => {
      const a = size * f + i * 10,
        b = a + size
      m.position.fromArray(this.track, a).lerp(new V().fromArray(this.track, b), mix)
      m.quaternion
        .fromArray(this.track, a + 3)
        .normalize()
        .slerp(new Q().fromArray(this.track, b + 3).normalize(), mix)
      m.scale.fromArray(this.track, a + 7).lerp(new V().fromArray(this.track, b + 7), mix)
    })
  }
  solve() {
    const w = this.w,
      p = w.pose,
      feet = w.floor(p.x, p.y)
    const heading = p.yaw * rad,
      f = new V(Math.sin(heading), Math.cos(heading), 0),
      right = new V(f.y, -f.x, 0)
    const rot = new Q().setFromAxisAngle(Z, -heading)
    const hip = new V(p.x, p.y, p.z - 0.586).addScaledVector(f, -0.274)
    const kneeBend = T.MathUtils.clamp(1.56 - (p.z - feet), 0, 0.55)
    hip.z += 0.24 * kneeBend
    const camera = new V(p.x, p.y, p.z)
    const o = this.objects
    const pace = Math.min(1, w.gait)
    const wave = Math.cos(w.phase) * pace
    const velocity = new V(w.vx, w.vy, 0).normalize()
    const place = (i: number, v: T.Vector3, q: T.Quaternion) => {
      o[i].position.copy(v)
      o[i].quaternion.copy(q)
      o[i].scale.setScalar(1)
    }
    const bone = (i: number, a: T.Vector3, b: T.Vector3) => {
      const d = b.clone().sub(a)
      const len = d.length()
      d.normalize()
      const forward = new V().crossVectors(d, right).normalize()
      const horiz = new V().crossVectors(forward, d)
      const q = new Q().setFromRotationMatrix(new T.Matrix4().makeBasis(horiz, forward, d))
      place(i, a, q)
      o[i].scale.z = len
    }
    place(12, hip, rot.clone().multiply(new Q().setFromAxisAngle(Z, 0.06 * wave)))
    place(
      13,
      hip
        .clone()
        .addScaledVector(Z, 0.641 - 0.18 * kneeBend)
        .addScaledVector(f, 0.071),
      rot.clone().multiply(new Q().setFromAxisAngle(X, 0.23 * p.pitch * rad)),
    )
    place(14, camera, rot.clone().multiply(new Q().setFromAxisAngle(X, p.pitch * rad)))
    for (let j = 0; j < 2; j++) {
      const s = j * 2 - 1
      const phase = (w.phase / (2 * Math.PI) + (j === 0 ? 0.5 : 0)) % 1
      const t = T.MathUtils.clamp((phase - 0.51) / 0.49, 0, 1)
      const advance =
        pace * (phase <= 0.51 ? 0.37 - phase * 1.45 : -0.37 + 0.74 * t * t * (3 - 2 * t))
      const lift = Math.sin(t * Math.PI) * pace
      const stride = velocity.clone().multiplyScalar(advance)
      const side = T.MathUtils.clamp(stride.dot(right), -0.115, 0.115)
      const anklePoint = hip
        .clone()
        .addScaledVector(right, s * 0.107 + side * 0.55)
        .addScaledVector(f, stride.dot(f) + 0.064)
      // Plant a foot at the true height of the tread under it, not the smoothed eye level.
      if (w.clearance(anklePoint.x, anklePoint.y) < 0.084) anklePoint.lerp(camera, 0.49)
      const { x, y } = anklePoint
      let ground = w.floor(x, y)
      if (Math.abs(x) < 5.1 && y > 0.05 && y < 3.97)
        ground = y < 3.19 ? -0.007 : y < 3.547 ? -0.151 : y < 3.917 ? -0.291 : -0.428
      if (Math.abs(x) < 0.64 && y > 0.17 && y < 0.86) ground = 0.026
      if (Math.abs(x) < 1.05 && y > -0.64 && y < 0.14) ground = 0.052
      const tilt = lift * (0.27 * t - 0.285)
      anklePoint.z = ground + 0.009 + lift * 0.093
      const q = rot
        .clone()
        .multiply(new Q().setFromAxisAngle(Z, -s * 0.082))
        .multiply(new Q().setFromAxisAngle(X, tilt))
      place(j, anklePoint, q)
      const ankle = anklePoint.clone().addScaledVector(Z.clone().applyQuaternion(q), 0.114)
      const pelvis = hip.clone().addScaledVector(right, s * 0.101)
      const axis = new V().subVectors(pelvis, ankle)
      const normal = new V().crossVectors(axis, right).normalize()
      const knee = ankle
        .clone()
        .lerp(pelvis, 0.498)
        .addScaledVector(
          normal,
          Math.sqrt(Math.max(0.0007, (0.436 + 0.015 * pace) ** 2 - 0.25 * axis.lengthSq())),
        )
      bone(2 + j * 2, ankle, knee)
      bone(3 + j * 2, knee, pelvis)
      const shoulder = hip
        .clone()
        .addScaledVector(right, s * 0.195)
        .addScaledVector(Z, 0.435)
        .addScaledVector(f, 0.033)
      const elbow = shoulder
        .clone()
        .addScaledVector(right, s * 0.061)
        .addScaledVector(f, j ? 0.2 : 0.15 * wave - 0.02)
        .addScaledVector(Z, j ? -0.18 : -0.272)
      const wrist = j
        ? camera.clone().addScaledVector(f, -0.04).addScaledVector(Z, -0.025)
        : elbow
            .clone()
            .addScaledVector(f, 0.117 + 0.12 * wave)
            .addScaledVector(Z, -0.248)
      bone(6 + 2 * j, shoulder, elbow)
      bone(7 + 2 * j, elbow, wrist)
      place(
        10 + j,
        wrist,
        rot.clone().multiply(new Q().setFromAxisAngle(X, j ? 0.38 : -1.21 + 0.26 * wave)),
      )
    }
  }
  render() {
    const w = this.w,
      p = w.pose,
      g = this.garden
    g.lights.actorActive.value = this.enabled
    const animated = w.tour || (w.current !== -1 && !w.walking)
    if (animated) this.authored(w.frame)
    else this.solve()
    for (let i = 0; i < 6; i++) {
      const m = this.objects[i],
        visible = m.userData.visible
      m.updateMatrix()
      visible.visible = this.enabled && p.pitch < -33
      visible.matrix.copy(m.matrix)
      visible.matrixWorldNeedsUpdate = true
    }
    if (!this.enabled) return
    const center = new V(p.x, p.y, p.z - 0.65)
    const c = this.shadowCam
    c.position.copy(center).addScaledVector(sun, 7)
    c.lookAt(center)
    c.updateMatrixWorld()
    g.lights.actorVP.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse)
    g.renderer.setRenderTarget(this.map)
    g.renderer.render(this.body, c)
    g.renderer.setRenderTarget(null)
  }
}
