// The data packed into the page, the renderer, the sun, and what every other file shares.
import * as THREE from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { PLACE } from './sun.mjs'

export const packed = window.FLAT,
  plan = packed.scene,
  $ = (s) => document.querySelector(s)
export const ROOMS = Object.keys(plan.rooms)
// plan metres (x right, y down) -> three (x, up, y)
export const EYE = 1.52,
  BODY = 0.17,
  SPEED = 1.7
export const START = plan.start // where you land in each room: x, y, look x, look y
Object.assign(PLACE, plan.place)
export const [bx0, by0, bx1, by1] = plan.box,
  CENTER_X = (bx0 + bx1) / 2,
  CENTER_Y = (by0 + by1) / 2,
  HALF_X = (bx1 - bx0) / 2,
  HALF_Y = (by1 - by0) / 2,
  SIZE = Math.max(HALF_X / 7.8, HALF_Y / 5.35)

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
export const scene = new THREE.Scene(),
  camera = new THREE.PerspectiveCamera(64, 1, 0.04, 900)
camera.rotation.order = 'YXZ'
export const environmentMaker = new THREE.PMREMGenerator(renderer),
  surroundings = environmentMaker.fromScene(new RoomEnvironment(), 0.15).texture

// ---------------------------------------------------------------- lights: one level (0..1) per room, eased
export const on = {},
  level = {},
  WARM = new THREE.Color(1, 0.84, 0.66)
for (const r of ROOMS) {
  on[r] = r === plan.entry || plan.types[r] === 'living'
  level[r] = { value: on[r] ? 1 : 0 }
}

export const sun = new THREE.DirectionalLight(0xffffff, 0)
sun.castShadow = true
sun.shadow.mapSize.set(4096, 4096)
sun.shadow.bias = -0.0005
sun.shadow.normalBias = 0.012
sun.shadow.radius = 2
const reach = Math.hypot(HALF_X, HALF_Y) + 1.1
Object.assign(sun.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 90 })
sun.target.position.set(CENTER_X, 0, CENTER_Y)
scene.add(sun, sun.target)
export const shade = () => {
  renderer.shadowMap.needsUpdate = true
  wake()
}
export const wake = () => {
  state.framesToDraw = 3
}

// What changes while you walk about, for every file to read and set.
export const state = {
  framesToDraw: 3,
  mode: 'walk',
  goal: null,
  here: '',
  gait: 0,
  gaitSeen: 0,
  sway: 0,
  face: 0, // bearing of the lower edge of the plan, set in clock.js
  playing: false,
  exposure: 1.46,
  wasDark: null,
  sinceShadows: 0,
}
