"""Every surface and picture in the flat, painted by code (wood and marble start from the CC0 scans already here).
Writes tex/<name>.jpg and tex/sizes.json {name: [width m, height m]}. Used by Blender and by the web page."""

import json, os
import cv2, numpy as np
from PIL import Image

H = os.path.dirname(os.path.abspath(__file__))
A = os.environ.get("BLUEPRINT_ASSETS") or os.path.expanduser("~/.blueprint/polyhaven")
R = np.random.default_rng(11)
SZ = {}
srgb = lambda c: (
    (np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 1e-6, 1), 1 / 2.4) - 0.055) * 255)
    .clip(0, 255)
    .astype(np.uint8)
)


def load(p, n):
    c = np.asarray(Image.open(f"{A}/{p}").convert("RGB").resize((n, n)), np.float32) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def save(n, a, size):
    Image.fromarray(srgb(a)).save(f"{H}/tex/{n}.jpg", quality=92)
    SZ[n] = size


def noise(w, h, fx, fy, o=5, p=0.5):  # tiling value noise, fx x fy cells
    a = np.zeros((h, w), np.float32)
    s = 1.0
    t = 0
    for _ in range(o):
        g = np.pad(R.random((fy, fx)).astype(np.float32), 2, mode="wrap")
        X = (np.arange(w) + 0.5) / w * fx + 1.5
        Y = (np.arange(h) + 0.5) / h * fy + 1.5
        mx, my = np.meshgrid(X.astype(np.float32), Y.astype(np.float32))
        a += s * cv2.remap(g, mx, my, cv2.INTER_CUBIC)
        t += s
        s *= p
        fx *= 2
        fy *= 2
        if max(fx / w, fy / h) > 0.5:
            break
    a /= t
    return (a - a.min()) / (a.max() - a.min())


mix = lambda a, b, t: (
    np.asarray(a, np.float32)
    + (np.asarray(b, np.float32) - np.asarray(a, np.float32)) * (t[..., None] if np.ndim(t) == 2 else t)
)


def grade(a, v, s, tint=(1, 1, 1)):
    l = a.max(axis=2, keepdims=True)
    return (l + (a - l) * s) * v * np.array(tint, np.float32)


# ---- woods
ven = load("oak_veneer_01/diff.jpg", 1024)
wal = grade(ven, 0.40, 0.95, (1, 0.86, 0.74))
oak = grade(ven, 0.92, 0.62)
save("walnut", wal, (1.83, 1.83))
save("oakl", oak, (1.83, 1.83))


def flute(src, n=16):
    x = np.linspace(0, n, 1024, endpoint=False) % 1
    s = 0.22 + 0.78 * np.power(np.clip(1 - (2 * x - 1) ** 2, 0, 1), 0.42)
    s *= 1 - 0.16 * (x - 0.5)
    return src * s[None, :, None]


save("flute", flute(wal * 1.12), (0.64, 1.83))
save("flutel", flute(oak), (0.64, 1.83))


def boards(src, rows, L, dark):
    im = np.zeros((1024, 1024, 3), np.float32)
    h = 1024 / rows
    for j in range(rows):
        y0, y1 = int(j * h), int((j + 1) * h)
        o = int(R.integers(0, 1024 - (y1 - y0)))
        row = np.roll(src.transpose(1, 0, 2), int(R.integers(0, 1024)), 1)[o : o + y1 - y0].copy()
        for s in range(L):
            x = int((s + (j * 0.381) % 1) * 1024 / L)
            idx = np.arange(x, x + 1024 // L) % 1024
            row[:, idx] *= R.uniform(0.80, 1.04)
            row[:, idx[:2]] *= dark
        row[:2] *= dark
        im[y0:y1] = row
    return im


save("wood", boards(grade(ven, 0.70, 0.78, (1, 0.93, 0.84)), 8, 2, 0.35), (3.6, 1.44))
save("deck", boards(grade(ven, 0.62, 0.95, (1, 0.80, 0.62)), 8, 2, 0.2), (2.4, 1.56))
# ---- cane webbing
n = 512
S = 4
im = np.zeros((n, n, 3), np.uint8)
im[:] = (20, 14, 9)
c = n // 4


def ln(p, q, w, col):
    cv2.line(im, p, q, col, w, cv2.LINE_AA)


for k in range(-4, 9):
    for d in (-9, 9):
        ln((k * c + d + c // 2, -9), (k * c + d + c // 2, n + 9), 8, (196, 158, 104))
        ln((-9, k * c + d + c // 2), (n + 9, k * c + d + c // 2), 8, (214, 176, 122))
    ln(
        (k * c - n, -0), (k * c + n - n + n, n) if False else (k * c, n), 9, (205, 166, 112)
    ) if False else None
for k in range(-8, 13):
    ln((k * c, 0), (k * c + n, n), 9, (203, 165, 111))
    ln((k * c, 0), (k * c - n, n), 9, (186, 148, 97))
cane = (np.asarray(im, np.float32) / 255) ** 2.2 * (0.85 + 0.3 * noise(n, n, 16, 16, 3))[..., None]
save("cane", cane, (0.085, 0.085))


# ---- stones
def trav(w, h, fx, fy, base=((0.70, 0.60, 0.475), (0.56, 0.455, 0.335))):
    b = noise(w, h, fx, fy, 6, 0.55)
    f = noise(w, h, fx * 3, fy * 10, 3)
    a = mix(base[0], base[1], np.clip(b * 1.5 - 0.35, 0, 1) * 0.75 + f * 0.18)
    pit = (noise(w, h, fx * 24, fy * 14, 2) > 0.80) & (noise(w, h, fx * 4, fy * 6, 2) > 0.5)
    return a * (1 - 0.35 * cv2.GaussianBlur(pit.astype(np.float32), (0, 0), 1.2))[..., None]


save("trav", trav(1024, 1024, 3, 9), (1.2, 1.2))
w, h = 2048, 1024
q = noise(w, h, 4, 2, 5)
r = noise(w, h, 5, 3, 6, 0.6)
v = 1 - np.abs(2 * ((q * 3.2 + r * 1.1) % 1) - 1)
vein = np.clip((v - 0.90) / 0.10, 0, 1) ** 1.6 * np.clip(noise(w, h, 6, 3, 3) * 1.8 - 0.4, 0, 1)
v2 = 1 - np.abs(2 * ((r * 5 + q * 2) % 1) - 1)
fine = np.clip((v2 - 0.95) / 0.05, 0, 1) * 0.35
sl = mix((0.80, 0.765, 0.70), (0.70, 0.655, 0.585), np.clip(noise(w, h, 3, 2, 5) * 1.3 - 0.3, 0, 1) * 0.7)
sl = mix(sl, (0.46, 0.33, 0.19), vein * 0.75)
sl = mix(sl, (0.55, 0.49, 0.42), fine)
save("slab", sl[::1, ::1], (3.2, 1.6))
n = 1024
t = np.zeros((n, n, 3), np.float32)
t[:] = (0.63, 0.58, 0.50)
t *= (0.95 + 0.1 * noise(n, n, 64, 64, 2))[..., None]
for i in range(1500):
    r0 = R.uniform(3, 17) * R.uniform(0.5, 1)
    cx, cy = R.integers(0, n, 2)
    k = R.integers(4, 7)
    an = np.sort(R.uniform(0, 6.28, k))
    col = [
        (0.80, 0.76, 0.70),
        (0.42, 0.23, 0.14),
        (0.30, 0.32, 0.25),
        (0.22, 0.20, 0.19),
        (0.66, 0.50, 0.33),
        (0.74, 0.70, 0.64),
    ][R.integers(0, 6)]
    P = np.stack([np.cos(an) * r0 * R.uniform(0.7, 1.2, k), np.sin(an) * r0 * R.uniform(0.6, 1.1, k)], 1)
    for ox in (-n, 0, n):
        for oy in (-n, 0, n):
            if -20 < cx + ox < n + 20 and -20 < cy + oy < n + 20:
                cv2.fillPoly(
                    t, [(P + (cx + ox, cy + oy)).astype(np.int32)], tuple(float(z) for z in col), cv2.LINE_AA
                )


def grid(a, nx, ny, g, col):
    H_, W_ = a.shape[:2]
    for i in range(nx):
        a[:, int(i * W_ / nx) : int(i * W_ / nx) + g] = col
    for j in range(ny):
        a[int(j * H_ / ny) : int(j * H_ / ny) + g] = col
    return a


save("terrazzo", grid(t.copy(), 2, 2, 2, (0.45, 0.41, 0.36)), (1.2, 1.2))
fl = trav(1024, 1024, 3, 4, ((0.74, 0.665, 0.56), (0.66, 0.575, 0.465)))
for i in range(2):
    for j in range(2):
        fl[j * 512 : (j + 1) * 512, i * 512 : (i + 1) * 512] = np.roll(
            fl[j * 512 : (j + 1) * 512, i * 512 : (i + 1) * 512], int(R.integers(0, 512)), 1
        ) * R.uniform(0.96, 1.02)
save("floor", grid(fl, 2, 2, 2, (0.50, 0.43, 0.34)), (1.6, 1.6))
bt = trav(1024, 1024, 3, 8, ((0.70, 0.625, 0.525), (0.61, 0.525, 0.42)))
for i in range(2):
    for j in range(4):
        bt[j * 256 : (j + 1) * 256, i * 512 : (i + 1) * 512] = np.roll(
            bt[j * 256 : (j + 1) * 256, i * 512 : (i + 1) * 512], int(R.integers(0, 512)), 1
        ) * R.uniform(0.94, 1.03)
save("btile", grid(bt, 2, 4, 3, (0.48, 0.41, 0.33)), (1.2, 1.2))
z = np.zeros((1024, 1024, 3), np.float32)
for i in range(8):
    for j in range(16):
        c0 = mix((0.115, 0.165, 0.105), (0.235, 0.285, 0.185), R.random())
        g = np.linspace(R.uniform(0.8, 1), R.uniform(1, 1.25), 128)[None, :, None]
        z[j * 64 : (j + 1) * 64, i * 128 : (i + 1) * 128] = c0 * g
save(
    "zellige",
    grid(z * (0.85 + 0.3 * noise(1024, 1024, 20, 40, 3))[..., None], 8, 16, 4, (0.42, 0.38, 0.32)),
    (1.0, 1.0),
)
# ---- plaster, cloth, rugs (neutral: the page and Blender tint them)
save(
    "lime",
    np.repeat(
        (0.80 + 0.20 * (0.65 * noise(1024, 1024, 3, 3, 6, 0.6) + 0.35 * noise(1024, 1024, 9, 5, 4)))[
            ..., None
        ],
        3,
        2,
    ),
    (2.6, 2.6),
)
yy, xx = np.mgrid[0:512, 0:512]
wv = (
    0.80
    + 0.13 * np.sin(xx * 2 * np.pi / 8) * np.sign(np.sin(yy * 2 * np.pi / 16))
    + 0.07 * (noise(512, 512, 60, 60, 2) - 0.5) * 2
)
save("weave", np.repeat(np.clip(wv + 0.06, 0, 1)[..., None], 3, 2), (0.12, 0.12))
bo = noise(512, 512, 40, 40, 3)
save("boucle", np.repeat((0.62 + 0.38 * bo)[..., None], 3, 2), (0.30, 0.30))
rg = 0.80 + 0.2 * noise(1024, 1024, 110, 220, 2)
a = np.repeat(rg[..., None], 3, 2) * np.array((0.74, 0.68, 0.585), np.float32)
for k in range(4):  # a quiet hand-knotted lattice
    cv2.polylines(
        a,
        [np.array([[k * 256, 0], [k * 256 + 128, 512], [k * 256, 1024]], np.int32)],
        False,
        (0.50, 0.40, 0.29),
        5,
        cv2.LINE_AA,
    )
    cv2.polylines(
        a,
        [np.array([[k * 256 + 256, 0], [k * 256 + 128, 512], [k * 256 + 256, 1024]], np.int32)],
        False,
        (0.50, 0.40, 0.29),
        5,
        cv2.LINE_AA,
    )
a *= (0.93 + 0.14 * noise(1024, 1024, 200, 200, 1))[..., None]
save("rugc", a, (1.0, 1.0))
j = np.zeros((512, 512), np.float32)
for r_ in range(32):
    j[r_ * 16 : (r_ + 1) * 16] = (
        0.55 + 0.45 * np.abs(np.sin((np.arange(512) / 512 * 32 + (r_ % 2) * 0.5) * np.pi))
    )[None] * (0.62 + 0.38 * np.sin(np.linspace(0, np.pi, 16)))[:, None]
save(
    "jute",
    (j * (0.85 + 0.3 * noise(512, 512, 24, 24, 2)))[..., None] * np.array((0.62, 0.45, 0.27), np.float32),
    (0.40, 0.40),
)
# ---- pictures: paper or canvas grain over quiet shapes
INK, CREAM, TERRA, OLIVE, OCH, CLAY, SAGE, NAVY = [
    np.array(c, np.float32)
    for c in (
        (0.045, 0.04, 0.035),
        (0.80, 0.745, 0.65),
        (0.47, 0.155, 0.075),
        (0.155, 0.165, 0.075),
        (0.56, 0.34, 0.105),
        (0.60, 0.36, 0.235),
        (0.36, 0.39, 0.28),
        (0.05, 0.085, 0.125),
    )
]


def paper(w, h, c=CREAM):
    return np.ones((h, w, 3), np.float32) * c


def lay(a, mask, c, rough=0.0):
    m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.1)
    k = (
        1 - 0.28 * noise(a.shape[1], a.shape[0], 7, 9, 5)
        if not rough
        else 1 - rough * noise(a.shape[1], a.shape[0], 90, 12, 3)
    )
    a[:] = mix(a, a * 0 + c * k[..., None], m * 0.96)


def fin(n, a, s):
    h, w = a.shape[:2]
    a = a * (0.93 + 0.10 * noise(w, h, w // 6, h // 6, 1))[..., None]
    save(n, a, s)


def coords(w, h):
    y, x = np.mgrid[0:h, 0:w]
    return x / w, y / h


a = paper(1400, 900)
x, y = coords(1400, 900)
ar = 1400 / 900
lay(a, (((x - 0.70) * ar) ** 2 + (y - 0.34) ** 2) < 0.215**2, OCH)
wob = lambda f, p, s: s * np.sin(x * f + p) + s * 0.5 * np.sin(x * f * 2.3 + p * 2)
for t_, f, p, s, c0 in (
    (0.52, 5, 0.3, 0.05, CLAY),
    (0.63, 6.5, 2, 0.045, TERRA),
    (0.75, 4.2, 4, 0.05, OLIVE),
    (0.88, 7, 1, 0.03, INK),
):
    lay(a, y > t_ + wob(f, p, s), c0)
fin("pic1", a, (1, 1))
a = paper(700, 960)
x, y = coords(700, 960)
r = np.hypot((x - 0.5) * 700 / 960, y - 0.66)
for k, c0 in enumerate((TERRA, CREAM, OCH, CREAM, OLIVE, CREAM, INK)):
    lay(
        a,
        ((r < 0.33 - k * 0.047) & (y < 0.66))
        | ((np.abs(x - 0.5) * 700 / 960 < 0.33 - k * 0.047) & (y >= 0.66) & (y < 0.88)),
        c0,
    )
fin("pic2", a, (1, 1))
a = paper(1100, 800, CREAM * 0.97)
x, y = coords(1100, 800)
for i in range(11):
    for k in range(8):
        t_ = R.random()
        c0 = [NAVY, TERRA, OLIVE, OCH, CLAY][R.integers(0, 5)]
        X, Y = (i + 0.5) / 11, (k + 0.5) / 8
        if t_ < 0.5:
            lay(a, (np.abs(x - X) * 11 + np.abs(y - Y) * 8) < 0.42, c0)
        elif t_ < 0.75:
            lay(a, (np.abs(x - X) * 11 < 0.36) & ((y * 8 * 4) % 1 < 0.45) & (np.abs(y - Y) * 8 < 0.38), c0)
fin("pic3", a, (1, 1))


def leafs(n, seed, c0, bg):
    a = paper(600, 800, bg)
    r = np.random.default_rng(seed)
    s = np.zeros((800, 600), np.float32)
    stem = [(300 + int(60 * np.sin(t * 1.6 + seed)), 760 - int(t * 640)) for t in np.linspace(0, 1, 40)]
    cv2.polylines(s, [np.array(stem, np.int32)], False, 1.0, 5, cv2.LINE_AA)
    for i in range(4, 38, 3):
        for sd in (-1, 1):
            L = 150 * (1 - i / 52) * r.uniform(0.8, 1.1)
            an = -1.57 + sd * r.uniform(0.75, 1.05)
            p = np.array(stem[i], float)
            u = np.array((np.cos(an), np.sin(an)))
            nrm = np.array((-u[1], u[0]))
            t = np.linspace(0, 1, 24)
            wd = np.sin(t * np.pi) ** 0.8 * L * 0.17
            pts = np.concatenate(
                [
                    p + u * t[:, None] * L + nrm * wd[:, None],
                    (p + u * t[:, None] * L - nrm * wd[:, None])[::-1],
                ]
            )
            cv2.fillPoly(s, [pts.astype(np.int32)], 1.0, cv2.LINE_AA)
    lay(a, s, c0)
    fin(n, a, (1, 1))


leafs("pic4", 1, OLIVE, CREAM)
leafs("pic5", 4, TERRA, CREAM * 0.96)
a = paper(1200, 760, mix(SAGE, CREAM, 0.6))
x, y = coords(1200, 760)
for t_, f, p, s, k in (
    (0.40, 4, 1, 0.07, 0.30),
    (0.54, 5, 3, 0.06, 0.55),
    (0.68, 3.5, 5, 0.06, 0.8),
    (0.83, 6, 2, 0.04, 1.0),
):
    lay(
        a,
        y > t_ + s * np.sin(x * f + p) + s * 0.4 * np.sin(x * f * 3.1 + p),
        mix(mix(SAGE, CREAM, 0.5), OLIVE * 0.8, k),
    )
lay(a, (((x - 0.3) * 1.58) ** 2 + (y - 0.24) ** 2) < 0.09**2, CREAM)
fin("pic6", a, (1, 1))
a = paper(1500, 700, mix(CLAY, CREAM, 0.72))
x, y = coords(1500, 700)
q = noise(1500, 700, 3, 2, 5)
lay(a, (x > 0.30) & (x < 0.62), mix(TERRA, CLAY, 0.35), 0.35)
lay(a, (x > 0.55) & (y > 0.22 + 0.05 * q) & (y < 0.80), INK * 1.3, 0.5)
lay(a, (np.abs(x - 0.22) < 0.012), OCH)
lay(a, (((x - 0.40) * 2.14) ** 2 + (y - 0.45) ** 2) < 0.17**2, OCH, 0.3)
fin("pic7", a, (1, 1))
a = paper(560, 760, mix(TERRA, CLAY, 0.4))
x, y = coords(560, 760)
for k in range(7):
    lay(a, np.abs(np.hypot((x - 0.5) * 0.74, y - 0.95) - (0.18 + k * 0.1)) < 0.018, CREAM)
fin("pic8", a, (1, 1))
a = paper(1100, 700, CREAM)
x, y = coords(1100, 700)
lay(a, np.abs(y - (0.55 + 0.12 * np.sin(x * 6))) < 0.17 + 0.05 * np.sin(x * 9), SAGE * 0.75, 0.4)
lay(a, np.abs(y - (0.45 + 0.10 * np.sin(x * 5 + 1.5))) < 0.035, OCH)
lay(a, (((x - 0.76) * 1.57) ** 2 + (y - 0.30) ** 2) < 0.12**2, TERRA)
fin("pic9", a, (1, 1))
# ---- brushed steel: fine upright strokes, painted last so that every other picture keeps its dice
strokes = noise(512, 512, 170, 1, 2) * 0.6 + noise(512, 512, 60, 2, 3) * 0.4
save("brushed", np.repeat((0.60 + 0.08 * strokes)[..., None], 3, 2) * np.array((1, 1, 1.01), np.float32), (0.25, 0.60))
json.dump(SZ, open(f"{H}/tex/sizes.json", "w"))
print(len(SZ), "textures")
