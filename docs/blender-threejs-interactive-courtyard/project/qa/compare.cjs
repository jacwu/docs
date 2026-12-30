// Capture the game in the same ten camera poses as the released film.
// FILM is optional for the web build, required only for this comparison.
const path = require('node:path'),
  fs = require('node:fs'),
  { execFileSync } = require('node:child_process')
const { pathToFileURL } = require('node:url')
const assert = require('node:assert')
const launch = require('./browser.cjs')
const shots = [
  [958, '别墅前庭'],
  [334, '走下台阶'],
  [449, '石砌喷泉'],
  [621, '柠檬树下'],
  [813, '湖畔矮墙'],
  [1147, '回到拱廊'],
  [1, '餐桌画本'],
  [1247, '走进餐厅'],
  [1359, '窗边厨房'],
  [501, '低头看脚下'],
]
const film = process.env.FILM
const url = pathToFileURL(path.resolve(process.env.HTML || 'Limonaia.html')).href + '?inspect'
const folder = 'qa/pairs'
fs.mkdirSync(folder, { recursive: true })
fs.mkdirSync('build', { recursive: true })
if (film) {
  for (const [i] of shots) {
    const output = folder + '/film-' + i + '.jpg'
    if (fs.existsSync(output) && process.env.REUSE) continue
    const time = ((i - 1) / 30).toFixed(6)
    execFileSync('ffmpeg', [
      '-v',
      'error',
      '-ss',
      time,
      '-i',
      film,
      '-an',
      '-frames:v',
      '1',
      '-q:v',
      '1',
      '-pix_fmt',
      'yuvj444p',
      '-y',
      output,
    ])
  }
}
async function take() {
  const b = await launch()
  try {
    const p = await b.newPage({ viewport: { width: 1920, height: 1080 } })
    const errors = []
    p.on('pageerror', (e) => errors.push(e.message))
    p.on('console', (m) => {
      if (m.type() === 'error') errors.push(m.text())
    })
    await p.context().setOffline(true)
    await p.goto(url, { timeout: 60000 })
    await p.waitForFunction(() => document.documentElement.dataset.ready, null, { timeout: 60000 })
    const info = []
    for (let [i, label] of shots) {
      const data = await p.evaluate((i) => {
        walker.play()
        walker.hold = true
        walker.seconds = (i - 1) / 30
        walker.travel(i)
        garden.state.time = walker.seconds
        actor.render()
        garden.draw(walker.pose, 0, true)
        return {
          jpg: document.querySelector('canvas').toDataURL('image/jpeg', 0.947).split(',')[1],
          ev: garden.state.ev,
          tri: garden.state.triangles,
          calls: garden.state.calls,
          gl: garden.renderer.getContext().getError(),
        }
      }, i)
      assert.equal(data.gl, 0)
      const target = folder + '/game-' + i + '.jpg'
      fs.writeFileSync(target, Buffer.from(data.jpg, 'base64'))
      info.push({ i, label, ev: data.ev, tri: data.tri, calls: data.calls })
    }
    assert.deepEqual(errors, [])
    fs.writeFileSync('build/camera-stats.json', JSON.stringify(info, null, 2))
    console.table(info)
  } finally {
    await b.close()
  }
}
function compose() {
  const jpeg = (kind, i) =>
    'data:image/jpeg;base64,' +
    fs.readFileSync(folder + '/' + kind + '-' + i + '.jpg').toString('base64')
  const list = shots.map(([i, name]) => ({ i, name, game: jpeg('game', i), film: jpeg('film', i) }))
  const template = fs.readFileSync('qa/compare.html', 'utf8')
  const complete = template.replace('/* frames */', () => JSON.stringify(list))
  fs.writeFileSync('build/compare.html', complete)
}
;(async () => {
  if (!process.env.ONLY_STILLS) await take()
  if (!process.env.NO_COMPOSE) compose()
})().catch((e) => {
  console.error(e)
  process.exit(1)
})
