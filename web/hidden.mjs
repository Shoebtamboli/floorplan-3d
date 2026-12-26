// Runs the page in a hidden Chrome of its own: node hidden.mjs script.js out.png [w h]. Prints what the script returns.
import { spawn } from 'child_process'
import fs from 'fs'
import os from 'os'
const CHROME = [
  process.env.CHROME,
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/google-chrome-stable',
  '/usr/bin/chromium',
  '/usr/bin/chromium-browser',
].find((p) => p && fs.existsSync(p))
if (!CHROME) {
  console.log('No Chrome found: set CHROME to its path')
  process.exit(1)
}
const [, , js, out, w = 1280, h = 760] = process.argv,
  dir = fs.mkdtempSync(os.tmpdir() + '/flat-'),
  port = 9300 + Math.floor(Math.random() * 500),
  wait = (t) => new Promise((r) => setTimeout(r, t))
const c = spawn(
  CHROME,
  [
    '--headless=new',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${dir}`,
    `--window-size=${w},${h}`,
    ...(process.platform === 'darwin' ? ['--use-angle=metal'] : []),
    '--no-first-run',
    '--hide-scrollbars',
    process.env.PAGE || 'file://' + process.env.FLAT + '/flat.html',
  ],
  { stdio: 'ignore' },
)
const kill = setTimeout(() => {
  console.log('TIMEOUT')
  c.kill()
  process.exit(1)
}, 100e3)
try {
  let t
  for (let i = 0; i < 60 && !t; i++) {
    await wait(250)
    try {
      t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((p) => p.type === 'page')
    } catch {}
  }
  const ws = new WebSocket(t.webSocketDebuggerUrl)
  await new Promise((r) => {
    ws.onopen = r
  })
  let id = 0
  const wq = new Map(),
    log = []
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data)
    if (d.id) wq.get(d.id)(d.result || d.error)
    else if (d.method === 'Runtime.exceptionThrown')
      log.push(d.params.exceptionDetails.exception?.description?.slice(0, 300))
    else if (d.method === 'Runtime.consoleAPICalled' && /error|warn/.test(d.params.type))
      log.push(
        d.params.args
          .map((a) => a.value)
          .join(' ')
          .slice(0, 300),
      )
  }
  const send = (method, params = {}) =>
    new Promise((r) => {
      wq.set(++id, r)
      ws.send(JSON.stringify({ id, method, params }))
    })
  await send('Runtime.enable')
  await send('Emulation.setDeviceMetricsOverride', {
    width: +w,
    height: +h,
    deviceScaleFactor: 1,
    mobile: +w < 700,
  })
  if (+w < 700) await send('Emulation.setTouchEmulationEnabled', { enabled: true })
  const ev = async (e) => {
    const r = await send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true })
    return r.exceptionDetails ? 'THROW ' + r.exceptionDetails.exception?.description : r.result?.value
  }
  for (let i = 0; i < 120 && (await ev('document.body?.className?.includes("ready")')) !== true; i++)
    await wait(250)
  await wait(700)
  console.log(await ev(fs.readFileSync(js, 'utf8')))
  await wait(300)
  if (out)
    fs.writeFileSync(
      out,
      Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).data, 'base64'),
    )
  console.log('page errors:', log.length ? log : 'none')
} finally {
  clearTimeout(kill)
  c.kill()
  await wait(400)
  fs.rmSync(dir, { recursive: true, force: true, maxRetries: 8, retryDelay: 250 })
}
