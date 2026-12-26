// Cupboards, fridge and televisions by a real click; lights at dusk; the sun comes from the right side; speed.
;(async () => {
  const F = flat,
    S = FLAT.scene,
    o = {},
    cv = document.querySelector('#view')
  F.renderer.setAnimationLoop(null)
  const draw = F.renderer.render.bind(F.renderer)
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
  const bad = []
  for (const q of S.openers) {
    const fr = /fridge|freezer/i.test(q.id),
      c = [q.hinge[0] + (q.along[0] * q.w) / 2, q.hinge[1] + (q.along[1] * q.w) / 2]
    let ok = 0
    for (const z of fr ? [/freezer/i.test(q.id) ? 1.45 : 0.8] : [1.4, 1.9])
      for (const d of [0.75, 1, 0.6, 1.3, 0.5, 0.4])
        for (const k of [0, 0.4, -0.4, 0.8, -0.8, 1.2, -1.2]) {
          const x = c[0] + q.out[0] * d + q.along[0] * k,
            y = c[1] + q.out[1] * d + q.along[1] * k
          if (ok || !F.free(x, y)) continue
          F.goTo(q.room)
          F.me.x = x
          F.me.y = y
          const m = F.moving[q.id],
            t = m.to
          F.me.yaw = Math.atan2(-(c[0] - x), -(c[1] - y))
          F.me.pitch = Math.atan2(z - 1.52, Math.hypot(c[0] - x, c[1] - y))
          go(1)
          F.camera.updateMatrixWorld()
          click()
          if (m.to !== t) {
            go(6)
            const op = m.t
            F.use(q.id, false)
            go(6)
            ok = op === 1 && m.t === 0
          }
        }
    if (!ok) bad.push(q.id)
  }
  o.openers = S.openers.length
  o.openersFailed = bad
  o.tvs = Object.keys(F.screens)
  for (const r in F.screens) F.tellyOn(r)
  o.tvOn = Object.values(F.screens).every((s) => s.visible)
  for (const r in F.screens) F.tellyOn(r)
  document.querySelector('#allOff').click()
  document.querySelector('#auto').checked = true
  F.setTime({ y: 2026, m: 12, d: 25, h: 15 })
  F.setTime({ h: 20 })
  const a = Object.values(F.on).filter(Boolean).length
  F.setTime({ h: 12 })
  const b = Object.values(F.on).filter(Boolean).length
  o.dusk = a === Object.keys(S.rooms).length && b === 0
  document.querySelector('#auto').checked = false
  // the sun, turned into plan directions, must agree with its own bearing for the direction shown in the menu
  F.setTime({ h: 9 })
  const face = +document.querySelector('#face').value + S.faces.off,
    want = ((F.day.az - face) * Math.PI) / 180
  o.sunRight =
    Math.abs(F.day.dir.x / Math.cos((F.day.el * Math.PI) / 180) + Math.sin(want)) < 0.01 &&
    Math.abs(F.day.dir.z / Math.cos((F.day.el * Math.PI) / 180) - Math.cos(want)) < 0.01
  F.renderer.render = draw
  const g = F.renderer.getContext(),
    px = new Uint8Array(4)
  F.goTo(S.entry)
  go(3)
  const run = (n) => {
    for (let i = 0; i < n; i++) {
      F.me.yaw += 0.2
      F.flip(S.entry)
      F.tick(0.016)
    }
    g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px)
  }
  run(31)
  const t = performance.now()
  run(31)
  o.msPerFrame = +((performance.now() - t) / 31).toFixed(1)
  o.pass = !bad.length && o.tvOn && o.dusk && o.sunRight
  return JSON.stringify(o)
})()
