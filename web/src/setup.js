// The data packed into the page, the renderer, and everything the other files share.
//
// Plan metres are x to the right and y down the page. three.js uses (x, up, y).
import * as THREE from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { PLACE } from './sun.mjs'

export const $ = (selector) => document.querySelector(selector)

// ---------------------------------------------------------------- the flat

export const packed = window.FLAT // light maps, textures and the model; see pack.py
export const plan = packed.scene // rooms, doors, switches...; see engine/export.py
export const ROOMS = Object.keys(plan.rooms)
Object.assign(PLACE, plan.place)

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
  walked: 0, // metres, for the step
  walkedBefore: 0,
  stepStrength: 0, // 0 standing, 1 walking
  facing: 0, // bearing of the lower edge of the plan, set in clock.js
  exposure: 1.46, // how far your eyes have opened
  playing: false, // the day runs by itself
  wasDark: null,
  sinceShadows: 0,
  framesToDraw: 3,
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
export const camera = new THREE.PerspectiveCamera(64, 1, 0.04, 900)
camera.rotation.order = 'YXZ'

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

const reach = Math.hypot(HALF_WIDTH, HALF_DEPTH) + 1.1

export const sun = new THREE.DirectionalLight(0xffffff, 0)
sun.castShadow = true
sun.shadow.mapSize.set(4096, 4096)
sun.shadow.bias = -0.0005
sun.shadow.normalBias = 0.012
sun.shadow.radius = 2
Object.assign(sun.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 90 })
sun.target.position.set(CENTER_X, 0, CENTER_Y)
scene.add(sun, sun.target)

// ---------------------------------------------------------------- what model.js fills in

export const flatGroup = new THREE.Group()
scene.add(flatGroup)

export const clickable = []
export const ceilings = [] // hidden in the view from above
export const surroundingBlocks = [] // the rest of the building: only casts shadows
export const lamps = [] // { material, room, strength }
export const mirrors = [] // { mirror, room }
export const polishedFloors = []
export const switchLights = {} // room -> the small light in its switch
export const televisions = {} // room -> the picture on its screen
