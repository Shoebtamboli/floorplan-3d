// How every surface looks, and how the baked light of all the switches is added up on it.
import * as THREE from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { day, makeOutside } from './daylight.js'
import { ROOMS, WARM, camera, level, packed, plan, renderer, scene, state, surroundings } from './setup.js'

export const textureLoader = new THREE.TextureLoader(),
  waits = []
function tex(src, { srgb = false, repeat = 0 } = {}) {
  let t
  waits.push(
    new Promise((ok, no) => {
      t = textureLoader.load(src, ok, undefined, no)
    }),
  )
  t.flipY = false
  if (srgb) t.colorSpace = THREE.SRGBColorSpace
  if (repeat) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping
    t.repeat.set(1 / repeat[0], 1 / repeat[1])
    t.anisotropy = 8
  }
  return t
}
for (const r in packed.avg)
  packed.avg[r].day = packed.avg[r].day.map(
    (v) => v * 0.6 * Math.max(packed.avg[r].day[1], 0.0025) ** -0.4 + 0.013,
  )
const lightMaps = {}
for (const r of ROOMS)
  if (packed.maps[r])
    lightMaps[r] = packed.maps[r].map((s) => {
      const t = tex(s)
      t.channel = 1
      t.generateMipmaps = false
      t.minFilter = THREE.LinearFilter
      return t
    })
const textures = Object.fromEntries(
  Object.entries(packed.tex).map(([k, v]) => [k, tex(v.src, { srgb: !v.normal, repeat: v.size })]),
)

// name: [colour (linear), roughness, metalness, texture]
const weave = (c) => [c, 0.95, 0, 'weave', 'linen_n']
const LOOK = {
  paint: [[0.82, 0.775, 0.695], 0.8],
  ceil: [[0.86, 0.85, 0.83], 0.9],
  ceiltrim: [[0.82, 0.81, 0.79], 0.5],
  ext: [[0.6, 0.57, 0.54], 0.9],
  white: [[0.82, 0.81, 0.79], 0.35],
  upvc: [[0.85, 0.85, 0.85], 0.4],
  black: [[0.02, 0.02, 0.022], 0.4],
  steel: [[0.62, 0.62, 0.63], 0.34, 0.45],
  brass: [[0.62, 0.43, 0.2], 0.3, 0.55],
  ceramic: [[0.88, 0.88, 0.87], 0.1],
  tv: [[0.006, 0.006, 0.008], 0.1],
  frost: [[0.55, 0.62, 0.66], 0.5],
  lacq: [[0.15, 0.155, 0.108], 0.38],
  shell: [[0.8, 0.755, 0.67], 0.42],
  clayp: [[0.46, 0.235, 0.14], 0.8],
  chalk: [[0.74, 0.69, 0.6], 0.85],
  clay: [[0.6, 0.4, 0.29], 0.92, 0, 'lime'],
  sage: [[0.43, 0.45, 0.34], 0.92, 0, 'lime'],
  sand: [[0.8, 0.7, 0.57], 0.92, 0, 'lime'],
  sheer: weave([0.78, 0.74, 0.67]),
  linen: weave([0.86, 0.82, 0.74]),
  olive: weave([0.165, 0.165, 0.105]),
  terra: weave([0.42, 0.175, 0.105]),
  ochre: weave([0.55, 0.34, 0.12]),
  flax: weave([0.6, 0.49, 0.355]),
  char: weave([0.09, 0.08, 0.07]),
  cream: [[0.86, 0.8, 0.7], 0.98, 0, 'boucle', 'boucle_n'],
  mush: [[0.52, 0.44, 0.35], 0.98, 0, 'boucle', 'boucle_n'],
  blue: weave([0.055, 0.11, 0.21]),
  taupe: weave([0.36, 0.31, 0.26]),
  brown: weave([0.1, 0.06, 0.04]),
  mustard: weave([0.55, 0.32, 0.06]),
  burg: weave([0.22, 0.035, 0.045]),
  grey: weave([0.42, 0.4, 0.37]),
  oak: [[1, 1, 1], 0.5, 0, 'oakl'],
}
for (const [k, r] of Object.entries({
  walnut: 0.42,
  oakl: 0.5,
  flute: 0.48,
  flutel: 0.5,
  cane: 0.7,
  trav: 0.38,
  slab: 0.14,
  terrazzo: 0.3,
  floor: 0.12,
  btile: 0.24,
  zellige: 0.1,
  wood: 0.36,
  deck: 0.65,
  rugc: 1,
  jute: 1,
}))
  LOOK[k] = [[1, 1, 1], r, 0, k]
for (let i = 1; i < 10; i++) LOOK['pic' + i] = [[1, 1, 1], 0.75, 0, 'pic' + i]

// ---------------------------------------------------------------- polished floors: the room is drawn once more, upside down and small, and the floor shows it blurred
export const GLOSS = { floor: [0.85, 0.8], terrazzo: [0.6, 1.5], wood: [0.5, 2.1] } // how strong, how blurred
export const under = new Reflector(new THREE.PlaneGeometry(1, 1), { clipBias: 0.002, multisample: 0 }),
  reflectionOn = { value: 0 },
  reflectionPicture = { value: under.getRenderTarget().texture },
  reflectionMatrix = { value: new THREE.Matrix4() },
  floors = []
under.rotation.x = -Math.PI / 2
under.updateMatrixWorld()
under.getRenderTarget().texture.generateMipmaps = true
under.getRenderTarget().texture.minFilter = THREE.LinearMipmapLinearFilter
const underInv = under.matrixWorld.clone().invert()
export function reflectFloor() {
  reflectionOn.value = 0
  if (state.mode !== 'walk') return
  const seen = mirrors.map(([m]) => m.visible)
  mirrors.forEach(([m]) => {
    m.visible = false
  })
  floors.forEach((f) => {
    f.visible = false
  })
  camera.updateMatrixWorld()
  under.onBeforeRender(renderer, scene, camera)
  reflectionMatrix.value.multiplyMatrices(under.material.uniforms.textureMatrix.value, underInv)
  mirrors.forEach(([m], i) => {
    m.visible = seen[i]
  })
  floors.forEach((f) => {
    f.visible = true
  })
  reflectionOn.value = 1
}

// light a material: baked maps where the room has them, else the room's average light shaded by direction
export const links = {},
  gate = {} // light that room a gets from room b = b's level x how far the door between them is open
const link = (a, b) => {
  const k = a + '<' + b
  return (links[k] ||= { a, b, u: { value: level[b].value } }).u
}
export function lit(m, room, baked) {
  const nb = [...(plan.nb[room] || [])],
    M = packed.max[room],
    u = { uOwn: level[room] || { value: 0 }, uWarm: { value: WARM } }
  while (nb.length < (baked ? Math.ceil(nb.length / 3) * 3 : 6)) nb.push(null) // same count, same shader
  nb.forEach((n, i) => {
    u['uL' + i] = n ? link(room, n) : { value: 0 }
  })
  u.uDay = day.uDay
  u.uNight = day.uNight
  u.uBounce = day.bounce[room] || { value: new THREE.Vector3() }
  if (baked) {
    m.lightMap = lightMaps[room][0]
    lightMaps[room].slice(1).forEach((t, i) => {
      u['uM' + i] = { value: t }
    })
  }
  // the room's figures go in as values, not as code: rooms then share one shader, and the page starts quickly
  const A = packed.avg[room] || { night: [0.02, 0.03, 0.06], own: [0, 0, 0], day: [0.1, 0.11, 0.12], nb: [] },
    V = (a) => ({ value: new THREE.Vector3(...a) }),
    six = (a) => ({ value: Array.from({ length: 6 }, (_, i) => a[i] || 0) })
  if (baked) Object.assign(u, { uMx: V([M.night, M.day, M.own]), uMb: six(M.nb) })
  else Object.assign(u, { uAn: V(A.night), uAo: V(A.own), uAd: V(A.day), uAb: six(A.nb) })
  const gl = GLOSS[m.name]
  if (gl) Object.assign(u, { uRf: reflectionOn, uRfT: reflectionPicture, uRfM: reflectionMatrix })
  m.envMap = surroundings
  m.dithering = true
  m.shadowSide = THREE.DoubleSide
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    const f = (v) => Number(v).toFixed(4),
      cube = (s) => `(${s})*(${s})*(${s})`
    let head = 'uniform float uOwn,uNight; uniform vec3 uWarm,uDay,uBounce;\n',
      sum
    nb.forEach((_, i) => {
      head += `uniform float uL${i};\n`
    })
    if (baked) {
      head += 'uniform vec3 uMx; uniform float uMb[6];\n'
      lightMaps[room].slice(1).forEach((_, i) => {
        head += `uniform sampler2D uM${i};\n`
      })
      sum = `vec3 k0=texture2D(lightMap,vLightMapUv).rgb; vec3 li=${cube('k0')}*uMx.x*uNight; vec3 kd=texture2D(uM${lightMaps[room].length - 2},vLightMapUv).rgb; kd=${cube('kd')}*uMx.y; kd=kd*.6*pow(max(kd.g,.0025),-.4)+.013; li+=kd*uDay+uBounce*smoothstep(0.,.16,kd.g); vec3 k1=texture2D(uM0,vLightMapUv).rgb; li+=${cube('k1')}*uMx.z*uOwn;`
      for (let i = 0; i < nb.length; i += 3) {
        sum += `vec3 n${i}=texture2D(uM${1 + i / 3},vLightMapUv).rgb; n${i}=${cube('n' + i)};`
        for (let j = i; j < Math.min(i + 3, nb.length); j++)
          sum += `li+=uWarm*n${i}.${'rgb'[j - i]}*uMb[${j}]*uL${j};`
      }
    } else {
      head += 'uniform vec3 uAn,uAo,uAd; uniform float uAb[6];\n'
      sum =
        `vec3 li=uAn*uNight+uAo*uOwn+uAd*uDay+uBounce*.7;` +
        nb.map((_, j) => `li+=uWarm*uAb[${j}]*uL${j};`).join('') +
        (m.name === 'sheer' ? 'li+=uDay*.10+uBounce*.6;' : '') +
        'li*=.75+.45*inverseTransformDirection(geometryNormal,viewMatrix).y;'
    }
    sh.fragmentShader =
      head +
      sh.fragmentShader.replace(
        '#include <lights_fragment_maps>',
        `${sum}\n irradiance+=li*PI;\n radiance+=getIBLRadiance(geometryViewDir,geometryNormal,material.roughness)*(.015+min(dot(li,vec3(.33)),1.2)*.34)${gl ? '*(1.-uRf)' : ''};${
          gl
            ? `
 vec2 rp=vRf.xy/vRf.w; vec3 rc=textureLod(uRfT,rp,${f(gl[1])}).rgb*.4; for(int i=0;i<4;i++){ float an=float(i)*1.5708+.6; rc+=textureLod(uRfT,rp+vec2(cos(an),sin(an))*${f(gl[1] * 0.0022)},${f(gl[1] + 0.6)}).rgb*.15; } reflectedLight.indirectSpecular+=uRf*min(rc,vec3(3.))*(.04+.96*pow(1.-saturate(dot(geometryNormal,geometryViewDir)),5.))*${f(gl[0])};`
            : ''
        }`,
      )
    if (gl) {
      sh.fragmentShader = 'uniform float uRf; uniform sampler2D uRfT; varying vec4 vRf;\n' + sh.fragmentShader
      sh.vertexShader =
        'uniform mat4 uRfM; varying vec4 vRf;\n' +
        sh.vertexShader.replace(
          '#include <project_vertex>',
          '#include <project_vertex>\n vRf=uRfM*modelMatrix*vec4(transformed,1.);',
        )
    }
  }
  m.customProgramCacheKey = () => [nb.length, baked, gl || '', m.name === 'sheer'].join()
  return m
}
export const cache = {}
export function dress(name, room, baked) {
  if (name === 'steel' || name === 'brass') baked = false // the baker sees no diffuse light on metal: use the room's average
  const key = name + '|' + room + baked
  if (cache[key]) return cache[key]
  if (name.startsWith('glow ')) {
    const [, kind, ...r] = name.split(' '),
      src = r.join(' '),
      g = { disc: 14, shade: 2.6, strip: 9, globe: 3.4, cove: 5, halo: 5 }[kind]
    const m = lit(
      new THREE.MeshStandardMaterial({
        color: new THREE.Color(0.85, 0.8, 0.72),
        roughness: 0.6,
        emissive: WARM,
        emissiveIntensity: 0,
      }),
      room,
      baked,
    )
    m.name = name
    glows.push([m, src, g])
    return (cache[key] = m)
  }
  if (name === 'glass' || name === 'rail')
    return (cache[key] = new THREE.MeshStandardMaterial({
      name,
      color: name === 'rail' ? 0x9fc9be : 0xffffff,
      transparent: true,
      opacity: name === 'rail' ? 0.13 : 0.06,
      roughness: 0.03,
      envMap: surroundings,
      envMapIntensity: 0.25,
      depthWrite: false,
    }))
  const [c, ro, me = 0, t, cl] = LOOK[name] || [[0.5, 0.5, 0.5], 0.6]
  const m = new THREE.MeshStandardMaterial({
    name,
    color: new THREE.Color(...c),
    roughness: ro,
    metalness: me,
    map: t ? textures[t] : null,
  })
  if (cl) {
    m.normalMap = textures[cl]
    m.normalScale.setScalar(cl === 'boucle_n' ? 0.7 : 0.35)
  }
  if (/^(sheer|paint|flax)$/.test(name)) m.side = THREE.DoubleSide
  return (cache[key] = lit(m, room, baked))
}
export const glows = [],
  upper = [],
  leds = {},
  mirrors = [],
  pick = [],
  outside = makeOutside(plan),
  flatGroup = new THREE.Group(),
  moving = {},
  screens = {}
scene.add(flatGroup, outside)
