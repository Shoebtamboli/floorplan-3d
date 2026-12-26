// The view from above, with room names and the compass.
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { screenPoint } from './main.js'
import { outside, upper } from './materials.js'
import { massing } from './model.js'
import {
  $,
  CENTER_X,
  CENTER_Y,
  HALF_X,
  HALF_Y,
  ROOMS,
  SIZE,
  camera,
  renderer,
  shade,
  state,
  wake,
} from './setup.js'
import { goTo } from './walk.js'

export const orbit = new OrbitControls(camera, renderer.domElement)
orbit.enabled = false
orbit.enableDamping = false
orbit.maxPolarAngle = 1.25
orbit.minDistance = 5
orbit.maxDistance = 90
orbit.addEventListener('change', wake)
export const tags = {}
for (const r of ROOMS) {
  const b = document.createElement('button')
  b.className = 'tag'
  b.textContent = r
  b.onclick = () => goTo(r)
  $('#tags').append(b)
  tags[r] = b
}
// from above, centre the flat between the clock and the room list
export function frame() {
  const w = innerWidth,
    h = innerHeight
  if (state.mode === 'top' && w > 720 && h > 560) camera.setViewOffset(w, h, -30, 0, w, h)
  else camera.clearViewOffset()
  camera.updateProjectionMatrix()
}
const winds = ['North', 'East', 'South', 'West'].map((n, i) => {
  const e = document.createElement('span')
  e.className = 'wind' + (i ? '' : ' n')
  e.textContent = n
  $('#tags').append(e)
  return [i * 90, e]
})
export const pin = (e, x, y, z, m = -1e4) => {
  screenPoint.set(x, y, z).project(camera)
  e.style.transform = `translate(-50%,-50%) translate(${Math.min(innerWidth - m, Math.max(m, ((screenPoint.x + 1) / 2) * innerWidth))}px,${((1 - screenPoint.y) / 2) * innerHeight}px)`
}
export function compass() {
  // bearing b lies towards (-sin, cos)(b - face) on the plan; the dial shows what is up on the screen
  for (const [b, e] of winds) {
    const a = ((b - state.face) * Math.PI) / 180
    pin(e, CENTER_X - Math.sin(a) * (HALF_X + 2.3), 1.4, CENTER_Y + Math.cos(a) * (HALF_Y + 2.4), 24)
  }
  $('#rose g').setAttribute(
    'transform',
    `rotate(${-(state.face + 180 - (orbit.getAzimuthalAngle() * 180) / Math.PI)} 50 50)`,
  )
}
export function setMode(m) {
  state.mode = m
  const top = m === 'top'
  document.body.classList.toggle('top', top)
  orbit.enabled = top
  upper.forEach((o) => {
    o.visible = !top
  })
  outside.visible = !top
  massing.forEach((o) => {
    o.visible = !top
  })
  shade()
  $('#modeBtn').textContent = top ? 'Walk inside' : 'View from above'
  if (top) {
    orbit.target.set(CENTER_X, 0, CENTER_Y)
    const k =
      SIZE *
      Math.max(
        1.06,
        innerWidth > 720 && innerHeight > 560
          ? (1.42 * innerHeight) / (innerWidth - 580)
          : 1.42 / camera.aspect,
      )
    camera.position.set(CENTER_X, 18.5 * k, CENTER_Y + 4 * k)
    camera.fov = 45
    orbit.update()
  } else camera.fov = innerWidth < innerHeight ? 78 : 64
  frame()
  state.here = null
  wake()
}
