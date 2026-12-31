// Date and time, the direction the flat faces, and how your eyes adjust to the light.
import * as THREE from 'three'
import { day, setDay } from './daylight.js'
import { lightHouse } from './house/house.js'
import { averageLight } from './light.js'
import { switchAll } from './panel.js'
import { $, level, packed, plan, redraw, redrawShadows, state } from './setup.js'
import { PLACE, riseSet } from './sun.mjs'
import { lightTower } from './tower/model.js'
import { me } from './walk.js'

const DIRECTIONS = ['North', 'North-east', 'East', 'South-east', 'South', 'South-west', 'West', 'North-west']

const twoDigits = (number) => String(number).padStart(2, '0')

function clockTime(hour) {
  const minutes = (Math.round(hour * 60) + 1440) % 1440
  return `${twoDigits(Math.floor(minutes / 60))}:${twoDigits(minutes % 60)}`
}

// ---------------------------------------------------------------- the direction, remembered in this browser

const FACING_KEY = `flat.faces.${plan.title}`

// Some browsers refuse storage to a page opened from a file; then it is simply not remembered.
function rememberedFacing() {
  try {
    return localStorage.getItem(FACING_KEY)
  } catch {
    return null
  }
}
function rememberFacing() {
  try {
    localStorage.setItem(FACING_KEY, state.facing)
  } catch {}
}

// plan.faces.off: how far the lower edge of the plan is turned from the side the choice is about
state.facing = Number(rememberedFacing() ?? (plan.faces.bearing ?? 180) + plan.faces.off)

// ---------------------------------------------------------------- the time

export const moment = { year: 2026, month: 1, day: 1, hour: 18 }

export function momentNow() {
  const format = new Intl.DateTimeFormat('en-GB', {
    timeZone: plan.place?.zone || 'Asia/Kolkata',
    year: 'numeric',
    month: 'numeric',
    day: 'numeric',
    hour: 'numeric',
    minute: 'numeric',
    hourCycle: 'h23',
  })
  const parts = Object.fromEntries(format.formatToParts(new Date()).map(({ type, value }) => [type, +value]))
  const { year, month, day, hour, minute } = parts
  return { year, month, day, hour: hour + minute / 60 }
}

/** Change any of year, month, day and hour. */
export function setTime(change = {}, moveShadows = true) {
  Object.assign(moment, change)
  setDay(moment, state.facing)
  lightHouse()
  if (packed.around) lightTower()

  const isDark = day.height < -1
  const justChanged = state.wasDark !== null && isDark !== state.wasDark
  if ($('#auto').checked && justChanged) switchAll(isDark)
  state.wasDark = isDark

  if (moveShadows) redrawShadows()
  else redraw()
  showTime()
}

function showTime() {
  const { year, month, day: date, hour } = moment
  const time = clockTime(hour)
  const [sunrise, sunset] = riseSet(year, month, date)
  $('#time').value = Math.round(hour * 60)
  $('#time').setAttribute('aria-valuetext', time)
  $('#now').textContent = time
  $('#chip').textContent = time
  $('#date').value = `${year}-${twoDigits(month)}-${twoDigits(date)}`
  $('#rise').textContent = `Sunrise ${clockTime(sunrise)}`
  $('#set').textContent = `Sunset ${clockTime(sunset)}`
  $('#sunny').textContent = describeSun()
}

function describeSun() {
  if (day.height <= 0) return 'The sun is below the horizon.'
  const { x, z } = day.sunDirection.value
  const reachesWindows = plan.glass.some(([, , , , , outX, outY]) => outX * x + outY * z > 0.035)
  const direction = DIRECTIONS[Math.round(day.bearing / 45) % 8].toLowerCase()
  const where = reachesWindows ? 'It reaches your windows.' : 'It is behind the building.'
  return `Sun in the ${direction}, ${Math.round(day.height)}° high. ${where}`
}

/** One frame of "Play the day": a day takes 32 seconds. */
export function playDay(seconds) {
  if (!state.playing) return
  state.sinceShadows += seconds
  const moveShadows = state.sinceShadows > 0.05 // drawing them is the expensive part
  if (moveShadows) state.sinceShadows = 0
  setTime({ hour: (moment.hour + seconds * 0.75) % 24 }, moveShadows)
}

// ---------------------------------------------------------------- your eyes

/** On the ground between the columns, where the light is dim. */
function isUnderHouse() {
  const [left, top, right, bottom] = packed.house?.ground.floor.rect ?? [0, 0, 0, 0]
  return me.x > left && me.x < right && me.y > top && me.y < bottom
}

/** Indoors by day the picture opens up, on the balcony it closes down. After dark it stays put. */
export function wantedExposure() {
  const { room } = state
  if (state.mode === 'top') return day.exposure
  if (!room) return day.exposure * (isUnderHouse() ? 1.7 : 1)

  const average = averageLight[room]
  let light =
    average.day[1] * (plan.types[room] === 'terrace' ? day.skyLightOutside : day.skyLight).value.y +
    day.sunBounce[room].value.y * 0.7 +
    average.own[1] * level[room].value * 0.8
  plan.nb[room].forEach((neighbour, i) => {
    light += (average.nb[i] || 0) * level[neighbour].value * 0.6
  })

  const widest = plan.types[room] === 'utility' ? 1.5 : 3.8
  const byDay = THREE.MathUtils.clamp(0.64 / (light + 0.06), 0.5, widest)
  return THREE.MathUtils.lerp(byDay, 1.46, day.night.value)
}

// ---------------------------------------------------------------- the clock box

function setPlaying(playing) {
  state.playing = playing
  $('#play').textContent = playing ? 'Stop' : 'Play the day'
  redraw()
}

document.title = `${plan.title} walkthrough`
$('#nowBtn').textContent = `Now in ${PLACE.name}`
$('#facing').textContent = `${plan.faces.room || 'Lower side of the plan'} faces`
$('#compassNote').hidden = plan.faces.bearing != null
DIRECTIONS.forEach((name, i) => $('#face').add(new Option(name, i * 45)))
if (plan.faces.bearing % 45) $('#face').add(new Option(`As on the plan (${plan.faces.bearing}°)`, plan.faces.bearing), 0)
$('#face').value = (state.facing - plan.faces.off + 720) % 360

$('#play').onclick = () => setPlaying(!state.playing)
$('#time').oninput = (event) => {
  setPlaying(false)
  setTime({ hour: event.target.value / 60 })
}
$('#nowBtn').onclick = () => {
  setPlaying(false)
  setTime(momentNow())
}
$('#date').onchange = (event) => {
  const [year, month, date] = event.target.value.split('-').map(Number)
  setTime(year ? { year, month, day: date } : {})
}
$('#face').onchange = (event) => {
  state.facing = Number(event.target.value) + plan.faces.off
  rememberFacing()
  setTime()
}
$('#chip').onclick = () => {
  document.body.classList.remove('open')
  const isOpen = document.body.classList.toggle('clock')
  $('#chip').setAttribute('aria-expanded', isOpen)
}
