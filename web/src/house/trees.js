// Trees on the plot: [x, y, height, half the width of the crown].
import * as THREE from 'three'

export function trees(place, spots) {
  const group = new THREE.Group()
  let seed = 11
  const next = () => ((seed = (seed * 16807) % 2147483647) / 2147483647)
  const bark = new THREE.MeshStandardMaterial({ color: '#5a4636', roughness: 1 })
  const green = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.75, side: THREE.DoubleSide })
  const leaf = new THREE.BufferGeometry()
  leaf.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 0.055, 0.02, 0.075, 0, 0, 0.17, -0.055, 0.02, 0.075], 3))
  leaf.setIndex([0, 1, 2, 0, 2, 3])
  leaf.computeVertexNormals()

  for (const [x, y, high, wide] of spots) {
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.09, high * 0.6, 8), bark)
    trunk.position.copy(place(x, y, high * 0.3))
    trunk.castShadow = true
    group.add(trunk)
    const balls = Array.from({ length: 13 }, () => {
      const [a, r] = [next() * 6.28, Math.sqrt(next()) * wide * 0.7]
      return [x + Math.cos(a) * r, y + Math.sin(a) * r, high * (0.5 + next() * 0.4), wide * (0.35 + next() * 0.25)]
    })
    const count = 5200
    const leaves = new THREE.InstancedMesh(leaf, green, count)
    const spot = new THREE.Object3D()
    const colour = new THREE.Color()
    for (let i = 0; i < count; i++) {
      const [bx, by, bz, r] = balls[i % balls.length]
      const way = new THREE.Vector3(next() - 0.5, next() - 0.5, next() - 0.5).normalize()
      const far = r * (0.55 + 0.45 * Math.cbrt(next()))
      spot.position.copy(place(bx + way.x * far, by + way.y * far, bz + way.z * far * 0.85))
      spot.rotation.set(next() * 6, next() * 6, next() * 6)
      spot.scale.setScalar(0.7 + next() * 0.8)
      spot.updateMatrix()
      leaves.setMatrixAt(i, spot.matrix)
      leaves.setColorAt(i, colour.setHSL(0.25 + next() * 0.05, 0.36, 0.14 + 0.12 * next() + (way.z > 0 ? 0.05 : 0)))
    }
    leaves.castShadow = leaves.receiveShadow = true
    group.add(leaves)
  }
  return group
}
