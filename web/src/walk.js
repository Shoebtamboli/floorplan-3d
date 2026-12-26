// Your body in the flat: where you stand, what stops you, where you land.
import { setMode } from './above.js'
import { moving } from './materials.js'
import { leafLine } from './movables.js'
import { BODY, ROOMS, START, plan, state, wake } from './setup.js'

export const me = { x: 0, y: 0, yaw: 0, pitch: 0 },
  keys = new Set(),
  stick = { x: 0, y: 0 }

export const inRoom = (x, y) =>
  ROOMS.find((n) => plan.rooms[n].some((r) => x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3]))
export function resolve(x, y) {
  // circle against rectangles
  for (let k = 0; k < 4; k++) {
    let hit = false
    for (const [a, b, c, d] of plan.col) {
      const px = Math.min(Math.max(x, a), c),
        py = Math.min(Math.max(y, b), d),
        dx = x - px,
        dy = y - py,
        q = dx * dx + dy * dy
      if (q >= BODY * BODY) continue
      hit = true
      if (q > 1e-9) {
        const l = Math.sqrt(q)
        x = px + (dx / l) * BODY
        y = py + (dy / l) * BODY
      } else {
        const e = [x - a, c - x, y - b, d - y],
          i = e.indexOf(Math.min(...e))
        if (i === 0) x = a - BODY
        else if (i === 1) x = c + BODY
        else if (i === 2) y = b - BODY
        else y = d + BODY
      }
    }
    for (const d of plan.doors) {
      const [a, b, c, e] = leafLine(moving[d.id]),
        ux = c - a,
        uy = e - b,
        u = Math.min(1, Math.max(0, ((x - a) * ux + (y - b) * uy) / (ux * ux + uy * uy))),
        dx = x - a - ux * u,
        dy = y - b - uy * u,
        l = Math.hypot(dx, dy),
        T = BODY + 0.02
      if (l < T && l > 1e-6) {
        x += (dx / l) * (T - l)
        y += (dy / l) * (T - l)
        hit = true
      }
    }
    if (!hit) break
  }
  return [x, y]
}
export const free = (x, y) => {
  const [a, b] = resolve(x, y)
  return Math.hypot(a - x, b - y) < 1e-4
}
export const still = matchMedia('(prefers-reduced-motion: reduce)')

export function step(dx, dy) {
  // small sub-steps: nothing tunnels through a wall; the front door stays the edge of the world
  const n = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 0.05))
  let moved = 0
  for (let i = 0; i < n; i++) {
    const [x, y] = resolve(me.x + dx / n, me.y + dy / n)
    if (!free(x, y)) break
    moved += Math.hypot(x - me.x, y - me.y)
    me.x = x
    me.y = y
  }
  state.gait += moved
  return moved
}
export function goTo(room) {
  const [x, y, lx, ly] = START[room]
  ;[me.x, me.y] = resolve(x, y)
  me.yaw = Math.atan2(-(lx - x), -(ly - y))
  me.pitch = -0.12
  state.goal = null
  setMode('walk')
  wake()
}
