// Date and time, the direction the flat faces, and how your eyes adjust to the light.
import * as THREE from 'three'
import { day, setDay } from './daylight.js'
import { gate, moving, outside } from './materials.js'
import { flip } from './panel.js'
import { $, ROOMS, level, packed, plan, shade, state, sun, wake } from './setup.js'
import { PLACE, riseSet } from './sun.mjs'

for (const d of plan.doors)
  if (d.rooms[0] && d.rooms[1])
    gate[d.rooms.join('|')] = gate[[...d.rooms].reverse().join('|')] = moving[d.id]
const FACES = ['North', 'North-east', 'East', 'South-east', 'South', 'South-west', 'West', 'North-west'],
  keep = {
    get: (k) => {
      try {
        return localStorage.getItem('flat.' + k)
      } catch {
        return null
      }
    },
    set: (k, v) => {
      try {
        localStorage.setItem('flat.' + k, v)
      } catch {}
    },
  }
export const when = { y: 2026, m: 1, d: 1, h: 18 }

const clockTime = (h) => {
  const t = Math.round((((h % 24) + 24) % 24) * 60) % 1440
  return `${String((t / 60) | 0).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`
}
state.face = +(keep.get('faces.' + plan.title) ?? (plan.faces.bearing ?? 180) + plan.faces.off)

export function placeNow() {
  const p = Object.fromEntries(
    new Intl.DateTimeFormat('en-GB', {
      timeZone: plan.place?.zone || 'Asia/Kolkata',
      year: 'numeric',
      month: 'numeric',
      day: 'numeric',
      hour: 'numeric',
      minute: 'numeric',
      hourCycle: 'h23',
    })
      .formatToParts(new Date())
      .map((q) => [q.type, +q.value]),
  )
  return { y: p.year, m: p.month, d: p.day, h: p.hour + p.minute / 60 }
}
export function setTime(o = {}, full = true) {
  Object.assign(when, o)
  const s = setDay(outside, sun, when, state.face),
    [up, down] = riseSet(when.y, when.m, when.d),
    dark = s.el < -1
  if ($('#auto').checked && state.wasDark !== null && dark !== state.wasDark)
    ROOMS.forEach((r) => flip(r, dark))
  state.wasDark = dark
  if (full) shade()
  else wake()
  $('#time').value = Math.round(when.h * 60)
  $('#time').setAttribute('aria-valuetext', clockTime(when.h))
  $('#now').textContent = clockTime(when.h)
  $('#chip').textContent = clockTime(when.h)
  $('#date').value = `${when.y}-${String(when.m).padStart(2, '0')}-${String(when.d).padStart(2, '0')}`
  $('#rise').textContent = `Sunrise ${clockTime(up)}`
  $('#set').textContent = `Sunset ${clockTime(down)}`
  const into = s.el > 0 && plan.glass.some((g) => g[5] * day.dir.x + g[6] * day.dir.z > 0.035)
  $('#sunny').textContent =
    s.el <= 0
      ? 'The sun is below the horizon.'
      : `Sun in the ${FACES[Math.round(s.az / 45) % 8].toLowerCase()}, ${Math.round(s.el)}° high. ${into ? 'It reaches your windows.' : 'It is behind the building.'}`
}
// Like your own eyes: indoors by day the picture opens up, on the balcony it closes down. After dark it stays put.
export function eyes() {
  if (state.mode === 'top' || !state.here) return day.exposure
  const A = packed.avg[state.here],
    u = day.uDay.value,
    b = day.bounce[state.here].value
  let l = A.day[1] * u.y + b.y * 0.7 + A.own[1] * level[state.here].value * 0.8
  plan.nb[state.here].forEach((n, i) => {
    l += (A.nb[i] || 0) * level[n].value * 0.6
  })
  const w = day.uNight.value
  return (
    THREE.MathUtils.clamp(0.64 / (l + 0.06), 0.5, plan.types[state.here] === 'utility' ? 1.5 : 3.8) *
      (1 - w) +
    1.46 * w
  )
}
export function clock(dt) {
  if (!state.playing) return
  when.h += dt * 0.75
  if (when.h >= 24) when.h -= 24
  state.sinceShadows += dt
  const f = state.sinceShadows > 0.05
  if (f) state.sinceShadows = 0
  setTime({}, f)
}
FACES.forEach((n, i) => $('#face').add(new Option(n, i * 45)))
$('#face').value = (state.face - plan.faces.off + 720) % 360
document.title = `${plan.title} walkthrough`
$('#nowBtn').textContent = `Now in ${PLACE.name}`
$('#facing').textContent = `${plan.faces.room || 'Lower side of the plan'} faces`
$('#compassNote').hidden = plan.faces.bearing != null
$('#time').oninput = (e) => {
  state.playing = false
  $('#play').textContent = 'Play the day'
  setTime({ h: +e.target.value / 60 })
}
$('#date').onchange = (e) => {
  const [y, m, d] = e.target.value.split('-').map(Number)
  if (y) setTime({ y, m, d })
  else setTime()
}
$('#face').onchange = (e) => {
  state.face = +e.target.value + plan.faces.off
  keep.set('faces.' + plan.title, state.face)
  setTime()
}
$('#nowBtn').onclick = () => {
  state.playing = false
  $('#play').textContent = 'Play the day'
  setTime(placeNow())
}
$('#play').onclick = () => {
  state.playing = !state.playing
  $('#play').textContent = state.playing ? 'Stop' : 'Play the day'
  wake()
}
$('#chip').onclick = () => {
  const o = document.body.classList.toggle('clock')
  $('#chip').setAttribute('aria-expanded', o)
  document.body.classList.remove('open')
}
