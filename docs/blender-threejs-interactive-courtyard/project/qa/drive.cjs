// Tests a real offline file in Chrome. No remote requests or installed server.
const path = require('node:path'),
  { pathToFileURL } = require('node:url'),
  fs = require('node:fs')
const launch = require('./browser.cjs')
const assert = require('node:assert')
const url = pathToFileURL(path.resolve(process.env.HTML || 'Limonaia.html')).href + '?inspect'
const log = (...args) => console.log(...args)
;(async () => {
  const b = await launch()
  try {
    const p = await b.newPage({ viewport: { width: 1920, height: 1080 } })
    const errors = []
    p.on('pageerror', (e) => {
      console.error(e)
      errors.push(e.message)
    })
    p.on('console', (m) => {
      if (m.type() === 'error') {
        console.error(m.text().slice(0, 600))
        errors.push(m.text())
      }
    })
    await p.context().setOffline(true)
    await p.goto(url, { timeout: 50000 })
    await p.waitForFunction(() => !!window.walker, null, { timeout: 50000 })
    await p.waitForTimeout(400)
    const save = async (name) => {
      const pic = await p.evaluate(() => {
        actor.render()
        garden.draw(walker.pose, 0)
        return document.querySelector('canvas').toDataURL('image/jpeg', 0.94).split(',')[1]
      })
      fs.writeFileSync('qa/' + name + '.jpg', Buffer.from(pic, 'base64'))
    }
    async function show(frame, name) {
      await p.evaluate((frame) => {
        walker.play()
        walker.hold = true
        walker.seconds = (frame - 1) / 30
        walker.travel(frame)
        garden.draw(walker.pose, 0, true)
      }, frame)
      await save(name)
    }
    for (let f of [501, 1147]) await show(f, 'body' + f)
    await p.keyboard.press('1')
    const stats = async (label) => {
      const data = await p.evaluate(() => [
        walker.pose.x,
        walker.pose.y,
        walker.pose.z,
        walker.pose.yaw,
        walker.clearance(walker.pose.x, walker.pose.y),
        walker.pose.pitch,
      ])
      log(label, data.map((x) => x.toFixed(3)).join(' '))
      return data
    }
    await stats('spawn')
    await p.keyboard.down('w')
    await p.waitForFunction(() => walker.pose.y < 5.08, null, { timeout: 12000 })
    await p.keyboard.up('w')
    await p.waitForTimeout(370)
    await stats('past fountain')
    await p.evaluate(() => walker.turn(0, -94))
    await p.waitForTimeout(200)
    await save('shoes')
    await p.keyboard.down('w')
    await p.waitForFunction(() => walker.pose.y < 3.72, null, { timeout: 6000 })
    await save('upstep')
    await p.keyboard.up('w')
    await p.evaluate(() => walker.turn(0, 74))
    await stats('terrace')
    await p.keyboard.down('w')
    await p.waitForFunction(() => walker.pose.y < -1.85, null, { timeout: 8500 })
    await p.keyboard.up('w')
    await p.waitForTimeout(420)
    const indoors = await stats('inside')
    assert(indoors[2] > 1.53)
    await save('entry')
    await p.evaluate(() => walker.turn(-64, 0))
    await p.keyboard.down('w')
    await p.waitForFunction(() => walker.pose.x > 2.55, null, { timeout: 4500 })
    await p.keyboard.up('w')
    await p.waitForTimeout(1020)
    await stats('sink')
    await save('kitchen')
    await p.keyboard.down('c')
    await p.waitForTimeout(700)
    assert((await stats('crouch'))[2] < 1.15)
    await p.keyboard.up('c')
    await p.keyboard.down('Shift')
    await p.keyboard.down('w')
    await p.waitForTimeout(1050)
    await p.keyboard.up('w')
    await p.keyboard.up('Shift')
    const barrier = await stats('blocked by counter')
    assert(barrier[0] < 4.3 && barrier[4] > 0.206)
    await p.keyboard.press('3')
    await p.waitForTimeout(170)
    await p.keyboard.down('w')
    await p.waitForTimeout(730)
    await p.keyboard.up('w')
    const basin = await stats('blocked by rim')
    assert(Math.hypot(basin[0] + 2.65, basin[1] - 7.22) > 1.64)
    const result = await p.evaluate(() => ({
      error: garden.renderer.getContext().getError(),
      renderer: garden.renderer
        .getContext()
        .getParameter(
          garden.renderer.getContext().getExtension('WEBGL_debug_renderer_info')
            .UNMASKED_RENDERER_WEBGL,
        ),
    }))
    assert.equal(errors.length, 0)
    assert.equal(result.error, 0)
    log(result.renderer)
    if (process.env.FULL) {
      fs.mkdirSync('build', { recursive: true })
      await p.keyboard.press('t')
      const summary = await p.evaluate(async () => {
        let last,
          total = 0,
          minC = 100,
          lastFrame = 0,
          floorError = 0,
          m = 0,
          intervals = []
        let gl = garden.renderer.getContext()
        let stamps = []
        let watch = performance.now()
        await new Promise((done) => {
          const loop = (t) => {
            const w = walker,
              s = w.seconds
            let p = w.pose
            minC = Math.min(minC, w.clearance(p.x, p.y))
            if (last) intervals.push(t - last)
            if (Math.floor(s) > lastFrame) {
              lastFrame = Math.floor(s)
              stamps.push([
                lastFrame,
                Math.round(p.x * 100) / 100,
                Math.round(p.y * 100) / 100,
                garden.state.triangles,
              ])
            }
            if (!w.tour || performance.now() - watch > 65000) return done()
            last = t
            total++
            requestAnimationFrame(loop)
          }
          requestAnimationFrame(loop)
        })
        const sorted = [...intervals].sort((a, b) => a - b)
        const summary = {
          seconds: walker.seconds,
          clockMs: performance.now() - watch,
          frames: total,
          fps: (intervals.length * 1000) / intervals.reduce((a, b) => a + b, 0),
          p95ms: sorted[Math.floor(sorted.length * 0.95)],
          p99ms: sorted[Math.floor(sorted.length * 0.99)],
          longFrames: intervals.filter((x) => x > 50).length,
          minC,
          gl: gl.getError(),
          stamps,
        }
        return summary
      })
      fs.writeFileSync('build/tour.json', JSON.stringify(summary, null, 2))
      delete summary.stamps
      log(summary)
      assert.equal(summary.seconds, 46)
      assert.equal(summary.gl, 0)
      assert.equal(errors.length, 0)
      await save('tour-end')
    }
  } finally {
    await b.close()
  }
})().catch((e) => {
  console.error(e)
  process.exit(1)
})
