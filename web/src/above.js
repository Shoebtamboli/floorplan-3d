// The view from above, with room names and the compass.
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { house, showHouse } from './house/house.js'
import { outside } from './outside.js'
import {
  $,
  CENTER_X,
  CENTER_Y,
  HALF_DEPTH,
  HALF_WIDTH,
  ROOMS,
  camera,
  ceilings,
  cutOff,
  floorOf,
  floors,
  onlyFromAbove,
  plan,
  redraw,
  redrawShadows,
  renderer,
  state,
  surroundingBlocks,
  walkingLens,
} from './setup.js'
import { goTo } from './walk.js'

const degrees = (radians) => (radians * 180) / Math.PI
const radians = (angle) => (angle * Math.PI) / 180

export const orbit = new OrbitControls(camera, renderer.domElement)
orbit.enabled = false
orbit.enableDamping = false
orbit.maxPolarAngle = 1.25
orbit.minDistance = 5
orbit.maxDistance = 90
orbit.addEventListener('change', redraw)

// ---------------------------------------------------------------- room names and compass

/** Without "2nd " in front: where it stands, the floor is clear. */
export const nameOf = (room) => room.slice((floorOf[room].prefix || '').length)

export const roomTags = {}
for (const room of ROOMS) {
  const tag = document.createElement('button')
  tag.className = 'tag'
  tag.textContent = nameOf(room)
  tag.onclick = () => goTo(room)
  $('#tags').append(tag)
  roomTags[room] = tag
}

const winds = ['North', 'East', 'South', 'West'].map((name, i) => {
  const label = document.createElement('span')
  label.className = name === 'North' ? 'wind n' : 'wind'
  label.textContent = name
  $('#tags').append(label)
  return { bearing: i * 90, label }
})

const screenPoint = new THREE.Vector3()

/** Move a label to where a point of the flat is on the screen, at least margin pixels from the sides. */
export function pinLabel(label, x, height, y, margin = -Infinity) {
  screenPoint.set(x, height, y).project(camera)
  const across = ((screenPoint.x + 1) / 2) * innerWidth
  const down = ((1 - screenPoint.y) / 2) * innerHeight
  const kept = Math.min(innerWidth - margin, Math.max(margin, across))
  label.style.transform = `translate(-50%,-50%) translate(${kept}px,${down}px)`
  return { across, down }
}

export function placeLabels() {
  const { level } = state.shownFloor
  for (const room of ROOMS) {
    roomTags[room].hidden = floorOf[room] !== state.shownFloor
    const [left, top, right, bottom] = plan.rooms[room][0]
    pinLabel(roomTags[room], (left + right) / 2, level + 1.6, (top + bottom) / 2)
  }
  // on the plan a bearing points to (-sin, cos) of its angle from the side the flat faces
  for (const { bearing, label } of winds) {
    const angle = radians(bearing - state.facing)
    const x = CENTER_X - Math.sin(angle) * (HALF_WIDTH + 2.3)
    const y = CENTER_Y + Math.cos(angle) * (HALF_DEPTH + 2.4)
    pinLabel(label, x, level + 1.4, y, 24)
  }
  const upOnScreen = state.facing + 180 - degrees(orbit.getAzimuthalAngle())
  $('#rose g').setAttribute('transform', `rotate(${-upOnScreen} 50 50)`)
}

// ---------------------------------------------------------------- walking or looking from above

const hasSidePanels = () => innerWidth > 720 && innerHeight > 560

/** The part of the picture to show: from above, the flat sits between the clock and the list of rooms. */
export function frameCamera() {
  if (state.mode === 'walk') camera.fov = walkingLens()
  if (state.mode === 'top' && hasSidePanels())
    camera.setViewOffset(innerWidth, innerHeight, -30, 0, innerWidth, innerHeight)
  else camera.clearViewOffset()
  camera.updateProjectionMatrix()
}

export function setMode(mode) {
  const isTop = mode === 'top'
  state.mode = mode
  state.room = null // main.js finds it again
  document.body.classList.toggle('top', isTop)
  $('#modeBtn').textContent = isTop ? 'Walk inside' : 'View from above'
  orbit.enabled = isTop
  if (!house) outside.group.visible = !isTop
  for (const mesh of [...ceilings, ...surroundingBlocks]) mesh.visible = !isTop
  for (const mesh of onlyFromAbove) mesh.visible = isTop
  for (const floor of floors) floor.group.visible = !isTop || floor === state.shownFloor

  cutOff.constant = isTop ? state.shownFloor.level + plan.H + 0.01 : 1e4
  if (isTop) lookFromAbove()
  showHouse(mode === 'outside')
  if (mode !== 'outside') frameCamera()
  redrawShadows()
}

function lookFromAbove() {
  const flatSize = Math.max(HALF_WIDTH / 7.8, HALF_DEPTH / 5.35)
  const forScreen = hasSidePanels() ? (1.42 * innerHeight) / (innerWidth - 580) : 1.42 / camera.aspect
  const distance = flatSize * Math.max(1.06, forScreen)
  const { level } = state.shownFloor
  orbit.target.set(CENTER_X, level, CENTER_Y)
  camera.position.set(CENTER_X, level + 18.5 * distance, CENTER_Y + 4 * distance)
  camera.fov = 45
  orbit.update()
}
