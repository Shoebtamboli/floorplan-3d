"""Bundle the page's code and put it, with the flat's data, into one self-contained <project>/flat.html."""

import base64
import json
import os
import subprocess

import numpy as np
from shrink import shrink

WEB = os.path.dirname(os.path.abspath(__file__))
PIECE = 200_000  # characters; the bar on the page moves on with every piece that has arrived


def bundle_code(project, start="main.js"):
    output = f"{project}/app.js"
    esbuild = f"{WEB}/node_modules/.bin/esbuild"
    options = ["--bundle", "--minify", "--format=iife", "--log-level=warning"]
    subprocess.run([esbuild, f"{WEB}/src/{start}", *options, f"--outfile={output}"], check=True)
    with open(output) as file:
        return file.read().replace("</script", "<\\/script")


def write_page(project, data, template="index.html", start="main.js"):
    """What the page needs to start comes before its code; the light of the empty rooms may still arrive while you walk."""
    for model in data.get("models", [data] if "glb" in data else []):
        file = base64.b64decode(model["glb"])
        if file.startswith(b"glTF"):
            model["glb"] = base64.b64encode(shrink(file)).decode()
    later = {}
    if "empty" in data:
        data = {**data, "empty": {**data["empty"]}}
        later = {"maps": data["empty"].pop("maps")}

    with open(f"{WEB}/src/{template}") as file:
        page = file.read()
    now = in_pieces(data, "data")
    page = page.replace("/*COUNT*/", str(now.count("<script")))
    page = page.replace("<!--DATA-->", now).replace("<!--LATER-->", in_pieces(later, "later") if later else "")
    page = page.replace("/*APP*/", bundle_code(project, start))
    with open(f"{project}/flat.html", "w") as file:
        file.write(page)
    print(f"flat.html {len(page) / 1e6:.1f} MB")


def as_text(numbers, kind, scale=1):
    values = np.array(numbers, np.float64) * scale
    return base64.b64encode((values.round() if scale != 1 else values).astype(kind).tobytes()).decode()


def in_pieces(data, name):
    text = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    pieces = [text[i : i + PIECE] for i in range(0, len(text), PIECE)]
    return "\n".join(f'<script type="text/plain" class="{name}">{piece}</script>' for piece in pieces)


def read_page(project):
    """The data of a page made before."""
    with open(f"{project}/flat.html") as file:
        page = file.read()
    old = "window.FLAT="  # pages up to version 0.2
    if old + "{" in page:
        start = page.index(old) + len(old)
        return json.loads(page[start : page.index("</script>", start)])

    def pieces(name):
        return "".join(part.split("</script>", 1)[0] for part in page.split(f'<script type="text/plain" class="{name}">')[1:])

    data = json.loads(pieces("data"))
    if "empty" in data:
        data["empty"] |= json.loads(pieces("later"))
    return data
