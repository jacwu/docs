const launch = require('./browser.cjs'),
  { pathToFileURL } = require('node:url'),
  path = require('node:path'),
  fs = require('node:fs')
// Look back from the far corners, turn round in the kitchen, and walk under the arbor.
const points = [
  [-6.7, 4.1, -9, -5],
  [-6.1, 8.1, 160, 4],
  [-4.6, 11.7, 122, 2],
  [6.35, 10.9, -142, 8],
  [7.58, 6.5, -69, 2],
  [4.34, 3.8, 145, 5],
  [2.9, 12.2, 0, -18],
  [0.87, 14.11, 175, 3],
  [-4.0, -5.6, -138, 2],
  [-3.85, -6.2, 40, -1],
  [1.6, -6.6, 180, 9],
  [1.32, -5.8, 50, -6],
  [-2.8, -2.4, -56, 6],
  [2.2, -1.4, 34, -11],
  [1.25, -2.3, -145, -20],
  [-3.3, 1.67, 180, 6],
  [2.7, 1.46, 180, 2],
  [5.8, 5.33, 62, 3],
  [-4.7, 6.9, 86, -14],
  [0.2, 1, 1, 0],
  [-6.78, 11.74, -62, 1],
  [-3.9, 13.8, 20, -23],
  [3.2, 8.17, 32, 6],
  [0, -0.33, 181, 1],
]
;(async () => {
  const b = await launch()
  try {
    const p = await b.newPage({ viewport: { width: 1024, height: 576 } })
    await p.goto(pathToFileURL(path.resolve(process.env.HTML || 'Limonaia.html')).href + '?inspect')
    await p.waitForFunction(() => !!window.garden, null, { timeout: 50000 })
    fs.mkdirSync('qa/survey', { recursive: true })
    for (let i = 0; i < points.length; i++) {
      const result = await p.evaluate(([x, y, yaw, pitch]) => {
        const w = walker,
          g = garden
        w.take()
        for (let rr = 0; rr < 3 && w.clearance(x, y) < 0.215; rr += 0.035) {
          let found = false
          for (let j = 0; j < 24; j++) {
            let a = (j * Math.PI) / 12
            let tx = x + Math.sin(a) * rr,
              ty = y + Math.cos(a) * rr
            if (w.clearance(tx, ty) > 0.214) {
              x = tx
              y = ty
              found = true
              break
            }
          }
          if (found) break
        }
        w.pose = { x, y, z: w.floor(x, y) + 1.56, yaw, pitch, roll: 0 }
        actor.render()
        g.draw(w.pose, 0.016, true)
        return {
          img: document.querySelector('canvas').toDataURL('image/jpeg', 0.93),
          pose: [x, y, w.clearance(x, y)],
        }
      }, points[i])
      fs.writeFileSync(
        'qa/survey/' + String(i).padStart(2, '0') + '.jpg',
        Buffer.from(result.img.split(',')[1], 'base64'),
      )
      console.log(i, result.pose.map((x) => x.toFixed(2)).join(' '))
    }
  } finally {
    await b.close()
  }
})().catch((e) => {
  console.error(e)
  process.exit(1)
})
