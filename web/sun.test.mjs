import assert from 'assert'
import { sunAt, riseSet } from './src/sun.mjs'
const near = (a, b, t, m) => assert(Math.abs(a - b) <= t, `${m}: ${a} vs ${b}`),
  hm = (h) => `${h | 0}:${String(Math.round((h % 1) * 60)).padStart(2, '0')}`
// geometry that must hold: noon height = 90 - |lat - declination|
const top = (y, m, d) => {
  let b = { el: -99 }
  for (let h = 11; h < 14; h += 1 / 120) {
    const s = sunAt(y, m, d, h)
    if (s.el > b.el) b = { ...s, h }
  }
  return b
}
near(top(2026, 12, 21).el, 90 - 18.52 - 23.436, 0.05, 'winter noon')
near(top(2026, 6, 21).el, 90 - 23.436 + 18.52, 0.05, 'summer noon')
near(top(2026, 3, 20).el, 90 - 18.52, 0.3, 'equinox noon')
near(top(2026, 12, 21).az, 180, 1.5, 'winter noon is due south')
assert(top(2026, 6, 21).az < 60 || top(2026, 6, 21).az > 300, 'June noon sun stands north of Pune')
near(sunAt(2026, 3, 20, riseSet(2026, 3, 20)[0]).az, 90, 1, 'equinox sunrise is due east')
near(sunAt(2026, 9, 23, riseSet(2026, 9, 23)[1]).az, 270, 1, 'equinox sunset is due west')
// a published worked example: NREL SPA, Golden Colorado, 17 Oct 2003 12:30:30 (zenith 50.11, azimuth 194.34)
const g = sunAt(2003, 10, 17, 12 + 30.5 / 60, { lat: 39.742476, lon: -105.1786, tz: -7 })
near(90 - g.el, 50.11, 0.06, 'NREL zenith')
near(g.az, 194.34, 0.06, 'NREL azimuth')
for (const d of [
  [2026, 12, 25],
  [2026, 6, 21],
  [2026, 3, 20],
]) {
  const [a, b] = riseSet(...d)
  console.log(d.join('-'), 'sunrise', hm(a), 'sunset', hm(b), 'noon height', top(...d).el.toFixed(1))
}
console.log('sun ok')
