import esbuild from 'esbuild'
import fs from 'node:fs'
import { gzipSync } from 'node:zlib'
const src = await esbuild.build({
  entryPoints: ['src/main.ts'],
  bundle: true,
  write: false,
  format: 'iife',
  target: ['chrome110', 'safari16.4'],
  minify: true,
  legalComments: 'inline',
})
const licenses = ['three/LICENSE', 'meshoptimizer/LICENSE.md']
  .map((n) => fs.readFileSync('node_modules/' + n, 'utf8'))
  .join('\n')
const js = '/*\n' + licenses + '\n*/\n' + src.outputFiles[0].text
const css = fs.readFileSync('src/style.css', 'utf8')
let html = fs
  .readFileSync('index.html', 'utf8')
  .replace('/* CSS */', () => css)
  .replace('/* JS */', () => js.replaceAll('</script', '<\\/script'))
fs.mkdirSync('dist', { recursive: true })
fs.cpSync('public/assets', 'dist/assets', { recursive: true })
fs.writeFileSync('dist/index.html', html.replace('<!-- ASSETS -->', ''))
const files = {
  world: 'Limonaia.glb',
  light: 'atlas.jpg',
  sky: 'sky.jpg',
  clear: 'clearance.u8',
  height: 'height.u8',
  camera: 'camera.json',
  body: 'rig.json',
  rig: 'rig.bin',
}
function block(id, name, zip = false) {
  let bytes = fs.readFileSync('public/assets/' + name)
  if (zip) bytes = gzipSync(bytes, { level: 5 })
  return (
    '<script type="application/octet-stream" id="' +
    id +
    '"' +
    (zip ? ' data-gz="1"' : '') +
    '>' +
    bytes.toString('base64') +
    '</script>\n'
  )
}
if (!process.argv.includes('--web')) {
  let blocks = Object.keys(files).map((k) =>
    block('asset-' + k, files[k], !['light', 'sky'].includes(k)),
  )
  for (let i = 0; i < 7; i++) blocks.push(block('thumb-' + i, 'view' + (i + 1) + '.jpg'))
  const offline = html.replace('<!-- ASSETS -->', () => blocks.join(''))
  const dest = 'Limonaia.html'
  fs.writeFileSync(dest, offline)
  console.log('Standalone HTML', Math.round((fs.statSync(dest).size / 1048576) * 10) / 10, 'MiB')
}
