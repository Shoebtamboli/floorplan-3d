import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { day, makeOutside, setDay } from './daylight.js'
import { riseSet, PLACE } from './sun.mjs'

const D = window.FLAT, S = D.scene, $ = s => document.querySelector(s)
const ROOMS = Object.keys(S.rooms)
// plan metres (x right, y down) -> three (x, up, y)
const EYE = 1.52, R = 0.17, SPEED = 1.7
const START = S.start            // where you land in each room: x, y, look x, look y
Object.assign(PLACE, S.place)
const [bx0, by0, bx1, by1] = S.box, CX = (bx0 + bx1) / 2, CY = (by0 + by1) / 2, HX = (bx1 - bx0) / 2, HY = (by1 - by0) / 2, BIG = Math.max(HX / 7.8, HY / 5.35)

const renderer = new THREE.WebGLRenderer({ canvas: $('#view'), antialias: true, powerPreference: 'high-performance' })
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6))
renderer.toneMapping = THREE.NeutralToneMapping
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.shadowMap.autoUpdate = false
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(64, 1, .04, 900)
camera.rotation.order = 'YXZ'
const pm = new THREE.PMREMGenerator(renderer), ENV = pm.fromScene(new RoomEnvironment(), .15).texture

// ---------------------------------------------------------------- lights: one level (0..1) per room, eased
const on = {}, level = {}, WARM = new THREE.Color(1, .84, .66)
for (const r of ROOMS) { on[r] = r === S.entry || S.types[r] === 'living'; level[r] = { value: on[r] ? 1 : 0 } }
let dirty = 3
const sun = new THREE.DirectionalLight(0xffffff, 0); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.bias = -.0005; sun.shadow.normalBias = .012; sun.shadow.radius = 2
const SH = Math.hypot(HX, HY) + 1.1; Object.assign(sun.shadow.camera, { left: -SH, right: SH, top: SH, bottom: -SH, near: 1, far: 90 }); sun.target.position.set(CX, 0, CY); scene.add(sun, sun.target)
const shade = () => { renderer.shadowMap.needsUpdate = true; wake() }
const wake = () => { dirty = 3 }

// ---------------------------------------------------------------- textures
const tl = new THREE.TextureLoader(), waits = []
function tex(src, { srgb = false, repeat = 0 } = {}) {
  let t; waits.push(new Promise((ok, no) => { t = tl.load(src, ok, undefined, no) }))
  t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1 / repeat[0], 1 / repeat[1]); t.anisotropy = 8 }
  return t
}
for (const r in D.avg) D.avg[r].day = D.avg[r].day.map(v => v * .6 * Math.max(D.avg[r].day[1], .0025) ** -.4 + .013)
const LM = {}
for (const r of ROOMS) if (D.maps[r]) LM[r] = D.maps[r].map(s => { const t = tex(s); t.channel = 1; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; return t })
const surf = Object.fromEntries(Object.entries(D.tex).map(([k, v]) => [k, tex(v.src, { srgb: !v.normal, repeat: v.size })]))

// name: [colour (linear), roughness, metalness, texture]
const weave = c => [c, .95, 0, 'weave', 'linen_n']
const LOOK = { paint: [[.82, .775, .695], .8], ceil: [[.86, .85, .83], .9], ceiltrim: [[.82, .81, .79], .5], ext: [[.6, .57, .54], .9], white: [[.82, .81, .79], .35], upvc: [[.85, .85, .85], .4], black: [[.02, .02, .022], .4],
  steel: [[.62, .62, .63], .34, .45], brass: [[.62, .43, .20], .3, .55], ceramic: [[.88, .88, .87], .1], tv: [[.006, .006, .008], .1], frost: [[.55, .62, .66], .5], lacq: [[.15, .155, .108], .38], shell: [[.80, .755, .67], .42], clayp: [[.46, .235, .14], .8], chalk: [[.74, .69, .60], .85],
  clay: [[.60, .40, .29], .92, 0, 'lime'], sage: [[.43, .45, .34], .92, 0, 'lime'], sand: [[.80, .70, .57], .92, 0, 'lime'], sheer: weave([.78, .74, .67]), linen: weave([.86, .82, .74]), olive: weave([.165, .165, .105]), terra: weave([.42, .175, .105]), ochre: weave([.55, .34, .12]), flax: weave([.60, .49, .355]), char: weave([.09, .08, .07]),
  cream: [[.86, .80, .70], .98, 0, 'boucle', 'boucle_n'], mush: [[.52, .44, .35], .98, 0, 'boucle', 'boucle_n'], blue: weave([.055, .11, .21]), taupe: weave([.36, .31, .26]), brown: weave([.10, .06, .04]), mustard: weave([.55, .32, .06]), burg: weave([.22, .035, .045]), grey: weave([.42, .40, .37]), oak: [[1, 1, 1], .5, 0, 'oakl'] }
for (const [k, r] of Object.entries({ walnut: .42, oakl: .5, flute: .48, flutel: .5, cane: .7, trav: .38, slab: .14, terrazzo: .3, floor: .12, btile: .24, zellige: .1, wood: .36, deck: .65, rugc: 1, jute: 1 })) LOOK[k] = [[1, 1, 1], r, 0, k]
for (let i = 1; i < 10; i++) LOOK['pic' + i] = [[1, 1, 1], .75, 0, 'pic' + i]

// ---------------------------------------------------------------- polished floors: the room is drawn once more, upside down and small, and the floor shows it blurred
const GLOSS = { floor: [.85, .8], terrazzo: [.6, 1.5], wood: [.5, 2.1] }          // how strong, how blurred
const under = new Reflector(new THREE.PlaneGeometry(1, 1), { clipBias: .002, multisample: 0 }), uRf = { value: 0 }, uRfT = { value: under.getRenderTarget().texture }, uRfM = { value: new THREE.Matrix4() }, floors = []
under.rotation.x = -Math.PI / 2; under.updateMatrixWorld(); under.getRenderTarget().texture.generateMipmaps = true; under.getRenderTarget().texture.minFilter = THREE.LinearMipmapLinearFilter
const underInv = under.matrixWorld.clone().invert()
function reflectFloor() {
  uRf.value = 0; if (mode !== 'walk') return
  const seen = mirrors.map(([m]) => m.visible); mirrors.forEach(([m]) => { m.visible = false }); floors.forEach(f => { f.visible = false })
  camera.updateMatrixWorld(); under.onBeforeRender(renderer, scene, camera); uRfM.value.multiplyMatrices(under.material.uniforms.textureMatrix.value, underInv)
  mirrors.forEach(([m], i) => { m.visible = seen[i] }); floors.forEach(f => { f.visible = true }); uRf.value = 1
}

// light a material: baked maps where the room has them, else the room's average light shaded by direction
const links = {}, gate = {}          // light that room a gets from room b = b's level x how far the door between them is open
const link = (a, b) => { const k = a + '<' + b; return (links[k] ||= { a, b, u: { value: level[b].value } }).u }
function lit(m, room, baked) {
  const nb = [...S.nb[room] || []], M = D.max[room], u = { uOwn: level[room] || { value: 0 }, uWarm: { value: WARM } }
  while (nb.length < (baked ? Math.ceil(nb.length / 3) * 3 : 6)) nb.push(null)          // same count, same shader
  nb.forEach((n, i) => { u['uL' + i] = n ? link(room, n) : { value: 0 } }); u.uDay = day.uDay; u.uNight = day.uNight; u.uBounce = day.bounce[room] || { value: new THREE.Vector3() }
  if (baked) { m.lightMap = LM[room][0]; LM[room].slice(1).forEach((t, i) => { u['uM' + i] = { value: t } }) }
  // the room's figures go in as values, not as code: rooms then share one shader, and the page starts quickly
  const A = D.avg[room] || { night: [.02, .03, .06], own: [0, 0, 0], day: [.10, .11, .12], nb: [] }, V = a => ({ value: new THREE.Vector3(...a) }), six = a => ({ value: Array.from({ length: 6 }, (_, i) => a[i] || 0) })
  if (baked) Object.assign(u, { uMx: V([M.night, M.day, M.own]), uMb: six(M.nb) }); else Object.assign(u, { uAn: V(A.night), uAo: V(A.own), uAd: V(A.day), uAb: six(A.nb) })
  const gl = GLOSS[m.name]; if (gl) Object.assign(u, { uRf, uRfT, uRfM })
  m.envMap = ENV; m.dithering = true; m.shadowSide = THREE.DoubleSide
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, u)
    const f = v => Number(v).toFixed(4), cube = s => `(${s})*(${s})*(${s})`
    let head = 'uniform float uOwn,uNight; uniform vec3 uWarm,uDay,uBounce;\n', sum
    nb.forEach((_, i) => { head += `uniform float uL${i};\n` })
    if (baked) {
      head += 'uniform vec3 uMx; uniform float uMb[6];\n'; LM[room].slice(1).forEach((_, i) => { head += `uniform sampler2D uM${i};\n` })
      sum = `vec3 k0=texture2D(lightMap,vLightMapUv).rgb; vec3 li=${cube('k0')}*uMx.x*uNight; vec3 kd=texture2D(uM${LM[room].length - 2},vLightMapUv).rgb; kd=${cube('kd')}*uMx.y; kd=kd*.6*pow(max(kd.g,.0025),-.4)+.013; li+=kd*uDay+uBounce*smoothstep(0.,.16,kd.g); vec3 k1=texture2D(uM0,vLightMapUv).rgb; li+=${cube('k1')}*uMx.z*uOwn;`
      for (let i = 0; i < nb.length; i += 3) {
        sum += `vec3 n${i}=texture2D(uM${1 + i / 3},vLightMapUv).rgb; n${i}=${cube('n' + i)};`
        for (let j = i; j < Math.min(i + 3, nb.length); j++) sum += `li+=uWarm*n${i}.${'rgb'[j - i]}*uMb[${j}]*uL${j};`
      }
    } else {
      head += 'uniform vec3 uAn,uAo,uAd; uniform float uAb[6];\n'
      sum = `vec3 li=uAn*uNight+uAo*uOwn+uAd*uDay+uBounce*.7;` + nb.map((_, j) => `li+=uWarm*uAb[${j}]*uL${j};`).join('') + (m.name === 'sheer' ? 'li+=uDay*.10+uBounce*.6;' : '') + 'li*=.75+.45*inverseTransformDirection(geometryNormal,viewMatrix).y;'
    }
    sh.fragmentShader = head + sh.fragmentShader.replace('#include <lights_fragment_maps>',
      `${sum}\n irradiance+=li*PI;\n radiance+=getIBLRadiance(geometryViewDir,geometryNormal,material.roughness)*(.015+min(dot(li,vec3(.33)),1.2)*.34)${gl ? '*(1.-uRf)' : ''};${gl ? `
 vec2 rp=vRf.xy/vRf.w; vec3 rc=textureLod(uRfT,rp,${f(gl[1])}).rgb*.4; for(int i=0;i<4;i++){ float an=float(i)*1.5708+.6; rc+=textureLod(uRfT,rp+vec2(cos(an),sin(an))*${f(gl[1] * .0022)},${f(gl[1] + .6)}).rgb*.15; } reflectedLight.indirectSpecular+=uRf*min(rc,vec3(3.))*(.04+.96*pow(1.-saturate(dot(geometryNormal,geometryViewDir)),5.))*${f(gl[0])};` : ''}`)
    if (gl) { sh.fragmentShader = 'uniform float uRf; uniform sampler2D uRfT; varying vec4 vRf;\n' + sh.fragmentShader; sh.vertexShader = 'uniform mat4 uRfM; varying vec4 vRf;\n' + sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vRf=uRfM*modelMatrix*vec4(transformed,1.);') }
  }
  m.customProgramCacheKey = () => [nb.length, baked, gl || '', m.name === 'sheer'].join()
  return m
}
const cache = {}
function dress(name, room, baked) {
  if (name === 'steel' || name === 'brass') baked = false   // the baker sees no diffuse light on metal: use the room's average
  const key = name + '|' + room + baked
  if (cache[key]) return cache[key]
  if (name.startsWith('glow ')) {
    const [, kind, ...r] = name.split(' '), src = r.join(' '), g = { disc: 14, shade: 2.6, strip: 9, globe: 3.4, cove: 5, halo: 5 }[kind]
    const m = lit(new THREE.MeshStandardMaterial({ color: new THREE.Color(.85, .8, .72), roughness: .6, emissive: WARM, emissiveIntensity: 0 }), room, baked)
    m.name = name; glows.push([m, src, g]); return cache[key] = m
  }
  if (name === 'glass' || name === 'rail') return cache[key] = new THREE.MeshStandardMaterial({ name, color: name === 'rail' ? 0x9fc9be : 0xffffff, transparent: true, opacity: name === 'rail' ? .13 : .06, roughness: .03, envMap: ENV, envMapIntensity: .25, depthWrite: false })
  const [c, ro, me = 0, t, cl] = LOOK[name] || [[.5, .5, .5], .6]
  const m = new THREE.MeshStandardMaterial({ name, color: new THREE.Color(...c), roughness: ro, metalness: me, map: t ? surf[t] : null })
  if (cl) { m.normalMap = surf[cl]; m.normalScale.setScalar(cl === 'boucle_n' ? .7 : .35) }
  if (/^(sheer|paint|flax)$/.test(name)) m.side = THREE.DoubleSide
  return cache[key] = lit(m, room, baked)
}
const glows = [], upper = [], leds = {}, mirrors = [], pick = [], outside = makeOutside(S), flat = new THREE.Group(), moving = {}, screens = {}
scene.add(flat, outside)

// ---------------------------------------------------------------- things that open
// Each is a group turning about its hinge (or sliding). t: 0 = as built, 1 = the other state.
const bearing = v => Math.atan2(-v[1], v[0]), norm = a => Math.atan2(Math.sin(a), Math.cos(a))
function movable(id, o) { const g = new THREE.Group(); g.position.set(o.hinge[0], 0, o.hinge[1]); flat.add(g); return moving[id] = { id, g, t: 0, to: 0, speed: 1.5, ...o } }
for (const d of S.doors) movable(d.id, { ...d, door: true, turn: norm(bearing(d.closed) - bearing(d.open)) })            // built open
S.openers.forEach(o => movable(o.id, { ...o, turn: o.kind === 'hinge' ? norm(bearing(o.out) - bearing(o.along)) * (S.types[o.room] === 'kitchen' ? 1.15 : .97) : 0 }))   // built closed
const openness = m => m.door ? 1 - m.t : m.t
function pose(m) { if (m.kind === 'slide') m.g.position.set(m.hinge[0] + m.along[0] * m.w * .95 * m.t, 0, m.hinge[1] + m.along[1] * m.w * .95 * m.t); else m.g.rotation.y = m.turn * m.t * (2 - m.t) }
function leafLine(m, t = m.t) { const a = bearing(m.open) + m.turn * t * (2 - t); return [m.hinge[0], m.hinge[1], m.hinge[0] + Math.cos(a) * m.w, m.hinge[1] - Math.sin(a) * m.w] }
function use(id, open = openness(moving[id]) < .5) {
  const m = moving[id]; m.to = m.door ? (open ? 0 : 1) : open ? 1 : 0
  if (m.kind === 'slide' && open) { const n = +id.match(/\d+$/)[0], mate = moving[id.replace(/\d+$/, n % 2 ? n + 1 : n - 1)]; if (mate) mate.to = 0 }
  wake()
}
function tellyOn(room, v = !screens[room].visible) { screens[room].visible = v; wake() }
function picture() {                // what the televisions show: a quiet painted coast
  const c = document.createElement('canvas'); c.width = 512; c.height = 288; const x = c.getContext('2d'), g = x.createLinearGradient(0, 0, 0, 180); g.addColorStop(0, '#24507e'); g.addColorStop(.7, '#e9a56b'); g.addColorStop(1, '#f6d9a4'); x.fillStyle = g; x.fillRect(0, 0, 512, 288)
  x.fillStyle = '#fff0c9'; x.beginPath(); x.arc(330, 150, 20, 0, 7); x.fill(); const w = x.createLinearGradient(0, 178, 0, 288); w.addColorStop(0, '#c98a5e'); w.addColorStop(1, '#173a55'); x.fillStyle = w; x.fillRect(0, 178, 512, 110)
  x.fillStyle = 'rgba(255,236,190,.55)'; for (let i = 0; i < 26; i++) x.fillRect(330 - 4 - i * 1.4 + (i * 37 % 23), 182 + i * 4, 16 + i * 2, 1.6)
  x.fillStyle = '#1c2c3b'; x.beginPath(); x.moveTo(0, 180); x.lineTo(60, 128); x.lineTo(120, 160); x.lineTo(170, 140); x.lineTo(235, 180); x.fill(); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t
}

// ---------------------------------------------------------------- load
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer
const massing = []; let shot
function hang(m, d, name) {         // a room door is seen from two rooms: each face takes the light of its own side
  const g = m.geometry.toNonIndexed(), n = g.attributes.normal, A = [], B = [], q = d.turn, cs = Math.cos(q), sn = Math.sin(q)
  for (let i = 0; i < n.count; i += 3) { const nx = n.getX(i) * cs + n.getZ(i) * sn, nz = -n.getX(i) * sn + n.getZ(i) * cs; ((d.alongX ? nz : nx) > 0 ? B : A).push(i, i + 1, i + 2) }
  g.setIndex([...A, ...B]); g.translate(-d.hinge[0], 0, -d.hinge[1])
  const all = [...A, ...B]; [[0, A.length, d.rooms[0]], [A.length, B.length, d.rooms[1]]].forEach(([a, c, room]) => {
    const k = g.clone(); k.setIndex(all.slice(a, a + c)); const o = new THREE.Mesh(k, dress(name, room || '', false)); o.castShadow = o.receiveShadow = true; o.userData = { kind: 'door', room: d.id, name, act: () => use(d.id) }; d.g.add(o); pick.push(o) })
}
async function load() {
  const g = await new Promise((ok, no) => new GLTFLoader().parse(b64(D.glb), '', ok, no))
  g.scene.updateMatrixWorld(true)
  const list = []; g.scene.traverse(o => { if (o.isMesh) list.push(o) })
  for (const o of list) {
    let top = o; while (top.parent && top.parent !== g.scene) top = top.parent
    const top_name = g.parser.json.nodes[g.parser.associations.get(top).nodes].name, [kind, room] = top_name.split('|')   // three strips '|' from names
    const name = o.material.name.replace(/^m:/, '').replace(/\.\d+$/, '')
    o.geometry.applyMatrix4(o.matrixWorld); const m = new THREE.Mesh(o.geometry); m.userData = { kind, room, name }
    if (kind === 'city') { m.material = name === 'trees' ? outside.treeMaterial : outside.cityMaterial; for (let i = 0; i < 4; i++) { const k = m.clone(); k.rotation.y = i * Math.PI / 2; k.position.set(CX, 0, CY).applyAxisAngle(new THREE.Vector3(0, 1, 0), k.rotation.y).multiplyScalar(-1).add(new THREE.Vector3(CX, 0, CY)); outside.add(k) } continue }
    if (kind === 'mass') { m.material = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide }); m.material.shadowSide = THREE.DoubleSide; m.castShadow = true; massing.push(m); flat.add(m); continue }
    if (kind === 'door') { hang(m, moving[room], name); continue }
    if (kind === 'part') { const id = S.openers[+top_name.split('|')[2]].id, k = moving[id]; m.geometry.translate(-k.hinge[0], 0, -k.hinge[1]); {   // the inner face was baked shut, in the dark: once open it takes the room's own light
        const g = m.geometry = m.geometry.toNonIndexed(), n = g.attributes.normal, A = [], B = []; for (let i = 0; i < n.count; i += 3) (n.getX(i) * k.out[0] + n.getZ(i) * k.out[1] < -.5 ? B : A).push(i, i + 1, i + 2)
        g.setIndex([...A, ...B]); g.addGroup(0, A.length, 0); g.addGroup(A.length, B.length, 1); m.material = [dress(name, room, true), dress(name, room, false)] }
      m.userData.act = () => use(id); m.castShadow = m.receiveShadow = true; k.g.add(m); pick.push(m); continue }
    if (kind === 'model') { const s = o.material; s.name = 'mod' + s.name; m.material = cache[s.uuid + room] ||= lit(s.clone(), room, false) }
    else if (kind === 'mirror') {
      if (!/mirror/.test(name)) continue
      const b = new THREE.Box3().setFromBufferAttribute(m.geometry.attributes.position), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()), rc = S.rooms[room][0], thin = s.x < s.z, dir = Math.sign(thin ? (rc[0] + rc[2]) / 2 - c.x : (rc[1] + rc[3]) / 2 - c.z), wide = thin ? s.z : s.x
      const back = new THREE.Mesh(new THREE.PlaneGeometry(wide, s.y), new THREE.MeshBasicMaterial({ color: 0x15181c })), ref = new Reflector(new THREE.PlaneGeometry(wide, s.y), { textureWidth: 768, textureHeight: 896, clipBias: .003, multisample: 4, color: 0x7f7f7f })
      for (const q of [back, ref]) { const e = (thin ? s.x : s.z) / 2 + (q === ref ? .003 : .001); if (thin) { q.position.set(c.x + dir * e, c.y, c.z); q.rotation.y = dir * Math.PI / 2 } else { q.position.set(c.x, c.y, c.z + dir * e); q.rotation.y = dir > 0 ? 0 : Math.PI } flat.add(q) }
      const draw = ref.onBeforeRender; ref.onBeforeRender = function (...a) { const k = uRf.value; uRf.value = 0; draw.apply(this, a); uRf.value = k }   // the floor's picture belongs to your eye, not the mirror's
      mirrors.push([ref, room]); continue
    }
    else if (kind === 'switch') {
      m.material = name === 'black' ? (leds[room] = new THREE.MeshBasicMaterial({ color: 0xffa24a })) : dress('white', room, false); pick.push(m)
    }
    else m.material = dress(name, kind === 'ext' ? '' : room, kind === 'room')
    if (name === 'tv' && /living|bedroom|master|study/.test(S.types[room])) {
      const b = new THREE.Box3().setFromBufferAttribute(m.geometry.attributes.position), c = b.getCenter(new THREE.Vector3()), z = b.getSize(new THREE.Vector3()), q = S.rooms[room][0], thin = z.x < z.z, dir = Math.sign(thin ? (q[0] + q[2]) / 2 - c.x : (q[1] + q[3]) / 2 - c.z), p = new THREE.Mesh(new THREE.PlaneGeometry((thin ? z.z : z.x) - .03, z.y - .03), new THREE.MeshBasicMaterial({ map: shot ||= picture() }))
      if (thin) { p.position.set(c.x + dir * (z.x / 2 + .002), c.y, c.z); p.rotation.y = dir * Math.PI / 2 } else { p.position.set(c.x, c.y, c.z + dir * (z.z / 2 + .002)); p.rotation.y = dir > 0 ? 0 : Math.PI }; p.visible = false; screens[room] = p; flat.add(p); m.userData.act = () => tellyOn(room)
    }
    if (!/^(glass|rail|sheer|frost|glow)/.test(name)) m.castShadow = true
    if (!/^(glass|rail)/.test(name)) m.receiveShadow = true
    if (/^(ceil|ceiltrim|glow disc|glow cove)/.test(name)) upper.push(m)
    if (kind === 'room' || kind === 'model' || kind === 'ext' || kind === 'in') pick.push(m)
    if (kind === 'fx') m.renderOrder = 2
    if (GLOSS[name] && kind === 'room') floors.push(m)
    if (/^pic/.test(name)) { const p = m.geometry.attributes.position, uv = m.geometry.attributes.uv, b = new THREE.Box3().setFromBufferAttribute(p), z = b.getSize(new THREE.Vector3()), a = z.x > z.z ? 'x' : 'z'; for (let i = 0; i < uv.count; i++) uv.setXY(i, ((a === 'x' ? p.getX(i) : p.getZ(i)) - b.min[a]) / z[a], (b.max.y - p.getY(i)) / z.y) }
    flat.add(m)
  }
  // a generous invisible pad over each small switch, so it is easy to hit
  for (const [r, p] of Object.entries(S.switch)) { const h = new THREE.Mesh(new THREE.BoxGeometry(.26, .30, .26), new THREE.MeshBasicMaterial({ visible: false })); h.position.set(p[0], p[2], p[1]); h.userData = { kind: 'switch', room: r }; flat.add(h); pick.push(h) }
  await Promise.all(waits)
}

// ---------------------------------------------------------------- walking
const me = { x: 0, y: 0, yaw: 0, pitch: 0 }, keys = new Set(), stick = { x: 0, y: 0 }
let mode = 'walk', goal = null, here = ''
const inRoom = (x, y) => ROOMS.find(n => S.rooms[n].some(r => x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3]))
function resolve(x, y) {           // circle against rectangles
  for (let k = 0; k < 4; k++) { let hit = false
    for (const [a, b, c, d] of S.col) {
      const px = Math.min(Math.max(x, a), c), py = Math.min(Math.max(y, b), d), dx = x - px, dy = y - py, q = dx * dx + dy * dy
      if (q >= R * R) continue
      hit = true
      if (q > 1e-9) { const l = Math.sqrt(q); x = px + dx / l * R; y = py + dy / l * R }
      else { const e = [x - a, c - x, y - b, d - y], i = e.indexOf(Math.min(...e)); if (i === 0) x = a - R; else if (i === 1) x = c + R; else if (i === 2) y = b - R; else y = d + R }
    }
    for (const d of S.doors) { const [a, b, c, e] = leafLine(moving[d.id]), ux = c - a, uy = e - b, u = Math.min(1, Math.max(0, ((x - a) * ux + (y - b) * uy) / (ux * ux + uy * uy))), dx = x - a - ux * u, dy = y - b - uy * u, l = Math.hypot(dx, dy), T = R + .02; if (l < T && l > 1e-6) { x += dx / l * (T - l); y += dy / l * (T - l); hit = true } }
    if (!hit) break }
  return [x, y]
}
const free = (x, y) => { const [a, b] = resolve(x, y); return Math.hypot(a - x, b - y) < 1e-4 }
const still = matchMedia('(prefers-reduced-motion: reduce)'); let gait = 0, seenGait = 0, sway = 0
function step(dx, dy) {            // small sub-steps: nothing tunnels through a wall; the front door stays the edge of the world
  const n = Math.max(1, Math.ceil(Math.hypot(dx, dy) / .05)); let moved = 0
  for (let i = 0; i < n; i++) { const [x, y] = resolve(me.x + dx / n, me.y + dy / n); if (!free(x, y)) break; moved += Math.hypot(x - me.x, y - me.y); me.x = x; me.y = y }
  gait += moved; return moved
}
function goTo(room) {
  const [x, y, lx, ly] = START[room]; [me.x, me.y] = resolve(x, y); me.yaw = Math.atan2(-(lx - x), -(ly - y)); me.pitch = -.12; goal = null; setMode('walk'); wake()
}

// ---------------------------------------------------------------- view from above
const orbit = new OrbitControls(camera, renderer.domElement); orbit.enabled = false; orbit.enableDamping = false; orbit.maxPolarAngle = 1.25; orbit.minDistance = 5; orbit.maxDistance = 90; orbit.addEventListener('change', wake)
const tags = {}
for (const r of ROOMS) { const b = document.createElement('button'); b.className = 'tag'; b.textContent = r; b.onclick = () => goTo(r); $('#tags').append(b); tags[r] = b }
// from above, centre the flat between the clock and the room list
function frame() { const w = innerWidth, h = innerHeight; if (mode === 'top' && w > 720 && h > 560) camera.setViewOffset(w, h, -30, 0, w, h); else camera.clearViewOffset(); camera.updateProjectionMatrix() }
const winds = ['North', 'East', 'South', 'West'].map((n, i) => { const e = document.createElement('span'); e.className = 'wind' + (i ? '' : ' n'); e.textContent = n; $('#tags').append(e); return [i * 90, e] })
const pin = (e, x, y, z, m = -1e4) => { v3.set(x, y, z).project(camera); e.style.transform = `translate(-50%,-50%) translate(${Math.min(innerWidth - m, Math.max(m, (v3.x + 1) / 2 * innerWidth))}px,${(1 - v3.y) / 2 * innerHeight}px)` }
function compass() {                 // bearing b lies towards (-sin, cos)(b - face) on the plan; the dial shows what is up on the screen
  for (const [b, e] of winds) { const a = (b - face) * Math.PI / 180; pin(e, CX - Math.sin(a) * (HX + 2.3), 1.4, CY + Math.cos(a) * (HY + 2.4), 24) }
  $('#rose g').setAttribute('transform', `rotate(${-(face + 180 - orbit.getAzimuthalAngle() * 180 / Math.PI)} 50 50)`)
}
function setMode(m) {
  mode = m; const top = m === 'top'; document.body.classList.toggle('top', top); orbit.enabled = top; upper.forEach(o => { o.visible = !top }); outside.visible = !top; massing.forEach(o => { o.visible = !top }); shade(); $('#modeBtn').textContent = top ? 'Walk inside' : 'View from above'
  if (top) { orbit.target.set(CX, 0, CY); const k = BIG * Math.max(1.06, innerWidth > 720 && innerHeight > 560 ? 1.42 * innerHeight / (innerWidth - 580) : 1.42 / camera.aspect); camera.position.set(CX, 18.5 * k, CY + 4 * k); camera.fov = 45; orbit.update() } else camera.fov = innerWidth < innerHeight ? 78 : 64
  frame(); here = null; wake()
}

// ---------------------------------------------------------------- switches and the room list
const rows = {}
function flip(room, v = !on[room]) { on[room] = v; paint(); wake() }
function paint() {
  for (const r of ROOMS) { rows[r].sw.setAttribute('aria-checked', on[r]); tags[r].classList.toggle('on', on[r]); leds[r]?.color.set(on[r] ? 0xfff0d8 : 0xffa24a) }
  const b = $('#roomSwitch'), r = mode === 'walk' && inRoom(me.x, me.y); b.hidden = !r; if (r) { b.textContent = `${r}: ${on[r] ? 'turn off' : 'turn on'}`; b.dataset.room = r }
}
for (const r of ROOMS) {
  const li = document.createElement('li'), go = document.createElement('button'), sw = document.createElement('button')
  go.className = 'go'; go.textContent = r; go.onclick = () => { goTo(r); document.body.classList.remove('open') }
  sw.className = 'sw'; sw.setAttribute('role', 'switch'); sw.setAttribute('aria-label', `${r} lights`); sw.onclick = () => flip(r); li.append(go, sw); $('#rooms').append(li); rows[r] = { li, sw }
}
$('#allOn').onclick = () => ROOMS.forEach(r => flip(r, true)); $('#allOff').onclick = () => ROOMS.forEach(r => flip(r, false))
$('#modeBtn').onclick = () => { if (mode === 'top') { const r = inRoom(me.x, me.y); r ? setMode('walk') : goTo(S.entry) } else setMode('top'); paint() }
$('#roomSwitch').onclick = e => flip(e.currentTarget.dataset.room); $('#menuBtn').onclick = () => { document.body.classList.remove('clock'); const o = document.body.classList.toggle('open'); $('#menuBtn').setAttribute('aria-expanded', o) }

// ---------------------------------------------------------------- input
const cv = renderer.domElement, ray = new THREE.Raycaster(); let drag = null
const cast = e => { const b = cv.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2), camera); return ray.intersectObjects(pick.filter(o => mode === 'walk' || !upper.includes(o)), false)[0] }
const lampOf = h => h && (h.object.userData.kind === 'switch' || /^glow/.test(h.object.userData.name || '')) && h.distance < 6 ? h.object.userData.room : null
const acts = h => h && h.distance < 5 && h.object.userData.act
cv.addEventListener('pointerdown', e => { if (!drag) { drag = { id: e.pointerId, x: e.clientX, y: e.clientY, far: 0, t: performance.now() }; cv.setPointerCapture(e.pointerId) } })
cv.addEventListener('pointermove', e => {
  if (!drag || e.pointerId !== drag.id) { if (e.pointerType === 'mouse' && mode === 'walk' && !drag) { const h = cast(e); cv.style.cursor = lampOf(h) || acts(h) ? 'pointer' : 'grab' } return }
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; drag.far += Math.abs(dx) + Math.abs(dy)
  if (mode === 'walk' && drag.far > 4) { const k = .0042 * (e.pointerType === 'touch' ? 1.35 : 1); me.yaw += dx * k; me.pitch = Math.max(-1.25, Math.min(1.25, me.pitch + dy * k)); cv.style.cursor = 'grabbing'; wake() }
})
const up = e => {
  if (!drag || e.pointerId !== drag.id) return
  const d = drag; drag = null; cv.style.cursor = 'grab'
  if (e.type !== 'pointerup' || d.far > 6 || performance.now() - d.t > 500) return
  const h = cast(e); if (!h) return
  if (mode === 'top') { const r = inRoom(h.point.x, h.point.z); if (r) goTo(r); return }
  const r = lampOf(h); if (r) return flip(r)
  const act = acts(h); if (act) return act()
  if (h.point.y < .12) { goal = { x: h.point.x, y: h.point.z, still: 0 }; hint(); wake() }
}
cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up)
const nearDoor = () => { const d = S.doors.map(q => [Math.hypot(q.hinge[0] - me.x, q.hinge[1] - me.y), q.id]).sort((a, b) => a[0] - b[0])[0]; return d[0] < 1.6 ? () => use(d[1]) : null }
const MOVE = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']
addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey || /INPUT|SELECT/.test(e.target.tagName)) return
  if (MOVE.includes(e.code) && mode === 'walk') { keys.add(e.code); goal = null; e.preventDefault(); hint(); wake() }
  if (e.code === 'KeyE' && !e.repeat && mode === 'walk') { ray.setFromCamera(new THREE.Vector2(0, 0), camera); const f = acts(ray.intersectObjects(pick, false)[0]) || nearDoor(); f && f() }
  if (e.code === 'KeyL' && !e.repeat) { const r = inRoom(me.x, me.y); if (r && mode === 'walk') flip(r) }
})
addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => keys.clear())
const hint = () => $('#hint').classList.add('gone')
const pad = $('#stick'), nub = pad.firstElementChild; let pid = null
const padMove = e => { if (e.pointerId !== pid) return; const b = pad.getBoundingClientRect(); let x = (e.clientX - b.left - b.width / 2) / 44, y = (e.clientY - b.top - b.height / 2) / 44; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l } stick.x = x; stick.y = y; nub.style.transform = `translate(${x * 36}px,${y * 36}px)`; goal = null; hint(); wake() }
pad.addEventListener('pointerdown', e => { pid = e.pointerId; pad.setPointerCapture(pid); padMove(e) }); pad.addEventListener('pointermove', padMove)
for (const t of ['pointerup', 'pointercancel']) pad.addEventListener(t, () => { pid = null; stick.x = stick.y = 0; nub.style.transform = '' })
function size() { const w = innerWidth, h = innerHeight; renderer.setSize(w, h, false); { const k = renderer.getPixelRatio() / 3; under.getRenderTarget().setSize(Math.round(w * k), Math.round(h * k)) } camera.aspect = w / h; if (mode === 'walk') camera.fov = w < h ? 78 : 64; frame(); wake() }
addEventListener('resize', size)

// ---------------------------------------------------------------- the clock
for (const d of S.doors) if (d.rooms[0] && d.rooms[1]) gate[d.rooms.join('|')] = gate[[...d.rooms].reverse().join('|')] = moving[d.id]
const FACES = ['North', 'North-east', 'East', 'South-east', 'South', 'South-west', 'West', 'North-west'], keep = { get: k => { try { return localStorage.getItem('flat.' + k) } catch { return null } }, set: (k, v) => { try { localStorage.setItem('flat.' + k, v) } catch { } } }
const when = { y: 2026, m: 1, d: 1, h: 18 }; let face = +(keep.get('faces.' + S.title) ?? (S.faces.bearing ?? 180) + S.faces.off),   // bearing of the plan's lower edge
   playing = false, ex = 1.46, wasDark = null, slow = 0
const hm = h => { const t = Math.round(((h % 24) + 24) % 24 * 60) % 1440; return `${String(t / 60 | 0).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}` }
function placeNow() { const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: S.place?.zone || 'Asia/Kolkata', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(new Date()).map(q => [q.type, +q.value])); return { y: p.year, m: p.month, d: p.day, h: p.hour + p.minute / 60 } }
function setTime(o = {}, full = true) {
  Object.assign(when, o); const s = setDay(outside, sun, when, face), [up, down] = riseSet(when.y, when.m, when.d), dark = s.el < -1
  if ($('#auto').checked && wasDark !== null && dark !== wasDark) ROOMS.forEach(r => flip(r, dark))
  wasDark = dark; if (full) shade(); else wake()
  $('#time').value = Math.round(when.h * 60); $('#time').setAttribute('aria-valuetext', hm(when.h)); $('#now').textContent = hm(when.h); $('#chip').textContent = hm(when.h)
  $('#date').value = `${when.y}-${String(when.m).padStart(2, '0')}-${String(when.d).padStart(2, '0')}`; $('#rise').textContent = `Sunrise ${hm(up)}`; $('#set').textContent = `Sunset ${hm(down)}`
  const into = s.el > 0 && S.glass.some(g => g[5] * day.dir.x + g[6] * day.dir.z > .035)
  $('#sunny').textContent = s.el <= 0 ? 'The sun is below the horizon.' : `Sun in the ${FACES[Math.round(s.az / 45) % 8].toLowerCase()}, ${Math.round(s.el)}° high. ${into ? 'It reaches your windows.' : 'It is behind the building.'}`
}
// Like your own eyes: indoors by day the picture opens up, on the balcony it closes down. After dark it stays put.
function eyes() {
  if (mode === 'top' || !here) return day.exposure
  const A = D.avg[here], u = day.uDay.value, b = day.bounce[here].value; let l = (A.day[1] * u.y + b.y * .7) + A.own[1] * level[here].value * .8
  S.nb[here].forEach((n, i) => { l += (A.nb[i] || 0) * level[n].value * .6 })
  const w = day.uNight.value; return THREE.MathUtils.clamp(.64 / (l + .06), .5, S.types[here] === 'utility' ? 1.5 : 3.8) * (1 - w) + 1.46 * w
}
function clock(dt) { if (!playing) return; when.h += dt * .75; if (when.h >= 24) when.h -= 24; slow += dt; const f = slow > .05; if (f) slow = 0; setTime({}, f) }
FACES.forEach((n, i) => $('#face').add(new Option(n, i * 45))); $('#face').value = (face - S.faces.off + 720) % 360
document.title = `${S.title} walkthrough`; $('#nowBtn').textContent = `Now in ${PLACE.name}`; $('#facing').textContent = `${S.faces.room || 'Lower side of the plan'} faces`; $('#compassNote').hidden = S.faces.bearing != null
$('#time').oninput = e => { playing = false; $('#play').textContent = 'Play the day'; setTime({ h: +e.target.value / 60 }) }
$('#date').onchange = e => { const [y, m, d] = e.target.value.split('-').map(Number); if (y) setTime({ y, m, d }); else setTime() }
$('#face').onchange = e => { face = +e.target.value + S.faces.off; keep.set('faces.' + S.title, face); setTime() }
$('#nowBtn').onclick = () => { playing = false; $('#play').textContent = 'Play the day'; setTime(placeNow()) }
$('#play').onclick = () => { playing = !playing; $('#play').textContent = playing ? 'Stop' : 'Play the day'; wake() }
$('#chip').onclick = () => { const o = document.body.classList.toggle('clock'); $('#chip').setAttribute('aria-expanded', o); document.body.classList.remove('open') }

// ---------------------------------------------------------------- frame: draws only while something changes
const v3 = new THREE.Vector3()
function tick(dt) {
  if (mode === 'walk') {
    const k = c => keys.has(c) ? 1 : 0, turn = k('ArrowLeft') - k('ArrowRight'); if (turn) { me.yaw += turn * 1.7 * dt; wake() }
    let f = k('KeyW') + k('ArrowUp') - k('KeyS') - k('ArrowDown') - stick.y, s = k('KeyD') - k('KeyA') + stick.x; const l = Math.hypot(f, s)
    if (l > .05) { const q = SPEED * dt / Math.max(1, l), sn = Math.sin(me.yaw), cs = Math.cos(me.yaw); step((-sn * f + cs * s) * q, (-cs * f - sn * s) * q); wake() }
    else if (goal) {
      const dx = goal.x - me.x, dy = goal.y - me.y, r = Math.hypot(dx, dy), q = Math.min(r, SPEED * dt), m = r > .02 ? step(dx / r * q, dy / r * q) : 0
      goal.still = m < q * .25 ? goal.still + dt : 0; if (r < .05 || goal.still > .35) goal = null; wake()
    }
    const going = gait > seenGait && !still.matches ? 1 : 0; seenGait = gait; if (sway !== going) { sway += Math.sign(going - sway) * Math.min(Math.abs(going - sway), dt * 5); wake() }
    camera.position.set(me.x, EYE + Math.sin(gait * Math.PI * 2 / .68) * .009 * sway, me.y); camera.rotation.set(me.pitch, me.yaw, 0)
    const r = inRoom(me.x, me.y); if (r !== here && (r || here === null)) { here = r; for (const n of ROOMS) rows[n].li.classList.toggle('here', n === r); paint() }
  }
  for (const r of ROOMS) { const t = on[r] ? 1 : 0, l = level[r]; if (l.value !== t) { l.value += Math.sign(t - l.value) * Math.min(Math.abs(t - l.value), dt / .22); wake() } }
  for (const m of Object.values(moving)) if (m.t !== m.to) {
    const n = m.t + Math.sign(m.to - m.t) * Math.min(Math.abs(m.to - m.t), dt * m.speed)
    if (m.door && mode === 'walk') { const [a, b, c, e] = leafLine(m, n), ux = c - a, uy = e - b, u = Math.min(1, Math.max(0, ((me.x - a) * ux + (me.y - b) * uy) / (ux * ux + uy * uy))); if (Math.hypot(me.x - a - ux * u, me.y - b - uy * u) < R + .02) { wake(); continue } }   // it waits for you
    m.t = n; pose(m); shade()
  }
  clock(dt)
  const want = eyes(); if (Math.abs(ex - want) > .004) { ex += (want - ex) * Math.min(1, dt * 3.2); wake() }
  if (dirty > 0) {
    dirty--
    renderer.toneMappingExposure = ex
    for (const k in links) { const l = links[k], d = gate[l.a + '|' + l.b]; l.u.value = level[l.b].value * (d ? openness(d) : 1) }
    for (const [m, r, g] of glows) m.emissiveIntensity = g * level[r].value
    for (const [m, r] of mirrors) m.visible = mode === 'walk' && (here === r || S.nb[r].includes(here))
    reflectFloor(); renderer.render(scene, camera)
    if (mode === 'top') { for (const r of ROOMS) { const q = S.rooms[r][0]; pin(tags[r], (q[0] + q[2]) / 2, 1.6, (q[1] + q[3]) / 2) } compass() }
  }
}
let last = 0
load().then(async () => {
  size(); { const n = placeNow(); setTime({ ...n, h: 16.5 }) } goTo(S.entry); here = S.entry; ex = eyes(); use('Entrance', false); moving.Entrance.t = 1; pose(moving.Entrance); paint(); 
  // prepare every shader side by side, for the screen and for the floor's reflection, before the first picture
  camera.updateMatrixWorld(); const all = renderer.compileAsync(scene, camera); renderer.setRenderTarget(under.getRenderTarget()); const low = renderer.compileAsync(scene, camera); renderer.setRenderTarget(null); await all; await low
  tick(0); document.body.classList.add('ready')
  renderer.setAnimationLoop(t => { tick(Math.min(.05, (t - last) / 1000 || 0)); last = t })
  window.flat = { under, orbit, use, moving, openness, tellyOn, screens, setTime, when, day, sun, get face() { return face }, set face(v) { face = v; setTime() }, links, me, on, level, goTo, flip, setMode, step, free, resolve, inRoom, tick, renderer, camera, get goal() { return goal }, get mode() { return mode } }
}).catch(e => { console.error(e); $('#load').textContent = 'The flat could not be loaded. Try a recent version of Chrome, Safari or Edge.' })
