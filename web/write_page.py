"""Bundle the page's code and put it, with the flat's data, into one self-contained <project>/flat.html."""

import os
import subprocess

WEB = os.path.dirname(os.path.abspath(__file__))


def bundle_code(project):
    output = f"{project}/app.js"
    esbuild = f"{WEB}/node_modules/.bin/esbuild"
    options = ["--bundle", "--minify", "--format=iife", "--log-level=warning"]
    subprocess.run([esbuild, f"{WEB}/src/main.js", *options, f"--outfile={output}"], check=True)
    with open(output) as file:
        return file.read().replace("</script", "<\\/script")


def write_page(project, data):
    """data is the JSON text that the page finds as window.FLAT."""
    with open(f"{WEB}/src/index.html") as file:
        template = file.read()
    page = template.replace("/*DATA*/", data).replace("/*APP*/", bundle_code(project))
    with open(f"{project}/flat.html", "w") as file:
        file.write(page)
    print("flat.html", len(page) // 1048576, "MB")
