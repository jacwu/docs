// Compare two standalone builds in the same browser, at the same ten poses.
// Usage: node qa/lighting.cjs before.html Limonaia.html
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const launch = require('./browser.cjs')

async function capture(page, frame) {
  const data = await page.evaluate((frame) => {
    walker.play()
    walker.hold = true
    walker.seconds = (frame - 1) / 30
    walker.travel(frame)
    garden.state.time = walker.seconds
    actor.render()
    garden.draw(walker.pose, 0, true)
    const gl = garden.renderer.getContext()
    const { drawingBufferWidth: w, drawingBufferHeight: h } = gl
    if (w !== 1920 || h !== 1080 || garden.state.quality !== 2)
      throw Error('Unexpected resolution or quality')
    const rgba = new Uint8Array(w * h * 4)
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, rgba)
    if (gl.getError() !== gl.NO_ERROR) throw Error('WebGL readback failed')
    // Transfer the framebuffer without converting to JPEG.
    if (rgba.toBase64) return rgba.toBase64()
    const parts = []
    for (let k = 0; k < rgba.length; k += 32768)
      parts.push(String.fromCharCode(...rgba.subarray(k, k + 32768)))
    return btoa(parts.join(''))
  }, frame)
  return Buffer.from(data, 'base64')
}

async function compare(files) {
  assert.equal(files.length, 2, 'Usage: node qa/lighting.cjs before.html Limonaia.html')
  const browser = await launch()
  try {
    const ctx = await browser.newContext({
      viewport: { width: 1920, height: 1080 },
      deviceScaleFactor: 1,
      offline: true,
    })
    const pages = []
    for (const file of files) {
      const page = await ctx.newPage()
      await page.goto(pathToFileURL(path.resolve(file)).href + '?inspect')
      await page.waitForFunction(() => document.documentElement.dataset.ready, null, {
        timeout: 60000,
      })
      pages.push(page)
    }
    const results = []
    for (const frame of [1, 334, 449, 501, 621, 813, 958, 1147, 1247, 1359]) {
      const a = await capture(pages[0], frame)
      const b = await capture(pages[1], frame)
      assert.equal(a.length, 1920 * 1080 * 4)
      assert.equal(b.length, a.length)
      let sum = 0,
        max = 0,
        count = 0
      for (let i = 0; i < a.length; i += 4) {
        const r = Math.abs(a[i] - b[i])
        const g = Math.abs(a[i + 1] - b[i + 1])
        const blue = Math.abs(a[i + 2] - b[i + 2])
        const peak = Math.max(r, g, blue)
        sum += r + g + blue
        max = Math.max(max, peak)
        if (peak > 5) count++
      }
      results.push({
        frame,
        meanAbsoluteErrorRGB: Number((sum / (1920 * 1080 * 3)).toFixed(6)),
        maxAbsoluteErrorRGB: max,
        pixelsWithAnyChannelDifferenceAbove5: count,
      })
    }
    console.table(results)
    fs.mkdirSync('build', { recursive: true })
    fs.writeFileSync('build/lighting.json', JSON.stringify(results, null, 2) + '\n')
  } finally {
    await browser.close()
  }
}

compare(process.argv.slice(2)).catch((e) => {
  console.error(e)
  process.exitCode = 1
})
