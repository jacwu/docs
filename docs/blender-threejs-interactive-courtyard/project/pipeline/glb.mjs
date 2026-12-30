// The GLB remains usable in glTF viewers with EXT_meshopt_compression.
// The real-time lighting material adds _PROPERTIES and _GI streams.
import fs from 'node:fs'
import { MeshoptEncoder as encoder } from 'meshoptimizer/encoder'
await encoder.ready
const desc = JSON.parse(fs.readFileSync('build/pack.json'))
const data = fs.readFileSync('build/pack.bin')
const ext = 'EXT_meshopt_compression'
const gltf = {
  asset: { version: '2.0', generator: 'Limonaia daylight exporter' },
  extensionsUsed: [ext, 'KHR_mesh_quantization'],
  extensionsRequired: [ext, 'KHR_mesh_quantization'],
  buffers: [{ byteLength: 0 }, { byteLength: 0, extensions: { [ext]: { fallback: true } } }],
  bufferViews: [],
  accessors: [],
  materials: [],
  textures: [],
  images: [],
  meshes: [],
  nodes: [],
  scenes: [{ name: 'Limonaia', nodes: [] }],
  scene: 0,
}
const blob = []
let source = 0
function insert(bytes) {
  const at = gltf.buffers[0].byteLength,
    padding = (4 - (bytes.length % 4)) % 4
  gltf.buffers[0].byteLength += bytes.length + padding
  blob.push(bytes, Buffer.alloc(padding))
  return at
}
function compress(bytes, count, stride, isIndex = false) {
  const mode = isIndex ? 'TRIANGLES' : 'ATTRIBUTES'
  const c = encoder.encodeGltfBuffer(bytes, count, stride, mode)
  const inner = {
    buffer: 0,
    byteOffset: insert(c),
    byteLength: c.length,
    byteStride: stride,
    count,
    mode,
  }
  const view = {
    buffer: 1,
    byteOffset: gltf.buffers[1].byteLength,
    byteLength: bytes.length,
    target: isIndex ? 34963 : 34962,
    extensions: { [ext]: inner },
  }
  gltf.buffers[1].byteLength += Math.ceil(bytes.length / 4) * 4
  if (!isIndex) view.byteStride = stride
  return gltf.bufferViews.push(view) - 1
}
const listed = new Map()
function texture(name) {
  if (!name) return undefined
  if (!listed.has(name)) {
    let bytes = fs.readFileSync('build/images/' + name)
    let bufferView =
      gltf.bufferViews.push({ buffer: 0, byteOffset: insert(bytes), byteLength: bytes.length }) - 1
    let source = gltf.images.push({ bufferView, mimeType: 'image/jpeg', name }) - 1
    listed.set(name, gltf.textures.push({ source }) - 1)
  }
  return { index: listed.get(name) }
}
for (let d of desc) {
  const count = d.n,
    name = d.zone + '-' + d.style + '-' + gltf.nodes.length
  const raw = data.subarray(source, source + 40 * count)
  const geo = new Uint8Array(count * 20),
    normals = new Uint8Array(count * 4),
    tint = new Uint8Array(count * 12),
    uv2 = new Uint8Array(count * 4)
  for (let i = 0; i < count; i++) {
    for (let j = 0; j < 12; j++) {
      geo[i * 20 + j] = raw[40 * i + j]
      tint[i * 12 + j] = raw[40 * i + 24 + j]
    }
    for (let j = 0; j < 8; j++) geo[20 * i + 12 + j] = raw[40 * i + 16 + j]
    for (let j = 0; j < 4; j++) {
      normals[4 * i + j] = raw[40 * i + 12 + j]
      uv2[4 * i + j] = raw[40 * i + 36 + j]
    }
  }
  source += 40 * count
  let ix = new Uint32Array(data.buffer, data.byteOffset + source, d.i)
  source += 4 * d.i
  let ibytes =
    count <= 65535
      ? new Uint8Array(new Uint16Array(ix).buffer)
      : new Uint8Array(ix.buffer, ix.byteOffset, ix.byteLength)
  const GV = compress(geo, count, 20),
    NV = compress(normals, count, 4),
    TV = compress(tint, count, 12),
    LV = compress(uv2, count, 4)
  const IV = compress(ibytes, d.i, count <= 65535 ? 2 : 4, true)
  const accessor = (bufferView, byteOffset, componentType, type, normalized = false, props = {}) =>
    gltf.accessors.push({
      bufferView,
      byteOffset,
      componentType,
      type,
      count,
      normalized,
      ...props,
    }) - 1
  const attributes = {
    POSITION: accessor(GV, 0, 5126, 'VEC3', false, { min: d.min, max: d.max }),
    NORMAL: accessor(NV, 0, 5120, 'VEC3', true),
    TEXCOORD_0: accessor(GV, 12, 5126, 'VEC2'),
    TEXCOORD_1: accessor(LV, 0, 5123, 'VEC2', true),
    COLOR_0: accessor(TV, 0, 5121, 'VEC3', true),
    _PROPERTIES: accessor(TV, 4, 5121, 'VEC4', true),
    _GI: accessor(TV, 8, 5121, 'VEC4', true),
  }
  const indices = accessor(IV, 0, count <= 65535 ? 5123 : 5125, 'SCALAR', false, { count: d.i })
  const translucent = ['window', 'glass', 'wet', 'jet'].includes(d.style)
  const pbr = {
    baseColorTexture: texture(d.map),
    baseColorFactor: [...d.base.map((x) => Math.min(x, 1)), translucent ? 0.32 : 1],
    metallicFactor: 0,
    roughnessFactor: 0.65,
  }
  const material =
    gltf.materials.push({
      name,
      pbrMetallicRoughness: pbr,
      normalTexture: texture(d.normal),
      doubleSided: true,
      alphaMode: translucent ? 'BLEND' : 'OPAQUE',
      extras: { style: d.style, zone: d.zone, base: d.base, ids: d.ids },
    }) - 1
  const mesh = gltf.meshes.push({ name, primitives: [{ attributes, indices, material }] }) - 1
  gltf.scenes[0].nodes.push(gltf.nodes.push({ name, mesh }) - 1)
}
if (source !== data.length) throw Error('stream offset mismatch')
let txt = Buffer.from(JSON.stringify(gltf), 'utf8')
txt = Buffer.concat([txt, Buffer.alloc((4 - (txt.length % 4)) % 4, 32)])
const u32 = (arr) => Buffer.from(new Uint32Array(arr).buffer)
const size = gltf.buffers[0].byteLength
const doc = Buffer.concat([
  u32([0x46546c67, 2, 28 + txt.length + size, txt.length, 0x4e4f534a]),
  txt,
  u32([size, 0x004e4942]),
  ...blob,
])
fs.writeFileSync('build/Limonaia.glb', doc)
console.log(
  'GLB',
  doc.length,
  'bytes •',
  gltf.meshes.length,
  'meshes •',
  gltf.images.length,
  'textures',
)
