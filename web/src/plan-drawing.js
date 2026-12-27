// The floor plan as a drawing, made from the model itself: what is wall at a height is cut out of the shapes.
import { nameOf } from './above.js'
import { plan } from './setup.js'

const INK = '#23262d'
const WALLS = ['paint', 'ext', 'btile']
export const isWall = ({ kind, name }) => kind === 'ext' || (kind === 'room' && WALLS.includes(name))

export const area = ([left, top, right, bottom], margin) => ({
  left: left - margin,
  top: top - margin,
  width: right - left + 2 * margin,
  depth: bottom - top + 2 * margin,
})

/** Where the walls are cut at a height: [x, y, x, y] lines on the plan. */
function cutLines(walls, height) {
  const lines = []
  for (const { geometry } of walls) {
    const { index, attributes } = geometry
    const { position } = attributes
    const count = index ? index.count : position.count
    for (let i = 0; i < count; i += 3) {
      const corners = [0, 1, 2].map((k) => (index ? index.getX(i + k) : i + k))
      const line = []
      for (let k = 0; k < 3; k++) {
        const [a, b] = [corners[k], corners[(k + 1) % 3]]
        const [from, to] = [position.getY(a) - height, position.getY(b) - height]
        if (from > 0 === to > 0) continue
        const share = from / (from - to)
        line.push(position.getX(a) + (position.getX(b) - position.getX(a)) * share)
        line.push(position.getZ(a) + (position.getZ(b) - position.getZ(a)) * share)
      }
      if (line.length === 4) lines.push(line)
    }
  }
  return lines
}

/** A canvas over an area of the plan, filled wherever there is solid wall at that height. */
export function wallsAt(walls, height, { left, top, width, depth }, scale, colour = INK) {
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(width * scale)
  canvas.height = Math.round(depth * scale)
  const pen = canvas.getContext('2d')
  pen.fillStyle = colour
  const lines = cutLines(walls, height)
  for (let row = 0; row < canvas.height; row++) {
    const y = top + (row + 0.4137) / scale
    const crossings = []
    for (const [x0, y0, x1, y1] of lines) if (y0 > y !== y1 > y) crossings.push(x0 + ((x1 - x0) * (y - y0)) / (y1 - y0))
    crossings.sort((a, b) => a - b)
    for (let i = 0; i + 1 < crossings.length; i += 2)
      pen.fillRect((crossings[i] - left) * scale, row, (crossings[i + 1] - crossings[i]) * scale, 1)
  }
  return canvas
}

/** The whole sheet: rooms, walls, windows, doors, the outlines of the furniture, names and sizes. */
export function drawPlan({ walls, floor, outlines, sheet, scale }) {
  const at = (x, y) => [(x - sheet.left) * scale, (y - sheet.top) * scale]
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(sheet.width * scale)
  canvas.height = Math.round(sheet.depth * scale)
  const pen = canvas.getContext('2d')
  pen.fillStyle = '#f3ede2'
  pen.fillRect(0, 0, canvas.width, canvas.height)
  pen.fillStyle = '#fffdf8'
  for (const room of floor.rooms)
    for (const [x0, y0, x1, y1] of plan.rooms[room]) pen.fillRect(...at(x0, y0), (x1 - x0) * scale, (y1 - y0) * scale)

  pen.strokeStyle = '#b9b2a4'
  pen.lineWidth = 0.016 * scale
  for (const [x0, y0, x1, y1] of outlines) {
    pen.beginPath()
    pen.roundRect(...at(x0, y0), (x1 - x0) * scale, (y1 - y0) * scale, Math.min(0.05, (x1 - x0) / 3, (y1 - y0) / 3) * scale)
    pen.stroke()
  }

  // a railing
  pen.strokeStyle = '#8b93a3'
  pen.lineWidth = 0.04 * scale
  for (const room of floor.rooms)
    if (['balcony', 'utility', 'terrace'].includes(plan.types[room]))
      for (const [x0, y0, x1, y1] of plan.rooms[room]) pen.strokeRect(...at(x0, y0), (x1 - x0) * scale, (y1 - y0) * scale)

  // over a door or window there is wall, beside it as well
  pen.drawImage(wallsAt(walls, floor.level + 2.6, sheet, scale, '#d5d3cf'), 0, 0)
  pen.drawImage(wallsAt(walls, floor.level + 0.2, sheet, scale, '#8b93a3'), 0, 0)
  pen.drawImage(wallsAt(walls, floor.level + 1.3, sheet, scale), 0, 0)

  pen.strokeStyle = '#b4602c'
  pen.lineWidth = 0.03 * scale
  for (const { hinge, open, closed, w, z = 0 } of plan.doors) {
    if (Math.abs(z - floor.level) > 0.5) continue
    const [x, y] = at(...hinge)
    const [from, to] = [Math.atan2(open[1], open[0]), Math.atan2(closed[1], closed[0])]
    pen.beginPath()
    pen.moveTo(x, y)
    pen.arc(x, y, w * scale, from, to, Math.sin(to - from) < 0)
    pen.stroke()
  }

  pen.textAlign = 'center'
  pen.lineJoin = 'round'
  const write = (text, x, y, size, colour) => {
    pen.font = `600 ${size * scale}px system-ui, sans-serif`
    pen.strokeStyle = '#fffdf8'
    pen.lineWidth = 0.09 * scale
    pen.strokeText(text, x, y)
    pen.fillStyle = colour
    pen.fillText(text, x, y)
  }
  for (const room of floor.rooms) {
    const [x0, y0, x1, y1] = plan.rooms[room][0]
    const [x, y] = at((x0 + x1) / 2, (y0 + y1) / 2)
    const name = nameOf(room)
    const size = Math.min(0.34, ((x1 - x0) * 1.55) / name.length)
    write(name, x, y, size, INK)
    if (x1 - x0 > 1.7) write(sizeOf(room), x, y + 0.34 * scale, size * 0.72, '#6d675e')
  }
  pen.textAlign = 'left'
  pen.fillStyle = '#8f887b'
  pen.font = `${0.22 * scale}px system-ui, sans-serif`
  pen.fillText('A picture, not a construction drawing', 0.3 * scale, canvas.height - 0.3 * scale)
  return canvas
}

export function sizeOf(room) {
  const [x0, y0, x1, y1] = plan.rooms[room][0]
  return `${(x1 - x0).toFixed(2)} × ${(y1 - y0).toFixed(2)} m`
}
