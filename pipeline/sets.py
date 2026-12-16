"""Brickhollow sets (backgrounds). Characters stand around y=0 facing -Y (towards camera)."""
import math
import random

import bpy

from characters import box, material


def _world(color, strength):
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = color
    bg.inputs["Strength"].default_value = strength


def _sun(energy, color=(1, 0.96, 0.9), rot=(math.radians(50), 0, math.radians(-35))):
    d = bpy.data.lights.new("sun", "SUN")
    d.energy = energy
    d.color = color
    d.angle = math.radians(3)
    o = bpy.data.objects.new("sun", d)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = rot


def _house(x, y, w, h, wall, roof, rng):
    box(f"house_{x}", (w, 4, h), (x, y, h / 2), wall)
    side = w / 1.414
    r = box(f"roof_{x}", (side, 4.3, side), (x, y, h), roof)
    r.rotation_euler = (0, math.radians(45), 0)
    box(f"door_{x}", (1.2, 0.1, 2.2), (x + rng.uniform(-0.8, 0.8), y - 2.02, 1.1), (0.4, 0.25, 0.12, 1), bevel=0)
    for dx in (-w / 4, w / 4):
        box(f"win_{x}_{dx}", (0.9, 0.1, 0.9), (x + dx, y - 2.02, h * 0.68), (0.85, 0.93, 1.0, 1), bevel=0)


def _tree(x, y, s):
    box(f"trunk_{x}_{y}", (0.6 * s, 0.6 * s, 2.5 * s), (x, y, 1.25 * s), (0.4, 0.26, 0.13, 1))
    box(f"leaves_{x}_{y}", (2.6 * s, 2.6 * s, 2.4 * s), (x, y, 3.3 * s), (0.22, 0.62, 0.25, 1))


def _clock_tower(x, y):
    box("tower", (3.2, 3.2, 14), (x, y, 7), (0.70, 0.55, 0.42, 1))
    top = box("tower_top", (3.0, 3.0, 3.0), (x, y, 15.2), (0.45, 0.2, 0.18, 1))
    top.rotation_euler = (0, 0, math.radians(45))
    bpy.ops.mesh.primitive_cylinder_add(radius=1.1, depth=0.2, location=(x, y - 1.65, 11.5),
                                        rotation=(math.radians(90), 0, 0))
    face = bpy.context.active_object
    face.data.materials.append(material((0.97, 0.95, 0.88, 1)))
    for ang, ln in ((0, 0.8), (110, 0.55)):
        hnd = box(f"hand{ang}", (0.08, 0.05, ln), (x, y - 1.78, 11.5 + ln / 2), (0.05, 0.05, 0.05, 1), bevel=0)
        hnd.rotation_euler = (0, math.radians(ang), 0)


def build(name="town", time="day", seed=7):
    rng = random.Random(seed)
    night = time == "night"
    if night:
        _world((0.03, 0.05, 0.14, 1), 0.6)
        _sun(0.6, (0.6, 0.7, 1.0))
    elif time == "sunset":
        _world((0.95, 0.55, 0.40, 1), 0.9)
        _sun(3.0, (1.0, 0.7, 0.45), (math.radians(70), 0, math.radians(-50)))
    else:
        _world((0.40, 0.68, 1.0, 1), 0.8)
        _sun(3.2)

    box("ground", (200, 200, 1), (0, 40, -0.5), (0.25, 0.60, 0.22, 1), bevel=0)
    box("road", (200, 6, 0.05), (0, 0.5, 0.02), (0.55, 0.55, 0.58, 1), bevel=0)
    box("sidewalk", (200, 2.5, 0.2), (0, 5.2, 0.1), (0.78, 0.76, 0.72, 1), bevel=0)

    walls = [(0.95, 0.75, 0.45, 1), (0.50, 0.70, 0.95, 1), (0.95, 0.55, 0.55, 1), (0.65, 0.90, 0.55, 1)]
    roofs = [(0.75, 0.25, 0.2, 1), (0.3, 0.35, 0.55, 1), (0.4, 0.3, 0.25, 1)]
    if name == "town":
        _clock_tower(0, 16)
        for x in (-15, -8, 8, 15):
            _house(x, 10, rng.uniform(5, 6.5), rng.uniform(5, 7), rng.choice(walls), rng.choice(roofs), rng)
        for x, y in ((-22, 12), (21, 13), (-4, 22), (5, 23)):
            _tree(x, y, rng.uniform(0.9, 1.3))
    elif name == "park":
        for i in range(10):
            _tree(rng.uniform(-22, 22), rng.uniform(8, 30), rng.uniform(0.9, 1.5))
        bench = box("bench", (4, 1.2, 0.3), (6, 5.5, 1.0), (0.5, 0.32, 0.18, 1))
        bench.parent = None
    if night:
        for x in (-6, 6):
            box(f"pole{x}", (0.25, 0.25, 6), (x, 4.5, 3), (0.15, 0.15, 0.15, 1))
            lamp = bpy.data.lights.new(f"lamp{x}", "POINT")
            lamp.energy = 800
            lamp.color = (1.0, 0.8, 0.5)
            lo = bpy.data.objects.new(f"lamp{x}", lamp)
            bpy.context.collection.objects.link(lo)
            lo.location = (x, 4.0, 6.2)
