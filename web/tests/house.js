// A house: in from the parking, up the stairs, every floor level, the views and the compass. A flat passes at once.
;(() => {
  if (!FLAT.house) return JSON.stringify({ pass: true, house: false })
  const { me } = flat
  const { stairs, start } = FLAT.scene
  const { ground } = FLAT.house
  const failed = []
  const check = (name, isRight) => isRight || failed.push(name)

  // ---------------------------------------------------------------- outside
  const near = (a, b) => Math.abs(((a - b + 540) % 360) - 180) < 12
  check('opensOutside', flat.state.mode === 'outside')
  const facing = Number(document.querySelector('#face').value) + FLAT.scene.faces.off
  for (const [view, turn] of [['front', 180], ['above', 180]]) {
    flat.view(view, 0)
    flat.camera.updateMatrixWorld()
    check(`compass ${view}`, near(flat.heading(), facing + turn))
  }

  // ---------------------------------------------------------------- on foot
  takeOver({ draw: false })
  runFrames(8)
  check('landsInTheParking', Math.abs(me.z - ground.floor.level) < 0.01)

  function walkTo(x, y) {
    let stuck = 0
    while (Math.hypot(x - me.x, y - me.y) > 0.12 && stuck < 25) {
      const distance = Math.hypot(x - me.x, y - me.y)
      const moved = flat.step(((x - me.x) / distance) * 0.06, ((y - me.y) / distance) * 0.06)
      stuck = moved < 0.006 ? stuck + 1 : 0
    }
    return stuck < 25
  }
  const [x0, x1, x2, x3] = stairs.x
  const [y0, y1, y2, y3] = stairs.y
  const [left, right] = [(x0 + x1) / 2, (x2 + x3) / 2]
  const [landing, back] = [(y0 + y1) / 2, (y2 + y3) / 2]
  const middle = (y1 + y2) / 2
  const up = [[left, landing], [left, middle], [left + 0.1, back], [right, back], [right, middle], [right, landing]]

  const door = flat.movables.Entrance
  flat.openOrShut('Entrance', false)
  runFrames(8)
  check('shutDoorStopsYou', !walkTo(left, landing))
  flat.goTo(FLAT.scene.entry)
  flat.enter()
  runFrames(8)
  check('doorOpens', door.moved === 0)
  check('throughTheDoor', walkTo(left, landing) && Math.abs(me.z - stairs.landings[0]) < 0.01)
  for (let floor = 1; floor < stairs.landings.length; floor++) {
    check(`upTo ${floor}`, up.every(([x, y]) => walkTo(x, y)) && Math.abs(me.z - stairs.landings[floor]) < 0.01)
    if (floor < stairs.landings.length - 1) walkTo(left, landing)
  }
  for (let floor = stairs.landings.length - 2; floor >= 0; floor--) {
    check(`downTo ${floor}`, [...up].reverse().every(([x, y]) => walkTo(x, y)) && Math.abs(me.z - stairs.landings[floor]) < 0.01)
    if (floor > 0) walkTo(right, landing)
  }

  // ---------------------------------------------------------------- out of the stairs into every floor, by its door
  const upper = (FLAT.scene.floors || []).slice(1)
  const waysIn = upper.flatMap((floor) =>
    FLAT.scene.doors.filter((d) => d.rooms.includes(stairs.room) && d.z === floor.level).map((door) => ({ floor, door })),
  )
  check('every upper floor has a way in', upper.every((floor) => floor.ways.length))
  // a glass door stands open: out and back
  for (const floor of upper.filter((floor) => !waysIn.some((way) => way.floor === floor))) {
    const [[wx0, wy0, wx1, wy1]] = floor.ways
    const isOutside = () => flat.roomAt(me.x, me.y) === floor.rooms[0]
    flat.goTo(floor.rooms[0])
    let isOut = 0
    for (let i = 1; i < 12; i++) {
      Object.assign(me, { x: wx0 + ((wx1 - wx0) * i) / 12, y: landing, z: floor.level })
      if (walkTo(me.x, wy1 > landing ? wy1 + 0.5 : wy0 - 0.5) && isOutside()) {
        const back = walkTo(me.x, landing)
        if (back && Math.abs(me.z - floor.level) < 0.01) isOut++
      }
    }
    check(`out to ${floor.name}`, isOut > 2)
  }
  for (const { floor, door } of waysIn) {
    const { hinge, closed, w, rooms, id, alongX } = door
    const at = [hinge[0] + (closed[0] * w) / 2, hinge[1] + (closed[1] * w) / 2]
    const [first] = rooms.filter((room) => room !== stairs.room)
    // the way through it, away from the middle of the landing
    const out = alongX ? [0, Math.sign(at[1] - landing)] : [Math.sign(at[0] - (x0 + x3) / 2), 0]
    const past = (far, aside = 0) => [at[0] + out[0] * far + out[1] * aside, at[1] + out[1] * far + out[0] * aside]
    const goToLanding = () => {
      flat.goTo(first)
      Object.assign(me, { x: alongX ? at[0] : left, y: landing, z: floor.level })
      flat.tick(0)
    }
    goToLanding()
    flat.openOrShut(id, false)
    runFrames(8)
    check(`shut door stops you ${id}`, !walkTo(...past(0.6)))
    goToLanding()
    flat.openOrShut(id, true)
    runFrames(8)
    check(`into ${id}`, walkTo(...past(-0.1)) && walkTo(...past(0.6, alongX ? 0 : -0.05)) && flat.roomAt(me.x, me.y) === first)
  }

  // ---------------------------------------------------------------- the inside stairs: up, down, and not through their railings
  const inner = FLAT.house.innerStairs
  if (inner) {
    const upper = FLAT.scene.floors[1]
    const middleOf = ([corners]) => [0, 1].map((i) => corners.reduce((sum, corner) => sum + corner[i], 0) / corners.length)
    const way = inner.steps.map(middleOf)
    const [bottom, top] = [way[0], way.at(-1)]
    const beside = ([x, y]) => [inner.rect[0] - 0.5, y]
    flat.goTo(inner.room)
    check('to the inside stairs', walkTo(inner.rect[0] - 0.5, (bottom[1] + top[1]) / 2) && walkTo(...beside(bottom)) && me.z === 0)
    check('up the inside stairs', way.every(([x, y]) => walkTo(x, y)) && walkTo(...beside(top)) && me.z === upper.level)
    check('arrives upstairs', upper.rooms.includes(flat.roomAt(me.x, me.y)))
    check('no fall from upstairs', !walkTo(inner.rect[0] + 0.7, (bottom[1] + top[1]) / 2) || me.z !== upper.level)
    Object.assign(me, { x: beside(top)[0], y: beside(top)[1], z: upper.level })
    check('down the inside stairs', [...way].reverse().every(([x, y]) => walkTo(x, y)) && walkTo(...beside(bottom)) && me.z === 0)
    const allowed = [0, upper.level, ...inner.steps.map(([, height]) => height)]
    let floating = 0
    for (let i = 0; i < 6000; i++) {
      if (i % 200 === 0) flat.goTo(i % 400 ? inner.room : upper.rooms.find((room) => flat.roomAt(...beside(top), upper.level) === room))
      const angle = Math.random() * Math.PI * 2
      flat.step(Math.cos(angle) * 0.25, Math.sin(angle) * 0.25)
      const [left, y0, right, y1] = inner.rect
      const isInside = me.x > left + 0.01 && me.x < right && me.y > y0 && me.y < y1
      if (isInside && (me.z === upper.level || !allowed.some((height) => Math.abs(height - me.z) < 1e-3))) floating++
    }
    check('nobody floats over the inside stairs', !floating)
  }

  // ---------------------------------------------------------------- the lift: to every landing, and nobody falls into the shaft
  if (flat.lift) {
    const { lift } = flat
    const doorway = (lift.door[0] + lift.door[1]) / 2
    const inCar = [doorway, (lift.car[1] + lift.car[3]) / 2]
    const run = (seconds) => runFrames(Math.ceil(seconds / 0.05), 0.05)
    const waitFor = (level) => {
      for (let t = 0; t < 30 && !(lift.z === level && lift.open === 1); t += 0.05) runFrames(1, 0.05)
    }
    const standOnLanding = (level) => {
      flat.goTo(start[stairs.room] ? stairs.room : FLAT.scene.entry)
      Object.assign(me, { x: doorway, y: landing, z: level, eyes: level })
      flat.tick(0)
    }
    const buttons = () => [...document.querySelectorAll('#lift button')]
    lift.stops.forEach((level, i) => {
      const from = (i + 2) % lift.stops.length
      standOnLanding(lift.stops[from])
      check(`shaft is shut ${lift.names[from]}`, lift.z === lift.stops[from] || !walkTo(...inCar))
      standOnLanding(lift.stops[from])
      if (Math.abs(lift.z - lift.stops[from]) > 0.01 || lift.open < 1) buttons()[0]?.click()
      waitFor(lift.stops[from])
      check(`lift comes ${lift.names[from]}`, lift.z === lift.stops[from] && lift.open === 1)
      check(`get in ${lift.names[from]}`, walkTo(...inCar) && me.z === lift.stops[from])
      run(0.1)
      check(`buttons in the car ${lift.names[from]}`, buttons().map((b) => b.textContent).join() === lift.names.join())
      buttons()[i]?.click()
      run(2.5)
      check(`shut in while it goes ${lift.names[i]}`, !walkTo(doorway, landing) && Math.abs(me.z - lift.z) < 0.01)
      walkTo(...inCar)
      waitFor(level)
      check(`arrives ${lift.names[i]}`, lift.z === level && lift.open === 1 && Math.abs(me.z - level) < 0.01)
      check(`get out ${lift.names[i]}`, walkTo(doorway, landing) && Math.abs(me.z - level) < 0.01)
      run(8)
      check(`doors shut again ${lift.names[i]}`, lift.open === 0)
    })
  }

  // ---------------------------------------------------------------- nobody falls, or walks through the wall outside
  let lost = 0
  const xs = ground.walls.flatMap(([ax, , bx]) => [ax, bx])
  const ys = ground.walls.flatMap(([, ay, , by]) => [ay, by])
  const [gx0, gx1, gy0, gy1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)]
  flat.enter()
  for (let i = 0; i < 4000; i++) {
    const angle = Math.random() * Math.PI * 2
    for (let j = 0; j < 4; j++) flat.step(Math.cos(angle) * 0.3, Math.sin(angle) * 0.3)
    if (me.x < gx0 || me.x > gx1 || me.y < gy0 || me.y > gy1 || !Number.isFinite(me.z)) lost++
  }
  check('staysOnThePlot', !lost)
  for (const room of Object.keys(start)) {
    flat.goTo(room)
    check(`lands in ${room}`, flat.roomAt(me.x, me.y) === room && Math.abs(me.z - flat.floorOf[room].level) < 0.01)
  }
  return JSON.stringify({ pass: !failed.length, failed })
})()
