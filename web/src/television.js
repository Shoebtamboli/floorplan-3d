// The televisions, and the quiet painted coast they show.
import * as THREE from 'three'
import { redraw, televisions } from './setup.js'

export function switchTelevision(room, isShowing = !televisions[room].visible) {
  televisions[room].visible = isShowing
  redraw()
}

const WIDTH = 512
const HEIGHT = 288
const HORIZON = 178

function verticalGradient(pen, from, to, colours) {
  const gradient = pen.createLinearGradient(0, from, 0, to)
  for (const [position, colour] of colours) gradient.addColorStop(position, colour)
  return gradient
}

function paintSky(pen) {
  pen.fillStyle = verticalGradient(pen, 0, 180, [
    [0, '#24507e'],
    [0.7, '#e9a56b'],
    [1, '#f6d9a4'],
  ])
  pen.fillRect(0, 0, WIDTH, HEIGHT)
  pen.fillStyle = '#fff0c9'
  pen.beginPath()
  pen.arc(330, 150, 20, 0, 7)
  pen.fill()
}

function paintSea(pen) {
  pen.fillStyle = verticalGradient(pen, HORIZON, HEIGHT, [
    [0, '#c98a5e'],
    [1, '#173a55'],
  ])
  pen.fillRect(0, HORIZON, WIDTH, HEIGHT - HORIZON)
  // the sun glittering on the water, wider towards you
  pen.fillStyle = 'rgba(255,236,190,.55)'
  for (let i = 0; i < 26; i++) {
    const scatter = (i * 37) % 23
    pen.fillRect(326 - i * 1.4 + scatter, 182 + i * 4, 16 + i * 2, 1.6)
  }
}

function paintHills(pen) {
  pen.fillStyle = '#1c2c3b'
  pen.beginPath()
  pen.moveTo(0, 180)
  pen.lineTo(60, 128)
  pen.lineTo(120, 160)
  pen.lineTo(170, 140)
  pen.lineTo(235, 180)
  pen.fill()
}

let coast
export function coastPicture() {
  if (coast) return coast
  const canvas = document.createElement('canvas')
  canvas.width = WIDTH
  canvas.height = HEIGHT
  const pen = canvas.getContext('2d')
  paintSky(pen)
  paintSea(pen)
  paintHills(pen)
  coast = new THREE.CanvasTexture(canvas)
  coast.colorSpace = THREE.SRGBColorSpace
  return coast
}
