"""Every surface in the flat. The page has the same names in web/src: change both."""

import json

import bkit as K
import bpy

from flat.project import ENGINE, PLAN, ROOM_TYPE

plain, fabric = K.principled, K.fabric
TEXTURE_SIZE = json.load(open(f"{ENGINE}/tex/sizes.json"))


def surface(name, tex, rough=0.5, tint=(1, 1, 1), metal=0.0, bump=0.0, sheen=0.0):
    """An image laid in metres on the two axes a face lies in, as the web page does it."""
    m, N, L, b = K.new_mat(name)
    g = N.new("ShaderNodeNewGeometry")
    w, h = TEXTURE_SIZE[tex]
    s = N.new("ShaderNodeSeparateXYZ")
    L.new(g.outputs["Position"], s.inputs[0])
    na = N.new("ShaderNodeSeparateXYZ")
    L.new(g.outputs["True Normal"], na.inputs[0])
    A = [K.math_node(N, L, "ABSOLUTE", o) for o in na.outputs]
    xz = K.math_node(N, L, "GREATER_THAN", A[0], K.math_node(N, L, "MAXIMUM", A[1], A[2]))
    zt = K.math_node(N, L, "GREATER_THAN", A[2], K.math_node(N, L, "MAXIMUM", A[0], A[1]))
    u = K.mix_f(N, L, xz, s.outputs[0], s.outputs[1])
    v = K.mix_f(N, L, zt, s.outputs[2], s.outputs[1])
    c = N.new("ShaderNodeCombineXYZ")
    L.new(K.math_node(N, L, "DIVIDE", u, w), c.inputs[0])
    L.new(K.math_node(N, L, "DIVIDE", v, h), c.inputs[1])
    im = N.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(f"{ENGINE}/tex/{tex}.jpg", check_existing=True)
    L.new(c.outputs[0], im.inputs["Vector"])
    col = im.outputs["Color"]
    if tint != (1, 1, 1):
        col = K.mix_rgb(N, L, 1.0, col, tint, "MULTIPLY")
    L.new(col, b.inputs["Base Color"])
    K.inp(b, "Roughness", rough)
    K.inp(b, "Metallic", metal)
    if bump:
        K.bump_into(N, L, b, im.outputs["Color"], bump, 0.004)
    if sheen:
        K.inp(b, ["Sheen Weight", "Sheen"], sheen)
    return m


def pic(name):
    m, N, L, b = K.new_mat(name)
    t = N.new("ShaderNodeTexCoord")
    s = N.new("ShaderNodeSeparateXYZ")
    L.new(t.outputs["Generated"], s.inputs[0])
    c = N.new("ShaderNodeCombineXYZ")
    L.new(K.math_node(N, L, "ADD", s.outputs[0], s.outputs[1]), c.inputs[0])
    L.new(s.outputs[2], c.inputs[1])
    im = N.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(f"{ENGINE}/tex/{name}.jpg")
    L.new(c.outputs[0], im.inputs["Vector"])
    L.new(im.outputs["Color"], b.inputs["Base Color"])
    K.inp(b, "Roughness", 0.75)
    return m


def weave(n, c):
    return surface(n, "weave", 0.95, c, bump=0.25, sheen=0.3)


def boucle(n, c):
    return surface(n, "boucle", 0.98, c, bump=0.6, sheen=0.4)


MATERIALS = dict(
    paint=plain("paint", (0.82, 0.775, 0.695), 0.85),
    ceil=plain("ceil", (0.86, 0.85, 0.83), 0.8),
    ext=plain("ext", (0.60, 0.57, 0.54), 0.85),
    white=plain("white", (0.82, 0.81, 0.79), 0.3),
    upvc=plain("upvc", (0.85, 0.85, 0.85), 0.35),
    black=plain("black", (0.02, 0.02, 0.022), 0.4),
    steel=plain("steel", (0.6, 0.6, 0.6), 0.25, 1.0),
    basin=plain("basin", (0.42, 0.43, 0.44), 0.34),  # the inside of a steel sink: dull, so that it can hold light
    iron=plain("iron", (0.028, 0.028, 0.030), 0.62),
    shade=plain("shade", (0.30, 0.305, 0.315), 0.45),
    apple=plain("apple", (0.42, 0.035, 0.025), 0.32),
    orange=plain("orange", (0.78, 0.27, 0.03), 0.42),
    ceramic=plain("ceramic", (0.88, 0.88, 0.87), 0.08),
    water=plain("water", (0.22, 0.50, 0.55), 0.05),
    mirror=plain("mirror", (0.9, 0.9, 0.9), 0.02, 1.0),
    tv=plain("tv", (0.006, 0.006, 0.008), 0.08),
    glass=K.glass("glass"),
    frost=plain("frost", (0.55, 0.62, 0.66), 0.5),
    rail=K.glass("rail", (0.80, 0.93, 0.90)),
    oak=K.textured("oak", "oak_veneer_01", 1.83, value=0.80, sat=0.72),
    blue=fabric("blue", (0.055, 0.11, 0.21)),
    taupe=fabric("taupe", (0.36, 0.31, 0.26)),
    brown=fabric("brown", (0.10, 0.06, 0.04)),
    mustard=fabric("mustard", (0.55, 0.32, 0.06)),
    burg=fabric("burg", (0.22, 0.035, 0.045)),
    grey=fabric("grey", (0.42, 0.40, 0.37)),
)
MATERIALS.update(
    inox=surface("inox", "brushed", 0.30, metal=1.0),
    walnut=surface("walnut", "walnut", 0.42),
    oakl=surface("oakl", "oakl", 0.5),
    flute=surface("flute", "flute", 0.48),
    flutel=surface("flutel", "flutel", 0.5),
    cane=surface("cane", "cane", 0.7),
    trav=surface("trav", "trav", 0.38),
    slab=surface("slab", "slab", 0.14),
    terrazzo=surface("terrazzo", "terrazzo", 0.3),
    floor=surface("floor", "floor", 0.12),
    btile=surface("btile", "btile", 0.24),
    zellige=surface("zellige", "zellige", 0.1),
    wood=surface("wood", "wood", 0.36),
    deck=surface("deck", "deck", 0.65),
    rugc=surface("rugc", "rugc", 1.0, bump=0.5),
    jute=surface("jute", "jute", 1.0, bump=0.6),
    clay=surface("clay", "lime", 0.92, (0.60, 0.40, 0.29)),
    sage=surface("sage", "lime", 0.92, (0.43, 0.45, 0.34)),
    sand=surface("sand", "lime", 0.92, (0.80, 0.70, 0.57)),
    linen=weave("linen", (0.86, 0.82, 0.74)),
    cream=boucle("cream", (0.86, 0.80, 0.70)),
    olive=weave("olive", (0.17, 0.175, 0.085)),
    terra=weave("terra", (0.46, 0.165, 0.085)),
    ochre=weave("ochre", (0.55, 0.34, 0.12)),
    flax=weave("flax", (0.60, 0.49, 0.355)),
    char=weave("char", (0.09, 0.08, 0.07)),
    mush=boucle("mush", (0.52, 0.44, 0.35)),
    brass=plain("brass", (0.62, 0.43, 0.20), 0.28, 1.0),
    lacq=plain("lacq", (0.155, 0.17, 0.095), 0.38),
    shell=plain("shell", (0.80, 0.755, 0.67), 0.42),
    clayp=plain("clayp", (0.46, 0.235, 0.14), 0.8),
    chalk=plain("chalk", (0.74, 0.69, 0.60), 0.85),
    **{f"pic{i}": pic(f"pic{i}") for i in range(1, 10)},
)

# plan.json may give a plain surface another colour: "looks": {"ext": [r, g, b]}
for _name, _colour in PLAN.get("looks", {}).items():
    MATERIALS[_name] = plain(_name, tuple(_colour), 0.85 if _name in ("ext", "paint") else 0.4)

FLOOR_FINISH = {
    n: PLAN["rooms"][n].get("floor")
    or {"master": "wood", "balcony": "deck", "utility": "terrazzo", "toilet": "terrazzo", "stairs": "trav"}.get(t, "floor")
    for n, t in ROOM_TYPE.items()
}
SHEER = K.paper("sheer", (0.78, 0.74, 0.67), translucent=0.45)
