// phone.mjs puts this into the page it serves. The phone waits for the opening, looks around in every room, empties
// the flat and brings it back, and sends what it measured: about a minute. Leave the page in front meanwhile.
;(() => {
  const answers = { errors: [], speed: {} }
  addEventListener('error', ({ message }) => answers.errors.push(String(message)))
  addEventListener('unhandledrejection', ({ reason }) => answers.errors.push(String(reason)))
  const now = () => Math.round(performance.now())
  const pause = (milliseconds) => new Promise((done) => setTimeout(done, milliseconds))
  const until = async (is, limit = 90_000) => {
    for (const from = now(); !is(); await pause(50)) if (now() - from > limit) return false
    return true
  }

  /** Pictures a second while `move` runs every frame, and the longest wait for one. */
  async function speed(name, seconds, move = () => {}) {
    const waits = []
    let last = performance.now()
    for (const end = last + seconds * 1000; last < end; ) {
      const time = await new Promise(requestAnimationFrame)
      waits.push(time - last)
      last = time
      move(waits.length)
      flat.state.framesToDraw = 3
    }
    waits.splice(0, 2) // on the way here
    waits.sort((a, b) => a - b)
    const average = waits.reduce((sum, wait) => sum + wait, 0) / waits.length
    answers.speed[name] = {
      perSecond: Math.round(1000 / average),
      slowTenth: Math.round(waits[Math.floor(waits.length * 0.9)]), // milliseconds
      longest: Math.round(waits.at(-1)),
      pixels: +flat.renderer.getPixelRatio().toFixed(2),
    }
  }

  const pictures = []
  function takePicture() {
    flat.state.framesToDraw = 1
    flat.tick(0)
    pictures.push(flat.renderer.domElement.toDataURL('image/jpeg', 0.8))
  }

  async function run() {
    await until(() => document.body?.classList.contains('ready'), 180_000)
    answers.startsAfter = now()
    const [visit] = performance.getEntriesByType('navigation')
    answers.received = Math.round(visit?.responseEnd || 0) // 0: the last of it is still on its way
    answers.firstWords = Math.round(performance.getEntriesByName('first-contentful-paint')[0]?.startTime || 0)

    const note = document.createElement('div')
    note.style.cssText =
      'position:fixed;left:12px;right:12px;bottom:24px;z-index:99;padding:14px;border-radius:12px;background:#ffc27a;color:#111;font:600 16px system-ui;text-align:center;pointer-events:none'
    note.textContent = 'Testing for about a minute. Please leave this page open.'
    document.body.append(note)

    const gl = flat.renderer.getContext()
    gl.canvas.addEventListener('webglcontextlost', () => answers.errors.push('the graphics card gave up'))
    const card = gl.getExtension('WEBGL_debug_renderer_info')
    Object.assign(answers, {
      device: navigator.userAgent,
      card: card ? gl.getParameter(card.UNMASKED_RENDERER_WEBGL) : '',
      screen: [innerWidth, innerHeight, devicePixelRatio],
      cores: navigator.hardwareConcurrency,
    })

    await speed('opening', 7)
    flat.opening.end()
    const { rooms, types } = FLAT.scene
    for (const room of Object.keys(rooms)) {
      flat.goTo(room)
      await speed(room, 2.5, () => (flat.me.yaw += 0.03))
      if (['living', 'kitchen', 'master'].includes(types[room])) {
        flat.goTo(room)
        takePicture()
      }
    }
    flat.setMode('top')
    await speed('from above', 2)
    takePicture()
    flat.setMode('walk')
    flat.goTo(FLAT.scene.entry)
    if (FLAT.empty) {
      let from = now()
      await flat.setEmpty(true)
      answers.emptyAfter = now() - from
      await speed('empty', 2.5, () => (flat.me.yaw += 0.03))
      flat.goTo(FLAT.scene.entry)
      takePicture()
      from = now()
      await flat.setEmpty(false)
      answers.fullAfter = now() - from
    }
    await speed('living, 10 seconds', 10)
    answers.finished = now()
    note.textContent = 'Sending…'
    await fetch('/report', { method: 'POST', body: JSON.stringify({ ...answers, pictures }) })
    note.textContent = 'Done, thank you! Now walk around and see how it feels.'
    setTimeout(() => note.remove(), 6000)
  }
  run().catch((error) => {
    answers.errors.push(String(error))
    fetch('/report', { method: 'POST', body: JSON.stringify({ ...answers, pictures }) })
  })
})()
