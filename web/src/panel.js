// The list of rooms with their switches, and the buttons beside it.
import { nameOf, roomTags, setMode } from './above.js'
import { $, ROOMS, floorOf, floors, isOn, plan, redraw, state, switchLights } from './setup.js'
import { goTo, me, roomAt, roomHere } from './walk.js'

export const roomRows = {}

for (const room of ROOMS) {
  const row = document.createElement('li')

  const name = document.createElement('button')
  name.className = 'go'
  name.textContent = nameOf(room)
  name.onclick = () => {
    goTo(room)
    document.body.classList.remove('open')
  }

  const lightSwitch = document.createElement('button')
  lightSwitch.className = 'sw'
  lightSwitch.setAttribute('role', 'switch')
  lightSwitch.setAttribute('aria-label', `${room} lights`)
  lightSwitch.onclick = () => flipSwitch(room)

  row.append(name, lightSwitch)
  $('#rooms').append(row)
  roomRows[room] = { row, lightSwitch }
}

// ---------------------------------------------------------------- one list for each floor

for (const floor of floors.length > 1 ? floors : []) {
  const tab = document.createElement('button')
  tab.className = 'pill'
  tab.textContent = floor.name
  tab.onclick = () => {
    showFloor(floor)
    if (state.mode === 'top') setMode('top')
  }
  $('#floors').append(tab)
  floor.tab = tab
}

export function showFloor(floor) {
  state.shownFloor = floor
  for (const { tab } of floors) tab?.setAttribute('aria-pressed', tab === floor.tab)
  for (const room of ROOMS) roomRows[room].row.hidden = floorOf[room] !== floor
}
showFloor(floors[0])

export function flipSwitch(room, on = !isOn[room]) {
  isOn[room] = on
  showSwitches()
  redraw()
}

/** Bring the list, the room names, the lights in the switches and the button below up to date. */
export function showSwitches() {
  for (const room of ROOMS) {
    roomRows[room].lightSwitch.setAttribute('aria-checked', isOn[room])
    roomTags[room].classList.toggle('on', isOn[room])
    switchLights[room]?.color.set(isOn[room] ? 0xfff0d8 : 0xffa24a)
  }
  const button = $('#roomSwitch')
  const room = state.mode === 'walk' && roomHere()
  button.hidden = !room
  if (!room) return
  button.textContent = `${room}: ${isOn[room] ? 'turn off' : 'turn on'}`
  button.dataset.room = room
}

export function switchAll(on) {
  for (const room of ROOMS) flipSwitch(room, on)
}

const switchFloor = (on) => state.shownFloor.rooms.forEach((room) => flipSwitch(room, on))
$('#allOn').onclick = () => switchFloor(true)
$('#allOff').onclick = () => switchFloor(false)
$('#roomSwitch').onclick = (event) => flipSwitch(event.currentTarget.dataset.room)

$('#modeBtn').onclick = () => {
  if (state.mode === 'walk') setMode('top')
  else if (floorOf[roomAt(me.x, me.y)] === state.shownFloor) setMode('walk')
  else goTo(state.shownFloor === floors[0] ? plan.entry : state.shownFloor.rooms[0])
  showSwitches()
}

$('#menuBtn').onclick = () => {
  document.body.classList.remove('clock')
  const isOpen = document.body.classList.toggle('open')
  $('#menuBtn').setAttribute('aria-expanded', isOpen)
}
