// The view outside: the traffic goes on while you can see a window, rests when you cannot, and is cheap enough to draw.
;(() => {
  if (FLAT.house) return JSON.stringify({ pass: true, note: 'a house shows its own street' })
  takeOver({ draw: true })
  const failed = []
  const check = (is, what) => is || failed.push(what)
  const { state, clock } = { state: flat.state, clock: flat.traffic }
  const [room, , , , , outX, outY] = FLAT.scene.glass.find(([name]) => /living/.test(FLAT.scene.types[name])) || FLAT.scene.glass[0]
  const goesOn = () => {
    const before = clock.value
    runFrames(30, 1 / 60)
    return clock.value > before
  }

  flat.goTo(room)
  flat.me.yaw = Math.atan2(-outX, -outY)
  flat.me.pitch = 0
  runFrames(4)
  check(goesOn(), 'stands still in front of the window')
  state.framesToDraw = 0
  runFrames(1, 1 / 60)
  runFrames(1, 1 / 60)
  check(flat.renderer.info.render.triangles > 0, 'draws nothing')
  // a place and a direction from which no window is in sight
  const { nb, glass } = FLAT.scene
  const blind = Object.keys(nb).flatMap((name) => Array.from({ length: 16 }, (_, i) => [name, (i * Math.PI) / 8])).find(([name, yaw]) =>
    glass.every(([other, , , , , x, y]) => ![name, ...nb[name]].includes(other) || -Math.sin(yaw) * x - Math.cos(yaw) * y < -0.4))
  if (blind) {
    flat.goTo(blind[0])
    flat.me.yaw = blind[1]
    runFrames(4)
    check(!goesOn(), `goes on without a window in sight: ${blind[0]}`)
  }
  flat.goTo(room)
  flat.me.yaw = Math.atan2(-outX, -outY)

  // the time for a picture, with the graphics chip made to finish each one
  flat.setTime({ year: 2026, month: 12, day: 25, hour: 18.4 })
  runFrames(5)
  const gl = flat.renderer.getContext()
  const pixel = new Uint8Array(4)
  const from = performance.now()
  for (let i = 0; i < 40; i++) {
    state.framesToDraw = 1
    flat.tick(1 / 60)
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel)
  }
  const msPerFrame = Math.round((performance.now() - from) / 4) / 10
  check(msPerFrame < 33, 'too slow for 30 pictures a second')

  document.querySelector('#modeBtn').click()
  runFrames(3)
  check(!goesOn(), 'goes on in the view from above')
  return JSON.stringify({ pass: !failed.length, failed, msPerFrame, blind: blind?.[0] })
})()
