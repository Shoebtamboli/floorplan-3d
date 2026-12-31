// How a flat opens: the plan on paper, colour spreads over it from the living room, and in one move you come down
// through the open ceiling and stand before the window. A tap or a key goes straight there.
import * as THREE from 'three'
import { nameOf, setMode } from './above.js'
import { arriveIn } from './in-tower.js'
import { wantedExposure } from './clock.js'
import { day } from './daylight.js'
import { outside } from './outside.js'
import { showSwitches } from './panel.js'
import { area, drawPlan, isWall, sizeOf } from './plan-drawing.js'
import {
  $,
  CENTER_X,
  CENTER_Y,
  EYE_HEIGHT,
  HALF_DEPTH,
  HALF_WIDTH,
  PAPER,
  ROOMS,
  camera,
  ceilings,
  flatGroup,
  floors,
  isOn,
  isVisit,
  packed,
  plan,
  redraw,
  scene,
  state,
  walkingLens,
} from './setup.js'
import { goTo, isFree, me } from './walk.js'

const COLOUR = { from: 1.1, to: 3.2 } // seconds
const DOWN = { from: 3.0, to: 7.6 }
const FAR_LENS = 8 // degrees: from so far away a plan looks flat

const NEAR = camera.near
const living = ROOMS.find((room) => plan.types[room] === 'living')
const caption = $('#story')
const smooth = (x) => THREE.MathUtils.smootherstep(x, 0, 1)
const mix = THREE.MathUtils.lerp
/** Even steps for the eye: from 80 to 40 metres takes as long as from 4 to 2. */
const zoom = (from, to, share) => from * (to / from) ** share

let film = null

export const isOpening = () => film !== null

// ---------------------------------------------------------------- where you end up

/** Well back in the living room, before its widest window. -> { x, y, yaw } */
function bestSpot() {
  const windows = plan.glass.filter(([room]) => room === living).sort((a, b) => b[1] - a[1])
  // a kitchen may be open to the living room too, but from there you would look past its wall
  const hall = [living, ...(plan.one.find((rooms) => rooms.includes(living)) || []).filter((room) => plan.types[room] === 'dining')]
  const isInside = (x, y) => hall.some((room) => plan.rooms[room].some(([x0, y0, x1, y1]) => x > x0 && x < x1 && y > y0 && y < y1))
  const [x0, y0, x1, y1] = plan.rooms[living][0]
  const [middleX, middleY] = [(x0 + x1) / 2, (y0 + y1) / 2]
  let best = null
  if (windows.length) {
    const [, , , , , outX, outY] = windows[0]
    // the middle of the wall with the window
    const [wallX, wallY] = [outX ? (outX > 0 ? x1 : x0) : middleX, outY ? (outY > 0 ? y1 : y0) : middleY]
    for (let back = 1.4; back < 7; back += 0.15)
      for (let aside = -1.5; aside <= 1.5; aside += 0.15) {
        const [x, y] = [wallX - outX * back - outY * aside, wallY - outY * back + outX * aside]
        const score = -Math.abs(back - 4.9) - 0.9 * Math.abs(aside)
        if ((best && score <= best.score) || !isInside(x, y) || !isFree(x, y)) continue
        if ([0.25, 0.5, 0.75].every((part) => isInside(mix(x, wallX, part), mix(y, wallY, part))))
          best = { score, x, y, yaw: Math.atan2(-(wallX - x), -(wallY - y)) }
      }
  }
  if (best) return best
  const [x, y, lookX, lookY] = plan.start[living]
  return { x, y, yaw: Math.atan2(-(lookX - x), -(lookY - y)) }
}

function stand({ x, y, yaw }) {
  goTo(living)
  Object.assign(me, { x, y, yaw, pitch: -0.07 })
}

// ---------------------------------------------------------------- the plan on its sheet

function layPlan(floor) {
  const parts = floor.group.children.filter((child) => child.isMesh)
  const walls = parts.filter(({ userData }) => isWall(userData) || userData.name === 'upvc')
  const outlines = floor.rooms.flatMap((room) =>
    (plan.pieces?.[room]?.things || [])
      .filter(({ box, takes }) => takes && box[0] > 0.12 && box[1] > 0.12)
      .map(({ at: [x, y], box: [width, depth] }) => [x - width / 2, y - depth / 2, x + width / 2, y + depth / 2]),
  )
  const sheet = area(plan.box, Math.max(1.6, HALF_WIDTH * 0.3))
  const texture = new THREE.CanvasTexture(
    drawPlan({ walls, floor, outlines, sheet, scale: Math.min(150, 2600 / Math.max(sheet.width, sheet.depth)) }),
  )
  texture.colorSpace = THREE.SRGBColorSpace
  texture.anisotropy = 8
  const [x0, y0, x1, y1] = plan.rooms[living][0]
  const material = new THREE.ShaderMaterial({
    transparent: true,
    toneMapped: false,
    uniforms: { map: { value: texture }, reach: { value: 0 }, middle: { value: new THREE.Vector2((x0 + x1) / 2, (y0 + y1) / 2) } },
    vertexShader: `
      varying vec2 inPicture, spot;
      void main() {
        inPicture = uv;
        vec4 world = modelMatrix * vec4(position, 1.);
        spot = world.xz;
        gl_Position = projectionMatrix * viewMatrix * world;
      }
    `,
    fragmentShader: `
      uniform sampler2D map;
      uniform float reach;
      uniform vec2 middle;
      varying vec2 inPicture, spot;
      float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float noise(vec2 p) {
        vec2 cell = floor(p), f = fract(p);
        f = f * f * (3. - 2. * f);
        return mix(mix(hash(cell), hash(cell + vec2(1, 0)), f.x), mix(hash(cell + vec2(0, 1)), hash(cell + 1.), f.x), f.y);
      }
      void main() {
        // like water in paper: a soft edge that runs ahead here and there
        float edge = distance(spot, middle) + (noise(spot * 1.1) - .5) * 1.7 + (noise(spot * 4.) - .5) * .45;
        float paper = smoothstep(reach - .55, reach, edge);
        if (paper < .004) discard;
        gl_FragColor = vec4(texture2D(map, inPicture).rgb, paper);
        #include <colorspace_fragment>
      }
    `,
  })
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(sheet.width, sheet.depth), material)
  plane.rotation.x = -Math.PI / 2
  plane.position.set(CENTER_X, floor.level + plan.H + 0.05, CENTER_Y)
  plane.renderOrder = 20
  flatGroup.add(plane)
  return plane
}

// ---------------------------------------------------------------- start and end

/** Before the first picture. Without a living room, in a house or for who wants no motion there is no film. */
export function startOpening() {
  if (packed.house || !living) return
  const spot = bestSpot()
  stand(spot)
  state.room = living
  const inside = wantedExposure()
  if (isVisit) {
    state.exposure = inside
    state.room = '' // the next frame notices the room, and says so
    return arriveIn(spot.yaw)
  }
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return

  setMode('top')
  document.body.classList.add('opening')
  const wasOn = { ...isOn }
  for (const room of ROOMS) isOn[room] = true
  scene.background = PAPER
  day.veil.value = 1
  outside.group.visible = true // behind the paper for now
  const fits = Math.max(HALF_DEPTH + 1.2, (HALF_WIDTH + Math.max(1.6, HALF_WIDTH * 0.3)) / camera.aspect)
  film = {
    clock: 0,
    spot,
    wasOn,
    inside,
    above: day.exposure,
    level: floors[0].level,
    sheet: layPlan(floors[0]),
    far: (fits * 1.04) / Math.tan(THREE.MathUtils.degToRad(FAR_LENS / 2)),
    reach: Math.hypot(HALF_WIDTH, HALF_DEPTH) * 2 + 3,
    told: '',
  }
  state.exposure = film.above
  tell(plan.title, 'The plan')
  pose(0)
  for (const type of ['pointerdown', 'keydown', 'wheel']) addEventListener(type, skip, { capture: true, passive: false })
}

/** Straight to where the film ends. */
export function endOpening() {
  if (!film) return
  const { sheet, spot, wasOn, inside } = film
  film = null
  for (const type of ['pointerdown', 'keydown', 'wheel']) removeEventListener(type, skip, { capture: true })
  flatGroup.remove(sheet)
  sheet.material.uniforms.map.value.dispose()
  sheet.material.dispose()
  sheet.geometry.dispose()
  scene.background = null
  day.veil.value = 0
  camera.near = NEAR
  document.body.classList.remove('opening')
  tell('')
  Object.assign(isOn, wasOn)
  setMode('walk')
  stand(spot)
  state.exposure = inside
  showSwitches()
  redraw()
}

function skip(event) {
  if (event.type === 'keydown' && (event.metaKey || event.ctrlKey || event.altKey)) return
  event.preventDefault()
  event.stopPropagation()
  endOpening()
}

function tell(title, detail = '') {
  const words = [title, detail, title ? 'Tap to skip' : '']
  ;['b', 'span', 'i'].forEach((part, i) => (caption.querySelector(part).textContent = words[i]))
}

// ---------------------------------------------------------------- one frame

export function opening(seconds) {
  if (!film) return
  film.clock += Math.min(seconds, 0.05)
  if (film.clock >= DOWN.to) return endOpening()
  pose(film.clock)
  redraw()
}

function pose(clock) {
  const { spot, level, sheet, far, reach, above, inside } = film
  sheet.material.uniforms.reach.value = -1.6 + (reach + 1.6) * smooth((clock - COLOUR.from) / (COLOUR.to - COLOUR.from)) ** 1.4
  sheet.visible = clock < COLOUR.to

  const down = THREE.MathUtils.clamp((clock - DOWN.from) / (DOWN.to - DOWN.from), 0, 1)
  const share = smooth(down)
  const height = zoom(far * (1 - 0.012 * Math.min(clock, DOWN.from)), EYE_HEIGHT, share)
  // over the spot before the walls are around you, and only then the head goes up
  const over = smooth(down / 0.62)
  const lifted = smooth((down - 0.36) / 0.64)
  const lens = zoom(Math.tan(THREE.MathUtils.degToRad(FAR_LENS / 2)), Math.tan(THREE.MathUtils.degToRad(walkingLens() / 2)), smooth(down / 0.8))
  camera.position.set(mix(CENTER_X, spot.x, over), level + height, mix(CENTER_Y, spot.y, over))
  camera.rotation.set(mix(-Math.PI / 2, -0.07, lifted), spot.yaw * smooth((down - 0.1) / 0.8), 0)

  const isIn = height < plan.H + 0.2
  if (isIn && state.mode === 'top') {
    setMode('walk') // the floors shine and the traffic drives
    state.room = living
    Object.assign(isOn, film.wasOn)
  }
  // the lowered border of a ceiling is thick: you would come through it
  if (isIn) for (const mesh of ceilings) mesh.visible = height < plan.H - 0.6
  camera.fov = THREE.MathUtils.radToDeg(Math.atan(lens)) * 2
  camera.near = Math.max(NEAR, (height - plan.H - 1) * 0.5) // from far away the depths need all their digits
  camera.updateProjectionMatrix()
  day.veil.value = 1 - smooth((plan.H + 2.4 - height) / 2.6)
  if (day.veil.value < 1) scene.background = null
  state.exposure = mix(above, inside, smooth((down - 0.3) / 0.6))

  const words = clock < COLOUR.from + 0.5 ? [plan.title, 'The plan'] : height > 6 ? [plan.title, 'Your home'] : [nameOf(living), sizeOf(living)]
  if (words.join() !== film.told) tell(...words)
  film.told = words.join()
}
