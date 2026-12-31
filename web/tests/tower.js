// A whole building: every floor answers the mouse, the finger, the keyboard and its number.
;(async () => {
  const canvas = document.querySelector('#view')
  canvas.setPointerCapture = canvas.releasePointerCapture = () => {} // made-up pointers cannot be captured
  flat.renderer.setAnimationLoop(null)
  const failed = []
  const check = (is, what) => is || failed.push(what)
  const run = (seconds) => {
    for (let t = 0; t < seconds; t += 0.05) flat.tick(0.05)
  }
  const send = (type, x, y, pointerType = 'mouse') =>
    canvas.dispatchEvent(new PointerEvent(type, { clientX: x, clientY: y, pointerId: 7, pointerType, isPrimary: true, bubbles: true }))
  const tap = (x, y, kind) => (send('pointerdown', x, y, kind), send('pointerup', x, y, kind))
  /** Where the front of a floor is in the window. */
  const spotOf = ({ boxes, x }) => {
    const { min, max } = boxes[0]
    const p = min.clone().add(max).multiplyScalar(0.5).setZ(max.z).setX(x + 4).project(flat.camera)
    return [((p.x + 1) / 2) * innerWidth, ((1 - p.y) / 2) * innerHeight]
  }
  /** How yellow the picture is across the whole floor: trees may hide a part. */
  const bright = ([x, y]) => {
    const half = Math.min(x, innerWidth - x) * 0.5
    flat.renderer.render(flat.scene, flat.camera)
    const small = document.createElement('canvas')
    small.width = 64
    small.height = 4
    const pen = small.getContext('2d')
    const ratio = canvas.width / innerWidth
    pen.drawImage(canvas, (x - half) * ratio, (y - 6) * ratio, half * 2 * ratio, 12 * ratio, 0, 0, 64, 4)
    const { data } = pen.getImageData(0, 0, 64, 4)
    let sum = 0
    for (let i = 0; i < data.length; i += 4) sum += data[i] - data[i + 2]
    return sum / 256
  }
  const heading = () => document.querySelector('#card h2').textContent

  check(flat.floors.length === document.querySelectorAll('#floors button').length, 'a number for every floor')
  // from the front, so that nothing stands before a floor
  const front = () => {
    const { x } = flat.floors[0]
    const up = innerWidth < innerHeight ? 1.3 : 1
    flat.orbit.target.set(x, -10, 6)
    flat.camera.position.set(x, -13, 94 * up)
    run(0.1)
  }
  front()
  for (const floor of flat.floors) {
    const at = spotOf(floor)
    const before = bright(at)
    send('pointermove', ...at)
    run(0.5)
    check(flat.pointed === floor && heading() === floor.name, `floor ${floor.number} does not answer`)
    check(bright(at) > before + 8, `floor ${floor.number} does not light up`)
    check(document.querySelectorAll('#floors [aria-pressed=true]').length === 1, `floor ${floor.number}: its number`)
    const { left, right, top, bottom } = document.querySelector('#card').getBoundingClientRect()
    check(left >= 0 && top >= 0 && right <= innerWidth && bottom <= innerHeight, `floor ${floor.number}: the card leaves the window`)
  }
  send('pointermove', 3, 3)
  run(0.5)
  check(!flat.pointed && !document.body.classList.contains('pointing'), 'the sky points at a floor')

  // a click goes there, Escape comes back
  // every tower of a row: its button leads there, its floors answer, and no other tower lights up
  const names = [...document.querySelectorAll('#towers button')]
  check(names.length === (flat.blocks.length > 1 ? flat.blocks.length : 0), 'a button for every tower')
  for (const [i, button] of names.entries()) {
    button.click()
    run(2)
    check(button.getAttribute('aria-pressed') === 'true' && flat.floors === flat.blocks[i].floors, `${button.textContent}: not chosen`)
    check(Math.abs(flat.orbit.target.x - flat.blocks[i].x) < 6, `${button.textContent}: the camera is elsewhere`)
    front()
    const floor = flat.floors[4]
    send('pointermove', ...spotOf(floor))
    run(0.5)
    check(flat.pointed === floor && heading().startsWith(button.textContent), `${button.textContent}: its floor does not answer`)
    check(flat.glow[0].value.w === -flat.blocks[i].x, `${button.textContent}: another tower lights up`)
    send('pointermove', 3, 3)
    run(0.3)
  }
  front()

  const third = flat.floors.filter((floor) => !floor.flat).at(-3) // without a flat: into those goes visit.js
  tap(...spotOf(third))
  run(3)
  check(flat.chosen === third && heading() === third.name, 'a click does not choose')
  const near = flat.camera.position.length()
  dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
  run(3)
  check(!flat.chosen && flat.camera.position.distanceTo(flat.orbit.target) > 60, 'Escape does not come back')

  // a finger: first tap shows, second goes
  front()
  const middle = third
  const at = spotOf(middle)
  tap(...at, 'touch')
  run(0.5)
  check(flat.pointed === middle && !flat.chosen, 'the first tap should only show')
  tap(...at, 'touch')
  run(3)
  check(flat.chosen === middle, 'the second tap should go there')
  document.querySelector('#floors button').click()
  run(3)
  check(flat.chosen === flat.floors.at(-1), 'the highest number does not go there')

  // never below the street, whatever the view and the time
  for (const button of document.querySelectorAll('#views button')) {
    button.click()
    run(2.2)
    check(!flat.chosen && flat.camera.position.y > -29, `${button.textContent}: below the street`)
  }
  for (const button of document.querySelectorAll('#times button')) {
    button.click()
    run(6)
    check(button.getAttribute('aria-pressed') === 'true', button.textContent)
  }
  check(flat.day.height < -2, 'no night')

  const pageFits = document.documentElement.scrollWidth <= innerWidth
  check(pageFits, 'wider than the window')
  const groups = [...document.querySelectorAll('.group, #note')].map((group) => group.getBoundingClientRect())
  for (const [i, a] of groups.entries())
    for (const b of groups.slice(i + 1)) check(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top, 'buttons lie on each other')
  return JSON.stringify({ pass: !failed.length, failed: [...new Set(failed)], floors: flat.floors.length, near: Math.round(near) })
})()
