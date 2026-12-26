// Start the page, then run it frame by frame. A frame is drawn only while something changes.
import { placeLabels, setMode } from './above.js'
import { momentNow, playDay, setTime, wantedExposure } from './clock.js'
import { day } from './daylight.js'
import { drawReflection, reflectionTarget } from './floor-reflection.js'
import { fitWindow } from './input.js'
import { updateNeighbourLight } from './light.js'
import { loadModel } from './model.js'
import { doorBetween, movables, moveMovables, openOrShut, openness, placeMovable } from './movables.js'
import { flipSwitch, roomRows, showSwitches } from './panel.js'
import {
  $,
  ROOMS,
  camera,
  isOn,
  lamps,
  level,
  mirrors,
  plan,
  redraw,
  renderer,
  scene,
  state,
  televisions,
} from './setup.js'
import { switchTelevision } from './television.js'
import { goTo, isFree, me, roomAt, step, walk } from './walk.js'

// ---------------------------------------------------------------- one frame

function tick(seconds) {
  const isWalking = state.mode === 'walk'
  if (isWalking) {
    walk(seconds)
    noticeRoom()
  }
  easeLamps(seconds)
  moveMovables(seconds, isWalking ? me : null)
  playDay(seconds)
  adjustEyes(seconds)
  if (state.framesToDraw > 0) {
    state.framesToDraw--
    draw()
  }
}

/** Which room are you in now? In a doorway it stays the last one. */
function noticeRoom() {
  const room = roomAt(me.x, me.y)
  if (room === state.room || (!room && state.room !== null)) return
  state.room = room
  for (const name of ROOMS) roomRows[name].row.classList.toggle('here', name === room)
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
  renderer.toneMappingExposure = state.exposure
  updateNeighbourLight(doorBetween)
  for (const { material, room, strength } of lamps) material.emissiveIntensity = strength * level[room].value
  for (const { mirror, room } of mirrors) mirror.visible = canSeeInto(room)
  drawReflection()
  renderer.render(scene, camera)
  if (state.mode === 'top') placeLabels()
}

const canSeeInto = (room) =>
  state.mode === 'walk' && (state.room === room || plan.nb[room].includes(state.room))

// ---------------------------------------------------------------- start

async function start() {
  await loadModel()
  fitWindow()
  setTime({ ...momentNow(), hour: 16.5 })
  goTo(plan.entry)
  state.room = plan.entry
  state.exposure = wantedExposure()
  shutAtOnce('Entrance')
  showSwitches()
  await prepareShaders()
  tick(0)
  document.body.classList.add('ready')

  let last = 0
  renderer.setAnimationLoop((time) => {
    tick(Math.min(0.05, (time - last) / 1000 || 0))
    last = time
  })
}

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
}

// For the tests in web/tests, and for trying things in the browser's console.
window.flat = {
  camera,
  day,
  flipSwitch,
  goTo,
  isFree,
  isOn,
  me,
  movables,
  openOrShut,
  openness,
  renderer,
  roomAt,
  setMode,
  setTime,
  state,
  step,
  switchTelevision,
  televisions,
  tick,
}

start().catch((error) => {
  console.error(error)
  $('#load').textContent = 'The flat could not be loaded. Try a recent version of Chrome, Safari or Edge.'
})
