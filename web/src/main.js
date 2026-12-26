// Everything that happens in one frame. Draws only while something changes.
import * as THREE from 'three'
import { compass, orbit, pin, setMode, tags } from './above.js'
import { clock, eyes, placeNow, setTime, when } from './clock.js'
import { day } from './daylight.js'
import { size } from './input.js'
import { gate, glows, links, mirrors, moving, reflectFloor, screens, under } from './materials.js'
import { load } from './model.js'
import { leafLine, openness, pose, tellyOn, use } from './movables.js'
import { flip, paint, rows } from './panel.js'
import {
  $,
  BODY,
  EYE,
  ROOMS,
  SPEED,
  camera,
  level,
  on,
  plan,
  renderer,
  scene,
  shade,
  state,
  sun,
  wake,
} from './setup.js'
import { free, goTo, inRoom, keys, me, resolve, step, stick, still } from './walk.js'

export const screenPoint = new THREE.Vector3()
function tick(dt) {
  if (state.mode === 'walk') {
    const k = (c) => (keys.has(c) ? 1 : 0),
      turn = k('ArrowLeft') - k('ArrowRight')
    if (turn) {
      me.yaw += turn * 1.7 * dt
      wake()
    }
    let f = k('KeyW') + k('ArrowUp') - k('KeyS') - k('ArrowDown') - stick.y,
      s = k('KeyD') - k('KeyA') + stick.x
    const l = Math.hypot(f, s)
    if (l > 0.05) {
      const q = (SPEED * dt) / Math.max(1, l),
        sn = Math.sin(me.yaw),
        cs = Math.cos(me.yaw)
      step((-sn * f + cs * s) * q, (-cs * f - sn * s) * q)
      wake()
    } else if (state.goal) {
      const dx = state.goal.x - me.x,
        dy = state.goal.y - me.y,
        r = Math.hypot(dx, dy),
        q = Math.min(r, SPEED * dt),
        m = r > 0.02 ? step((dx / r) * q, (dy / r) * q) : 0
      state.goal.still = m < q * 0.25 ? state.goal.still + dt : 0
      if (r < 0.05 || state.goal.still > 0.35) state.goal = null
      wake()
    }
    const going = state.gait > state.gaitSeen && !still.matches ? 1 : 0
    state.gaitSeen = state.gait
    if (state.sway !== going) {
      state.sway += Math.sign(going - state.sway) * Math.min(Math.abs(going - state.sway), dt * 5)
      wake()
    }
    camera.position.set(me.x, EYE + Math.sin((state.gait * Math.PI * 2) / 0.68) * 0.009 * state.sway, me.y)
    camera.rotation.set(me.pitch, me.yaw, 0)
    const r = inRoom(me.x, me.y)
    if (r !== state.here && (r || state.here === null)) {
      state.here = r
      for (const n of ROOMS) rows[n].li.classList.toggle('here', n === r)
      paint()
    }
  }
  for (const r of ROOMS) {
    const t = on[r] ? 1 : 0,
      l = level[r]
    if (l.value !== t) {
      l.value += Math.sign(t - l.value) * Math.min(Math.abs(t - l.value), dt / 0.22)
      wake()
    }
  }
  for (const m of Object.values(moving))
    if (m.t !== m.to) {
      const n = m.t + Math.sign(m.to - m.t) * Math.min(Math.abs(m.to - m.t), dt * m.speed)
      if (m.door && state.mode === 'walk') {
        const [a, b, c, e] = leafLine(m, n),
          ux = c - a,
          uy = e - b,
          u = Math.min(1, Math.max(0, ((me.x - a) * ux + (me.y - b) * uy) / (ux * ux + uy * uy)))
        if (Math.hypot(me.x - a - ux * u, me.y - b - uy * u) < BODY + 0.02) {
          wake()
          continue
        }
      } // it waits for you
      m.t = n
      pose(m)
      shade()
    }
  clock(dt)
  const want = eyes()
  if (Math.abs(state.exposure - want) > 0.004) {
    state.exposure += (want - state.exposure) * Math.min(1, dt * 3.2)
    wake()
  }
  if (state.framesToDraw > 0) {
    state.framesToDraw--
    renderer.toneMappingExposure = state.exposure
    for (const k in links) {
      const l = links[k],
        d = gate[l.a + '|' + l.b]
      l.u.value = level[l.b].value * (d ? openness(d) : 1)
    }
    for (const [m, r, g] of glows) m.emissiveIntensity = g * level[r].value
    for (const [m, r] of mirrors)
      m.visible = state.mode === 'walk' && (state.here === r || plan.nb[r].includes(state.here))
    reflectFloor()
    renderer.render(scene, camera)
    if (state.mode === 'top') {
      for (const r of ROOMS) {
        const q = plan.rooms[r][0]
        pin(tags[r], (q[0] + q[2]) / 2, 1.6, (q[1] + q[3]) / 2)
      }
      compass()
    }
  }
}
let last = 0
load()
  .then(async () => {
    size()
    {
      const n = placeNow()
      setTime({ ...n, h: 16.5 })
    }
    goTo(plan.entry)
    state.here = plan.entry
    state.exposure = eyes()
    use('Entrance', false)
    moving.Entrance.t = 1
    pose(moving.Entrance)
    paint()
    // prepare every shader side by side, for the screen and for the floor's reflection, before the first picture
    camera.updateMatrixWorld()
    const all = renderer.compileAsync(scene, camera)
    renderer.setRenderTarget(under.getRenderTarget())
    const low = renderer.compileAsync(scene, camera)
    renderer.setRenderTarget(null)
    await all
    await low
    tick(0)
    document.body.classList.add('ready')
    renderer.setAnimationLoop((t) => {
      tick(Math.min(0.05, (t - last) / 1000 || 0))
      last = t
    })
    window.flat = {
      under,
      orbit,
      use,
      moving,
      openness,
      tellyOn,
      screens,
      setTime,
      when,
      day,
      sun,
      get face() {
        return state.face
      },
      set face(v) {
        state.face = v
        setTime()
      },
      links,
      me,
      on,
      level,
      goTo,
      flip,
      setMode,
      step,
      free,
      resolve,
      inRoom,
      tick,
      renderer,
      camera,
      get goal() {
        return state.goal
      },
      get mode() {
        return state.mode
      },
    }
  })
  .catch((e) => {
    console.error(e)
    $('#load').textContent = 'The flat could not be loaded. Try a recent version of Chrome, Safari or Edge.'
  })
