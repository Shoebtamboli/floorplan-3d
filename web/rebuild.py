"""After a change to the page only: new code, styles and markup in flat.html, the same packed light.

FLAT=<project folder> python3 rebuild.py        (after a change to the flat itself: pack.py)
"""

import os

from write_page import write_page

START = "window.FLAT="

project = os.path.abspath(os.environ["FLAT"])
with open(f"{project}/flat.html") as file:
    page = file.read()
start = page.index(START) + len(START)
write_page(project, page[start : page.index("</script>", start)])
