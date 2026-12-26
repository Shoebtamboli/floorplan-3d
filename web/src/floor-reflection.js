// Polished floors. The room is drawn once more, upside down and small, and the floor shows it blurred.
import * as THREE from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { camera, mirrors, polishedFloors, renderer, scene, state } from './setup.js'

export const POLISHED = {
  floor: { strength: 0.85, blur: 0.8 },
  terrazzo: { strength: 0.6, blur: 1.5 },
  wood: { strength: 0.5, blur: 2.1 },
}

const underside = new Reflector(new THREE.PlaneGeometry(1, 1), { clipBias: 0.002, multisample: 0 })
underside.rotation.x = -Math.PI / 2
underside.updateMatrixWorld()
const fromWorld = underside.matrixWorld.clone().invert()

export const reflectionTarget = underside.getRenderTarget()
reflectionTarget.texture.generateMipmaps = true
reflectionTarget.texture.minFilter = THREE.LinearMipmapLinearFilter

// Handed to the shader of every polished floor.
export const reflection = {
  isOn: { value: 0 },
  picture: { value: reflectionTarget.texture },
  matrix: { value: new THREE.Matrix4() },
}

export function drawReflection() {
  reflection.isOn.value = 0
  if (state.mode !== 'walk') return

  const wasVisible = mirrors.map(({ mirror }) => mirror.visible)
  for (const { mirror } of mirrors) mirror.visible = false
  for (const floor of polishedFloors) floor.visible = false

  camera.updateMatrixWorld()
  underside.onBeforeRender(renderer, scene, camera)
  reflection.matrix.value.multiplyMatrices(underside.material.uniforms.textureMatrix.value, fromWorld)

  mirrors.forEach(({ mirror }, i) => (mirror.visible = wasVisible[i]))
  for (const floor of polishedFloors) floor.visible = true
  reflection.isOn.value = 1
}

/** The reflection belongs to your own eye, so a mirror must not show it. */
export function withoutReflection(draw) {
  const before = reflection.isOn.value
  reflection.isOn.value = 0
  draw()
  reflection.isOn.value = before
}
