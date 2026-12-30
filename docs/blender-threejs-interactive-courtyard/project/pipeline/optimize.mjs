import fs from 'node:fs'
import { MeshoptSimplifier as S, MeshoptEncoder as E } from 'meshoptimizer'
await Promise.all([S.ready, E.ready])
const read = (s) => JSON.parse(fs.readFileSync('build/' + s + '.json', 'utf-8'))
const desc = read('raw'),
  data = fs.readFileSync('build/raw.bin')
const stats = new Map(),
  records = []
const target = fs.openSync('build/lod.bin', 'w')
let off = data.byteOffset,
  total = 0,
  verts = 0
const STRIDE = 11
function thin(v, ix, unit, stride, scale) {
  const count = unit * 3
  if (ix.length % count) throw Error('incomplete blade')
  const take = []
  for (let f = 0; f < ix.length; f += count * stride) {
    const ids = new Set(ix.subarray(f, f + count))
    for (let j = 0; j < 3; j++) {
      let m = 0
      for (let i of ids) m += v[i * STRIDE + j] / ids.size
      for (let i of ids) v[i * STRIDE + j] = m + (v[i * STRIDE + j] - m) * scale
    }
    for (let k = f; k < f + count; k++) take.push(ix[k])
  }
  return new Uint32Array(take)
}
for (let d of desc) {
  const { mat: m, group: g, i, n, instances } = d
  let v = new Float32Array(data.buffer, off, n * STRIDE)
  off += v.byteLength
  let ix = new Uint32Array(data.buffer, off, i)
  off += ix.byteLength
  if (m == 72) continue // ballistic drops are simulated in real time
  const count = i / 3
  const r = n / count
  if (m === 42 && d.name.startsWith('Paper bracts'))
    ix = thin(v, ix, 6, g === 18 ? 1 : 4, g === 18 ? 1 : 1.46)
  if (m === 42 && d.name.startsWith('Flowers')) ix = thin(v, ix, 3, 4, 1.48)
  if (m === 43 && d.name.startsWith('Cascading'))
    ix = thin(v, ix, 4, g === 18 ? 1 : 3, g === 18 ? 1 : 1.34)
  if (m === 177 && d.name.startsWith('Flowers')) ix = thin(v, ix, r === 2 ? 2 : 6, 5, 1.47)
  if (m === 177 && d.name.startsWith('Rosemary')) ix = thin(v, ix, 2, 4, 1.53)
  if (m === 67 && d.name.startsWith('Gravel')) ix = thin(v, ix, 6, 4, 1.45)
  let goal = count,
    error = 0.009,
    attr = true
  let limits = {
    101: 520,
    102: 1800,
    103: 550,
    104: 116,
    105: 1380,
    106: [11, 12].includes(g) ? 366 : 1024,
    107: 2500,
    108: 2400,
    109: 3100,
    110: 360,
    111: 540,
    113: 1800,
    114: 4300,
    115: 1450,
    116: 2250,
    118: 750,
    119: 4800,
    120: 3600,
    122: 1600,
    123: 104,
    124: 21100,
    135: 1600,
    136: 1040,
    137: 1300,
    138: 1500,
    142: 1480,
    143: 580,
  }
  if (limits[m]) {
    goal = limits[m]
    error = [104, 110, 118, 123, 101, 102].includes(m) ? 0.16 : 0.025
    attr = error < 0.1
  } else if ([10, 42, 43, 47, 48, 49, 50, 51, 52, 67, 79].includes(m)) {
  } else if (m === 177 && d.name.startsWith('Pelargonium')) {
    goal = count * 0.49
  } else if (m === 177) {
  } else if (m === 19) {
    goal = count * ([11, 12, 18].includes(g) ? 0.41 : 0.23)
    error = 0.008
    attr = false
  } else if (m === 18) {
    goal = count * (g === 10 ? 0.87 : 0.28)
  } else if (g === 13 || g === 14) {
    goal = count * 0.47
    error = 0.018
  } else if (g === 9 && m === 173) {
    goal = count * 0.17
    error = 0.002
  } else if (g === 9) {
    goal = count * 0.45
    error = 0.0018
  } else if ([1, 3, 5, 24, 7, 26, 21, 20].includes(g)) {
    goal = count * 0.61
    error = 0.00063
  } else if ([78, 180, 68, 168, 38, 170].includes(m)) {
    goal = count * 0.21
  } else if (count > 550) {
    goal = count * (count > 3000 ? 0.32 : 0.63)
    error = 0.003
  }
  // Preserve UVs at edges of props. The herbaceous scans are thinned more
  // aggressively, keeping original vertices so the textures remain in register.
  if (goal < count * 0.99 && ix.length > 60) {
    let target = Math.max(Math.round(goal), 12) * 3
    const flags = ['Permissive', 'Prune']
    if (attr) {
      let attributes = new Float32Array(n * 5)
      for (let k = 0; k < n; k++)
        for (let j = 0; j < 5; j++) attributes[5 * k + j] = v[11 * k + 3 + j]
      const weights = [0.0015, 0.0015, 0.0015, 0.011, 0.011]
      ;[ix] = S.simplifyWithAttributes(
        ix,
        v,
        STRIDE,
        attributes,
        5,
        weights,
        null,
        target,
        error,
        flags,
      )
    } else {
      ;[ix] = S.simplify(ix, v, STRIDE, target, error, flags)
      if (ix.length > target * 1.7 && error > 0.05) {
        const [sl] = S.simplifySloppy(ix, v, STRIDE, null, target, 0.13)
        if (sl.length > target * 0.62 && sl.length < ix.length) ix = sl
      }
    }
  }
  if (!ix.length) continue
  const [remap, num] = E.reorderMesh(ix, true, false)
  const vo = new Float32Array(num * STRIDE)
  for (let k = 0; k < remap.length; k++)
    if (remap[k] < num) vo.set(v.subarray(k * STRIDE, (k + 1) * STRIDE), remap[k] * STRIDE)
  const tc = (ix.length / 3) * instances.length
  stats.set(m, (stats.get(m) || 0) + tc)
  total += tc
  verts += num * instances.length
  records.push({ ...d, n: num, i: ix.length })
  fs.writeSync(target, vo)
  fs.writeSync(target, ix)
}
fs.closeSync(target)
fs.writeFileSync('build/lod.json', JSON.stringify(records))
console.log('Simplified world:', total, 'triangles,', verts, 'vertices. Major contributors:')
console.log(
  [...stats]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 33)
    .map(([k, v]) => k + '=' + v)
    .join(' '),
)
