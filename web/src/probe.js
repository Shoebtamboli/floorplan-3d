// What metal and dark glass in a kitchen reflect: the room itself, seen from its middle.
//
// Six small pictures are taken when you come near and again when the light has changed. Everywhere else, and until
// then, things reflect the general surroundings of setup.js.
import * as THREE from 'three'
import { day } from './daylight.js'
import { withoutReflection } from './floor-reflection.js'
import { floorOf, level, mirrors, packed, plan, redraw, renderer, scene, state } from './setup.js'

const SHINY = ['inox', 'steel', 'brass', 'tv', 'ceramic']
const EVERY = 250 // milliseconds between two pictures while the light moves

const probes = {} // room -> { isOn, materials, target, taken, at }

/** -> { value: 0 or 1 } for the shader, or null where things reflect the general surroundings. */
export function probeFor(room, material) {
  if (plan.types[room] !== 'kitchen' || !SHINY.includes(material.name)) return null
  const probe = (probes[room] ||= { isOn: { value: 0 }, materials: [], target: null, taken: '', at: -EVERY })
  probe.materials.push(material)
  return probe.isOn
}

let cube = null
let cubeCamera = null
let blur = null
const horizon = new THREE.Color()

const round = (value) => value.toFixed(2)
const lightNow = (room) =>
  [state.look, level[room].value, ...plan.nb[room].map((neighbour) => level[neighbour].value), day.night.value]
    .concat(day.skyLight.value.toArray(), day.sunDirection.value.toArray())
    .map((value) => (typeof value === 'number' ? round(value) : value))
    .join()

export function updateProbes() {
  for (const [room, probe] of Object.entries(probes)) {
    if (state.room !== room && !plan.nb[room].includes(state.room)) continue
    const light = lightNow(room)
    if (light === probe.taken) continue
    if (performance.now() - probe.at < EVERY) {
      redraw() // look again: the last change must not be missed
      continue
    }
    takePictures(room, probe)
    probe.taken = light
    probe.at = performance.now()
  }
}

function takePictures(room, probe) {
  cube ||= new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType })
  cubeCamera ||= new THREE.CubeCamera(0.05, 200, cube)
  blur ||= new THREE.PMREMGenerator(renderer)
  const [left, top, right, bottom] = plan.rooms[room][0]
  cubeCamera.position.set((left + right) / 2, floorOf[room].level + 1.4, (top + bottom) / 2)

  const wasVisible = mirrors.map(({ mirror }) => mirror.visible)
  for (const { mirror } of mirrors) mirror.visible = false
  const { autoClear } = renderer
  renderer.autoClear = true
  if (packed.house) scene.background = horizon.setFromVector3(day.skyOpposite.value) // the windows are holes here
  withoutReflection(() => cubeCamera.update(renderer, scene))
  scene.background = null
  renderer.autoClear = autoClear
  mirrors.forEach(({ mirror }, i) => (mirror.visible = wasVisible[i]))

  probe.target = blur.fromCubemap(cube.texture, probe.target)
  for (const material of probe.materials) material.envMap = probe.target.texture
  probe.isOn.value = 1
}
