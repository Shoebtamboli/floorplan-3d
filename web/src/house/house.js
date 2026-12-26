// The whole house from outside, and as the view from the windows.
//
// It is a scene of its own, drawn before the rooms. Outside it has its own light, camera moves and buttons;
// from inside, the rooms are drawn over it, so it shows wherever a window or a railing leaves room.
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { Sky } from 'three/addons/objects/Sky.js'
import { CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js'
import { day } from '../daylight.js'
import { outside } from '../outside.js'
import { $, camera, packed, redraw, redrawShadows, renderer, state } from '../setup.js'
import { measurements } from './measurements.js'
import { bumps, picture } from './textures.js'
import { trees } from './trees.js'

export const house = packed.house // undefined for a flat

const scene = new THREE.Scene()
const root = new THREE.Group() // heights in here count from the ground
scene.add(root)
const place = (x, y, z) => new THREE.Vector3(x, z, -y) // y points away from the road here

// ---------------------------------------------------------------- materials

const LOOK = {
  plaster: { color: '#f3f1ec', bump: ['plaster', 1.5, 1.5, 0.25] },
  wood: { map: ['slats', 0.8, 0.8], roughness: 0.6 },
  charcoal: { color: '#2b2c2e', roughness: 0.55 },
  brick: { map: ['brick', 0.96, 0.6], bump: ['brickJoints', 0.96, 0.6, 1.2] },
  frame: { color: '#1b1c1e', roughness: 0.4, metalness: 0.4 },
  door: { color: '#8a6a4c', roughness: 0.55 },
  floor: { color: '#a3a19b', bump: ['plaster', 2, 2, 0.3] },
  wall: { map: ['concrete', 3, 3], bump: ['plaster', 1.2, 1.2, 0.6] },
  gate: { color: '#3a2f28', roughness: 0.5 },
  line: { color: '#f3f1ea' },
  land: { map: ['earth', 7, 7], bump: ['asphaltGrain', 1.4, 1.4, 2] },
  road: { map: ['asphalt', 4, 4], bump: ['asphaltGrain', 1, 1, 0.8], roughness: 0.95 },
  paving: { map: ['paving', 1.2, 1.2], roughness: 0.9 },
  garden: { map: ['grass', 3, 3], bump: ['asphaltGrain', 0.7, 0.7, 2] },
}

// The light map holds square roots: finer steps in the shade. It knows the sky only; a little more comes back
// from the sunlit ground, even deep under the house.
const AO = THREE.ShaderChunk.aomap_fragment.replace(
  /float ambientOcclusion = .*;/,
  'float skyPart = texture2D( aoMap, vAoMapUv ).r; float ambientOcclusion = skyPart * skyPart;',
)
const FROM_GROUND = '\nreflectedLight.indirectDiffuse += diffuseColor.rgb * bounce * ( 1. - ambientOcclusion );'
const bounce = { value: new THREE.Color() }

function material(name, light) {
  const { map, bump, ...rest } = LOOK[name]
  const made = new THREE.MeshStandardMaterial({ roughness: 0.88, metalness: 0, ...rest, aoMap: light })
  made.shadowSide = THREE.DoubleSide // the back alone lets a line of sun through where a wall meets a slab
  if (map) made.map = picture(...map)
  if (bump) {
    made.bumpMap = bumps(...bump.slice(0, 3))
    made.bumpScale = bump[3]
  }
  made.onBeforeCompile = (shader) => {
    shader.uniforms.bounce = bounce
    shader.fragmentShader = `uniform vec3 bounce;
${shader.fragmentShader}`.replace('#include <aomap_fragment>', AO + FROM_GROUND)
  }
  return made
}

const glass = {
  window: new THREE.MeshStandardMaterial({
    color: '#0d1519',
    roughness: 0.04,
    metalness: 0.1,
    transparent: true,
    opacity: 0.62,
    emissive: '#ffb765',
    emissiveIntensity: 0,
    depthWrite: false,
  }),
  railing: new THREE.MeshStandardMaterial({
    color: '#a9c3cc',
    roughness: 0.05,
    transparent: true,
    opacity: 0.26,
    depthWrite: false,
  }),
}

// ---------------------------------------------------------------- the model

// what the rooms bring themselves: "1" windows, doors and railings of a floor, "s" in the staircase, "t" on the terrace
const thisFloor = []
let treeGroup, sizes

const bytes = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0)).buffer

async function lightMap(source) {
  const image = new Image()
  image.src = source
  await image.decode()
  const map = new THREE.Texture(image)
  map.channel = 1
  map.generateMipmaps = false // smaller copies would mix neighbouring pieces
  map.minFilter = THREE.LinearFilter
  map.needsUpdate = true
  return map
}

function add(shape, look, onThisFloor) {
  const mesh = new THREE.Mesh(shape, look)
  mesh.receiveShadow = true
  root.add(mesh)
  if (onThisFloor) thisFloor.push({ mesh, part: onThisFloor })
  return mesh
}

/** Flat four-cornered pieces, textured in metres. */
function piecesShape({ p, l }) {
  const corners = new Float32Array(bytes(p))
  const pieces = corners.length / 12
  const position = new Float32Array(pieces * 12)
  const normal = new Float32Array(pieces * 12)
  const uv = new Float32Array(pieces * 8)
  const index = new Uint32Array(pieces * 6)
  const [a, b, first, n] = [0, 0, 0, 0].map(() => new THREE.Vector3())
  for (let i = 0; i < pieces; i++) {
    const at = (k) => corners.subarray(i * 12 + k * 3, i * 12 + k * 3 + 3)
    a.set(...at(1)).sub(first.set(...at(0)))
    b.set(...at(3)).sub(first)
    n.crossVectors(a, b).normalize()
    for (let k = 0; k < 4; k++) {
      const [x, y, z] = at(k)
      position.set([x, z, -y], i * 12 + k * 3)
      normal.set([n.x, n.z, -n.y], i * 12 + k * 3)
      const liesFlat = Math.abs(n.z) > 0.7
      uv.set(liesFlat ? [x, y] : [Math.abs(n.x) > Math.abs(n.y) ? y : x, z], i * 8 + k * 2)
    }
    index.set(
      [0, 1, 2, 0, 2, 3].map((k) => i * 4 + k),
      i * 6,
    )
  }
  const shape = new THREE.BufferGeometry()
  shape.setAttribute('position', new THREE.BufferAttribute(position, 3))
  shape.setAttribute('normal', new THREE.BufferAttribute(normal, 3))
  shape.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
  shape.setAttribute('uv1', new THREE.BufferAttribute(new Uint16Array(bytes(l)), 2, true))
  shape.setIndex(new THREE.BufferAttribute(index, 1))
  return shape
}

export async function loadHouse() {
  if (!house) return
  root.position.y = house.ground.level
  const [onHouse, onGround] = await Promise.all([lightMap(house.light.house), lightMap(house.light.ground)])

  const looks = {}
  for (const [name, pieces] of Object.entries(house.groups)) {
    const [look, floor] = name.split('@') // "frame@1": belongs to the floor you can enter
    looks[look] ||= material(look, onHouse)
    add(piecesShape(pieces), looks[look], floor).castShadow = look !== 'line'
  }

  const [left, front, side] = house.groundSquare
  for (const [name, height, outline] of house.groundShapes) {
    const shape = new THREE.ShapeGeometry(new THREE.Shape(outline.map(([x, y]) => new THREE.Vector2(x, y))))
    const { position } = shape.attributes
    const spots = new Float32Array(position.count * 2)
    const metres = new Float32Array(position.count * 2)
    for (let i = 0; i < position.count; i++) {
      const [x, y] = [position.getX(i), position.getY(i)]
      spots.set([(x - left) / side, (y - front) / side], i * 2)
      metres.set([x, y], i * 2)
    }
    shape.setAttribute('uv', new THREE.BufferAttribute(metres, 2))
    shape.setAttribute('uv1', new THREE.BufferAttribute(spots, 2))
    const mesh = add(shape, material(name, onGround))
    mesh.rotation.x = -Math.PI / 2
    mesh.position.y = height
  }

  for (const [kind, onThisFloor, x0, x1, y0, y1, z0, z1] of house.glass) {
    const pane = new THREE.BoxGeometry(x1 - x0, z1 - z0, y1 - y0)
    pane.translate((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2)
    add(pane, glass[kind], onThisFloor).renderOrder = kind === 'railing' ? 2 : 1
  }
  treeGroup = trees(place, house.trees || [])
  sizes = measurements(place, house)
  root.add(treeGroup, sizes)
  sizes.visible = false
  setUpControls()
}

// ---------------------------------------------------------------- light

const middle = place(...(house?.middle || [0, 0, 0])) // of the house: the sun aims at it
const sun = new THREE.DirectionalLight('#fff', 3)
sun.castShadow = true
sun.shadow.mapSize.setScalar(matchMedia('(pointer: coarse)').matches ? 2048 : 4096)
Object.assign(sun.shadow.camera, { left: -27, right: 27, top: 24, bottom: -24, near: 1, far: 170 })
sun.shadow.normalBias = 0.03
sun.shadow.bias = -0.0002
sun.target.position.copy(middle)
const open = new THREE.HemisphereLight('#bcd4ff', '#8d8476', 1)
scene.fog = new THREE.Fog('#dfe6ea', 55, 210)

const sky = new Sky()
sky.scale.setScalar(800)
sky.material.uniforms.rayleigh.value = 1.1
sky.material.uniforms.mieCoefficient.value = 0.005
sky.material.uniforms.mieDirectionalG.value = 0.8
root.add(sun, sun.target, sky)
scene.add(open) // not in root: three takes the direction of this light from its height above 0

// the sky alone, as the reflection in the windows
const mirror = new THREE.PMREMGenerator(renderer)
const skyAlone = new THREE.Scene()
const skyCopy = new Sky()
skyCopy.scale.setScalar(800)
skyCopy.material = sky.material
const soil = new THREE.Mesh(new THREE.CircleGeometry(700, 24), new THREE.MeshBasicMaterial())
soil.rotation.x = -Math.PI / 2
soil.position.y = -6
skyAlone.add(skyCopy, soil)

const { smoothstep } = THREE.MathUtils
const blend = (night, light, share) => new THREE.Color(night).lerp(new THREE.Color(light), share)
let shadowsAreOld = true
let mirrored

/** After every change of the clock or the direction. */
export function lightHouse() {
  if (!house) return
  const { height } = day
  const direction = day.sunDirection.value
  const light = smoothstep(height, -7, 12)
  const low = 1 - smoothstep(height, 0, 24)

  sun.position.copy(middle).addScaledVector(new THREE.Vector3(direction.x, Math.max(direction.y, 0.02), direction.z), 85)
  sun.color.copy(blend('#fff6ea', '#ff9a4a', low))
  sun.userData.outside = 4.6 * smoothstep(height, -0.8, 14)
  open.color.copy(blend('#8b97b8', '#d3e0fa', light))
  open.groundColor.copy(blend('#55524d', '#b8ab97', light))
  open.userData.outside = 0.8 + 1.45 * light
  scene.fog.color.copy(blend('#2a2f3d', '#e3e8ea', light).lerp(blend('#2a2f3d', '#e8c9a8', light), low * 0.6))
  sky.material.uniforms.sunPosition.value.set(direction.x, Math.max(direction.y, -0.035), direction.z) // a glow remains
  soil.material.color.copy(blend('#1b1c20', '#77736a', light))
  glass.window.emissiveIntensity = 0.75 * (1 - smoothstep(height, -5, 3))
  scene.userData.exposure = 0.62 + 0.75 * (1 - light)

  const before = [renderer.toneMapping, renderer.toneMappingExposure]
  mirrored?.dispose()
  mirrored = mirror.fromScene(skyAlone, 0, 1, 1000)
  ;[renderer.toneMapping, renderer.toneMappingExposure] = before
  glass.window.envMap = glass.railing.envMap = mirrored.texture
  glass.window.envMapIntensity = 0.9
  glass.railing.envMapIntensity = 0.6
  shadowsAreOld = true
}

// ---------------------------------------------------------------- drawing

/** where you walk: in a 'room', or in the open on the 'ground' or the 'terrace', where of the rooms little is drawn. */
export function drawHouse(where = 'room') {
  const fromInside = state.mode === 'walk'
  renderer.toneMapping = fromInside ? THREE.NeutralToneMapping : THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = fromInside ? state.exposure : scene.userData.exposure
  // eyes that are used to the room see the bright outside a little less glaring than it is
  const inRoom = fromInside && where === 'room'
  const dimmed = inRoom ? 0.72 * Math.min(1, 0.95 / state.exposure) ** 0.72 : 1
  sun.intensity = sun.userData.outside * dimmed
  open.intensity = open.userData.outside * dimmed
  bounce.value.copy(open.groundColor).multiplyScalar(open.intensity * 0.045)

  sky.visible = !fromInside
  if (fromInside !== (outside.group.parent === scene)) scene.add(outside.group)
  outside.group.visible = fromInside
  for (const { mesh, part } of thisFloor)
    mesh.visible = !fromInside || (part === 't' ? where === 'ground' : where !== 'room' && part !== 's')

  renderer.shadowMap.needsUpdate = shadowsAreOld
  shadowsAreOld = false
  renderer.render(scene, camera)
  if (!fromInside) {
    turnCompass()
    sizes.seenFrom(orbit.getPolarAngle())
  }
  words.render(scene, camera)
  words.domElement.hidden = fromInside
}

export const compileHouse = async () => {
  if (!house) return
  for (const toneMapping of [THREE.NeutralToneMapping, THREE.ACESFilmicToneMapping]) {
    renderer.toneMapping = toneMapping
    await renderer.compileAsync(scene, camera)
  }
}

// ---------------------------------------------------------------- looking around outside

const words = new CSS2DRenderer()
words.domElement.className = 'words'

const orbit = new OrbitControls(camera, renderer.domElement)
Object.assign(orbit, { enabled: false, enableDamping: false, minDistance: 4, maxDistance: 85, maxPolarAngle: 2.2 })
orbit.addEventListener('start', () => (flight = null))
orbit.addEventListener('change', () => {
  const lowest = house.ground.level + 0.6 // never below the road
  if (camera.position.y < lowest) camera.position.y = lowest
  redraw()
})

let flight

export function view(name, seconds = 1.4) {
  let [from, to] = house.views[name].map(([x, y, z]) => place(x, y, z + house.ground.level))
  const isNarrow = camera.aspect < 1
  if (isNarrow && name !== 'street') from = to.clone().add(from.clone().sub(to).multiplyScalar(name === 'above' ? 1.5 : 1.75))
  if (seconds) {
    flight = { from: [camera.position.clone(), orbit.target.clone()], to: [from, to], done: 0, seconds }
  } else {
    flight = null
    camera.position.copy(from)
    orbit.target.copy(to)
    orbit.update()
  }
  redraw()
}

/** One frame of flying to another view. */
export function flyOn(seconds) {
  if (!flight || state.mode !== 'outside') return
  flight.done = Math.min(1, flight.done + seconds / flight.seconds)
  const eased = flight.done * flight.done * (3 - 2 * flight.done)
  camera.position.lerpVectors(flight.from[0], flight.to[0], eased)
  orbit.target.lerpVectors(flight.from[1], flight.to[1], eased)
  if (flight.done === 1) flight = null
  orbit.update()
  redraw()
}

/** Coming from inside, you start at the corner again. */
export function showHouse(isShown) {
  if (!house) return
  document.body.classList.toggle('outside', isShown)
  orbit.enabled = isShown
  camera.near = 0.04
  if (!isShown) return
  camera.fov = 42
  camera.near = 0.3
  camera.clearViewOffset()
  camera.updateProjectionMatrix()
  view('corner', 0)
}

export function fitHouse() {
  words.setSize(innerWidth, innerHeight)
}

// ---------------------------------------------------------------- compass and buttons

const NAMES = ['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west']
const [ahead, top] = [new THREE.Vector3(), new THREE.Vector3()]

export function heading() {
  camera.getWorldDirection(ahead)
  // looking steeply down, "ahead" is where the top of the picture points
  const way = ahead.y < -0.7 ? top.set(0, 1, 0).transformDirection(camera.matrixWorld) : ahead
  return (state.facing - THREE.MathUtils.radToDeg(Math.atan2(way.x, way.z)) + 720) % 360
}

function turnCompass() {
  const now = heading()
  $('#rose g').setAttribute('transform', `rotate(${-now} 50 50)`)
  $('#heading').textContent = `Looking ${NAMES[Math.round(now / 45) % 8]}`
}

function setUpControls() {
  document.body.classList.add('house')
  renderer.domElement.after(words.domElement)
  for (const button of document.querySelectorAll('[data-view]')) {
    button.onclick = () => view(button.dataset.view)
    button.textContent = house.viewNames?.[button.dataset.view] || button.textContent
  }
  $('#sizes').onchange = (event) => {
    sizes.visible = event.target.checked
    redraw()
  }
  $('#trees').onchange = (event) => {
    treeGroup.visible = event.target.checked
    shadowsAreOld = true
    redrawShadows()
  }
  if (!house.trees?.length) $('#trees').parentElement.remove()
  fitHouse()
}

export const parts = { scene, root, place, get trees() { return treeGroup }, get sizes() { return sizes } } // prettier-ignore
