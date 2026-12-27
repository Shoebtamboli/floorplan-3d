// The walkthrough gets to every room on foot, and stops when somebody takes over.
;(() => {
  const { me, state } = flat
  const { types, start } = FLAT.scene
  const button = document.querySelector('#tour')
  const failed = []
  const check = (name, isRight) => isRight || failed.push(name)
  const isTouring = () => button.textContent.startsWith('Stop')

  takeOver({ draw: false })
  button.click()
  check('starts', isTouring())
  const left = new Set(Object.keys(types).filter((room) => !['stairs', 'lobby', 'passage'].includes(types[room])))
  const jumps = []
  const order = []
  let seconds = 0
  let slowest = 0
  let metres = 0
  for (; isTouring() && seconds < 3600; seconds += 0.05) {
    const before = { ...me }
    const from = performance.now()
    flat.tick(0.05)
    slowest = Math.max(slowest, performance.now() - from)
    const moved = Math.hypot(me.x - before.x, me.y - before.y)
    metres += moved
    if (moved > 0.2) jumps.push([state.room, me.x.toFixed(2), me.y.toFixed(2), 'from', before.x.toFixed(2), before.y.toFixed(2), before.z.toFixed(2)].join(' '))
    for (const room of left) {
      const [x, y] = start[room]
      if (Math.hypot(me.x - x, me.y - y) < 0.3 && Math.abs(me.z - flat.floorOf[room].level) < 0.1) {
        left.delete(room)
        order.push(`${room} ${Math.round(seconds)}`)
      }
    }
  }
  check('sees every room', !left.size)
  check('walks all the way', !jumps.length)
  check('ends', button.textContent === 'Start walkthrough')

  button.click()
  runFrames(40, 0.05)
  document.body.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW', bubbles: true }))
  runFrames(1, 0.05)
  document.body.dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyW', bubbles: true }))
  check('a key takes over', !isTouring())
  button.click()
  runFrames(2, 0.05)
  flat.goTo(FLAT.scene.entry)
  me.x += 1
  runFrames(1, 0.05)
  check('picking a room takes over', !isTouring())

  return JSON.stringify({ pass: !failed.length, failed, left: [...left], jumps, minutes: +(seconds / 60).toFixed(1), metres: Math.round(metres), slowestFrame: Math.round(slowest), order })
})()
