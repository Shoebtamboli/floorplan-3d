// Doors, cupboards, the fridge and the televisions.
import * as THREE from 'three'
import { flatGroup, moving, screens } from './materials.js'
import { plan, state, wake } from './setup.js'

// Each is a group turning about its hinge (or sliding). t: 0 = as built, 1 = the other state.
const bearing = (v) => Math.atan2(-v[1], v[0]),
  norm = (a) => Math.atan2(Math.sin(a), Math.cos(a))
function movable(id, o) {
  const g = new THREE.Group()
  g.position.set(o.hinge[0], 0, o.hinge[1])
  flatGroup.add(g)
  return (moving[id] = { id, g, t: 0, to: 0, speed: 1.5, ...o })
}
for (const d of plan.doors)
  movable(d.id, { ...d, door: true, turn: norm(bearing(d.closed) - bearing(d.open)) }) // built open
plan.openers.forEach((o) =>
  movable(o.id, {
    ...o,
    turn:
      o.kind === 'hinge'
        ? norm(bearing(o.out) - bearing(o.along)) * (plan.types[o.room] === 'kitchen' ? 1.15 : 0.97)
        : 0,
  }),
) // built closed
export const openness = (m) => (m.door ? 1 - m.t : m.t)
export function pose(m) {
  if (m.kind === 'slide')
    m.g.position.set(
      m.hinge[0] + m.along[0] * m.w * 0.95 * m.t,
      0,
      m.hinge[1] + m.along[1] * m.w * 0.95 * m.t,
    )
  else m.g.rotation.y = m.turn * m.t * (2 - m.t)
}
export function leafLine(m, t = m.t) {
  const a = bearing(m.open) + m.turn * t * (2 - t)
  return [m.hinge[0], m.hinge[1], m.hinge[0] + Math.cos(a) * m.w, m.hinge[1] - Math.sin(a) * m.w]
}
export function use(id, open = openness(moving[id]) < 0.5) {
  const m = moving[id]
  m.to = m.door ? (open ? 0 : 1) : open ? 1 : 0
  if (m.kind === 'slide' && open) {
    const n = +id.match(/\d+$/)[0],
      mate = moving[id.replace(/\d+$/, n % 2 ? n + 1 : n - 1)]
    if (mate) mate.to = 0
  }
  wake()
}
export function tellyOn(room, v = !screens[room].visible) {
  screens[room].visible = v
  wake()
}
export function picture() {
  // what the televisions show: a quiet painted coast
  const c = document.createElement('canvas')
  c.width = 512
  c.height = 288
  const x = c.getContext('2d'),
    g = x.createLinearGradient(0, 0, 0, 180)
  g.addColorStop(0, '#24507e')
  g.addColorStop(0.7, '#e9a56b')
  g.addColorStop(1, '#f6d9a4')
  x.fillStyle = g
  x.fillRect(0, 0, 512, 288)
  x.fillStyle = '#fff0c9'
  x.beginPath()
  x.arc(330, 150, 20, 0, 7)
  x.fill()
  const w = x.createLinearGradient(0, 178, 0, 288)
  w.addColorStop(0, '#c98a5e')
  w.addColorStop(1, '#173a55')
  x.fillStyle = w
  x.fillRect(0, 178, 512, 110)
  x.fillStyle = 'rgba(255,236,190,.55)'
  for (let i = 0; i < 26; i++) x.fillRect(330 - 4 - i * 1.4 + ((i * 37) % 23), 182 + i * 4, 16 + i * 2, 1.6)
  x.fillStyle = '#1c2c3b'
  x.beginPath()
  x.moveTo(0, 180)
  x.lineTo(60, 128)
  x.lineTo(120, 160)
  x.lineTo(170, 140)
  x.lineTo(235, 180)
  x.fill()
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  return t
}
