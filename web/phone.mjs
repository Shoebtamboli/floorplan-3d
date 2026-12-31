// Test a page on a real phone: serve it on the Wi-Fi, let the phone measure itself, and print what it found.
//
//   FLAT=<project folder> node phone.mjs [port]
//
// Open the printed address on the phone, in the same Wi-Fi. This one page is served and nothing else, until you stop
// it. The answers are printed and kept in <project>/shots/phone-<time>.json, with the pictures the phone drew.
import fs from 'fs'
import http from 'http'
import os from 'os'
import zlib from 'zlib'

const FOLDER = process.env.FLAT
const PORT = Number(process.argv[2]) || 4390
const SHOTS = `${FOLDER}/shots`
const MOST = 20e6 // bytes in a report

const test = fs.readFileSync(new URL('tests/on-phone.js', import.meta.url), 'utf8')
const page = fs.readFileSync(`${FOLDER}/flat.html`, 'utf8').replace('</head>', () => `<script>${test}</script></head>`)
const packed = zlib.gzipSync(page) // as a host sends it

function keep(report) {
  const { pictures = [], ...answers } = JSON.parse(report)
  const name = `${SHOTS}/phone-${new Date().toISOString().slice(0, 19).replaceAll(':', '-')}`
  fs.mkdirSync(SHOTS, { recursive: true })
  fs.writeFileSync(`${name}.json`, JSON.stringify(answers, null, 1))
  pictures.forEach((picture, i) => fs.writeFileSync(`${name}-${i}.jpg`, Buffer.from(picture.split(',')[1], 'base64')))
  console.log(name, JSON.stringify(answers))
}

const server = http.createServer((request, response) => {
  if (request.method === 'POST' && request.url === '/report') {
    const parts = []
    let size = 0
    request.on('data', (part) => ((size += part.length) > MOST ? request.destroy() : parts.push(part)))
    request.on('end', () => {
      try {
        keep(Buffer.concat(parts).toString())
      } catch (error) {
        console.log('not a report:', error.message)
      }
      response.end()
    })
  } else if (request.url === '/') {
    console.log('opened by', request.headers['user-agent'])
    response.writeHead(200, {
      'Content-Type': 'text/html; charset=utf-8',
      'Content-Encoding': 'gzip',
      'Content-Length': packed.length,
      'Cache-Control': 'no-store',
    })
    response.end(packed)
  } else response.writeHead(404).end()
})

server.listen(PORT, () => {
  console.log(`${(packed.length / 1e6).toFixed(1)} MB go to the phone. Open there:`)
  const addresses = Object.values(os.networkInterfaces()).flat()
  for (const { family, internal, address } of addresses)
    if (family === 'IPv4' && !internal) console.log(`http://${address}:${PORT}`)
})
