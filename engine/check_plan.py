"""Check <project>/plan.json and draw it back as plan_check.png for the owner to confirm. FLAT=<project folder> python check_plan.py"""

import json, os, sys
from PIL import Image, ImageDraw, ImageFont

P = os.path.abspath(os.environ["FLAT"])
p = json.load(open(f"{P}/plan.json"))
R = p["rooms"]
O = p["openings"]
W = 0.15
bad = []
warn = []
TYPES = "living dining kitchen bedroom master study pooja toilet passage lobby utility balcony store stairs terrace".split()
OUT = ("balcony", "utility", "terrace")
rs = [(n, r) for n, v in R.items() for r in v["rects"]]
ov = lambda a, b: (min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1]))
for n, v in R.items():
    if v["type"] not in TYPES:
        bad.append(f"{n}: unknown type {v['type']}")
    for r in v["rects"]:
        if r[2] <= r[0] or r[3] <= r[1]:
            bad.append(f"{n}: a rectangle has no area {r}")
    if "printed" in v:  # the size printed on the drawing, width x depth, metres
        r = v["rects"][0]
        w, h = r[2] - r[0], r[3] - r[1]
        if abs(w - v["printed"][0]) > 0.031 or abs(h - v["printed"][1]) > 0.031:
            bad.append(f"{n}: drawn {w:.2f} x {h:.2f}, printed {v['printed'][0]} x {v['printed'][1]}")
for i, (a, q) in enumerate(rs):
    for b, t in rs[i + 1 :]:
        x, y = ov(q, t)
        if x > 0.005 and y > 0.005:
            bad.append(f"{a} and {b} overlap by {x:.2f} x {y:.2f}")
        elif a != b and x > 0.05 and -0.09 < y < -0.02 or a != b and y > 0.05 and -0.09 < x < -0.02:
            warn.append(f"{a} and {b} are {-min(x, y) * 100:.0f} cm apart: a very thin wall?")


def side(r):
    ax = r[2] - r[0] > r[3] - r[1]
    q = []
    for s in (-1, 1):
        cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        e = 0.04
        t = (
            (r[0] + 0.02, r[1] - e, r[2] - 0.02, r[1] - e / 2)
            if ax and s < 0
            else (r[0] + 0.02, r[3] + e / 2, r[2] - 0.02, r[3] + e)
            if ax
            else (r[0] - e, r[1] + 0.02, r[0] - e / 2, r[3] - 0.02)
            if s < 0
            else (r[2] + e / 2, r[1] + 0.02, r[2] + e, r[3] - 0.02)
        )
        cov = {}  # rooms along this side; joined rooms may share one opening
        for n, u in rs:
            x, y = ov(u, t)
            if min(x, y) > 0:
                cov[n] = cov.get(n, 0) + max(x, y)
        top = max(cov, key=cov.get) if cov else None
        q.append((top if sum(cov.values()) >= max(t[2] - t[0], t[3] - t[1]) - 0.01 else None, top))
    return q


links = {n: set() for n in R}
seen = set()
for o in O:
    n, k, r = o["name"], o["kind"], o["rect"]
    if n in seen:
        bad.append(f"two openings are called {n}")
    seen.add(n)
    if k not in ("door", "open", "slider", "window", "vent"):
        bad.append(f"{n}: unknown kind {k}")
        continue
    q = side(r)
    th = min(r[2] - r[0], r[3] - r[1])
    if not 0.05 < th < 0.4:
        bad.append(f"{n}: is {th:.2f} m through the wall")
    underground = O[[o["name"] for o in O].index(n)].get("sill", 0) < 0  # it only passes rooms of this floor
    if not underground and any(a is None and b for a, b in q):
        bad.append(f"{n}: runs past the edge of {[b for a, b in q if not a and b][0]}")
    elif not any(a for a, _ in q):
        bad.append(f"{n}: touches no room (it must fill the wall exactly, from face to face)")
    a, b = q[0][0], q[1][0]
    if k in ("door", "open", "slider") and n != "Entrance" and not o.get("from_stairs"):
        if a and b:
            links[a].add(b)
            links[b].add(a)
        else:
            bad.append(f"{n}: leads outside; only Entrance may")
if "Entrance" not in seen:
    bad.append("no opening called Entrance")
for a, q in rs:
    for b, t in rs:
        x, y = ov(q, t)
        if a != b and min(x, y) > -0.02 and max(x, y) > 0.5:
            links[a].add(b)
if not bad:
    e = [o for o in O if o["name"] == "Entrance" or o.get("from_stairs")]
    st = [next(a for a, _ in side(o["rect"]) if a) for o in e]
    got = set(st)
    while st:
        for m in links[st.pop()] - got:
            got.add(m)
            st.append(m)
    bad += [f"{n}: no door or opening leads there" for n in R if n not in got]
    for n, v in R.items():
        r = max(v["rects"], key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
        s = min(r[2] - r[0], r[3] - r[1])
        need = dict(bedroom=2.4, master=2.7, living=2.5, kitchen=1.5, toilet=1.05).get(v["type"], 0.8)
        if s < need:
            warn.append(f"{n}: only {s:.2f} m across, tight for a {v['type']}")
        if v["type"] == "balcony" and not any(
            min(ov([r[0] - 0.2, r[1] - 0.2, r[2] + 0.2, r[3] + 0.2], q)) > 0.02 for q in p.get("rails", [])
        ):
            warn.append(f'{n}: has no railing in "rails"')
if not p.get("faces", {}).get("bearing") and p.get("faces", {}).get("bearing") != 0:
    warn.append("direction unknown: the page will ask for it (the sun needs it)")
# ---------------- the drawing
x0, y0, x1, y1 = [f(r[i] for _, r in rs) for i, f in enumerate((min, min, max, max))]
K = min(1500 / (x1 - x0), 1050 / (y1 - y0), 130)
M, TOP = 80, 130
im = Image.new("RGB", (int((x1 - x0) * K) + 2 * M, int((y1 - y0) * K) + TOP + 130), "white")
d = ImageDraw.Draw(im)


def f(s, b=False):
    for q in [
        "/System/Library/Fonts/Supplemental/Arial%s.ttf" % (" Bold" if b else ""),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if b else ""),
    ]:
        if os.path.exists(q):
            return ImageFont.truetype(q, s)
    return ImageFont.load_default(s)


q_ = lambda r, g=0: [
    M + (r[0] - g - x0) * K,
    TOP + (r[1] - g - y0) * K,
    M + (r[2] + g - x0) * K,
    TOP + (r[3] + g - y0) * K,
]
col = lambda t: (
    "#dfe7e3"
    if t in OUT
    else "#dbe6ee"
    if t == "toilet"
    else "#f1e6d4"
    if t in ("bedroom", "master")
    else "#f7f3ea"
)
for _, r in rs:
    d.rectangle(q_(r, W), fill="#3b3f45")
for n, r in rs:
    d.rectangle(q_(r), fill=col(R[n]["type"]))
for o in O:
    d.rectangle(q_(o["rect"], 0.012), fill={"door": "#c98544", "open": "#f7f3ea"}.get(o["kind"], "#5fb0d6"))
for r in p.get("rails", []):
    d.rectangle(q_(r), fill="#8fa39a")
ft = lambda m: f"{int(round(m / 0.0254)) // 12}'{int(round(m / 0.0254)) % 12}\""
for n, v in R.items():
    r = v["rects"][0]
    w, h = r[2] - r[0], r[3] - r[1]
    b = q_(r)
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    sm = w * K < 230
    F1, F2 = f(16 if sm else 23, True), f(14 if sm else 19)
    t = [
        (n.replace(" ", "\n") if sm else n, F1, "#22262b"),
        (f"{w:.2f} × {h:.2f} m", F2, "#22262b"),
        (f"{ft(w)} × {ft(h)}", F2, "#555"),
    ]
    if h * K < 75:
        t = t[:2]
    hs = [d.multiline_textbbox((0, 0), a, font=b_)[3] + 4 for a, b_, _ in t]
    y = cy - sum(hs) / 2
    for (a, b_, c), hh in zip(t, hs):
        d.multiline_text((cx, y), a, font=b_, fill=c, anchor="ma", align="center")
        y += hh
A = lambda T: sum((r[2] - r[0]) * (r[3] - r[1]) for n, r in rs if (R[n]["type"] in OUT) == T)
d.text((M, 28), f"{p.get('title', 'Flat')}: layout check", font=f(36, True), fill="#22262b")
d.text(
    (M, 76),
    f"Rooms about {A(False):.0f} m² ({A(False) * 10.764:.0f} sq ft), balconies about {A(True):.0f} m² ({A(True) * 10.764:.0f} sq ft).",
    font=f(21),
    fill="#555",
)
lx, ly = M, im.height - 62
for c, t in (("#c98544", "Door"), ("#5fb0d6", "Window or glass door"), ("#8fa39a", "Railing")):
    d.rectangle([lx, ly, lx + 30, ly + 20], fill=c)
    d.text((lx + 40, ly - 3), t, font=f(20), fill="#22262b")
    lx += 80 + d.textlength(t, font=f(20))
F = p.get("faces") or {}
if F.get("bearing") is not None:
    d.text(
        (lx, ly - 3),
        f"{F['room']} looks {['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west'][round(F['bearing'] / 45) % 8]}",
        font=f(20, True),
        fill="#22262b",
    )
im.save(f"{P}/plan_check.png")
for b in warn:
    print("note:", b)
for b in bad:
    print("WRONG:", b)
print("plan ok" if not bad else f"{len(bad)} to fix")
sys.exit(bool(bad))
