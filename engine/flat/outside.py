"""What you see through the windows in Blender's own pictures: dusk, a lit skyline, tree tops."""

import random

import bkit as K
import bmesh
import bpy

from flat.boxes import plan_box
from flat.materials import plain
from flat.project import CENTER_X, CENTER_Y, scene

GROUND = -30  # metres below the flat
BUILDINGS, TREES = 64, 620


def dusk_sky():
    """Returns the input that sets how bright the sky is."""
    world = bpy.data.worlds.new("dusk")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    background = next(node for node in nodes if node.type == "BACKGROUND")
    direction = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(direction.outputs["Generated"], split.inputs[0])
    colours = [
        (0, (0.62, 0.30, 0.20)),
        (0.06, (0.50, 0.29, 0.30)),
        (0.22, (0.15, 0.19, 0.36)),
        (1, (0.03, 0.06, 0.17)),
    ]
    links.new(K.ramp(nodes, links, split.outputs[2], colours), background.inputs["Color"])
    background.inputs["Strength"].default_value = 0.38
    return background.inputs["Strength"]


def lit_facade():
    """Dark walls with a window grid in which one window in seven is lit."""
    material, nodes, links, surface_ = K.new_mat("city")

    def vector_math(operation, source, factor=None):
        node = nodes.new("ShaderNodeVectorMath")
        node.operation = operation
        links.new(source, node.inputs[0])
        if factor:
            node.inputs[1].default_value = factor
        return node.outputs[0]

    def above(value, limit):
        return K.math_node(nodes, links, "GREATER_THAN", value, limit)

    position = nodes.new("ShaderNodeNewGeometry")
    axes = nodes.new("ShaderNodeSeparateXYZ")
    links.new(position.outputs["Position"], axes.inputs[0])
    on_wall = nodes.new("ShaderNodeCombineXYZ")
    links.new(K.math_node(nodes, links, "ADD", axes.outputs[0], axes.outputs[1]), on_wall.inputs[0])
    links.new(axes.outputs[2], on_wall.inputs[1])
    grid = vector_math("MULTIPLY", on_wall.outputs[0], (0.62, 0.40, 1))

    chance = nodes.new("ShaderNodeTexWhiteNoise")
    links.new(vector_math("FLOOR", grid), chance.inputs["Vector"])
    within_cell = nodes.new("ShaderNodeSeparateXYZ")
    links.new(vector_math("FRACTION", grid), within_cell.inputs[0])

    lit = above(chance.outputs["Value"], 0.86)
    for part in (within_cell.outputs[0], within_cell.outputs[1]):
        lit = K.math_node(nodes, links, "MULTIPLY", lit, above(part, 0.45))
    K.inp(surface_, "Base Color", (0.06, 0.06, 0.08, 1))
    K.inp(surface_, "Emission Color", (1, 0.68, 0.36, 1))
    links.new(K.math_node(nodes, links, "MULTIPLY", lit, 1.1), surface_.inputs["Emission Strength"])
    return material


def build_city(dice):
    facade = lit_facade()
    for _ in range(BUILDINGS):
        x = dice.uniform(-260, 280) + CENTER_X - 6.065
        y = dice.uniform(120, 430) + CENTER_Y - 2.45
        top = dice.uniform(-16, 4) + (dice.random() < 0.25) * dice.uniform(4, 20)
        width = dice.uniform(12, 26)
        depth = dice.uniform(10, 18)
        plan_box("city", x, y, x + width, y + depth, GROUND, top, facade, bevel=0)


def build_trees(dice):
    """One mesh of lumpy spheres; the page gives them leaves."""
    green = plain("trees", (0.018, 0.03, 0.016), 1)
    plan_box("ground", -500, -300, 500, 600, GROUND - 1, GROUND, green, bevel=0)

    ball = bmesh.new()
    bmesh.ops.create_icosphere(ball, subdivisions=1, radius=1)
    ball_points = [vertex.co.copy() for vertex in ball.verts]
    ball_faces = [[vertex.index for vertex in face.verts] for face in ball.faces]
    ball.free()

    points, faces = [], []
    for _ in range(TREES):
        y = 14 + 230 * dice.random() ** 1.5  # denser close by
        x = dice.uniform(-1, 1) * (45 + y * 0.95) + 6 + CENTER_X - 6.065
        y += CENTER_Y - 2.45
        radius = dice.uniform(2.6, 5.2)
        z = GROUND + radius * dice.uniform(0.8, 1.5)
        first = len(points)
        for point in ball_points:
            points.append(
                (
                    x + point.x * radius * dice.uniform(0.8, 1.15),
                    -y + point.y * radius * dice.uniform(0.8, 1.15),
                    z + point.z * radius * dice.uniform(0.7, 1.0),
                )
            )
        faces += [[first + index for index in face] for face in ball_faces]

    mesh = bpy.data.meshes.new("canopy")
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(green)
    for face in mesh.polygons:
        face.use_smooth = True
    canopy = bpy.data.objects.new("ground", mesh)
    scene.collection.objects.link(canopy)
    K.PARTS.append((canopy, "misc"))


SKY = dusk_sky()


def build_outside():
    dice = random.Random(4)
    build_city(dice)
    build_trees(dice)
