"""Make the model small enough for a phone: about a fifth, and nothing you could see is lost.

A coordinate becomes a whole number of steps (a quarter of a millimetre), written as the difference to the corner
before it, all first bytes together, then all second bytes: that packs well. web/src/unpack.js undoes it.
"""

import gzip
import io
import json
import struct

import numpy as np
from PIL import Image

STEPS = {"POSITION": 4096, "NORMAL": 511, "TEXCOORD_0": 4096, "TEXCOORD_1": 16384}  # to 1 (metre, unit, width of a map)
NUMBERS = {5123: "<u2", 5125: "<u4"}


def shrink(glb):
    """A .glb file -> its packed form."""
    length = struct.unpack("<I", glb[12:16])[0]
    model, content = json.loads(glb[20 : 20 + length]), glb[28 + length :]
    views = model["bufferViews"]
    packed = {}  # number of a view -> its bytes

    def bytes_of(view):
        start = views[view].get("byteOffset", 0)
        return content[start : start + views[view]["byteLength"]]

    for mesh in model["meshes"]:
        for part in mesh["primitives"]:
            for kind, number in [*part["attributes"].items(), ("", part["indices"])]:
                accessor = model["accessors"][number]
                view, count = accessor["bufferView"], accessor["count"]
                if view in packed or (kind and kind not in STEPS):
                    continue
                if kind:
                    values = np.frombuffer(bytes_of(view), "<f4").reshape(count, -1).astype(np.float64)
                    values = np.rint(values * STEPS[kind]).astype(np.int64)
                else:
                    values = np.frombuffer(bytes_of(view), NUMBERS[accessor["componentType"]]).astype(np.int64)[:, None]
                views[view]["packed"] = [count, values.shape[1], STEPS.get(kind, 0), views[view]["byteLength"] // values.size]
                packed[view] = in_planes(values)

    for picture in model.get("images", []):
        if picture["mimeType"] == "image/png":
            file = io.BytesIO()
            Image.open(io.BytesIO(bytes_of(picture["bufferView"]))).save(file, "WEBP", quality=88, method=6)
            if len(file.getvalue()) < views[picture["bufferView"]]["byteLength"]:
                packed[picture["bufferView"]] = file.getvalue()
                views[picture["bufferView"]]["byteLength"] = len(file.getvalue())
                picture["mimeType"] = "image/webp"

    text = json.dumps(model, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    parts = [struct.pack("<II", len(text), len(content)), text]
    parts += [packed.get(view) or bytes_of(view) for view in range(len(views))]
    return gzip.compress(b"".join(parts), 9, mtime=0)


def in_planes(values):
    steps = np.diff(values, axis=0, prepend=0)
    folded = ((steps << 1) ^ (steps >> 63)).astype("<u4")  # small numbers of either sign become small numbers
    return folded.T.copy().view(np.uint8).reshape(-1, 4).T.tobytes()
