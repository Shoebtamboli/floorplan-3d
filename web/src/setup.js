// The data packed into the page, the renderer, and everything the other files share.
//
// Plan metres are x to the right and y down the page. three.js uses (x, up, y).
import * as THREE from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { PLACE } from './sun.mjs'

export const $ = (selector) => document.querySelector(selector)

// ---------------------------------------------------------------- the flat

/** What write_page.py put into the page as text, in pieces. */
export function readPieces(name) {
  const pieces = [...document.querySelectorAll(`script.${name}`)]
  const text = pieces.map((piece) => piece.textContent).join('')
  for (const piece of pieces) piece.remove() // megabytes
  return JSON.parse(text)
}
export const packed = (window.FLAT = readPieces('data')) // light maps, textures and the model; see pack.py
export const plan = packed.scene // rooms, doors, switches...; see engine/export.py
export const ROOMS = Object.keys(plan.rooms)
// A flat has one floor. In a house pack.py puts several into one plan; heights count from the first.
export const floors = plan.floors || [{ level: 0, rooms: ROOMS, col: plan.col, loose: plan.loose }]
for (const floor of floors) floor.built = floor.col.filter((_, i) => !floor.loose?.includes(i)) // without furniture
export const floorOf = Object.fromEntries(floors.flatMap((floor) => floor.rooms.map((room) => [room, floor])))
Object.assign(PLACE, plan.place)

// Is it a flat in a tower? Then pack.py brings the tower's plot, and the address says which floor: ?floor=6&hour=17.5
const asked = new URLSearchParams(location.search)
export const isVisit = Boolean(packed.around) && asked.has('floor') && window.parent !== window
export const floorInTower = packed.around && (packed.around.levels.find(({ number }) => number === Number(asked.get('floor'))) || packed.around.levels[4])
export const towerOfFlat = packed.around && (packed.around.row[Number(asked.get('tower') || Math.floor(packed.around.row.length / 2))] || packed.around.row[0])
export const hourAsked = isVisit && asked.has('hour') ? Number(asked.get('hour')) : null

const [left, top, right, bottom] = plan.box
export const CENTER_X = (left + right) / 2
export const CENTER_Y = (top + bottom) / 2
export const HALF_WIDTH = (right - left) / 2
export const HALF_DEPTH = (bottom - top) / 2

// ---------------------------------------------------------------- you

export const EYE_HEIGHT = 1.52
export const BODY_RADIUS = 0.17
export const WALKING_SPEED = 1.7 // metres a second

// What changes while you walk about, for every file to read and set.
export const state = {
  mode: 'walk', // or 'top'
  room: '', // where you are
  goal: null, // the spot on the floor you clicked: { x, y, stuckFor }
  looksFreely: 0, // seconds until the walkthrough turns your head again
  walked: 0, // metres, for the step
  walkedBefore: 0,
  stepStrength: 0, // 0 standing, 1 walking
  facing: 0, // bearing of the lower edge of the plan, set in clock.js
  exposure: 1.46, // how far your eyes have opened
  playing: false, // the day runs by itself
  wasDark: null,
  sinceShadows: 0,
  framesToDraw: 3,
  isEmpty: false, // without furniture, see finishes.js
  look: '', // changes with every finish
  shownFloor: floors[0], // in the list of rooms and in the view from above
}

// ---------------------------------------------------------------- drawing

export const renderer = new THREE.WebGLRenderer({
  canvas: $('#view'),
  antialias: true,
  powerPreference: 'high-performance',
})
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6))
renderer.toneMapping = THREE.NeutralToneMapping
renderer.shadowMap.enabled = true
renderer.shadowMap.type = THREE.PCFShadowMap
renderer.shadowMap.autoUpdate = false

export const scene = new THREE.Scene()
export const camera = new THREE.PerspectiveCamera(64, 1, 0.04, 1500)
camera.rotation.order = 'YXZ'
export const walkingLens = () => (innerWidth < innerHeight ? 72 : 56) // degrees, from top to bottom

export const PAPER = new THREE.Color('#f3ede2') // as in plan-drawing.js

// From above you look into one floor: what rises higher (the staircase) is cut off. Always one plane, so the shaders stay.
export const cutOff = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e4)
if (plan.stairs) renderer.clippingPlanes = [cutOff]

export const surroundings = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.15).texture

/** Something changed: draw the next few frames. Nothing is drawn while all is still. */
export function redraw() {
  state.framesToDraw = 3
}

/** The same, when a shadow may have moved. */
export function redrawShadows() {
  renderer.shadowMap.needsUpdate = true
  redraw()
}

// ---------------------------------------------------------------- lamps

export const LAMP_COLOUR = new THREE.Color(1, 0.84, 0.66)
export const isOn = {} // room -> is its switch on?
export const level = {} // room -> { value: 0..1 }, following the switch softly

for (const room of ROOMS) {
  isOn[room] = room === plan.entry || plan.types[room] === 'living'
  level[room] = { value: isOn[room] ? 1 : 0 }
}

// ---------------------------------------------------------------- the sun

const lowest = plan.stairs ? Math.min(...plan.stairs.landings) : 0
const highest = plan.stairs ? Math.max(floors.at(-1).level, ...plan.stairs.landings) + 3.6 : 0
export const MIDDLE_HEIGHT = (lowest + highest) / 2
const reach = Math.hypot(HALF_WIDTH, HALF_DEPTH, (highest - lowest) / 2) + 1.1

export const sun = new THREE.DirectionalLight(0xffffff, 0)
sun.castShadow = true
sun.shadow.mapSize.setScalar(matchMedia('(pointer: coarse)').matches ? 2048 : 4096) // a phone has less memory
sun.shadow.bias = -0.0005
sun.shadow.normalBias = 0.012
sun.shadow.radius = 2
Object.assign(sun.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 90 })
sun.target.position.set(CENTER_X, MIDDLE_HEIGHT, CENTER_Y)
scene.add(sun, sun.target)

// ---------------------------------------------------------------- what model.js fills in

export const flatGroup = new THREE.Group()
scene.add(flatGroup)
for (const floor of floors) flatGroup.add((floor.group = new THREE.Group()))

export const clickable = []
export const ceilings = [] // hidden in the view from above
export const onlyFromAbove = [] // outer walls that another floor covers when you walk
export const surroundingBlocks = [] // the rest of the building: only casts shadows
export const lamps = [] // { material, room, strength }
export const mirrors = [] // { mirror, room }
export const polishedFloors = []
export const switchLights = {} // room -> the small light in its switch
export const televisions = {} // room -> the picture on its screen
