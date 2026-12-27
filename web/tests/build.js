// "Watch it build" runs to the end, can be skipped and left, and puts everything back where it was.
;(async () => {
  const { state, isOn } = flat
  const button = document.querySelector('#build')
  const failed = []
  const check = (name, isRight) => isRight || failed.push(name)
  takeOver({ draw: false })
  flat.renderer.compileAsync = async () => {}
  runFrames(2, 0.05)

  const root = flat.movables[Object.keys(flat.movables)[0]].group.parent.parent
  const picture = () => {
    const lines = []
    root.traverse((thing) => {
      if (thing.isMesh || thing.isGroup)
        lines.push([thing.visible, thing.scale.x, ...thing.position.toArray(), thing.geometry?.index?.count].map((v) => (typeof v === 'number' ? v.toFixed(3) : v)).join())
    })
    return lines.join('\n')
  }
  const atHome = () => {
    flat.goTo(FLAT.scene.entry)
    runFrames(40, 0.05)
    return picture()
  }
  const before = atHome()
  const lamps = JSON.stringify(isOn)
  const isBack = (name) => {
    check(`${name}: the film is over`, !flat.build.isBuilding() && !document.body.classList.contains('building'))
    check(`${name}: lamps as before`, JSON.stringify(isOn) === lamps)
    check(`${name}: everything in its place`, atHome() === before)
  }

  await flat.build.start()
  let seconds = 0
  let slowest = 0
  let things = 0
  for (; flat.build.isBuilding() && seconds < 120; seconds += 0.05) {
    const from = performance.now()
    flat.tick(0.05)
    slowest = Math.max(slowest, performance.now() - from)
    things = parseInt(document.querySelector('#story i').textContent) || things
  }
  check('ends inside', state.mode === 'walk' && seconds < 60)
  check('things land', things > 10)
  isBack('to the end')

  await flat.build.start()
  runFrames(200, 0.05)
  button.click()
  check('skipping leads inside', state.mode === 'walk')
  isBack('skipped')

  await flat.build.start()
  runFrames(300, 0.05)
  flat.goTo(FLAT.scene.entry)
  runFrames(2, 0.05)
  isBack('left')

  if (FLAT.house) {
    flat.setMode('outside')
    await flat.build.start()
    check('starts from outside', flat.build.isBuilding())
    button.click()
    check('from outside to inside', state.mode === 'walk')
  }

  return JSON.stringify({ pass: !failed.length, failed, seconds: Math.round(seconds), things, slowestFrame: Math.round(slowest) })
})()
