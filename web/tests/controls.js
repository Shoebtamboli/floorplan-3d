// Keyboard, mouse and joystick, the way a visitor uses them.
;(() => {
  const { me, state, isOn } = flat
  const { entry } = FLAT.scene
  const $ = (selector) => document.querySelector(selector)
  const canvas = $('#view')
  const pad = $('#stick')
  takeOver({ draw: false })
  pad.setPointerCapture = () => {}

  const sendKey = (type, code) =>
    document.body.dispatchEvent(new KeyboardEvent(type, { code, bubbles: true }))
  const hold = (code, frames) => {
    sendKey('keydown', code)
    runFrames(frames, 0.05)
    sendKey('keyup', code)
  }
  const point = (element, type, x, y) =>
    element.dispatchEvent(
      new PointerEvent(type, { clientX: x, clientY: y, pointerId: 1, pointerType: 'mouse', bubbles: true }),
    )
  const distanceFrom = ({ x, y }) => Math.hypot(me.x - x, me.y - y)

  /** Go to the entry, do something, and tell how far that took you. */
  function distanceWalked(action) {
    flat.goTo(entry)
    const start = { ...me }
    action()
    return distanceFrom(start)
  }

  const checks = {
    walksWithKeys: distanceWalked(() => hold('KeyW', 10)) > 0.5,
    walksBackWithKeys: distanceWalked(() => hold('ArrowDown', 4)) > 0.1,
    turnsWithKeys: (() => {
      const before = me.yaw
      hold('ArrowLeft', 10)
      return Math.abs(me.yaw - before - 0.85) < 0.01
    })(),
    switchesWithL: (() => {
      flat.goTo(entry)
      const before = isOn[entry]
      hold('KeyL', 1)
      return isOn[entry] !== before
    })(),
    looksByDragging: (() => {
      const before = me.yaw
      point(canvas, 'pointerdown', 300, 300)
      point(canvas, 'pointermove', 400, 300)
      point(canvas, 'pointerup', 400, 300)
      return Math.abs(me.yaw - before - 0.42) < 0.01
    })(),
    walksToAClick: (() => {
      flat.goTo(entry)
      me.pitch = -0.9
      runFrames(1)
      flat.camera.updateMatrixWorld()
      clickAhead()
      if (!state.goal) return false
      const goal = { ...state.goal }
      runFrames(80, 0.05)
      return state.goal === null && distanceFrom(goal) < 0.1
    })(),
    walksWithJoystick:
      distanceWalked(() => {
        pad.style.display = 'block' // only shown on phones
        const box = pad.getBoundingClientRect()
        const middle = { x: box.left + box.width / 2, y: box.top + box.height / 2 }
        point(pad, 'pointerdown', middle.x, middle.y - 44)
        runFrames(10, 0.05)
        point(pad, 'pointerup', middle.x, middle.y)
      }) > 0.5,
    opensDoorWithE: (() => {
      const { id } = FLAT.scene.doors.find(({ z = 0, rooms }) => z === 0 && rooms.includes(entry))
      const door = flat.movables[id]
      standAt(entry, ...freeSpotNear(door))
      me.pitch = 1.2 // look at the ceiling: then the nearest door counts
      runFrames(1)
      flat.camera.updateMatrixWorld()
      const doors = Object.values(flat.movables).filter(({ isDoor }) => isDoor)
      const before = doors.map(({ target }) => target).join()
      hold('KeyE', 1)
      return doors.map(({ target }) => target).join() !== before
    })(),
    playsTheDay: (() => {
      const before = $('#now').textContent
      $('#play').click()
      runFrames(20, 0.1)
      $('#play').click()
      return $('#now').textContent !== before && !state.playing
    })(),
    turnsTheSun: (() => {
      const before = state.facing
      $('#face').value = (Number($('#face').value) + 90) % 360
      $('#face').dispatchEvent(new Event('change'))
      return state.facing !== before
    })(),
  }

  function freeSpotNear({ hinge }) {
    for (let distance = 0.4; distance < 1.5; distance += 0.1)
      for (let angle = 0; angle < Math.PI * 2; angle += 0.2) {
        const spot = [hinge[0] + Math.cos(angle) * distance, hinge[1] + Math.sin(angle) * distance]
        if (flat.roomAt(...spot) === entry && flat.isFree(...spot)) return spot
      }
    return [me.x, me.y]
  }

  const failed = Object.keys(checks).filter((name) => !checks[name])
  return JSON.stringify({ pass: !failed.length, checks: Object.keys(checks).length, failed })
})()
