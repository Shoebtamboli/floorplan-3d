// Small repeating pictures, painted here. They give surfaces a grain; none of it is a measurement.
import * as THREE from 'three'

function random(seed) {
  return () => {
    seed = (seed * 1664525 + 1013904223) >>> 0
    return seed / 4294967296
  }
}

function paint(side, draw) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = side
  draw(canvas.getContext('2d'), side, random(7))
  return canvas
}

/** Soft spots and fine grain that join up at the edges. */
function grain(pen, side, next, { base, spots = 0, spread = 0, size = 60, fine = 0 }) {
  pen.fillStyle = base
  pen.fillRect(0, 0, side, side)
  for (let i = 0; i < spots; i++) {
    const [x, y, r] = [next() * side, next() * side, size * (0.4 + next())]
    const tone = next() < 0.5 ? '0,0,0' : '255,255,255'
    for (const dx of [-side, 0, side])
      for (const dy of [-side, 0, side]) {
        if (x + dx + r < 0 || x + dx - r > side || y + dy + r < 0 || y + dy - r > side) continue
        const blot = pen.createRadialGradient(x + dx, y + dy, 0, x + dx, y + dy, r)
        blot.addColorStop(0, `rgba(${tone},${spread})`)
        blot.addColorStop(1, `rgba(${tone},0)`)
        pen.fillStyle = blot
        pen.fillRect(x + dx - r, y + dy - r, r * 2, r * 2)
      }
  }
  if (!fine) return
  const pixels = pen.getImageData(0, 0, side, side)
  for (let i = 0; i < pixels.data.length; i += 4) {
    const d = (next() - 0.5) * fine
    for (let k = 0; k < 3; k++) pixels.data[i + k] += d
  }
  pen.putImageData(pixels, 0, 0)
}

const BRICKS = [4, 8] // in one picture: 0.24 x 0.075
function bricks(pen, side, next, joint, colour) {
  pen.fillStyle = joint
  pen.fillRect(0, 0, side, side)
  const [w, h] = [side / BRICKS[0], side / BRICKS[1]]
  for (let row = 0; row < BRICKS[1]; row++) {
    const shift = row % 2 ? w / 2 : 0
    for (let i = 0; i < BRICKS[0]; i++) {
      pen.fillStyle = colour(next)
      const x = i * w + shift
      for (const dx of [0, -side]) pen.fillRect(x + dx + 2.5, row * h + 2.5, w - 5, h - 5)
    }
  }
}

const PICTURES = {
  slats: (pen, side, next) => {
    grain(pen, side, next, { base: '#7d4a32' })
    for (let i = 0; i < 16; i++) {
      const [x, w] = [(i * side) / 16, side / 16]
      pen.fillStyle = `rgba(${next() < 0.5 ? '30,10,0' : '190,120,80'},${next() * 0.16})`
      pen.fillRect(x, 0, w, side)
      for (let k = 0; k < 7; k++) {
        pen.fillStyle = `rgba(30,12,4,${next() * 0.16})`
        pen.fillRect(x + next() * w, 0, 1 + next() * 2, side)
      }
      pen.fillStyle = 'rgba(18,7,2,.75)'
      pen.fillRect(x, 0, 4, side)
      pen.fillStyle = 'rgba(255,210,170,.12)'
      pen.fillRect(x + 4, 0, 2, side)
    }
  },
  brick: (pen, side, next) => {
    bricks(pen, side, next, '#cdb79f', (n) => `hsl(${21 + n() * 8} ${50 + n() * 12}% ${45 + n() * 13}%)`)
    const flecks = pen.getImageData(0, 0, side, side)
    for (let i = 0; i < flecks.data.length; i += 4) for (let k = 0, d = (next() - 0.5) * 26; k < 3; k++) flecks.data[i + k] += d
    pen.putImageData(flecks, 0, 0)
  },
  concrete: (pen, side, next) => grain(pen, side, next, { base: '#c9c5bc', spots: 90, spread: 0.022, size: 60, fine: 14 }),
  asphalt: (pen, side, next) => grain(pen, side, next, { base: '#5a5a5c', spots: 40, spread: 0.02, size: 40, fine: 40 }),
  earth: (pen, side, next) => grain(pen, side, next, { base: '#9a9670', spots: 500, spread: 0.05, size: 12, fine: 40 }),
  grass: (pen, side, next) => grain(pen, side, next, { base: '#6d8a47', spots: 500, spread: 0.09, size: 9, fine: 56 }),
  paving: (pen, side, next) => {
    grain(pen, side, next, { base: '#aaa59b', spots: 30, spread: 0.04, size: 90, fine: 14 })
    pen.strokeStyle = 'rgba(60,55,48,.4)'
    pen.lineWidth = 3
    for (const at of [0, side / 2, side]) {
      pen.strokeRect(at, -9, side * 2, side * 3)
      pen.strokeRect(-9, at, side * 3, side * 2)
    }
  },
}
const HEIGHTS = {
  plaster: (pen, side, next) => grain(pen, side, next, { base: '#808080', spots: 700, spread: 0.12, size: 9, fine: 60 }),
  asphaltGrain: (pen, side, next) => grain(pen, side, next, { base: '#808080', spots: 900, spread: 0.3, size: 5, fine: 90 }),
  brickJoints: (pen, side, next) => bricks(pen, side, next, '#404040', () => '#c0c0c0'),
}

function repeat(canvas, width, height, colour) {
  const map = new THREE.CanvasTexture(canvas)
  map.wrapS = map.wrapT = THREE.RepeatWrapping
  map.repeat.set(1 / width, 1 / height) // the surfaces are laid out in metres
  map.anisotropy = 8
  if (colour) map.colorSpace = THREE.SRGBColorSpace
  return map
}
export const picture = (name, width, height) => repeat(paint(512, PICTURES[name]), width, height, true)
export const bumps = (name, width, height) => repeat(paint(512, HEIGHTS[name]), width, height, false)
