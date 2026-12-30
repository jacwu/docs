import { Garden } from '../src/world'
const A = window as any
async function go() {
  const data = async (key: string) =>
    new Uint8Array(
      await (
        await fetch(
          '../public/assets/' + { world: 'Limonaia.glb', light: 'atlas.jpg', sky: 'sky.jpg' }[key],
        )
      ).arrayBuffer(),
    )
  let route = await (await fetch('../public/assets/camera.json')).json()
  let g = (A.g = new Garden(document.querySelector('canvas')!))
  await g.load(data, console.log)
  A.show = (i, ev, delta = 0) => {
    let [x, y, z, yaw, pitch, roll] = route[i - 1]
    g.draw({ x, y, z, yaw, pitch, roll, ev }, delta, true)
    return g.state
  }
  A.show(958, 1.82)
  A.ready = true
}
go().catch((e) => {
  console.error('ERROR', e, e.stack)
  A.failed = true
})
