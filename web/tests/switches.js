// Every light switch by a real click on it, every door open and shut.
;(() => {
  const { scene } = FLAT
  takeOver({ draw: false })

  /** Does a click on the switch, from somewhere in the room, change the lamps and change them back? */
  function switchWorks(room) {
    if (!scene.switch[room]) return false
    const [switchX, switchY, height] = scene.switch[room]
    flat.goTo(room) // roomAt and isFree ask about the floor you are on
    for (let distance = 0.35; distance < 2.4; distance += 0.25)
      for (let angle = 0; angle < Math.PI * 2; angle += Math.PI / 8) {
        const x = switchX + Math.cos(angle) * distance
        const y = switchY + Math.sin(angle) * distance
        if (!flat.roomAt(x, y) || !flat.isFree(x, y)) continue // in this room or, seldom, just outside it

        const before = flat.isOn[room]
        standAt(room, x, y)
        lookAt(switchX, switchY, height)
        clickAhead()
        if (flat.isOn[room] === before) continue
        clickAhead()
        if (flat.isOn[room] === before) return true
      }
    return false
  }

  const living = Object.keys(scene.types).find((room) => scene.types[room] === 'living') || scene.entry
  function doorWorks({ id }) {
    const door = flat.movables[id]
    flat.goTo(living) // out of its way
    flat.openOrShut(id, false)
    runFrames(8)
    const isShut = door.moved === 1
    flat.openOrShut(id, true)
    runFrames(8)
    return isShut && door.moved === 0
  }

  const rooms = Object.keys(scene.rooms)
  const switchesFailed = rooms.filter((room) => !switchWorks(room))
  const doorsFailed = scene.doors.filter((door) => !doorWorks(door)).map(({ id }) => id)
  return JSON.stringify({
    pass: !switchesFailed.length && !doorsFailed.length,
    switches: rooms.length,
    switchesFailed,
    doors: scene.doors.length,
    doorsFailed,
  })
})()
