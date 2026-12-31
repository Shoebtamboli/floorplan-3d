// "Measurements": how large the room is, how large every piece in it is, and how much floor is left.
//
// The sizes come from the finished shapes, see engine/flat/pieces.py.
import * as THREE from 'three'
import { LineMaterial } from 'three/addons/lines/LineMaterial.js'
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js'
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js'
import { nameOf, pinLabel, roomTags } from './above.js'
import { closeCards, whenCardsClose } from './cards.js'
import { sizeOf } from './plan-drawing.js'
import { $, EYE_HEIGHT, ROOMS, camera, floorOf, plan, redraw, scene, state } from './setup.js'
import { me, roomAt } from './walk.js'

const FLAT = 0.03 // metres: a rug
const THIN = 0.15 // a television on the wall
const ONLY_FOR_YOU = 1 // a layer that mirrors and the shiny floor do not see

let isOn = false
let room = null
let chosen = null
let turningTo = null // the piece you turn to after a click in the list
let tags = [] // { label, spot, weight, thing }, the most important first

export const isMeasuring = () => isOn
const thingsIn = (name) => (plan.pieces[name]?.things || []).filter(({ stays }) => stays || !state.isEmpty)

// ---------------------------------------------------------------- in words

const rounded = (value, digits) => (Math.round(value * 10 ** digits + 1e-6) / 10 ** digits).toFixed(digits)
const metres = (value) => rounded(value, 2)

function feet(value) {
  const inches = Math.round(value / 0.0254)
  return `${Math.floor(inches / 12)}′ ${inches % 12}″`
}

const squareFeet = (value) => Math.round(value * 10.7639)

/** The sides that say something: a rug has no height, a television on the wall no depth. */
function sidesOf({ box: [width, depth, height] }) {
  const [long, short] = width > depth ? [width, depth] : [depth, width]
  if (height < FLAT) return [long, short]
  return short < THIN ? [long, height] : [long, short, height]
}

const inMetres = (sides) => `${sides.map(metres).join(' × ')} m`
const inFeet = (sides) => sides.map(feet).join(' × ')

/** Six equal chairs are one line in the list. */
function groups(things) {
  const found = new Map()
  for (const thing of things) {
    const key = `${thing.name} ${inMetres(sidesOf(thing))}`
    if (!found.has(key)) found.set(key, [])
    found.get(key).push(thing)
  }
  return [...found.values()].sort((a, b) => sizeInAir(b[0]) - sizeInAir(a[0]))
}
const sizeInAir = ({ box: [width, depth, height] }) => width * depth * height

// ---------------------------------------------------------------- the card

function showCard() {
  const { area, high } = plan.pieces[room]
  const taken = plan.pieces[room][state.isEmpty ? 'built' : 'taken']
  const things = thingsIn(room)
  const [x0, y0, x1, y1] = plan.rooms[room][0]
  const isOneRectangle = plan.rooms[room].length === 1
  $('#measuredRoom').textContent = nameOf(room)
  $('#roomSize').textContent = `${isOneRectangle ? '' : 'Largest part '}${sizeOf(room)}${high ? `, ${metres(high)} m high` : ''}`
  $('#roomFeet').textContent = `${inFeet([x1 - x0, y1 - y0])}${high ? `, ${feet(high)} high` : ''}`
  const share = Math.round((taken / area) * 100)
  $('#floorTaken').style.width = `${share}%`
  $('#floorWords').textContent = things.length
    ? `${state.isEmpty ? 'What is built in' : 'Furniture'} stands on ${share}% of the floor. ${rounded(area - taken, 1)} of ${rounded(area, 1)} m² are free (${squareFeet(area - taken)} of ${squareFeet(area)} sq ft).`
    : `${rounded(area, 1)} m² of floor (${squareFeet(area)} sq ft), all free.`
  $('#pieces').replaceChildren(
    ...groups(things).map((same) => {
      const line = document.createElement('li')
      const button = document.createElement('button')
      const name = document.createElement('b')
      const size = document.createElement('span')
      name.textContent = same[0].name + (same.length > 1 ? ` × ${same.length}` : '')
      size.textContent = inMetres(sidesOf(same[0]))
      button.append(name, size)
      button.setAttribute('aria-pressed', same.includes(chosen))
      if (same.includes(chosen)) {
        const more = document.createElement('small')
        const takes = same[0].takes ? `, stands on ${rounded(same[0].takes, 1)} m² of floor` : ''
        more.textContent = inFeet(sidesOf(same[0])) + takes
        button.append(more)
      }
      button.onclick = () => {
        const next = same[(same.indexOf(chosen) + 1) % same.length]
        choose(same.length === 1 && chosen === next ? null : next)
        turningTo = chosen
      }
      line.append(button)
      return line
    }),
  )
  $('#pieces [aria-pressed="true"]')?.scrollIntoView({ block: 'nearest' })
}

// ---------------------------------------------------------------- lines in the room

const lines = (color, linewidth, depthTest) => {
  const drawn = new LineSegments2(
    new LineSegmentsGeometry(),
    new LineMaterial({ color, linewidth, depthTest, transparent: true, toneMapped: false }),
  )
  drawn.layers.set(ONLY_FOR_YOU)
  drawn.frustumCulled = false
  drawn.renderOrder = 5
  drawn.visible = false
  scene.add(drawn)
  return drawn
}
const roomLines = lines(0xffc27a, 2, true)
const boxLines = lines(0xffc27a, 3, false)

const EDGES = new THREE.EdgesGeometry(new THREE.BoxGeometry(1, 1, 1))

function placeOf({ at: [x, y, low], box: [width, depth, height], turn }) {
  const middle = new THREE.Vector3(x, low + height / 2, y)
  const turned = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -turn)
  return new THREE.Matrix4().compose(middle, turned, new THREE.Vector3(width, height, depth))
}

function draw(target, points) {
  target.visible = points.length > 0
  if (!points.length) return
  target.geometry.dispose()
  target.geometry = new LineSegmentsGeometry().setPositions(points)
}

/** Along two walls: the ones you look at, not the ones behind you. */
function roomSides() {
  const [x0, y0, x1, y1] = plan.rooms[room][0]
  const isWalking = state.mode === 'walk'
  const height = floorOf[room].level + 0.03
  const x = isWalking && me.x < (x0 + x1) / 2 ? x1 - 0.06 : x0 + 0.06
  const y = isWalking && me.y > (y0 + y1) / 2 ? y0 + 0.06 : y1 - 0.06
  return [
    { from: [x0, y], to: [x1, y], end: [0, 0.08], length: x1 - x0, height },
    { from: [x, y0], to: [x, y1], end: [0.08, 0], length: y1 - y0, height },
  ]
}

function showLines() {
  draw(boxLines, chosen ? [...EDGES.clone().applyMatrix4(placeOf(chosen)).attributes.position.array] : [])
  const points = []
  const line = ([ax, ay], [bx, by], height) => points.push(ax, height, ay, bx, height, by)
  for (const { from, to, end, height } of roomSides()) {
    line(from, to, height)
    for (const [x, y] of [from, to]) line([x - end[0], y - end[1]], [x + end[0], y + end[1]], height)
  }
  draw(roomLines, points)
}

// ---------------------------------------------------------------- labels

function makeTag(spot, weight, words, thing) {
  const label = document.createElement(thing ? 'button' : 'span')
  label.className = thing ? 'tag piece' : 'tag side'
  label.append(...words)
  if (thing) label.onclick = () => choose(thing === chosen ? null : thing)
  $('#sizeTags').append(label)
  tags.push({ label, spot, weight, thing })
}

function makeTags() {
  $('#sizeTags').replaceChildren()
  tags = []
  for (const thing of thingsIn(room)) {
    const { at, box, name } = thing
    const isChosen = thing === chosen
    const size = document.createElement('span')
    size.textContent = inMetres(sidesOf(thing))
    makeTag([at[0], at[2] + (isChosen ? box[2] + 0.08 : box[2] * 0.6), at[1]], isChosen ? 1e3 : sizeInAir(thing), [name, size], thing)
    tags.at(-1).label.classList.toggle('on', isChosen)
  }
  for (const { from, to, length, height } of roomSides())
    makeTag([(from[0] + to[0]) / 2, height, (from[1] + to[1]) / 2], state.mode === 'walk' ? 100 : 0, [`${metres(length)} m`])
  tags.sort((a, b) => b.weight - a.weight)
}

const inFront = new THREE.Vector3()

/** What lies over the picture: no label belongs under it. */
const boxesInTheWay = () =>
  ['#measures', '#panel', '#shows', '#hint', '#roomSwitch', '#menuBtn', '#chip', '#stick'].map((box) => {
    const { left, top, right, bottom } = $(box).getBoundingClientRect()
    return [left, top, right, bottom]
  })

/** Every frame: pin the labels. One that would cover a more important one stays away. */
export function placeSizes() {
  if (!isOn) return
  const shown = boxesInTheWay()
  camera.updateMatrixWorld()
  for (const { label, spot } of tags) {
    inFront.set(...spot).applyMatrix4(camera.matrixWorldInverse)
    let isSeen = inFront.z < -0.3
    if (isSeen) {
      label.hidden = false
      const { across, down } = pinLabel(label, ...spot)
      const [wide, high] = [label.offsetWidth / 2 + 3, label.offsetHeight / 2 + 3]
      const place = [across - wide, down - high, across + wide, down + high]
      isSeen =
        across > 0 && across < innerWidth && down > 0 && down < innerHeight &&
        !shown.some(([left, top, right, bottom]) => place[0] < right && place[2] > left && place[1] < bottom && place[3] > top)
      if (isSeen) shown.push(place)
    }
    label.hidden = !isSeen
  }
}

// ---------------------------------------------------------------- choosing

function choose(thing) {
  chosen = thing
  turningTo = null
  showAll()
}

function showAll() {
  showCard()
  showLines()
  makeTags()
  redraw()
}

export function measureRoom(next) {
  if (!next || next === room || !plan.pieces[next]) return
  if (room) roomTags[room].classList.remove('measured')
  room = next
  roomTags[room].classList.add('measured')
  choose(null)
}

/** The piece at a point of the model: the smallest one round it. A blanket hangs a little over its bed. */
export function pieceAt({ x, y, z }) {
  let best = null
  for (const name of ROOMS)
    for (const thing of thingsIn(name)) {
      const { at, box, turn } = thing
      if (box[2] < FLAT) continue // you walk over it
      const [dx, dy] = [x - at[0], z - at[1]]
      const across = Math.abs(dx * Math.cos(turn) + dy * Math.sin(turn))
      const along = Math.abs(dy * Math.cos(turn) - dx * Math.sin(turn))
      const isInside =
        across < box[0] / 2 + 0.08 && along < box[1] / 2 + 0.08 && y > at[2] + 0.02 && y < at[2] + box[2] + 0.02
      if (isInside && (!best || sizeInAir(thing) < sizeInAir(best.thing))) best = { thing, room: name }
    }
  return best
}

/** A click while measuring; true if there was a piece. */
export function measureAt(point) {
  const found = pieceAt(point)
  if (!found) return false
  measureRoom(found.room)
  choose(found.thing === chosen ? null : found.thing)
  return true
}

// ---------------------------------------------------------------- on and off

function setMeasuring(on) {
  if (on === isOn) return
  if (on) closeCards()
  isOn = on
  document.body.classList.toggle('measuring', on)
  $('#measure').setAttribute('aria-pressed', on)
  for (const name of ROOMS) {
    const size = document.createElement('span')
    size.textContent = sizeOf(name)
    roomTags[name].replaceChildren(nameOf(name), ...(on ? [size] : []))
  }
  if (room) roomTags[room].classList.remove('measured')
  room = null
  roomLines.visible = boxLines.visible = false
  if (on) {
    measureRoom(roomAt(me.x, me.y, me.z) || state.room || plan.entry)
  } else {
    chosen = turningTo = null
    tags = []
    $('#sizeTags').replaceChildren()
  }
  redraw()
}

export const stopMeasuring = () => setMeasuring(false)

let sidesFor = ''
/** One frame: the card follows you from room to room, and your head turns to what you chose in the list. */
export function measure(seconds) {
  if (!isOn || state.mode !== 'walk') return
  measureRoom(state.room)
  const sides = JSON.stringify([room, roomSides()])
  if (sides !== sidesFor) {
    sidesFor = sides
    showLines()
    makeTags()
  }
  if (state.looksFreely > 0) turningTo = null
  if (!turningTo) return
  const { at, box } = turningTo
  const [dx, dy] = [at[0] - me.x, at[1] - me.y]
  const height = at[2] + box[2] / 2 - me.z - EYE_HEIGHT
  const yaw = Math.atan2(-dx, -dy) - me.yaw
  const left = Math.atan2(Math.sin(yaw), Math.cos(yaw))
  const up = THREE.MathUtils.clamp(Math.atan2(height, Math.hypot(dx, dy)), -1.1, 1.1) - me.pitch
  const part = Math.min(1, seconds * 5)
  me.yaw += left * part
  me.pitch += up * part
  if (Math.abs(left) + Math.abs(up) < 0.01) turningTo = null
  redraw()
}

whenCardsClose(stopMeasuring)
camera.layers.enable(ONLY_FOR_YOU)
$('#measure').hidden = !plan.pieces // an older scene.json has none
$('#measure').onclick = () => setMeasuring(!isOn)
$('#measures .close').onclick = stopMeasuring

// From above a click on a name measures that room instead of walking in.
$('#tags').addEventListener(
  'click',
  (event) => {
    const name = ROOMS.find((one) => roomTags[one].contains(event.target))
    if (!isOn || !name) return
    event.stopPropagation()
    measureRoom(name)
  },
  true,
)
