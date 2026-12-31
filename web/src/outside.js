// The world around the flat: sky, sun disc, clouds, stars and hills. The town is in town.js.
import * as THREE from 'three'
import { day } from './daylight.js'
import { PAPER, packed, scene } from './setup.js'
import { buildTown } from './town.js'

const uniforms = {
  night: day.night,
  veil: day.veil,
  skyTop: day.skyTop,
  skyAtSun: day.skyAtSun,
  skyOpposite: day.skyOpposite,
  skyLight: day.skyLight,
  sunDirection: day.sunDirection,
  sunColour: day.sunColour,
}

const UNIFORMS = `
  uniform float night, veil;
  uniform vec3 skyTop, skyAtSun, skyOpposite, skyLight, sunDirection, sunColour;
`

const TO_SCREEN = `
  #include <tonemapping_fragment>
  gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(${PAPER.toArray().map((part) => part.toFixed(4)).join()}), veil);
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

      // thin clouds, long towards the horizon; a low sun colours them from below
      if (height > .015) {
        vec2 p = look.xz / (height + .10) * vec2(1.1, 1.7);
        p += (vec2(noise(p * 1.3), noise(p * 1.3 + 9.)) - .5) * .7;
        float cloud = noise(p) * .46 + noise(p * 2.1) * .26 + noise(p * 4.3) * .15 + noise(p * 9.) * .08 + noise(p * 19.) * .05;
        float cover = smoothstep(.47, .76, cloud) * smoothstep(.015, .14, height);
        float low = smoothstep(.30, .02, sunDirection.y) * smoothstep(-.12, .0, sunDirection.y);
        vec3 cloudColor = mix(horizon * .9 + sunColour * .018 + .05 * (1. - night), mix(skyAtSun * 1.25, skyOpposite * 1.5, .5 - .5 * towardsSun), low);
        cloudColor *= mix(1.12, .72, smoothstep(.6, .9, cloud));
        color = mix(color, cloudColor, cover * .72);
      }

      // stars
      vec3 cell = floor(look * ${packed.tower ? '620.' : '260.'});
      color += night * night * step(${packed.tower ? '.9992' : '.9985'}, hash(cell)) * smoothstep(.05, .3, height) * .5 * hash(cell + 7.);

      // the disc of the sun
      color += sunColour * 2. * smoothstep(.99985, .99993, dot(look, sunDirection));

      // hills on the horizon, two rows of them
      ${packed.tower ? `// all round without a seam
      vec2 round = lookFlat.xz * 5.;
      #define hills(times, row) noise(round * times + row)` : `float around = atan(look.x, look.z) * 5.;
      #define hills(times, row) noise(vec2(around * times, row))`}
      float back = .030 + .030 * hills(1., 3.) + .012 * hills(3.3, 8.);
      float front = .012 + .026 * hills(1.4, 21.) + .009 * hills(4.1, 5.);
      vec3 shade = skyLight * vec3(.020, .026, .030);
      color = mix(color, mix(horizon, shade, .30), smoothstep(-.0012, .0012, back - look.y));
      color = mix(color, mix(horizon, shade, .52), smoothstep(-.0012, .0012, front - look.y));

      gl_FragColor = vec4(color, 1.);
      ${TO_SCREEN}
    }
  `,
})

export const outside = { group: new THREE.Group() } // hidden in the view from above
const sky = new THREE.Mesh(new THREE.SphereGeometry(700, 48, 32), skyMaterial)
sky.renderOrder = -10 // first: the town goes on behind it
outside.group.add(sky)
if (!packed.house) outside.group.add(buildTown()) // a house shows its own street
scene.add(outside.group)
