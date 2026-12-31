// How every surface looks. The names are those in engine/flat/materials.py: change both.
import * as THREE from 'three'
import { lightLike } from './light.js'
import { LAMP_COLOUR, lamps, packed, plan, surroundings } from './setup.js'
import { surfaces } from './textures.js'

const plain = (colour, roughness, metalness = 0) => ({ colour, roughness, metalness })
const plaster = (colour) => ({ colour, roughness: 0.92, texture: 'lime' })
const woven = (colour) => ({ colour, roughness: 0.95, texture: 'weave', bumps: 'linen_n' })
const boucle = (colour) => ({ colour, roughness: 0.98, texture: 'boucle', bumps: 'boucle_n' })
const picture = (texture, roughness, metalness = 0) => ({ colour: [1, 1, 1], roughness, metalness, texture })

const LOOK = {
  // paint, metal, ceramic
  paint: plain([0.82, 0.775, 0.695], 0.8),
  ceil: plain([0.86, 0.85, 0.83], 0.9),
  ceiltrim: plain([0.82, 0.81, 0.79], 0.5),
  ext: plain([0.6, 0.57, 0.54], 0.9),
  white: plain([0.82, 0.81, 0.79], 0.35),
  upvc: plain([0.85, 0.85, 0.85], 0.4),
  black: plain([0.02, 0.02, 0.022], 0.4),
  steel: plain([0.62, 0.62, 0.63], 0.34, 0.45),
  brass: plain([0.62, 0.43, 0.2], 0.3, 0.55),
  basin: plain([0.42, 0.43, 0.44], 0.3, 0.25),
  iron: plain([0.028, 0.028, 0.03], 0.62),
  shade: plain([0.3, 0.305, 0.315], 0.45),
  apple: plain([0.42, 0.035, 0.025], 0.32),
  orange: plain([0.78, 0.27, 0.03], 0.42),
  ceramic: plain([0.88, 0.88, 0.87], 0.1),
  water: plain([0.22, 0.5, 0.55], 0.05),
  tv: plain([0.006, 0.006, 0.008], 0.1),
  frost: plain([0.55, 0.62, 0.66], 0.5),
  lacq: plain([0.15, 0.155, 0.108], 0.38),
  lacqIvory: plain([0.76, 0.71, 0.61], 0.36),
  shell: plain([0.8, 0.755, 0.67], 0.42),
  clayp: plain([0.46, 0.235, 0.14], 0.8),
  chalk: plain([0.74, 0.69, 0.6], 0.85),

  // lime plaster
  clay: plaster([0.6, 0.4, 0.29]),
  sage: plaster([0.43, 0.45, 0.34]),
  sand: plaster([0.8, 0.7, 0.57]),

  // cloth
  sheer: woven([0.78, 0.74, 0.67]),
  linen: woven([0.86, 0.82, 0.74]),
  olive: woven([0.165, 0.165, 0.105]),
  terra: woven([0.42, 0.175, 0.105]),
  ochre: woven([0.55, 0.34, 0.12]),
  flax: woven([0.6, 0.49, 0.355]),
  char: woven([0.09, 0.08, 0.07]),
  blue: woven([0.055, 0.11, 0.21]),
  taupe: woven([0.36, 0.31, 0.26]),
  brown: woven([0.1, 0.06, 0.04]),
  mustard: woven([0.55, 0.32, 0.06]),
  burg: woven([0.22, 0.035, 0.045]),
  grey: woven([0.42, 0.4, 0.37]),
  cream: boucle([0.86, 0.8, 0.7]),
  mush: boucle([0.52, 0.44, 0.35]),

  inox: picture('brushed', 0.21, 0.95), // brushed steel, on kitchen appliances

  // wood, stone, tiles
  oak: picture('oakl', 0.5),
  oakl: picture('oakl', 0.5),
  walnut: picture('walnut', 0.42),
  flute: picture('flute', 0.48),
  flutel: picture('flutel', 0.5),
  cane: picture('cane', 0.7),
  wood: picture('wood', 0.36),
  deck: picture('deck', 0.65),
  trav: picture('trav', 0.38),
  slab: picture('slab', 0.14),
  // to choose from, see finishes.js
  lacqOak: { ...picture('oakl', 0.45), colour: [0.95, 0.86, 0.72] },
  granite: plain([0.022, 0.022, 0.025], 0.14),
  counterTrav: picture('trav', 0.3),
  marble: { ...picture('slab', 0.1), colour: [0.93, 0.92, 0.9] },
  terrazzo: picture('terrazzo', 0.3),
  floor: picture('floor', 0.12),
  btile: picture('btile', 0.24),
  zellige: picture('zellige', 0.1),
  rugc: picture('rugc', 1),
  jute: picture('jute', 1),
}
for (let i = 1; i <= 9; i++) LOOK[`pic${i}`] = picture(`pic${i}`, 0.75) // on the walls

for (const [name, colour] of Object.entries(plan.looks || {})) LOOK[name] = { ...LOOK[name], colour }

const UNKNOWN = plain([0.5, 0.5, 0.5], 0.6)

/** The look of a surface for a small button. */
export function swatchOf(name) {
  const { colour, texture } = LOOK[name]
  const paint = `#${new THREE.Color(...colour).getHexString()}`
  if (!texture) return { backgroundColor: paint }
  return { backgroundColor: paint, backgroundImage: `url(${packed.tex[texture].src})`, backgroundBlendMode: 'multiply', backgroundSize: '140px' }
}

// How strongly each kind of lamp glows. The same figures as in engine/flat/lighting.py.
const GLOW = { disc: 14, shade: 2.6, strip: 9, globe: 3.4, cove: 5, halo: 5 }

// ---------------------------------------------------------------- one material per surface and room

const made = {}

/** isBaked: false, true, or 'empty' for the light of the flat without furniture. */
export function materialFor(name, room, isBaked) {
  // Blender sees no diffuse light on metal: use the room's average
  if (['inox', 'steel', 'brass'].includes(name)) isBaked = false
  return (made[`${name}|${room}|${isBaked}`] ||= makeMaterial(name, room, isBaked))
}

function makeMaterial(name, room, isBaked) {
  if (name.startsWith('glow ')) return lampMaterial(name, room, isBaked)
  if (name === 'glass' || name === 'rail') return glassMaterial(name)

  const look = LOOK[name] || UNKNOWN
  const material = new THREE.MeshStandardMaterial({
    name,
    color: new THREE.Color(...look.colour),
    roughness: look.roughness,
    metalness: look.metalness || 0,
    map: look.texture ? surfaces[look.texture] : null,
  })
  if (look.bumps) {
    material.normalMap = surfaces[look.bumps]
    material.normalScale.setScalar(look.bumps === 'boucle_n' ? 0.7 : 0.35)
  }
  if (name === 'sheer') Object.assign(material, { transparent: true, depthWrite: false })
  if (['sheer', 'paint', 'flax'].includes(name)) material.side = THREE.DoubleSide
  // the slab of a balcony can lie in one plane with the wall of the room below: the room wins
  if (name === 'ext') Object.assign(material, { polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 4 })
  return lightLike(room, material, isBaked)
}

/** name is "glow <kind> <room whose switch it follows>" */
function lampMaterial(name, room, isBaked) {
  const [, kind, ...words] = name.split(' ')
  const material = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0.85, 0.8, 0.72),
    roughness: 0.6,
    emissive: LAMP_COLOUR,
    emissiveIntensity: 0,
  })
  lightLike(room, material, isBaked)
  material.name = name
  lamps.push({ material, room: words.join(' '), strength: GLOW[kind] })
  return material
}

function glassMaterial(name) {
  const isRail = name === 'rail'
  return new THREE.MeshStandardMaterial({
    name,
    color: isRail ? 0x9fc9be : 0xffffff,
    transparent: true,
    opacity: isRail ? 0.13 : 0.06,
    roughness: 0.03,
    envMap: surroundings,
    envMapIntensity: 0.25,
    depthWrite: false,
  })
}

/** Plants and chairs bring their own pictures; only the light is ours. */
export function modelMaterial(original, room) {
  const key = original.uuid + room
  if (!made[key]) {
    original.name = 'mod' + original.name
    made[key] = lightLike(room, original.clone(), false)
  }
  return made[key]
}
