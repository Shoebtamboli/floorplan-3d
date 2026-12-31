// The page of a whole building: turn around it, point at a floor.
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { day, setDay } from '../daylight.js'
import { outside } from '../outside.js'
import { $, camera, packed, plan, renderer, scene, sun as sunOfRooms } from '../setup.js'
import { riseSet } from '../sun.mjs'
import { GROUND, clock } from '../town.js'
import { buildTower, glow, lightTower } from './model.js'

const { tower } = packed
const inWorld = (x, y, z) => new THREE.Vector3(x, GROUND + z, -y)
const isStill = matchMedia('(prefers-reduced-motion: reduce)').matches
const { smoothstep, lerp, clamp } = THREE.MathUtils

// ---------------------------------------------------------------- light

sunOfRooms.visible = false
const sun = new THREE.DirectionalLight('#fff', 1)
sun.castShadow = true
const isPhone = matchMedia('(pointer: coarse)').matches
if (tower.row.length > 1) sun.shadow.mapSize.set(isPhone ? 4096 : 8192, isPhone ? 1024 : 2048) // a long row in a low sun
else sun.shadow.mapSize.setScalar(isPhone ? 2048 : 4096)
sun.shadow.normalBias = 0.05
sun.shadow.bias = -0.0003
// all that throws a shadow: the towers and the plot
const [left, front, wide, deep] = tower.square
const highest = tower.levels.at(-1).z[1] + 5
const corners = [left, left + wide].flatMap((x) => [front + 8, front + deep - 6].flatMap((y) => [0, highest].map((z) => inWorld(x, y, z))))
sun.target.position.copy(corners[0]).add(corners.at(-1)).multiplyScalar(0.5)
scene.add(sun, sun.target)

const today = new Date()
const date = { year: today.getFullYear(), month: today.getMonth() + 1, day: today.getDate() }
const [, sunset] = riseSet(date.year, date.month, date.day)
export const TIMES = { Day: 14.5, Sunset: sunset - 0.4, Night: sunset + 0.45 }
let hour = TIMES.Sunset

function setHour(to) {
  hour = to
  setDay({ ...date, hour }, plan.faces.bearing)
  lightTower()
  const { value: way } = day.sunDirection
  sun.position.copy(sun.target.position).addScaledVector(new THREE.Vector3(way.x, Math.max(way.y, 0.03), way.z), 300)
  fitShadows()
  const { value: strength } = day.sunColour
  sun.color.setRGB(strength.x, strength.y, strength.z)
  sun.visible = strength.x > 0.01
  renderer.toneMappingExposure = lerp(day.exposure * lerp(1, 0.78, smoothstep(day.height, 5, 30)), 1.25, day.night.value)
  renderer.shadowMap.needsUpdate = true
  redraw()
}

/** The picture of the shadows holds the whole plot and nothing else, however the sun stands: so it stays sharp. */
function fitShadows() {
  const { camera: eye } = sun.shadow
  eye.position.copy(sun.position)
  eye.lookAt(sun.target.position)
  eye.updateMatrixWorld()
  const seen = new THREE.Box3().setFromPoints(corners.map((corner) => eye.worldToLocal(corner.clone())))
  Object.assign(eye, { left: seen.min.x, right: seen.max.x, bottom: seen.min.y, top: seen.max.y, near: Math.max(1, -seen.max.z - 5), far: -seen.min.z + 5 })
  eye.updateProjectionMatrix()
}

// ---------------------------------------------------------------- the camera

const orbit = new OrbitControls(camera, renderer.domElement)
Object.assign(orbit, { enableDamping: true, dampingFactor: 0.08, minDistance: 22, maxDistance: Math.max(175, wide * 1.4), maxPolarAngle: 1.62, minPolarAngle: 0.5, enablePan: false, rotateSpeed: 0.55 })
const VIEWS = Object.keys(tower.views).length
  ? tower.views
  : {
      Corner: [[-44, -76, 9], [2, -6, 20]],
      Front: [[0, -94, 17], [0, -6, 20.5]],
      Street: [[27, -66, 2.4], [-2, -8, 17.5]],
      Above: [[42, -72, 66], [0, -8, 17]],
    }
// a long row does not fit into an upright window: there you begin close to it, at its second view
const FIRST = Object.keys(VIEWS)[tower.row.length > 1 && innerWidth < innerHeight ? 1 : 0]
let flight = null

/** isClose: exactly there, also in an upright window. */
function flyTo(from, to, seconds = 1.6, isClose = false) {
  orbit.minDistance = isClose ? 2 : 22
  // an upright window is narrow: step back until the whole width is in it (fitWindow has a wider lens for it, too)
  if (!isClose && innerWidth < innerHeight) from = to.clone().add(from.clone().sub(to).multiplyScalar(clamp((0.59 * innerHeight) / innerWidth, 1, 1.32)))
  if (isStill || !seconds) {
    flight = null
    camera.position.copy(from)
    orbit.target.copy(to)
    orbit.update()
  } else {
    // around the tower, not through it
    const start = new THREE.Spherical().setFromVector3(camera.position.clone().sub(orbit.target))
    const end = new THREE.Spherical().setFromVector3(from.clone().sub(to))
    if (Math.abs(end.theta - start.theta) > Math.PI) end.theta += Math.sign(start.theta - end.theta) * Math.PI * 2
    flight = { start, end, target: [orbit.target.clone(), to], done: 0, seconds }
  }
  redraw()
}
const view = (name, seconds) => flyTo(...VIEWS[name].map((spot) => inWorld(...spot)), seconds)

function fly(seconds) {
  if (!flight) return
  flight.done = Math.min(1, flight.done + seconds / flight.seconds)
  const s = smoothstep(flight.done, 0, 1)
  const { start, end, target } = flight
  orbit.target.lerpVectors(target[0], target[1], s)
  camera.position.setFromSpherical(new THREE.Spherical(lerp(start.radius, end.radius, s), lerp(start.phi, end.phi, s), lerp(start.theta, end.theta, s))).add(orbit.target)
  if (flight.done === 1) flight = null
  redraw()
}

// ---------------------------------------------------------------- floors

const blocks = tower.row.map(({ x, name, words: more = [] }, index) => ({ x, name, index, floors: tower.levels.map(({ number, z, boxes, words, flat, at }) => ({
  number,
  index, // of its tower
  name: name ? `${name}, floor ${number}` : `Floor ${number}`,
  z,
  words: [...words, ...more],
  flat,
  at: at && [at[0] + x, at[1]],
  x,
  boxes: boxes.flatMap(([x0, x1, y0, y1]) => [[x0, x1], [-x1, -x0]].map(([a, b]) => new THREE.Box3(inWorld(a + x, y1, z[0] - 0.42), inWorld(b + x, y0, z[1] - 0.42)))),
})) }))
let block = blocks[Math.floor(blocks.length / 2)] // the numbers on the side belong to this tower
let pointed = null // the floor under the mouse
let chosen = null // the one you clicked
const shown = () => pointed || chosen

const ray = new THREE.Raycaster()
const spot = new THREE.Vector3()
function floorAt({ clientX, clientY }) {
  ray.setFromCamera(new THREE.Vector2((clientX / innerWidth) * 2 - 1, 1 - (clientY / innerHeight) * 2), camera)
  let nearest = Infinity
  let found = null
  for (const floor of blocks.flatMap(({ floors }) => floors))
    for (const box of floor.boxes) {
      if (!ray.ray.intersectBox(box, spot)) continue
      const far = spot.distanceTo(camera.position)
      if (far < nearest) [nearest, found] = [far, floor]
    }
  return found
}

let isFetched = false
function point(floor) {
  if (floor === pointed || visit) return
  pointed = floor
  if (floor?.flat && !isFetched) {
    // you may go in: let the browser fetch the flat already
    document.head.append(Object.assign(document.createElement('link'), { rel: 'prefetch', href: floor.flat }))
    isFetched = true
  }
  showFloor()
}
function choose(floor) {
  if (visit) return
  chosen = floor === chosen ? null : floor
  pointed = null
  showFloor()
  if (!chosen) return lookAtBlock()
  if (chosen.flat) return walkInto(chosen)
  const middle = (chosen.z[0] + chosen.z[1]) / 2
  const side = camera.position.x < chosen.x ? -1 : 1
  flyTo(inWorld(chosen.x + side * 21, -47, middle + 5), inWorld(chosen.x + side * 1.5, -8, middle))
}

/** One tower of the row from the front; a tower on its own from its corner. */
function lookAtBlock(seconds) {
  if (blocks.length === 1) return view(FIRST, seconds)
  flyTo(inWorld(block.x - 30, -84, 12), inWorld(block.x + 1, -6, 20), seconds)
}

function showFloor() {
  const floor = shown()
  // the old one goes out while the new one comes on
  const [now, before] = glow.map(({ value }) => value)
  if (floor && (now.x !== floor.z[0] || now.w !== -floor.x)) {
    before.copy(now)
    now.set(floor.z[0], floor.z[1], 0, -floor.x)
  }
  if (floor) setBlock(blocks[floor.index])
  for (const button of document.querySelectorAll('#floors button')) button.setAttribute('aria-pressed', Boolean(floor) && Number(button.dataset.floor) === floor.number)
  document.body.classList.toggle('pointing', Boolean(floor))
  if (floor) {
    $('#card h2').textContent = floor.name
    $('#card ul').replaceChildren(...[...floor.words, `About ${Math.round(floor.z[0])} m above the street`].map((words) => Object.assign(document.createElement('li'), { textContent: words })))
  }
  renderer.domElement.style.cursor = pointed ? 'pointer' : ''
  redraw()
}

function setBlock(next) {
  block = next
  for (const button of $('#towers').children) button.setAttribute('aria-pressed', Number(button.dataset.tower) === block.index)
}

function easeGlow(seconds) {
  const floor = shown()
  glow.forEach(({ value }, i) => {
    const goal = i === 0 && floor ? 1 : 0
    if (value.z === goal) return
    value.z = isStill ? goal : clamp(value.z + Math.sign(goal - value.z) * (seconds / 0.22), 0, 1)
    redraw()
  })
}

/** The card stands beside the building, at the height of its floor. */
function placeCard() {
  const floor = shown()
  if (!floor || innerWidth < 720) return void ($('#card').style.transform = '')
  const height = (floor.z[0] + floor.z[1]) / 2
  let right = -Infinity
  let y = 0
  for (const x of [-13.5, 13.5]) {
    spot.copy(inWorld(floor.x + x, -10, height)).project(camera)
    if (spot.x > right) [right, y] = [spot.x, spot.y]
  }
  const card = $('#card')
  const left = Math.min(((right + 1) / 2) * innerWidth + 46, innerWidth - card.offsetWidth - 84)
  const top = clamp(((1 - y) / 2) * innerHeight - 26, 14, innerHeight - card.offsetHeight - 14)
  card.style.transform = `translate(${left.toFixed(1)}px, ${top.toFixed(1)}px)`
}

// ---------------------------------------------------------------- into a flat and back

// The flat is a page of its own. It loads in a frame behind this one while you fly to its balcony; then this one fades.
let visit = null // { floor, frame, isReady, isThere, isInside }

function walkInto(floor) {
  const frame = document.createElement('iframe')
  frame.title = `Inside a home on floor ${floor.number}`
  frame.src = `${floor.flat}?floor=${floor.number}&tower=${floor.index}&hour=${hour.toFixed(2)}`
  document.body.prepend(frame)
  visit = { floor, frame }
  document.body.classList.add('visiting')
  $('#bar b').style.transform = ''
  const [x, y] = floor.at
  flyTo(inWorld(x + 1.2, y - 7.5, floor.z[0] + 2.1), inWorld(x, y + 3, floor.z[0] + 1.5), 2.8, true)
  setTimeout(() => {
    if (visit?.frame !== frame) return
    visit.isThere = true
    goInside()
  }, isStill ? 0 : 2700)
}

function goInside() {
  if (!visit?.isReady || !visit.isThere || visit.isInside) return
  visit.isInside = true
  document.body.classList.add('inside')
  const { frame } = visit
  setTimeout(() => {
    if (visit?.frame !== frame) return
    renderer.setAnimationLoop(null) // one of the two pages rests
    frame.focus()
    frame.contentWindow.postMessage({ tower: 'shown' }, '*')
  }, isStill ? 0 : 800)
}

function comeOut() {
  if (!visit) return
  const { frame } = visit
  visit = chosen = pointed = null
  renderer.setAnimationLoop(frameOfFilm)
  document.body.classList.remove('visiting', 'inside')
  showFloor()
  lookAtBlock(2.4)
  setTimeout(() => frame.remove(), 800) // its memory is free again
}

addEventListener('message', ({ source, data }) => {
  if (!visit || source !== visit.frame.contentWindow) return
  if (data?.flat === 'loading') $('#bar b').style.transform = `scaleX(${clamp(data.share, 0, 1) * 0.9})`
  else if (data?.flat === 'ready') {
    visit.isReady = true
    goInside()
  } else if (data?.flat === 'out') comeOut()
})

// ---------------------------------------------------------------- mouse, finger, keys

const canvas = renderer.domElement
let press = null
canvas.addEventListener('pointermove', (event) => {
  if (event.pointerType === 'mouse' && !event.buttons) point(floorAt(event))
})
canvas.addEventListener('pointerleave', () => point(null))
canvas.addEventListener('pointerdown', (event) => {
  press = [event.clientX, event.clientY]
  flight = null
})
canvas.addEventListener('pointerup', (event) => {
  if (!press || Math.hypot(event.clientX - press[0], event.clientY - press[1]) > 6) return
  const floor = floorAt(event)
  if (event.pointerType === 'mouse') return floor || chosen ? choose(floor || chosen) : null
  // a finger cannot point first: the first tap shows the floor, the second goes there
  if (floor && floor === pointed) choose(floor)
  else if (floor) point(floor)
  else if (chosen) choose(chosen)
  else point(null)
})
addEventListener('keydown', ({ key }) => {
  if (key !== 'Escape') return
  if (visit) comeOut()
  else if (chosen) choose(chosen)
})
orbit.addEventListener('change', () => {
  camera.position.y = Math.max(camera.position.y, GROUND + 1.6)
  redraw()
})

for (const { number } of [...tower.levels].reverse()) {
  const button = document.createElement('button')
  const own = () => block.floors.find((floor) => floor.number === number)
  Object.assign(button, { textContent: number, onclick: () => choose(own()), onfocus: () => point(own()), onblur: () => point(null) })
  button.onpointerenter = ({ pointerType }) => pointerType === 'mouse' && point(own())
  button.onpointerleave = () => point(null)
  button.dataset.floor = number
  button.setAttribute('aria-label', `Floor ${number}`)
  $('#floors').append(button)
}
if (blocks.length > 1)
  for (const { name, index } of blocks) {
    const button = Object.assign(document.createElement('button'), { textContent: name })
    button.dataset.tower = index
    button.onclick = () => {
      chosen = pointed = null
      setBlock(blocks[index])
      showFloor()
      lookAtBlock()
    }
    $('#towers').append(button)
  }
$('#towers').hidden = blocks.length === 1
setBlock(block)
$('#card .close').onclick = () => (visit ? comeOut() : chosen ? choose(chosen) : point(null))

let wantedHour = null
for (const name of Object.keys(TIMES)) {
  const button = Object.assign(document.createElement('button'), { textContent: name })
  button.setAttribute('aria-pressed', name === 'Sunset')
  button.onclick = () => {
    for (const other of $('#times').children) other.setAttribute('aria-pressed', other === button)
    if (isStill) setHour(TIMES[name])
    else wantedHour = TIMES[name]
    redraw()
  }
  $('#times').append(button)
}
for (const name of Object.keys(VIEWS)) {
  const button = Object.assign(document.createElement('button'), { textContent: name })
  button.onclick = () => {
    if (chosen) [chosen, pointed] = [null, null]
    showFloor()
    view(name)
  }
  $('#views').append(button)
}

// ---------------------------------------------------------------- drawing

let framesToDraw = 3
function redraw() {
  framesToDraw = 3
}

function fitWindow() {
  renderer.setSize(innerWidth, innerHeight, false)
  camera.aspect = innerWidth / innerHeight
  camera.fov = innerWidth < innerHeight ? 50 : 36
  if (innerWidth < 720) camera.setViewOffset(innerWidth, innerHeight, 26, 0, innerWidth, innerHeight) // beside the numbers
  else camera.clearViewOffset()
  camera.updateProjectionMatrix()
  redraw()
}

let drawn = 0
let late = 0
/** As in ../main.js: a phone that cannot draw 28 pictures a second gets fewer pixels, a step at a time. */
function keepUp(milliseconds) {
  if (framesToDraw <= 0 || milliseconds > 250) return
  drawn++
  if (milliseconds > 36) late++
  if (drawn < 40) return
  const pixels = renderer.getPixelRatio()
  if (late > 24 && pixels > 0.8) {
    renderer.setPixelRatio(pixels * 0.8)
    fitWindow()
  }
  drawn = late = 0
}

let sinceTraffic = 0
export function tick(seconds) {
  fly(seconds)
  if (!flight) orbit.update()
  easeGlow(seconds)
  if (wantedHour !== null) {
    const step = (wantedHour - hour) * Math.min(1, seconds * 3)
    if (Math.abs(wantedHour - hour) < 0.02) [wantedHour] = [null, setHour(wantedHour)]
    else setHour(hour + step)
  }
  if (!isStill) {
    clock.value += seconds
    sinceTraffic += seconds
    if (sinceTraffic > 1 / 30) {
      sinceTraffic %= 1 / 30
      framesToDraw = Math.max(framesToDraw, 1)
    }
  }
  if (framesToDraw <= 0) return
  framesToDraw--
  outside.group.children[0].position.copy(camera.position) // you never come nearer to the sky
  camera.near = clamp(camera.position.distanceTo(orbit.target) * 0.03, 0.5, 6) // from far away the depths need all their digits
  camera.updateProjectionMatrix()
  renderer.render(scene, camera)
  placeCard()
}

async function start() {
  document.title = tower.title
  $('h1').textContent = tower.title
  camera.far = 5000
  outside.group.children.at(-1).add(await buildTower()) // the town's own metres
  setHour(hour)
  fitWindow()
  view(FIRST, 0)
  await renderer.compileAsync(scene, camera)
  tick(0)
  document.body.classList.add('ready')
  renderer.setAnimationLoop(frameOfFilm)
}

let last = 0
function frameOfFilm(time) {
  keepUp(time - last)
  tick(Math.min(0.05, (time - last) / 1000 || 0))
  last = time
}
addEventListener('resize', fitWindow)

// for the tests in web/tests and the browser's console
window.flat = { camera, choose, day, floorAt, get floors() { return block.floors }, blocks, glow, lookAtBlock, orbit, point, renderer, scene, setHour, tick, view, TIMES, get chosen() { return chosen }, get visit() { return visit }, hour: () => hour, get pointed() { return pointed }, state: { mode: 'outside' }, opening: { end() {} }, enter() {} } // prettier-ignore

start().catch((error) => {
  console.error(error)
  $('#load').textContent = 'The building could not be loaded. Try a recent version of Chrome, Safari or Edge.'
})
