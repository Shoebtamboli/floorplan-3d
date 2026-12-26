// Measurement lines around the house, in metres.
//
// house.lines: [text, from, to, kind, where the text stands]; house.areas: [text, at]; house.levels: [height, text]
import * as THREE from 'three'
import { CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js'

const Z = 0.12 // just above the ground

export function measurements(place, house) {
  const group = new THREE.Group()
  const uprights = [] // what only shows from the side
  const ink = new THREE.LineBasicMaterial({ color: '#ff5a1f', depthTest: false, transparent: true })
  const line = (points) => {
    const drawn = new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), ink)
    drawn.renderOrder = 9
    group.add(drawn)
  }
  const write = (text, at, kind = '') => {
    const element = document.createElement('div')
    element.className = `size ${kind}`
    element.textContent = text
    const label = new CSS2DObject(element)
    label.position.copy(at)
    group.add(label)
  }
  for (const [text, a, b, kind, spot = 0.5] of house.lines) {
    const before = group.children.length
    const [from, to] = [place(...a), place(...b)]
    line([from, to])
    const along = to.clone().sub(from).normalize()
    const across = Math.abs(along.y) > 0.9 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(-along.z, 0, along.x)
    for (const end of [from, to]) line([end.clone().addScaledVector(across, 0.2), end.clone().addScaledVector(across, -0.2)])
    write(text, from.clone().lerp(to, spot))
    if (kind) uprights.push(...group.children.slice(before))
  }
  for (const [text, at] of house.areas) write(text, place(...at), 'level')
  if (house.curve) {
    const { text, points } = house.curve // a rounded edge of the plot
    line(points.map(([x, y]) => place(x, y, Z)))
    write(text, place(...points[Math.floor(points.length / 2)], Z))
  }

  const first = group.children.length
  const [x, y] = house.levelsAt
  line([place(x, y, 0), place(x, y, house.levels.at(-1)[0])])
  for (const [z, text] of house.levels) {
    line([place(x - 0.35, y, z), place(x + 0.35, y, z)])
    write(text, place(x + 0.5, y, z), 'level')
  }
  uprights.push(...group.children.slice(first))
  group.seenFrom = (angle) => { for (const child of uprights) child.visible = shown && angle > 0.6 }
  // a hidden group still shows its words: switch them with it
  let shown = true
  Object.defineProperty(group, 'visible', {
    get: () => shown,
    set: (value) => { shown = value; for (const child of group.children) child.visible = value },
  })
  return group
}
