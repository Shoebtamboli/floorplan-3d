// On a phone the open clock box must fit, and nothing may scroll sideways.
;(async () => {
  document.querySelector('#chip').click()
  flat.setTime({ hour: 9.5 })
  await new Promise((done) => setTimeout(done, 600)) // the box slides in

  const { left, right, bottom } = document.querySelector('#clockBox').getBoundingClientRect()
  const boxFits = left >= 0 && right <= innerWidth && bottom <= innerHeight
  const pageFits = document.documentElement.scrollWidth <= innerWidth
  return JSON.stringify({ pass: boxFits && pageFits, boxFits, pageFits })
})()
