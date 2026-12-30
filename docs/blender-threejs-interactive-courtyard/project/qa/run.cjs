const { pathToFileURL } = require('node:url')
const path = require('path')
const launch = require('./browser.cjs')
const assert = require('node:assert')
const fs = require('node:fs')
const web = process.env.WEB
const file = path.resolve(process.env.HTML || 'Limonaia.html')
const url = (web ? 'http://127.0.0.1:9176/dist/' : pathToFileURL(file).href) + '?inspect'
const viewport = { width: +process.env.W || 1440, height: +process.env.H || 900 }
const wait = (ms) => new Promise((r) => setTimeout(r, ms))
const errors = []
;(async () => {
  const b = await launch()
  try {
    const p = await b.newPage({ viewport, acceptDownloads: true })
    p.setDefaultTimeout(18000)
    p.on('pageerror', (e) => {
      errors.push(e.message)
      console.error(e)
    })
    p.on('console', (m) => {
      if (m.type() === 'error') {
        console.error(m.text().slice(0, 620))
        errors.push(m.text())
      }
    })
    if (!web) await p.context().setOffline(true)
    const t = Date.now()
    await p.goto(url, { timeout: 40000 })
    await p.waitForFunction(
      () => document.documentElement.dataset.ready || !document.getElementById('retry').hidden,
      null,
      { timeout: 60000 },
    )
    console.log('Load', Date.now() - t, await p.locator('#progress').textContent())
    assert.equal(await p.locator('#retry').isHidden(), true)
    await wait(800)
    const shot = (name) =>
      p.screenshot({ path: 'qa/' + name + '.jpg', quality: 94, timeout: 20000 })
    await shot('launch')
    const status = async (label) => {
      const st = await p.evaluate(() => {
        const w = window.walker,
          g = window.garden
        return [
          w.pose.x,
          w.pose.y,
          w.pose.z,
          w.pose.yaw,
          w.pose.pitch,
          w.clearance(w.pose.x, w.pose.y),
          w.tour,
          w.seconds,
          g.state.ev,
          g.state.triangles,
          g.state.calls,
        ].map((n) => (typeof n === 'number' ? +n.toFixed(3) : n))
      })
      console.log(label, st.join(' '))
      return st
    }
    const start = await status('spawn')
    if (process.env.SHORT) return
    await p.keyboard.down('w')
    await wait(1205)
    await p.keyboard.up('w')
    await wait(250)
    const pos = await status('walk')
    assert(pos[1] < start[1] - 0.32)
    await p.mouse.move(400, 250)
    await p.mouse.down()
    await p.mouse.move(810, 405, { steps: 15 })
    await p.mouse.up()
    const turn = await status('look')
    assert(turn[3] - pos[3] > 30)
    await p.keyboard.press('r')
    await p.locator('#where').click()
    await wait(300)
    await shot('places')
    await p.locator('[data-place="6"]').click()
    assert((await status('kitchen'))[0] > 2.5)
    await p.locator('#options').click()
    await shot('settings')
    for (const q of [0, 3, 2, 1]) {
      await p.locator('[data-q="' + q + '"]').click()
      await p.waitForFunction((q) => garden.state.quality === q, q)
      assert.equal(await p.evaluate(() => garden.renderer.getContext().getError()), 0)
    }
    await p.locator('#perf').check()
    await p.locator('#resume').click()
    await p.locator('#tour').click()
    await wait(720)
    assert.equal((await status('tour'))[6], true)
    await p.locator('#hold').click()
    const ts = await status('held')
    await wait(350)
    assert.equal(ts[7], (await status('hold'))[7])
    await p.locator('#hold').click()
    await p.keyboard.down('d')
    await wait(415)
    await p.keyboard.up('d')
    assert.equal((await status('controlled'))[6], false)
    await p.keyboard.press('2')
    await wait(490)
    const filePromise = p.waitForEvent('download')
    await p.keyboard.press('f')
    const download = await filePromise
    console.log('Photo', download.suggestedFilename(), fs.statSync(await download.path()).size)
    await p.keyboard.press('h')
    assert(await p.evaluate(() => document.body.classList.contains('clean')))
    await p.keyboard.press('h')
    await p.mouse.click(400, 410)
    await wait(220)
    const locked = await p.evaluate(() => !!document.pointerLockElement)
    console.log('pointer lock', locked)
    if (locked) {
      await p.mouse.move(525, 407, { steps: 5 })
      await wait(150)
      await status('locked-in')
      await p.evaluate(() => document.exitPointerLock())
    }
    await p.keyboard.press('r')
    await wait(200)
    const gl = await p.evaluate(() => garden.renderer.getContext().getError())
    console.log('errors', errors.length, 'GL', gl)
    assert.equal(gl, 0)
    assert.equal(errors.length, 0)
  } finally {
    await b.close()
  }
})().catch((e) => {
  console.error(e)
  process.exit(1)
})
