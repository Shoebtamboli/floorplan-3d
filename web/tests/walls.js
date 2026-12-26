// Random pushes in every room: nobody may end up inside a wall or outside the flat.
;(() => {
  const WALKS = 1200 // in each room, of three pushes in one direction
  const { rooms, box } = FLAT.scene
  const [left, top, right, bottom] = box
  const { me } = flat
  takeOver({ draw: false })
  flat.openOrShut('Entrance', false)
  runFrames(8)

  const hasEscaped = () =>
    me.x < left - 0.1 ||
    me.x > right + 0.1 ||
    me.y < top - 0.1 ||
    me.y > bottom + 0.1 ||
    !flat.isFree(me.x, me.y)

  let escapes = 0
  let pushes = 0
  for (const room of Object.keys(rooms)) {
    flat.goTo(room)
    if (flat.roomAt(me.x, me.y) !== room) escapes++
    for (let walk = 0; walk < WALKS; walk++) {
      const angle = Math.random() * Math.PI * 2
      for (let i = 0; i < 3; i++) {
        flat.step(Math.cos(angle) * 0.3, Math.sin(angle) * 0.3)
        pushes++
      }
      if (hasEscaped()) escapes++
    }
  }
  return JSON.stringify({ pass: !escapes, pushes, escapes })
})()
