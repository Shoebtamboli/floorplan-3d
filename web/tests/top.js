;(async () => {
  const F = flat
  F.renderer.setAnimationLoop(null)
  F.setTime({ y: 2026, m: 12, d: 25, h: 10 })
  document.querySelector('#modeBtn').click()
  for (let i = 0; i < 8; i++) F.tick(0.4)
  const off = [...document.querySelectorAll('.tag,.wind')]
    .filter((e) => {
      const b = e.getBoundingClientRect()
      return b.left < 0 || b.right > innerWidth || b.top < 0 || b.bottom > innerHeight
    })
    .map((e) => e.textContent)
  return JSON.stringify({ pass: F.mode === 'top' && !off.length, offScreen: off })
})()
