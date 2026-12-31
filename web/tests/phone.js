// On a phone the open clock box must fit, nothing may scroll sideways, and a slow one must get fewer pixels.
;(async () => {
  document.querySelector('#chip').click()
  flat.setTime({ hour: 9.5 })
  await new Promise((done) => setTimeout(done, 600)) // the box slides in

  const { left, right, bottom } = document.querySelector('#clockBox').getBoundingClientRect()
  const boxFits = left >= 0 && right <= innerWidth && bottom <= innerHeight
  const pageFits = document.documentElement.scrollWidth <= innerWidth

  // a phone that takes too long for a picture gets fewer pixels, a fast one keeps them
  const { renderer, state } = flat
  const pixelsAfter = async (milliseconds) => {
    const draw = renderer.render
    renderer.render = () => {
      for (const until = performance.now() + milliseconds; performance.now() < until; );
    }
    for (const until = performance.now() + 4000; performance.now() < until; await new Promise(requestAnimationFrame)) state.framesToDraw = 3
    renderer.render = draw
    return renderer.getPixelRatio()
  }
  const full = renderer.getPixelRatio()
  const keepsPixels = (await pixelsAfter(0)) === full
  const givesWay = (await pixelsAfter(25)) < full // drawn twice: the reflection and the room

  const pass = boxFits && pageFits && keepsPixels && givesWay
  return JSON.stringify({ pass, boxFits, pageFits, keepsPixels, givesWay })
})()
