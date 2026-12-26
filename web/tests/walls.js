// 1200 random pushes from every room: nobody may end up inside a wall or outside the flat.
;(async () => {
  const F = flat,
    S = FLAT.scene,
    [a0, b0, a1, b1] = S.box
  F.renderer.setAnimationLoop(null)
  F.renderer.render = () => {}
  F.use('Entrance', false)
  for (let i = 0; i < 8; i++) F.tick(0.2)
  let out = 0,
    n = 0
  for (const r of Object.keys(S.rooms)) {
    F.goTo(r)
    if (F.inRoom(F.me.x, F.me.y) !== r) out++
    for (let i = 0; i < 1200; i++) {
      const a = Math.random() * 6.28
      for (let k = 0; k < 3; k++) {
        F.step(Math.cos(a) * 0.3, Math.sin(a) * 0.3)
        n++
      }
      if (
        F.me.x < a0 - 0.1 ||
        F.me.x > a1 + 0.1 ||
        F.me.y < b0 - 0.1 ||
        F.me.y > b1 + 0.1 ||
        !F.free(F.me.x, F.me.y)
      )
        out++
    }
  }
  return JSON.stringify({ pass: !out, pushes: n, escapes: out })
})()
