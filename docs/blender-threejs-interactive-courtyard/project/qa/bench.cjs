const launch = require('./browser.cjs')
;(async () => {
  let b = await launch()
  try {
    const p = await b.newPage({ viewport: { width: 1920, height: 1080 } })
    p.on('pageerror', (e) => console.error(e))
    p.on('console', (m) => {
      if (m.type() === 'error') console.log(m.text().slice(0, 500))
    })
    await p.goto('http://127.0.0.1:9176/qa/')
    await p.waitForFunction(() => window.ready || window.failed, null, { timeout: 60000 })
    if (await p.evaluate(() => window.failed)) return
    let frames = process.argv.slice(2)
    if (!frames.length) frames = [958, 334, 1359, 449, 1]
    for (let quality of (process.env.Q || '2,0').split(',').map(Number)) {
      for (let fr of frames) {
        const result = await p.evaluate(
          async ({ id, quality }) => {
            if (g.state.quality !== quality) {
              g.state.quality = quality
              g.resize()
            }
            let frames = []
            let t0 = 0
            let s
            await new Promise((r) => {
              function loop(t) {
                if (t0) frames.push(t - t0)
                t0 = t
                if (frames.length >= 65) return r()
                s = show(id, undefined, 0.0167)
                requestAnimationFrame(loop)
              }
              requestAnimationFrame(loop)
            })
            let a = frames.slice(15).sort((a, b) => a - b)
            return [
              s.triangles,
              s.calls,
              Math.round(50000 / a.reduce((l, r) => l + r)),
              a[25].toFixed(1),
              a[47].toFixed(1),
            ]
          },
          { id: +fr, quality },
        )
        console.log(
          'frame',
          fr,
          'quality',
          quality,
          'primitives, draws, fps, p50ms, p95ms',
          result.join(', '),
        )
      }
    }
  } finally {
    await b.close()
  }
})().catch((e) => {
  console.error(e)
  process.exit(1)
})
