// The walkthrough: it walks by itself, slowly, to every room, and looks around in each.
import { blocksAt, floorAt, floorNear, wallsAt } from './floors.js'
import { awayFromDoor, movables, openOrShut } from './movables.js'
import { $, BODY_RADIUS, ROOMS, floorOf, floors, plan, redraw, state } from './setup.js'
import { goTo, joystick, me, pressedKeys, step } from './walk.js'

const SPEED = 0.8 // metres a second, half of walking yourself
const TURN = 0.8 // radians a second, at most
const CELL = 0.1 // metres between the spots tried on the way
const AHEAD = 0.35 // metres: walk towards this point of the way, so corners come out round

const button = $('#tour')
const seen = new Set()
let leg = null // { room, way: [{ x, y, z }], at, stuckFor, lookedFor }
let search = null // for the way of the next leg: { rooms, steps, isDone, found }
let last = null // where the tour left you: anywhere else means somebody moved you
let screenLock = null

const area = (room) => plan.rooms[room].reduce((sum, [left, top, right, bottom]) => sum + (right - left) * (bottom - top), 0)
const shortestTurn = (angle) => Math.atan2(Math.sin(angle), Math.cos(angle))
const clamp = (value, limit) => Math.min(limit, Math.max(-limit, value))

const STOPS = ROOMS.filter((room) => !['stairs', 'lobby', 'passage'].includes(plan.types[room])) // you come through these anyway

// ---------------------------------------------------------------- finding the way

/** Metres to the nearest thing in the way, with every door open. */
function roomAround(x, y, z) {
  let nearest = Infinity
  for (const [left, top, right, bottom] of blocksAt(z))
    nearest = Math.min(nearest, Math.hypot(Math.max(left - x, 0, x - right), Math.max(top - y, 0, y - bottom)))
  for (const [ax, ay, bx, by] of wallsAt(z)) {
    const [alongX, alongY] = [bx - ax, by - ay]
    const share = ((x - ax) * alongX + (y - ay) * alongY) / (alongX * alongX + alongY * alongY)
    const onWall = Math.min(1, Math.max(0, share))
    nearest = Math.min(nearest, Math.hypot(x - ax - alongX * onWall, y - ay - alongY * onWall) - 0.075)
  }
  for (const { id, z: level = 0 } of plan.doors)
    if (Math.abs(level - z) < 1.5) nearest = Math.min(nearest, awayFromDoor(movables[id], x, y, 0).distance)
  return nearest
}

const AROUND = [-1, 0, 1].flatMap((i) => [-1, 0, 1].map((j) => [i, j])).filter(([i, j]) => i || j)

/** The way to whichever of these rooms is nearest on foot, keeping off walls and furniture. null: no way.
 *  It pauses often, so that the picture never waits for it. */
function* findWay(rooms) {
  const [startX, startY] = [me.x, me.y]
  const best = new Map()
  const price = new Map() // what a step to this spot costs, times its length; Infinity: something is there
  const queue = [] // cost -> spots
  const add = (spot, cost) => {
    if (best.get(spot.key) <= cost) return
    best.set(spot.key, cost)
    ;(queue[cost] ||= []).push(spot)
  }
  // two flights of the stairs can lie over one spot: the height tells them apart
  const keyOf = (i, j, z) => (i + 1000) * 2e5 + (j + 1000) * 100 + Math.round(z * 2) + 50
  const priceOf = ({ x, y, z, key }) => {
    if (!price.has(key)) {
      const around = roomAround(x, y, z)
      price.set(key, around < BODY_RADIUS + 0.01 ? Infinity : 1 + Math.max(0, 0.45 - around) * 10)
    }
    return price.get(key)
  }
  add({ i: 0, j: 0, x: startX, y: startY, z: me.z, key: keyOf(0, 0, me.z) }, 0)
  let sinceBreak = 0
  for (let cost = 0; cost < queue.length; cost++)
    for (const spot of queue[cost] || []) {
      if (best.get(spot.key) < cost) continue
      if (++sinceBreak % 50 === 0) yield
      const room = rooms.find(
        (name) =>
          Math.hypot(plan.start[name][0] - spot.x, plan.start[name][1] - spot.y) < 0.13 &&
          Math.abs(floorOf[name].level - spot.z) < 0.3,
      )
      if (room) {
        const way = []
        for (let back = spot; back; back = back.before) way.unshift(back)
        return { room, way }
      }
      for (const [i, j] of AROUND) {
        const next = { i: spot.i + i, j: spot.j + j, before: spot }
        next.x = startX + next.i * CELL
        next.y = startY + next.j * CELL
        next.z = floorAt(next.x, next.y, spot.z)
        if (next.z === null) continue
        next.key = keyOf(next.i, next.j, next.z)
        const each = priceOf(next)
        if (each < Infinity) add(next, cost + Math.round((i && j ? 14 : 10) * each))
      }
    }
  return null
}

/** This floor first, then up, then what lies below. */
function roomsNext() {
  const here = floors.indexOf(floorNear(me.z))
  for (const floor of [...floors.slice(here), ...floors.slice(0, here).reverse()]) {
    const rooms = STOPS.filter((room) => !seen.has(room) && floorOf[room] === floor)
    if (rooms.length) return rooms
  }
  return null
}

/** Look for the next way for a few milliseconds. You stand still meanwhile, mostly looking around. */
function planNext() {
  search ||= { rooms: roomsNext() }
  if (!search.rooms || search.isDone) return
  search.steps ||= findWay(search.rooms)
  const until = performance.now() + 5
  while (!search.isDone && performance.now() < until) {
    const { done, value } = search.steps.next()
    if (done) Object.assign(search, { isDone: true, found: value })
  }
}

function nextLeg() {
  planNext()
  const { rooms, isDone, found } = search
  if (!rooms) {
    seen.clear()
    return stopTour()
  }
  if (!isDone) return
  if (!found) goTo(rooms[0]) // no way on foot: stand there at once
  search = null
  leg = { room: rooms[0], way: [], ...found, at: 0, stuckFor: 0, lookedFor: null }
  for (const { id, z = 0 } of plan.doors) {
    const isOnTheWay = (spot) => Math.abs(spot.z - z) < 1 && awayFromDoor(movables[id], spot.x, spot.y, 1).distance < 0.15
    if (leg.way.some(isOnTheWay)) openOrShut(id, true)
  }
}

// ---------------------------------------------------------------- walking and looking

/** Turn softly; returns how far there is to go. Whoever drags the picture looks where they like. */
function turnTo(yaw, pitch, seconds) {
  if (state.looksFreely > 0) return 0
  const missing = shortestTurn(yaw - me.yaw)
  me.yaw += clamp(missing * 2, TURN) * seconds
  me.pitch += clamp((pitch - me.pitch) * 1.5, 0.4) * seconds
  return missing
}

function walkOn(seconds) {
  const { way } = leg
  while (leg.at < way.length - 1 && Math.hypot(way[leg.at].x - me.x, way[leg.at].y - me.y) < AHEAD) leg.at++
  const goal = way[leg.at]
  const view = way[Math.min(way.length - 1, leg.at + 8)]
  const far = Math.hypot(view.x - me.x, view.y - me.y)
  // on the stairs you look up or down a little
  const pitch = -0.08 + (far > 0.3 ? 0.6 * Math.atan2(view.z - me.z, far) : 0)
  const missing = far > 0.3 ? turnTo(Math.atan2(me.x - view.x, me.y - view.y), pitch, seconds) : 0

  const [dx, dy] = [goal.x - me.x, goal.y - me.y]
  const remaining = Math.hypot(dx, dy)
  if (remaining < 0.05) return (leg.lookedFor = 0)
  const distance = Math.min(remaining, SPEED * Math.max(0, Math.cos(missing)) * seconds)
  if (!distance) return
  const moved = step((dx / remaining) * distance, (dy / remaining) * distance)
  leg.stuckFor = moved < distance * 0.25 ? leg.stuckFor + seconds : 0
  if (leg.stuckFor > 2) {
    goTo(leg.room)
    leg.lookedFor = 0
  }
}

/** To the best side of the room, then a slow look to the left and to the right. */
function lookAround(seconds) {
  const [x, y, lookX, lookY] = plan.start[leg.room]
  const isSmall = area(leg.room) < 6
  const time = isSmall ? 2 : 8
  const sway = isSmall ? 0 : 0.6 * Math.sin((leg.lookedFor / time) * Math.PI * 2)
  const missing = turnTo(Math.atan2(x - lookX, y - lookY) + sway, -0.12, seconds)
  if (leg.lookedFor || Math.abs(missing) < 0.15) leg.lookedFor += seconds
  seen.add(leg.room)
  planNext()
  if (leg.lookedFor < time) return
  leg = null
}

// ---------------------------------------------------------------- start and stop

export const isTouring = () => last !== null

function showButton() {
  button.textContent = isTouring() ? 'Stop walkthrough' : seen.size ? 'Continue walkthrough' : 'Start walkthrough'
}

/** From where you stand. After a stop it goes on with the rooms that are left. */
export function startTour({ again = false } = {}) {
  if (again) seen.clear()
  leg = search = null
  last = { x: me.x, y: me.y }
  state.goal = null
  state.looksFreely = 0
  $('#hint').classList.add('gone')
  document.body.classList.remove('open', 'clock')
  showButton()
  // a phone would switch its screen off: nobody touches it
  navigator.wakeLock
    ?.request('screen')
    .then((lock) => (isTouring() ? (screenLock = lock) : lock.release()))
    .catch(() => {})
}

export function stopTour() {
  leg = search = null
  last = null
  screenLock?.release()
  screenLock = null
  showButton()
}

/** One frame. Whoever walks, clicks the floor or picks a room takes over. */
export function tour(seconds) {
  if (!isTouring()) return
  const wasMoved = Math.hypot(me.x - last.x, me.y - last.y) > 0.3
  if (state.mode !== 'walk' || state.goal || pressedKeys.size || joystick.x || joystick.y || wasMoved) return stopTour()
  state.looksFreely = Math.max(0, state.looksFreely - seconds)
  if (!leg) nextLeg()
  if (!leg) return
  if (leg.lookedFor === null && leg.way.length) walkOn(seconds)
  else lookAround(seconds)
  last = { x: me.x, y: me.y }
  redraw()
}
showButton()
