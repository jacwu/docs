import type { CameraPose } from './world'

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v))
const damp = (v: number, u: number, k: number, t: number) => v + (u - v) * (1 - Math.exp(-k * t))
const R = 0.208,
  W = 1280,
  H = 1536,
  M = 64
const rad = Math.PI / 180
export const stops = [
  { name: '别墅前庭', frame: 958, ev: 1.82 },
  { name: '拱廊台阶', frame: 334, ev: 1.5 },
  { name: '石砌喷泉', frame: 449, ev: 1.82 },
  { name: '柠檬树下', frame: 621, ev: 1.5 },
  { name: '湖畔矮墙', frame: 813, ev: 1.41 },
  { name: '餐桌画本', frame: 1, ev: 5.4 },
  { name: '窗边厨房', frame: 1359, ev: 4.85 },
]
export const movement = new Set([
  'KeyW',
  'KeyA',
  'KeyS',
  'KeyD',
  'ArrowLeft',
  'ArrowRight',
  'ArrowUp',
  'ArrowDown',
  'ShiftLeft',
  'ShiftRight',
  'KeyC',
])
function field(bytes: Uint8Array, x: number, y: number) {
  const a = (x + 10) * M,
    b = (y + 8) * M
  if (a < 0 || b < 0 || a >= W - 1 || b >= H - 1) return 0
  const i = a | 0,
    j = b | 0,
    k = i + j * W,
    u = a - i,
    v = b - j
  return (
    (1 - v) * (bytes[k] * (1 - u) + bytes[k + 1] * u) +
    v * (bytes[k + W] * (1 - u) + bytes[k + W + 1] * u)
  )
}
export class Walker {
  keys = new Set<string>()
  tour = false
  hold = false
  seconds = 0
  current = 0
  vx = 0
  vy = 0
  stickX = 0
  stickY = 0
  eye = 1.56
  frame = 0
  gait = 0
  phase = 0
  weight = 0
  walking = true
  stable = matchMedia('(prefers-reduced-motion:reduce)').matches
  sensitivity = 1
  pose: CameraPose
  private floorZ = 0
  constructor(
    public route: number[][],
    public clear: Uint8Array,
    public elev: Uint8Array,
  ) {
    if (clear.length !== W * H || elev.length !== W * H || route.length !== 1380)
      throw Error('行走数据不完整')
    this.place(0)
  }
  travel(frame: number) {
    const pos = clamp(frame - 1, 0, this.route.length - 1)
    this.frame = pos
    const i = Math.floor(pos),
      mix = pos - i
    const a = this.route[i],
      b = this.route[Math.min(i + 1, this.route.length - 1)]
    const [x, y, z, yaw, pitch, roll, _, ev] = a.map((v, j) => v + (b[j] - v) * mix)
    this.pose = { x, y, z, yaw, pitch, roll, ev }
    this.floorZ = this.floor(x, y)
    this.eye = z - this.floorZ
  }
  place(n: number) {
    this.stop()
    this.tour = false
    this.hold = false
    this.current = n
    this.walking = false
    const p = stops[n]
    this.travel(p.frame)
    this.pose.ev = p.ev
  }
  play() {
    this.stop()
    this.current = -1
    this.tour = true
    this.hold = false
    this.seconds = 0
    this.travel(1)
  }
  take() {
    this.tour = false
    this.hold = false
    this.current = -1
    this.walking = true
    this.pose.ev = undefined
  }
  stop() {
    this.vx = this.vy = this.stickX = this.stickY = this.weight = 0
    this.keys.clear()
  }
  turn(dx: number, dy: number) {
    if (dx === 0 && dy === 0) return
    this.take()
    this.pose.yaw += dx
    this.pose.pitch = clamp(this.pose.pitch + dy, -85, 85)
  }
  floor(x: number, y: number) {
    return field(this.elev, x, y) / 500 - 0.5
  }
  clearance(x: number, y: number) {
    return field(this.clear, x, y) / 256
  }
  // Each step is shorter than the clearance grid. Resolve the attempted motion
  // against the distance normal, preserving tangential velocity around corners.
  step(dx: number, dy: number) {
    const p = this.pose
    let x = p.x + dx,
      y = p.y + dy
    let d = this.clearance(x, y)
    if (d < R) {
      const e = 0.024
      let a = this.clearance(x + e, y) - this.clearance(x - e, y)
      let b = this.clearance(x, y + e) - this.clearance(x, y - e)
      const len = Math.hypot(a, b)
      if (len < 0.00001) return 0
      a /= len
      b /= len
      const along = Math.min(dx * a + dy * b, 0)
      x = p.x + dx - along * a
      y = p.y + dy - along * b
      const bias = clamp(R + 0.0005 - this.clearance(x, y), 0, 0.004)
      x += a * bias
      y += b * bias
      if (this.clearance(x, y) < R - 0.001) {
        if (this.clearance(p.x + dx, p.y) >= R) {
          x = p.x + dx
          y = p.y
        } else if (this.clearance(p.x, p.y + dy) >= R) {
          x = p.x
          y = p.y + dy
        } else return 0
      }
    }
    if (Math.abs(this.floor(x, y) - this.floor(p.x, p.y)) > 0.2) return 0
    const delta = Math.hypot(x - p.x, y - p.y)
    p.x = x
    p.y = y
    return delta
  }
  tick(dt: number) {
    if (this.tour) {
      if (this.hold) return
      this.seconds += dt
      this.travel(1 + this.seconds * 30)
      if (this.seconds >= 46) {
        this.seconds = 46
        this.tour = false
        this.walking = false
      }
      return
    }
    const k = (code: string) => (this.keys.has(code) ? 1 : 0)
    const lr = k('ArrowRight') - k('ArrowLeft'),
      ud = k('ArrowUp') - k('ArrowDown')
    this.turn(81 * lr * dt, 62 * ud * dt)
    if (!this.walking) return
    const p = this.pose
    const f = k('KeyW') - k('KeyS') + this.stickY,
      r = k('KeyD') - k('KeyA') + this.stickX
    const crouch = k('KeyC')
    const speed =
      (crouch ? 0.86 : k('ShiftLeft') || k('ShiftRight') ? 2.82 : 1.52) /
      Math.max(1, Math.hypot(f, r))
    const s = Math.sin(p.yaw * rad),
      c = Math.cos(p.yaw * rad)
    this.vx = damp(this.vx, (f * s + r * c) * speed, 17, dt)
    this.vy = damp(this.vy, (f * c - r * s) * speed, 17, dt)
    let length = 0
    if (Math.hypot(this.vx, this.vy) > 0.0007) {
      const sub = Math.max(1, Math.ceil((dt * Math.hypot(this.vx, this.vy)) / 0.01))
      for (let j = 0; j < sub; j++) length += this.step((this.vx * dt) / sub, (this.vy * dt) / sub)
    }
    const amount = clamp(length / Math.max(0.0001, dt) / 1.55, 0, 1.3)
    this.gait = damp(this.gait, amount, 13, dt)
    this.weight = damp(this.weight, this.stable ? 0 : amount, 15, dt)
    this.phase += (length * Math.PI) / 0.74
    this.floorZ = damp(this.floorZ, this.floor(p.x, p.y), 30, dt)
    this.eye = damp(this.eye, crouch ? 1.05 : 1.56, 8, dt)
    p.roll = damp(p.roll, 0.17 * Math.sin(this.phase) * this.weight, 9, dt)
    p.z = this.floorZ + this.eye - 0.012 * Math.cos(2 * this.phase) * this.weight
  }
  get area() {
    const { x, y } = this.pose
    if (y < -0.12) return x > 1.7 ? '厨房' : y < -2 ? '餐厅' : '门厅'
    if (y < 3.15 && Math.abs(x) < 5.4) return '拱廊'
    if (x < -5.02) return '花架下'
    if (y > 12.08) return '湖畔'
    if (Math.hypot(x - 1.83, y - 11.39) < 3.47) return '柠檬树下'
    if (Math.hypot(x + 2.65, y - 7.22) < 2.82) return '喷泉旁'
    return '庭院'
  }
}
