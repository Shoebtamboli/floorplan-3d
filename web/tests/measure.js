// "Measurements": the card tells the sizes of the plan, a click chooses the piece you look at, and it all goes away again.
;(() => {
  takeOver({ draw: false })
  const $ = (selector) => document.querySelector(selector)
  const { rooms, pieces } = FLAT.scene
  if (!pieces) return JSON.stringify({ pass: $('#measure').hidden, note: 'a flat without sizes has no button' })
  const wrong = []
  const check = (is, what) => is || wrong.push(what)

  $('#measure').click()
  let clicked = 0
  for (const [room, { area, taken, things }] of Object.entries(pieces)) {
    const sum = rooms[room].reduce((all, [x0, y0, x1, y1]) => all + (x1 - x0) * (y1 - y0), 0)
    check(Math.abs(sum - area) < 0.01 && taken >= 0 && taken < area, `${room}: floor`)
    flat.goTo(room)
    runFrames(3)
    const [x0, y0, x1, y1] = rooms[room][0]
    check($('#roomSize').textContent.includes(`${(x1 - x0).toFixed(2)} × ${(y1 - y0).toFixed(2)} m`), `${room}: size on the card`)
    const count = [...document.querySelectorAll('#pieces b')].reduce((all, { textContent }) => all + Number(textContent.split(' × ')[1] || 1), 0)
    check(count === things.length, `${room}: ${count} of ${things.length} pieces in the list`)

    for (const { name, at, box } of things) {
      const [reachX, reachY] = [box[0], box[1]].map((side) => side / 2 + 0.12)
      check(at[0] > Math.min(...rooms[room].map((r) => r[0])) - reachX && at[0] < Math.max(...rooms[room].map((r) => r[2])) + reachX, `${room}: ${name} stands outside`)
      check(at[1] > Math.min(...rooms[room].map((r) => r[1])) - reachY && at[1] < Math.max(...rooms[room].map((r) => r[3])) + reachY, `${room}: ${name} stands outside`)
      if (!/Sofa|Bed$|Wardrobe|Fridge|Dining table|Washing machine/.test(name)) continue
      // from the free spot nearest to it that is at least a metre away
      const [mx, my] = [at[0], at[1]]
      let best = null
      for (const [a, b, c, d] of rooms[room])
        for (let x = a + 0.2; x < c - 0.1; x += 0.1)
          for (let y = b + 0.2; y < d - 0.1; y += 0.1) {
            const far = Math.hypot(x - mx, y - my)
            if (far > 1 && flat.isFree(x, y) && (!best || far < best[0])) best = [far, x, y]
          }
      if (!best) continue
      standAt(room, best[1], best[2])
      lookAt(mx, my, at[2] + box[2] * (/table/.test(name) ? 0.97 : 0.55))
      clickAhead()
      const chosen = $('#pieces [aria-pressed="true"] b')?.textContent || 'nothing'
      clicked++
      check(chosen.startsWith(name), `${room}: clicked ${name}, chose ${chosen}`)
      if (chosen !== 'nothing') $('#pieces [aria-pressed="true"]').click()
    }
  }

  $('#modeBtn').click()
  runFrames(2)
  const other = Object.keys(rooms).at(-1)
  ;[...document.querySelectorAll('#tags .tag')].find((tag) => tag.textContent.startsWith(other) || tag.textContent.includes(other.replace(/^\S+ /, ''))).click()
  check(flat.state.mode === 'top', 'a name from above walks in')
  $('#modeBtn').click()

  $('#measures .close').click()
  runFrames(2)
  check(getComputedStyle($('#measures')).display === 'none' && !$('#sizeTags').children.length, 'does not close')
  $('#measure').click()
  $('#build').click()
  runFrames(2)
  check(!document.body.classList.contains('measuring'), 'stays open while the home is built')
  return JSON.stringify({ pass: !wrong.length && clicked > 0, clicked, wrong })
})()
