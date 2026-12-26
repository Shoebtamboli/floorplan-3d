// Everything that opens and shuts: room doors, cupboards, wardrobes, the fridge.
import * as THREE from 'three'
import { BODY_RADIUS, floorOf, plan, redraw, redrawShadows } from './setup.js'

const angleOf = ([x, y]) => Math.atan2(-y, x)
const shortestTurn = (angle) => Math.atan2(Math.sin(angle), Math.cos(angle))
const startsSlowly = (moved) => moved * (2 - moved)

/** id -> one door. moved: 0 = as Blender built it, 1 = the other state, target = where it is heading. */
export const movables = {}

function addMovable(spec, turn, isDoor) {
  const group = new THREE.Group()
  group.position.set(spec.hinge[0], 0, spec.hinge[1])
  floorOf[spec.room || spec.rooms.find((room) => room && room !== plan.stairs?.room) || plan.entry].group.add(group)
  movables[spec.id] = { ...spec, width: spec.w, group, isDoor, turn, moved: 0, target: 0 }
}

// Room doors are built open.
for (const door of plan.doors) addMovable(door, shortestTurn(angleOf(door.closed) - angleOf(door.open)), true)

// Cupboards are built shut. Kitchen ones open a little wider than a right angle.
for (const opener of plan.openers) {
  const wide = plan.types[opener.room] === 'kitchen' ? 1.15 : 0.97
  const quarter = shortestTurn(angleOf(opener.out) - angleOf(opener.along))
  addMovable(opener, opener.kind === 'hinge' ? quarter * wide : 0, false)
}

/** 0 shut, 1 open. */
export const openness = (movable) => (movable.isDoor ? 1 - movable.moved : movable.moved)

const doorsBetween = {}
for (const { id, rooms } of plan.doors) {
  const [first, second] = rooms
  if (!first || !second) continue
  doorsBetween[`${first}|${second}`] = movables[id]
  doorsBetween[`${second}|${first}`] = movables[id]
}
export const doorBetween = (room, otherRoom) => doorsBetween[`${room}|${otherRoom}`]

/** Open or shut something; without a second value it changes to the other state. */
export function openOrShut(id, open = openness(movables[id]) < 0.5) {
  const movable = movables[id]
  movable.target = open === movable.isDoor ? 0 : 1
  if (movable.kind === 'slide' && open) {
    const other = slidingPartner(id)
    if (other) other.target = 0
  }
  redraw()
}

/** Sliding doors come in pairs, 1 with 2 and 3 with 4. Two open at once would leave nothing to see. */
function slidingPartner(id) {
  const number = Number(id.match(/\d+$/)[0])
  const partner = number % 2 ? number + 1 : number - 1
  return movables[id.replace(/\d+$/, partner)]
}

export function placeMovable({ kind, group, hinge, along, width, turn, moved }) {
  if (kind === 'slide') {
    const distance = width * 0.95 * moved
    group.position.set(hinge[0] + along[0] * distance, 0, hinge[1] + along[1] * distance)
  } else {
    group.rotation.y = turn * startsSlowly(moved)
  }
}

/** How far is a point from the leaf of a door? Also gives the way from the leaf to the point. */
export function awayFromDoor(door, x, y, moved = door.moved) {
  const [hingeX, hingeY] = door.hinge
  const angle = angleOf(door.open) + door.turn * startsSlowly(moved)
  const leafX = Math.cos(angle) * door.width
  const leafY = -Math.sin(angle) * door.width
  const along = ((x - hingeX) * leafX + (y - hingeY) * leafY) / (leafX * leafX + leafY * leafY)
  const nearest = Math.min(1, Math.max(0, along))
  const dx = x - hingeX - leafX * nearest
  const dy = y - hingeY - leafY * nearest
  return { dx, dy, distance: Math.hypot(dx, dy) }
}

/** One frame of movement. A room door waits while the person stands in its way. */
export function moveMovables(seconds, person) {
  for (const movable of Object.values(movables)) {
    const { moved, target, isDoor } = movable
    if (moved === target) continue
    const next = moved + Math.sign(target - moved) * Math.min(Math.abs(target - moved), seconds * 1.5)
    const isBlocked =
      isDoor && person && awayFromDoor(movable, person.x, person.y, next).distance < BODY_RADIUS + 0.02
    if (isBlocked) {
      redraw()
      continue
    }
    movable.moved = next
    placeMovable(movable)
    redrawShadows()
  }
}
