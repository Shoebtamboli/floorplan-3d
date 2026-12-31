// The neighbourhood below a flat: streets, a flyover, buildings, trees and traffic. All of it is made here, from numbers.
//
// Its own metres: you live over the origin and look towards -z from the room the plan is about. Traffic keeps left.
import * as THREE from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { day } from './daylight.js'
import { CENTER_X, CENTER_Y, PAPER, camera, floorInTower, packed, plan, state, towerOfFlat } from './setup.js'

export const GROUND = floorInTower ? -floorInTower.z[0] : -30 // metres below the flat
const REACH = 512 // half the side of the map of heights: the town within it throws shadows
export const tower = packed.tower || packed.around // a building in the middle, see tower/; around: seen from one of its flats
// the middle of the town on the plan; a flat stands in one of the towers of a row
const [MIDDLE_X, MIDDLE_Y] = packed.around ? [packed.around.middle[0] - towerOfFlat.x, packed.around.middle[1]] : [CENTER_X, CENTER_Y]
// its plot in the metres of the town: from left to right, as you look out of its front
const plot = tower && [-tower.square[0] - tower.square[2] + 6, -tower.square[0] - 6]
const FLYOVER = { x: tower ? Math.max(74, plot[1] + 50) : 32, half: 11, top: GROUND + 8.4 }
const AVENUE = { z: -47, half: 12 }
const BLOCK = { wide: 120, deep: 130 } // from street to street
const STREET = 5.5 // half its width
/** No street runs through the plot of a long building: the blocks it touches are one, from the first column to the last. */
const own = tower && [plot[0] - 6, plot[1] + 6].map((x) => Math.floor((x - FLYOVER.x) / BLOCK.wide))
const ownStreets = own && [FLYOVER.x + own[0] * BLOCK.wide + STREET, FLYOVER.x + (own[1] + 1) * BLOCK.wide - STREET]

let seed = 7
const dice = () => {
  seed = (seed + 0x6d2b79f5) | 0
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296
}
const between = (low, high) => low + (high - low) * dice()
const oneOf = (list) => list[Math.floor(dice() * list.length)]

// ---------------------------------------------------------------- which way you look

function viewTurn() {
  const [, , , , , x, y] = plan.glass.find(([room]) => room === plan.faces.room) || plan.glass[0] || [0, 0, 0, 0, 0, 0, -1]
  return Math.atan2(-x, -y)
}
const turn = viewTurn()

export const clock = { value: 0 } // seconds, moves the traffic
const heights = { value: null }

export const uniforms = {
  night: day.night,
  veil: day.veil,
  skyTop: day.skyTop,
  skyAtSun: day.skyAtSun,
  skyOpposite: day.skyOpposite,
  skyLight: day.skyLight,
  sunDirection: day.sunDirection,
  sunColour: day.sunColour,
  turned: { value: new THREE.Vector2(Math.cos(turn), Math.sin(turn)) },
  heights,
  clock,
}

// ---------------------------------------------------------------- light, the same for everything

export const COMMON = `
  uniform float night, clock, veil;
  uniform vec3 skyTop, skyAtSun, skyOpposite, skyLight, sunDirection, sunColour;
  uniform vec2 turned;
  uniform sampler2D heights;
  varying vec3 at, seenFrom;

  float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * .1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
  }
  float noise(vec2 p) {
    vec2 cell = floor(p), f = fract(p);
    f = f * f * (3. - 2. * f);
    return mix(mix(hash(cell), hash(cell + vec2(1, 0)), f.x), mix(hash(cell + vec2(0, 1)), hash(cell + 1.), f.x), f.y);
  }
  vec3 toTown(vec3 v) { return vec3(v.x * turned.x - v.z * turned.y, v.y, v.x * turned.y + v.z * turned.x); }

  vec3 skyTowards(vec3 look, vec3 sun) {
    float towardsSun = dot(normalize(look.xz + 1e-5), normalize(sun.xz + 1e-5)) * .5 + .5;
    vec3 horizon = mix(skyOpposite, skyAtSun, towardsSun * towardsSun);
    return mix(horizon, skyTop, pow(smoothstep(0., .75, max(look.y, 0.)), .55));
  }
  float heightAt(vec2 p) { return texture2D(heights, p / ${(REACH * 2).toFixed(1)} + .5).r; }

  /** Is the way to the sun free? 1 in the sun, 0 behind a building. */
  float sunlit(vec3 p, vec3 normal, vec3 sun) {
    if (sun.y < .005) return 1.;
    vec2 along = normalize(sun.xz);
    float climb = sun.y / length(sun.xz), high = p.y - (${GROUND.toFixed(1)}), far = 2., free = 1.;
    vec2 start = p.xz + normal.xz * 1.5;
    for (int i = 0; i < 12; i++) {
      float over = high + far * climb - heightAt(start + along * far);
      free = min(free, over / (far * .05 + .6) + .5);
      far *= 1.42;
    }
    return clamp(free, 0., 1.);
  }
  vec3 lit(vec3 surface, vec3 normal, vec3 sun, float open, float free) {
    return surface * (
      skyLight * .16 * (.6 + .4 * normal.y) * open
      + sunColour * max(dot(normal, sun), 0.) * .318 * free
      + vec3(.007, .008, .013) * night
    );
  }
  /** What is far away takes the colour of the horizon. */
  vec3 withHaze(vec3 color) {
    vec3 look = at - seenFrom;
    vec3 flatLook = normalize(vec3(look.x, 0., look.z));
    float thick = 1. - exp(-pow(length(look) / 900., 1.35));
    return mix(color, skyTowards(flatLook, toTown(sunDirection)) * (1. - .35 * night), thick * (1. - .35 * night));
  }
  const vec3 STREET_LAMP = vec3(1.25, .72, .30);
`
// behind the paper of the opening it is paper, a lamp or its light is nothing
export const TO_SCREEN = `
  #include <tonemapping_fragment>
  gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(${PAPER.toArray().map((part) => part.toFixed(4)).join()}), veil);
  #include <colorspace_fragment>
`
const LIGHT_TO_SCREEN = `
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
`
/** `place` turns a corner into town metres; `at` and `seenFrom` go to the fragment. */
const vertex = (declare, place) => `
  uniform float night, clock;
  uniform vec2 turned;
  varying vec3 at, seenFrom;
  ${declare}
  void main() {
    ${place}
    vec3 c = cameraPosition - vec3(${MIDDLE_X.toFixed(3)}, 0., ${MIDDLE_Y.toFixed(3)});
    seenFrom = vec3(c.x * turned.x - c.z * turned.y, c.y, c.x * turned.y + c.z * turned.x);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(at, 1.);
  }
`
export const material = (declare, place, fragment, options = {}) =>
  new THREE.ShaderMaterial({
    uniforms,
    vertexShader: vertex(declare, place),
    fragmentShader: `${COMMON}\n${(declare.match(/varying[^;]*;/g) || []).join(' ')}\n${fragment}`,
    ...options,
  })

// ---------------------------------------------------------------- streets and lawns

const ROAD = `
  float line(float x, float middle, float half_) {
    float soft = max(fwidth(x), .02);
    return (1. - smoothstep(half_ - soft * .5, half_ + soft, abs(x - middle))) * min(1., half_ * 2. / soft);
  }
  /** across: metres from the middle, along: metres on the way. A strip of green divides the wide ones. */
  vec3 road(float across, float along, float half_, float divided) {
    float a = abs(across);
    vec3 color = vec3(.085, .086, .09) * (.8 + .25 * noise(vec2(across * .8, along * .05)) + .12 * noise(vec2(across, along) * 2.));
    float edge = divided > .5 ? 1.2 : 0.;
    float lane = (a - edge) / 3.4;
    float dash = smoothstep(.0, .06, fract(along / 9.) - .02) * (1. - smoothstep(.38, .44, fract(along / 9.)));
    float marks = 0.;
    if (divided > .5) {
      marks += line(a, edge + 3.4, .07) * dash + line(a, edge + 6.8, .07) * dash + line(a, edge + .25, .06) + line(a, half_ - .5, .06);
    } else marks += line(across, 0., .07) * dash;
    return mix(color, vec3(.62), clamp(marks, 0., 1.) * .8);
  }
  /** Lamps every 28 metres over the edge of a road. */
  float lampPools(float across, float along, float reach) {
    float d = (fract(along / 28.) - .5) * 28.;
    return exp(-(d * d + across * across) / (reach * reach));
  }
`

const groundMaterial = material(
  '',
  'at = position;',
  `
  ${ROAD}
  void main() {
    vec3 sun = toTown(sunDirection);
    float toAvenue = at.z - (${AVENUE.z.toFixed(1)});
    // the streets on both sides of the avenue, and those that cross it
    float row = at.z < ${AVENUE.z.toFixed(1)} ? mod(-toAvenue + ${(BLOCK.deep / 2).toFixed(1)}, ${BLOCK.deep.toFixed(1)}) - ${(BLOCK.deep / 2).toFixed(1)}
                                             : mod(toAvenue + ${(BLOCK.deep / 2).toFixed(1)}, ${BLOCK.deep.toFixed(1)}) - ${(BLOCK.deep / 2).toFixed(1)};
    float column = mod(at.x - ${FLYOVER.x.toFixed(1)} + ${(BLOCK.wide / 2).toFixed(1)}, ${BLOCK.wide.toFixed(1)}) - ${(BLOCK.wide / 2).toFixed(1)};
    bool isAvenue = abs(toAvenue) < 30.;
    bool isUnder = abs(at.x - ${FLYOVER.x.toFixed(1)}) < 30.;
    float halfRow = isAvenue ? ${AVENUE.half.toFixed(1)} : ${STREET.toFixed(1)}, halfColumn = isUnder ? 10. : ${STREET.toFixed(1)};
    float fromRow = abs(row) - halfRow, fromColumn = abs(column) - halfColumn;
    ${own ? `if (at.x > ${ownStreets[0].toFixed(1)} && at.x < ${ownStreets[1].toFixed(1)} && toAvenue > 0. && toAvenue < ${(BLOCK.deep - STREET).toFixed(1)}) fromColumn = 99.;` : ''}
    float fromRoad = min(fromRow, fromColumn);

    vec2 block = floor(vec2((at.x - ${FLYOVER.x.toFixed(1)}) / ${BLOCK.wide.toFixed(1)}, toAvenue / ${BLOCK.deep.toFixed(1)}));
    float patches = noise(at.xz * .06) * .6 + noise(at.xz * .35) * .4;
    vec3 grass = mix(vec3(.045, .085, .022), vec3(.11, .14, .05), patches) * (.8 + .4 * noise(at.xz * 3.));
    vec3 paved = vec3(.26, .235, .20) * (.75 + .3 * noise(at.xz * .5) + .12 * hash(floor(at.xz / 1.5)));
    float isGarden = step(length((at.xz - vec2(0., -20.)) * vec2(${tower ? (175 / (120 + (plot[1] - plot[0]) / 2)).toFixed(3) : '1.'}, 1.)), 175.) * step(${AVENUE.z.toFixed(1)} - ${BLOCK.deep.toFixed(1)}, at.z);
    float open_ = isGarden * ${tower ? '.6' : '.22'};
    float green = smoothstep(.42 - open_, .55 - open_, noise(at.xz * .045 + block * 7.));
    vec3 surface = mix(paved, grass, green);
    vec3 normal = vec3(0, 1, 0);

    if (fromRoad < 0.) {
      surface = fromRow < fromColumn && fromRow < 0. ? road(row, at.x, halfRow, isAvenue ? 1. : 0.) : road(column, at.z, halfColumn, 0.);
      if (isAvenue && fromRow < 0. && abs(row) < 1.2) surface = abs(row) > 1. ? vec3(.45) : grass;
      // a crossing with stripes before every corner of the avenue
      if (isAvenue && fromRow < 0. && abs(fromColumn - 3.) < 1.6 && fract(row * .9) > .5) surface = vec3(.55);
    } else if (fromRoad < 3.) {
      surface = vec3(.40, .36, .31) * (.85 + .2 * hash(floor(at.xz * 1.4)));
      if (fromRoad < .25) surface = mix(vec3(.62), vec3(.07), step(.5, fract((fromRow < fromColumn ? at.x : at.z) * .5)));
    }

    float walls = 0.;
    for (int i = 0; i < 4; i++) {
      vec2 way = vec2(i < 2 ? 1. : -1., i == 0 || i == 3 ? 1. : -1.) * 4.;
      walls += clamp(heightAt(at.xz + way) / 14., 0., 1.);
    }
    float under = isUnder ? smoothstep(12., 9., abs(at.x - ${FLYOVER.x.toFixed(1)})) : 0.;
    vec3 color = lit(surface, normal, sun, (1. - walls * .16) * (1. - .75 * under), sunlit(at, normal, sun) * (1. - under));

    float pools = isAvenue ? lampPools(abs(row) - halfRow + 1., at.x, 9.) + lampPools(abs(row) - 1., at.x + 14., 9.) * .6 : lampPools(abs(row) - halfRow, at.x, 7.) * .7;
    pools += lampPools(abs(column) - halfColumn, at.z, 7.) * .7;
    color += surface * STREET_LAMP * pools * 1.6 * smoothstep(.2, .7, night);
    gl_FragColor = vec4(withHaze(color), 1.);
    ${TO_SCREEN}
  }
`,
)

const flyoverMaterial = material(
  'varying vec3 up;',
  'at = position; up = normal;',
  `
  ${ROAD}
  void main() {
    vec3 sun = toTown(sunDirection);
    float across = at.x - ${FLYOVER.x.toFixed(1)};
    vec3 surface = vec3(.44, .42, .39) * (.85 + .2 * noise(at.zy * .4));
    bool isDeck = up.y > .5 && at.y < ${(FLYOVER.top + 0.05).toFixed(2)};
    if (isDeck) surface = abs(across) < .6 ? vec3(.42) : road(across, at.z, ${(FLYOVER.half - 0.3).toFixed(2)}, 1.);
    vec3 color = lit(surface, up, sun, 1., sunlit(at, up, sun));
    float pools = isDeck ? lampPools(across * .55, at.z, 9.) : lampPools(0., at.z, 9.) * .3;
    color += surface * STREET_LAMP * pools * 1.25 * smoothstep(.2, .7, night);
    gl_FragColor = vec4(withHaze(color), 1.);
    ${TO_SCREEN}
  }
`,
)

const box = (wide, high, deep, x, y, z) => new THREE.BoxGeometry(wide, high, deep).translate(x, y, z)

function flyoverShape() {
  const { x, half, top } = FLYOVER
  const long = 2400
  const parts = [box(half * 2, 1.3, long, x, top - 0.65, 0)]
  for (const side of [-1, 1]) parts.push(box(0.3, 0.95, long, x + side * (half - 0.15), top + 0.475, 0))
  parts.push(box(0.5, 0.8, long, x, top + 0.4, 0))
  for (let z = -900; z < 700; z += 33) {
    if (Math.abs(z - AVENUE.z) < 15) continue
    parts.push(box(2.2, 7, 1.7, x, GROUND + 3.5, z), box(14, 1, 1.9, x, top - 1.8, z))
  }
  return mergeGeometries(parts)
}

// ---------------------------------------------------------------- buildings

const HOMES = 0 // balconies and windows
const OFFICE = 1 // bands of glass
const OLD = 2 // small windows in a painted wall
const PLAIN = 3 // tanks and stair heads on the roofs

const facadeMaterial = material(
  `attribute vec3 middle, sizes, paint; attribute vec2 style;
   varying vec3 inBox, size, tint, side; varying vec2 kind;`,
  'at = middle + position * sizes; inBox = (position + vec3(.5, 0., .5)) * sizes; size = sizes; tint = paint; side = normal; kind = style;',
  `
  float band(float x, float low, float high, float soft) {
    return smoothstep(low - soft, low + soft, x) * (1. - smoothstep(high - soft, high + soft, x));
  }
  void main() {
    vec3 sun = toTown(sunDirection);
    vec3 normal = normalize(side);
    vec3 view = normalize(seenFrom - at);
    float own = kind.y;
    float free = dot(normal, sun) > 0. ? sunlit(at, normal, sun) : 0.;
    float high = at.y - (${GROUND.toFixed(1)});

    if (normal.y > .5 || kind.x > 2.5) {
      vec2 edge = min(inBox.xz, size.xz - inBox.xz);
      vec3 roof = normal.y > .5 ? mix(vec3(.34, .31, .28), tint, .25) * (.75 + .4 * noise(at.xz * .4)) : tint;
      if (normal.y > .5 && min(edge.x, edge.y) < .4) roof = tint * 1.05;
      gl_FragColor = vec4(withHaze(lit(roof, normal, sun, 1., free)), 1.);
      ${TO_SCREEN}
      return;
    }

    bool isAcross = abs(normal.x) > .5;
    float along = isAcross ? inBox.z : inBox.x, wide = isAcross ? size.z : size.x;
    float bays = max(1., floor(wide / (kind.x > .5 && kind.x < 1.5 ? 2.6 : 3.7) + .5)), bay = wide / bays, story = 3.15;
    vec2 cell = vec2(floor(along / bay), floor(high / story));
    vec2 f = vec2(fract(along / bay), fract(high / story));
    vec2 soft = vec2(fwidth(along) / bay, fwidth(high) / story);
    float blur = smoothstep(.35, 1., max(soft.x, soft.y));
    soft = clamp(soft * .7, .004, .5);
    float face = isAcross ? (normal.x > 0. ? 1. : 2.) : (normal.z > 0. ? 3. : 4.);
    float roll = hash(cell + vec2(own * 91.7 + face * 17.3, own * 53.1));
    float column = hash(vec2(cell.x * 3.1 + face * 7.7, own * 77.7));

    vec3 wall = tint * (.88 + .16 * noise(vec2(along * .5, high * .22) + own * 40.));
    float pane, dark = 1., slab = band(f.y, .93, 1.1, soft.y);
    if (kind.x < .5) {
      bool hasBalcony = column > .45;
      if (hasBalcony) {
        pane = band(f.x, .14, .86, soft.x) * band(f.y, .02, .80, soft.y);
        float hollow = band(f.x, .04, .96, soft.x) * band(f.y, -.1, .92, soft.y);
        dark = 1. - .55 * hollow * smoothstep(.2, .95, f.y);
        float rail = band(f.x, .02, .98, soft.x) * band(f.y, -.1, .34, soft.y);
        pane *= 1. - rail * .62;
        wall = mix(wall, vec3(.55, .56, .56), rail * .35);
      } else pane = band(f.x, .24, .76, soft.x) * band(f.y, .30, .80, soft.y);
      wall = mix(wall, vec3(.70, .67, .62), slab * .7);
      pane = mix(pane, .36, blur);
    } else if (kind.x < 1.5) {
      pane = band(f.x, .035, .965, soft.x) * band(f.y, .10, .90, soft.y);
      pane = mix(pane, .74, blur);
    } else {
      pane = band(f.x, .30, .70, soft.x) * band(f.y, .34, .76, soft.y);
      float shade = band(f.x, .24, .76, soft.x) * band(f.y, .77, .83, soft.y);
      wall = mix(wall, vec3(.6), shade * (1. - blur));
      pane = mix(pane, .17, blur);
    }

    // shops in the street
    float isShop = high < 4.2 && own > .35 ? 1. : 0.;
    vec3 signs = .25 + .55 * cos(6.28 * (hash(vec2(cell.x, own * 31.)) + vec3(0., .33, .67)));${tower ? '\n    signs = mix(vec3(dot(abs(signs), vec3(.33))), abs(signs), .35) * .8;' : ''}
    if (isShop > .5) {
      float isSign = band(high, 3.1, 4.1, fwidth(high));
      wall = mix(wall, abs(signs), isSign);
      pane = band(f.x, .06, .94, soft.x) * band(high, .3, 3., fwidth(high));
    }

    float ground = .55 + .45 * smoothstep(0., 14., high);
    vec3 color = lit(wall, normal, sun, ground * dark, free * dark);

    // glass: the sky in it, a dark room behind it, and now and then the sun itself
    vec3 tilt = (vec3(hash(cell + own), hash(cell.yx + own * 3.), hash(cell * 1.7 + own)) - .5) * .05;
    vec3 mirrored = reflect(-view, normalize(normal + tilt));
    float edgeOn = .10 + .55 * pow(1. - max(dot(view, normal), 0.), 3.) + (kind.x > .5 && kind.x < 1.5 ? .22 : 0.);
    vec3 above = mix(skyLight * vec3(.034, .036, .030) + sunColour * .012, skyTowards(mirrored, sun), smoothstep(-.10, .12, mirrored.y));
    vec3 glass = skyLight * vec3(.010, .012, .013) * ground + above * edgeOn;
    glass += sunColour * .35 * smoothstep(.978, .996, dot(mirrored, sun)) * free;

    float evening = smoothstep(.12, .75, night);
    float share = kind.x < .5 ? .38 : kind.x < 1.5 ? .12 + .45 * step(.6, hash(vec2(cell.y, own * 9.))) : .34;
    float isLampOn = step(1. - share * evening, roll);
    vec3 lamp = roll > .985 ? vec3(.30, .42, .70) : hash(cell.yx + own * 5.) > .80 ? vec3(.62, .58, .48) : vec3(.92, .52, .21);
    float curtain = mix(1., .55 + .45 * step(.5, fract(f.x * 2. + hash(cell + 3.))), 1. - blur); // one half is often drawn
    lamp *= (.22 + .80 * pow(hash(cell * 2.3 + own), 1.6)) * (.45 + .75 * f.y) * curtain;
    lamp = mix(lamp * isLampOn, vec3(.46, .28, .13) * share * evening, blur);
    if (isShop > .5) lamp = mix(vec3(.85, .60, .34), abs(signs), .25) * evening * step(.3, roll) * (.4 + .6 * f.x);
    glass += lamp;
    color = mix(color, glass, pane);
    if (isShop > .5) color += abs(signs) * band(high, 3.1, 4.1, fwidth(high)) * evening * .45;
    // lamps in the street reach the lowest floors
    color += wall * STREET_LAMP * .16 * exp(-high / 5.) * smoothstep(.2, .7, night) * (1. - pane);

    gl_FragColor = vec4(withHaze(color), 1.);
    ${TO_SCREEN}
  }
`,
)

const PAINTS = [
  [0.72, 0.66, 0.56], [0.78, 0.74, 0.67], [0.66, 0.55, 0.43], [0.7, 0.62, 0.55], [0.58, 0.57, 0.55],
  [0.74, 0.6, 0.45], [0.62, 0.42, 0.31], [0.8, 0.78, 0.74], [0.55, 0.6, 0.6], [0.76, 0.68, 0.48],
] // prettier-ignore

const boxes = [] // { middle, size, paint, kind }
const put = (x, z, wide, deep, from, to, paint, kind, own) =>
  boxes.push({ middle: [x, from, z], size: [wide, to - from, deep], paint, kind, own })

function house(x, z, wide, deep, high, kind) {
  const paint = oneOf(PAINTS)
  const own = dice()
  const top = GROUND + high
  put(x, z, wide, deep, GROUND, top, paint, kind, own)
  if (kind === HOMES && high > 26) {
    // bays that stand out, all the way up, and a narrower top
    for (const side of [-1, 1]) {
      const shift = wide * between(0.2, 0.3) * side
      put(x + shift, z, wide * 0.26, deep + 2.8, GROUND + 3.2, top - 3.1, paint, HOMES, own * 0.7)
      put(x, z + deep * 0.22 * side, wide + 2.6, deep * 0.24, GROUND + 3.2, top - 3.1, paint, HOMES, own * 0.7)
    }
    put(x, z, wide * 0.62, deep * 0.62, top, top + between(3, 6.5), oneOf(PAINTS), PLAIN, own)
  } else put(x + wide * 0.2, z + deep * 0.15, Math.min(5, wide * 0.4), Math.min(4, deep * 0.4), top, top + 2.7, paint, PLAIN, own)
  // a water tank or two
  for (let i = 0; i < (high > 60 ? 0 : 2); i++)
    put(x - wide * between(0.05, 0.35), z + deep * between(-0.35, 0.3), 1.7, 1.7, top, top + 1.8, oneOf([[0.04, 0.04, 0.045], [0.75, 0.75, 0.73]]), PLAIN, own)
}

// ---------------------------------------------------------------- the blocks between the streets

const trees = [] // { x, z, radius, high }
/** What stands beside every tower of the row, and what stands on the plot once. */
export const everywhere = (kind) => [
  ...tower.row.flatMap(({ x: shift }) => (tower[kind] || []).map(([x, ...rest]) => [x + shift, ...rest])),
  ...(tower.site[kind] || []),
]
export const nearTrees = [] // [x, y, half the crown, colour], as in a tower.py
const FLOWERS = [[0.22, 0.07, 0.035], [0.19, 0.14, 0.23], [0.25, 0.2, 0.05]]
const tree = (x, z, radius = between(2.4, 4.6)) => trees.push({ x, z, radius })

function fillBlock(x0, z0, x1, z1) {
  const [x, z] = [(x0 + x1) / 2, (z0 + z1) / 2]
  const far = Math.hypot(x, z)
  const isAhead = z < 0 && Math.abs(x) < 70 + -z * 0.35
  const roll = dice()
  if (!tower && far < 60) return ownPlot(x0, z0, x1, z1)
  const isInTheMiddle = z < 0 && Math.abs(x) < 75
  // across the road from a building of your own: open, to see it from there
  const isOpposite = tower && z1 < 0 && z0 > -200 && x1 > plot[0] - 40 && x0 < plot[1] + 40
  if (isOpposite || (isInTheMiddle && far < 200) || roll < (far < 260 ? 0.16 : 0.08)) { // a park across the avenue, and some more
    for (let i = 0; i < 95; i++) {
      const [tx, tz] = [between(x0, x1), between(z0, z1)]
      if (!tower || Math.abs(tx - (plot[0] + plot[1]) / 2) > (plot[1] - plot[0]) / 2 + 38 || tz < (plot[1] - plot[0] > 100 ? -330 : -118)) tree(tx, tz, between(2.6, 5.4)) // a lawn to see the tower from
    }
    return
  }
  // the sky in the middle stays open
  if (far > (isInTheMiddle ? 520 : 230) && roll < 0.55) {
    // a few towers around a garden
    const count = 2 + Math.floor(dice() * 3)
    const isOffice = dice() < 0.3
    for (let i = 0; i < count; i++) {
      const tx = x0 + ((i % 2) + 0.5) * ((x1 - x0) / 2) + between(-6, 6)
      const tz = z0 + ((i >> 1) + 0.5) * ((z1 - z0) / 2) + between(-6, 6)
      house(tx, tz, between(19, 27), between(17, 24), between(38, 74) + (dice() < 0.2 ? 24 : 0), isOffice ? OFFICE : HOMES)
    }
    for (let i = 0; i < 16; i++) tree(between(x0, x1), between(z0, z1))
    return
  }
  // rows of houses with a lane between them; low where they would hide the view
  const highest = isAhead && far < 260 ? 15 : far < 260 ? 22 : isInTheMiddle ? 26 : 34
  for (let lot = x0 + 1; lot < x1 - 9; ) {
    const wide = Math.min(between(11, 20), x1 - lot)
    for (const [front, back] of [[z0 + 1, z0 + (z1 - z0) * 0.3], [z0 + (z1 - z0) * 0.36, z0 + (z1 - z0) * 0.64], [z0 + (z1 - z0) * 0.7, z1 - 1]]) {
      if (dice() < 0.12) {
        for (let i = 0; i < 4; i++) tree(lot + wide * dice(), between(front, back))
        continue
      }
      const deep = (back - front) * between(0.72, 0.95)
      const floors = 2 + Math.floor(dice() * dice() * (highest / 3.15 - 1) + dice() * 1.6)
      house(lot + wide / 2, (front + back) / 2, wide - between(1.6, 3.4), deep, floors * 3.15 + 0.9, dice() < 0.45 ? OLD : dice() < 0.12 ? OFFICE : HOMES)
      if (dice() < 0.6) tree(lot + wide * dice(), oneOf([front, back]), between(1.8, 3.2))
    }
    lot += wide
  }
}

/** Round your own building: a garden, no neighbour close by. */
function ownPlot(x0, z0, x1, z1) {
  if (tower) {
    // near the tower stand better ones, see tower/model.js
    const back = tower.square[1] + tower.square[3] - 12
    for (let i = 0; i < 60 + (plot[1] - plot[0]) * 0.12; i++) {
      const [x, z] = [between(x0 + 2, x1 - 2), between(z0 + 2, z1 - 2)]
      const isOutside = x < plot[0] - 3 || x > plot[1] + 3 || z > back + 2
      if (isOutside && z > -20) nearTrees.push([-x, z, between(2, 3.4), 0])
    }
    return
  }
  for (let i = 0; i < 110; i++) {
    const [x, z] = [between(x0 + 2, x1 - 2), between(z0 + 2, z1 - 2)]
    if (Math.hypot(x, z) > 24 && !(Math.abs(x) < 12 && z < 0 && dice() < 0.6)) tree(x, z, between(2, 4.4))
  }
}

function fillTown() {
  const walk = 3.4
  for (let column = -7; column < 7; column++)
    for (let row = -7; row < 4; row++) {
      const isOwn = own && row === 0 && column >= own[0] && column <= own[1]
      if (isOwn && column > own[0]) continue // one large block
      const widthAt = (index) => (index === 0 ? FLYOVER.half + 1 : STREET) + walk
      const depthAt = (index) => (index === 0 ? AVENUE.half : STREET) + walk
      const x0 = FLYOVER.x + column * BLOCK.wide + widthAt(column)
      const last = isOwn ? own[1] : column
      const x1 = FLYOVER.x + (last + 1) * BLOCK.wide - widthAt(last + 1)
      const z0 = AVENUE.z + row * BLOCK.deep + depthAt(row)
      const z1 = AVENUE.z + (row + 1) * BLOCK.deep - depthAt(row + 1)
      if (isOwn) ownPlot(x0, z0, x1, z1)
      else if (Math.hypot((x0 + x1) / 2, (z0 + z1) / 2) < 860) fillBlock(x0, z0, x1, z1)
    }
  // along the avenue and the streets you look into
  for (let x = -420; x < 420; x += between(9, 13))
    for (const side of [-1, 1]) if (Math.abs(x - FLYOVER.x) > 16 && (!tower || x < plot[0] - 14 || x > plot[1] + 14)) tree(x, AVENUE.z + side * (AVENUE.half + 1.8), between(2.2, 3.6))
  for (let x = -300; x < 300; x += 8) if (Math.abs(x - FLYOVER.x) > 16) tree(x, AVENUE.z, 1.1)
  for (let z = -640; z < 260; z += between(10, 15))
    for (const side of [-1, 1]) if (Math.abs(z - AVENUE.z) > 16) tree(FLYOVER.x + side * (FLYOVER.half + 2.6), z, between(2, 3.4))
}

/** How high the town is at every spot, for the shadows. */
function mapOfHeights() {
  const size = 512
  const step = (REACH * 2) / size
  const data = new Float32Array(size * size)
  const fill = (x0, z0, x1, z1, high) => {
    const clamp = (v) => Math.min(size - 1, Math.max(0, Math.round((v + REACH) / step - 0.5)))
    for (let j = clamp(z0); j <= clamp(z1); j++) for (let i = clamp(x0); i <= clamp(x1); i++) data[j * size + i] = Math.max(data[j * size + i], high)
  }
  const isNear = (x, z) => Math.abs(x) < REACH && Math.abs(z) < REACH
  for (const { middle: [x, from, z], size: [wide, high, deep] } of boxes)
    if (isNear(x, z)) fill(x - wide / 2 + 1, z - deep / 2 + 1, x + wide / 2 - 1, z + deep / 2 - 1, from - GROUND + high)
  for (const { x: shift } of tower?.row || [])
    for (const { z: [, high], boxes: blocks } of tower.levels)
      for (const [x0, x1, y0, y1] of blocks) fill(-shift - x1, y0, -shift + x1, y1, high)
  for (const { x, z, radius } of trees) if (isNear(x, z) && radius > 1.5) fill(x - radius * 0.4, z - radius * 0.4, x + radius * 0.4, z + radius * 0.4, radius * 1.9)
  const half = new Uint16Array(data.length)
  for (let i = 0; i < data.length; i++) half[i] = THREE.DataUtils.toHalfFloat(data[i])
  const map = new THREE.DataTexture(half, size, size, THREE.RedFormat, THREE.HalfFloatType)
  map.minFilter = map.magFilter = THREE.LinearFilter
  map.needsUpdate = true
  return map
}

/** Many copies of one shape; values: { name: [size, list of numbers] } */
export function copies(shape, count, values) {
  const geometry = new THREE.InstancedBufferGeometry()
  geometry.index = shape.index
  for (const [name, attribute] of Object.entries(shape.attributes)) if (name !== 'uv') geometry.setAttribute(name, attribute)
  for (const [name, [size, list]] of Object.entries(values)) geometry.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(list), size))
  geometry.instanceCount = count
  return geometry
}

export function mesh(geometry, look) {
  const made = new THREE.Mesh(geometry, look)
  made.frustumCulled = false
  return made
}

// ---------------------------------------------------------------- trees

const treeMaterial = material(
  'attribute vec4 root; attribute vec3 leaf; attribute float inner; varying vec3 outward, green; varying float depth;',
  `float spin = root.x * 12.9 + root.z * 7.3;
   vec3 p = vec3(position.x * cos(spin) - position.z * sin(spin), position.y, position.x * sin(spin) + position.z * cos(spin));
   vec3 n = vec3(normal.x * cos(spin) - normal.z * sin(spin), normal.y, normal.x * sin(spin) + normal.z * cos(spin));
   at = root.xyz + p * root.w; outward = n; green = leaf; depth = inner;
   at.x += sin(clock * .9 + root.x) * .04 * max(p.y, 0.) * root.w * .2;`,
  `
  void main() {
    vec3 sun = toTown(sunDirection);
    if (depth < -.5) { // the trunk
      gl_FragColor = vec4(withHaze(lit(vec3(.12, .09, .065), normalize(outward), sun, .55, .5)), 1.);
      ${TO_SCREEN}
      return;
    }
    vec3 view = normalize(seenFrom - at);
    vec3 normal = normalize(outward);
    float far = length(seenFrom - at);
    float leaves = noise(at.xz * 2.6 + at.y * 2.1) * .5 + noise(at.zx * 6.1 - at.y * 4.7) * .5;
    leaves = mix(leaves, .5, smoothstep(120., 380., far));
    if (dot(normal, view) < .55 * leaves - .06) discard;
    vec3 rough = vec3(noise(at.xy * 2.3 + at.z), noise(at.zx * 2.3 + at.y), noise(at.yz * 2.3 + at.x)) - .5;
    normal = normalize(normal + rough * 1.3 * (1. - smoothstep(150., 420., far)));
    vec3 surface = green * (.45 + 1.15 * leaves) * (.42 + .75 * depth);
    float free = sunlit(at + vec3(0., 2., 0.), vec3(0), sun);
    vec3 color = lit(surface, normal, sun, .55 + .6 * depth, free);
    // the sun shines through the leaves at the edge
    color += surface * sunColour * .10 * pow(max(dot(-view, sun), 0.), 3.) * free;
    float high = at.y - (${GROUND.toFixed(1)});
    color += surface * STREET_LAMP * .22 * exp(-high / 5.) * smoothstep(.2, .7, night);
    gl_FragColor = vec4(withHaze(color), 1.);
    ${TO_SCREEN}
  }
`,
)

/** A crown of one or more lumps, 1 metre in radius, standing on the origin. */
function crownShape(lumps) {
  const parts = []
  for (let i = 0; i < lumps; i++) {
    const angle = i * 2.4
    const out = i === 0 ? 0 : 0.52
    const radius = lumps === 1 ? 1 : i === 0 ? 0.74 : between(0.42, 0.58)
    const [x, y, z] = [Math.cos(angle) * out, lumps === 1 ? 1.15 : i === 0 ? 1.35 : between(0.85, 1.5), Math.sin(angle) * out]
    const lump = new THREE.IcosahedronGeometry(1, lumps > 4 ? 2 : 1)
    const { position, normal } = lump.attributes
    const inner = new Float32Array(position.count)
    for (let k = 0; k < position.count; k++) {
      const v = new THREE.Vector3().fromBufferAttribute(position, k)
      const wave = 1 + 0.13 * Math.sin(v.x * 5 + i) * Math.sin(v.y * 6 + i * 2) + 0.09 * Math.sin(v.z * 9 + v.x * 4)
      v.multiplyScalar(radius * wave)
      position.setXYZ(k, x + v.x, y + v.y * 0.86, z + v.z)
      const n = v.normalize().multiplyScalar(0.6).add(new THREE.Vector3(x + v.x, y + v.y - 1.0, z + v.z).multiplyScalar(0.5)).normalize()
      normal.setXYZ(k, n.x, n.y, n.z)
      inner[k] = THREE.MathUtils.clamp((y + v.y * radius - 0.3) / 1.7, 0, 1)
    }
    lump.setAttribute('inner', new THREE.BufferAttribute(inner, 1))
    lump.deleteAttribute('uv')
    parts.push(lump)
  }
  if (lumps > 1) {
    const trunk = new THREE.CylinderGeometry(0.05, 0.085, 1.1, 5, 1, true).translate(0, 0.55, 0).toNonIndexed()
    trunk.deleteAttribute('uv')
    trunk.setAttribute('inner', new THREE.BufferAttribute(new Float32Array(trunk.attributes.position.count).fill(-1), 1))
    parts.push(trunk)
  }
  return mergeGeometries(parts)
}

function plantTrees(group) {
  const rings = [[0, 110, 6], [110, 260, 3], [260, 2000, 1]] // from, to, lumps
  for (const [from, to, lumps] of rings) {
    const here = trees.filter(({ x, z }) => Math.hypot(x, z) >= from && Math.hypot(x, z) < to)
    const root = []
    const leaf = []
    for (const { x, z, radius } of here) {
      root.push(x, GROUND, z, radius)
      const flowers = dice() < 0.045 && radius > 2
      const [r, g, b] = flowers ? oneOf(FLOWERS) : [between(0.05, 0.115), between(0.1, 0.165), between(0.02, 0.05)]
      leaf.push(r, g, b)
    }
    if (here.length) group.add(mesh(copies(crownShape(lumps), here.length, { root: [4, root], leaf: [3, leaf] }), treeMaterial))
  }
}

// ---------------------------------------------------------------- traffic

const DRIVE = `
  attribute vec4 lane, run; // lane: runs along z?, where across, height, +1 or -1. run: from, how long, where at first, speed
  vec3 ahead() { return lane.x > .5 ? vec3(0., 0., lane.w) : vec3(lane.w, 0., 0.); }
  vec3 onTheRoad(vec3 p) { // p.x forward, p.z to the right
    float s = run.x + mod(run.z + lane.w * run.w * clock, run.y);
    vec3 go = ahead(), right = vec3(-go.z, 0., go.x);
    vec3 middle = lane.x > .5 ? vec3(lane.y, lane.z, s) : vec3(s, lane.z, lane.y);
    return middle + go * p.x + vec3(0., p.y, 0.) + right * p.z;
  }
`

const carMaterial = material(
  `${DRIVE} attribute vec3 paint; attribute float part; varying vec3 tint, outward; varying float piece;`,
  `at = onTheRoad(position); vec3 g = ahead(); outward = g * normal.x + vec3(0., normal.y, 0.) + vec3(-g.z, 0., g.x) * normal.z; tint = paint; piece = part;`,
  `
  void main() {
    vec3 sun = toTown(sunDirection);
    vec3 normal = normalize(outward);
    vec3 view = normalize(seenFrom - at);
    vec3 surface = piece < .5 ? tint : piece < 1.5 ? vec3(.02, .024, .03) : piece < 2.5 ? vec3(.02) : vec3(.75, .52, .03);
    float free = sunlit(at + vec3(0., .5, 0.), normal, sun);
    vec3 color = lit(surface, normal, sun, .9, free);
    float shine = piece < 1.5 ? .06 + .5 * pow(1. - max(dot(view, normal), 0.), 4.) : 0.;
    vec3 mirrored = reflect(-view, normal);
    color += skyTowards(vec3(mirrored.x, abs(mirrored.y), mirrored.z), sun) * shine;
    color += sunColour * .12 * pow(max(dot(mirrored, sun), 0.), 90.) * free * step(piece, 1.5);
    color += surface * STREET_LAMP * .25 * smoothstep(.2, .7, night);
    gl_FragColor = vec4(withHaze(color), 1.);
    ${TO_SCREEN}
  }
`,
)

const LIGHTS_ON = 'smoothstep(.1, .45, night)'

/** Lamps you look into: always at least a dot, however far. kind 0 head lamps, 1 tail lamps, 2 street lamps. */
const lampMaterial = material(
  `${DRIVE} attribute float kind; varying vec2 inside; varying vec3 glow;`,
  `at = onTheRoad(vec3(0.)); inside = position.xy;
   vec3 c0 = cameraPosition - vec3(${MIDDLE_X.toFixed(3)}, 0., ${MIDDLE_Y.toFixed(3)});
   vec3 towards = vec3(c0.x * turned.x - c0.z * turned.y, c0.y, c0.x * turned.y + c0.z * turned.x) - at;
   float far = length(towards); towards /= far;
   float facing = dot(normalize(towards.xz), ahead().xz);
   float seen = kind < .5 ? smoothstep(.1, .75, facing) : kind < 1.5 ? smoothstep(.1, .7, -facing) : 1.;
   glow = (kind < .5 ? vec3(1.5, 1.35, 1.05) : kind < 1.5 ? vec3(1.3, .06, .03) : vec3(1.5, .92, .42)) * seen * ${LIGHTS_ON};
   float size = (kind < .5 ? .75 : kind < 1.5 ? .5 : .95) + far * .0021;
   vec3 right = normalize(cross(vec3(0., 1., 0.), towards)), up = cross(towards, right);
   at += (kind < 1.5 ? ahead() * (kind < .5 ? 2.2 : -2.2) : vec3(0.)) + right * position.x * size + up * position.y * size + towards * .6;`,
  `
  void main() {
    float d = length(inside);
    float core = smoothstep(.34, .12, d) + .28 * exp(-d * d * 5.) * smoothstep(1., .6, d);
    gl_FragColor = vec4(glow * core * (1. - veil), 1.);
    ${LIGHT_TO_SCREEN}
  }
`,
  { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending },
)

const poolMaterial = material(
  `${DRIVE} varying vec2 inside;`,
  'at = onTheRoad(vec3(position.x * 5. + 7.5, .06, position.y * 2.1)); inside = position.xy;',
  `
  void main() {
    float d = length(inside * vec2(1., 1.));
    gl_FragColor = vec4(vec3(.23, .20, .15) * smoothstep(1., .1, d) * ${LIGHTS_ON} * (1. - veil), 1.);
    ${LIGHT_TO_SCREEN}
  }
`,
  { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 },
)

/** A box that may be shorter at the top; part: 0 paint, 1 glass, 2 black, 3 yellow */
function block(x0, x1, y0, y1, half, part, slope = [0, 0, 0]) {
  const shape = new THREE.BoxGeometry(1, 1, 1)
  const { position } = shape.attributes
  for (let i = 0; i < position.count; i++) {
    const isTop = position.getY(i) > 0
    const x = position.getX(i) > 0 ? x1 - (isTop ? slope[0] : 0) : x0 + (isTop ? slope[1] : 0)
    position.setXYZ(i, x, isTop ? y1 : y0, Math.sign(position.getZ(i)) * (half - (isTop ? slope[2] : 0)))
  }
  const flat = shape.toNonIndexed()
  flat.computeVertexNormals()
  flat.deleteAttribute('uv')
  flat.setAttribute('part', new THREE.BufferAttribute(new Float32Array(flat.attributes.position.count).fill(part), 1))
  return flat
}
const wheels = (front, back, half) => [front, back].map((x) => block(x - 0.31, x + 0.31, 0, 0.62, half, 2))

const VEHICLES = {
  car: mergeGeometries([
    block(-2.05, 2.05, 0.28, 0.86, 0.86, 0, [0.12, 0.05, 0.05]),
    block(-1.75, 1.05, 0.86, 1.42, 0.78, 1, [0.75, 0.45, 0.14]),
    block(-1.2, 0.25, 1.42, 1.46, 0.62, 0),
    ...wheels(1.3, -1.25, 0.88),
  ]),
  auto: mergeGeometries([block(-1.3, 1.2, 0.3, 0.95, 0.62, 0, [0.35, 0, 0]), block(-1.25, 0.75, 0.95, 1.5, 0.55, 1), block(-1.3, 0.85, 1.5, 1.72, 0.64, 3, [0.2, 0.1, 0.1]), ...wheels(0.95, -0.85, 0.6)]),
  bus: mergeGeometries([block(-5.2, 5.2, 0.4, 1.35, 1.25, 0), block(-5.15, 5.22, 1.35, 2.35, 1.23, 1), block(-5.2, 5.15, 2.35, 3.05, 1.25, 0, [0.1, 0.1, 0.1]), ...wheels(3.4, -3.2, 1.2)]),
}
const CAR_PAINTS = [[0.75, 0.75, 0.74], [0.8, 0.8, 0.8], [0.42, 0.43, 0.45], [0.05, 0.05, 0.055], [0.35, 0.03, 0.03], [0.06, 0.13, 0.32], [0.3, 0.27, 0.22]]
const AUTO_PAINTS = [[0.03, 0.03, 0.03], [0.03, 0.2, 0.08]]
const BUS_PAINTS = [[0.5, 0.04, 0.03], [0.1, 0.25, 0.5], [0.62, 0.6, 0.55]]

function driveTraffic(group) {
  const found = { car: [], auto: [], bus: [] }
  /** One lane: everybody in it is equally fast, so nobody drives through another. */
  const lane = (alongZ, across, height, way, from, long, speed, gap, slow) => {
    for (let s = between(0, gap); s < long - 14; ) {
      const roll = dice()
      const kind = slow && roll < 0.3 ? 'auto' : roll > (slow ? 0.94 : 0.97) ? 'bus' : 'car'
      const paint = oneOf({ car: CAR_PAINTS, auto: AUTO_PAINTS, bus: BUS_PAINTS }[kind])
      found[kind].push({ lane: [alongZ, across, height, way], run: [from, long, s, speed], paint })
      s += (kind === 'bus' ? 16 : 9) + gap * between(0.15, 1.7)
    }
  }
  // keeping left: who drives away from you is on the left
  for (const way of [-1, 1])
    for (const [i, speed] of [[0, 17], [1, 14], [2, 10.5]])
      lane(1, FLYOVER.x + way * (1.2 + 3.4 * (i + 0.5)), FLYOVER.top, way, -1000, 1700, speed + way * 0.6, 24, i === 2)
  for (const way of [-1, 1])
    for (const [i, speed] of [[0, 11.5], [1, 9.5], [2, 7]])
      lane(0, AVENUE.z - way * (1.2 + 3.4 * (i + 0.5)), GROUND, way, -520, 1040, speed + way * 0.4, 15, i > 0)
  for (let row = 1; row < 5; row++) for (const way of [-1, 1]) lane(0, AVENUE.z - row * BLOCK.deep - way * 2.2, GROUND, way, -600, 1200, 8 + row * 0.7, 30, true)

  // parked: they stand, with their lamps off
  for (const [x, y, paint] of tower ? everywhere('cars') : []) found.car.push({ lane: [1, -x, GROUND + 0.03, paint % 2 ? 1 : -1], run: [y, 1e6, 0, 0], paint: CAR_PAINTS[(paint * 3) % 7], isParked: true })

  const lamps = { lane: [], run: [], kind: [] }
  const pools = { lane: [], run: [] }
  for (const [kind, list] of Object.entries(found)) {
    const values = { lane: [4, list.flatMap((one) => one.lane)], run: [4, list.flatMap((one) => one.run)], paint: [3, list.flatMap((one) => one.paint)] }
    group.add(mesh(copies(VEHICLES[kind], list.length, values), carMaterial))
    for (const { lane: [z, across, height, way], run, isParked } of list) {
      if (isParked) continue
      for (const lamp of [0, 1]) {
        lamps.lane.push(z, across, height + 0.75, way)
        lamps.run.push(...run)
        lamps.kind.push(lamp)
      }
      if (Math.abs(across - AVENUE.z) < 14 || z) {
        pools.lane.push(z, across, height, way)
        pools.run.push(...run)
      }
    }
  }
  const still = (z, across, height, s) => {
    lamps.lane.push(z, across, height, 1)
    lamps.run.push(s, 1e6, 0, 0)
    lamps.kind.push(2)
  }
  for (let s = -896; s < 700; s += 28) for (const side of [-1, 1]) still(1, FLYOVER.x + side * 1.6, FLYOVER.top + 8.6, s + 14)
  for (let s = -420; s < 420; s += 28) for (const side of [-1, 1]) if (Math.abs(s + 14 - FLYOVER.x) > 13) still(0, AVENUE.z + side * (AVENUE.half - 1), GROUND + 7.6, s + 14)
  for (let row = 1; row < 6; row++) for (let s = -560; s < 560; s += 28) still(0, AVENUE.z - row * BLOCK.deep - STREET, GROUND + 7, s + 14)

  const square = new THREE.PlaneGeometry(2, 2)
  const lamp = mesh(copies(square, lamps.kind.length, { lane: [4, lamps.lane], run: [4, lamps.run], kind: [1, lamps.kind] }), lampMaterial)
  const pool = mesh(copies(square, pools.run.length / 4, { lane: [4, pools.lane], run: [4, pools.run] }), poolMaterial)
  pool.renderOrder = 1
  lamp.renderOrder = 2
  poolMaterial.side = THREE.DoubleSide
  group.add(pool, lamp)
}

/** Poles with an arm, on the flyover and along the avenue. */
function lampPosts() {
  const parts = []
  for (let z = -420; z < 300; z += 28) {
    parts.push(box(0.16, 8.6, 0.16, FLYOVER.x, FLYOVER.top + 4.3, z + 14), box(3.4, 0.12, 0.14, FLYOVER.x, FLYOVER.top + 8.65, z + 14))
  }
  for (let x = -280; x < 280; x += 28)
    for (const side of [-1, 1]) {
      if (Math.abs(x + 14 - FLYOVER.x) <= 13) continue
      parts.push(box(0.15, 7.6, 0.15, x + 14, GROUND + 3.8, AVENUE.z + side * (AVENUE.half + 0.5)), box(0.12, 0.1, 1.6, x + 14, GROUND + 7.65, AVENUE.z + side * (AVENUE.half - 0.3)))
    }
  return mergeGeometries(parts)
}

// ---------------------------------------------------------------- all together

const isStill = matchMedia('(prefers-reduced-motion: reduce)').matches
const FRAME = 1 / 30
let sinceFrame = 0

/** The traffic goes on while you can see a window: 30 pictures a second are enough for it. */
export function moveTown(seconds) {
  if (isStill || !heights.value || state.mode !== 'walk' || !canSeeOut()) return
  clock.value += seconds
  sinceFrame += seconds
  if (sinceFrame < FRAME) return
  sinceFrame %= FRAME
  state.framesToDraw = Math.max(state.framesToDraw, 1)
}

const look = new THREE.Vector3()
function canSeeOut() {
  camera.getWorldDirection(look)
  const near = state.room ? [state.room, ...(plan.nb[state.room] || [])] : []
  return plan.glass.some(([room, , , , , x, y]) => near.includes(room) && (look.x * x + look.z * y > -0.25 || (room === state.room && plan.types[room] === 'balcony')))
}

export function buildTown() {
  const group = new THREE.Group()
  group.position.set(MIDDLE_X, 0, MIDDLE_Y)
  group.rotation.y = turn
  fillTown()
  heights.value = mapOfHeights()

  const ground = new THREE.PlaneGeometry(tower ? 9000 : 3000, tower ? 9000 : 3000).rotateX(-Math.PI / 2).translate(0, GROUND, 0)
  group.add(mesh(ground, groundMaterial), mesh(flyoverShape(), flyoverMaterial), mesh(lampPosts(), flyoverMaterial))

  const shape = new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0)
  group.add(
    mesh(
      copies(shape, boxes.length, {
        middle: [3, boxes.flatMap((one) => one.middle)],
        sizes: [3, boxes.flatMap((one) => one.size)],
        paint: [3, boxes.flatMap((one) => one.paint)],
        style: [2, boxes.flatMap((one) => [one.kind, one.own])],
      }),
      facadeMaterial,
    ),
  )
  plantTrees(group)
  driveTraffic(group)
  return group
}
