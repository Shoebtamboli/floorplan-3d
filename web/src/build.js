// "Watch it build": the plan lies flat, the walls rise out of it, the rooms are furnished one after the other,
// and you end up standing inside.
import * as THREE from 'three'
import { nameOf, orbit, setMode } from './above.js'
import { outside } from './outside.js'
import { isOnWall, takeApart } from './pieces.js'
import { showSwitches } from './panel.js'
import { area, drawPlan, sizeOf, wallsAt } from './plan-drawing.js'
import {
  $,
  CENTER_X,
  CENTER_Y,
  EYE_HEIGHT,
  HALF_DEPTH,
  HALF_WIDTH,
  camera,
  ceilings,
  flatGroup,
  floorOf,
  isOn,
  packed,
  plan,
  redraw,
  redrawShadows,
  renderer,
  scene,
  state,
  surroundingBlocks,
} from './setup.js'
import { goTo } from './walk.js'

const LOW = 1.1 // the walls stop here until the furniture stands
const LAND = 0.55 // seconds for a thing to land
const FLY = 3.2 // seconds to fly inside

const PAPER = new THREE.Color('#f3ede2') // as in plan-drawing.js
const button = $('#build')
const caption = $('#story')
const wallTop = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e4)
const smooth = (x) => THREE.MathUtils.smootherstep(x, 0, 1)
const overshoot = (x) => 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2

let show = null // everything about the running film

export const isBuilding = () => show !== null

// ---------------------------------------------------------------- getting ready

/** Rooms in the order you would walk through them. */
function roomsInOrder(floor) {
  const start = floor.rooms.includes(plan.entry) ? plan.entry : floor.rooms[0]
  const order = [start]
  for (const room of order)
    for (const next of plan.nb[room] || []) if (floor.rooms.includes(next) && !order.includes(next)) order.push(next)
  return [...order, ...floor.rooms.filter((room) => !order.includes(room))]
}

/** Things on a wall, and stairs that lead further up, come when the wall behind them is there. */
const needsWall = (box, level) => box.min.y > level + 1 || box.max.y > level + plan.H + 0.05 || isOnWall(box)

function prepare() {
  const floor = state.shownFloor
  const { level } = floor
  const found = takeApart(floor)
  const stage = new THREE.Group()
  flatGroup.add(stage)

  const late = []
  const rooms = roomsInOrder(floor).map((room) => {
    const things = found.things[room] || []
    late.push(...things.filter(({ box }) => needsWall(box, level)))
    const now = things.filter(({ box }) => !needsWall(box, level))
    now.sort((a, b) => a.box.min.y - b.box.min.y || a.box.min.x - b.box.min.x)
    return { room, floors: found.floors[room] || [], things: now }
  })

  // the ends of a wall at a window or railing are of the same stuff as the frames there
  const solid = [...found.walls, ...found.frames.filter(({ userData }) => userData.name === 'upvc')]
  // the drawing under it all, and the cut through the walls, which rises with them
  const sheet = area(plan.box, Math.max(1.6, HALF_WIDTH * 0.3))
  const outlines = rooms
    .flatMap(({ things }) => things)
    .map(({ box: { min, max } }) => [min.x, min.z, max.x, max.z])
    .filter(([x0, y0, x1, y1]) => x1 - x0 > 0.12 && y1 - y0 > 0.12 && Math.max(x1 - x0, y1 - y0) > 0.3)
  const scale = Math.min(150, 2600 / Math.max(sheet.width, sheet.depth))
  const lay = (canvas, height, material) => {
    const texture = new THREE.CanvasTexture(canvas)
    texture.colorSpace = THREE.SRGBColorSpace
    texture.anisotropy = 8
    Object.assign(material, { map: texture })
    const plane = new THREE.Mesh(new THREE.PlaneGeometry(sheet.width, sheet.depth), material)
    plane.rotation.x = -Math.PI / 2
    plane.position.set(CENTER_X, level + height, CENTER_Y)
    stage.add(plane)
    return plane
  }
  lay(drawPlan({ walls: solid, floor, outlines, sheet, scale }), -0.03, new THREE.MeshBasicMaterial({ toneMapped: false }))
  const shade = new THREE.Mesh(new THREE.PlaneGeometry(sheet.width, sheet.depth), new THREE.ShadowMaterial({ opacity: 0.28 }))
  shade.rotation.x = -Math.PI / 2
  shade.position.set(CENTER_X, level - 0.026, CENTER_Y)
  shade.receiveShadow = true
  stage.add(shade)
  // cut below the windows, through them, over them
  const cuts = [0.4, 1.3, 2.6].map((height) =>
    lay(
      wallsAt(solid, level + height, sheet, Math.min(60, scale)),
      0,
      new THREE.MeshBasicMaterial({ transparent: true, alphaTest: 0.5, toneMapped: false }),
    ),
  )

  const walls = [...found.walls, ...found.frames]
  renderer.localClippingEnabled = true
  for (const { material } of walls)
    if (!material.clippingPlanes) Object.assign(material, { clippingPlanes: [wallTop], clipShadows: true, needsUpdate: true })

  const hidden = floor.group.children.filter((child) => child.visible)
  for (const { floors, things } of rooms) {
    for (const mesh of floors) stage.add(mesh)
    for (const { objects } of things) for (const object of objects) if (!object.parent) stage.add(object)
  }
  for (const { objects } of late) for (const object of objects) if (!object.parent) stage.add(object)
  return { floor, level, stage, rooms, late, walls, others: found.others, cuts, hidden }
}

/** When does what happen? Longer in a full room, but never more than about 20 seconds for all of them. */
function setTimes({ rooms, late }) {
  let clock = 5
  const wanted = rooms.map(({ things }) => 0.9 + Math.min(2.2, things.length * 0.09))
  const squeeze = Math.min(1, 21 / wanted.reduce((sum, seconds) => sum + seconds, 0))
  rooms.forEach((entry, i) => {
    entry.from = clock
    entry.seconds = wanted[i] * squeeze
    const landing = entry.seconds - 0.25
    entry.things.forEach((thing, k) => (thing.birth = clock + 0.15 + (landing * k) / entry.things.length))
    clock += entry.seconds
  })
  const wallsUp = clock + 0.3
  late.forEach((thing, k) => (thing.birth = wallsUp + 1.2 + (0.9 * k) / late.length))
  return { wallsUp, flyAt: wallsUp + 3.4, end: wallsUp + 3.4 + FLY }
}

// ---------------------------------------------------------------- start and stop

export async function startBuild() {
  document.body.classList.add('building')
  document.body.classList.remove('open', 'clock')
  button.textContent = 'Skip'
  tell('Getting ready…')
  const floor = state.mode === 'walk' ? floorOf[state.room] || state.shownFloor : state.shownFloor
  state.shownFloor = floor
  setMode('top')
  orbit.enabled = false
  await new Promise((done) => setTimeout(done, 40)) // let the words appear
  if (state.mode !== 'top') return leave()
  const ready = prepare()
  Object.assign(ready, setTimes(ready))
  for (const child of ready.hidden) child.visible = false
  await renderer.compileAsync(scene, camera)
  scene.background = PAPER
  show = { ...ready, wasOn: { ...isOn }, clock: 0, view: { x: CENTER_X, y: CENTER_Y, tilt: 0.001, turn: 0, far: 1.12 }, count: 0, told: '' }
  if (state.mode !== 'top') return stopBuild()
  pose(0)
  redraw()
}

function leave() {
  document.body.classList.remove('building')
  button.textContent = 'Watch it build'
  tell('')
}

/** Everything back to where it was. */
export function stopBuild() {
  const { stage, hidden, rooms, late, floor } = show
  for (const thing of [...rooms.flatMap(({ things }) => things), ...late]) putBack(thing)
  for (const child of floor.group.children) child.visible = false
  for (const child of hidden) child.visible = true
  flatGroup.remove(stage)
  stage.traverse((object) => {
    if (object.material?.map?.isCanvasTexture) object.material.map.dispose()
    object.geometry?.dispose()
  })
  wallTop.constant = 1e4
  scene.background = null
  Object.assign(isOn, show.wasOn)
  showSwitches()
  show = null
  leave()
}

/** You land in the living room of this floor, or where you came in. */
export function finishBuild() {
  const { floor } = show
  const room = landingRoom(floor)
  stopBuild()
  goTo(room)
}

const landingRoom = ({ rooms }) => rooms.find((room) => plan.types[room] === 'living') || (rooms.includes(plan.entry) ? plan.entry : rooms[0])

function tell(title, detail = '', side = '') {
  caption.querySelector('b').textContent = title
  caption.querySelector('span').textContent = detail
  caption.querySelector('i').textContent = side
}

// ---------------------------------------------------------------- one frame

/** One frame of the film. Whoever goes somewhere else ends it. */
export function build(seconds) {
  if (!show) return
  if (state.mode !== 'top') return stopBuild()
  show.clock += Math.min(seconds, 0.05)
  if (show.clock >= show.end) return finishBuild()
  pose(show.clock)
  if (show.clock > show.flyAt) fly((show.clock - show.flyAt) / FLY)
  else follow(seconds)
  redraw()
}

function pose(clock) {
  const { floor, level, rooms, late, cuts, others, wallsUp } = show
  // the walls
  const rising = smooth((clock - 2) / 2.4) * LOW + smooth((clock - wallsUp) / 1.6) * (plan.H - LOW)
  wallTop.constant = level + rising + 0.001
  for (const wall of show.walls) wall.visible = rising > 0.005
  const cut = rising < 0.9 ? 0 : rising < 2.15 ? 1 : 2
  cuts.forEach((plane, i) => {
    plane.visible = i === cut && rising > 0.005
    plane.position.y = level + rising + 0.004
  })

  // the rooms
  let landed = 0
  let current = null
  for (const entry of rooms) {
    const age = clock - entry.from
    if (age >= 0) current = entry
    for (const mesh of entry.floors) mesh.visible = age >= 0
    isOn[entry.room] = age > entry.seconds * 0.45 // somebody switches on the light
    for (const thing of entry.things) landed += land(thing, clock - thing.birth)
  }
  for (const thing of late) landed += land(thing, clock - thing.birth)
  const isUp = clock > wallsUp + 1.6
  for (const child of others) child.visible = isUp && show.hidden.includes(child)
  if (clock < show.end) redrawShadows()

  const placed = landed ? `${landed} things` : ''
  const story =
    clock < 2 ? [floor.name || plan.title, 'The plan']
    : clock < rooms[0].from ? ['The walls', 'They rise from the plan']
    : clock < wallsUp ? [nameOf(current.room), sizeOf(current.room)]
    : clock < show.flyAt ? [floor.name || plan.title, 'Finished']
    : ['Come in', '']
  const told = [...story, placed].join('|')
  if (told !== show.told) tell(...story, placed)
  show.told = told
}

/** A thing grows and falls into its place. Returns 1 if it counts as something you would notice. */
function land({ box, objects }, age) {
  const share = Math.min(1, age / LAND)
  for (const object of objects) {
    object.visible = age > 0
    if (age <= 0) continue
    const home = (object.userData.home ||= object.position.clone())
    const grown = Math.max(0.001, overshoot(share))
    const [x, y, z] = [(box.min.x + box.max.x) / 2, box.min.y, (box.min.z + box.max.z) / 2]
    object.scale.setScalar(grown)
    object.position.set(
      x + (home.x - x) * grown,
      y + (home.y - y) * grown + 0.9 * (1 - share) ** 3,
      z + (home.z - z) * grown,
    )
  }
  const { min, max } = box
  return age > 0 && Math.max(max.x - min.x, max.y - min.y, max.z - min.z) > 0.12 ? 1 : 0
}

function putBack({ objects }) {
  for (const object of objects) {
    if (object.userData.home) object.position.copy(object.userData.home)
    object.scale.setScalar(1)
    delete object.userData.home
  }
}

// ---------------------------------------------------------------- the camera

/** Where the camera should be at this moment; it follows softly. */
function wanted({ clock, rooms, wallsUp }) {
  const whole = { x: CENTER_X, y: CENTER_Y }
  if (clock < 1.6) return { ...whole, tilt: 0.001, turn: 0, far: 1.12 }
  if (clock < rooms[0].from) return { ...whole, tilt: 0.8, turn: -0.35, far: 1.12 }
  const turn = -0.35 + 0.045 * (clock - rooms[0].from)
  if (clock > wallsUp) return { ...whole, tilt: 0.55, turn, far: 1.38 }
  const { room } = rooms.findLast(({ from }) => from <= clock)
  const [x0, y0, x1, y1] = plan.rooms[room][0]
  const close = 0.55
  return {
    x: CENTER_X + ((x0 + x1) / 2 - CENTER_X) * close,
    y: CENTER_Y + ((y0 + y1) / 2 - CENTER_Y) * close,
    tilt: 0.68,
    turn,
    far: 0.8,
  }
}

function follow(seconds) {
  const { view, level } = show
  const goal = wanted(show)
  const share = 1 - Math.exp(-seconds * 1.7)
  for (const key of Object.keys(view)) view[key] += (goal[key] - view[key]) * share

  camera.fov = 45
  const half = Math.tan((camera.fov * Math.PI) / 360)
  const far = view.far * Math.max(HALF_DEPTH + 1, (HALF_WIDTH + 1) / camera.aspect) * (1 / half)
  const flat = Math.sin(view.tilt) * far
  camera.position.set(view.x + Math.sin(view.turn) * flat, level + Math.cos(view.tilt) * far, view.y + Math.cos(view.turn) * flat)
  camera.lookAt(view.x, level + 0.4, view.y)
  camera.updateProjectionMatrix()
}

/** From above through the open roof down to where you will stand. */
function fly(share) {
  const { floor, level } = show
  if (!show.flight) {
    const [x, y, lookX, lookY] = plan.start[landingRoom(floor)]
    const end = new THREE.Vector3(x, level + EYE_HEIGHT, y)
    const turn = new THREE.Euler(-0.12, Math.atan2(-(lookX - x), -(lookY - y)), 0, 'YXZ')
    show.flight = {
      from: camera.position.clone(),
      over: new THREE.Vector3(x - (lookX - x) * 0.6, level + plan.H + 4, y - (lookY - y) * 0.6),
      end,
      fromTurn: camera.quaternion.clone(),
      endTurn: new THREE.Quaternion().setFromEuler(turn),
      fromLens: camera.fov,
      endLens: innerWidth < innerHeight ? 78 : 64,
    }
    // a ceiling only shows from below, so it may come back now
    for (const mesh of [...ceilings, ...surroundingBlocks]) mesh.visible = true
  }
  const { from, over, end, fromTurn, endTurn, fromLens, endLens } = show.flight
  const t = smooth(share)
  camera.position
    .copy(from)
    .multiplyScalar((1 - t) ** 2)
    .addScaledVector(over, 2 * t * (1 - t))
    .addScaledVector(end, t * t)
  camera.quaternion.slerpQuaternions(fromTurn, endTurn, smooth(Math.min(1, share * 1.15)))
  camera.fov = fromLens + (endLens - fromLens) * t
  camera.updateProjectionMatrix()
  const isInside = camera.position.y < level + plan.H + 0.3
  scene.background = isInside ? null : PAPER
  if (!packed.house) outside.group.visible = isInside
}
