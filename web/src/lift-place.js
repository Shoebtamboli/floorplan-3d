// Where the lift is and what of it stops you. No drawing here: lift.js moves it.
import { plan } from './setup.js'

const spec = plan.stairs?.lift // { rect: the glass shaft, door: [from x, to x, height], names: one for each landing }
const POST = 0.05
const LEAF = 0.04 // the doors of the shaft and of the car, one behind the other

function place() {
  const { rect, door, names } = spec
  const { y, landings } = plan.stairs
  const front = Math.sign(y[0] - y[1]) // from the car towards the landing
  const [left, top, right, bottom] = rect
  const glass = front > 0 ? bottom - POST : top + POST // the inside of the front posts
  const face = glass - front * 2 * LEAF // where the floor of the car begins
  const back = (front > 0 ? top : bottom) + front * (POST + 0.1) // behind it runs the rail of the car
  const sides = [left + POST + 0.02, right - POST - 0.02]
  return {
    names,
    stops: landings,
    front,
    glass,
    door,
    // the floor of the car, wall to wall
    car: [sides[0], Math.min(face, back), sides[1], Math.max(face, back)],
    well: [plan.stairs.x[1], Math.min(y[1], y[2]), plan.stairs.x[2], Math.max(y[1], y[2])],
    z: Math.min(...landings),
    open: 0, // the doors: 0 shut, 1 open
  }
}

export const lift = spec ? place() : null

export const isInLift = (x, y) => Boolean(lift) && x > lift.well[0] && x < lift.well[2] && y > lift.well[1] && y < lift.well[3]

/** The whole shaft, or its walls with the way in when the car stands here with its doors open. */
export function liftBlocks(z) {
  const { well, car, door, front } = lift
  if (Math.abs(lift.z - z) > 0.3) return [well]
  const [left, top, right, bottom] = well
  const [edge, outside] = front > 0 ? [car[3], bottom] : [car[1], top]
  const [near, far] = [Math.min(edge, outside), Math.max(edge, outside)]
  const walls = [
    [left, top, car[0], bottom],
    [car[2], top, right, bottom],
    front > 0 ? [left, top, right, car[1]] : [left, car[3], right, bottom],
    [left, near, door[0], far],
    [door[1], near, right, far],
  ]
  if (lift.open < 0.95) walls.push([door[0], near, door[1], far])
  return walls
}
