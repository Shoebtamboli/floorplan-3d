// "Finishes": every choice changes its surface and nothing else, the rooms can be emptied and come back as they were.
;(async () => {
  takeOver({ draw: false })
  const $ = (selector) => document.querySelector(selector)
  const failed = []
  const check = (is, what) => is || failed.push(what)
  const { types, pieces, loose } = FLAT.scene
  const root = flat.movables[Object.keys(flat.movables)[0]].group.parent.parent
  const meshes = []
  root.traverse((thing) => thing.isMesh && thing.userData.kind && meshes.push(thing))
  const looks = () => meshes.map(({ material }) => [material].flat().map(({ name }) => name).join('+'))
  const shown = () => meshes.filter(({ visible }) => visible).length
  const kitchen = Object.keys(types).find((room) => types[room] === 'kitchen')
  const living = Object.keys(types).find((room) => types[room] === 'living')
  const before = looks()
  const becomes = async (empty) => {
    for (let i = 0; i < 100 && flat.state.isEmpty !== empty; i++) await new Promise((done) => setTimeout(done, 50))
  }

  $('#finish').click()
  check(getComputedStyle($('#finishes')).display === 'flex' && getComputedStyle($('#clockBox')).display === 'none', 'the card does not open')
  if (kitchen && living) {
    flat.goTo(living)
    runFrames(2)
  }
  let changes = 0
  for (const row of document.querySelectorAll('.choice')) {
    const buttons = [...row.querySelectorAll('.swatch')]
    const title = row.getAttribute('aria-label')
    check(buttons.filter((button) => button.getAttribute('aria-checked') === 'true').length === 1, `${title}: not one choice marked`)
    for (const button of [...buttons.slice(1), buttons[0]]) {
      const was = looks()
      button.click()
      const now = looks()
      const changed = meshes.filter((_, i) => was[i] !== now[i])
      check(changed.length, `${title}: ${button.title} changes nothing`)
      check(new Set(changed.map(({ userData }) => userData.name)).size === 1, `${title}: ${button.title} changes other surfaces`)
      if (/Kitchen/.test(title)) check(changed.every(({ userData }) => types[userData.room] === 'kitchen'), `${title}: changes another room`)
      check(changed.every(({ material }) => material.lightMap || material.metalness > 0.3), `${title}: ${button.title} has no light`)
      check(row.querySelector('span').textContent === button.title, `${title}: wrong name`)
      changes++
    }
    if (kitchen && /Kitchen/.test(title)) {
      runFrames(2)
      check(flat.state.room === kitchen, 'you do not see the kitchen change')
    }
  }
  check(looks().join() === before.join(), 'the first choice is not as it was built')

  // without furniture
  let gone = 0
  if (FLAT.empty) {
    const sofa = Object.values(pieces).flatMap(({ things }) => things).find(({ name }) => name === 'Sofa')
    flat.goTo(living)
    runFrames(2)
    const all = shown()
    const wasShown = new Set(meshes.filter(({ visible }) => visible))
    if (sofa) check(!flat.isFree(sofa.at[0], sofa.at[1]), 'no sofa to begin with')
    const terrace = Object.keys(types).find((room) => types[room] === 'terrace')
    if (terrace) {
      flat.goTo(terrace) // from here the rooms are not drawn; they must be empty all the same
      runFrames(2)
    }
    $('#emptyRooms').click()
    await becomes(true)
    runFrames(3)
    flat.goTo(living)
    runFrames(2)
    gone = all - shown()
    check(gone > 20, `only ${gone} things go`)
    check(meshes.every((mesh) => mesh.visible === (wasShown.has(mesh) && !mesh.userData.isLoose)), 'something is left, or a wall is gone')
    if (sofa) {
      check(flat.isFree(sofa.at[0], sofa.at[1]), 'the sofa still stops you')
      standAt(living, sofa.at[0], sofa.at[1])
    }
    document.querySelectorAll('.swatch')[1].click()
    $('#measure').click()
    runFrames(2)
    flat.goTo(living)
    runFrames(2)
    check(!document.body.classList.contains('finishing'), 'two cards at once')
    check(!$('#pieces').children.length && /all free/.test($('#floorWords').textContent), 'measures furniture that is gone')
    if (kitchen) {
      flat.goTo(kitchen)
      runFrames(2)
      check(/Counter/.test($('#pieces').textContent) && !/Fridge/.test($('#pieces').textContent), 'the kitchen platform should stay, the fridge not')
    }
    $('#finish').click()
    document.querySelectorAll('.swatch')[0].click()
    if (sofa) standAt(living, sofa.at[0], sofa.at[1])
    runFrames(1)
    $('#emptyRooms').click()
    await becomes(false)
    runFrames(2)
    check(shown() === all && looks().join() === before.join(), 'not everything comes back')
    check(flat.isFree(flat.me.x, flat.me.y), 'you stand in the sofa')
  } else check($('#emptyRooms').hidden, 'a button without light for it')
  return JSON.stringify({ pass: !failed.length, failed: [...new Set(failed)], changes, gone, loose: loose?.length })
})()
