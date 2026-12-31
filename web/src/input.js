// Mouse, touch, keyboard and joystick.
import * as THREE from 'three'
import { frameCamera } from './above.js'
import { isBuilding } from './build.js'
import { floorAt, isBelow } from './floors.js'
import { reflectionTarget } from './floor-reflection.js'
import { fitHouse } from './house/house.js'
import { isMeasuring, measureAt, measureRoom, pieceAt } from './measure.js'
import { openOrShut } from './movables.js'
import { flipSwitch } from './panel.js'
import { $, camera, ceilings, clickable, plan, redraw, renderer, state } from './setup.js'
import { goTo, joystick, me, pressedKeys, roomAt, roomHere } from './walk.js'

const canvas = renderer.domElement
const raycaster = new THREE.Raycaster()

const hideHint = () => $('#hint').classList.add('gone')

// ---------------------------------------------------------------- what is under the pointer

/** What was taken away cannot be clicked. */
const firstHit = () =>
  raycaster.intersectObjects(
    clickable.filter((mesh) => mesh.visible && (state.mode === 'walk' || !ceilings.includes(mesh))),
    false,
  )[0]

function hitAt(event) {
  const box = canvas.getBoundingClientRect()
  const x = ((event.clientX - box.left) / box.width) * 2 - 1
  const y = 1 - ((event.clientY - box.top) / box.height) * 2
  raycaster.setFromCamera(new THREE.Vector2(x, y), camera)
  return firstHit()
}

/** The room whose lamps a click switches: on its switch, or on a lamp itself. */
function roomToSwitch(hit) {
  if (!hit || hit.distance >= 6) return null
  const { kind, name = '', room } = hit.object.userData
  return kind === 'switch' || name.startsWith('glow') ? room : null
}

/** Outside on the ground there is nothing to hit but the ground itself. */
function groundAhead() {
  if (state.mode !== 'walk' || !isBelow(me.z)) return null
  const { origin, direction } = raycaster.ray
  const distance = (me.z - origin.y) / direction.y
  if (!(distance > 0 && distance < 25)) return null
  return { distance, point: raycaster.ray.at(distance, new THREE.Vector3()), object: { userData: {} } }
}

const clickActionOf = (hit) => (hit && hit.distance < 5 ? hit.object.userData.onClick : null)

// ---------------------------------------------------------------- drag to look, click to act

let drag = null // { id, x, y, distance, startedAt }

canvas.addEventListener('pointerdown', (event) => {
  if (drag) return
  drag = {
    id: event.pointerId,
    x: event.clientX,
    y: event.clientY,
    distance: 0,
    startedAt: performance.now(),
  }
  canvas.setPointerCapture(event.pointerId)
})

canvas.addEventListener('pointermove', (event) => {
  if (event.pointerId === drag?.id) lookAround(event)
  else if (!drag && event.pointerType === 'mouse' && state.mode === 'walk') {
    const hit = hitAt(event)
    const isPiece = isMeasuring() && hit && pieceAt(hit.point)
    canvas.style.cursor = isPiece || roomToSwitch(hit) || clickActionOf(hit) ? 'pointer' : 'grab'
  }
})

function lookAround(event) {
  const dx = event.clientX - drag.x
  const dy = event.clientY - drag.y
  drag.x = event.clientX
  drag.y = event.clientY
  drag.distance += Math.abs(dx) + Math.abs(dy)
  if (state.mode !== 'walk' || drag.distance <= 4) return

  const speed = 0.0042 * (event.pointerType === 'touch' ? 1.35 : 1)
  me.yaw += dx * speed
  me.pitch = THREE.MathUtils.clamp(me.pitch + dy * speed, -1.25, 1.25)
  state.looksFreely = 2
  canvas.style.cursor = 'grabbing'
  redraw()
}

function endDrag(event) {
  if (event.pointerId !== drag?.id) return
  const { distance, startedAt } = drag
  drag = null
  canvas.style.cursor = 'grab'
  const isClick = event.type === 'pointerup' && distance <= 6 && performance.now() - startedAt <= 500
  if (!isClick || state.mode === 'outside' || isBuilding()) return
  const hit = hitAt(event) || groundAhead()
  if (!hit || (isMeasuring() && measureAt(hit.point))) return
  if (state.mode === 'top') clickFromAbove(hit)
  else clickInside(hit)
}
canvas.addEventListener('pointerup', endDrag)
canvas.addEventListener('pointercancel', endDrag)

function clickFromAbove(hit) {
  const room = roomAt(hit.point.x, hit.point.z, state.shownFloor.level)
  if (!room) return
  if (isMeasuring()) measureRoom(room)
  else goTo(room)
}

function clickInside(hit) {
  const room = roomToSwitch(hit)
  const onClick = clickActionOf(hit)
  const floor = floorAt(hit.point.x, hit.point.z, hit.point.y)
  const isFloor = floor !== null && Math.abs(hit.point.y - floor) < 0.2
  if (room) flipSwitch(room)
  else if (onClick) onClick()
  else if (isFloor) {
    state.goal = { x: hit.point.x, y: hit.point.z, stuckFor: 0 }
    hideHint()
    redraw()
  }
}

// ---------------------------------------------------------------- keyboard

const WALKING_KEYS = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']

addEventListener('keydown', (event) => {
  const isForPage =
    event.metaKey || event.ctrlKey || event.altKey || /INPUT|SELECT/.test(event.target.tagName)
  if (isForPage || state.mode !== 'walk') return
  if (WALKING_KEYS.includes(event.code)) {
    pressedKeys.add(event.code)
    state.goal = null
    event.preventDefault()
    hideHint()
    redraw()
  }
  if (event.repeat) return
  if (event.code === 'KeyE') useWhatIsAhead()
  if (event.code === 'KeyL') switchThisRoom()
})
addEventListener('keyup', (event) => pressedKeys.delete(event.code))
addEventListener('blur', () => pressedKeys.clear())

/** E: whatever you look at, else the door beside you. */
function useWhatIsAhead() {
  raycaster.setFromCamera(new THREE.Vector2(0, 0), camera)
  const onClick = clickActionOf(firstHit())
  if (onClick) onClick()
  else useNearestDoor()
}

function useNearestDoor() {
  const distanceTo = ({ hinge, z = 0 }) => Math.hypot(hinge[0] - me.x, hinge[1] - me.y, (z - me.z) * 3)
  const nearest = plan.doors.reduce((best, door) => (distanceTo(door) < distanceTo(best) ? door : best))
  if (distanceTo(nearest) < 1.6) openOrShut(nearest.id)
}

/** L: the lamps of the room you are in. */
function switchThisRoom() {
  const room = roomHere()
  if (room) flipSwitch(room)
}

// ---------------------------------------------------------------- joystick, on phones

const pad = $('#stick')
const knob = pad.firstElementChild
let padPointer = null

function moveJoystick(event) {
  if (event.pointerId !== padPointer) return
  const box = pad.getBoundingClientRect()
  const x = (event.clientX - box.left - box.width / 2) / 44
  const y = (event.clientY - box.top - box.height / 2) / 44
  const length = Math.max(1, Math.hypot(x, y))
  joystick.x = x / length
  joystick.y = y / length
  knob.style.transform = `translate(${joystick.x * 36}px,${joystick.y * 36}px)`
  state.goal = null
  hideHint()
  redraw()
}

function releaseJoystick() {
  padPointer = null
  joystick.x = 0
  joystick.y = 0
  knob.style.transform = ''
}

pad.addEventListener('pointerdown', (event) => {
  padPointer = event.pointerId
  pad.setPointerCapture(padPointer)
  moveJoystick(event)
})
pad.addEventListener('pointermove', moveJoystick)
pad.addEventListener('pointerup', releaseJoystick)
pad.addEventListener('pointercancel', releaseJoystick)

// ---------------------------------------------------------------- window

export function fitWindow() {
  renderer.setSize(innerWidth, innerHeight, false)
  const third = renderer.getPixelRatio() / 3
  reflectionTarget.setSize(Math.round(innerWidth * third), Math.round(innerHeight * third))
  camera.aspect = innerWidth / innerHeight
  if (state.mode === 'outside') camera.updateProjectionMatrix()
  else frameCamera()
  fitHouse()
  redraw()
}
addEventListener('resize', fitWindow)
