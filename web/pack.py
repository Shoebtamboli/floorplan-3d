"""FLAT=<project folder> python pack.py: raw bakes + textures + glb + app.js -> one self-contained <project>/flat.html"""

import base64, io, json, os, subprocess
import cv2, numpy as np
from PIL import Image

H = os.path.dirname(os.path.abspath(__file__))
A = os.environ.get("BLUEPRINT_ASSETS") or os.path.expanduser("~/.blueprint/polyhaven")
P = os.path.abspath(os.environ["FLAT"])
sc = json.load(open(f"{P}/scene.json"))
rng = np.random.default_rng(1)


def uri(im, q=88):
    b = io.BytesIO()
    im.save(b, "WEBP", quality=q, method=4)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


raw = lambda r, c: np.load(f"{P}/raw/{r}__{c}.npy").astype(np.float32)[..., :3]


def enc(a, cap):  # cube-root coding keeps the dark end smooth; the page cubes it back
    mx = float(min(cap, max(np.percentile(a.max(axis=2) if a.ndim == 3 else a, 99.8), 1e-3)))
    return np.cbrt(np.clip(a / mx, 0, 1)), mx


def fill(
    a, m
):  # unlit pixels and the gaps between islands take the nearest lit pixel, so no filter can pull black in
    _, lab = cv2.distanceTransformWithLabels(
        (~m).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
    )
    idx = np.zeros(lab.max() + 1, np.int64)
    idx[lab[m]] = np.flatnonzero(m)
    return a.reshape(-1, 3)[idx[lab]].reshape(a.shape)


def smooth(
    a,
):  # soft indoor daylight: fill around each island, pull stray bright or dark dots to their surroundings, then even out grain
    f = fill(a, a.sum(axis=2) > 1e-5)
    l = np.log2(f + 3e-3).astype(np.float32)
    lo, hi = l.min(), l.max()
    q = ((l - lo) / (hi - lo) * 255).astype(np.uint8)
    for k in (15, 9):
        med = (
            np.dstack([cv2.medianBlur(q[..., c], k) for c in range(3)]).astype(np.float32) / 255 * (hi - lo)
            + lo
        )
        l = np.where(np.abs(l - med).max(axis=2, keepdims=True) > 0.38, med, l)
        q = ((l - lo) / (hi - lo) * 255).clip(0, 255).astype(np.uint8)
    l = cv2.bilateralFilter(cv2.bilateralFilter(l.astype(np.float32), 13, 0.6, 6), 9, 0.4, 4)
    return (np.exp2(l) - 3e-3).clip(0)  # unlit pixels inside an island take their neighbours' light too


def clean(t):  # bake grain: a median inside the islands, then non-local means; dither back to 8 bit
    t = fill(t, t.max(axis=2) > 0.02).astype(np.float32)
    t = np.dstack([cv2.medianBlur(t[..., k].copy(), 5) for k in range(3)])
    u = (t * 255).clip(0, 255).astype(np.uint8)
    u = cv2.fastNlMeansDenoisingColored(u, None, 9, 9, 5, 17).astype(np.float32)
    u = cv2.bilateralFilter(u, 9, 14, 4)
    return (u + rng.random(u.shape) - 0.5).clip(0, 255).round().astype(np.uint8)


import hashlib

wrong = [
    r
    for r in sc["nb"]
    if not os.path.exists(f"{P}/raw/{r}.uv.npz")
    or hashlib.md5(np.round(np.load(f"{P}/raw/{r}.uv.npz")["uv"], 5).tobytes()).hexdigest() != sc["uv"][r]
    or any(not os.path.exists(f"{P}/raw/{r}__{c}.npy") for c in ["night", "day", r] + sc["nb"][r])
]
if wrong:
    raise SystemExit(
        f"The light does not belong to the model in: {', '.join(wrong)}. Run engine/export.py without --nobake first."
    )
maps, mxs, avg = {}, {}, {}
for r, nb in sc["nb"].items():
    n, o = raw(r, "night"), raw(r, r)
    cov = o.sum(axis=2) > 1e-4
    en, mn = enc(n, 2)
    eo, mo = enc(o, 4)
    ims = [Image.fromarray(clean(en)), Image.fromarray(clean(eo))]
    mn_ = []
    an = []
    for i in range(0, len(nb), 3):
        ch = np.zeros((1024, 1024, 3), np.float32)
        for j, c in enumerate(nb[i : i + 3]):
            e, m = enc(raw(r, c).mean(axis=2) / 0.8333, 3)
            ch[..., j] = e
            mn_.append(m)
        ims.append(Image.fromarray(clean(ch)))
    dd = raw(r, "day")
    ed, md = enc(smooth(dd), 1.5)
    ims.append(Image.fromarray(clean(ed)))
    an = [
        float(raw(r, c).mean(axis=2)[cov[:: cov.shape[0] // 1024, :: cov.shape[1] // 1024]].mean())
        for c in nb
    ]
    maps[r] = [uri(i) for i in ims]
    mxs[r] = dict(day=md, night=mn, own=mo, nb=mn_)
    f = lambda a: [float(np.clip(a[..., k][cov], 0, 3).mean()) for k in range(3)]
    avg[r] = dict(day=f(dd), night=f(n), own=f(o), nb=an)
# ---- tiling surfaces, sized in metres
Z = json.load(open(f"{H}/../engine/tex/sizes.json"))
tex = {
    k: dict(src=uri(Image.open(f"{H}/../engine/tex/{k}.jpg").convert("RGB"), 84), size=v)
    for k, v in Z.items()
}
tex["linen_n"] = dict(
    src=uri(Image.open(f"{A}/rough_linen/nor.jpg").convert("RGB").resize((512, 512)), 85),
    size=(0.35, 0.35),
    normal=True,
)
tex["boucle_n"] = dict(
    src=uri(Image.open(f"{A}/wool_boucle/nor.jpg").convert("RGB").resize((512, 512)), 85),
    size=(0.3, 0.3),
    normal=True,
)
subprocess.run(
    [
        f"{H}/node_modules/.bin/esbuild",
        f"{H}/src/main.js",
        "--bundle",
        "--minify",
        "--format=iife",
        f"--outfile={P}/app.js",
        "--log-level=warning",
    ],
    check=True,
)
data = json.dumps(
    dict(
        scene=sc,
        maps=maps,
        max=mxs,
        avg=avg,
        tex=tex,
        glb=base64.b64encode(open(f"{P}/flat.glb", "rb").read()).decode(),
    )
)
page = (
    open(f"{H}/src/index.html")
    .read()
    .replace("/*DATA*/", data)
    .replace("/*APP*/", open(f"{P}/app.js").read().replace("</script", "<\\/script"))
)
open(f"{P}/flat.html", "w").write(page)
print("flat.html", len(page) // 1048576, "MB")
