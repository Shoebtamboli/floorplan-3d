// Mouse, touch, keyboard and joystick.
import * as THREE from 'three'
import { frame } from './above.js'
import { pick, under, upper } from './materials.js'
import { use } from './movables.js'
import { flip } from './panel.js'
import { $, camera, plan, renderer, state, wake } from './setup.js'
import { goTo, inRoom, keys, me, stick } from './walk.js'

const canvas = renderer.domElement,
  ray = new THREE.Raycaster()
let drag = null
const cast = (e) => {
  const b = canvas.getBoundingClientRect()
  ray.setFromCamera(
    new THREE.Vector2(((e.clientX - b.left) / b.width) * 2 - 1, 1 - ((e.clientY - b.top) / b.height) * 2),
    camera,
  )
  return ray.intersectObjects(
    pick.filter((o) => state.mode === 'walk' || !upper.includes(o)),
    false,
  )[0]
}
const lampOf = (h) =>
  h && (h.object.userData.kind === 'switch' || /^glow/.test(h.object.userData.name || '')) && h.distance < 6
    ? h.object.userData.room
    : null
const acts = (h) => h && h.distance < 5 && h.object.userData.act
canvas.addEventListener('pointerdown', (e) => {
  if (!drag) {
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, far: 0, t: performance.now() }
    canvas.setPointerCapture(e.pointerId)
  }
})
canvas.addEventListener('pointermove', (e) => {
  if (!drag || e.pointerId !== drag.id) {
    if (e.pointerType === 'mouse' && state.mode === 'walk' && !drag) {
      const h = cast(e)
      canvas.style.cursor = lampOf(h) || acts(h) ? 'pointer' : 'grab'
    }
    return
  }
  const dx = e.clientX - drag.x,
    dy = e.clientY - drag.y
  drag.x = e.clientX
  drag.y = e.clientY
  drag.far += Math.abs(dx) + Math.abs(dy)
  if (state.mode === 'walk' && drag.far > 4) {
    const k = 0.0042 * (e.pointerType === 'touch' ? 1.35 : 1)
    me.yaw += dx * k
    me.pitch = Math.max(-1.25, Math.min(1.25, me.pitch + dy * k))
    canvas.style.cursor = 'grabbing'
    wake()
  }
})
const up = (e) => {
  if (!drag || e.pointerId !== drag.id) return
  const d = drag
  drag = null
  canvas.style.cursor = 'grab'
  if (e.type !== 'pointerup' || d.far > 6 || performance.now() - d.t > 500) return
  const h = cast(e)
  if (!h) return
  if (state.mode === 'top') {
    const r = inRoom(h.point.x, h.point.z)
    if (r) goTo(r)
    return
  }
  const r = lampOf(h)
  if (r) return flip(r)
  const act = acts(h)
  if (act) return act()
  if (h.point.y < 0.12) {
    state.goal = { x: h.point.x, y: h.point.z, still: 0 }
    hint()
    wake()
  }
}
canvas.addEventListener('pointerup', up)
canvas.addEventListener('pointercancel', up)
const nearDoor = () => {
  const d = plan.doors
    .map((q) => [Math.hypot(q.hinge[0] - me.x, q.hinge[1] - me.y), q.id])
    .sort((a, b) => a[0] - b[0])[0]
  return d[0] < 1.6 ? () => use(d[1]) : null
}
const MOVE = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']
addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey || /INPUT|SELECT/.test(e.target.tagName)) return
  if (MOVE.includes(e.code) && state.mode === 'walk') {
    keys.add(e.code)
    state.goal = null
    e.preventDefault()
    hint()
    wake()
  }
  if (e.code === 'KeyE' && !e.repeat && state.mode === 'walk') {
    ray.setFromCamera(new THREE.Vector2(0, 0), camera)
    const f = acts(ray.intersectObjects(pick, false)[0]) || nearDoor()
    f && f()
  }
  if (e.code === 'KeyL' && !e.repeat) {
    const r = inRoom(me.x, me.y)
    if (r && state.mode === 'walk') flip(r)
  }
})
addEventListener('keyup', (e) => keys.delete(e.code))
addEventListener('blur', () => keys.clear())
const hint = () => $('#hint').classList.add('gone')
const pad = $('#stick'),
  nub = pad.firstElementChild
let pid = null
const padMove = (e) => {
  if (e.pointerId !== pid) return
  const b = pad.getBoundingClientRect()
  let x = (e.clientX - b.left - b.width / 2) / 44,
    y = (e.clientY - b.top - b.height / 2) / 44
  const l = Math.hypot(x, y)
  if (l > 1) {
    x /= l
    y /= l
  }
  stick.x = x
  stick.y = y
  nub.style.transform = `translate(${x * 36}px,${y * 36}px)`
  state.goal = null
  hint()
  wake()
}
pad.addEventListener('pointerdown', (e) => {
  pid = e.pointerId
  pad.setPointerCapture(pid)
  padMove(e)
})
pad.addEventListener('pointermove', padMove)
for (const t of ['pointerup', 'pointercancel'])
  pad.addEventListener(t, () => {
    pid = null
    stick.x = stick.y = 0
    nub.style.transform = ''
  })
export function size() {
  const w = innerWidth,
    h = innerHeight
  renderer.setSize(w, h, false)
  {
    const k = renderer.getPixelRatio() / 3
    under.getRenderTarget().setSize(Math.round(w * k), Math.round(h * k))
  }
  camera.aspect = w / h
  if (state.mode === 'walk') camera.fov = w < h ? 78 : 64
  frame()
  wake()
}
addEventListener('resize', size)
