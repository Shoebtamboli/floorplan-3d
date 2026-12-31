// The tower: walls, glass with rooms behind it, palms. All in the metres of the town, see town.js.
import * as THREE from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { day } from '../daylight.js'
import { bumps, picture } from '../house/textures.js'
import { outside } from '../outside.js'
import { packed } from '../setup.js'
import { GROUND, TO_SCREEN, copies, material, everywhere, mesh, nearTrees, tower, uniforms } from '../town.js'
import { bytesOfText } from '../unpack.js'

/** x along the front, y away from the road, z up -> the town */
const place = (x, y, z) => [-x, GROUND + z, y]

// ---------------------------------------------------------------- what changes

export const evening = { value: 0 } // 0 all lamps out, 1 on
/** The floor you point at and the one before: from, to (heights), how strongly, in which tower (x in the town). */
export const glow = [{ value: new THREE.Vector4() }, { value: new THREE.Vector4() }]
/** Half of what belongs to one tower of the row. */
const HALF = tower?.row.length > 1 ? Math.abs(tower.row[1].x - tower.row[0].x) / 2 : 99
export const LAMP = new THREE.Color(1, 0.62, 0.3)
const sky = { value: new THREE.Vector3() }

// ---------------------------------------------------------------- walls

const LOOK = {
  taupe: { color: '#857d7c', bump: ['plaster', 1.5, 1.5, 0.3] },
  white: { color: '#eceae6', bump: ['plaster', 2, 2, 0.15] },
  cream: { color: '#d9d2c7', bump: ['plaster', 1.5, 1.5, 0.3] },
  dark: { color: '#574c46' },
  stone: { color: '#8d7a69', bump: ['plaster', 1.2, 1.2, 0.6] },
  wood: { map: ['slats', 0.9, 0.9], roughness: 0.55 },
  grey: { color: '#8a8480', bump: ['plaster', 1.2, 1.2, 0.4] },
  panel: { color: '#8fa3ab', roughness: 0.25 },
  floor: { color: '#b0a698' },
  planter: { color: '#7d766e' },
  screen: { color: '#cfc9c0' },
  frame: { color: '#3a3836', roughness: 0.45 },
  mullion: { color: '#6f7b82', roughness: 0.4, metalness: 0.3 },
  rail: { color: '#c9cdd0', roughness: 0.35, metalness: 0.4 },
  kerb: { color: '#bdb8ae' },
  hedge: { map: ['grass', 0.8, 0.8], bump: ['asphaltGrain', 0.4, 0.4, 4] },
  lawn: { map: ['grass', 3, 3], bump: ['asphaltGrain', 0.7, 0.7, 2] },
  paving: { map: ['paving', 1.6, 1.6], roughness: 0.75 },
  mosaic: { color: '#e9e6df', roughness: 0.35 },
  tiles: { color: '#d8d2c8', roughness: 0.5 },
  play: { color: '#3f86c4', roughness: 0.8 },
  rubber: { color: '#c4703c', roughness: 0.8 },
  deck: { map: ['slats', 0.8, 0.8], roughness: 0.6 },
  pergola: { color: '#95593b', roughness: 0.6 },
  lime: { color: '#93a83a', roughness: 0.4 },
  red: { color: '#c23a2b', roughness: 0.45 },
  sun: { color: '#e8b93a', roughness: 0.45 },
  glow: { color: '#fff1d6', emissive: '#ffd9a0' },
}

const GLOW = `
  uniform vec4 glowA, glowB;
  uniform vec3 lampColour;
  uniform float evening;
  /** The floor you point at: a little light all over, much on the bands below and above it. */
  float glowing(vec3 at, vec4 floor_) {
    if (floor_.z < .001 || abs(at.x - floor_.w) > ${HALF.toFixed(2)}) return 0.;
    float high = at.y - (${GROUND.toFixed(1)});
    float inside = smoothstep(floor_.x - .46, floor_.x - .40, high) * (1. - smoothstep(floor_.y + .10, floor_.y + .16, high));
    float band = 1. - smoothstep(.0, .12, min(abs(high - floor_.x + .15), abs(high - floor_.y + .15)) - .26);
    return floor_.z * inside * (.24 + .68 * band);
  }
`

const shared = { glowA: glow[0], glowB: glow[1], lampColour: { value: LAMP }, evening, sky }
Object.assign(uniforms, shared) // for the glass, which is made like the town

const lamps = [] // surfaces that shine in the evening
const NO_GLOW = /lawn|paving|mosaic|hedge|kerb|tiles|play|rubber|deck|pergola|lime|red|sun|glow/

function wall(name, light, peak) {
  const { map, bump, ...rest } = LOOK[name]
  const made = new THREE.MeshStandardMaterial({ roughness: 0.88, metalness: 0, ...rest, aoMap: light })
  made.shadowSide = THREE.DoubleSide
  if (map) made.map = picture(...map)
  if (bump) {
    made.bumpMap = bumps(...bump.slice(0, 3))
    made.bumpScale = bump[3]
  }
  made.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, shared, { lampPeak: { value: peak } })
    shader.vertexShader = `varying vec3 inTown;\n${shader.vertexShader}`.replace('#include <begin_vertex>', `#include <begin_vertex>
      inTown = position;
      #ifdef USE_INSTANCING
      inTown = (instanceMatrix * vec4(position, 1.)).xyz;
      #endif`)
    shader.fragmentShader = `varying vec3 inTown; uniform vec3 sky; uniform float lampPeak; ${GLOW}\n${shader.fragmentShader}`
      .replace(
        '#include <color_fragment>',
        name !== 'mosaic'
          ? '#include <color_fragment>'
          : `#include <color_fragment>
        { // black and white stripes that turn from field to field, as at the entrance in the brochure
          vec2 field = floor(inTown.xz / 1.1), f = fract(inTown.xz / 1.1);
          float across = mod(field.x + field.y, 2.) < .5 ? f.x : f.y;
          float soft = fwidth(inTown.x + inTown.z) * 4.;
          float stripe = smoothstep(.5 - soft, .5 + soft, abs(fract(across * 4.) - .5) * 2.);
          diffuseColor.rgb *= mix(vec3(.08), vec3(1.), mix(stripe, .5, clamp(soft, 0., 1.)));
        }`,
      )
      .replace(
        '#include <aomap_fragment>',
        `vec2 soft = texture2D(aoMap, vAoMapUv).rg;
        soft *= soft;
        // the open sky, a little sun from the ground, and in the evening the lamps
        reflectedLight.indirectDiffuse = diffuseColor.rgb * (sky * (soft.r + .06) + lampColour * soft.g * lampPeak * evening * 3.4);
        reflectedLight.indirectSpecular *= soft.r;`,
      )
      .replace(
        '#include <opaque_fragment>',
        `float light = glowing(inTown, glowA) + glowing(inTown, glowB);
        ${NO_GLOW.test(name) ? '' : 'outgoingLight = mix(outgoingLight, vec3(1.25, .62, .13), light);'}
        #include <opaque_fragment>`,
      )
  }
  if (name === 'glow') lamps.push(made)
  made.customProgramCacheKey = () => `tower ${name === 'mosaic'} ${NO_GLOW.test(name)} ${peak}`
  return made
}

/** Flat four-cornered pieces, textured in metres. */
function shapeOf({ p, l }) {
  const corners = new Float32Array(bytesOfText(p).buffer)
  const pieces = corners.length / 12
  const position = new Float32Array(pieces * 12)
  const normal = new Float32Array(pieces * 12)
  const uv = new Float32Array(pieces * 8)
  const index = new Uint32Array(pieces * 6)
  const [a, b, n] = [0, 0, 0].map(() => new THREE.Vector3())
  for (let i = 0; i < pieces; i++) {
    for (let k = 0; k < 4; k++) position.set(place(...corners.subarray(i * 12 + k * 3, i * 12 + k * 3 + 3)), i * 12 + k * 3)
    const at = (k) => position.subarray(i * 12 + k * 3, i * 12 + k * 3 + 3)
    const [x, y, z] = at(0)
    a.set(...at(1)).sub(n.set(x, y, z))
    b.set(...at(3)).sub(n)
    n.crossVectors(a, b).normalize()
    for (let k = 0; k < 4; k++) {
      const [px, py, pz] = at(k)
      normal.set([n.x, n.y, n.z], i * 12 + k * 3)
      uv.set(Math.abs(n.y) > 0.7 ? [px, pz] : [Math.abs(n.x) > Math.abs(n.z) ? pz : px, py], i * 8 + k * 2)
    }
    index.set([0, 1, 2, 0, 2, 3].map((k) => i * 4 + k), i * 6) // prettier-ignore
  }
  const shape = new THREE.BufferGeometry()
  shape.setAttribute('position', new THREE.BufferAttribute(position, 3))
  shape.setAttribute('normal', new THREE.BufferAttribute(normal, 3))
  shape.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
  shape.setAttribute('uv1', new THREE.BufferAttribute(new Uint16Array(bytesOfText(l).buffer), 2, true))
  shape.setIndex(new THREE.BufferAttribute(index, 1))
  return shape
}

async function lightMap(source) {
  const image = new Image()
  image.src = source
  await image.decode()
  const map = new THREE.Texture(image)
  map.channel = 1
  map.generateMipmaps = false
  map.minFilter = THREE.LinearFilter
  map.needsUpdate = true
  return map
}

// ---------------------------------------------------------------- windows

// No room is built: the shader follows the look through the glass to the walls of a room that is not there.
const windowMaterial = () => material(
  `attribute vec3 start; attribute vec4 span; attribute vec4 what; attribute float level;
   varying vec2 inside; varying vec4 size, room; varying vec3 along; varying float high;`,
  `at = start + vec3(span.x, 0., span.y) * span.z * position.x + vec3(0., span.w * position.y, 0.);
   inside = position.xy * span.zw; size = span; room = what; along = vec3(span.x, 0., span.y); high = level;`,
  `
  uniform vec4 glowA, glowB;
  uniform vec3 lampColour;
  uniform float evening;
  float chance(float n) { return hash(vec2(room.x * 91.7, n * 17.3)); }
  float isOn(vec4 floor_) { return floor_.z * step(floor_.x - .05, high) * step(high, floor_.y - .3) * step(abs(at.x - floor_.w), ${HALF.toFixed(2)}); }

  void main() {
    vec3 sun = toTown(sunDirection);
    vec3 inwards = vec3(along.z, 0., -along.x);
    vec3 view = normalize(at - seenFrom);
    vec3 look = vec3(dot(view, along), view.y, dot(view, inwards));
    look.z = max(look.z, 1e-3);
    float kind = room.y, deep = room.z, sill = room.w;

    // the room: from the left wall to the right one, from the floor to the ceiling, to the back wall
    float beside = kind < .5 ? 1. : kind < 1.5 ? .5 : kind < 2.5 ? .1 : .3;
    vec3 low = vec3(-beside * (.4 + chance(1.)), -sill, 0.), top = vec3(size.z + beside * (.4 + chance(2.)), size.w + .12, deep);
    vec3 from = vec3(inside, 0.);
    vec3 far = (mix(low, top, step(0., look)) - from) / (look + sign(look) * 1e-5);
    float way = min(far.x, min(far.y, far.z));
    vec3 hit = from + look * way;

    vec3 paints[4];
    paints[0] = vec3(.80, .74, .66); paints[1] = vec3(.72, .62, .50); paints[2] = vec3(.60, .60, .55); paints[3] = vec3(.78, .70, .64);
    vec3 paint = paints[int(chance(3.) * 3.99)];
    vec3 surface = paint;
    bool isBack = way == far.z;
    if (way == far.y) surface = look.y > 0. ? vec3(.86) : mix(vec3(.42, .29, .19), vec3(.62, .57, .50), step(.5, chance(4.)));
    else if (isBack) {
      vec2 middle = vec2(mix(low.x, top.x, .3 + .4 * chance(5.)), 1.5 - sill);
      vec2 frame_ = abs(hit.xy - middle) - vec2(.35 + .4 * chance(6.), .32);
      if (max(frame_.x, frame_.y) < 0.) surface = mix(vec3(.55, .25, .14), vec3(.16, .24, .30), chance(7.)) * (.7 + .6 * noise(hit.xy * 5.));
      else if (chance(8.) > .55 && hit.x > top.x - 1.3) surface = vec3(.36, .23, .14) * (.8 + .3 * step(.04, fract(hit.x * 1.6)));
    }
    if (kind > 4.5) surface = isBack ? vec3(.62, .42, .22) * (.75 + .35 * step(.06, fract(hit.x * 1.4))) : surface;

    // a bed, a sofa: something dark at half depth, up to the hip
    float half_ = (deep * .42 - from.z) / look.z;
    vec3 there = from + look * half_;
    float wide = .28 + .2 * chance(9.);
    if (kind < 2.5 && half_ < way && there.y < .55 - sill + .3 * step(.5, chance(10.)) && abs(there.x / size.z - .5) < wide) {
      surface = mix(vec3(.30, .26, .23), vec3(.55, .52, .48), chance(11.));
      hit = there;
    }

    // lamps
    float asked = max(isOn(glowA), isOn(glowB));
    float share = kind < 2.5 ? .60 : kind < 3.5 ? .35 : 1.;
    float on = max(smoothstep(0., .5, evening) * step(1. - share, chance(12.)), asked) * mix(2.3, 1.15, night);
    vec3 lampAt = vec3(mix(low.x, top.x, .5), 2.15 - sill, deep * .5);
    float near = distance(hit, lampAt);
    vec3 warm = mix(lampColour, vec3(1., .80, .58), .35 + .4 * chance(13.));
    vec3 color = surface * warm * (.30 + 1.5 / (1. + near * near * .55)) * on * (.75 + .5 * chance(14.));
    float past = length(cross(lampAt - from, normalize(look)));
    color += warm * on * 2.2 * smoothstep(.16, .10, past) * step(kind, 2.5);
    color += surface * skyLight * .055 * exp(-hit.z * .55); // the day from outside

    // curtains on both sides, sometimes closed
    if (kind < 2.5) {
      float c = (inside.x + look.x / look.z * .16) / size.z;
      float drawn = chance(15.) > .84 ? .52 : .10 + .16 * chance(16.);
      float cloth = max(1. - smoothstep(drawn - .01, drawn + .01, c), smoothstep(1. - drawn - .01, 1. - drawn + .01, c));
      float folds = .72 + .28 * sin(c * size.z * 34. + 3. * sin(c * 9.));
      vec3 sheer = vec3(.80, .74, .64) * folds;
      color = mix(color, sheer * (warm * on * .62 + skyLight * .05), cloth * .82);
    }
    if (kind > 2.5 && kind < 3.5) color = vec3(.75, .72, .66) * (warm * on * .8 + skyLight * .035); // frosted

    // the glass itself: the sky in it, more the flatter you look
    float facing = clamp(dot(view, inwards), 0., 1.);
    float mirror = .07 + .75 * pow(1. - facing, 4.) + (kind > 1.5 && kind < 2.5 ? .10 : 0.);
    vec3 back = reflect(view, normalize(-inwards + (vec3(chance(17.), chance(18.), chance(19.)) - .5) * .02));
    vec3 outside_ = mix(skyLight * vec3(.040, .044, .036), skyTowards(back, sun), smoothstep(-.06, .10, back.y));
    outside_ += sunColour * .35 * smoothstep(.985, .998, dot(back, sun));
    color = mix(color, outside_, min(mirror, .9));
    color = mix(color, vec3(1.25, .62, .13), asked * .22);
    gl_FragColor = vec4(withHaze(color), 1.);
    ${TO_SCREEN}
  }
`,
  { side: THREE.DoubleSide },
)

function windows() {
  const start = []
  const span = []
  const what = []
  const level = []
  const all = [...tower.row.flatMap(({ x: shift }) => tower.panes.map(([ax, ay, bx, ...rest]) => [ax + shift, ay, bx + shift, ...rest])), ...tower.site.panes]
  all.forEach(([ax, ay, bx, by, z0, z1, floor, kind, deep], i) => {
    const [x, y, z] = place(ax, ay, z0)
    const [x1, , z2] = place(bx, by, z0)
    const wide = Math.hypot(x1 - x, z2 - z)
    const base = floor ? tower.levels[floor - 1].z[0] : 0
    start.push(x, y, z)
    span.push((x1 - x) / wide, (z2 - z) / wide, wide, z1 - z0)
    what.push((i * 0.618) % 1, kind, deep, z0 - base)
    level.push(floor ? base : -9)
  })
  const field = new THREE.PlaneGeometry(1, 1).translate(0.5, 0.5, 0)
  return mesh(copies(field, level.length, { start: [3, start], span: [4, span], what: [4, what], level: [1, level] }), windowMaterial())
}

const railingMaterial = () => material(
  'varying float tall;',
  'at = position; tall = uv.y;',
  `
  uniform vec3 lampColour;
  uniform float evening;
  void main() {
    vec3 sun = toTown(sunDirection);
    vec3 view = normalize(at - seenFrom);
    vec3 normal = normalize(cross(dFdx(at), dFdy(at)));
    if (dot(normal, view) > 0.) normal = -normal;
    vec3 back = reflect(view, normal);
    float mirror = .08 + .6 * pow(1. - abs(dot(view, normal)), 4.);
    vec3 milk = vec3(.72, .80, .80) * (skyLight * .085 + sunColour * .10 * max(dot(normal, sun), 0.) + lampColour * evening * .22);
    vec3 color = mix(milk, skyTowards(vec3(back.x, abs(back.y), back.z), sun), mirror);
    gl_FragColor = vec4(withHaze(color), .42 + .4 * mirror);
    ${TO_SCREEN}
  }
`,
  { transparent: true, depthWrite: false, side: THREE.DoubleSide },
)

function railings() {
  const all = [...tower.row.flatMap(({ x: shift }) => tower.rails.map(([ax, ay, bx, ...rest]) => [ax + shift, ay, bx + shift, ...rest])), ...tower.site.rails]
  const parts = all.map(([ax, ay, bx, by, z0, z1]) => {
    const [a, b, c, d] = [place(ax, ay, z0), place(bx, by, z0), place(bx, by, z1), place(ax, ay, z1)]
    const pane = new THREE.BufferGeometry()
    pane.setAttribute('position', new THREE.Float32BufferAttribute([...a, ...b, ...c, ...a, ...c, ...d], 3))
    pane.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1], 2))
    return pane
  })
  const made = mesh(mergeGeometries(parts), railingMaterial())
  made.renderOrder = 1
  return made
}

// ---------------------------------------------------------------- palms

/** One metre tall up to the crown. */
function palmShape() {
  let seed = 5
  const next = () => ((seed = (seed * 16807) % 2147483647) / 2147483647)
  const position = []
  const colour = []
  const corner = (p, c) => {
    position.push(p.x, p.y, p.z)
    colour.push(...c)
  }
  const trunk = new THREE.CylinderGeometry(0.028, 0.045, 1, 9, 14, true).translate(0, 0.5, 0).toNonIndexed()
  const t = trunk.attributes.position
  for (let i = 0; i < t.count; i++) {
    const y = t.getY(i)
    const ring = 1 + 0.14 * (Math.round(y * 14) % 2)
    corner(new THREE.Vector3(t.getX(i) * ring + Math.sin(y * 2) * 0.02, y, t.getZ(i) * ring), [0.2, 0.15, 0.1])
  }
  const FRONDS = 30
  for (let i = 0; i < FRONDS; i++) {
    const angle = i * 2.39996
    const up = 1.15 - (i / FRONDS) * 1.5 // the young ones stand up, the old ones hang
    const long = 0.4 + 0.16 * next()
    const out = new THREE.Vector3(Math.cos(angle), 0, Math.sin(angle))
    const across = new THREE.Vector3(-out.z, 0, out.x)
    const at = (s) =>
      out.clone().multiplyScalar(long * s * Math.cos(up * (1 - s * 0.5))).add(new THREE.Vector3(0, 1 + long * (Math.sin(up) * s - 0.62 * s * s), 0))
    const PAIRS = 24
    for (let k = 1; k <= PAIRS; k++) {
      const s = k / PAIRS
      const [root, tipward] = [at(s), at(Math.min(1, s + 0.05)).sub(at(s - 0.03)).normalize()]
      const size = 0.17 * Math.sin(Math.PI * Math.min(0.97, 0.18 + s * 0.8)) + 0.02
      for (const side of [-1, 1]) {
        const tip = root.clone().addScaledVector(across, side * size * 0.8).addScaledVector(tipward, size * 0.65).add(new THREE.Vector3(0, -size * (0.25 + 0.3 * next()), 0))
        const wide = root.clone().addScaledVector(tipward, 0.022)
        const shade = 0.75 + 0.5 * next()
        const c = [0.1 * shade, 0.17 * shade, 0.035 * shade]
        corner(root, c), corner(wide, c), corner(tip, [c[0] * 1.5, c[1] * 1.35, c[2]])
      }
    }
  }
  const shape = new THREE.BufferGeometry()
  shape.setAttribute('position', new THREE.Float32BufferAttribute(position, 3))
  shape.setAttribute('color', new THREE.Float32BufferAttribute(colour, 3))
  shape.computeVertexNormals()
  return shape
}

function palms() {
  const look = new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.6 })
  look.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, shared)
    shader.fragmentShader = `uniform vec3 sky, lampColour; uniform float evening;\n${shader.fragmentShader}`.replace(
      '#include <aomap_fragment>',
      'reflectedLight.indirectDiffuse = diffuseColor.rgb * (sky * .75 + lampColour * evening * .8);',
    )
  }
  const all = everywhere('palms')
  const made = new THREE.InstancedMesh(palmShape(), look, all.length)
  const spot = new THREE.Object3D()
  all.forEach(([x, y, z, tall], i) => {
    spot.position.set(...place(x, y, z))
    spot.rotation.y = i * 1.7
    spot.scale.setScalar(tall * 0.8)
    spot.updateMatrix()
    made.setMatrixAt(i, spot.matrix)
  })
  made.castShadow = made.receiveShadow = true
  made.frustumCulled = false
  return made
}

// ---------------------------------------------------------------- trees with leaves, for those close by

function leafyTree() {
  let seed = 11
  const next = () => ((seed = (seed * 16807) % 2147483647) / 2147483647)
  const position = []
  const normal = []
  const colour = []
  const trunk = new THREE.CylinderGeometry(0.035, 0.07, 1.25, 7, 1, true).translate(0, 0.62, 0).toNonIndexed()
  position.push(...trunk.attributes.position.array)
  normal.push(...trunk.attributes.normal.array)
  for (let i = 0; i < trunk.attributes.position.count; i++) colour.push(0.16, 0.12, 0.09, 0)
  const balls = Array.from({ length: 15 }, (_, i) => {
    const [a, r] = [i * 2.4, i ? 0.35 + 0.3 * next() : 0]
    return [new THREE.Vector3(Math.cos(a) * r, 1.55 + (next() - 0.4) * 0.85, Math.sin(a) * r), 0.3 + 0.22 * next()]
  })
  const [way, up, side, tip] = [0, 0, 0, 0].map(() => new THREE.Vector3())
  const LEAF = packed.around || tower.row.length > 1 ? 1.5 : 1 // fewer and larger ones, seen from a window or for many trees
  for (let i = 0; i < 2600 / LEAF ** 2; i++) {
    const [middle, radius] = balls[i % balls.length]
    way.set(next() - 0.5, next() - 0.5, next() - 0.5).normalize()
    const far = radius * (0.6 + 0.4 * Math.cbrt(next()))
    const at = middle.clone().addScaledVector(way, far)
    up.set(next() - 0.5, next() - 0.2, next() - 0.5).normalize()
    side.crossVectors(up, way).normalize()
    const size = (0.05 + 0.045 * next()) * LEAF
    tip.copy(at).addScaledVector(up, size * 1.5)
    const corners = [at, at.clone().addScaledVector(up, size * 0.7).addScaledVector(side, size * 0.45), tip, at.clone().addScaledVector(up, size * 0.7).addScaledVector(side, -size * 0.45)]
    // light falls on the crown as a whole, not on every leaf on its own; deep inside it is dark
    const out = at.clone().sub(new THREE.Vector3(0, 1.35, 0)).normalize().multiplyScalar(1.2).add(way).normalize()
    const shade = (0.45 + 0.55 * (far / radius) ** 3) * (0.62 + 0.3 * at.y - 0.12) * (0.7 + 0.6 * next())
    for (const k of [0, 1, 2, 0, 2, 3]) {
      position.push(...corners[k])
      normal.push(...out)
      colour.push(shade, shade, shade, 1)
    }
  }
  const shape = new THREE.BufferGeometry()
  shape.setAttribute('position', new THREE.Float32BufferAttribute(position, 3))
  shape.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3))
  shape.setAttribute('shade', new THREE.Float32BufferAttribute(colour, 4))
  return shape
}

const LEAVES = [[0.105, 0.17, 0.04], [0.5, 0.06, 0.035], [0.52, 0.12, 0.2]] // green, flame red, pink

function trees() {
  const all = [...everywhere('trees'), ...nearTrees]
  const look = new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.75 })
  look.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, shared)
    shader.vertexShader = `attribute vec4 shade; varying vec4 leaf;\n${shader.vertexShader}`.replace('#include <begin_vertex>', '#include <begin_vertex>\nleaf = shade;')
    shader.fragmentShader = `varying vec4 leaf; uniform vec3 sky, lampColour; uniform float evening;\n${shader.fragmentShader}`
      .replace('#include <color_fragment>', 'diffuseColor.rgb = leaf.a > .5 ? vColor.rgb * leaf.r : leaf.rgb;')
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);')
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse = diffuseColor.rgb * (sky * .8 + lampColour * evening * .22);')
  }
  const made = new THREE.InstancedMesh(leafyTree(), look, all.length)
  const spot = new THREE.Object3D()
  const colour = new THREE.Color()
  all.forEach(([x, y, radius, kind], i) => {
    spot.position.set(...place(x, y, 0))
    spot.rotation.y = i * 2.1
    spot.scale.set(radius, radius * (0.95 + 0.25 * Math.sin(i * 5)), radius)
    spot.updateMatrix()
    made.setMatrixAt(i, spot.matrix)
    const [r, g, b] = LEAVES[kind]
    const tone = 0.85 + 0.35 * Math.sin(i * 3.7) ** 2
    made.setColorAt(i, colour.setRGB(r * tone * (1 + 0.25 * Math.sin(i)), g * tone, b * tone))
  })
  made.castShadow = made.receiveShadow = true
  made.frustumCulled = false
  return made
}

// ---------------------------------------------------------------- all together

export async function buildTower() {
  const group = new THREE.Group()
  const { light } = tower
  // from a flat only the plot is seen, and what stands low before the towers: for that the same light all over is enough
  const [onTower, onSite, onGround] = await Promise.all([light.tower ? lightMap(light.tower[0]) : evenLight(), light.site ? lightMap(light.site[0]) : null, lightMap(light.ground[0])])
  const spot = new THREE.Matrix4()
  for (const [name, pieces] of Object.entries(tower.groups)) {
    const made = new THREE.InstancedMesh(shapeOf(pieces), wall(name, onTower, light.tower?.[1] ?? 1), tower.row.length)
    tower.row.forEach(({ x }, i) => made.setMatrixAt(i, spot.makeTranslation(-x, 0, 0)))
    made.castShadow = made.receiveShadow = true
    group.add(made)
  }
  for (const [name, pieces] of Object.entries(tower.site.groups || {})) {
    const made = new THREE.Mesh(shapeOf(pieces), wall(name, onSite, light.site[1]))
    made.castShadow = made.receiveShadow = true
    group.add(made)
  }
  const [left, front, wide, deep] = tower.square
  for (const [name, height, outline] of tower.ground) {
    const shape = new THREE.BufferGeometry()
    shape.setAttribute('position', new THREE.Float32BufferAttribute(outline.flatMap(([x, y]) => place(x, y, height + 0.02)), 3))
    shape.setAttribute('normal', new THREE.Float32BufferAttribute(outline.flatMap(() => [0, 1, 0]), 3))
    shape.setAttribute('uv', new THREE.Float32BufferAttribute(outline.flat(), 2))
    shape.setAttribute('uv1', new THREE.Float32BufferAttribute(outline.flatMap(([x, y]) => [(x - left) / wide, (y - front) / deep]), 2))
    shape.setIndex([0, 1, 2, 0, 2, 3])
    const made = new THREE.Mesh(shape, wall(name, onGround, light.ground[1]))
    made.receiveShadow = true
    group.add(made)
  }
  group.add(trees())
  if (tower.panes?.length) group.add(windows())
  if (tower.rails?.length + tower.site.rails.length) group.add(railings())
  if (everywhere('palms').length) group.add(palms())
  if (tower.site.water?.length) group.add(water())
  return group
}

/** The pool: small waves, the sky in them, blue tiles below. */
function water() {
  const look = material(
    '',
    'at = position;',
    `
    uniform vec3 lampColour;
    uniform float evening;
    void main() {
      vec3 sun = toTown(sunDirection);
      vec3 view = normalize(at - seenFrom);
      vec2 p = at.xz * 2.2;
      vec2 wave = vec2(noise(p + clock * .55) + .5 * noise(p * 2.3 - clock * .8), noise(p.yx + 7. - clock * .5) + .5 * noise(p.yx * 2.1 + clock * .7)) - .75;
      vec3 normal = normalize(vec3(wave.x * .10, 1., wave.y * .10));
      vec3 back = reflect(view, normal);
      back.y = abs(back.y);
      float mirror = .04 + .96 * pow(1. - max(dot(-view, normal), 0.), 5.);
      vec2 below = at.xz + view.xz / max(-view.y, .2) * 1.1 + wave * .12;
      vec2 joint = abs(fract(below / .33) - .5);
      vec3 tiles = mix(vec3(.05, .30, .44), vec3(.16, .48, .60), step(max(joint.x, joint.y), .46)) * (.85 + .25 * noise(below * 3.) + .45 * pow(noise(below * 1.7 + clock * .4), 3.));
      vec3 color = tiles * (skyLight * .13 + sunColour * .10 * max(sun.y, 0.) + vec3(.55, .85, .95) * evening * .8);
      color = mix(color, skyTowards(back, sun), mirror) + sunColour * .25 * smoothstep(.992, .999, dot(back, sun));
      gl_FragColor = vec4(withHaze(color), 1.);
      ${TO_SCREEN}
    }
  `,
    { side: THREE.DoubleSide },
  )
  const parts = tower.site.water.map(([x0, x1, y0, y1, z]) => {
    const shape = new THREE.BufferGeometry()
    shape.setAttribute('position', new THREE.Float32BufferAttribute([[x0, y0], [x1, y0], [x1, y1], [x0, y0], [x1, y1], [x0, y1]].flatMap(([x, y]) => place(x, y, z)), 3))
    return shape
  })
  return mesh(mergeGeometries(parts), look)
}

function evenLight() {
  const map = new THREE.DataTexture(new Uint8Array([225, 70, 0, 255]), 1, 1)
  map.channel = 1
  map.needsUpdate = true
  return map
}

/** For a flat in the tower: what you see below its windows. */
export async function loadPlot() {
  if (!packed.around) return
  const plot = await buildTower()
  for (const thing of plot.children) thing.castShadow = thing.receiveShadow = false // the sun's shadows are for the rooms
  outside.group.children.at(-1).add(plot)
}

/** After every change of the clock. */
export function lightTower() {
  // the same light as the town's: see lit() in town.js
  sky.value.copy(day.skyLight.value).multiplyScalar(0.15).add(new THREE.Vector3(0.036, 0.04, 0.064).multiplyScalar(day.night.value)) // the lamps of the town, too
  evening.value = 1 - THREE.MathUtils.smoothstep(day.height, 4, 14)
  for (const lamp of lamps) lamp.emissiveIntensity = evening.value * 1.4
}
