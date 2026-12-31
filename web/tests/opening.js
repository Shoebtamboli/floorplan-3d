// The opening: from the plan into the living room without going through a wall, and any tap leads straight to its end.
;(() => {
  const { state, isOn, me, camera } = flat
  takeOver({ draw: false })
  if (FLAT.house) {
    flat.opening.start()
    return JSON.stringify({ pass: !flat.opening.isOpening(), note: 'a house opens outside' })
  }
  const failed = []
  const check = (is, what) => is || failed.push(what)
  const { rooms, types, H, glass } = FLAT.scene
  const living = Object.keys(rooms).find((room) => types[room] === 'living')
  const halls = Object.keys(rooms).filter((room) => ['living', 'dining'].includes(types[room]))
  const isIn = (x, y, names) => names.some((name) => rooms[name].some(([x0, y0, x1, y1]) => x > x0 && x < x1 && y > y0 && y < y1))
  const canvas = document.querySelector('#view')
  const lamps = JSON.stringify(isOn)
  const isOver = (name) => {
    check(!flat.opening.isOpening() && !document.body.classList.contains('opening'), `${name}: is not over`)
    check(state.mode === 'walk' && camera.near < 0.05, `${name}: you do not stand in the room`)
    check(JSON.stringify(isOn) === lamps, `${name}: other lamps than before`)
    check(isIn(me.x, me.y, halls) && flat.isFree(me.x, me.y), `${name}: no place to stand`)
    const out = glass.filter(([room]) => room === living)
    check(!out.length || out.some(([, , , , , x, y]) => -Math.sin(me.yaw) * x - Math.cos(me.yaw) * y > 0.7), `${name}: not before a window`)
  }

  const from = performance.now()
  flat.opening.start()
  const getReady = Math.round(performance.now() - from)
  check(flat.opening.isOpening(), 'does not start')
  let seconds = 0
  let jump = 0
  const last = camera.position.clone()
  for (; flat.opening.isOpening() && seconds < 20; seconds += 1 / 60) {
    flat.tick(1 / 60)
    const { x, y, z } = camera.position
    if (y < H && !isIn(x, z, halls)) check(false, 'comes down through a wall')
    if (y < H) jump = Math.max(jump, last.distanceTo(camera.position))
    last.copy(camera.position)
  }
  check(seconds > 4 && seconds < 10, `takes ${seconds.toFixed(1)} seconds`)
  check(jump < 0.15, `jumps ${jump.toFixed(2)} m`)
  isOver('to the end')
  const end = [me.x, me.y, me.yaw].join()

  for (const [name, time, act] of [
    ['a tap on the plan', 0.5, () => canvas.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, pointerId: 1, clientX: 300, clientY: 300 }))],
    ['a key on the way down', 5, () => dispatchEvent(new KeyboardEvent('keydown', { code: 'Space', bubbles: true, cancelable: true }))],
  ]) {
    flat.opening.start()
    runFrames(Math.round(time * 20), 0.05)
    check(flat.opening.isOpening(), `${name}: over too early`)
    act()
    isOver(name)
    check([me.x, me.y, me.yaw].join() === end, `${name}: ends somewhere else`)
  }
  runFrames(3)
  check(state.room === living || types[state.room] === 'dining', 'does not know where it is')
  return JSON.stringify({ pass: !failed.length, failed: [...new Set(failed)], seconds: +seconds.toFixed(1), getReady, stands: end })
})()
