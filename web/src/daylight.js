// Everything the clock changes: the sun, the colours of the sky, the daylight in the rooms, the exposure.
import * as THREE from 'three'
import { CENTER_X, CENTER_Y, MIDDLE_HEIGHT, ROOMS, plan, sun } from './setup.js'
import { sunAt } from './sun.mjs'

const colour = (red, green, blue) => new THREE.Vector3(red, green, blue)
const black = () => ({ value: colour(0, 0, 0) })

// Indoors the daylight is brighter than it is, as eyes see it. Under the open sky, beside the house itself, it is not.
export const OUTSIDE = 0.38

// The { value } objects go straight into the shaders: change what is inside, never the objects.
export const day = {
  height: -10, // of the sun, in degrees
  bearing: 0,
  exposure: 1.46,
  night: { value: 1 }, // 0 by day, 1 at night
  veil: { value: 0 }, // 1: all outside is still white paper, see opening.js
  skyTop: black(),
  skyAtSun: black(), // the horizon under the sun
  skyOpposite: black(), // and across from it
  skyLight: black(), // the daylight that enters the rooms
  skyLightOutside: black(), // and on a terrace, see OUTSIDE
  sunDirection: { value: colour(0, 1, 0) },
  sunColour: black(),
  sunBounce: Object.fromEntries(ROOMS.map((room) => [room, black()])), // sun thrown back by the floor
}

// ---------------------------------------------------------------- colours by the height of the sun

const SKY = [
  {
    height: -18,
    top: colour(0.004, 0.006, 0.016),
    atSun: colour(0.013, 0.013, 0.024),
    opposite: colour(0.012, 0.013, 0.024),
    light: colour(0, 0, 0),
    exposure: 1.46,
  },
  {
    height: -9,
    top: colour(0.012, 0.02, 0.06),
    atSun: colour(0.09, 0.05, 0.06),
    opposite: colour(0.03, 0.035, 0.07),
    light: colour(0.03, 0.04, 0.08),
    exposure: 1.46,
  },
  {
    height: -3,
    top: colour(0.035, 0.062, 0.17),
    atSun: colour(0.52, 0.2, 0.09),
    opposite: colour(0.17, 0.12, 0.175),
    light: colour(0.28, 0.3, 0.46),
    exposure: 1.4,
  },
  {
    height: 1,
    top: colour(0.11, 0.17, 0.36),
    atSun: colour(0.92, 0.42, 0.16),
    opposite: colour(0.47, 0.34, 0.36),
    light: colour(1.3, 1.2, 1.35),
    exposure: 1.2,
  },
  {
    height: 8,
    top: colour(0.15, 0.29, 0.62),
    atSun: colour(0.92, 0.7, 0.46),
    opposite: colour(0.58, 0.6, 0.7),
    light: colour(3.0, 3.0, 3.1),
    exposure: 0.92,
  },
  {
    height: 25,
    top: colour(0.13, 0.3, 0.72),
    atSun: colour(0.76, 0.83, 0.92),
    opposite: colour(0.62, 0.75, 0.92),
    light: colour(4.6, 4.7, 4.8),
    exposure: 0.74,
  },
  {
    height: 60,
    top: colour(0.1, 0.26, 0.7),
    atSun: colour(0.7, 0.81, 0.94),
    opposite: colour(0.66, 0.78, 0.93),
    light: colour(5.4, 5.5, 5.6),
    exposure: 0.68,
  },
]

const SUN = [
  { height: -0.6, colour: colour(0, 0, 0) },
  { height: 0.8, colour: colour(1.6, 0.62, 0.22) },
  { height: 6, colour: colour(6.5, 4.2, 2.3) },
  { height: 15, colour: colour(13, 10.6, 7.9) },
  { height: 40, colour: colour(18, 16.6, 14.6) },
  { height: 90, colour: colour(19, 18, 16.4) },
]

/** The two rows of a table around a height, and how far it is from the first to the second. */
function rowsAround(table, height) {
  let i = 1
  while (i < table.length - 1 && height > table[i].height) i++
  const [below, above] = [table[i - 1], table[i]]
  const share = (height - below.height) / (above.height - below.height)
  return { below, above, share: THREE.MathUtils.clamp(share, 0, 1) }
}

// ---------------------------------------------------------------- setting the clock

/** facing is the compass bearing of the lower edge of the plan. */
export function setDay({ year, month, day: date, hour }, facing) {
  const { height, bearing } = sunAt(year, month, date, hour)
  day.height = height
  day.bearing = bearing
  day.night.value = 1 - THREE.MathUtils.smoothstep(height, -7, 3)

  // on the plan a bearing points to (-sin, cos) of its angle from the lower edge
  const angle = THREE.MathUtils.degToRad(bearing - facing)
  const up = THREE.MathUtils.degToRad(height)
  day.sunDirection.value.set(-Math.sin(angle) * Math.cos(up), Math.sin(up), Math.cos(angle) * Math.cos(up))

  setSky(height)
  setSun(height)
  setSunBounce(height)
}

function setSky(height) {
  const { below, above, share } = rowsAround(SKY, height)
  day.skyTop.value.lerpVectors(below.top, above.top, share)
  day.skyAtSun.value.lerpVectors(below.atSun, above.atSun, share)
  day.skyOpposite.value.lerpVectors(below.opposite, above.opposite, share)
  day.skyLight.value.lerpVectors(below.light, above.light, share)
  day.skyLightOutside.value.copy(day.skyLight.value).multiplyScalar(OUTSIDE)
  day.exposure = THREE.MathUtils.lerp(below.exposure, above.exposure, share)
}

function setSun(height) {
  const { below, above, share } = rowsAround(SUN, height)
  const strength = day.sunColour.value.lerpVectors(below.colour, above.colour, share)
  const direction = day.sunDirection.value
  const red = Math.max(strength.x, 1e-4)
  sun.color.setRGB(1, strength.y / red, strength.z / red)
  sun.intensity = height > -0.6 ? strength.x : 0
  sun.position.set(CENTER_X + direction.x * 40, MIDDLE_HEIGHT + Math.max(0.6, direction.y * 40), CENTER_Y + direction.z * 40)
}

// ---------------------------------------------------------------- sun on the floor lights the whole room

const areaOf = (rectangles) =>
  rectangles.reduce((sum, [left, top, right, bottom]) => sum + (right - left) * (bottom - top), 0)
const floorArea = Object.fromEntries(ROOMS.map((room) => [room, areaOf(plan.rooms[room])]))

function setSunBounce(height) {
  for (const bounce of Object.values(day.sunBounce)) bounce.value.set(0, 0, 0)
  if (height > 0) for (const opening of plan.glass) addSunThrough(opening)
  for (const rooms of plan.one) shareBounce(rooms)
}

function addSunThrough([room, width, depth, head, sill, outX, outY]) {
  if (plan.types[room] === 'terrace') return // no walls to throw it back
  const direction = day.sunDirection.value
  const towardsSun = outX * direction.x + outY * direction.z
  if (towardsSun <= 0.02) return
  // the slab above, depth metres deep, shades the upper part of the opening
  const shadeEdge = 2.9 - (depth * direction.y) / towardsSun
  const sunlitHeight = Math.max(0, Math.min(head, shadeEdge) - sill)
  const share = (width * sunlitHeight * towardsSun) / floorArea[room]
  day.sunBounce[room].value.addScaledVector(day.sunColour.value, share * 0.16)
}

/** Rooms without a wall between them are one space: the brightest counts for all, so no seam shows. */
function shareBounce(rooms) {
  const bounces = rooms.map((room) => day.sunBounce[room].value)
  const brightest = bounces.reduce((best, bounce) => (best.y > bounce.y ? best : bounce)).clone()
  for (const bounce of bounces) bounce.copy(brightest)
}
