// Turn the packed model into meshes with the right material, light and click.
//
// Blender names every object "<kind>|<room or id>|...", see engine/flat/page/model.py. A mesh that can be
// clicked carries { kind, room, name, onClick } in its userData.
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { POLISHED, withoutReflection } from './floor-reflection.js'
import { materialFor, modelMaterial } from './materials.js'
import { movables, openOrShut } from './movables.js'
import { outside } from './outside.js'
import {
  CENTER_X,
  CENTER_Y,
  ceilings,
  clickable,
  flatGroup,
  mirrors,
  packed,
  plan,
  polishedFloors,
  surroundingBlocks,
  switchLights,
  televisions,
} from './setup.js'
import { coastPicture, switchTelevision } from './television.js'
import { allTexturesLoaded } from './textures.js'

export async function loadModel() {
  for (const part of await readParts()) (addPart[part.kind] || addFurnishing)(part)
  for (const [room, spot] of Object.entries(plan.switch)) addSwitchPad(room, spot)
  await allTexturesLoaded()
}

/** Every mesh of the model as { kind, room, index, name, geometry, material }, in plan coordinates. */
async function readParts() {
  const bytes = Uint8Array.from(atob(packed.glb), (character) => character.charCodeAt(0))
  const model = await new GLTFLoader().parseAsync(bytes.buffer, '')
  model.scene.updateMatrixWorld(true)

  const parts = []
  model.scene.traverse((object) => {
    if (!object.isMesh) return
    let top = object
    while (top.parent && top.parent !== model.scene) top = top.parent
    // three.js strips "|" from names, so ask the file itself
    const { nodes } = model.parser.associations.get(top)
    const [kind, room, index] = model.parser.json.nodes[nodes].name.split('|')
    const name = object.material.name.replace(/^m:/, '').replace(/\.\d+$/, '')
    const geometry = object.geometry.applyMatrix4(object.matrixWorld)
    parts.push({ kind, room, index, name, geometry, material: object.material })
  })
  return parts
}

function makeMesh({ kind, room, name, geometry }, material) {
  const mesh = new THREE.Mesh(geometry, material)
  mesh.userData = { kind, room, name }
  return mesh
}

// ---------------------------------------------------------------- the kinds that need special care

const addPart = {
  city: addCity,
  mass: addSurroundingBlock,
  door: addDoor,
  part: addCupboardDoor,
  mirror: addMirror,
  switch: addSwitch,
}

/** One quarter of the town, turned around the flat four times. */
function addCity(part) {
  const material = part.name === 'trees' ? outside.treeMaterial : outside.cityMaterial
  const up = new THREE.Vector3(0, 1, 0)
  const center = new THREE.Vector3(CENTER_X, 0, CENTER_Y)
  for (let i = 0; i < 4; i++) {
    const quarter = makeMesh(part, material)
    quarter.rotation.y = (i * Math.PI) / 2
    quarter.position.copy(center).applyAxisAngle(up, quarter.rotation.y).multiplyScalar(-1).add(center)
    outside.group.add(quarter)
  }
}

/** The rest of the building is never seen, but it keeps the sun out. */
function addSurroundingBlock(part) {
  const material = new THREE.MeshBasicMaterial({
    colorWrite: false,
    depthWrite: false,
    side: THREE.DoubleSide,
  })
  material.shadowSide = THREE.DoubleSide
  const mesh = makeMesh(part, material)
  mesh.castShadow = true
  surroundingBlocks.push(mesh)
  flatGroup.add(mesh)
}

/** A room door is seen from two rooms: each face takes the light of its own side. */
function addDoor(part) {
  const door = movables[part.room]
  const cos = Math.cos(door.turn)
  const sin = Math.sin(door.turn)
  const looksAtSecondRoom = (x, z) => (door.alongX ? z * cos - x * sin : x * cos + z * sin) > 0
  const materials = door.rooms.map((room) => materialFor(part.name, room || '', false))
  hangOn(door, part, looksAtSecondRoom, materials)
}

/** The inside of a cupboard door was baked shut, in the dark: it takes the average light of the room. */
function addCupboardDoor(part) {
  const opener = movables[plan.openers[Number(part.index)].id]
  const [outX, outY] = opener.out
  const looksInside = (x, z) => x * outX + z * outY < -0.5
  const materials = [materialFor(part.name, part.room, true), materialFor(part.name, part.room, false)]
  hangOn(opener, part, looksInside, materials)
}

/** Put a mesh on its hinge, with one material for the first side and another for the second. */
function hangOn(movable, part, isSecondSide, materials) {
  const geometry = part.geometry.toNonIndexed()
  const normal = geometry.attributes.normal
  const sides = [[], []]
  for (let corner = 0; corner < normal.count; corner += 3) {
    const side = isSecondSide(normal.getX(corner), normal.getZ(corner)) ? 1 : 0
    sides[side].push(corner, corner + 1, corner + 2)
  }
  geometry.setIndex(sides.flat())
  geometry.addGroup(0, sides[0].length, 0)
  geometry.addGroup(sides[0].length, sides[1].length, 1)
  geometry.translate(-movable.hinge[0], 0, -movable.hinge[1])

  const mesh = makeMesh({ ...part, geometry }, materials)
  mesh.userData.onClick = () => openOrShut(movable.id)
  mesh.castShadow = true
  mesh.receiveShadow = true
  movable.group.add(mesh)
  clickable.push(mesh)
}

function addMirror(part) {
  if (!part.name.includes('mirror')) return
  const { width, height, place } = flatFace(part)

  const back = new THREE.Mesh(
    new THREE.PlaneGeometry(width, height),
    new THREE.MeshBasicMaterial({ color: 0x15181c }),
  )
  const mirror = new Reflector(new THREE.PlaneGeometry(width, height), {
    textureWidth: 768,
    textureHeight: 896,
    clipBias: 0.003,
    multisample: 4,
    color: 0x7f7f7f,
  })
  place(back, 0.001)
  place(mirror, 0.003)

  const drawMirror = mirror.onBeforeRender
  mirror.onBeforeRender = function (...values) {
    withoutReflection(() => drawMirror.apply(this, values))
  }
  mirrors.push({ mirror, room: part.room })
}

function addSwitch(part) {
  const isLight = part.name === 'black'
  if (isLight) switchLights[part.room] = new THREE.MeshBasicMaterial({ color: 0xffa24a })
  const mesh = makeMesh(part, isLight ? switchLights[part.room] : materialFor('white', part.room, false))
  mesh.castShadow = true
  mesh.receiveShadow = true
  clickable.push(mesh)
  flatGroup.add(mesh)
}

/** A generous invisible pad over each small switch, so it is easy to hit. */
function addSwitchPad(room, [x, y, height]) {
  const pad = new THREE.Mesh(
    new THREE.BoxGeometry(0.26, 0.3, 0.26),
    new THREE.MeshBasicMaterial({ visible: false }),
  )
  pad.position.set(x, height, y)
  pad.userData = { kind: 'switch', room }
  flatGroup.add(pad)
  clickable.push(pad)
}

// ---------------------------------------------------------------- everything else

const CLICKABLE_KINDS = ['room', 'model', 'ext', 'in']

function addFurnishing(part) {
  const { kind, room, name } = part
  const isRoom = kind === 'room'
  const material =
    kind === 'model'
      ? modelMaterial(part.material, room)
      : materialFor(name, kind === 'ext' ? '' : room, isRoom)
  const mesh = makeMesh(part, material)
  mesh.castShadow = !/^(glass|rail|sheer|frost|glow)/.test(name)
  mesh.receiveShadow = !/^(glass|rail)/.test(name)

  if (name === 'tv' && /living|bedroom|master|study/.test(plan.types[room])) addTelevision(part, mesh)
  if (/^(ceil|ceiltrim|glow disc|glow cove)/.test(name)) ceilings.push(mesh)
  if (CLICKABLE_KINDS.includes(kind)) clickable.push(mesh)
  if (kind === 'fx') mesh.renderOrder = 2
  if (isRoom && POLISHED[name]) polishedFloors.push(mesh)
  if (name.startsWith('pic')) stretchPicture(part.geometry)
  flatGroup.add(mesh)
}

function addTelevision(part, mesh) {
  const { width, height, place } = flatFace(part)
  const screen = new THREE.Mesh(
    new THREE.PlaneGeometry(width - 0.03, height - 0.03),
    new THREE.MeshBasicMaterial({ map: coastPicture() }),
  )
  place(screen, 0.002)
  screen.visible = false
  televisions[part.room] = screen
  mesh.userData.onClick = () => switchTelevision(part.room)
}

/** A picture on the wall fills its frame once, instead of repeating every metre. */
function stretchPicture({ attributes: { position, uv } }) {
  const box = new THREE.Box3().setFromBufferAttribute(position)
  const size = box.getSize(new THREE.Vector3())
  const alongX = size.x > size.z
  for (let i = 0; i < uv.count; i++) {
    const across = alongX ? (position.getX(i) - box.min.x) / size.x : (position.getZ(i) - box.min.z) / size.z
    uv.setXY(i, across, (box.max.y - position.getY(i)) / size.y)
  }
}

/** The side of a thin box that looks into its room: how large it is, and how to put a plane just before it. */
function flatFace({ geometry, room }) {
  const box = new THREE.Box3().setFromBufferAttribute(geometry.attributes.position)
  const center = box.getCenter(new THREE.Vector3())
  const size = box.getSize(new THREE.Vector3())
  const [left, top, right, bottom] = plan.rooms[room][0]
  const looksAlongX = size.x < size.z
  const direction = Math.sign(looksAlongX ? (left + right) / 2 - center.x : (top + bottom) / 2 - center.z)

  function place(plane, gap) {
    plane.position.copy(center)
    if (looksAlongX) {
      plane.position.x += direction * (size.x / 2 + gap)
      plane.rotation.y = (direction * Math.PI) / 2
    } else {
      plane.position.z += direction * (size.z / 2 + gap)
      plane.rotation.y = direction > 0 ? 0 : Math.PI
    }
    flatGroup.add(plane)
  }
  return { width: looksAlongX ? size.z : size.x, height: size.y, place }
}
