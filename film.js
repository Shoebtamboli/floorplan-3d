// Scrolling plays the film of the flat being built, forward and backward. The pictures come from tools/record.py.
if (document.documentElement.classList.contains('plays')) {
  const film = document.querySelector('.film')
  const stage = film.querySelector('.stage')
  const canvas = stage.querySelector('canvas')
  const pen = canvas.getContext('2d')
  const label = stage.querySelector('.story')
  const cards = [...film.querySelectorAll('.card')]
  const PAPER = '243, 239, 227'
  const { phases, story } = FILM
  const LAST = story.length - 1

  // which picture belongs to which scroll, counted in heights of the window
  const ends = {}
  let sum = -1
  for (const name of Object.keys(phases)) ends[name] = sum += phases[name]
  const STOPS = [[0, 0], [1, ends.plan], [2.15, ends.walls], [4.7, ends.rooms], [5.25, ends.done], [6.2, ends.fly], [6.45, LAST]]

  const clamp = (x) => Math.min(1, Math.max(0, x))
  const smooth = (x) => (x = clamp(x)) * x * (3 - 2 * x)
  const frameAt = (scrolled) => {
    const next = STOPS.findIndex(([at]) => at >= scrolled)
    if (next < 0) return LAST
    if (next === 0) return 0
    const [[a, from], [b, to]] = [STOPS[next - 1], STOPS[next]]
    return Math.round(from + ((to - from) * (scrolled - a)) / (b - a))
  }

  // ---- the pictures: every eighth at once, the others when somebody starts to scroll
  let set = ''
  let pictures = []
  let queue = []
  const isTall = () => innerWidth / innerHeight <= 0.8

  function choose() {
    if (set === (isTall() ? 'tall' : 'wide')) return
    set = isTall() ? 'tall' : 'wide'
    pictures = []
    const wanted = [0, LAST]
    for (const step of [8, 4, 2, 1]) for (let i = 0; i <= LAST; i += step) wanted.push(i)
    queue = [...new Set(wanted)]
    fetchMore(hasScrolled ? LAST + 1 : 23)
  }

  let hasScrolled = false
  function fetchMore(count) {
    const [from, waiting] = [set, queue.splice(0, count)]
    const next = async () => {
      while (waiting.length && from === set) {
        const i = waiting.shift()
        const picture = new Image()
        picture.src = `film/${from}/${String(i).padStart(3, '0')}.webp`
        try {
          await picture.decode()
        } catch {
          continue // one picture less: the one before it stays
        }
        if (from !== set) return
        pictures[i] = picture
        wake()
      }
    }
    for (let i = 0; i < 6; i++) next()
  }

  function nearest(i) {
    for (let far = 0; far <= LAST; far++) {
      if (pictures[i - far]) return pictures[i - far]
      if (pictures[i + far]) return pictures[i + far]
    }
  }

  // ---- drawing
  let at = -1 // the picture on the screen, between two of them while it moves
  let running = 0
  let before = 0

  function wake() {
    if (!running) {
      before = performance.now()
      running = requestAnimationFrame(tick)
    }
  }

  function tick(now) {
    running = 0
    const height = stage.clientHeight
    const top = -film.getBoundingClientRect().top
    if (top > film.clientHeight) return
    const goal = frameAt(top / height)
    if (at < 0) at = goal
    at += (goal - at) * (1 - Math.exp(-Math.max(0, now - before) / 110))
    if (Math.abs(goal - at) < 0.12) at = goal // rest on one sharp picture
    draw(height)
    write(top / height, height)
    before = now
    if (at !== goal) running = requestAnimationFrame(tick)
  }

  function draw(height) {
    const [first, second] = [nearest(Math.floor(at)), nearest(Math.ceil(at))]
    if (!first) return
    const width = stage.clientWidth
    const sharp = Math.min(2, devicePixelRatio)
    if (canvas.width !== Math.round(width * sharp) || canvas.height !== Math.round(height * sharp)) {
      canvas.width = Math.round(width * sharp)
      canvas.height = Math.round(height * sharp)
    }
    const { naturalWidth: w, naturalHeight: h } = first
    // on paper the flat stands beside or below the text; inside, the room fills the window
    const inside = smooth((at - ends.done) / (phases.fly * 0.8))
    const cover = Math.max(width / w, height / h)
    const onPaper = set === 'tall' ? width / w : Math.min(width / w, height / h)
    const size = onPaper + (cover - onPaper) * inside
    const paperX = set === 'tall' ? 0 : width - w * onPaper
    const paperY = set === 'tall' ? height - h * onPaper * 0.95 : (height - h * onPaper) / 2
    const x = paperX + ((width - w * cover) / 2 - paperX) * inside
    const y = paperY + ((height - h * cover) / 2 - paperY) * inside

    pen.setTransform(sharp, 0, 0, sharp, 0, 0)
    pen.fillStyle = `rgb(${PAPER})`
    pen.fillRect(0, 0, width, height)
    pen.drawImage(first, x, y, w * size, h * size)
    if (second !== first) {
      pen.globalAlpha = smooth(((at % 1) - 0.2) / 0.6)
      pen.drawImage(second, x, y, w * size, h * size)
      pen.globalAlpha = 1
    }
    // no hard edge where the picture ends before the window does
    const fade = (gap, x0, y0, x1, y1) => {
      if (gap < 1) return
      const soft = pen.createLinearGradient(x0, y0, x1, y1)
      soft.addColorStop(0, `rgba(${PAPER}, ${Math.min(1, gap / 40)})`)
      soft.addColorStop(1, `rgba(${PAPER}, 0)`)
      pen.fillStyle = soft
      pen.fillRect(Math.min(x0, x1) || 0, Math.min(y0, y1) || 0, x0 === x1 ? width : Math.abs(x1 - x0), y0 === y1 ? height : Math.abs(y1 - y0))
    }
    const bottom = y + h * size
    fade(x, x, 0, x + 60, 0)
    fade(y, 0, y, 0, y + 60)
    fade(height - bottom, 0, bottom, 0, bottom - 60)
    stage.classList.add('ready')
  }

  let told = -1
  function write(scrolled, height) {
    cards.forEach((card, i) => {
      const off = card.getBoundingClientRect().top / height // 0 while it rests
      const isLeavingAtTheEnd = i === cards.length - 1 && off < 0
      card.style.opacity = isLeavingAtTheEnd ? 1 : clamp(1 - Math.abs(off) / (set === 'tall' ? 0.2 : 0.33))
    })
    stage.style.setProperty('--inside', smooth((scrolled - 5.8) / 0.4))
    label.style.opacity = scrolled > 2.2 && scrolled < 5.3 ? 1 : 0
    const i = Math.round(at)
    if (i === told) return
    told = i
    label.querySelectorAll('b, span, i').forEach((part, k) => (part.textContent = story[i][k]))
  }

  addEventListener('scroll', () => {
    if (!hasScrolled) {
      hasScrolled = true
      fetchMore(LAST + 1)
    }
    wake()
  }, { passive: true })
  addEventListener('resize', () => {
    choose()
    wake()
  })
  choose()
  wake()
}
