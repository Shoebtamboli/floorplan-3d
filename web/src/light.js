// How the light of all the switches is added up on a surface.
//
// Light adds up. For every room there is one map for the night outside, one for daylight, one for its own
// lamps and one for each neighbour's lamps. The shader multiplies each by how far that lamp is on.
// Things without maps (doors, plants, curtains) take the average light of their room instead.
import * as THREE from 'three'
import { OUTSIDE, day } from './daylight.js'
import { POLISHED, reflection } from './floor-reflection.js'
import { openness } from './movables.js'
import { probeFor } from './probe.js'
import { LAMP_COLOUR, floorOf, floors, level, packed, plan, surroundings } from './setup.js'
import { emptyMaps, lightMaps } from './textures.js'

const NO_LIGHT = { night: [0.02, 0.03, 0.06], own: [0, 0, 0], day: [0.1, 0.11, 0.12], nb: [] }

/** Daylight spans a huge range; press it together so deep rooms stay readable. The shader does the same. */
export const pressDaylight = (value, green) => value * 0.6 * Math.max(green, 0.0025) ** -0.4 + 0.013

export const averageLight = {}
for (const [room, average] of Object.entries(packed.avg)) {
  const green = average.day[1]
  averageLight[room] = { ...average, day: average.day.map((value) => pressDaylight(value, green)) }
}

// ---------------------------------------------------------------- light from the next room

const links = {} // 'room<neighbour' -> { neighbour, door, level }

function lightFrom(neighbour, room) {
  const key = `${room}<${neighbour}`
  links[key] ||= { room, neighbour, level: { value: level[neighbour].value } }
  return links[key].level
}

/** A neighbour's lamp counts as much as the door between the two rooms is open. */
export function updateNeighbourLight(doorBetween) {
  for (const link of Object.values(links)) {
    const door = doorBetween(link.room, link.neighbour)
    link.level.value = level[link.neighbour].value * (door ? openness(door) : 1)
  }
}

// ---------------------------------------------------------------- the shader

const cubed = (name) => `${name} * ${name} * ${name}`
const number = (value) => Number(value).toFixed(4)

/** Maps hold the cube root of the light, which keeps the dark end smooth. */
function bakedLight(neighbours, dayMap) {
  const lines = [
    'vec3 nightMap = texture2D(lightMap, vLightMapUv).rgb;',
    `vec3 light = ${cubed('nightMap')} * mapPeaks.x * night;`,

    `vec3 daylight = texture2D(roomMap${dayMap}, vLightMapUv).rgb;`,
    `daylight = ${cubed('daylight')} * mapPeaks.y;`,
    'daylight = daylight * .6 * pow(max(daylight.g, .0025), -.4) + .013;',
    'light += daylight * skyLight + sunBounce * smoothstep(0., .16, daylight.g);',

    'vec3 ownMap = texture2D(roomMap0, vLightMapUv).rgb;',
    `light += ${cubed('ownMap')} * mapPeaks.z * ownLevel;`,
  ]
  // three neighbours share one picture: red, green and blue
  for (let first = 0; first < neighbours; first += 3) {
    const map = `neighbourMap${first}`
    lines.push(`vec3 ${map} = texture2D(roomMap${1 + first / 3}, vLightMapUv).rgb;`)
    lines.push(`${map} = ${cubed(map)};`)
    for (let i = first; i < Math.min(first + 3, neighbours); i++)
      lines.push(
        `light += lampColour * ${map}.${'rgb'[i - first]} * neighbourPeaks[${i}] * neighbourLevel${i};`,
      )
  }
  return lines.join('\n')
}

/** Average light, a little stronger on what faces up. */
function averagedLight(neighbours, isSheer) {
  const lines = [
    'vec3 light = averageNight * night + averageOwn * ownLevel + averageDay * skyLight + sunBounce * .7;',
  ]
  for (let i = 0; i < neighbours; i++)
    lines.push(`light += lampColour * averageNeighbour[${i}] * neighbourLevel${i};`)
  if (isSheer) lines.push('light += skyLight * .10 + sunBounce * .6;') // daylight shines through
  lines.push('light *= .75 + .45 * inverseTransformDirection(geometryNormal, viewMatrix).y;')
  return lines.join('\n')
}

/** Five blurred looks at the reflected room, stronger the flatter you look along the floor. */
function reflectedRoom({ strength, blur }) {
  return `
    vec2 spot = reflectedAt.xy / reflectedAt.w;
    vec3 reflected = textureLod(reflectionPicture, spot, ${number(blur)}).rgb * .4;
    for (int i = 0; i < 4; i++) {
      float angle = float(i) * 1.5708 + .6;
      vec2 aside = vec2(cos(angle), sin(angle)) * ${number(blur * 0.0022)};
      reflected += textureLod(reflectionPicture, spot + aside, ${number(blur + 0.6)}).rgb * .15;
    }
    float grazing = pow(1. - saturate(dot(geometryNormal, geometryViewDir)), 5.);
    reflectedLight.indirectSpecular +=
      reflectionOn * min(reflected, vec3(3.)) * (.04 + .96 * grazing) * ${number(strength)};
  `
}

function declarations(neighbours, isBaked, maps, polish, isProbed) {
  const lines = ['uniform float ownLevel, night;', 'uniform vec3 lampColour, skyLight, sunBounce;']
  for (let i = 0; i < neighbours; i++) lines.push(`uniform float neighbourLevel${i};`)
  if (isProbed) lines.push('uniform float probeOn;')
  if (isBaked) {
    lines.push('uniform vec3 mapPeaks;', 'uniform float neighbourPeaks[6];')
    for (let i = 0; i < maps; i++) lines.push(`uniform sampler2D roomMap${i};`)
  } else {
    lines.push('uniform vec3 averageNight, averageOwn, averageDay;', 'uniform float averageNeighbour[6];')
  }
  if (polish)
    lines.push(
      'uniform float reflectionOn;',
      'uniform sampler2D reflectionPicture;',
      'varying vec4 reflectedAt;',
    )
  return lines.join('\n') + '\n'
}

// ---------------------------------------------------------------- putting it on a material

const vector = (values) => ({ value: new THREE.Vector3(...values) })
const upToSix = (values) => ({ value: Array.from({ length: 6 }, (_, i) => values[i] || 0) })

const isOutside = (room) => plan.types[room] === 'terrace'

const mapsOf = (room, isBaked) => (isBaked === 'empty' ? emptyMaps : lightMaps)[room]

/** The figures of one room go in as values, not as code: then all rooms share a few shaders. */
function roomValues(room, neighbours, isBaked) {
  const values = {
    ownLevel: level[room] || { value: 0 },
    lampColour: { value: LAMP_COLOUR },
    skyLight: isOutside(room) ? day.skyLightOutside : day.skyLight,
    night: day.night,
    sunBounce: day.sunBounce[room] || { value: new THREE.Vector3() },
  }
  neighbours.forEach((neighbour, i) => {
    values[`neighbourLevel${i}`] = neighbour ? lightFrom(neighbour, room) : { value: 0 }
  })
  if (isBaked) {
    const peaks = (isBaked === 'empty' ? packed.empty : packed).max[room]
    values.mapPeaks = vector([peaks.night, peaks.day, peaks.own])
    values.neighbourPeaks = upToSix(peaks.nb)
    mapsOf(room, isBaked).slice(1).forEach((map, i) => (values[`roomMap${i}`] = { value: map }))
  } else {
    const average = averageLight[room] || NO_LIGHT
    values.averageNight = vector(average.night)
    values.averageOwn = vector(average.own)
    values.averageDay = vector(average.day)
    values.averageNeighbour = upToSix(average.nb)
  }
  return values
}

/** Light a material the way its room is lit, by its light maps or by the room's average light. */
export function lightLike(room, material, isBaked) {
  const neighbours = [...(plan.nb[room] || [])]
  const slots = isBaked ? Math.ceil(neighbours.length / 3) * 3 : 6
  while (neighbours.length < slots) neighbours.push(null) // the same count gives the same shader

  const polish = POLISHED[material.name]
  const isSheer = material.name === 'sheer'
  const values = roomValues(room, neighbours, isBaked)
  if (polish) {
    values.reflectionOn = reflection.isOn[Math.max(0, floors.indexOf(floorOf[room]))]
    values.reflectionPicture = reflection.picture
    values.reflectionMatrix = reflection.matrix
  }
  const probeOn = probeFor(room, material)
  if (probeOn) values.probeOn = probeOn
  const maps = isBaked ? mapsOf(room, isBaked).length - 1 : 0
  if (isBaked) material.lightMap = mapsOf(room, isBaked)[0]
  material.envMap = surroundings
  material.dithering = true
  material.shadowSide = THREE.DoubleSide

  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, values)
    const light = isBaked
      ? bakedLight(neighbours.length, maps - 1)
      : averagedLight(neighbours.length, isSheer)
    shader.fragmentShader =
      declarations(neighbours.length, isBaked, maps, polish, probeOn) +
      shader.fragmentShader.replace(
        '#include <lights_fragment_maps>',
        `${light}
        irradiance += light * PI;
        radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness)
          * ${probeOn ? 'mix(.015 + min(dot(light, vec3(.33)), 1.2) * .34, 1., probeOn)' : '(.015 + min(dot(light, vec3(.33)), 1.2) * .34)'}${polish ? ' * (1. - reflectionOn)' : ''};
        ${polish ? reflectedRoom(polish) : ''}
        ${isOutside(room) ? `reflectedLight.directDiffuse *= ${number(OUTSIDE)}; reflectedLight.directSpecular *= ${number(OUTSIDE)};` : ''}`,
      )
    if (isSheer) // thin where you look straight through a fold, thick along its side
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <opaque_fragment>',
        `diffuseColor.a = 1. - pow(.52, 1. / max(abs(dot(normal, normalize(vViewPosition))), .12));
        #include <opaque_fragment>`,
      )
    if (polish)
      shader.vertexShader =
        'uniform mat4 reflectionMatrix;\nvarying vec4 reflectedAt;\n' +
        shader.vertexShader.replace(
          '#include <project_vertex>',
          `#include <project_vertex>
          reflectedAt = reflectionMatrix * modelMatrix * vec4(transformed, 1.);`,
        )
  }
  const polishKey = polish ? `${polish.strength}/${polish.blur}` : ''
  material.customProgramCacheKey = () => [neighbours.length, Boolean(isBaked), polishKey, isSheer, isOutside(room), Boolean(probeOn)].join()
  return material
}
