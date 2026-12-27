// Start the page, then run it frame by frame. A frame is drawn only while something changes.
import * as THREE from 'three'
import { placeLabels, setMode } from './above.js'
import { build, finishBuild, isBuilding, startBuild } from './build.js'
import { momentNow, playDay, setTime, wantedExposure } from './clock.js'
import { day } from './daylight.js'
import { drawReflection, reflectionTarget } from './floor-reflection.js'
import { floorNear, inStairs, isBelow, isUnderSky } from './floors.js'
import { compileHouse, drawHouse, flyOn, heading, house, loadHouse, parts, view } from './house/house.js'
import { fitWindow } from './input.js'
import { lift } from './lift-place.js'
import { moveLift, sendLift } from './lift.js'
import { updateNeighbourLight } from './light.js'
import { loadModel } from './model.js'
import { doorBetween, movables, moveMovables, openOrShut, openness, placeMovable } from './movables.js'
import { flipSwitch, roomRows, showFloor, showSwitches } from './panel.js'
import {
  $,
  ROOMS,
  camera,
  ceilings,
  floorOf,
  floors,
  isOn,
  lamps,
  level,
  mirrors,
  plan,
  redraw,
  renderer,
  scene,
  state,
  surroundingBlocks,
  televisions,
} from './setup.js'
import { updateProbes } from './probe.js'
import { switchTelevision } from './television.js'
import { isTouring, startTour, stopTour, tour } from './tour.js'
import { goTo, isFree, landAt, me, roomAt, roomHere, step, walk } from './walk.js'

// ---------------------------------------------------------------- one frame

function tick(seconds) {
  const isWalking = state.mode === 'walk'
  tour(seconds)
  build(seconds)
  if (isWalking) {
    walk(seconds)
    noticeRoom()
  }
  moveLift(seconds)
  flyOn(seconds)
  easeLamps(seconds)
  moveMovables(seconds, isWalking ? me : null)
  playDay(seconds)
  adjustEyes(seconds)
  if (state.framesToDraw > 0) {
    state.framesToDraw--
    draw()
  }
}

let lastFloor = floors[0]
/** Which room are you in now? In a doorway it stays the last one. */
function noticeRoom() {
  const room = roomHere() || (isBelow(me.z) ? '' : undefined) // '' in the open
  const floor = floorNear(me.z)
  if (room && floor !== lastFloor) showFloor((lastFloor = floor))
  if (room === state.room || (room === undefined && state.room !== null)) return
  state.room = room
  for (const name of ROOMS) roomRows[name].row.classList.toggle('here', name === room)
  if (room) showFloor(floorNear(me.z))
  showSwitches()
}

/** Lamps take about a fifth of a second to come on or go out. */
function easeLamps(seconds) {
  for (const room of ROOMS) {
    const missing = (isOn[room] ? 1 : 0) - level[room].value
    if (!missing) continue
    level[room].value += Math.sign(missing) * Math.min(Math.abs(missing), seconds / 0.22)
    redraw()
  }
}

function adjustEyes(seconds) {
  const missing = wantedExposure() - state.exposure
  if (Math.abs(missing) <= 0.004) return
  state.exposure += missing * Math.min(1, seconds * 3.2)
  redraw()
}

function draw() {
  if (state.mode === 'outside') {
    renderer.autoClear = true
    return drawHouse()
  }
  if (state.mode === 'top') showOnly(null)
  updateNeighbourLight(doorBetween)
  for (const { material, room, strength } of lamps) material.emissiveIntensity = strength * level[room].value
  for (const { mirror, room } of mirrors) mirror.visible = canSeeInto(room)
  const shadowsMoved = renderer.shadowMap.needsUpdate
  const below = isBelow(me.z)
  const onTheGround = below && !inStairs(me.x, me.y)
  const underSky = isUnderSky(me.x, me.y, me.z)
  if (house && state.mode === 'walk') showOnly(below ? 'stairs' : underSky ? 'terrace' : null)
  if (state.mode === 'walk' && !shownPart) updateProbes() // only while the rooms are there to be seen
  drawReflection()
  if (house && state.mode === 'walk') {
    // the house and the street first, then the rooms over them
    renderer.autoClear = false
    renderer.clear()
    drawHouse(onTheGround ? 'ground' : underSky ? 'terrace' : 'room')
    // From the ground you see the staircase only through its door: keep the depth of the house, and let the
    // house win where both have the same wall.
    if (onTheGround) renderer.getContext().depthRange(0.00005, 1)
    // On the terrace its door and the stairs win instead: they fill a hole in the house.
    else if (underSky) renderer.getContext().depthRange(0, 0.99999)
    else renderer.clearDepth()
    renderer.shadowMap.needsUpdate = shadowsMoved
  } else renderer.autoClear = true
  renderer.toneMapping = THREE.NeutralToneMapping
  renderer.toneMappingExposure = state.exposure
  renderer.render(scene, camera)
  renderer.getContext().depthRange(0, 1)
  if (state.mode === 'top' && !isBuilding()) placeLabels()
}

let hiddenRooms = [] // what was taken away
let shownPart = null
/** part: 'stairs', 'terrace' (with the stairs behind its door) or null for all rooms. */
function showOnly(part) {
  if (part === shownPart) return
  shownPart = part
  for (const thing of hiddenRooms) thing.visible = true
  hiddenRooms = []
  if (!part) return
  // the ceilings and the blocks around are switched by the view from above
  const stays = (thing) =>
    thing.userData.room === plan.stairs.room ||
    (part === 'terrace' && plan.types[thing.userData.room] === 'terrace') ||
    surroundingBlocks.includes(thing) ||
    ceilings.includes(thing)
  const entrance = movables.Entrance.group
  hiddenRooms = floors
    .flatMap(({ group }) => group.children)
    .filter((thing) => thing.visible && thing !== entrance && !stays(thing))
  for (const thing of hiddenRooms) thing.visible = false
}

const canSeeInto = (room) =>
  state.mode === 'walk' && (state.room === room || plan.nb[room].includes(state.room))

// ---------------------------------------------------------------- start

async function start() {
  await Promise.all([loadModel(), loadHouse()])
  fitWindow()
  setTime({ ...momentNow(), hour: 16.5 })
  goTo(plan.entry)
  state.room = plan.entry
  state.exposure = wantedExposure()
  shutAtOnce('Entrance')
  showSwitches()
  await prepareShaders()
  if (house) setUpWaysIn()
  tick(0)
  document.body.classList.add('ready')

  let last = 0
  renderer.setAnimationLoop((time) => {
    tick(Math.min(0.05, (time - last) / 1000 || 0))
    last = time
  })
}

/** A house is first seen from outside; you go in from the parking. */
function setUpWaysIn() {
  setMode('outside')
  $('#goIn').onclick = enter
  $('#goOut').onclick = () => {
    setMode('outside')
    document.body.classList.remove('open', 'clock')
  }
}

function enter() {
  landAt(house.ground.start, house.ground.floor.level)
  openOrShut('Entrance', true)
  state.room = ''
  showSwitches()
}

$('#tour').onclick = () => {
  if (isTouring()) return stopTour()
  const isOutside = state.mode === 'outside'
  if (isOutside) enter()
  else if (state.mode === 'top') setMode('walk')
  startTour({ again: isOutside })
}

$('#build').onclick = () => (isBuilding() ? finishBuild() : startBuild())

function shutAtOnce(id) {
  openOrShut(id, false)
  movables[id].moved = 1
  placeMovable(movables[id])
}

/** Prepare every shader side by side before the first picture: for the screen and for the floor's reflection. */
async function prepareShaders() {
  camera.updateMatrixWorld()
  const forScreen = renderer.compileAsync(scene, camera)
  renderer.setRenderTarget(reflectionTarget)
  const forReflection = renderer.compileAsync(scene, camera)
  renderer.setRenderTarget(null)
  await Promise.all([forScreen, forReflection])
  await compileHouse()
  renderer.toneMapping = THREE.NeutralToneMapping
}

// For the tests in web/tests, and for trying things in the browser's console.
window.flat = {
  build: { start: startBuild, isBuilding },
  camera,
  day,
  enter,
  flipSwitch,
  floorOf,
  goTo,
  heading,
  house: parts,
  isFree,
  isOn,
  lift,
  me,
  movables,
  openOrShut,
  openness,
  renderer,
  roomAt,
  sendLift,
  setMode,
  setTime,
  state,
  step,
  switchTelevision,
  televisions,
  tick,
  view,
}

start().catch((error) => {
  console.error(error)
  $('#load').textContent = 'The flat could not be loaded. Try a recent version of Chrome, Safari or Edge.'
})
