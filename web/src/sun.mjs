// Where the sun stands over a place at a moment.
// The low-precision formulas of Jean Meeus, "Astronomical Algorithms": good to about 0.02 degrees.

const RADIANS = Math.PI / 180
const DAY = 86_400_000 // milliseconds
const YEAR_2000 = 2451545 // as a Julian day

export const PLACE = { name: 'Pune', lat: 18.52, lon: 73.86, tz: 5.5 }

/**
 * year, month (1-12), day and hour on the local clock -> { height, bearing } in degrees.
 * The bearing runs from north through east. The height includes the bending of light by the air.
 */
export function sunAt(year, month, day, hour, place = PLACE) {
  const julianDay = Date.UTC(year, month - 1, day) / DAY + 2440587.5
  const days = julianDay - YEAR_2000 + (hour - place.tz) / 24
  const centuries = days / 36525

  // where the sun is on its yearly path
  const meanLongitude = 280.46646 + 36000.76983 * centuries
  const anomaly = (357.52911 + 35999.05029 * centuries) * RADIANS
  const correction =
    (1.914602 - 0.004817 * centuries) * Math.sin(anomaly) +
    0.019993 * Math.sin(2 * anomaly) +
    0.000289 * Math.sin(3 * anomaly)
  const longitude = (meanLongitude + correction - 0.00569) * RADIANS
  const tilt = (23.439291 - 0.0130042 * centuries) * RADIANS

  // the same, seen from the turning earth
  const rightAscension = Math.atan2(Math.cos(tilt) * Math.sin(longitude), Math.cos(longitude))
  const declination = Math.asin(Math.sin(tilt) * Math.sin(longitude))
  const siderealTime = (280.46061837 + 360.98564736629 * days + place.lon) * RADIANS
  const hourAngle = siderealTime - rightAscension
  const latitude = place.lat * RADIANS

  const sinHeight =
    Math.sin(latitude) * Math.sin(declination) +
    Math.cos(latitude) * Math.cos(declination) * Math.cos(hourAngle)
  const fromSouth = Math.atan2(
    Math.sin(hourAngle),
    Math.cos(hourAngle) * Math.sin(latitude) - Math.tan(declination) * Math.cos(latitude),
  )
  const height = Math.asin(sinHeight) / RADIANS
  const bearing = (fromSouth / RADIANS + 180 + 720) % 360
  return { height: height + refraction(height), bearing }
}

function refraction(height) {
  if (height <= -1) return 0
  return 1.02 / Math.tan((height + 10.3 / (height + 5.11)) * RADIANS) / 60
}

/** Sunrise and sunset, when the upper edge of the sun touches the horizon, in hours on the local clock. */
export function riseSet(year, month, day, place = PLACE) {
  const isUp = (hour) => sunAt(year, month, day, hour, place).height > -0.27
  const quarter = 0.25
  const changes = []
  for (let hour = 0; hour < 24; hour += quarter)
    if (isUp(hour) !== isUp(hour + quarter)) changes.push(momentOfChange(isUp, hour, hour + quarter))
  return changes
}

/** Halve the time between the two moments until the change is found. */
function momentOfChange(isUp, before, after) {
  for (let i = 0; i < 12; i++) {
    const middle = (before + after) / 2
    if (isUp(middle) === isUp(before)) before = middle
    else after = middle
  }
  return before
}
