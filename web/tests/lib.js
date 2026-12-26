window.shot = (list, cols = 4) => {
  const c = document.createElement('canvas'),
    W = 640,
    H = 380
  c.id = 'sheet'
  c.width = W * cols
  c.height = H * Math.ceil(list.length / cols)
  c.style.cssText =
    'position:fixed;inset:0;z-index:99;width:100%;height:100%;object-fit:contain;background:#000'
  const x = c.getContext('2d')
  flat.renderer.setAnimationLoop(null)
  list.forEach((o, i) => {
    for (const q in flat.on) flat.flip(q, !!o.lamps)
    if (o.face != null) flat.face = o.face
    flat.setTime({ y: 2026, m: o.m || 12, d: o.d || 25, h: o.h })
    flat.goTo(o.r)
    if (o.at) {
      flat.me.x = o.at[0]
      flat.me.y = o.at[1]
    }
    if (o.yaw != null) flat.me.yaw = o.yaw
    if (o.pitch != null) flat.me.pitch = o.pitch
    o.pre && o.pre()
    for (let k = 0; k < 5; k++) flat.tick(0.5)
    flat.tick(0)
    x.drawImage(flat.renderer.domElement, (i % cols) * W, ((i / cols) | 0) * H, W, H)
    x.fillStyle = '#f0f'
    x.font = '20px sans-serif'
    x.fillText(o.r + ' ' + o.h, (i % cols) * W + 10, ((i / cols) | 0) * H + 24)
  })
  document.querySelector('#sheet')?.remove()
  document.body.append(c)
  return list.length
}
