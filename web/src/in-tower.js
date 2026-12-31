// A flat that you enter from the page of its building: that page shows it in a frame and tells it the floor.
// Opened by itself it is a flat like any other, on the fifth floor.
import { $, floorInTower, isVisit, plan, redraw, state, towerOfFlat } from './setup.js'
import { me } from './walk.js'

const building = window.parent
const tell = (what, more) => building.postMessage({ flat: what, ...more }, '*')

const TURN = 2.6 // seconds: you turn from the wall of the living room to the window
let arrival = null

/** You stand in the living room; the turn begins when the building's page has faded away. */
export function arriveIn(yaw) {
  document.body.classList.add('visit')
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
  arrival = { from: yaw + 1.05, to: yaw, done: 0, hasBegun: false }
  me.yaw = arrival.from
}

/** One frame of it. */
export function arrive(seconds) {
  if (!arrival?.hasBegun) return
  arrival.done = Math.min(1, arrival.done + seconds / TURN)
  const s = arrival.done
  me.yaw = arrival.from + (arrival.to - arrival.from) * s * s * s * (s * (s * 6 - 15) + 10)
  if (s === 1) arrival = null
  redraw()
}

if (isVisit) {
  for (const type of ['pointerdown', 'keydown', 'wheel']) addEventListener(type, () => arrival?.hasBegun && (arrival = null), { capture: true, passive: true })
  addEventListener('message', ({ source, data }) => {
    if (source !== building || data?.tower !== 'shown') return
    if (arrival) arrival.hasBegun = true
    $('#story b').textContent = towerOfFlat.name ? `${towerOfFlat.name}, floor ${floorInTower.number}` : `Floor ${floorInTower.number}`
    $('#story span').textContent = `${plan.title}, about ${Math.round(floorInTower.z[0])} m above the street`
    document.body.classList.add('greeting')
    setTimeout(() => document.body.classList.remove('greeting'), 4500)
    redraw()
  })
  $('#leave').onclick = () => tell('out')
  addEventListener('keydown', ({ key }) => {
    if (key === 'Escape' && state.mode === 'walk') tell('out')
  })
}
export const sayReady = () => isVisit && tell('ready')
