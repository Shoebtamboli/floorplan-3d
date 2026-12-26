// The world around the flat: sky, sun disc, clouds, stars, and the town with its trees.
// model.js puts the houses in; this file only says how all of it looks.
import * as THREE from 'three'
import { day } from './daylight.js'
import { scene } from './setup.js'

const uniforms = {
  night: day.night,
  skyTop: day.skyTop,
  skyAtSun: day.skyAtSun,
  skyOpposite: day.skyOpposite,
  skyLight: day.skyLight,
  sunDirection: day.sunDirection,
  sunColour: day.sunColour,
}

const UNIFORMS = `
  uniform float night;
  uniform vec3 skyTop, skyAtSun, skyOpposite, skyLight, sunDirection, sunColour;
`

const TO_SCREEN = `
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
`

// ---------------------------------------------------------------- sky

const skyMaterial = new THREE.ShaderMaterial({
  uniforms,
  side: THREE.BackSide,
  depthWrite: false,
  vertexShader: `
    varying vec3 direction;
    void main() {
      direction = position;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
    }
  `,
  fragmentShader: `
    ${UNIFORMS}
    varying vec3 direction;

    float hash(vec3 p) {
      return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453);
    }

    float noise(vec2 p) {
      vec2 cell = floor(p);
      vec2 f = fract(p);
      f = f * f * (3. - 2. * f);
      float lower = mix(hash(cell.xyy), hash((cell + vec2(1, 0)).xyy), f.x);
      float upper = mix(hash((cell + vec2(0, 1)).xyy), hash((cell + 1.).xyy), f.x);
      return mix(lower, upper, f.y);
    }

    void main() {
      vec3 look = normalize(direction);
      float height = max(look.y, 0.);

      // from the horizon up to the zenith; the horizon is warmer on the side of the sun
      vec3 lookFlat = normalize(vec3(look.x, 0., look.z) + 1e-5);
      vec3 sunFlat = normalize(vec3(sunDirection.x, 0., sunDirection.z) + 1e-5);
      float towardsSun = dot(lookFlat, sunFlat) * .5 + .5;
      vec3 horizon = mix(skyOpposite, skyAtSun, towardsSun * towardsSun);
      vec3 color = mix(horizon, skyTop, pow(smoothstep(0., .75, height), .55));

      // haze around the sun
      float nearSun = max(dot(look, sunDirection), 0.);
      color += sunColour * (.035 * pow(nearSun, 24.) + .10 * pow(nearSun, 350.));

      // thin clouds
      if (height > .02) {
        vec2 p = look.xz / (height + .12) * 1.5;
        float cloud = noise(p) * .5 + noise(p * 2.1) * .27 + noise(p * 4.3) * .15 + noise(p * 9.) * .08;
        float cover = smoothstep(.55, .78, cloud) * smoothstep(.02, .18, height);
        vec3 cloudColor = horizon * .9 + sunColour * .018 + .05 * (1. - night);
        color = mix(color, cloudColor, cover * .55);
      }

      // stars
      vec3 cell = floor(look * 260.);
      color += night * night * step(.9985, hash(cell)) * smoothstep(.05, .3, height) * .5 * hash(cell + 7.);

      // the disc of the sun
      color += sunColour * 2. * smoothstep(.99985, .99993, dot(look, sunDirection));

      gl_FragColor = vec4(color, 1.);
      ${TO_SCREEN}
    }
  `,
})

// ---------------------------------------------------------------- town and trees

const TOWN_VERTEX = `
  varying vec3 world, worldNormal;
  void main() {
    world = (modelMatrix * vec4(position, 1.)).xyz;
    worldNormal = mat3(modelMatrix) * normal;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
  }
`

const TOWN_START = `
  ${UNIFORMS}
  varying vec3 world, worldNormal;

  float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
  }

  float noise(vec2 p) {
    vec2 cell = floor(p);
    vec2 f = fract(p);
    f = f * f * (3. - 2. * f);
    float lower = mix(hash(cell), hash(cell + vec2(1, 0)), f.x);
    float upper = mix(hash(cell + vec2(0, 1)), hash(cell + 1.), f.x);
    return mix(lower, upper, f.y);
  }

  vec3 daylightOn(vec3 surface, vec3 normal) {
    return surface * (
      skyLight * .16 * (.6 + .4 * normal.y)
      + sunColour * max(dot(normal, sunDirection), 0.) * .318
      + vec3(.006, .007, .011) * night
    );
  }

  // what is far away takes the colour of the horizon
  vec3 withHaze(vec3 color, float reach) {
    float towardsSun = dot(normalize(world.xz), normalize(sunDirection.xz + 1e-5)) * .5 + .5;
    vec3 horizon = mix(skyOpposite, skyAtSun, towardsSun * towardsSun);
    return mix(color, horizon, (1. - exp(-length(world) / reach)) * (1. - .75 * night));
  }
`

const HOUSES = `
  ${TOWN_START}
  void main() {
    vec2 facade = vec2(world.x - world.z, world.y) * vec2(.62, .40);
    vec2 inTile = fract(facade);
    float pane = step(.45, inTile.x) * step(.45, inTile.y) * step(abs(worldNormal.y), .5);
    float house = hash(floor(vec2(world.x * .05, world.z * .05)));
    vec3 wall = mix(vec3(.50, .47, .43), vec3(.62, .60, .58), house) * mix(1., .28, pane);

    vec3 color = daylightOn(wall, normalize(worldNormal));
    float isLampOn = step(.86, hash(floor(facade)));
    color += vec3(1.1, .72, .37) * pane * isLampOn * smoothstep(.25, .9, night);
    gl_FragColor = vec4(withHaze(color, 420.), 1.);
    ${TO_SCREEN}
  }
`

const TREES = `
  ${TOWN_START}
  void main() {
    float patches =
      noise(world.xz * .22) * .45
      + noise(world.xz * .9 + world.y) * .35
      + noise(world.xz * 2.7 + world.y * 2.) * .2;
    vec3 green = mix(vec3(.035, .07, .02), vec3(.12, .17, .06), patches);

    // leaves: a ragged edge, a rough surface and dark gaps
    vec3 normal = normalize(worldNormal);
    float leaves = noise(world.xz * 3.1 + world.y * 2.3) * .55 + noise(world.zx * 7.3 - world.y * 5.1) * .45;
    bool isCrown = world.y > -29.9;
    if (isCrown && dot(normal, normalize(cameraPosition - world)) < .62 * leaves - .02) discard;
    vec3 rough = vec3(
      noise(world.xy * 2.7 + world.z),
      noise(world.zx * 2.7 + world.y),
      noise(world.yz * 2.7 + world.x)
    );
    normal = normalize(normal + (rough - .5) * 1.7);
    green *= .45 + 1.1 * leaves;
    green *= .35 + .9 * smoothstep(-31., -22., world.y);

    gl_FragColor = vec4(withHaze(daylightOn(green, normal), 170.), 1.);
    ${TO_SCREEN}
  }
`

const townMaterial = (fragmentShader) =>
  new THREE.ShaderMaterial({ uniforms, vertexShader: TOWN_VERTEX, fragmentShader })

export const outside = {
  group: new THREE.Group(), // hidden in the view from above
  cityMaterial: townMaterial(HOUSES),
  treeMaterial: townMaterial(TREES),
}
outside.group.add(new THREE.Mesh(new THREE.SphereGeometry(700, 48, 32), skyMaterial))
scene.add(outside.group)
