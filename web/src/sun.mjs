// Where the sun stands over a place at a moment. Low-precision solar formulas (Meeus): good to about 0.02 degrees.
const RAD = Math.PI / 180
export const PLACE = { name: 'Pune', lat: 18.52, lon: 73.86, tz: 5.5 }
/** y, m (1-12), d and local clock hours -> { el, az } in degrees; az runs from north through east. el includes refraction. */
export function sunAt(y, m, d, hour, p = PLACE) {
  const n = Date.UTC(y, m - 1, d) / 864e5 + 2440587.5 - 2451545 + (hour - p.tz) / 24,
    T = n / 36525
  const L = 280.46646 + 36000.76983 * T,
    M = (357.52911 + 35999.05029 * T) * RAD
  const C = (1.914602 - 0.004817 * T) * Math.sin(M) + 0.019993 * Math.sin(2 * M) + 0.000289 * Math.sin(3 * M)
  const lam = (L + C - 0.00569) * RAD,
    eps = (23.439291 - 0.0130042 * T) * RAD
  const ra = Math.atan2(Math.cos(eps) * Math.sin(lam), Math.cos(lam)),
    dec = Math.asin(Math.sin(eps) * Math.sin(lam))
  const H = (280.46061837 + 360.98564736629 * n + p.lon) * RAD - ra,
    f = p.lat * RAD
  let el = Math.asin(Math.sin(f) * Math.sin(dec) + Math.cos(f) * Math.cos(dec) * Math.cos(H)) / RAD
  const az =
    (Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(f) - Math.tan(dec) * Math.cos(f)) / RAD + 180 + 720) % 360
  if (el > -1) el += 1.02 / Math.tan((el + 10.3 / (el + 5.11)) * RAD) / 60
  return { el, az }
}
/** Sunrise and sunset (upper edge of the sun on the horizon) in local clock hours. */
export function riseSet(y, m, d, p = PLACE) {
  const up = (h) => sunAt(y, m, d, h, p).el > -0.27,
    out = []
  for (let h = 0; h < 24; h += 0.25)
    if (up(h) !== up(h + 0.25)) {
      let a = h,
        b = h + 0.25
      for (let i = 0; i < 12; i++) {
        const c = (a + b) / 2
        up(c) === up(a) ? (a = c) : (b = c)
      }
      out.push(a)
    }
  return out
}
