// Take the furnished rooms apart into single things that can land one by one.
//
// The model has one mesh per room and material. Triangles that hang together make a part; parts that stand in one
// another (a sofa and its cushions, a bowl and its fruit) make a thing. What only stands on something is its own thing.
import * as THREE from 'three'
import { isWall } from './plan-drawing.js'
import { movables } from './movables.js'
import { ceilings } from './setup.js'

const NEAR = 0.012 // metres
const FRAMES = ['upvc', 'ceil', 'ceiltrim']

/** Triangles that hang together: [{ box, triangles }] */
function connectedParts({ index, attributes: { position } }) {
  const parent = new Int32Array(position.count)
  const first = new Map()
  for (let i = 0; i < position.count; i++) {
    const [x, y, z] = [position.getX(i), position.getY(i), position.getZ(i)].map((v) => Math.round((v + 60) * 1000))
    const key = (x * 200000 + y) * 200000 + z
    if (!first.has(key)) first.set(key, i)
    parent[i] = first.get(key)
  }
  const root = (i) => {
    while (parent[i] !== i) i = parent[i] = parent[parent[i]]
    return i
  }
  const corner = (i) => (index ? index.getX(i) : i)
  const count = index ? index.count : position.count
  for (let i = 0; i < count; i += 3) {
    const a = root(corner(i))
    parent[root(corner(i + 1))] = a
    parent[root(corner(i + 2))] = a
  }
  const parts = new Map()
  const point = new THREE.Vector3()
  for (let i = 0; i < count; i += 3) {
    const key = root(corner(i))
    if (!parts.has(key)) parts.set(key, { box: new THREE.Box3(), triangles: [] })
    const part = parts.get(key)
    for (let k = 0; k < 3; k++) {
      part.triangles.push(corner(i + k))
      part.box.expandByPoint(point.fromBufferAttribute(position, corner(i + k)))
    }
  }
  return [...parts.values()]
}

const size = ({ min, max }) => [max.x - min.x, max.y - min.y, max.z - min.z]
const volume = (box) => size(box).reduce((product, side) => product * Math.max(side, 0.01), 1)

/** Do two parts belong together? */
function isOneThing(a, b) {
  const apart = (axis) => Math.max(a.min[axis] - b.max[axis], b.min[axis] - a.max[axis])
  if (apart('x') > NEAR || apart('z') > NEAR || apart('y') > NEAR) return false
  const [low, high] = a.min.y < b.min.y ? [a, b] : [b, a]
  if (high.min.y < low.max.y - 0.015) return !isRug(low) || low.max.y - high.min.y > 0.03
  return volume(low) < volume(high) * 0.15 // a leg under a table; else the upper one only stands there
}
/** A wall panel, a curtain, a door frame: as good as a part of the wall. */
export const isOnWall = ({ min, max }) => max.y - min.y > 1.4 && Math.min(max.x - min.x, max.z - min.z) < 0.2
const isRug = (box) => box.max.y - box.min.y < 0.03

function joined(parts) {
  const group = parts.map((_, i) => i)
  const root = (i) => (group[i] === i ? i : (group[i] = root(group[i])))
  // from left to right, looking back only at what still reaches this far: a plant has thousands of leaves
  parts.sort((a, b) => a.box.min.x - b.box.min.x)
  let near = []
  parts.forEach(({ box }, i) => {
    near = near.filter((j) => parts[j].box.max.x > box.min.x - NEAR)
    for (const j of near) if (root(i) !== root(j) && isOneThing(box, parts[j].box)) group[root(i)] = root(j)
    near.push(i)
  })
  const things = new Map()
  parts.forEach((part, i) => {
    if (!things.has(root(i))) things.set(root(i), { box: new THREE.Box3(), parts: [] })
    const thing = things.get(root(i))
    thing.box.union(part.box)
    thing.parts.push(part)
  })
  return [...things.values()]
}

/**
 * -> { walls, frames, floors: room -> meshes, things: room -> [{ box, objects }], others }
 * things are new meshes that share the shapes of the old ones; the old ones are left as they are.
 */
export function takeApart(floor) {
  const found = { walls: [], frames: [], floors: {}, things: {}, others: [] }
  const parts = {}
  const roomOfGroup = new Map(Object.values(movables).map((movable) => [movable.group, movable]))
  for (const child of floor.group.children) {
    const { kind, name = '', room } = child.userData
    const movable = roomOfGroup.get(child)
    if (ceilings.includes(child)) continue
    if (movable && !movable.isDoor) {
      const box = new THREE.Box3().setFromObject(child)
      ;(parts[movable.room] ||= []).push({ box, object: child })
    } else if (isWall(child.userData) && child.isMesh) found.walls.push(child)
    else if (FRAMES.includes(name)) found.frames.push(child)
    else if (child.isMesh && floor.rooms.includes(room) && ['room', 'in', 'fx', 'model'].includes(kind)) {
      for (const part of connectedParts(child.geometry)) {
        const [wide, high, deep] = size(part.box)
        const lies = kind === 'room' && high < 0.004 && part.box.max.y < floor.level + 0.005 && wide * deep > 0.02
        if (lies) (found.floors[room] ||= []).push(pieceOf(child, part.triangles))
        else (parts[room] ||= []).push({ ...part, source: child })
      }
    } else found.others.push(child)
  }
  for (const [room, list] of Object.entries(parts))
    found.things[room] = [
      ...joined(list.filter(({ box }) => !isOnWall(box))),
      ...joined(list.filter(({ box }) => isOnWall(box))),
    ].map(({ box, parts }) => ({ box, objects: merged(parts) }))
  return found
}

/** Some triangles of a mesh as a mesh of their own, on the same points. */
function pieceOf(mesh, triangles) {
  const geometry = new THREE.BufferGeometry()
  for (const [name, attribute] of Object.entries(mesh.geometry.attributes)) geometry.setAttribute(name, attribute)
  geometry.setIndex(triangles)
  geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e4) // the shared points reach further than the piece
  const piece = new THREE.Mesh(geometry, mesh.material)
  piece.castShadow = mesh.castShadow
  piece.receiveShadow = mesh.receiveShadow
  piece.renderOrder = mesh.renderOrder
  return piece
}

/** One mesh for all parts of a thing that came from the same mesh. */
function merged(parts) {
  const bySource = new Map()
  const objects = []
  for (const { object, source, triangles } of parts) {
    if (!source) objects.push(object)
    else if (bySource.has(source)) bySource.get(source).push(triangles)
    else bySource.set(source, [triangles])
  }
  for (const [source, triangles] of bySource) objects.push(pieceOf(source, triangles.flat()))
  return objects
}
