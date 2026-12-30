const { chromium } = require(process.env.PW_PATH || 'playwright-core')
module.exports = async function launch(sw = false) {
  const browser = await chromium.launch({
    executablePath:
      process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    headless: true,
    args: [
      '--disable-background-networking',
      '--ignore-gpu-blocklist',
      '--enable-webgl',
      '--no-first-run',
      ...(sw
        ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']
        : process.platform === 'darwin'
          ? ['--use-angle=metal']
          : []),
    ],
  })
  return browser
}
if (!module.parent)
  (async () => {
    const b = await module.exports()
    try {
      const p = await b.newPage()
      console.log(
        await p.evaluate(() => {
          let gl = document.createElement('canvas').getContext('webgl2')
          if (!gl) return 'none'
          let e = gl.getExtension('WEBGL_debug_renderer_info')
          return [
            gl.getParameter(e.UNMASKED_RENDERER_WEBGL),
            gl.getParameter(gl.MAX_TEXTURE_SIZE),
            !!gl.getExtension('EXT_color_buffer_float'),
            gl.getSupportedExtensions().filter((x) => x.includes('timer')),
          ]
        }),
      )
    } finally {
      await b.close()
    }
  })()
