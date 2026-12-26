// Run a script in the page, in a hidden Chrome of its own, and print what the script returns.
//
//   FLAT=<project folder> node hidden.mjs script.js [picture.png] [width] [height]
//
// tests/lib.js is loaded first. PAGE=<address> opens another page than flat.html.
import { spawn } from 'child_process'
import fs from 'fs'
import os from 'os'

const [, , script, picture, width = 1280, height = 760] = process.argv
const PAGE = process.env.PAGE || `file://${process.env.FLAT}/flat.html`
const HELPERS = new URL('tests/lib.js', import.meta.url)
const PORT = 9300 + Math.floor(Math.random() * 500)
const TIME_LIMIT = 100_000 // milliseconds

const wait = (milliseconds) => new Promise((done) => setTimeout(done, milliseconds))

function findChrome() {
  const places = [
    process.env.CHROME,
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
  ]
  const chrome = places.find((place) => place && fs.existsSync(place))
  if (chrome) return chrome
  console.log('No Chrome found: set CHROME to its path')
  process.exit(1)
}

function startChrome(profile) {
  const options = [
    '--headless=new',
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${profile}`,
    `--window-size=${width},${height}`,
    '--no-first-run',
    '--hide-scrollbars',
  ]
  if (process.platform === 'darwin') options.push('--use-angle=metal')
  return spawn(findChrome(), [...options, PAGE], { stdio: 'ignore' })
}

/** The address at which Chrome takes commands for the page, once it is up. */
async function findPage() {
  for (let i = 0; i < 60; i++) {
    await wait(250)
    try {
      const answer = await fetch(`http://127.0.0.1:${PORT}/json`)
      const page = (await answer.json()).find(({ type }) => type === 'page')
      if (page) return page.webSocketDebuggerUrl
    } catch {} // not up yet
  }
  throw new Error('Chrome did not start')
}

/** -> { send(method, params), errors }. errors fills up with what goes wrong in the page. */
async function connect(address) {
  const socket = new WebSocket(address)
  await new Promise((opened, failed) => {
    socket.onopen = opened
    socket.onerror = failed
  })

  const errors = []
  const waiting = new Map() // number of a command -> who waits for its answer
  let count = 0

  socket.onmessage = ({ data }) => {
    const { id, result, error, method, params } = JSON.parse(data)
    if (id) {
      waiting.get(id)(result || error)
      waiting.delete(id)
    } else if (method === 'Runtime.exceptionThrown') {
      errors.push(params.exceptionDetails.exception?.description?.slice(0, 300))
    } else if (method === 'Runtime.consoleAPICalled' && /error|warn/.test(params.type)) {
      const words = params.args.map(({ value }) => value)
      errors.push(words.join(' ').slice(0, 300))
    }
  }

  function send(method, params = {}) {
    count++
    socket.send(JSON.stringify({ id: count, method, params }))
    return new Promise((answered) => waiting.set(count, answered))
  }
  return { send, errors }
}

async function runInPage({ send, errors }) {
  async function evaluate(expression) {
    const answer = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
    if (answer.exceptionDetails) return `THROW ${answer.exceptionDetails.exception?.description}`
    return answer.result?.value
  }

  const isPhone = Number(width) < 700
  await send('Runtime.enable')
  await send('Emulation.setDeviceMetricsOverride', {
    width: Number(width),
    height: Number(height),
    deviceScaleFactor: 1,
    mobile: isPhone,
  })
  if (isPhone) await send('Emulation.setTouchEmulationEnabled', { enabled: true })

  for (let i = 0; i < 120; i++) {
    if (await evaluate('document.body?.classList.contains("ready")')) break
    await wait(250)
  }
  await wait(700)

  await evaluate(fs.readFileSync(HELPERS, 'utf8'))
  console.log(await evaluate(fs.readFileSync(script, 'utf8')))
  await wait(300)
  if (picture) {
    const { data } = await send('Page.captureScreenshot', { format: 'png' })
    fs.writeFileSync(picture, Buffer.from(data, 'base64'))
  }
  console.log('page errors:', errors.length ? errors : 'none')
}

const profile = fs.mkdtempSync(`${os.tmpdir()}/flat-`)
const chrome = startChrome(profile)
const timer = setTimeout(() => {
  console.log('TIMEOUT')
  chrome.kill()
  process.exit(1)
}, TIME_LIMIT)

try {
  await runInPage(await connect(await findPage()))
} finally {
  clearTimeout(timer)
  chrome.kill()
  await wait(400)
  fs.rmSync(profile, { recursive: true, force: true, maxRetries: 8, retryDelay: 250 })
}
