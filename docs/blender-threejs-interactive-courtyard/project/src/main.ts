import { Actor } from './actor'
import { Garden } from './world'
import { Walker, movement, stops } from './player'
import { asset, picture } from './data'
const byId = (id: string) => document.getElementById(id)!
const input = (id: string) => byId(id) as HTMLInputElement
const canvas = byId('viewport') as HTMLCanvasElement
const body = document.body
const settings = byId('settings'),
  views = byId('places')
const touch = matchMedia('(pointer:coarse)').matches
const next = () => new Promise((resolve) => requestAnimationFrame(resolve))
const swap = (el: HTMLElement, id: string) =>
  el.querySelector('use')!.setAttribute('href', '#' + id)
function progress(n: number) {
  byId('bar').style.width = n + '%'
  byId('progress').textContent =
    (n < 42
      ? '正在载入庭院'
      : n < 68
        ? '正在布置树木与房间'
        : n < 95
          ? '正在计算阳光与树影'
          : '准备出发') +
    '　' +
    n +
    '%'
}
function fail(err: any) {
  console.error(err)
  body.classList.add('boot')
  byId('progress').textContent =
    '载入失败。请使用开启图形加速的新版 Chrome 或 Safari 打开。' + (err?.message || '')
  byId('retry').hidden = false
  byId('retry').onclick = () => location.reload()
}
let tipTimer: number, guideTimer: number
function tip(text: string, ms = 2300) {
  clearTimeout(tipTimer)
  byId('tip').textContent = text
  byId('tip').style.opacity = '1'
  tipTimer = window.setTimeout(() => (byId('tip').style.opacity = '0'), ms)
}
function quiet() {
  if (!guideTimer) guideTimer = window.setTimeout(() => body.classList.add('quiet'), 2700)
}
async function start() {
  progress(7)
  await next()
  const g = new Garden(canvas)
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault()
    fail(Error('图形上下文丢失'))
  })
  progress(16)
  await next()
  const [poses, c, h] = await Promise.all([asset('camera'), asset('clear'), asset('height')])
  const w = new Walker(JSON.parse(new TextDecoder().decode(poses)), c, h)
  progress(28)
  await next()
  await g.load(asset, progress)
  const actor = new Actor(g, w)
  await actor.load()
  let lastTime = 0,
    frames = 0,
    measure = 0,
    snap = false,
    force = true
  const locked = () => document.pointerLockElement === canvas
  const editing = () => !settings.hidden || !views.hidden
  const unlock = () => {
    if (locked()) document.exitPointerLock()
  }
  const showHud = (value: boolean) => body.classList.toggle('clean', !value)
  function menu(target?: HTMLElement) {
    const open = target && target.hidden
    w.stop()
    settings.hidden = !(open && target === settings)
    views.hidden = !(open && target === views)
    byId('where').setAttribute('aria-expanded', String(!views.hidden))
    body.classList.toggle('editing', editing())
    if (editing()) {
      unlock()
      showHud(true)
      syncViews()
    } else canvas.focus({ preventScroll: true })
  }
  function syncViews() {
    for (const b of document.querySelectorAll<HTMLElement>('[data-q]'))
      b.classList.toggle('active', Number(b.dataset.q) === g.state.quality)
    for (const b of document.querySelectorAll<HTMLElement>('[data-place]'))
      b.classList.toggle('active', Number(b.dataset.place) === w.current)
  }
  function syncTour() {
    body.classList.toggle('touring', w.tour)
    byId('tour').querySelector('span')!.textContent = w.tour ? '结束漫游' : '自动漫游'
    swap(byId('tour'), w.tour ? 'close' : 'play')
    swap(byId('hold'), w.hold ? 'play' : 'pause')
  }
  function select(n: number) {
    menu()
    w.place(n)
    force = true
    syncTour()
    syncViews()
  }
  function toggleTour() {
    menu()
    unlock()
    if (w.tour) w.take()
    else {
      w.play()
      quiet()
      tip('移动或拖动视角，随时接管漫游')
    }
    syncTour()
    force = true
  }
  function hold() {
    if (w.tour) {
      w.hold = !w.hold
      syncTour()
    }
  }
  function photo() {
    if (snap) return
    snap = true
    g.draw(w.pose, 0)
    canvas.toBlob((file) => {
      snap = false
      if (!file) {
        tip('照片保存失败')
        return
      }
      const a = document.createElement('a')
      a.download = 'Limonaia-' + new Date().toISOString().replace(/[.:]/g, '-') + '.png'
      a.href = URL.createObjectURL(file)
      document.body.appendChild(a)
      a.click()
      a.remove()
      setTimeout(() => URL.revokeObjectURL(a.href), 30000)
      if (!matchMedia('(prefers-reduced-motion:reduce)').matches)
        byId('flash').animate([{ opacity: 0.36 }, { opacity: 0 }], { duration: 300 })
      tip('照片已生成 · ' + canvas.width + ' × ' + canvas.height)
    }, 'image/png')
  }
  function changeQuality(q: number) {
    if (q !== g.state.quality) {
      g.state.quality = q
      g.resize()
    }
    syncViews()
  }
  byId('tour').onclick = toggleTour
  byId('leave').onclick = toggleTour
  byId('hold').onclick = hold
  byId('snap').onclick = photo
  byId('options').onclick = () => menu(settings)
  byId('where').onclick = () => menu(views)
  for (const button of document.querySelectorAll<HTMLElement>('[data-dismiss]'))
    button.onclick = () => menu()
  for (const button of document.querySelectorAll<HTMLElement>('[data-q]'))
    button.onclick = () => changeQuality(Number(button.dataset.q))
  const full = byId('full')
  if (!document.fullscreenEnabled) full.hidden = true
  full.onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen()
      else await document.documentElement.requestFullscreen()
    } catch {
      tip('此浏览器暂不支持全屏')
    }
  }
  input('scrub').oninput = () => {
    w.seconds = Number(input('scrub').value)
    w.travel(w.seconds * 30 + 1)
    force = true
  }
  input('exposure').oninput = () => {
    let v = (g.state.stops = Number(input('exposure').value))
    byId('ev').textContent = (v > 0 ? '+' : '') + v.toFixed(1) + ' EV'
  }
  input('sensitivity').oninput = () => {
    w.sensitivity = Number(input('sensitivity').value)
    byId('speed').textContent = w.sensitivity.toFixed(1) + '×'
  }
  input('bob').checked = !w.stable
  input('bob').onchange = () => (w.stable = !input('bob').checked)
  input('perf').onchange = () => (byId('fps').hidden = !input('perf').checked)
  stops.forEach(({ name }, i) => {
    const b = document.createElement('button')
    b.dataset.place = String(i)
    const img = document.createElement('img')
    img.src = picture(i)
    img.alt = ''
    const num = document.createElement('b')
    num.textContent = '0' + (i + 1)
    b.append(img, document.createTextNode(name), num)
    b.onclick = () => select(i)
    byId('views').appendChild(b)
  })
  syncViews()
  window.addEventListener('keydown', (e) => {
    if (e.metaKey || e.altKey || e.ctrlKey) return
    if (e.code === 'Escape') {
      if (locked()) {
        unlock()
        return
      }
      if (body.classList.contains('clean')) {
        showHud(true)
        return
      }
      if (editing()) menu()
      else menu(settings)
      return
    }
    if (e.target instanceof HTMLInputElement && e.code.startsWith('Arrow')) return
    if (movement.has(e.code)) {
      e.preventDefault()
      if (editing()) menu()
      w.keys.add(e.code)
      w.take()
      syncTour()
      quiet()
      return
    }
    if (e.repeat) return
    if (e.code === 'KeyR') select(0)
    if (e.code === 'KeyT') toggleTour()
    if (e.code === 'Space' && w.tour) {
      e.preventDefault()
      hold()
    }
    if (e.code === 'KeyH') {
      menu()
      body.classList.toggle('clean')
    }
    if (e.code === 'KeyF') photo()
    if (e.code === 'KeyP') menu(views)
    if (/^Digit[1-7]$/.test(e.code)) select(Number(e.code.slice(-1)) - 1)
  })
  window.addEventListener('keyup', (e) => w.keys.delete(e.code))
  let drag: null | { i: number; x: number; y: number; dist: number } = null
  canvas.addEventListener('pointerdown', (e) => {
    if (e.button !== 0 || locked()) return
    if (editing()) {
      menu()
      return
    }
    drag = { i: e.pointerId, x: e.clientX, y: e.clientY, dist: 0 }
    canvas.setPointerCapture(e.pointerId)
    canvas.focus({ preventScroll: true })
  })
  canvas.addEventListener('pointermove', (e) => {
    if (!drag || drag.i !== e.pointerId || locked()) return
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y
    drag.dist += Math.abs(dx) + Math.abs(dy)
    const amount = (e.pointerType === 'touch' ? 0.195 : 0.145) * w.sensitivity
    w.turn(dx * amount, -dy * amount)
    drag.x = e.clientX
    drag.y = e.clientY
    if (drag.dist > 3) {
      quiet()
      syncTour()
    }
  })
  canvas.addEventListener('pointerup', async (e) => {
    if (!drag || drag.i !== e.pointerId) return
    const click = drag.dist <= 3 && e.pointerType === 'mouse'
    drag = null
    if (click && !locked() && !w.tour) {
      if (!canvas.requestPointerLock) {
        tip('按住鼠标拖动，即可转动视角')
        return
      }
      try {
        await canvas.requestPointerLock()
      } catch {
        tip('按住鼠标拖动，即可转动视角')
      }
    }
  })
  canvas.addEventListener('pointercancel', () => (drag = null))
  document.addEventListener('pointerlockchange', () => {
    w.stop()
    if (locked()) {
      tip('按 Esc 释放光标')
      quiet()
    } else showHud(true)
  })
  document.addEventListener('mousemove', (e) => {
    if (!locked()) return
    if (Math.abs(e.movementX) > 400 || Math.abs(e.movementY) > 400) return
    w.turn(e.movementX * w.sensitivity * 0.105, -e.movementY * w.sensitivity * 0.105)
    if (!w.tour && body.classList.contains('touring')) syncTour()
  })
  const joy = byId('joy'),
    nub = byId('nub')
  let joystick = -1
  function stick(e: PointerEvent) {
    const box = joy.getBoundingClientRect()
    const dx = e.clientX - (box.x + box.width * 0.5),
      dy = e.clientY - (box.y + box.height * 0.5)
    const len = Math.max(1, Math.hypot(dx, dy) / 34)
    nub.style.transform = 'translate(' + dx / len + 'px,' + dy / len + 'px)'
    w.stickX = dx / len / 34
    w.stickY = -dy / len / 34
    w.take()
    syncTour()
  }
  joy.onpointerdown = (e) => {
    joystick = e.pointerId
    joy.setPointerCapture(joystick)
    stick(e)
  }
  joy.onpointermove = (e) => {
    if (e.pointerId === joystick) stick(e)
  }
  function release() {
    joystick = -1
    nub.style.transform = ''
    w.stickX = w.stickY = 0
  }
  joy.onpointerup = joy.onpointercancel = release
  window.addEventListener('blur', () => {
    w.stop()
    drag = null
    release()
  })
  document.addEventListener('visibilitychange', () => {
    lastTime = 0
    w.stop()
  })
  let timer = 0
  window.addEventListener('resize', () => {
    clearTimeout(timer)
    timer = window.setTimeout(() => g.resize(), 125)
  })
  function render(t: number) {
    const delta = lastTime ? Math.max(0.00001, (t - lastTime) / 1000) : 1 / 60
    const dt = Math.min(0.085, delta)
    lastTime = t
    const active = w.tour
    if (!editing()) w.tick(w.tour ? Math.min(0.24, delta) : dt)
    if (active !== w.tour) syncTour()
    if (w.tour) {
      if (document.activeElement !== input('scrub') || !input('scrub').matches(':active'))
        input('scrub').value = String(w.seconds)
      byId('stamp').textContent = '00:' + String(Math.floor(w.seconds)).padStart(2, '0')
    }
    const name = w.current >= 0 ? stops[w.current].name : w.area
    if (name !== byId('location').textContent) byId('location').textContent = name
    actor.render()
    g.draw(w.pose, dt, force)
    force = false
    frames++
    measure += delta
    if (measure > 0.6) {
      if (!byId('fps').hidden)
        byId('fps').textContent =
          Math.round(frames / measure) + ' FPS · ' + canvas.width + ' × ' + canvas.height
      frames = measure = 0
    }
    requestAnimationFrame(render)
  }
  if (new URL(location.href).searchParams.has('inspect'))
    Object.assign(window, { garden: g, walker: w, actor, selectPlace: select })
  render(performance.now())
  progress(100)
  await next()
  await next()
  body.classList.remove('boot')
  document.documentElement.dataset.ready = 'true'
  if (touch) tip('用左侧摇杆行走，滑动右侧调整视角', 3800)
}
start().catch(fail)
