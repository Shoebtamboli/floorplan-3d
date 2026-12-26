;(async () => {
  document.querySelector('#chip').click()
  flat.setTime({ h: 9.5 })
  await new Promise((r) => setTimeout(r, 600))
  const b = document.querySelector('#clockBox').getBoundingClientRect()
  return JSON.stringify({
    pass:
      document.documentElement.scrollWidth <= innerWidth &&
      b.left >= 0 &&
      b.right <= innerWidth &&
      b.bottom <= innerHeight,
  })
})()
