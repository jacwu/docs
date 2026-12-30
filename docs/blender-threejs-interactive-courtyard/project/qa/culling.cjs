// Draw the same frame twice. Only the second draw submits all static meshes.
// The original app and its bundled scene stay unchanged.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const launch = require('./browser.cjs')

async function compare() {
  const browser = await launch()
  const viewport = { width: 1920, height: 1080 }
  try {
    const page = await browser.newPage({ viewport, deviceScaleFactor: 1 })
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))
    await page.context().setOffline(true)
    await page.goto(pathToFileURL(path.resolve('Limonaia.html')).href + '?inspect')
    await page.waitForFunction(() => document.documentElement.dataset.ready, null, {
      timeout: 60000,
    })
    const results = []
    for (const frame of [1, 334, 449, 501, 621, 813, 958, 1147, 1247, 1359]) {
      const result = await page.evaluate((frame) => {
        // Pause in the authored pose. dt=0 freezes time and force=true fixes exposure.
        walker.play()
        walker.hold = true
        walker.seconds = (frame - 1) / 30
        walker.travel(frame)
        garden.state.time = walker.seconds
        actor.render()
        const gl = garden.renderer.getContext()
        const width = gl.drawingBufferWidth
        const height = gl.drawingBufferHeight
        function draw() {
          garden.draw(walker.pose, 0, true)
          const { triangles, calls } = garden.state
          const pixels = new Uint8Array(width * height * 4)
          gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, pixels)
          if (gl.getError() !== gl.NO_ERROR) throw Error('WebGL readback failed')
          return { stats: { triangles, calls }, pixels }
        }
        const normal = draw()
        // Garden tests world-space boxes. Three.js also tests bounding spheres.
        const flags = garden.objects.map((mesh) => mesh.frustumCulled)
        const volume = garden.volume
        let full
        try {
          volume.intersectsBox = () => true
          for (const mesh of garden.objects) mesh.frustumCulled = false
          full = draw()
        } finally {
          delete volume.intersectsBox
          garden.objects.forEach((mesh, i) => (mesh.frustumCulled = flags[i]))
        }
        const a = new Uint32Array(normal.pixels.buffer)
        const b = new Uint32Array(full.pixels.buffer)
        let changedPixels = 0
        for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) changedPixels++
        return {
          frame,
          width,
          height,
          quality: garden.state.quality,
          culled: normal.stats,
          all: full.stats,
          changedPixels,
        }
      }, frame)
      assert.equal(result.width, viewport.width)
      assert.equal(result.height, viewport.height)
      assert.equal(result.quality, 2)
      assert.ok(result.culled.triangles <= result.all.triangles)
      assert.ok(result.culled.calls <= result.all.calls)
      results.push(result)
    }
    assert.deepEqual(errors, [])
    fs.mkdirSync('build', { recursive: true })
    fs.writeFileSync('build/culling.json', JSON.stringify(results, null, 2) + '\n')
    console.table(
      results.map(({ frame, culled, all, changedPixels }) => ({
        frame,
        triangles: culled.triangles,
        allTriangles: all.triangles,
        calls: culled.calls,
        allCalls: all.calls,
        changedPixels,
      })),
    )
  } finally {
    await browser.close()
  }
}
compare().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
