// Heights: the stairs, this floor, and the ground around a house.
//
// Heights are metres above this floor. A flat has one floor and none of this matters.
import { lift, liftBlocks } from './lift-place.js'
import { floors, packed, plan, state } from './setup.js'

const STEP_UP = 0.45 // more than this is a wall or a fall, not a step
const HEADROOM = 2.2 // under a step lower than this you cannot walk
const { stairs } = plan
const ground = packed.house?.ground // { level, floor: { rect, level }, blocks, walls }

const within = ([left, top, right, bottom], x, y) => x >= left && x <= right && y >= top && y <= bottom

const climbable = stairs?.flights.filter(({ base, rise }) => stairs.landings.some((level) => Math.abs(level - base - rise) < 0.01))
const shaft = stairs && [
  stairs.x[0],
  Math.min(stairs.y[0], stairs.y[3]),
  stairs.x[3],
  Math.max(stairs.y[0], stairs.y[3]),
]
export const inStairs = (x, y) => Boolean(stairs) && within(shaft, x, y)

// a second, smaller staircase that belongs to one home: { room, rect, steps: [[corners], height], guards: [[rect], from, to] }
const inner = packed.house?.innerStairs
const innerTop = inner?.steps.at(-1)[1] + 1 // higher up other rooms lie over them
/** The room with the inside stairs, if this spot is in it. */
export const inInnerStairs = (x, y, z) => (inner && z > -1 && z < innerTop && within(inner.rect, x, y) ? inner.room : null)

export const isBelow = (z) => Boolean(stairs) && z < -1.5

/** On a floor without a roof: the house stands around you there. */
export const isUnderSky = (x, y, z) =>
  Boolean(stairs) && !inStairs(x, y) && !isBelow(z) && floorNear(z).rooms.some((room) => plan.types[room] === 'terrace')

/** The floor you are on at height z; on the stairs the nearer one. */
export const floorNear = (z) =>
  floors.reduce((best, floor) => (Math.abs(floor.level - z) < Math.abs(best.level - z) ? floor : best))

// ---------------------------------------------------------------- the stairs

/** How many treads up a flight is this spot? null in the well, below 0 on the landing. */
function treadAt(x, y, winders) {
  const [, x1, x2] = stairs.x
  const [front, near, far] = stairs.y
  const { steps } = stairs
  const back = Math.sign(far - near) // the direction from the landing to the back
  const depth = (far - near) * back
  const along = (y - near) * back // 0 where the flights start
  if (along <= 0) return -1
  const quarter = Math.PI / 2
  const beyond = along - depth
  if (x < x1) {
    if (beyond <= 0) return (along / depth) * steps
    return steps + (winders * Math.atan2(beyond, x1 - x)) / quarter
  }
  if (x <= x2) return beyond > 0 ? steps + winders + ((x - x1) / (x2 - x1)) * steps : null
  if (beyond > 0) return 2 * steps + winders + (winders * Math.atan2(x - x2, beyond)) / quarter
  return 2 * steps + 2 * winders + (1 - along / depth) * steps + 0 * front
}

function stairHeights(x, y) {
  const heights = []
  for (const { base, rise, winders } of climbable) {
    const tread = treadAt(x, y, winders)
    if (tread === null) return lift ? [lift.z] : []
    if (tread < 0) return stairs.landings
    const treads = 3 * stairs.steps + 2 * winders
    heights.push(base + ((tread + 0.5) * rise) / (treads + 1))
  }
  return heights
}

const isOnStep = (corners, x, y) => {
  const turns = corners.map(([ax, ay], i) => {
    const [bx, by] = corners[(i + 1) % corners.length]
    return (bx - ax) * (y - ay) - (by - ay) * (x - ax)
  })
  return turns.every((turn) => turn >= -1e-9) || turns.every((turn) => turn <= 1e-9)
}

/** The steps here, and the floor below them where you can stand upright. */
function innerHeights(x, y) {
  const steps = inner.steps.filter(([corners]) => isOnStep(corners, x, y)).map(([, height]) => height)
  return steps.some((height) => height < HEADROOM) ? steps : [0, ...steps]
}

/** The floor under a spot for somebody at height z, or null if there is none within a step. */
export function floorAt(x, y, z) {
  if (!stairs) return 0
  let heights = floors.map(({ level }) => level)
  if (inStairs(x, y)) heights = stairHeights(x, y)
  else if (inInnerStairs(x, y, z)) heights = innerHeights(x, y)
  else if (ground) heights.push(within(ground.floor.rect, x, y) ? ground.floor.level : ground.level)
  let best = null
  for (const height of heights)
    if (Math.abs(height - z) <= STEP_UP && (best === null || Math.abs(height - z) < Math.abs(best - z))) best = height
  return best
}

// ---------------------------------------------------------------- what stops you at which height

const WALL = 0.15
const around = shaft && [
  [shaft[0] - WALL, shaft[1] - WALL, shaft[0], shaft[3] + WALL],
  [shaft[2], shaft[1] - WALL, shaft[2] + WALL, shaft[3] + WALL],
  [shaft[0], shaft[1] - WALL, shaft[2], shaft[1]],
  [shaft[0], shaft[3], shaft[2], shaft[3] + WALL],
]
const well = stairs && [
  stairs.x[1],
  Math.min(stairs.y[1], stairs.y[2]),
  stairs.x[2],
  Math.max(stairs.y[1], stairs.y[2]),
]
const wellAt = (z) => (lift ? liftBlocks(z) : [well])

const guardsAt = (z) => (inner ? inner.guards.filter(([, from, to]) => z >= from && z <= to).map(([rect]) => rect) : [])

const solid = (floor) => (state.isEmpty ? floor.built : floor.col)

export function blocksAt(z) {
  if (!stairs) return solid(floors[0])
  if (isBelow(z)) return [...(ground?.blocks ?? around), ...wellAt(z)]
  if (z > floors.at(-1).level + 1.8) return [...around, ...wellAt(z)] // on the way up to the terrace
  const blocks = inner ? [...solid(floorNear(z)), ...guardsAt(z)] : solid(floorNear(z))
  return lift ? [...blocks, ...wellAt(z)] : blocks
}

/** Slanted walls and shut gates on the ground: [from x, y, to x, y]. */
export const wallsAt = (z) => (isBelow(z) && ground ? ground.walls : [])
