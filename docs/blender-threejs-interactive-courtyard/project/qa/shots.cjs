const launch = require('./browser.cjs')
const fs = require('node:fs')
const presets = Object.fromEntries(
  require('../public/assets/camera.json').map((v, i) => [i + 1, v[7]]),
)
;(async () => {
  let b = await launch()
  try {
    const p = await b.newPage({
      viewport: {
        width: +process.env.W || 1280,
        height: Math.round(((+process.env.W || 1280) * 9) / 16),
      },
    })
    p.on('pageerror', (e) => console.error(e))
    p.on('console', (m) => {
      if (m.type() !== 'warning' || !m.text().includes('readPixels'))
        console.log(m.type(), m.text().slice(0, 1500))
    })
    await p.goto('http://127.0.0.1:9176/qa/')
    await p.waitForFunction(() => window.ready || window.failed, null, { timeout: 60000 })
    if (await p.evaluate(() => window.failed)) return
    let frames = process.argv.slice(2)
    if (!frames.length) frames = ['958', '334', '1359', '1', '449', '621', '813', '1247', '501']
    for (let fr of frames) {
      let [id, ev] = fr.split(':')
      const result = await p.evaluate(
        ({ id, ev }) => {
          let s = show(+id, ev)
          return {
            tri: s.triangles,
            draws: s.calls,
            img: document.querySelector('canvas').toDataURL('image/jpeg', 0.95).split(',')[1],
          }
        },
        { id, ev: ev ? +ev : presets[id] },
      )
      const name = 'qa/' + (process.env.PREFIX || 's') + id + '.jpg'
      fs.writeFileSync(name, Buffer.from(result.img, 'base64'))
      console.log(name, result.tri, result.draws)
    }
  } finally {
    await b.close()
  }
})().catch((e) => {
  console.error(e)
  process.exit(1)
})
