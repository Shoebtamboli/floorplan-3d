// The view from above: every room name and compass label must be on the screen.
;(() => {
  takeOver({ draw: true })
  flat.setTime({ year: 2026, month: 12, day: 25, hour: 10 })
  document.querySelector('#modeBtn').click()
  runFrames(8, 0.4)

  function isOffScreen(label) {
    const { left, right, top, bottom } = label.getBoundingClientRect()
    return left < 0 || right > innerWidth || top < 0 || bottom > innerHeight
  }
  const labels = [...document.querySelectorAll('.tag, .wind')]
  const offScreen = labels.filter(isOffScreen).map((label) => label.textContent)
  return JSON.stringify({ pass: flat.state.mode === 'top' && !offScreen.length, offScreen })
})()
