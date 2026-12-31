// From a floor of the building into the flat and back. The flat is a page of its own in a frame: ask it what it shows.
;(async () => {
  const failed = []
  const check = (is, what) => is || failed.push(what)
  const until = async (is, seconds = 40) => {
    for (const end = performance.now() + seconds * 1000; performance.now() < end; await new Promise((done) => setTimeout(done, 50))) if (is()) return true
    return false
  }
  const all = flat.blocks.flatMap(({ floors }) => floors)
  const withFlat = all.filter((floor) => floor.flat)
  const without = all.filter((floor) => !floor.flat)
  if (!withFlat.length) return JSON.stringify({ pass: true, note: 'no flat to walk into' })
  const seconds = {}
  const seen = []

  for (const floor of [withFlat.at(-1), withFlat[0]]) {
    let told = 0
    const listen = ({ data }) => data?.flat === 'ready' && told++
    addEventListener('message', listen)
    const from = performance.now()
    document.querySelector(`#towers [data-tower="${floor.index}"]`)?.click()
    document.querySelector(`#floors [data-floor="${floor.number}"]`).click()
    check(document.body.classList.contains('visiting'), `floor ${floor.number}: does not set out`)
    check(await until(() => flat.visit?.isInside), `floor ${floor.number}: does not arrive`)
    seconds[floor.name] = +((performance.now() - from) / 1000).toFixed(1)
    const frame = document.querySelector('iframe')
    check(await until(() => getComputedStyle(document.querySelector('#view')).opacity === '0', 5), 'the building lies over the flat')
    const inside = window.insideOf ? window.insideOf(frame) : frame.contentWindow.flat // a page from a file may not look
    if (inside) {
      const { me, state, roomAt } = inside
      await until(() => state.room, 5)
      seen.push([floor.name, inside.ground, roomAt(me.x, me.y)])
      check(inside.tower.x === floor.x, `${floor.name}: in another tower`)
      check(Math.abs(-inside.ground - floor.z[0]) < 0.01, `floor ${floor.number}: another height, ${inside.ground}`)
      check(state.room === 'Living', `floor ${floor.number}: in ${state.room}`)
      check(Math.abs(inside.hour() - flat.hour()) < 0.02, `floor ${floor.number}: another time of day`)
      const { left, top, right, bottom, width } = frame.contentDocument.querySelector('#leave').getBoundingClientRect()
      check(width && left >= 0 && top >= 0 && right <= innerWidth && bottom <= innerHeight, 'the way back is not on the screen')
      const others = [...frame.contentDocument.querySelectorAll('.pill, #hint')].filter((one) => one.id !== 'leave' && one.getBoundingClientRect().width)
      for (const other of others) {
        const b = other.getBoundingClientRect()
        check(right <= b.left || b.right <= left || bottom <= b.top || b.bottom <= top, `the way back lies on ${other.id}`)
      }
      // you turn round to the balcony, where the plan has its lower edge
      check(await until(() => Math.cos(me.yaw) < -0.98, 20), `floor ${floor.number}: not at the window`)
      frame.contentDocument.querySelector('#leave').click()
    } else {
      frame.contentWindow.postMessage({ tower: 'shown' }, '*')
      dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    }
    check(await until(() => !document.querySelector('iframe'), 5), 'the flat stays open')
    check(!flat.visit && !document.body.classList.contains('inside'), 'not back at the building')
    check(told === 1, 'the flat said it was ready more than once')
    await new Promise((done) => setTimeout(done, 2600))
    check(flat.camera.position.distanceTo(flat.orbit.target) > 45, 'the camera stays at the balcony')
    removeEventListener('message', listen)
  }

  // changing your mind on the way
  flat.choose(withFlat[1])
  await new Promise((done) => setTimeout(done, 400))
  dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
  await new Promise((done) => setTimeout(done, 3500))
  check(!flat.visit && !document.querySelector('iframe') && !document.body.classList.contains('visiting'), 'cannot turn back on the way')
  if (without.length) {
    flat.choose(without[0])
    check(!flat.visit && flat.chosen === without[0], 'a floor without a plan should only come closer')
  }
  return JSON.stringify({ pass: !failed.length, failed: [...new Set(failed)], seconds, seen })
})()
