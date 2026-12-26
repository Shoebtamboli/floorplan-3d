// The list of rooms and switches.
import { setMode, tags } from './above.js'
import { leds } from './materials.js'
import { $, ROOMS, on, plan, state, wake } from './setup.js'
import { goTo, inRoom, me } from './walk.js'

export const rows = {}
export function flip(room, v = !on[room]) {
  on[room] = v
  paint()
  wake()
}
export function paint() {
  for (const r of ROOMS) {
    rows[r].sw.setAttribute('aria-checked', on[r])
    tags[r].classList.toggle('on', on[r])
    leds[r]?.color.set(on[r] ? 0xfff0d8 : 0xffa24a)
  }
  const b = $('#roomSwitch'),
    r = state.mode === 'walk' && inRoom(me.x, me.y)
  b.hidden = !r
  if (r) {
    b.textContent = `${r}: ${on[r] ? 'turn off' : 'turn on'}`
    b.dataset.room = r
  }
}
for (const r of ROOMS) {
  const li = document.createElement('li'),
    go = document.createElement('button'),
    sw = document.createElement('button')
  go.className = 'go'
  go.textContent = r
  go.onclick = () => {
    goTo(r)
    document.body.classList.remove('open')
  }
  sw.className = 'sw'
  sw.setAttribute('role', 'switch')
  sw.setAttribute('aria-label', `${r} lights`)
  sw.onclick = () => flip(r)
  li.append(go, sw)
  $('#rooms').append(li)
  rows[r] = { li, sw }
}
$('#allOn').onclick = () => ROOMS.forEach((r) => flip(r, true))
$('#allOff').onclick = () => ROOMS.forEach((r) => flip(r, false))
$('#modeBtn').onclick = () => {
  if (state.mode === 'top') {
    const r = inRoom(me.x, me.y)
    r ? setMode('walk') : goTo(plan.entry)
  } else setMode('top')
  paint()
}
$('#roomSwitch').onclick = (e) => flip(e.currentTarget.dataset.room)
$('#menuBtn').onclick = () => {
  document.body.classList.remove('clock')
  const o = document.body.classList.toggle('open')
  $('#menuBtn').setAttribute('aria-expanded', o)
}
