// Helpers for the tests. hidden.mjs loads this file before every test script.
{
  const EYE_HEIGHT = 1.52
  const canvas = document.querySelector('#view')
  flat.opening.end() // every test starts inside

  /** The test turns the pages itself: no frames in between, and nothing drawn unless asked for. */
  const takeOver = ({ draw }) => {
    if (flat.state.mode === 'outside') {
      flat.enter() // a house opens outside
      flat.tick(0)
    }
    flat.renderer.setAnimationLoop(null)
    canvas.setPointerCapture = () => {} // made-up clicks have no real pointer to capture
    if (!draw) flat.renderer.render = () => {}
  }

  const runFrames = (count, seconds = 0.2) => {
    for (let i = 0; i < count; i++) flat.tick(seconds)
  }

  const standAt = (room, x, y) => {
    flat.goTo(room)
    flat.me.x = x
    flat.me.y = y
  }

  const lookAt = (x, y, height) => {
    const dx = x - flat.me.x
    const dy = y - flat.me.y
    flat.me.yaw = Math.atan2(-dx, -dy)
    flat.me.pitch = Math.atan2(height - flat.me.z - EYE_HEIGHT, Math.hypot(dx, dy))
    runFrames(1)
    flat.camera.updateMatrixWorld()
  }

  /** A real click in the middle of the picture, on what you look at. */
  const clickAhead = () => {
    for (const type of ['pointerdown', 'pointerup'])
      canvas.dispatchEvent(
        new PointerEvent(type, {
          clientX: innerWidth / 2,
          clientY: innerHeight / 2,
          pointerId: 1,
          pointerType: 'mouse',
          bubbles: true,
        }),
      )
  }

  /** Every room from its landing spot, four pictures to a row, over the whole window. */
  const pictureRooms = ({ hour, lamps }) => {
    const WIDTH = 640
    const HEIGHT = 380
    const COLUMNS = 4
    const rooms = Object.keys(FLAT.scene.rooms)

    const sheet = document.createElement('canvas')
    sheet.width = WIDTH * COLUMNS
    sheet.height = HEIGHT * Math.ceil(rooms.length / COLUMNS)
    sheet.style.cssText =
      'position:fixed;inset:0;z-index:99;width:100%;height:100%;object-fit:contain;background:#000'
    const pen = sheet.getContext('2d')
    pen.fillStyle = '#f0f'
    pen.font = '20px sans-serif'

    takeOver({ draw: true })
    for (const room of rooms) flat.flipSwitch(room, lamps)
    flat.setTime({ year: 2026, month: 12, day: 25, hour })
    rooms.forEach((room, i) => {
      const left = (i % COLUMNS) * WIDTH
      const top = Math.floor(i / COLUMNS) * HEIGHT
      flat.goTo(room)
      runFrames(5, 0.5) // let the eyes adjust
      runFrames(1, 0)
      pen.drawImage(flat.renderer.domElement, left, top, WIDTH, HEIGHT)
      pen.fillText(`${room} ${hour}`, left + 10, top + 24)
    })
    document.body.append(sheet)
    return `${rooms.length} rooms`
  }

  Object.assign(window, { takeOver, runFrames, standAt, lookAt, clickAhead, pictureRooms })
}
