// Turn the packed model back into a .glb file, see web/shrink.py.

/** base64 -> bytes */
export function bytesOfText(text) {
  const characters = atob(text)
  const bytes = new Uint8Array(characters.length)
  for (let i = 0; i < characters.length; i++) bytes[i] = characters.charCodeAt(i)
  return bytes
}

export async function unpackModel(bytes) {
  if (startsWith(bytes, 0x1f, 0x8b)) bytes = await gunzip(bytes)
  if (startsWith(bytes, 0x67, 0x6c)) return bytes.buffer // "gl": it was never packed

  const [textLength, contentLength] = new Uint32Array(bytes.buffer, 0, 2)
  const text = bytes.subarray(8, 8 + textLength)
  const file = new ArrayBuffer(28 + textLength + contentLength)
  const head = new Uint32Array(file, 0, 5)
  head.set([0x46546c67, 2, file.byteLength, textLength, 0x4e4f534a]) // "glTF", version, length, "JSON"
  new Uint8Array(file, 20).set(text)
  new Uint32Array(file, 20 + textLength, 2).set([contentLength, 0x004e4942]) // "BIN"

  let from = 8 + textLength
  for (const { byteOffset = 0, byteLength, packed } of JSON.parse(new TextDecoder().decode(text)).bufferViews) {
    const to = 28 + textLength + byteOffset
    if (packed) from += unpackNumbers(bytes, from, file, to, packed)
    else {
      new Uint8Array(file, to, byteLength).set(bytes.subarray(from, from + byteLength))
      from += byteLength
    }
  }
  return file
}

const startsWith = (bytes, first, second) => bytes[0] === first && bytes[1] === second

const gunzip = async (bytes) =>
  new Uint8Array(
    await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(),
  )

/** count rows of `width` numbers, column after column, as differences, first bytes first. -> bytes read */
function unpackNumbers(bytes, from, file, to, [count, width, steps, size]) {
  const Kind = steps ? Float32Array : size === 2 ? Uint16Array : Uint32Array
  const values = new Kind(file, to, count * width)
  const all = count * width
  for (let column = 0, i = from; column < width; column++) {
    let value = 0
    for (let row = column; row < all; row += width, i++) {
      const folded = bytes[i] | (bytes[i + all] << 8) | (bytes[i + 2 * all] << 16) | (bytes[i + 3 * all] << 24)
      value += (folded >>> 1) ^ -(folded & 1)
      values[row] = steps ? value / steps : value
    }
  }
  return all * 4
}
