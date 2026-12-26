// The pictures packed into the page: light maps and the tiling surfaces.
import * as THREE from 'three'
import { packed } from './setup.js'

const loader = new THREE.TextureLoader()
const loading = []

function loadTexture(source) {
  let texture
  loading.push(
    new Promise((loaded, failed) => {
      texture = loader.load(source, loaded, undefined, failed)
    }),
  )
  texture.flipY = false
  return texture
}

export const allTexturesLoaded = () => Promise.all(loading)

function loadLightMap(source) {
  const texture = loadTexture(source)
  texture.channel = 1
  texture.generateMipmaps = false
  texture.minFilter = THREE.LinearFilter
  return texture
}

function loadSurface({ src, size, normal }) {
  const texture = loadTexture(src)
  if (!normal) texture.colorSpace = THREE.SRGBColorSpace
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping
  texture.repeat.set(1 / size[0], 1 / size[1]) // size is in metres
  texture.anisotropy = 8
  return texture
}

const mapValues = (object, change) =>
  Object.fromEntries(Object.entries(object).map(([key, value]) => [key, change(value)]))

/** room -> [night, own lamps, neighbours in threes..., daylight] */
export const lightMaps = mapValues(packed.maps, (sources) => sources.map(loadLightMap))
export const surfaces = mapValues(packed.tex, loadSurface)
