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


def build_town(name="town", time="day", seed=7):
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


# ---------------------------------------------------------------- props
def _cylinder(name, r, depth, loc, rot, rgba, parent):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=(0, 0, 0), vertices=24)
    o = bpy.context.active_object
    o.name = name
    o.location = loc
    o.rotation_euler = rot
    o.data.materials.append(material(rgba))
    o.parent = parent
    return o


def _root(name):
    o = bpy.data.objects.new(f"prop_{name}", None)
    bpy.context.collection.objects.link(o)
    return o


def build_prop(name):
    """Create a prop at the origin; returns its root empty. Props face along +X."""
    root = _root(name)
    if name == "bike":
        red, black, grey = (0.8, 0.12, 0.1, 1), (0.05, 0.05, 0.05, 1), (0.6, 0.6, 0.62, 1)
        for x in (-1.1, 1.1):
            _cylinder(f"wheel{x}", 0.8, 0.18, (x, 0, 0.8), (math.radians(90), 0, 0), black, root)
            _cylinder(f"hub{x}", 0.25, 0.22, (x, 0, 0.8), (math.radians(90), 0, 0), grey, root)
        for (sx, sz, x, z, ry) in ((2.0, 0.16, 0, 1.45, 0), (1.5, 0.16, -0.55, 1.1, 40), (1.5, 0.16, 0.6, 1.1, -45)):
            b = box(f"frame{x}", (sx, 0.14, sz), (x, 0, z), red)
            b.rotation_euler = (0, math.radians(ry), 0)
            b.parent = root
        box("seat", (0.6, 0.3, 0.14), (-0.75, 0, 1.95), black).parent = root
        box("post", (0.12, 0.12, 0.5), (-0.75, 0, 1.7), grey).parent = root
        box("stem", (0.12, 0.12, 0.8), (0.95, 0, 1.75), grey).parent = root
        box("bars", (0.14, 1.0, 0.12), (0.95, 0, 2.15), black).parent = root
    elif name == "rack":
        grey = (0.55, 0.57, 0.6, 1)
        box("rack_base", (3.6, 0.3, 0.15), (0, 0, 0.08), grey).parent = root
        for x in (-1.2, 0, 1.2):
            for dy in (-0.35, 0.35):
                box(f"hoop{x}{dy}", (0.1, 0.1, 1.2), (x, dy, 0.7), grey, bevel=0).parent = root
            box(f"hooptop{x}", (0.1, 0.8, 0.1), (x, 0, 1.3), grey, bevel=0).parent = root
    elif name == "lock":
        y = (0.95, 0.8, 0.1, 1)
        box("lock_body", (0.35, 0.2, 0.45), (0, 0, 0.23), y).parent = root
        a = box("lock_shackle", (0.5, 0.06, 0.06), (0.35, 0, 0.05), (0.6, 0.6, 0.62, 1), bevel=0)
        a.rotation_euler = (0, 0, math.radians(30))
        a.parent = root
    elif name == "laptop":
        box("lap_base", (1.4, 1.0, 0.08), (0, 0, 0.04), (0.6, 0.62, 0.66, 1), bevel=0.02).parent = root
        scr = box("lap_screen", (1.4, 0.06, 0.95), (0, 0.5, 0.5), (0.6, 0.62, 0.66, 1), bevel=0.02)
        scr.rotation_euler = (math.radians(-15), 0, 0)
        scr.parent = root
        glow = box("lap_glow", (1.25, 0.02, 0.8), (0, 0.46, 0.5), (0.7, 0.85, 1, 1), bevel=0)
        glow.rotation_euler = (math.radians(-15), 0, 0)
        glow.data.materials[0] = _emissive((0.7, 0.85, 1.0, 1), 3)
        glow.parent = root
    elif name == "desk":
        box("pdesk", (3.0, 1.8, 0.2), (0, 0, 2.6), (0.75, 0.6, 0.4, 1)).parent = root
        for dx in (-1.3, 1.3):
            box(f"pdeskleg{dx}", (0.2, 1.6, 2.5), (dx, 0, 1.25), (0.3, 0.3, 0.32, 1), bevel=0).parent = root
    elif name == "chair":
        box("pchair", (1.6, 1.4, 0.2), (0, 0, 1.6), (0.25, 0.35, 0.6, 1)).parent = root
        box("pchairback", (1.6, 0.2, 1.6), (0, 0.7, 2.5), (0.25, 0.35, 0.6, 1)).parent = root
    elif name == "money":
        box("bills", (0.5, 0.25, 0.08), (0, 0, 0), (0.35, 0.7, 0.3, 1), bevel=0).parent = root
    return root


# ---------------------------------------------------------------- interiors
ROOM_HALF_WIDTH = {"hallway": 4.2, "classroom": 12.0, "bedroom": 7.0}  # keep cameras inside rooms
SET_OFFSET = {"town": 0, "park": 0, "hallway": 300, "classroom": 600, "bedroom": 900}


def _emissive(rgba, strength):
    m = bpy.data.materials.new("emit")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Emission Color"].default_value = rgba
    b.inputs["Emission Strength"].default_value = strength
    if hasattr(m.cycles, "emission_sampling"):
        m.cycles.emission_sampling = "NONE"  # glow only, real light comes from the area lights
    return m


def _area(name, loc, size, energy, color=(1, 0.97, 0.92)):
    d = bpy.data.lights.new(name, "AREA")
    d.size = size
    d.energy = energy
    d.color = color
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return o


def _point(name, loc, energy, color):
    d = bpy.data.lights.new(name, "POINT")
    d.energy = energy
    d.color = color
    d.shadow_soft_size = 0.6
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return o


def _room(ox, w, back, h, wall, floor, front=-24):
    depth = back - front
    cy = (back + front) / 2
    box("floor", (w, depth, 0.4), (ox, cy, -0.2), floor, bevel=0)
    box("ceiling", (w, depth, 0.4), (ox, cy, h + 0.2), (0.92, 0.92, 0.9, 1), bevel=0)
    box("wall_back", (w, 0.4, h), (ox, back + 0.2, h / 2), wall, bevel=0)
    box("wall_front", (w, 0.4, h), (ox, front - 0.2, h / 2), wall, bevel=0)
    for sx in (-1, 1):
        box(f"wall_side{sx}", (0.4, depth, h), (ox + sx * (w / 2 + 0.2), cy, h / 2), wall, bevel=0)


def _desk(x, y, rgba=(0.75, 0.6, 0.4, 1), chair=True):
    box(f"desk{x}_{y}", (3.0, 1.8, 0.2), (x, y, 2.6), rgba)
    for dx in (-1.3, 1.3):
        box(f"deskleg{x}_{y}_{dx}", (0.2, 1.6, 2.5), (x + dx, y, 1.25), (0.3, 0.3, 0.32, 1), bevel=0)
    if chair:
        box(f"chair{x}_{y}", (1.6, 1.4, 0.2), (x, y + 1.6, 1.6), (0.25, 0.35, 0.6, 1))
        box(f"chairback{x}_{y}", (1.6, 0.2, 1.6), (x, y + 2.3, 2.5), (0.25, 0.35, 0.6, 1))


def build_hallway(ox):
    _room(ox, 12, 34, 10, (0.88, 0.86, 0.80, 1), (0.55, 0.52, 0.48, 1))
    colours = [(0.20, 0.35, 0.65, 1), (0.65, 0.20, 0.20, 1)]
    for sx in (-1, 1):
        for i, y in enumerate(range(-6, 34, 2)):
            c = colours[(i // 6) % 2]
            box(f"locker{sx}_{y}", (1.0, 1.9, 6.0), (ox + sx * 5.45, y, 3.0), c, bevel=0.03)
            box(f"vent{sx}_{y}", (0.05, 1.0, 0.3), (ox + sx * 4.93, y, 5.3), (0.1, 0.1, 0.12, 1), bevel=0)
            box(f"handle{sx}_{y}", (0.08, 0.15, 0.5), (ox + sx * 4.92, y + 0.6, 3.2), (0.8, 0.8, 0.8, 1), bevel=0)
    for y in (2, 12, 22):
        box(f"poster{y}", (0.05, 2.0, 1.4), (ox - 5.93, y + 1, 7.6), (0.95, 0.75, 0.2, 1), bevel=0)
    for y in range(-14, 34, 7):
        lamp = box(f"lamp{y}", (3.0, 0.8, 0.1), (ox, y, 9.95), (1, 1, 1, 1), bevel=0)
        lamp.data.materials[0] = _emissive((1, 0.97, 0.9, 1), 6)
    # few big lights render much faster on CPU than one light per ceiling lamp
    for y in (-10, 4, 20):
        _area(f"hall_light{y}", (ox, y, 9.6), 6.0, 1050)


def build_classroom(ox):
    _room(ox, 26, 12, 11, (0.85, 0.88, 0.80, 1), (0.62, 0.45, 0.30, 1))
    board = box("board", (14, 0.2, 4.5), (ox, 11.85, 5.5), (0.15, 0.35, 0.25, 1), bevel=0)
    board.data.materials[0] = material((0.12, 0.30, 0.22, 1), 0.9)
    box("board_frame", (14.6, 0.15, 5.1), (ox, 11.95, 5.5), (0.45, 0.32, 0.2, 1), bevel=0)
    for y in (-8, -1, 6):
        win = box(f"window{y}", (0.1, 4.5, 4.0), (ox - 12.9, y, 6.0), (0.7, 0.85, 1.0, 1), bevel=0)
        win.data.materials[0] = _emissive((0.75, 0.88, 1.0, 1), 4)
        _area(f"window_light{y}", (ox - 11.5, y, 6.0), 4.0, 900, (0.85, 0.92, 1.0)).rotation_euler = (0, math.radians(-90), 0)
    for x in (-8, 8):
        for y in (-4, 3):
            _desk(ox + x, y)
    _area("class_light1", (ox - 4, 0, 10.6), 6.0, 900)
    _area("class_light2", (ox + 6, 4, 10.6), 6.0, 700)


def build_bedroom(ox):
    _room(ox, 16, 9, 9, (0.32, 0.35, 0.52, 1), (0.42, 0.30, 0.24, 1))
    box("bed", (6.0, 3.6, 1.4), (ox + 4, 6.5, 0.7), (0.4, 0.3, 0.25, 1))
    box("blanket", (4.4, 3.7, 0.4), (ox + 4.8, 6.5, 1.55), (0.25, 0.35, 0.7, 1))
    box("pillow", (1.4, 2.4, 0.5), (ox + 1.7, 6.5, 1.65), (0.9, 0.9, 0.92, 1))
    box("nightstand", (1.6, 1.6, 1.8), (ox - 0.5, 7.8, 0.9), (0.5, 0.35, 0.25, 1))
    lamp = box("lamp_shade", (0.8, 0.8, 0.8), (ox - 0.5, 7.8, 2.4), (1, 0.8, 0.5, 1))
    lamp.data.materials[0] = _emissive((1.0, 0.75, 0.45, 1), 8)
    _point("bed_lamp", (ox - 0.5, 7.4, 2.6), 320, (1.0, 0.7, 0.4))
    win = box("window", (4.0, 0.1, 3.0), (ox - 4.5, 8.95, 5.5), (0.3, 0.45, 0.9, 1), bevel=0)
    win.data.materials[0] = _emissive((0.35, 0.5, 1.0, 1), 2.5)
    _area("moon", (ox - 4.5, 7.5, 5.5), 3.5, 450, (0.55, 0.65, 1.0)).rotation_euler = (math.radians(-90), 0, 0)
    box("poster_a", (2.0, 0.05, 2.8), (ox + 2.5, 8.95, 5.8), (0.85, 0.25, 0.3, 1), bevel=0)
    box("desk_b", (3.5, 1.8, 0.2), (ox - 5.5, 3, 2.6), (0.6, 0.45, 0.3, 1))
    _area("fill", (ox, -6, 7), 6.0, 550, (0.6, 0.65, 1.0))
    _area("face_fill", (ox + 3, -2, 5), 4.0, 600, (1.0, 0.95, 0.9))  # keeps faces readable in close-ups


def build(sets_used, time="day"):
    """Build every set the episode uses, each at its own x offset."""
    for name in sets_used:
        ox = SET_OFFSET[name]
        if name in ("town", "park"):
            build_town(name, time)
        else:
            {"hallway": build_hallway, "classroom": build_classroom, "bedroom": build_bedroom}[name](ox)
    if not any(n in ("town", "park") for n in sets_used):
        _world((0.02, 0.02, 0.03, 1), 0.2)
