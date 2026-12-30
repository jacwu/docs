// Read the same resource streams as src/data.ts, without starting a browser.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const dir = path.resolve(__dirname, '..', 'public', 'assets')
const read = (name) => fs.readFileSync(path.join(dir, name))
const size = (name) => fs.statSync(path.join(dir, name)).size

// A GLB starts with a 12-byte header, then the length and type of its JSON chunk.
// The glTF accessors give the decoded element counts even with mesh compression.
const file = read('Limonaia.glb')
assert.equal(file.toString('ascii', 0, 4), 'glTF')
assert.equal(file.readUInt32LE(4), 2)
assert.equal(file.readUInt32LE(8), file.length)
assert.equal(file.toString('ascii', 16, 20), 'JSON')
const doc = JSON.parse(file.toString('utf8', 20, 20 + file.readUInt32LE(12)))
let triangles = 0
for (const mesh of doc.meshes) {
  for (const p of mesh.primitives) {
    assert.equal(p.mode ?? 4, 4)
    const count = doc.accessors[p.indices].count
    assert.equal(count % 3, 0)
    triangles += count / 3
    for (const key of ['POSITION', 'NORMAL', 'TEXCOORD_0', 'TEXCOORD_1', '_GI', '_PROPERTIES']) {
      assert.ok(doc.accessors[p.attributes[key]], mesh.name + ' lacks ' + key)
    }
  }
}
console.log(
  'GLB bytes',
  file.length,
  'meshes',
  doc.meshes.length,
  'images',
  doc.images.length,
  'triangles',
  triangles,
)

// These dimensions and byte layouts are specific to this project's Walker and Actor.
const route = JSON.parse(read('camera.json'))
assert.equal(route.length, 46 * 30)
assert.ok(route.every((pose) => pose.length === 8 && pose.every(Number.isFinite)))
const parts = JSON.parse(read('rig.json'))
assert.equal(parts.length, 15)
const geometry = parts.reduce((n, [, vertices, indices]) => n + vertices * 36 + indices * 4, 0)
const poses = (size('rig.bin') - geometry) / (parts.length * 10 * 4)
assert.equal(poses, 692)
console.log('Camera samples', route.length, 'actor parts', parts.length, 'actor poses', poses)
for (const name of ['clearance.u8', 'height.u8']) assert.equal(size(name), 1280 * 1536)
console.log('Navigation grids', 1280, 'x', 1536, 'bytes per grid', 1280 * 1536)
for (const name of [
  'atlas.jpg',
  'sky.jpg',
  ...Array.from({ length: 7 }, (_, i) => 'view' + (i + 1) + '.jpg'),
]) {
  const jpeg = read(name)
  assert.ok(jpeg.readUInt16BE(0) === 0xffd8 && jpeg.readUInt16BE(jpeg.length - 2) === 0xffd9, name)
}
console.log('Scene assets OK')
