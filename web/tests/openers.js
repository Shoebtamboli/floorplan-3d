// Cupboards and the fridge by a real click, televisions, lamps at dusk, the side the sun comes from, and speed.
;(() => {
  const { scene } = FLAT
  const { renderer, televisions, movables, day } = flat
  const $ = (selector) => document.querySelector(selector)
  const drawPicture = renderer.render.bind(renderer)
  takeOver({ draw: false })

  // ---------------------------------------------------------------- cupboards and fridge

  function heightsToTry(id) {
    if (/freezer/i.test(id)) return [1.45]
    if (/fridge/i.test(id)) return [0.8]
    return [1.4, 1.9]
  }

  /** Does a click open it, from somewhere in front of it, and does it shut again? */
  function openerWorks({ id, room, hinge, along, out, w: width }) {
    const opener = movables[id]
    flat.goTo(room) // isFree asks about the floor you are on
    const middleX = hinge[0] + (along[0] * width) / 2
    const middleY = hinge[1] + (along[1] * width) / 2
    for (const height of heightsToTry(id))
      for (const distance of [0.75, 1, 0.6, 1.3, 0.5, 0.4])
        for (const aside of [0, 0.4, -0.4, 0.8, -0.8, 1.2, -1.2]) {
          const x = middleX + out[0] * distance + along[0] * aside
          const y = middleY + out[1] * distance + along[1] * aside
          if (!flat.isFree(x, y)) continue

          const before = opener.target
          standAt(room, x, y)
          lookAt(middleX, middleY, height + flat.me.z)
          clickAhead()
          if (opener.target === before) continue
          runFrames(6)
          const didOpen = opener.moved === 1
          flat.openOrShut(id, false)
          runFrames(6)
          if (didOpen && opener.moved === 0) return true
        }
    return false
  }

  // ---------------------------------------------------------------- televisions

  function televisionsWork() {
    const rooms = Object.keys(televisions)
    for (const room of rooms) flat.switchTelevision(room)
    const allShow = rooms.every((room) => televisions[room].visible)
    for (const room of rooms) flat.switchTelevision(room)
    return allShow && rooms.every((room) => !televisions[room].visible)
  }

  // ---------------------------------------------------------------- the clock

  const lampsOn = () => Object.values(flat.isOn).filter(Boolean).length

  function duskWorks() {
    $('#allOff').click()
    $('#auto').checked = true
    flat.setTime({ year: 2026, month: 12, day: 25, hour: 15 })
    flat.setTime({ hour: 20 })
    const atNight = lampsOn()
    flat.setTime({ hour: 12 })
    const atNoon = lampsOn()
    $('#auto').checked = false
    return atNight === Object.keys(scene.rooms).length && atNoon === 0
  }

  /** The sun on the plan must agree with its compass bearing and the direction shown in the menu. */
  function sunIsOnTheRightSide() {
    flat.setTime({ hour: 9 })
    const facing = Number($('#face').value) + scene.faces.off
    const angle = ((day.bearing - facing) * Math.PI) / 180
    const flatLength = Math.cos((day.height * Math.PI) / 180)
    const { x, z } = day.sunDirection.value
    return (
      Math.abs(x / flatLength + Math.sin(angle)) < 0.01 && Math.abs(z / flatLength - Math.cos(angle)) < 0.01
    )
  }

  // ---------------------------------------------------------------- speed

  function drawFrames(count) {
    for (let i = 0; i < count; i++) {
      flat.me.yaw += 0.2
      flat.flipSwitch(scene.entry)
      flat.tick(0.016)
    }
    // reading a pixel waits until the graphics card is done
    const gl = renderer.getContext()
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4))
  }

  function millisecondsPerFrame() {
    const FRAMES = 31
    renderer.render = drawPicture
    flat.goTo(scene.entry)
    runFrames(3)
    drawFrames(FRAMES) // to warm up
    const start = performance.now()
    drawFrames(FRAMES)
    return Number(((performance.now() - start) / FRAMES).toFixed(1))
  }

  const openersFailed = scene.openers.filter((opener) => !openerWorks(opener)).map(({ id }) => id)
  const tvOn = televisionsWork()
  const dusk = duskWorks()
  const sunRight = sunIsOnTheRightSide()
  return JSON.stringify({
    pass: !openersFailed.length && tvOn && dusk && sunRight,
    openers: scene.openers.length,
    openersFailed,
    tvs: Object.keys(televisions),
    tvOn,
    dusk,
    sunRight,
    msPerFrame: millisecondsPerFrame(),
  })
})()
