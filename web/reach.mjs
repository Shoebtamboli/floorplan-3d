// Flood fill with the page's own body radius: which rooms can you walk to from the front door?
import fs from 'fs'
const S = JSON.parse(fs.readFileSync(process.env.FLAT + '/scene.json')),
  R = 0.17,
  START = S.start
const ok = (x, y) =>
  S.col.every(([a, b, c, d]) => {
    const dx = x - Math.min(Math.max(x, a), c),
      dy = y - Math.min(Math.max(y, b), d)
    return dx * dx + dy * dy >= R * R - 1e-9
  })
const room = (x, y) =>
  Object.keys(S.rooms).find((n) => S.rooms[n].some((r) => x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3]))
for (const [n, [x, y]] of Object.entries(START))
  if (!ok(x, y) || room(x, y) !== n)
    console.log(
      'START blocked',
      n,
      room(x, y),
      S.col.filter(([a, b, c, d]) => x > a - R && x < c + R && y > b - R && y < d + R),
    )
const h = 0.03,
  key = (i, j) => i + ',' + j,
  q = [[Math.round(START[S.entry][0] / h), Math.round(START[S.entry][1] / h)]],
  seen = new Set([key(...q[0])]),
  area = {}
while (q.length) {
  const [i, j] = q.pop(),
    r = room(i * h, j * h)
  if (r) area[r] = (area[r] || 0) + h * h
  for (const [a, b] of [
    [1, 0],
    [-1, 0],
    [0, 1],
    [0, -1],
  ]) {
    const k = key(i + a, j + b)
    if (!seen.has(k) && Math.abs(i * h) < 30 && Math.abs(j * h) < 30 && ok((i + a) * h, (j + b) * h)) {
      seen.add(k)
      q.push([i + a, j + b])
    }
  }
}
for (const n in S.rooms)
  console.log((area[n] ? 'reach ' : 'BLOCKED ') + n, (area[n] || 0).toFixed(1), 'm2 walkable')
const out = [...seen].filter((k) => {
  const [i, j] = k.split(',').map(Number)
  return i * h < S.box[0] - 0.1 || i * h > S.box[2] + 0.1 || j * h < S.box[1] - 0.1 || j * h > S.box[3] + 0.1
}).length
console.log('cells outside the flat:', out)
