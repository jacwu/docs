const launch = require('./browser.cjs')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const assert = require('node:assert/strict')
;(async () => {
  const b = await launch()
  try {
    const p = await b.newPage({ viewport: { width: 1440, height: 970 } })
    const issues = []
    p.on('pageerror', (e) => issues.push(e.message))
    await p.context().setOffline(true)
    await p.goto(pathToFileURL(path.resolve(process.env.COMPARISON || 'build/compare.html')).href)
    const check = async () => {
      const sizes = await p.evaluate(async () =>
        Promise.all(
          [...document.images].map(async (img) => {
            await img.decode()
            return [img.naturalWidth, img.naturalHeight]
          }),
        ),
      )
      assert.deepEqual(sizes, [
        [1920, 1080],
        [1920, 1080],
      ])
    }
    await check()
    await p.screenshot({ path: 'qa/compare.jpg', quality: 92 })
    const box = await p.locator('#scrub').boundingBox()
    await p.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.5)
    await p.mouse.down()
    await p.mouse.move(box.x + box.width * 0.21, box.y + box.height * 0.5, { steps: 5 })
    await p.mouse.up()
    assert(Math.abs(21 - Number(await p.locator('#scrub').inputValue())) < 1)
    for (let i = 0; i < 10; i++) {
      assert.equal(await p.locator('#camera').inputValue(), String(i))
      await check()
      await p.locator('#next').click()
    }
    await p.locator('[data-view="0"]').click()
    assert(await p.locator('#left').isHidden())
    await p.locator('[data-view="100"]').click()
    assert(await p.locator('#right').isHidden())
    await p.locator('[data-view="50"]').click()
    await p.setViewportSize({ width: 375, height: 850 })
    await p.screenshot({ path: 'qa/compare-portrait.jpg', quality: 92 })
    assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
    assert.deepEqual(issues, [])
    console.log('10 offline pairs, 1920 × 1080, selector, slider and portrait layout OK')
  } finally {
    await b.close()
  }
})().catch((e) => {
  console.error(e)
  process.exit(1)
})
