// Turn the packed model into meshes with the right material, light and click.
//
// Blender names every object "<kind>|<room or id>|...", see engine/flat/page/model.py. A mesh that can be
// clicked carries { kind, room, name, onClick } in its userData.
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { POLISHED, withoutReflection } from './floor-reflection.js'
import { buildLift } from './lift.js'
import { materialFor, modelMaterial } from './materials.js'
import { movables, openOrShut } from './movables.js'
import { outside } from './outside.js'
import {
  CENTER_X,
  CENTER_Y,
  ceilings,
  clickable,
  flatGroup,
  floorOf,
  floors,
  mirrors,
  onlyFromAbove,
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
  for (const model of packed.models || [{ glb: packed.glb, floor: 0, prefix: '', openers: 0 }])
    for (const part of await readParts(model)) (addPart[part.kind] || addFurnishing)(part)
  for (const [room, spot] of Object.entries(plan.switch)) addSwitchPad(room, spot)
  addLid()
  buildLift()
  await allTexturesLoaded()
}

/** The model is packed into the page as text, or lies next to it as a file, packed with gzip or not. */
async function bytesOf(glb) {
  if (!glb.includes('.')) return Uint8Array.from(atob(glb), (character) => character.charCodeAt(0)).buffer
  const answer = await fetch(glb)
  if (!answer.ok) throw new Error(`${glb}: ${answer.status}`)
  const bytes = await answer.arrayBuffer()
  const [first, second] = new Uint8Array(bytes)
  if (first !== 0x1f || second !== 0x8b) return bytes // some hosts unpack it on the way
  return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
}

/**
 * Every mesh of one floor as { kind, room, index, name, geometry, material, floor }, in plan coordinates.
 * Upper floors: their rooms carry a prefix and their cupboard doors are counted on from the floors below.
 */
async function readParts({ glb, floor, prefix, openers }) {
  const model = await new GLTFLoader().parseAsync(await bytesOf(glb), '')
  model.scene.updateMatrixWorld(true)

  const parts = []
  model.scene.traverse((object) => {
    if (!object.isMesh) return
    let top = object
    while (top.parent && top.parent !== model.scene) top = top.parent
    // three.js strips "|" from names, so ask the file itself
    const { nodes } = model.parser.associations.get(top)
    const [kind, ownRoom, ownIndex] = model.parser.json.nodes[nodes].name.split('|')
    const room = ownRoom && prefix + ownRoom
    const index = kind === 'part' ? Number(ownIndex) + openers : ownIndex
    let name = object.material.name.replace(/^m:/, '').replace(/\.\d+$/, '')
    if (name.startsWith('glow ')) name = name.replace(/^glow \S+ /, (start) => start + prefix)
    const geometry = object.geometry.applyMatrix4(object.matrixWorld)
    geometry.translate(0, floors[floor].level, 0)
    parts.push({ kind, room, index, name, geometry, material: object.material, floor: floors[floor] })
  })
  return parts
}

/**
 * Rooms have no roof: a ceiling only shows from below. Where the stairs go on to a terrace you would look down into
 * the top floor, so an unseen lid keeps its rooms from being drawn there and the terrace of the house stays.
 */
function addLid() {
  if (!plan.stairs) return
  const { x, y, landings } = plan.stairs
  const level = Math.max(...landings)
  if (level < floors.at(-1).level + 1) return
  const [left, top, right, bottom] = plan.box
  const [near, far] = [Math.min(y[0], y[3]) - 0.14, Math.max(y[0], y[3]) + 0.14]
  const [from, to] = [x[0] - 0.14, x[3] + 0.14]
  const material = new THREE.MeshBasicMaterial({ colorWrite: false })
  for (const [x0, y0, x1, y1] of [
    [left - 2, top - 2, from, bottom + 2],
    [to, top - 2, right + 2, bottom + 2],
    [from, top - 2, to, near],
    [from, far, to, bottom + 2],
  ]) {
    const lid = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, y1 - y0), material)
    lid.rotation.x = -Math.PI / 2 // seen from above only
    lid.position.set((x0 + x1) / 2, level - 0.01, (y0 + y1) / 2)
    lid.renderOrder = -1
    surroundingBlocks.push(lid) // gone in the view from above
    flatGroup.add(lid)
  }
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
  if (packed.house) return // a house shows its own street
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
  part.floor.group.add(mesh)
}

/** A generous invisible pad over each small switch, so it is easy to hit. */
function addSwitchPad(room, [x, y, height]) {
  const pad = new THREE.Mesh(
    new THREE.BoxGeometry(0.26, 0.3, 0.26),
    new THREE.MeshBasicMaterial({ visible: false }),
  )
  pad.position.set(x, height, y)
  pad.userData = { kind: 'switch', room }
  floorOf[room].group.add(pad)
  clickable.push(pad)
}

// ---------------------------------------------------------------- everything else

const CLICKABLE_KINDS = ['room', 'model', 'ext', 'in']

function addFurnishing(part) {
  const { kind, room, name } = part
  if (kind === 'ext' && part.floor.shared) return addOuterWalls(part)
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
  part.floor.group.add(mesh)
}

/** Where this floor touches another, both have the same wall: this side of it only shows in the view from above. */
function addOuterWalls(part) {
  const { index, attributes } = part.geometry
  const isShared = (corner) => {
    const at = [attributes.position.getX(corner), attributes.position.getY(corner), attributes.position.getZ(corner)]
    return part.floor.shared.some((box) => at.every((v, i) => v > box[i] - 0.01 && v < box[i + 3] + 0.01))
  }
  const kept = []
  const shared = []
  for (let i = 0; i < index.count; i += 3) {
    const triangle = [index.getX(i), index.getX(i + 1), index.getX(i + 2)]
    ;(triangle.every(isShared) ? shared : kept).push(...triangle)
  }
  for (const [triangles, isShared_] of [
    [kept, false],
    [shared, true],
  ]) {
    const geometry = part.geometry.clone().setIndex(triangles)
    const mesh = makeMesh({ ...part, geometry }, materialFor(part.name, '', false))
    mesh.castShadow = mesh.receiveShadow = !isShared_
    if (isShared_) onlyFromAbove.push(mesh)
    else clickable.push(mesh)
    part.floor.group.add(mesh)
  }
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
function flatFace({ geometry, room, floor }) {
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
    floor.group.add(plane)
  }
  return { width: looksAlongX ? size.z : size.x, height: size.y, place }
}
