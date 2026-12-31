// Your body in the flat: where you stand, what stops you, where you land.
import { setMode } from './above.js'
import { blocksAt, floorAt, floorNear, inInnerStairs, inStairs, isBelow, wallsAt } from './floors.js'
import { awayFromDoor, movables } from './movables.js'
import { BODY_RADIUS, EYE_HEIGHT, WALKING_SPEED, camera, floorOf, plan, redraw, state } from './setup.js'

// z is the floor under your feet, eyes follow it softly
export const me = { x: 0, y: 0, z: 0, eyes: 0, yaw: 0, pitch: 0 }
export const pressedKeys = new Set()
export const joystick = { x: 0, y: 0 }

const prefersStillness = matchMedia('(prefers-reduced-motion: reduce)')

export const roomAt = (x, y, z = me.z) =>
  floorNear(z).rooms.find((room) =>
    plan.rooms[room].some(([left, top, right, bottom]) => x >= left && x <= right && y >= top && y <= bottom),
  )

/** The room you are in. The staircase runs through all floors; below them there is nothing else. */
export const roomHere = () =>
  inStairs(me.x, me.y)
    ? plan.stairs.room
    : isBelow(me.z)
      ? undefined
      : inInnerStairs(me.x, me.y, me.z) || roomAt(me.x, me.y)

/** You land at the start spot of the room, looking at its best side. */
export const goTo = (room) => landAt(plan.start[room], floorOf[room].level)

/** spot: [x, y, look at x, look at y]; z is the floor there. */
export function landAt([x, y, lookX, lookY], z) {
  me.z = me.eyes = z
  ;[me.x, me.y] = pushOut(x, y)
  me.yaw = Math.atan2(-(lookX - x), -(lookY - y))
  me.pitch = -0.12
  state.goal = null
  setMode('walk')
  redraw()
}

// ---------------------------------------------------------------- walls, furniture, doors

/** Move a spot out of everything it is too close to. The body is a circle. */
export function pushOut(x, y) {
  for (let attempt = 0; attempt < 4; attempt++) {
    const [startX, startY] = [x, y]
    for (const block of blocksAt(me.z)) [x, y] = pushOutOfBlock(block, x, y)
    for (const wall of wallsAt(me.z)) [x, y] = pushOffWall(wall, x, y)
    for (const { id, z = 0 } of plan.doors)
      if (Math.abs(z - me.z) < 1.5) [x, y] = pushOffDoor(movables[id], x, y)
    if (x === startX && y === startY) break
  }
  return [x, y]
}

function pushOutOfBlock([left, top, right, bottom], x, y) {
  const nearestX = Math.min(Math.max(x, left), right)
  const nearestY = Math.min(Math.max(y, top), bottom)
  const dx = x - nearestX
  const dy = y - nearestY
  const squared = dx * dx + dy * dy
  if (squared >= BODY_RADIUS * BODY_RADIUS) return [x, y]

  if (squared > 1e-9) {
    const distance = Math.sqrt(squared)
    return [nearestX + (dx / distance) * BODY_RADIUS, nearestY + (dy / distance) * BODY_RADIUS]
  }
  // the middle of the body is inside the block: leave by the nearest side
  const ways = [
    { distance: x - left, spot: [left - BODY_RADIUS, y] },
    { distance: right - x, spot: [right + BODY_RADIUS, y] },
    { distance: y - top, spot: [x, top - BODY_RADIUS] },
    { distance: bottom - y, spot: [x, bottom + BODY_RADIUS] },
  ]
  return ways.reduce((best, way) => (way.distance < best.distance ? way : best)).spot
}

/** A wall as a line, 0.15 thick: for those that run at a slant. */
function pushOffWall([ax, ay, bx, by], x, y) {
  const [alongX, alongY] = [bx - ax, by - ay]
  const share = ((x - ax) * alongX + (y - ay) * alongY) / (alongX * alongX + alongY * alongY)
  const nearest = Math.min(1, Math.max(0, share))
  const [dx, dy] = [x - ax - alongX * nearest, y - ay - alongY * nearest]
  const distance = Math.hypot(dx, dy)
  const room = BODY_RADIUS + 0.075
  if (distance >= room || distance <= 1e-6) return [x, y]
  return [x + (dx / distance) * (room - distance), y + (dy / distance) * (room - distance)]
}

function pushOffDoor(door, x, y) {
  const room = BODY_RADIUS + 0.02
  const { dx, dy, distance } = awayFromDoor(door, x, y)
  if (distance >= room || distance <= 1e-6) return [x, y]
  return [x + (dx / distance) * (room - distance), y + (dy / distance) * (room - distance)]
}

export function isFree(x, y) {
  const [freeX, freeY] = pushOut(x, y)
  return Math.hypot(freeX - x, freeY - y) < 1e-4
}

// ---------------------------------------------------------------- walking

/** Walk, sliding along what is in the way. Small steps, so that nothing is jumped through. */
export function step(dx, dy) {
  const parts = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 0.05))
  let moved = 0
  for (let i = 0; i < parts; i++) {
    const [x, y] = pushOut(me.x + dx / parts, me.y + dy / parts)
    const floor = floorAt(x, y, me.z)
    if (floor === null || !isFree(x, y)) break
    moved += Math.hypot(x - me.x, y - me.y)
    me.x = x
    me.y = y
    me.z = floor
  }
  state.walked += moved
  return moved
}

const pressed = (code) => (pressedKeys.has(code) ? 1 : 0)

/** One frame on foot. */
export function walk(seconds) {
  const turn = pressed('ArrowLeft') - pressed('ArrowRight')
  if (turn) {
    me.yaw += turn * 1.7 * seconds
    redraw()
  }
  const forward = pressed('KeyW') + pressed('ArrowUp') - pressed('KeyS') - pressed('ArrowDown') - joystick.y
  const sideways = pressed('KeyD') - pressed('KeyA') + joystick.x
  if (Math.hypot(forward, sideways) > 0.05) walkBy(forward, sideways, seconds)
  else if (state.goal) walkToGoal(seconds)
  easeStep(seconds)

  const bob = Math.sin((state.walked * Math.PI * 2) / 0.68) * 0.009 * state.stepStrength
  const climb = me.z - me.eyes
  if (climb) {
    me.eyes = Math.abs(climb) < 0.002 ? me.z : me.eyes + climb * Math.min(1, seconds * 11)
    redraw()
  }
  camera.position.set(me.x, me.eyes + EYE_HEIGHT + bob, me.y)
  camera.rotation.set(me.pitch, me.yaw, 0)
}

function walkBy(forward, sideways, seconds) {
  const distance = (WALKING_SPEED * seconds) / Math.max(1, Math.hypot(forward, sideways))
  const sin = Math.sin(me.yaw)
  const cos = Math.cos(me.yaw)
  step((-sin * forward + cos * sideways) * distance, (-cos * forward - sin * sideways) * distance)
  redraw()
}

/** Towards the spot you clicked, until you are there or something stops you. */
function walkToGoal(seconds) {
  const { goal } = state
  const dx = goal.x - me.x
  const dy = goal.y - me.y
  const remaining = Math.hypot(dx, dy)
  const distance = Math.min(remaining, WALKING_SPEED * seconds)
  const moved = remaining > 0.02 ? step((dx / remaining) * distance, (dy / remaining) * distance) : 0
  goal.stuckFor = moved < distance * 0.25 ? goal.stuckFor + seconds : 0
  if (remaining < 0.05 || goal.stuckFor > 0.35) state.goal = null
  redraw()
}

/** The head goes up and down a little with each step; it starts and stops softly. */
function easeStep(seconds) {
  const target = state.walked > state.walkedBefore && !prefersStillness.matches ? 1 : 0
  state.walkedBefore = state.walked
  if (state.stepStrength === target) return
  const missing = target - state.stepStrength
  state.stepStrength += Math.sign(missing) * Math.min(Math.abs(missing), seconds * 5)
  redraw()
}
