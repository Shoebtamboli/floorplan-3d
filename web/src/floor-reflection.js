// Polished floors. The room is drawn once more, upside down and small, and the floor shows it blurred.
import * as THREE from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { day } from './daylight.js'
import { floorNear } from './floors.js'
import { EYE_HEIGHT, camera, floors, mirrors, packed, polishedFloors, renderer, scene, state } from './setup.js'

export const POLISHED = {
  floor: { strength: 0.85, blur: 0.8 },
  marble: { strength: 0.9, blur: 0.6 },
  terrazzo: { strength: 0.6, blur: 1.5 },
  wood: { strength: 0.5, blur: 2.1 },
}

const underside = new Reflector(new THREE.PlaneGeometry(1, 1), { clipBias: 0.002, multisample: 0 })
underside.rotation.x = -Math.PI / 2
const fromWorld = new THREE.Matrix4()

export const reflectionTarget = underside.getRenderTarget()
reflectionTarget.texture.generateMipmaps = true
reflectionTarget.texture.minFilter = THREE.LinearMipmapLinearFilter

// Handed to the shader of every polished floor.
export const reflection = {
  isOn: floors.map(() => ({ value: 0 })), // only the floor you are on mirrors
  picture: { value: reflectionTarget.texture },
  matrix: { value: new THREE.Matrix4() },
}

const horizon = new THREE.Color()

export function drawReflection() {
  for (const isOn of reflection.isOn) isOn.value = 0
  const floor = floorNear(camera.position.y - EYE_HEIGHT)
  if (state.mode !== 'walk' || camera.position.y < floor.level + 0.05) return // from below there is nothing to mirror
  underside.position.y = floor.level
  underside.updateMatrixWorld()
  fromWorld.copy(underside.matrixWorld).invert()

  const wasVisible = mirrors.map(({ mirror }) => mirror.visible)
  for (const { mirror } of mirrors) mirror.visible = false
  for (const floor of polishedFloors) floor.visible = false

  camera.updateMatrixWorld()
  if (packed.house) scene.background = horizon.setFromVector3(day.skyOpposite.value) // the windows are holes here
  underside.onBeforeRender(renderer, scene, camera)
  scene.background = null
  reflection.matrix.value.multiplyMatrices(underside.material.uniforms.textureMatrix.value, fromWorld)

  mirrors.forEach(({ mirror }, i) => (mirror.visible = wasVisible[i]))
  for (const floor of polishedFloors) floor.visible = true
  reflection.isOn[floors.indexOf(floor)].value = 1
}

/** The reflection belongs to your own eye, so a mirror must not show it. */
export function withoutReflection(draw) {
  const before = reflection.isOn.map(({ value }) => value)
  for (const isOn of reflection.isOn) isOn.value = 0
  draw()
  reflection.isOn.forEach((isOn, i) => (isOn.value = before[i]))
}
