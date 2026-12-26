// Which rooms can you walk to from the front door? Needs only scene.json, no page.
//
//   FLAT=<project folder> node reach.mjs
//
// Fills the floor with small cells, starting at the landing spot of the entry.
import fs from 'fs'

const scene = JSON.parse(fs.readFileSync(`${process.env.FLAT}/scene.json`))
const BODY_RADIUS = 0.17 // as in src/setup.js
const CELL = 0.03 // metres
const FARTHEST = 30

const isTooClose = ([left, top, right, bottom], x, y) => {
  const dx = x - Math.min(Math.max(x, left), right)
  const dy = y - Math.min(Math.max(y, top), bottom)
  return dx * dx + dy * dy < BODY_RADIUS * BODY_RADIUS - 1e-9
}
const blocksAt = (x, y) => scene.col.filter((block) => isTooClose(block, x, y))
const isFree = (x, y) => !scene.col.some((block) => isTooClose(block, x, y))

const roomNames = Object.keys(scene.rooms)
const isInside = ([left, top, right, bottom], x, y) => x >= left && x <= right && y >= top && y <= bottom
const roomAt = (x, y) => roomNames.find((name) => scene.rooms[name].some((part) => isInside(part, x, y)))

function checkLandingSpots() {
  for (const [name, [x, y]] of Object.entries(scene.start)) {
    if (isFree(x, y) && roomAt(x, y) === name) continue
    console.log('START blocked', name, roomAt(x, y), blocksAt(x, y))
  }
}

/** Every cell the body can get to, as [column, row]. */
function reachableCells() {
  const [startX, startY] = scene.start[scene.entry]
  const start = [Math.round(startX / CELL), Math.round(startY / CELL)]
  const reached = new Map([[start.join(), start]])
  const toVisit = [start]
  while (toVisit.length) {
    const [column, row] = toVisit.pop()
    const around = [
      [column + 1, row],
      [column - 1, row],
      [column, row + 1],
      [column, row - 1],
    ]
    for (const cell of around) {
      const [x, y] = [cell[0] * CELL, cell[1] * CELL]
      const isFar = Math.abs(x) > FARTHEST || Math.abs(y) > FARTHEST
      if (isFar || reached.has(cell.join()) || !isFree(x, y)) continue
      reached.set(cell.join(), cell)
      toVisit.push(cell)
    }
  }
  return [...reached.values()]
}

checkLandingSpots()

const area = Object.fromEntries(roomNames.map((name) => [name, 0]))
const [left, top, right, bottom] = scene.box
const withMargin = [left - 0.1, top - 0.1, right + 0.1, bottom + 0.1]
let outside = 0
for (const [column, row] of reachableCells()) {
  const [x, y] = [column * CELL, row * CELL]
  const room = roomAt(x, y)
  if (room) area[room] += CELL * CELL
  if (!isInside(withMargin, x, y)) outside++
}

for (const name of roomNames)
  console.log(area[name] ? 'reach' : 'BLOCKED', name, area[name].toFixed(1), 'm2 walkable')
console.log('cells outside the flat:', outside)
