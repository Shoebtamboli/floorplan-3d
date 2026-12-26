// The sun against what must hold in Pune, and against a published example.
import assert from 'assert'
import { riseSet, sunAt } from './src/sun.mjs'

const LATITUDE = 18.52
const TILT = 23.436 // of the earth

function assertNear(actual, expected, tolerance, what) {
  assert(Math.abs(actual - expected) <= tolerance, `${what}: ${actual} instead of ${expected}`)
}

/** The sun at its highest on a day. */
function noon(year, month, day) {
  let highest = { height: -99 }
  for (let hour = 11; hour < 14; hour += 1 / 120) {
    const sun = sunAt(year, month, day, hour)
    if (sun.height > highest.height) highest = sun
  }
  return highest
}

// at noon the sun stands at 90 degrees, less the distance between your latitude and its own
const winter = noon(2026, 12, 21)
const summer = noon(2026, 6, 21)
const equinox = noon(2026, 3, 20)
assertNear(winter.height, 90 - LATITUDE - TILT, 0.05, 'winter noon')
assertNear(summer.height, 90 - TILT + LATITUDE, 0.05, 'summer noon')
assertNear(equinox.height, 90 - LATITUDE, 0.3, 'equinox noon')
assertNear(winter.bearing, 180, 1.5, 'winter noon is due south')
assert(summer.bearing < 60 || summer.bearing > 300, 'the noon sun in June stands north of Pune')

const [springSunrise] = riseSet(2026, 3, 20)
const [, autumnSunset] = riseSet(2026, 9, 23)
assertNear(sunAt(2026, 3, 20, springSunrise).bearing, 90, 1, 'equinox sunrise is due east')
assertNear(sunAt(2026, 9, 23, autumnSunset).bearing, 270, 1, 'equinox sunset is due west')

// the worked example of NREL's solar position algorithm: Golden, Colorado, 17 October 2003, 12:30:30
const golden = { lat: 39.742476, lon: -105.1786, tz: -7 }
const example = sunAt(2003, 10, 17, 12 + 30.5 / 60, golden)
assertNear(90 - example.height, 50.11, 0.06, 'NREL zenith')
assertNear(example.bearing, 194.34, 0.06, 'NREL azimuth')

console.log('sun ok')
