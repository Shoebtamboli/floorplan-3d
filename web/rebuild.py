"""Code-only rebuild: swaps styles, markup and script in ../flat.html, keeps the packed maps. Full rebuild: pack.py"""

import os, subprocess

H = os.path.dirname(os.path.abspath(__file__))
P = os.path.abspath(os.environ["FLAT"])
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
h = open(f"{P}/flat.html").read()
a = h.index("window.FLAT=") + 12
data = h[a : h.index("</script>", a)]
page = (
    open(f"{H}/src/index.html")
    .read()
    .replace("/*DATA*/", data)
    .replace("/*APP*/", open(f"{P}/app.js").read().replace("</script", "<\\/script"))
)
open(f"{P}/flat.html", "w").write(page)
print(len(page) // 1048576, "MB")
