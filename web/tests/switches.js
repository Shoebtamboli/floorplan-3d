// Every light switch by a real click on it, every door open and shut.
;(async () => {
  const F = flat,
    S = FLAT.scene,
    o = {},
    cv = document.querySelector('#view')
  F.renderer.setAnimationLoop(null)
  F.renderer.render = () => {}
  cv.setPointerCapture = () => {}
  const go = (n, d = 0.2) => {
    for (let i = 0; i < n; i++) F.tick(d)
  }
  const click = () => {
    for (const t of ['pointerdown', 'pointerup'])
      cv.dispatchEvent(
        new PointerEvent(t, {
          clientX: innerWidth / 2,
          clientY: innerHeight / 2,
          pointerId: 1,
          pointerType: 'mouse',
          bubbles: true,
          button: 0,
        }),
      )
  }
  const aim = (x, y, z) => {
    F.me.yaw = Math.atan2(-(x - F.me.x), -(y - F.me.y))
    F.me.pitch = Math.atan2(z - 1.52, Math.hypot(x - F.me.x, y - F.me.y))
    go(1, 0.05)
    F.camera.updateMatrixWorld()
    click()
  }
  const badS = []
  for (const r of Object.keys(S.rooms)) {
    const p = S.switch[r]
    if (!p) {
      badS.push(r + ' has none')
      continue
    }
    let ok = 0
    for (let q = 0.35; q < 2.4 && !ok; q += 0.25)
      for (let a = 0; a < 6.28 && !ok; a += 0.39) {
        const x = p[0] + Math.cos(a) * q,
          y = p[1] + Math.sin(a) * q
        if (F.inRoom(x, y) !== r || !F.free(x, y)) continue
        F.goTo(r)
        F.me.x = x
        F.me.y = y
        const b = F.on[r]
        aim(p[0], p[1], p[2])
        if (F.on[r] !== b) {
          aim(p[0], p[1], p[2])
          ok = F.on[r] === b
        }
      }
    if (!ok) badS.push(r)
  }
  const living = Object.keys(S.types).find((r) => S.types[r] === 'living') || S.entry,
    badD = []
  for (const d of S.doors) {
    F.goTo(living)
    F.use(d.id, false)
    go(8)
    const c = F.moving[d.id].t
    F.use(d.id, true)
    go(8)
    if (c !== 1 || F.moving[d.id].t !== 0) badD.push(d.id)
  }
  return JSON.stringify({
    pass: !badS.length && !badD.length,
    switches: Object.keys(S.switch).length,
    switchesFailed: badS,
    doors: S.doors.length,
    doorsFailed: badD,
  })
})()
