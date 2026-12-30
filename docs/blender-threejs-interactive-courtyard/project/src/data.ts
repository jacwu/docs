// Same bundle serves a double-clickable file and a conventional static site.
const files: Record<string, string> = {
  world: 'Limonaia.glb',
  light: 'atlas.jpg',
  sky: 'sky.jpg',
  clear: 'clearance.u8',
  height: 'height.u8',
  camera: 'camera.json',
  body: 'rig.json',
  rig: 'rig.bin',
}
function decode(s: string) {
  if ((Uint8Array as any).fromBase64)
    return (Uint8Array as any).fromBase64(s) as Uint8Array<ArrayBuffer>
  const bytes = new Uint8Array(
    (s.length >> 2) * 3 - (s.endsWith('==') ? 2 : s.endsWith('=') ? 1 : 0),
  )
  for (let start = 0; start < s.length; start += 1048576) {
    const raw = atob(s.slice(start, start + 1048576)),
      off = (start * 3) / 4
    for (let j = 0; j < raw.length; j++) bytes[off + j] = raw.charCodeAt(j)
  }
  return bytes
}
export async function asset(name: string) {
  const tag = document.getElementById('asset-' + name)
  if (!tag) {
    const r = await fetch('./assets/' + files[name])
    if (!r.ok) throw Error('未找到 ' + files[name])
    return new Uint8Array(await r.arrayBuffer())
  }
  const bytes = decode(tag.textContent!.trim())
  tag.remove()
  if (tag.dataset.gz) {
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
    return new Uint8Array(await new Response(stream).arrayBuffer())
  }
  return bytes
}
export function picture(n: number) {
  const tag = document.getElementById('thumb-' + n)
  return tag
    ? 'data:image/jpeg;base64,' + tag.textContent!.trim()
    : './assets/view' + (n + 1) + '.jpg'
}
