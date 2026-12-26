// Turn the packed model into meshes with the right material, light and click.
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { Reflector } from 'three/addons/objects/Reflector.js'
import {
  GLOSS,
  cache,
  dress,
  flatGroup,
  floors,
  leds,
  lit,
  mirrors,
  moving,
  outside,
  pick,
  reflectionOn,
  screens,
  upper,
  waits,
} from './materials.js'
import { picture, tellyOn, use } from './movables.js'
import { CENTER_X, CENTER_Y, packed, plan } from './setup.js'

const b64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0)).buffer
export const massing = []
let shot
function hang(m, d, name) {
  // a room door is seen from two rooms: each face takes the light of its own side
  const g = m.geometry.toNonIndexed(),
    n = g.attributes.normal,
    A = [],
    B = [],
    q = d.turn,
    cs = Math.cos(q),
    sn = Math.sin(q)
  for (let i = 0; i < n.count; i += 3) {
    const nx = n.getX(i) * cs + n.getZ(i) * sn,
      nz = -n.getX(i) * sn + n.getZ(i) * cs
    ;((d.alongX ? nz : nx) > 0 ? B : A).push(i, i + 1, i + 2)
  }
  g.setIndex([...A, ...B])
  g.translate(-d.hinge[0], 0, -d.hinge[1])
  const all = [...A, ...B]
  ;[
    [0, A.length, d.rooms[0]],
    [A.length, B.length, d.rooms[1]],
  ].forEach(([a, c, room]) => {
    const k = g.clone()
    k.setIndex(all.slice(a, a + c))
    const o = new THREE.Mesh(k, dress(name, room || '', false))
    o.castShadow = o.receiveShadow = true
    o.userData = { kind: 'door', room: d.id, name, act: () => use(d.id) }
    d.g.add(o)
    pick.push(o)
  })
}
export async function load() {
  const g = await new Promise((ok, no) => new GLTFLoader().parse(b64(packed.glb), '', ok, no))
  g.scene.updateMatrixWorld(true)
  const list = []
  g.scene.traverse((o) => {
    if (o.isMesh) list.push(o)
  })
  for (const o of list) {
    let top = o
    while (top.parent && top.parent !== g.scene) top = top.parent
    const top_name = g.parser.json.nodes[g.parser.associations.get(top).nodes].name,
      [kind, room] = top_name.split('|') // three strips '|' from names
    const name = o.material.name.replace(/^m:/, '').replace(/\.\d+$/, '')
    o.geometry.applyMatrix4(o.matrixWorld)
    const m = new THREE.Mesh(o.geometry)
    m.userData = { kind, room, name }
    if (kind === 'city') {
      m.material = name === 'trees' ? outside.treeMaterial : outside.cityMaterial
      for (let i = 0; i < 4; i++) {
        const k = m.clone()
        k.rotation.y = (i * Math.PI) / 2
        k.position
          .set(CENTER_X, 0, CENTER_Y)
          .applyAxisAngle(new THREE.Vector3(0, 1, 0), k.rotation.y)
          .multiplyScalar(-1)
          .add(new THREE.Vector3(CENTER_X, 0, CENTER_Y))
        outside.add(k)
      }
      continue
    }
    if (kind === 'mass') {
      m.material = new THREE.MeshBasicMaterial({
        colorWrite: false,
        depthWrite: false,
        side: THREE.DoubleSide,
      })
      m.material.shadowSide = THREE.DoubleSide
      m.castShadow = true
      massing.push(m)
      flatGroup.add(m)
      continue
    }
    if (kind === 'door') {
      hang(m, moving[room], name)
      continue
    }
    if (kind === 'part') {
      const id = plan.openers[+top_name.split('|')[2]].id,
        k = moving[id]
      m.geometry.translate(-k.hinge[0], 0, -k.hinge[1])
      {
        // the inner face was baked shut, in the dark: once open it takes the room's own light
        const g = (m.geometry = m.geometry.toNonIndexed()),
          n = g.attributes.normal,
          A = [],
          B = []
        for (let i = 0; i < n.count; i += 3)
          (n.getX(i) * k.out[0] + n.getZ(i) * k.out[1] < -0.5 ? B : A).push(i, i + 1, i + 2)
        g.setIndex([...A, ...B])
        g.addGroup(0, A.length, 0)
        g.addGroup(A.length, B.length, 1)
        m.material = [dress(name, room, true), dress(name, room, false)]
      }
      m.userData.act = () => use(id)
      m.castShadow = m.receiveShadow = true
      k.g.add(m)
      pick.push(m)
      continue
    }
    if (kind === 'model') {
      const s = o.material
      s.name = 'mod' + s.name
      m.material = cache[s.uuid + room] ||= lit(s.clone(), room, false)
    } else if (kind === 'mirror') {
      if (!/mirror/.test(name)) continue
      const b = new THREE.Box3().setFromBufferAttribute(m.geometry.attributes.position),
        c = b.getCenter(new THREE.Vector3()),
        s = b.getSize(new THREE.Vector3()),
        rc = plan.rooms[room][0],
        thin = s.x < s.z,
        dir = Math.sign(thin ? (rc[0] + rc[2]) / 2 - c.x : (rc[1] + rc[3]) / 2 - c.z),
        wide = thin ? s.z : s.x
      const back = new THREE.Mesh(
          new THREE.PlaneGeometry(wide, s.y),
          new THREE.MeshBasicMaterial({ color: 0x15181c }),
        ),
        ref = new Reflector(new THREE.PlaneGeometry(wide, s.y), {
          textureWidth: 768,
          textureHeight: 896,
          clipBias: 0.003,
          multisample: 4,
          color: 0x7f7f7f,
        })
      for (const q of [back, ref]) {
        const e = (thin ? s.x : s.z) / 2 + (q === ref ? 0.003 : 0.001)
        if (thin) {
          q.position.set(c.x + dir * e, c.y, c.z)
          q.rotation.y = (dir * Math.PI) / 2
        } else {
          q.position.set(c.x, c.y, c.z + dir * e)
          q.rotation.y = dir > 0 ? 0 : Math.PI
        }
        flatGroup.add(q)
      }
      const draw = ref.onBeforeRender
      ref.onBeforeRender = function (...a) {
        const k = reflectionOn.value
        reflectionOn.value = 0
        draw.apply(this, a)
        reflectionOn.value = k
      } // the floor's picture belongs to your eye, not the mirror's
      mirrors.push([ref, room])
      continue
    } else if (kind === 'switch') {
      m.material =
        name === 'black'
          ? (leds[room] = new THREE.MeshBasicMaterial({ color: 0xffa24a }))
          : dress('white', room, false)
      pick.push(m)
    } else m.material = dress(name, kind === 'ext' ? '' : room, kind === 'room')
    if (name === 'tv' && /living|bedroom|master|study/.test(plan.types[room])) {
      const b = new THREE.Box3().setFromBufferAttribute(m.geometry.attributes.position),
        c = b.getCenter(new THREE.Vector3()),
        z = b.getSize(new THREE.Vector3()),
        q = plan.rooms[room][0],
        thin = z.x < z.z,
        dir = Math.sign(thin ? (q[0] + q[2]) / 2 - c.x : (q[1] + q[3]) / 2 - c.z),
        p = new THREE.Mesh(
          new THREE.PlaneGeometry((thin ? z.z : z.x) - 0.03, z.y - 0.03),
          new THREE.MeshBasicMaterial({ map: (shot ||= picture()) }),
        )
      if (thin) {
        p.position.set(c.x + dir * (z.x / 2 + 0.002), c.y, c.z)
        p.rotation.y = (dir * Math.PI) / 2
      } else {
        p.position.set(c.x, c.y, c.z + dir * (z.z / 2 + 0.002))
        p.rotation.y = dir > 0 ? 0 : Math.PI
      }
      p.visible = false
      screens[room] = p
      flatGroup.add(p)
      m.userData.act = () => tellyOn(room)
    }
    if (!/^(glass|rail|sheer|frost|glow)/.test(name)) m.castShadow = true
    if (!/^(glass|rail)/.test(name)) m.receiveShadow = true
    if (/^(ceil|ceiltrim|glow disc|glow cove)/.test(name)) upper.push(m)
    if (kind === 'room' || kind === 'model' || kind === 'ext' || kind === 'in') pick.push(m)
    if (kind === 'fx') m.renderOrder = 2
    if (GLOSS[name] && kind === 'room') floors.push(m)
    if (/^pic/.test(name)) {
      const p = m.geometry.attributes.position,
        uv = m.geometry.attributes.uv,
        b = new THREE.Box3().setFromBufferAttribute(p),
        z = b.getSize(new THREE.Vector3()),
        a = z.x > z.z ? 'x' : 'z'
      for (let i = 0; i < uv.count; i++)
        uv.setXY(i, ((a === 'x' ? p.getX(i) : p.getZ(i)) - b.min[a]) / z[a], (b.max.y - p.getY(i)) / z.y)
    }
    flatGroup.add(m)
  }
  // a generous invisible pad over each small switch, so it is easy to hit
  for (const [r, p] of Object.entries(plan.switch)) {
    const h = new THREE.Mesh(
      new THREE.BoxGeometry(0.26, 0.3, 0.26),
      new THREE.MeshBasicMaterial({ visible: false }),
    )
    h.position.set(p[0], p[2], p[1])
    h.userData = { kind: 'switch', room: r }
    flatGroup.add(h)
    pick.push(h)
  }
  await Promise.all(waits)
}
