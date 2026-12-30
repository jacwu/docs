// Headless replay of the actual walker. Check the whole route and arbitrary
// takeovers, including diagonal movement, sprint, crouch and slow frames.
const fs = require('node:fs'),
  assert = require('node:assert/strict')
const esbuild = require('esbuild')
fs.mkdirSync('build', { recursive: true })
esbuild.buildSync({
  entryPoints: ['src/player.ts'],
  outfile: 'build/check-player.cjs',
  bundle: true,
  platform: 'node',
})
global.matchMedia = () => ({ matches: false })
const { Walker, stops } = require('../build/check-player.cjs')
const table = require('../public/assets/camera.json')
const file = (suffix) => fs.readFileSync((process.env.GRID || 'public/assets/') + suffix + '.u8')
const w = new Walker(table, file('clearance'), file('height'))
let seed = 354627
function rng() {
  seed = (1664525 * seed + 1013904223) >>> 0
  return seed / 4294967296
}
let closest = 1,
  frame = 1
for (let k = 0; k < 1379 * 10 + 1; k++) {
  const f = k / 10 + 1
  w.travel(f)
  const q = w.clearance(w.pose.x, w.pose.y)
  if (q < closest) {
    closest = q
    frame = f
  }
  assert(q >= 0.207, 'Invalid takeover at ' + f)
}
console.log('Minimum clearance along route', closest, 'at frame', frame)
let tests = 0,
  distance = 0,
  buffer = 1,
  furthest = 0
for (let i = 0; i < 400; i++) {
  if (i % 2 === 0) {
    w.play()
    w.travel(1 + rng() * 1379)
  } else w.place(i % stops.length)
  w.take()
  for (let k = 0; k < 8; k++) {
    w.turn(rng() * 270 - 135, rng() * 45 - 22.5)
    w.keys.clear()
    w.keys.add(rng() > 0.17 ? 'KeyW' : 'KeyS')
    if (rng() < 0.68) w.keys.add(rng() < 0.5 ? 'KeyA' : 'KeyD')
    if (rng() < 0.52) w.keys.add('ShiftLeft')
    if (rng() < 0.1) w.keys.add('KeyC')
    if (rng() < 0.26) w.keys.add(rng() < 0.5 ? 'ArrowLeft' : 'ArrowRight')
    for (let t = 0; t < 50; t++) {
      const { x, y } = w.pose
      const dt = 1 / (12 + rng() * 80)
      w.tick(dt)
      const q = w.clearance(w.pose.x, w.pose.y)
      assert(q >= 0.207, 'Walked outside geometry ' + q)
      assert(Number.isFinite(w.pose.z) && w.pose.z > 0.43 && w.pose.z < 2.14)
      const step = Math.hypot(x - w.pose.x, y - w.pose.y)
      assert(step < 0.275)
      buffer = Math.min(buffer, q)
      furthest = Math.max(furthest, step)
      distance += step
      tests++
    }
  }
}
console.log(
  'Simulated frames',
  tests,
  'travel in metres',
  distance.toFixed(2),
  'minimum clearance',
  buffer.toFixed(4),
  'max step',
  furthest.toFixed(4),
)
