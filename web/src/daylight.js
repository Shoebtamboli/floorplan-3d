// Everything the clock changes: sun, sky, skyline, the daylight in the rooms, exposure.
import * as THREE from 'three'
import { sunAt } from './sun.mjs'
const C = (r, g, b) => new THREE.Vector3(r, g, b)
// by height of the sun in degrees: zenith, horizon on the sun's side, horizon opposite, daylight in the rooms, exposure
const SKY = [
  [-18, C(0.004, 0.006, 0.016), C(0.013, 0.013, 0.024), C(0.012, 0.013, 0.024), C(0, 0, 0), 1.46],
  [-9, C(0.012, 0.02, 0.06), C(0.09, 0.05, 0.06), C(0.03, 0.035, 0.07), C(0.03, 0.04, 0.08), 1.46],
  [-3, C(0.03, 0.06, 0.17), C(0.34, 0.15, 0.085), C(0.1, 0.085, 0.13), C(0.28, 0.3, 0.46), 1.4],
  [1, C(0.1, 0.17, 0.36), C(0.78, 0.38, 0.17), C(0.32, 0.28, 0.33), C(1.3, 1.2, 1.35), 1.2],
  [8, C(0.15, 0.29, 0.62), C(0.86, 0.7, 0.5), C(0.55, 0.62, 0.74), C(3.0, 3.0, 3.1), 0.92],
  [25, C(0.13, 0.3, 0.72), C(0.76, 0.83, 0.92), C(0.62, 0.75, 0.92), C(4.6, 4.7, 4.8), 0.74],
  [60, C(0.1, 0.26, 0.7), C(0.7, 0.81, 0.94), C(0.66, 0.78, 0.93), C(5.4, 5.5, 5.6), 0.68],
  [90, C(0.1, 0.26, 0.7), C(0.7, 0.81, 0.94), C(0.66, 0.78, 0.93), C(5.4, 5.5, 5.6), 0.68],
]
const SUN = [
  [-0.6, C(0, 0, 0)],
  [0.8, C(1.6, 0.62, 0.22)],
  [6, C(6.5, 4.2, 2.3)],
  [15, C(13, 10.6, 7.9)],
  [40, C(18, 16.6, 14.6)],
  [90, C(19, 18, 16.4)],
]
function row(T, el, k) {
  let i = 1
  while (i < T.length - 1 && el > T[i][0]) i++
  const a = T[i - 1],
    b = T[i],
    u = Math.min(1, Math.max(0, (el - a[0]) / (b[0] - a[0])))
  return a[k].isVector3 ? a[k].clone().lerp(b[k], u) : a[k] + (b[k] - a[k]) * u
}
let GLASS = [],
  ONE = [] // openings the sun can reach, and open-plan rooms that share its bounce
export const day = {
  uDay: { value: C(0, 0, 0) },
  uNight: { value: 1 },
  el: -10,
  az: 0,
  exposure: 1.46,
  dir: C(0, 1, 0),
  bounce: {},
  sun: C(0, 0, 0),
}

export function makeOutside(S) {
  const rooms = S.rooms
  GLASS = S.glass
  ONE = S.one
  day.mid = [(S.box[0] + S.box[2]) / 2, (S.box[1] + S.box[3]) / 2]
  const g = new THREE.Group(),
    u = {
      zen: { value: C(0, 0, 0) },
      hs: { value: C(0, 0, 0) },
      ha: { value: C(0, 0, 0) },
      sd: { value: day.dir },
      sc: day_sc,
      night: day.uNight,
      sky: day.uDay,
    }
  const out = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}'
  const dome = new THREE.Mesh(
    new THREE.SphereGeometry(700, 48, 32),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: u,
      vertexShader:
        'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `varying vec3 d; uniform vec3 zen,hs,ha,sd,sc; uniform float night;
    float h3(vec3 p){ return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453); }
    float n2(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h3(i.xyy),h3((i+vec2(1,0)).xyy),f.x),mix(h3((i+vec2(0,1)).xyy),h3((i+1.).xyy),f.x),f.y); }
    void main(){ vec3 v=normalize(d); float z=max(v.y,0.), side=dot(normalize(vec3(v.x,0.,v.z)+1e-5),normalize(vec3(sd.x,0.,sd.z)+1e-5))*.5+.5;
      vec3 hor=mix(ha,hs,side*side), c=mix(hor,zen,pow(smoothstep(0.,.75,z),.55));
      float a=max(dot(v,sd),0.); c+=sc*(.035*pow(a,24.)+.10*pow(a,350.));
      if(z>.02){ vec2 q=v.xz/(z+.12)*1.5; float k=n2(q)*.5+n2(q*2.1)*.27+n2(q*4.3)*.15+n2(q*9.)*.08; float cl=smoothstep(.55,.78,k)*smoothstep(.02,.18,z); c=mix(c,hor*.9+sc*.018+.05*(1.-night),cl*.55); }
      vec3 q=floor(v*260.); c+=night*night*step(.9985,h3(q))*smoothstep(.05,.3,z)*.5*h3(q+7.);
      c+=sc*2.*smoothstep(.99985,.99993,dot(v,sd));
      gl_FragColor=vec4(c,1.);${out}`,
    }),
  )
  const town = (tree) =>
    new THREE.ShaderMaterial({
      uniforms: u,
      defines: { TREE: tree ? 1 : 0 },
      vertexShader:
        'varying vec3 w,n; void main(){ w=(modelMatrix*vec4(position,1.)).xyz; n=mat3(modelMatrix)*normal; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `varying vec3 w,n; uniform vec3 zen,hs,ha,sd,sc,sky; uniform float night; float h(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
    float n2(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y); }
    void main(){ bool land=TREE==1; vec2 p=vec2(w.x-w.z,w.y)*vec2(.62,.40), q=fract(p); float pane=step(.45,q.x)*step(.45,q.y)*step(abs(n.y),.5), id=h(floor(vec2(w.x*.05,w.z*.05)));
      float tr=n2(w.xz*.22)*.45+n2(w.xz*.9+w.y)*.35+n2(w.xz*2.7+w.y*2.)*.2;
      vec3 alb=land?mix(vec3(.035,.07,.02),vec3(.12,.17,.06),tr):mix(vec3(.50,.47,.43),vec3(.62,.60,.58),id)*mix(1.,.28,pane);
      vec3 nn=normalize(n); if(land){ float lf=n2(w.xz*3.1+w.y*2.3)*.55+n2(w.zx*7.3-w.y*5.1)*.45, dist=length(cameraPosition-w); if(w.y>-29.9&&dot(nn,normalize(cameraPosition-w))<.62*lf-.02) discard; nn=normalize(nn+(vec3(n2(w.xy*2.7+w.z),n2(w.zx*2.7+w.y),n2(w.yz*2.7+w.x))-.5)*1.7); alb*=.45+1.1*lf; }
      if(land) alb*=.35+.9*smoothstep(-31.,-22.,w.y);
      vec3 c=alb*(sky*.16*(.6+.4*nn.y)+sc*max(dot(nn,sd),0.)*.318+vec3(.006,.007,.011)*night);
      if(!land) c+=vec3(1.1,.72,.37)*pane*step(.86,h(floor(p)))*smoothstep(.25,.9,night);
      vec2 r=normalize(w.xz); float side=dot(r,normalize(sd.xz+1e-5))*.5+.5; c=mix(c,mix(ha,hs,side*side),(1.-exp(-length(w)/(land?170.:420.)))*(1.-.75*night));
      gl_FragColor=vec4(c,1.);${out}`,
    })
  g.add(dome)
  g.cityMaterial = town(false)
  g.treeMaterial = town(true)
  g.uniforms = u
  day.area = Object.fromEntries(
    Object.entries(rooms).map(([k, r]) => [k, r.reduce((s, q) => s + (q[2] - q[0]) * (q[3] - q[1]), 0)]),
  )
  for (const r in rooms) day.bounce[r] = { value: C(0, 0, 0) }
  return g
}
const day_sc = { value: day.sun }
/** face = compass bearing the living balcony looks to. Plan south is +z here, so bearing b points to (-sin, cos)(b - face). */
export function setDay(out, light, when, face) {
  const s = sunAt(when.y, when.m, when.d, when.h)
  day.el = s.el
  day.az = s.az
  const a = ((s.az - face) * Math.PI) / 180,
    e = (s.el * Math.PI) / 180
  day.dir.set(-Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e))
  const u = out.uniforms
  u.zen.value.copy(row(SKY, s.el, 1))
  u.hs.value.copy(row(SKY, s.el, 2))
  u.ha.value.copy(row(SKY, s.el, 3))
  day.uDay.value.copy(row(SKY, s.el, 4))
  day.exposure = row(SKY, s.el, 5)
  day.sun.copy(row(SUN, s.el, 1))
  day.uNight.value = 1 - THREE.MathUtils.smoothstep(s.el, -7, 3)
  const m = Math.max(day.sun.x, 1e-4)
  light.color.setRGB(1, day.sun.y / m, day.sun.z / m)
  light.intensity = s.el > -0.6 ? day.sun.x : 0
  light.position.set(day.mid[0] + day.dir.x * 40, Math.max(0.6, day.dir.y * 40), day.mid[1] + day.dir.z * 40)
  for (const r in day.bounce) day.bounce[r].value.set(0, 0, 0)
  const v = C(0, 0, 0)
  if (s.el > 0)
    for (const [r, w, deep, head, sill, nx, nz] of GLASS) {
      const to = nx * day.dir.x + nz * day.dir.z
      if (to <= 0.02) continue
      const lit = Math.max(0, Math.min(head, 2.9 - (deep * day.dir.y) / to) - sill)
      day.bounce[r].value.add(v.copy(day.sun).multiplyScalar(((w * lit * to) / day.area[r]) * 0.16))
    }
  for (const g of ONE) {
    const top = g.reduce((a, b) => (day.bounce[a].value.y > day.bounce[b].value.y ? a : b)),
      c = day.bounce[top].value.clone()
    for (const r of g) day.bounce[r].value.copy(c)
  } // one open space, one bounce: no seam on the floor
  return s
}
