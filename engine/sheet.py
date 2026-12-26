"""Contact sheet: sheet.py out.png cols width file..."""

import sys
from PIL import Image, ImageDraw

o, c, w, *f = sys.argv[1:]
c, w = int(c), int(w)
h = w * 9 // 16
r = -(-len(f) // c)
im = Image.new("RGB", (c * w, r * h))
d = ImageDraw.Draw(im)
for i, p in enumerate(f):
    x, y = i % c * w, i // c * h
    im.paste(Image.open(p).convert("RGB").resize((w, h)), (x, y))
    d.text((x + 6, y + 4), p.split("/")[-1][:-4], fill="yellow")
im.save(o)
