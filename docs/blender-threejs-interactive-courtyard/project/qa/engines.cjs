const { pathToFileURL } = require('node:url'),
  path = require('path')
const launch = require('./browser.cjs'),
  { webkit, firefox } = require('playwright-core')
const assert = require('node:assert')
;(async () => {
  for (let engine of process.argv.slice(2)) {
    const mobile = engine === 'touch'
    const browser = await (mobile
      ? launch()
      : engine === 'webkit'
        ? webkit.launch()
        : firefox.launch())
    try {
      const p = await browser.newPage({
        viewport: mobile ? { width: 844, height: 390 } : { width: 1280, height: 720 },
        hasTouch: mobile,
        isMobile: mobile,
      })
      p.on('console', (msg) => {
        if (['warning', 'error'].includes(msg.type())) console.log(engine, msg.text().slice(0, 680))
      })
      p.on('pageerror', (err) => console.log(engine, err.message))
      const t = Date.now()
      await p.goto(
        pathToFileURL(path.resolve(process.env.HTML || 'Limonaia.html')).href + '?inspect',
        { timeout: 50000 },
      )
      await p.waitForFunction(
        () => document.documentElement.dataset.ready || !document.getElementById('retry').hidden,
        null,
        { timeout: 60000 },
      )
      console.log(engine, Date.now() - t, await p.locator('#progress').textContent())
      if (!(await p.locator('#retry').isHidden())) {
        process.exitCode = 1
        continue
      }
      const shot = (name) =>
        p.screenshot({ path: 'qa/' + name + '.jpg', quality: 93, timeout: 18000 })
      await p.waitForTimeout(850)
      await shot(engine)
      const start = await p.evaluate(() => walker.pose.y)
      if (mobile) {
        const box = await p.locator('#joy').boundingBox()
        const cdp = await p.context().newCDPSession(p)
        const send = (type, ...touchPoints) =>
          cdp.send('Input.dispatchTouchEvent', { type, touchPoints })
        const pad = { x: box.x + box.width / 2, y: box.y + 12, id: 0 }
        await send('touchStart', pad)
        await p.waitForTimeout(280)
        await send('touchStart', pad, { x: 540, y: 198, id: 1 })
        await send('touchMove', pad, { x: 690, y: 238, id: 1 })
        await p.waitForTimeout(580)
        await send('touchEnd')
        console.log(
          'Moved',
          await p.evaluate(() => [walker.pose.x, walker.pose.y, walker.pose.yaw, walker.stickY]),
        )
        assert(await p.evaluate(() => walker.pose.yaw > -172))
        await p.setViewportSize({ width: 390, height: 844 })
        await p.waitForTimeout(800)
        await shot('portrait')
        await p.locator('#options').tap()
        await p.waitForTimeout(300)
        await shot('phone-settings')
      } else {
        await p.keyboard.down('w')
        await p.waitForTimeout(570)
        await p.keyboard.up('w')
      }
      const gl = await p.evaluate(() => garden.renderer.getContext().getError())
      console.log(engine, 'GL', gl)
      assert.equal(gl, 0)
      assert((await p.evaluate(() => walker.pose.y)) < start - 0.1)
    } finally {
      await browser.close()
    }
  }
})().catch((e) => {
  console.error(e)
  process.exit(1)
})
