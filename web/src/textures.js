// The pictures packed into the page: light maps and the tiling surfaces.
import * as THREE from 'three'
import { packed, readPieces } from './setup.js'
import { bytesOfText } from './unpack.js'

const loading = []

function loadTexture(source) {
  const texture = new THREE.Texture()
  texture.flipY = false
  texture.userData.source = source
  texture.onUpdate = () => texture.image.close?.() // the graphics card has it now: free the memory
  loading.push(fill(texture))
  return texture
}

async function fill(texture) {
  texture.image = await unpackPicture(texture.userData.source)
  texture.needsUpdate = true
}

/** Unpacked in the background: an ordinary image would hold up the first frame that shows it. */
async function unpackPicture(source) {
  const [head, text] = source.split(',')
  const file = new Blob([bytesOfText(text)], { type: head.slice(5, head.indexOf(';')) })
  try {
    return await createImageBitmap(file, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })
  } catch {
    const image = new Image() // an older browser
    image.src = source
    await image.decode()
    return image
  }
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
/** The same for the flat without furniture, once somebody asks for it. */
export let emptyMaps = null

/** Only one of the two stays on the graphics card: each takes about 200 MB there. -> frees the other one */
export async function loadLight(isEmpty) {
  if (!emptyMaps) {
    // the light of the empty rooms is the last thing in the page
    if (document.readyState === 'loading') await new Promise((done) => addEventListener('DOMContentLoaded', done, { once: true }))
    emptyMaps = mapValues(readPieces('later').maps, (sources) => sources.map(loadLightMap))
    await allTexturesLoaded()
  } else await Promise.all(Object.values(isEmpty ? emptyMaps : lightMaps).flat().map(fill))
  return () => {
    for (const map of Object.values(isEmpty ? lightMaps : emptyMaps).flat()) map.dispose()
  }
}

export const surfaces = mapValues(packed.tex, loadSurface)
