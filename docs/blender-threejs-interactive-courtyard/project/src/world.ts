import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'meshoptimizer/decoder'
import * as shader from './shaders'
import * as grade from './grade'
import { fountain } from './water'

const V = T.Vector3,
  M = T.Matrix4,
  UT = T.MathUtils
const z = new V(0, 0, 1),
  x = new V(1, 0, 0)
const sun = new V(0.4646, 0.75076, 0.47004).normalize()
const season = new V(0, 3.8, 1.38)
const kinds = ['stone', 'foliage', 'water', 'jet', 'window', 'glass', 'veil', 'wet']
const u = (value: any) => ({ value })
const clamp = UT.clamp
export type CameraPose = {
  x: number
  y: number
  z: number
  yaw: number
  pitch: number
  roll: number
  ev?: number
}
export const deg = UT.DEG2RAD
function imageTexture(buffer: Uint8Array<ArrayBuffer>) {
  const url = URL.createObjectURL(new Blob([buffer], { type: 'image/jpeg' }))
  return new T.TextureLoader().loadAsync(url).finally(() => URL.revokeObjectURL(url))
}
export class Garden {
  scene = new T.Scene()
  camera = new T.PerspectiveCamera(50, 1, 0.027, 135)
  renderer: T.WebGLRenderer
  post = new T.Scene()
  screenCam = new T.OrthographicCamera(-1, 1, 1, -1, 0.1, 2)
  target: T.WebGLRenderTarget
  shadow: T.WebGLRenderTarget
  lights: any
  after: any
  state = { scale: 1, quality: 2, calls: 0, triangles: 0, stops: 0, time: 0, ev: 1.82 }
  sprayScale = u(1080)
  root?: T.Group
  hdr: boolean
  isSmall: boolean
  shadowValid = false
  objects: T.Mesh[] = []
  private volume = new T.Frustum()
  private viewProjection = new M()
  lastPose: CameraPose
  constructor(canvas: HTMLCanvasElement) {
    this.isSmall = matchMedia('(pointer:coarse)').matches
    this.renderer = new T.WebGLRenderer({
      canvas,
      powerPreference: 'high-performance',
      antialias: false,
      alpha: false,
      stencil: false,
      preserveDrawingBuffer: false,
    })
    this.renderer.autoClear = true
    this.renderer.info.autoReset = false
    this.camera.up.copy(z)
    this.hdr = this.renderer.extensions.has('EXT_color_buffer_float')
    this.state.quality = this.isSmall ? 0 : 2
    this.lights = {
      caster: u(null),
      actorActive: u(false),
      actorMap: u(null),
      actorVP: u(new M()),
      room: u(null),
      counter: u(null),
      court: u(null),
      gardenView: u(null),
      probes: u(false),
      env: u(null),
      giTex: u(null),
      time: u(0),
      sunlight: u(null),
      kitchenMap: u(null),
      kitchenVP: u(new M()),
      lightVP: u(new M()),
      oneTexel: u(new T.Vector2()),
      sharpness: u(1),
    }
    this.after = {
      field: u(null),
      zbuf: u(null),
      clip: u(new T.Vector2(0.027, 135)),
      invSize: u(new T.Vector2()),
      lens: u(1),
      occlusion: u(1),
      curve: u(grade.transfer()),
      exposure: u(1),
      wi: u(0),
      aspect: u(1),
      glare: u(0),
      scale: u(0),
      time: this.lights.time,
      source: u(new T.Vector2()),
    }
    const quad = new T.Mesh(
      new T.PlaneGeometry(2, 2),
      new T.ShaderMaterial({
        uniforms: this.after,
        vertexShader: grade.vertex,
        fragmentShader: grade.fragment,
        depthWrite: false,
        depthTest: false,
      }),
    )
    quad.frustumCulled = false
    this.post.add(quad)
    this.resize()
  }
  async load(
    data: (key: string) => Promise<Uint8Array<ArrayBuffer>>,
    progress: (n: number) => void,
  ) {
    const [asset, sky, light] = await Promise.all([
      data('world').then((bytes) => {
        progress(43)
        return new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(bytes.buffer, '')
      }),
      data('sky').then(imageTexture),
      data('light').then(imageTexture),
    ])
    progress(68)
    sky.wrapS = T.RepeatWrapping
    this.lights.env.value = sky
    light.flipY = false
    light.generateMipmaps = false
    light.minFilter = light.magFilter = T.LinearFilter
    light.needsUpdate = true
    this.lights.giTex.value = light
    const group = asset.scene
    group.rotation.x = Math.PI / 2
    this.root = group
    this.scene.add(group)
    const white = new T.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1)
    white.needsUpdate = true
    group.traverse((o: any) => {
      if (!o.isMesh) return
      const prev = o.material
      const a = prev.userData
      const kind = kinds.indexOf(a.style)
      const mat = prev.map || white
      const nt = prev.normalMap || white
      if (prev.map) mat.anisotropy = this.isSmall ? 2 : 6
      if (prev.normalMap) nt.anisotropy = this.isSmall ? 2 : 4
      const blend = [3, 4, 5, 6, 7].includes(kind)
      const m = new T.ShaderMaterial({
        uniforms: {
          ...this.lights,
          kind: u(kind),
          base: u(new V().fromArray(a.base)),
          albedo: u(mat),
          normalTex: u(nt),
          hasMap: u(!!prev.map),
          hasNormal: u(!!prev.normalMap),
          plaster: u(a.ids.includes(3)),
        },
        side: T.DoubleSide,
        transparent: blend,
        depthWrite: !blend,
        vertexShader: shader.sceneVertex,
        fragmentShader: shader.sceneFragment,
      })
      if (blend) {
        m.blending = T.CustomBlending
        m.blendSrc = T.SrcAlphaFactor
        m.blendDst = T.OneMinusSrcAlphaFactor
        m.blendSrcAlpha = T.ZeroFactor
        m.blendDstAlpha = T.OneFactor
      }
      m.forceSinglePass = true
      o.userData = { ...a, kind }
      o.material = m
      o.renderOrder = kind === 0 ? 0 : kind === 1 ? 1 : kind === 3 ? 3 : 2
      o.geometry.computeBoundingSphere()
      this.objects.push(o)
      prev.dispose()
    })
    group.updateMatrixWorld(true)
    group.traverse((o) => {
      o.matrixAutoUpdate = false
      o.matrixWorldAutoUpdate = false
    })
    for (const o of this.objects) {
      o.geometry.computeBoundingBox()
      o.userData.extent = o.geometry
        .boundingBox!.clone()
        .applyMatrix4(o.matrixWorld)
        .expandByScalar(0.05)
    }
    this.updateShadow()
    const dome = new T.Mesh(
      new T.SphereGeometry(1, 32, 16),
      new T.ShaderMaterial({
        uniforms: this.lights,
        side: T.BackSide,
        depthWrite: false,
        vertexShader: shader.skyVertex,
        fragmentShader: shader.skyFragment,
      }),
    )
    dome.frustumCulled = false
    dome.renderOrder = 999
    dome.name = 'sky'
    this.scene.add(dome)
    progress(85)
    await this.renderer.compileAsync(this.scene, this.camera)
    this.captureEnvironment()
    this.scene.add(fountain(this.lights.time, this.sprayScale))
    progress(92)
  }
  captureEnvironment() {
    // Capture the actual room openings, cabinets and shaded façade once. A
    // reflected view stays world-locked as the player moves around the basin.
    if (this.isSmall || !this.hdr) return
    const captures: any = {}
    for (const o of this.objects) o.visible = o.userData.kind <= 1 || o.userData.kind === 6
    for (const [name, center] of Object.entries({
      room: [-0.46, -3.89, 1.21],
      counter: [3.97, -4.41, 1.47],
      court: [-2.65, 7.22, 1.64],
      gardenView: [0.05, 0.6, 2.1],
    })) {
      const target = new T.WebGLCubeRenderTarget(192, {
        type: T.HalfFloatType,
        generateMipmaps: true,
        minFilter: T.LinearMipmapLinearFilter,
      })
      const probe = new T.CubeCamera(0.08, 90, target)
      probe.position.fromArray(center)
      probe.update(this.renderer, this.scene)
      captures[name] = target.texture
    }
    for (const key in captures) this.lights[key].value = captures[key]
    for (const o of this.objects) o.visible = true
    this.lights.probes.value = true
  }
  updateShadow() {
    const r = this.renderer
    const size = Math.min(
      this.isSmall ? 3072 : this.state.quality === 0 ? 3072 : 6144,
      r.capabilities.maxTextureSize,
    )
    if (this.shadowValid && this.shadow.width === size) return
    this.shadow?.dispose()
    const shCam = new T.OrthographicCamera(-16.0, 16.0, 11.5, -11.5, 0.25, 74)
    shCam.position.copy(season).addScaledVector(sun, 38)
    shCam.up.copy(z)
    shCam.lookAt(season)
    shCam.updateMatrixWorld(true)
    const depth = new T.DepthTexture(size, size, T.UnsignedIntType)
    depth.compareFunction = T.LessEqualCompare
    depth.magFilter = depth.minFilter = T.LinearFilter
    this.shadow = new T.WebGLRenderTarget(size, size, {
      depthTexture: depth,
      format: T.RedFormat,
      minFilter: T.NearestFilter,
      magFilter: T.NearestFilter,
    })
    this.shadow.texture.generateMipmaps = false
    this.lights.oneTexel.value.set(1 / size, 1 / size)
    this.lights.lightVP.value.multiplyMatrices(shCam.projectionMatrix, shCam.matrixWorldInverse)
    this.lights.sunlight.value = depth
    if (!this.lights.actorMap.value) this.lights.actorMap.value = depth
    const depthMat = new T.ShaderMaterial({
      side: T.DoubleSide,
      vertexShader: 'void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: 'void main(){gl_FragColor=vec4(gl_FragCoord.z,0.,0.,1.);}',
    })
    this.lights.caster.value = this.shadow.texture
    this.scene.overrideMaterial = depthMat
    const dynamic = this.scene.children.filter((o) => o !== this.root && o.visible)
    for (const o of dynamic) o.visible = false
    for (const o of this.objects) o.visible = o.userData.kind <= 1
    r.setRenderTarget(this.shadow)
    r.render(this.scene, shCam)
    r.setRenderTarget(null)
    for (const o of this.objects) o.visible = true
    if (!this.lights.kitchenMap.value) {
      const east = new T.PerspectiveCamera(56, 1, 1.5, 16)
      east.position.set(9.451, -0.99, 4.59)
      east.up.copy(z)
      east.lookAt(3.569, -5.575, 0.61)
      east.updateMatrixWorld()
      const d = new T.DepthTexture(2048, 2048, T.UnsignedIntType)
      d.compareFunction = T.LessEqualCompare
      d.magFilter = d.minFilter = T.LinearFilter
      const target = new T.WebGLRenderTarget(2048, 2048, {
        depthTexture: d,
        format: T.RedFormat,
        minFilter: T.NearestFilter,
        magFilter: T.NearestFilter,
      })
      this.lights.kitchenVP.value.multiplyMatrices(east.projectionMatrix, east.matrixWorldInverse)
      this.lights.kitchenMap.value = d
      for (const o of this.objects) o.visible = o.userData.kind <= 1
      r.setRenderTarget(target)
      r.render(this.scene, east)
      r.setRenderTarget(null)
      for (const o of this.objects) o.visible = true
    }
    for (const o of dynamic) o.visible = true
    this.scene.overrideMaterial = null
    depthMat.dispose()
    this.shadowValid = true
  }
  resize() {
    const w = window.innerWidth,
      h = window.innerHeight
    const q = this.state.quality
    const ratio = Math.min(
      devicePixelRatio,
      2.0,
      Math.sqrt([1100000, 1760000, 2460000, 5400000][q] / (w * h)),
    )
    const W = Math.max(2, Math.round(w * ratio)),
      H = Math.max(2, Math.round(h * ratio))
    this.renderer.setSize(W, H, false)
    this.camera.aspect = w / h
    this.camera.fov = UT.radToDeg(
      2 * Math.atan(18 / 21.8 / Math.max(1.03, Math.min(16 / 9, w / h))),
    )
    this.camera.updateProjectionMatrix()
    this.state.scale = ratio
    this.target?.dispose()
    this.target = new T.WebGLRenderTarget(W, H, {
      type: this.hdr ? T.HalfFloatType : T.UnsignedByteType,
      depthTexture: new T.DepthTexture(W, H, T.UnsignedIntType),
      depthBuffer: true,
      samples: q === 0 ? 0 : q === 1 ? 2 : 4,
      generateMipmaps: true,
      minFilter: T.LinearMipMapLinearFilter,
      magFilter: T.LinearFilter,
    })
    this.target.texture.generateMipmaps = true
    this.after.field.value = this.target.texture
    this.after.zbuf.value = this.target.depthTexture
    this.after.invSize.value.set(1 / W, 1 / H)
    this.after.lens.value = Math.tan(0.5 * this.camera.fov * deg)
    this.after.occlusion.value = q >= 2 ? 0.92 : q === 1 ? 0.72 : 0
    this.after.aspect.value = w / h
    this.sprayScale.value = H * this.camera.projectionMatrix.elements[5]
    this.after.scale.value = Math.log2(W / 1920)
    this.lights.sharpness.value = q > 0 ? 1 : 0
    if (this.root) this.updateShadow()
  }
  setCamera(p: CameraPose) {
    const c = this.camera
    this.lastPose = p
    c.position.set(p.x, p.y, p.z)
    c.quaternion
      .setFromAxisAngle(z, -p.yaw * deg)
      .multiply(new T.Quaternion().setFromAxisAngle(x, (90 + p.pitch) * deg))
      .multiply(new T.Quaternion().setFromAxisAngle(z, p.roll * deg))
    c.updateMatrixWorld(true)
  }
  autoExposure(p: CameraPose) {
    const inside = 1 - UT.smoothstep(p.y, -1.65, 1.52)
    const facingOpen = Math.cos(p.yaw * deg)
    const porch = (1 - UT.smoothstep(p.y, 1, 4)) * (1 - UT.smoothstep(Math.abs(p.x), 4.7, 5.6))
    const light = UT.smoothstep(facingOpen, -0.6, 0.86)
    const underTree = 1 - UT.smoothstep(Math.hypot(p.x - 1.8, p.y - 11.4), 0.7, 3.3)
    return (
      1.79 -
      0.59 * light +
      0.26 * underTree +
      0.08 * porch +
      inside * (3.45 - 0.83 * light) +
      porch * 0.32
    )
  }
  draw(p: CameraPose, dt: number, force = false) {
    this.setCamera(p)
    this.viewProjection.multiplyMatrices(
      this.camera.projectionMatrix,
      this.camera.matrixWorldInverse,
    )
    this.volume.setFromProjectionMatrix(this.viewProjection)
    for (const o of this.objects) o.visible = this.volume.intersectsBox(o.userData.extent)
    this.state.time += dt
    this.lights.time.value = this.state.time
    const r = this.renderer,
      c = this.camera
    const desired = p.ev ?? this.autoExposure(p)
    this.state.ev = force
      ? desired
      : UT.damp(this.state.ev, desired, desired < this.state.ev ? 4.8 : 2.3, dt)
    this.after.exposure.value = Math.pow(2, this.state.ev + this.state.stops)
    this.after.wi.value = 1 - UT.smoothstep(p.y, -1.82, 0.71)
    const l = sun.clone().multiplyScalar(30).add(c.position).project(c)
    this.after.source.value.set(l.x * 0.5 + 0.5, l.y * 0.5 + 0.5)
    this.after.glare.value =
      l.z < 1 && Math.abs(l.x) < 1.06 && Math.abs(l.y) < 1.1 && p.y > 0 ? 0.82 : 0
    r.info.reset()
    r.setRenderTarget(this.target)
    r.render(this.scene, c)
    this.state.calls = r.info.render.calls
    this.state.triangles = r.info.render.triangles
    r.setRenderTarget(null)
    r.render(this.post, this.screenCam)
  }
}
