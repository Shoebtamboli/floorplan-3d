// The lift: the car, its doors, and the buttons to call it and to choose a floor.
import * as THREE from 'three'
import { isInLift, lift } from './lift-place.js'
import { materialFor } from './materials.js'
import { $, BODY_RADIUS, clickable, floors, plan, redraw, state } from './setup.js'
import { me } from './walk.js'

const SPEED = 1 // metres a second
const HIGH = 2.2 // the car inside
const STAYS_OPEN = 5 // seconds

const room = plan.stairs?.room
const car = new THREE.Group()
const leaves = [] // { mesh, shut: x, slides: metres, level: the landing it belongs to, or null for the car }
let wanted = null // the landing it has been sent to
let speed = 0
let openFor = 0

// ---------------------------------------------------------------- the shapes

function box(parent, x0, x1, y0, y1, z0, z1, name) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, z1 - z0, Math.abs(y1 - y0)), materialFor(name, room, false))
  mesh.position.set((x0 + x1) / 2, (z0 + z1) / 2, (y0 + y1) / 2)
  mesh.userData = { kind: 'lift', room, name }
  parent.add(mesh)
  return mesh
}

/** A sliding leaf: glass in a thin black frame. */
function leaf(parent, x0, x1, y, high, slides, level) {
  const group = new THREE.Group()
  const [a, b] = [y - 0.008, y + 0.008]
  const rim = 0.03
  box(group, x0, x0 + rim, a, b, 0.005, high, 'black')
  box(group, x1 - rim, x1, a, b, 0.005, high, 'black')
  box(group, x0 + rim, x1 - rim, a, b, 0.005, 0.06, 'black')
  box(group, x0 + rim, x1 - rim, a, b, high - rim, high, 'black')
  const pane = box(group, x0 + rim, x1 - rim, y - 0.003, y + 0.003, 0.06, high - rim, 'rail')
  pane.userData.onClick = useLift
  clickable.push(pane)
  group.position.y = level ?? 0
  group.userData.room = room // stays in sight while you walk below the house
  parent.add(group)
  leaves.push({ group, slides, level })
}

function doors(parent, y, level) {
  const [from, to, high] = lift.door
  const middle = (from + to) / 2
  const behind = -lift.front * 0.018 // the two leaves pass each other
  leaf(parent, from, middle + 0.01, y + behind / 2, high, to - from, level)
  leaf(parent, middle - 0.01, to, y - behind / 2, high, (to - from) / 2, level)
}

export function buildLift() {
  if (!lift) return
  const [x0, y0, x1, y1] = lift.car
  const { front, glass, door } = lift
  const [face, back] = front > 0 ? [y1, y0] : [y0, y1]
  const wall = -front * 0.02 // thickness, away from the room

  box(car, x0, x1, y0, y1, -0.08, 0, 'black')
  clickable.push(box(car, x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, -0.01, 0.004, 'wood'))
  box(car, x0, x1, y0, y1, HIGH, HIGH + 0.06, 'black')
  box(car, x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, HIGH - 0.01, HIGH, 'white')
  box(car, (x0 + x1) / 2 - 0.25, (x0 + x1) / 2 + 0.25, (y0 + y1) / 2 - 0.25, (y0 + y1) / 2 + 0.25, HIGH - 0.02, HIGH - 0.01, `glow globe ${room}`)
  box(car, x0, x1, Math.min(back, back - wall), Math.max(back, back - wall), 0, HIGH, 'walnut')
  box(car, x0, x1, Math.min(face, face + wall), Math.max(face, face + wall), door[2], HIGH, 'black')
  for (const [a, b] of [
    [x0, x0 + 0.01],
    [x1 - 0.01, x1],
  ])
    box(car, a, b, y0 + 0.03, y1, 0, HIGH, 'rail')
  for (const x of [x0, x1 - 0.03]) {
    for (const y of [y0, y1 - 0.03]) box(car, x, x + 0.03, y, y + 0.03, 0, HIGH, 'black')
    const inner = x === x0 ? [x + 0.04, x + 0.07] : [x - 0.04, x - 0.01]
    box(car, ...inner, y0 + 0.1, y1 - 0.1, 0.88, 0.91, 'brass')
  }
  // beside the door: the panel with a button for every floor
  const panel = [Math.min(face, face - front * 0.02), Math.max(face, face - front * 0.02)]
  box(car, door[1] + 0.02, x1, ...panel, 0, HIGH, 'walnut')
  const knobs = [Math.min(face - front * 0.02, face - front * 0.03), Math.max(face - front * 0.02, face - front * 0.03)]
  const centre = (door[1] + x1) / 2 + 0.01
  box(car, centre - 0.07, centre + 0.07, ...knobs, 0.98, 1.46, 'black')
  lift.stops.forEach((_, i) => {
    const y = face - front * 0.034
    box(car, centre - 0.02, centre + 0.02, y - 0.005, y + 0.005, 1.03 + i * 0.08, 1.07 + i * 0.08, 'brass')
  })

  doors(car, glass - front * 0.058, null)
  car.userData.room = room
  const { group } = floors[0]
  group.add(car)
  for (const level of lift.stops) doors(group, glass - front * 0.019, level)
  placeLift()
}

function placeLift() {
  car.position.y = lift.z
  const eased = lift.open * lift.open * (3 - 2 * lift.open)
  for (const { group, slides, level } of leaves) {
    const isHere = level === null || Math.abs(level - lift.z) < 0.01
    group.position.x = isHere ? slides * eased : 0
  }
  redraw()
}

// ---------------------------------------------------------------- driving

const stopNear = (z) => lift.stops.findIndex((level) => Math.abs(level - z) < 0.3)

const inside = () => state.mode === 'walk' && isInLift(me.x, me.y) && Math.abs(me.z - lift.z) < 0.3

/** Would the doors shut on you? */
function standsInDoor() {
  const { well, car: floor, front, door } = lift
  if (state.mode !== 'walk' || Math.abs(me.z - lift.z) > 0.3) return false
  const [a, b] = front > 0 ? [floor[3], well[3]] : [well[1], floor[1]]
  const nearest = [Math.min(Math.max(me.x, door[0]), door[1]), Math.min(Math.max(me.y, a), b)]
  return Math.hypot(me.x - nearest[0], me.y - nearest[1]) < BODY_RADIUS + 0.01
}

export function sendLift(stop) {
  wanted = lift.stops[stop]
  if (Math.abs(wanted - lift.z) < 0.01) openFor = 0
  if (inside()) state.goal = null
  redraw()
}

function walkIn() {
  const [x0, y0, x1, y1] = lift.car
  state.goal = { x: (x0 + x1) / 2, y: (y0 + y1) / 2, stuckFor: 0 }
  redraw()
}

/** What a click on its doors does: bring it here, or open it. In the car the buttons below choose. */
function useLift() {
  const here = stopNear(me.z)
  if (here >= 0) sendLift(here)
}

/** One frame. The doors shut, the car goes, the doors open; then they wait a while and shut again. */
export function moveLift(seconds) {
  if (!lift) return
  const missing = wanted === null ? 0 : wanted - lift.z
  const isRiding = inside()
  if (Math.abs(missing) > 1e-6) {
    if (lift.open > 0) {
      if (standsInDoor()) stepAside(seconds, isRiding)
      else setOpen(lift.open - seconds / 0.9)
    } else {
      // softly off, and softly to a halt
      speed = Math.min(SPEED, speed + seconds * 0.9, Math.sqrt(2 * 0.8 * Math.abs(missing)) + 0.02)
      const way = Math.min(Math.abs(missing), speed * seconds)
      lift.z = way >= Math.abs(missing) - 1e-6 ? wanted : lift.z + Math.sign(missing) * way
      if (isRiding) me.z = me.eyes = lift.z
      placeLift()
    }
  } else if (wanted !== null) {
    speed = 0
    if (lift.open < 1) setOpen(lift.open + seconds / 0.9)
    else if ((openFor += seconds) > STAYS_OPEN && !isRiding && !standsInDoor()) wanted = null
  } else if (lift.open > 0) {
    if (standsInDoor()) wanted = lift.z
    else setOpen(lift.open - seconds / 0.9)
  }
  showButtons(isRiding)
}

/** Somebody in the doorway who has chosen a floor: a step back into the car. */
function stepAside(seconds, isRiding) {
  if (!isRiding) return
  me.y -= lift.front * seconds
  redraw()
}

function setOpen(open) {
  if (lift.open === 0 || open < lift.open) openFor = 0
  lift.open = Math.min(1, Math.max(0, open))
  placeLift()
}

// ---------------------------------------------------------------- the buttons on the screen

const bar = $('#lift')
let shown = ''

function showButtons(isRiding) {
  const here = stopNear(me.z)
  const [x0, y0, x1, y1] = lift.well
  const distance = Math.hypot(Math.max(x0 - me.x, 0, me.x - x1), Math.max(y0 - me.y, 0, me.y - y1))
  const isOnLanding = state.mode === 'walk' && here >= 0 && (lift.front > 0 ? me.y > y1 : me.y < y0) && distance < 1.6
  const isAway = Math.abs(lift.z - lift.stops[here]) > 0.01
  const isComing = wanted !== null && (isAway || lift.open < 1)
  let now = ''
  if (isRiding) now = `in ${here} ${wanted}`
  else if (isOnLanding && state.room === room) now = isComing ? 'coming' : isAway ? 'call' : lift.open < 1 ? 'shut' : 'open'
  if (now === shown) return
  shown = now
  const hadFocus = bar.contains(document.activeElement)
  bar.hidden = !now
  bar.replaceChildren()
  const add = (text, onclick, isCurrent) => {
    const button = document.createElement('button')
    button.className = 'pill'
    button.textContent = text
    button.disabled = !onclick
    if (isCurrent) button.setAttribute('aria-current', 'true')
    button.onclick = onclick
    bar.append(button)
  }
  if (isRiding) lift.names.forEach((name, i) => add(name, () => sendLift(i), lift.stops[i] === (wanted ?? lift.z)))
  else if (now === 'coming') add('Lift is coming', null)
  else if (now === 'call' || now === 'shut') add(isAway ? 'Call the lift' : 'Open the lift', () => sendLift(stopNear(me.z)))
  else if (now === 'open') add('Walk into the lift', walkIn)
  if (hadFocus) bar.querySelector('[aria-current], button')?.focus()
}
