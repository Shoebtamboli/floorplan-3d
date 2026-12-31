"""After a change to the page only: new code, styles and markup in flat.html, the same packed light.

FLAT=<project folder> ~/.blueprint/venv/bin/python rebuild.py        (after a change to the flat itself: pack.py)
"""

import os

from write_page import read_page, write_page

project = os.path.abspath(os.environ["FLAT"])
data = read_page(project)
write_page(project, data, *(["tower/index.html", "tower/main.js"] if "tower" in data else []))
