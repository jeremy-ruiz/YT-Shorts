"""Brickhollow sets (backgrounds). Characters stand around y=0 facing -Y (towards camera)."""
import math
import random

import bpy

import bmesh
from mathutils import Matrix

from characters import _new_mesh_object, box, material


GRASS = [(0.25, 0.60, 0.22, 1), (0.30, 0.55, 0.20, 1), (0.22, 0.50, 0.28, 1)]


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


def build_town(name="town", time="day", seed=7, ox=0):
    """Outdoor street (town) or park. Light and sky come from the shot's look (see LOOKS)."""
    rng = random.Random(seed)
    night = time == "night"
    box(f"ground_{name}", (130, 200, 1), (ox, 40, -0.5), rng.choice(GRASS), bevel=0)
    box(f"road_{name}", (130, 6, 0.05), (ox, 0.5, 0.02), (0.55, 0.55, 0.58, 1), bevel=0)
    box(f"sidewalk_{name}", (130, 2.5, 0.2), (ox, 5.2, 0.1), (0.78, 0.76, 0.72, 1), bevel=0)

    walls = [(0.95, 0.75, 0.45, 1), (0.50, 0.70, 0.95, 1), (0.95, 0.55, 0.55, 1), (0.65, 0.90, 0.55, 1),
             (0.90, 0.88, 0.80, 1), (0.60, 0.50, 0.75, 1)]
    roofs = [(0.75, 0.25, 0.2, 1), (0.3, 0.35, 0.55, 1), (0.4, 0.3, 0.25, 1), (0.2, 0.2, 0.22, 1)]
    if name == "town":
        _clock_tower(ox, 16)
        for x in (-15, -8, 8, 15):
            _house(ox + x, 10, rng.uniform(5, 6.5), rng.uniform(5, 7), rng.choice(walls), rng.choice(roofs), rng)
        for x, y in ((-22, 12), (21, 13), (-4, 22), (5, 23)):
            _tree(ox + x, y, rng.uniform(0.9, 1.3))
    elif name == "park":
        for i in range(12):
            _tree(ox + rng.choice((-1, 1)) * rng.uniform(5, 22), rng.uniform(8, 30), rng.uniform(0.9, 1.5))
        box("bench", (4, 1.2, 0.3), (ox + 6, 5.5, 1.0), (0.5, 0.32, 0.18, 1))
        box("fountain", (5, 5, 1.2), (ox - 7, 12, 0.6), (0.7, 0.7, 0.72, 1))
        water = box("fountain_water", (4.4, 4.4, 0.1), (ox - 7, 12, 1.15), (0.3, 0.55, 0.9, 1), bevel=0)
        water.data.materials[0] = material((0.25, 0.5, 0.9, 1), 0.05)
    if night:
        for x in (-6, 6):
            _street_lamp(ox + x, 4.5)


def _street_lamp(x, y, color=(1.0, 0.8, 0.5)):
    box(f"pole{x}_{y}", (0.25, 0.25, 6), (x, y, 3), (0.15, 0.15, 0.15, 1))
    head = box(f"lamphead{x}_{y}", (0.9, 0.9, 0.3), (x, y - 0.3, 6.1), (1, 1, 1, 1), bevel=0)
    head.data.materials[0] = _emissive(color + (1,), 6)
    _point(f"lamp{x}_{y}", (x, y - 0.5, 5.8), 700, color)


# ---------------------------------------------------------------- props
def _cylinder(name, r, depth, loc, rot, rgba, parent):
    o = _new_mesh_object(name, lambda bm: bmesh.ops.create_cone(
        bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=depth))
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
# keep cameras inside rooms (half the usable room width)
ROOM_HALF_WIDTH = {"hallway": 4.2, "classroom": 12.0, "bedroom": 7.0, "cafeteria": 11.5, "gym": 13.0,
                   "basement": 5.5, "train": 3.6}
# indoor sets: ceiling height and front wall (y); cameras stay inside
ROOM_CEIL = {"hallway": 10, "classroom": 11, "bedroom": 9, "cafeteria": 11, "gym": 14, "basement": 8, "train": 7.5}
ROOM_FRONT = -24
# Every set lives at its own x offset, so one episode can cut between many of them.
SET_OFFSET = {"town": 0, "park": 150, "hallway": 300, "classroom": 600, "bedroom": 900, "rooftop": 1200,
              "cafeteria": 1500, "gym": 1800, "forest": 2100, "neon_street": 2400, "beach": 2700,
              "basement": 3000, "snow_town": 3300, "train": 3600}
OUTDOOR = {"town", "park", "rooftop", "forest", "neon_street", "beach", "snow_town"}
# outdoor sets with a fixed mood; town and park use the episode's "time" (a shot may override with "time")
SET_TIME = {"rooftop": "night", "neon_street": "night", "forest": "night", "beach": "sunset", "snow_town": "night"}


_emit_cache = {}


def _emissive(rgba, strength):
    k = (tuple(round(c, 3) for c in rgba), round(strength, 2))
    if k in _emit_cache:
        return _emit_cache[k]
    m = bpy.data.materials.new("emit")
    _emit_cache[k] = m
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


WALLS = [(0.88, 0.86, 0.80, 1), (0.85, 0.88, 0.80, 1), (0.80, 0.85, 0.90, 1), (0.90, 0.82, 0.75, 1)]
LOCKERS = [[(0.20, 0.35, 0.65, 1), (0.65, 0.20, 0.20, 1)], [(0.15, 0.50, 0.35, 1), (0.85, 0.65, 0.15, 1)],
           [(0.35, 0.25, 0.55, 1), (0.25, 0.25, 0.28, 1)]]


def _desk(x, y, rgba=(0.75, 0.6, 0.4, 1), chair=True):
    box(f"desk{x}_{y}", (3.0, 1.8, 0.2), (x, y, 2.6), rgba)
    for dx in (-1.3, 1.3):
        box(f"deskleg{x}_{y}_{dx}", (0.2, 1.6, 2.5), (x + dx, y, 1.25), (0.3, 0.3, 0.32, 1), bevel=0)
    if chair:
        box(f"chair{x}_{y}", (1.6, 1.4, 0.2), (x, y + 1.6, 1.6), (0.25, 0.35, 0.6, 1))
        box(f"chairback{x}_{y}", (1.6, 0.2, 1.6), (x, y + 2.3, 2.5), (0.25, 0.35, 0.6, 1))


def build_hallway(ox, rng=None):
    rng = rng or random.Random(0)
    _room(ox, 12, 34, 10, rng.choice(WALLS), (0.55, 0.52, 0.48, 1))
    colours = rng.choice(LOCKERS)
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


def build_classroom(ox, rng=None):
    rng = rng or random.Random(0)
    _room(ox, 26, 12, 11, rng.choice(WALLS), (0.62, 0.45, 0.30, 1))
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


def build_bedroom(ox, rng=None):
    rng = rng or random.Random(0)
    _room(ox, 16, 9, 9, rng.choice([(0.32, 0.35, 0.52, 1), (0.45, 0.30, 0.40, 1), (0.25, 0.40, 0.38, 1),
                                    (0.20, 0.20, 0.25, 1)]), (0.42, 0.30, 0.24, 1))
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




# ---------------------------------------------------------------- set library (v2)
# Every builder takes (ox, rng): the rng is seeded per episode, so a set reused in another episode gets other
# colours and a slightly different layout.

def _sphere(name, r, loc, rgba, emit=0.0, segs=12):
    o = _new_mesh_object(name, lambda bm: bmesh.ops.create_uvsphere(
        bm, u_segments=segs, v_segments=max(4, segs // 2), radius=r))
    o.location = loc
    o.data.materials.append(_emissive(rgba, emit) if emit else material(rgba))
    return o


def _glow_box(name, size, loc, rgba, strength=5):
    o = box(name, size, loc, rgba, bevel=0)
    o.data.materials[0] = _emissive(rgba, strength)
    return o


NEON = [(1.0, 0.15, 0.6, 1), (0.1, 0.85, 1.0, 1), (0.65, 0.25, 1.0, 1), (1.0, 0.55, 0.1, 1), (0.3, 1.0, 0.4, 1)]


def _skyline(ox, rng, y0=45, base=-80, count=26, spread=70):
    """Dark city blocks with lit window strips, seen from a roof or a street at night."""
    for i in range(count):
        x = ox + rng.uniform(-spread, spread)
        y = y0 + rng.uniform(0, 60)
        w, d, top = rng.uniform(6, 14), rng.uniform(6, 12), rng.uniform(4, 40)
        h = top - base
        box(f"bld{i}", (w, d, h), (x, y, base + h / 2), rng.choice([(0.08, 0.09, 0.13, 1), (0.12, 0.11, 0.16, 1),
                                                                    (0.06, 0.07, 0.10, 1)]), bevel=0)
        warm = rng.choice([(1.0, 0.8, 0.45, 1), (0.75, 0.85, 1.0, 1)])
        for k in range(rng.randint(3, 7)):
            z = top - 2 - k * rng.uniform(2.5, 4.0)
            if z < base + 3:
                break
            _glow_box(f"bldwin{i}_{k}", (w * rng.uniform(0.5, 0.9), 0.1, 0.5), (x, y - d / 2 - 0.06, z), warm,
                      rng.uniform(1.5, 3.5))
        if rng.random() < 0.25:
            _glow_box(f"bldsign{i}", (w * 0.7, 0.15, 1.2), (x, y - d / 2 - 0.1, top - 1.2), rng.choice(NEON), 6)


def _moon(ox, loc=(-25, 140, 55), r=5):
    _sphere("moon_disc", r, (ox + loc[0], loc[1], loc[2]), (0.95, 0.95, 1.0, 1), emit=4, segs=24)


def _stars(ox, rng, n=120):
    for i in range(n):
        _sphere(f"star{i}", rng.uniform(0.15, 0.35),
                (ox + rng.uniform(-160, 160), rng.uniform(150, 200), rng.uniform(25, 120)),
                (1, 1, 1, 1), emit=rng.uniform(3, 8), segs=4)


def build_rooftop(ox, rng):
    concrete = rng.choice([(0.42, 0.42, 0.45, 1), (0.38, 0.35, 0.33, 1), (0.30, 0.32, 0.36, 1)])
    box("roof_slab", (44, 34, 1), (ox, 0, -0.5), concrete, bevel=0)
    box("parapet_back", (44, 0.8, 1.6), (ox, 16.5, 0.8), (0.5, 0.5, 0.52, 1), bevel=0)
    for sx in (-1, 1):
        box(f"parapet_side{sx}", (0.8, 34, 1.6), (ox + sx * 21.6, 0, 0.8), (0.5, 0.5, 0.52, 1), bevel=0)
    # roof clutter
    for i, (x, y) in enumerate(((-11, 9), (12, 7), (-15, -2))):
        box(f"ac{i}", (3.2, 2.4, 2.2), (ox + x + rng.uniform(-1, 1), y, 1.1), (0.7, 0.72, 0.75, 1))
        box(f"acfan{i}", (1.6, 0.1, 1.6), (ox + x, y - 1.25, 1.2), (0.2, 0.2, 0.22, 1), bevel=0)
    _cylinder("tank", 2.4, 4.5, (ox + 14, 13, 5.5), (0, 0, 0), (0.45, 0.3, 0.2, 1), None)
    for dx in (-1.6, 1.6):
        box(f"tankleg{dx}", (0.3, 0.3, 3.5), (ox + 14 + dx, 13, 1.75), (0.2, 0.2, 0.2, 1), bevel=0)
    box("antenna", (0.2, 0.2, 9), (ox - 6, 14, 4.5), (0.3, 0.3, 0.3, 1), bevel=0)
    _sphere("antenna_light", 0.35, (ox - 6, 14, 9.1), (1, 0.1, 0.1, 1), emit=12)
    box("door_hut", (5, 4, 5), (ox + 4, 13.5, 2.5), (0.55, 0.52, 0.5, 1))
    _glow_box("door_light", (0.8, 0.3, 0.4), (ox + 4, 11.4, 4.3), (1.0, 0.85, 0.6, 1), 8)
    # string lights over the roof
    cols = rng.sample(NEON, 3)
    for i in range(22):
        x = -18 + i * 1.7
        z = 7.0 - 1.2 * math.sin(math.pi * i / 21)
        _sphere(f"bulb{i}", 0.18, (ox + x, 10, z), cols[i % 3], emit=10, segs=6)
    _point("string_glow1", (ox - 8, 9, 6), 900, (1.0, 0.75, 0.5))
    _point("string_glow2", (ox + 8, 9, 6), 900, (1.0, 0.75, 0.5))
    _area("roof_key", (ox + 6, -10, 9), 8, 1500, (0.65, 0.75, 1.0)).rotation_euler = (math.radians(55), 0, 0)
    _skyline(ox, rng)
    _moon(ox)
    _stars(ox, rng)


def build_neon_street(ox, rng):
    wet = material((0.04, 0.04, 0.06, 1), 0.12)  # wet asphalt reflects the neon
    road = box("n_road", (130, 14, 0.1), (ox, -3, 0.0), (0.05, 0.05, 0.06, 1), bevel=0)
    road.data.materials[0] = wet
    box("n_walk", (130, 6, 0.3), (ox, 7, 0.15), (0.25, 0.25, 0.28, 1), bevel=0)
    box("n_ground", (130, 200, 1), (ox, 40, -0.55), (0.08, 0.08, 0.1, 1), bevel=0)
    x = -40
    i = 0
    while x < 40:
        w = rng.uniform(7, 11)
        h = rng.uniform(12, 26)
        box(f"shop{i}", (w - 0.3, 6, h), (ox + x + w / 2, 13, h / 2), rng.choice(
            [(0.18, 0.16, 0.22, 1), (0.25, 0.18, 0.20, 1), (0.14, 0.18, 0.22, 1)]), bevel=0)
        c = rng.choice(NEON)
        _glow_box(f"shopwin{i}", (w * 0.7, 0.1, 3.5), (ox + x + w / 2, 9.95, 2.4), (1.0, 0.85, 0.6, 1), 1.1)
        _glow_box(f"shopsign{i}", (w * 0.6, 0.2, 1.0), (ox + x + w / 2, 9.85, 5.3), c, 7)
        for k in range(rng.randint(2, 4)):
            if rng.random() < 0.6:
                _glow_box(f"upwin{i}_{k}", (1.2, 0.1, 1.4), (ox + x + rng.uniform(1.5, w - 1.5), 9.95,
                                                             8 + k * 3.2), (1.0, 0.8, 0.5, 1), 2)
        if rng.random() < 0.5:  # vertical blade sign
            _glow_box(f"blade{i}", (0.3, 1.6, 5), (ox + x + 0.8, 9.0, 9), rng.choice(NEON), 8)
        i += 1
        x += w
    for k, xx in enumerate((-14, 0, 14)):
        _point(f"neon_fill{k}", (ox + xx, 7, 6), 1100, rng.choice(NEON)[:3])
    _street_lamp(ox - 7, 4.5, (0.8, 0.9, 1.0))
    _street_lamp(ox + 9, 4.5, (1.0, 0.7, 0.4))
    # parked car
    car = rng.choice([(0.7, 0.1, 0.15, 1), (0.1, 0.3, 0.7, 1), (0.9, 0.9, 0.9, 1)])
    box("car_body", (6, 2.6, 1.4), (ox - 13, 2.2, 1.1), car)
    box("car_top", (3.4, 2.4, 1.2), (ox - 13.3, 2.2, 2.3), car)
    _glow_box("car_glass", (3.0, 2.5, 0.9), (ox - 13.3, 2.2, 2.35), (0.3, 0.4, 0.55, 1), 0.6)
    for dx in (-2, 2):
        for dy in (1.1, 3.3):
            _cylinder(f"tire{dx}{dy}", 0.6, 0.4, (ox - 13 + dx, dy, 0.6), (math.radians(90), 0, 0),
                      (0.05, 0.05, 0.05, 1), None)
    _glow_box("taillight", (0.2, 2.2, 0.3), (ox - 16.05, 2.2, 1.3), (1, 0.05, 0.05, 1), 6)
    # vending machines glow
    _glow_box("vend1", (2.2, 1.6, 4.4), (ox + 18, 9.0, 2.5), (0.3, 0.7, 1.0, 1), 2.5)
    _glow_box("vend2", (2.2, 1.6, 4.4), (ox + 20.5, 9.0, 2.5), (1.0, 0.3, 0.4, 1), 2.5)
    _skyline(ox, rng, y0=55, base=-5, count=18)
    _moon(ox, (30, 150, 60), 4)


def build_cafeteria(ox, rng):
    wall = rng.choice([(0.92, 0.88, 0.70, 1), (0.75, 0.88, 0.85, 1), (0.95, 0.80, 0.75, 1)])
    _room(ox, 26, 14, 11, wall, (0.75, 0.75, 0.72, 1))
    # checker floor stripes
    for i in range(-6, 7):
        box(f"tile{i}", (1.8, 38, 0.02), (ox + i * 3.6, -5, 0.01), (0.55, 0.55, 0.55, 1), bevel=0)
    table = rng.choice([(0.85, 0.85, 0.88, 1), (0.9, 0.55, 0.25, 1), (0.3, 0.55, 0.85, 1)])
    for x in (-7.5, 7.5):
        for y in (-3, 4):
            box(f"ctable{x}{y}", (8, 2.6, 0.25), (ox + x, y, 2.4), table)
            for dy in (-2.0, 2.0):
                box(f"cbench{x}{y}{dy}", (8, 0.9, 0.2), (ox + x, y + dy, 1.5), (0.35, 0.35, 0.4, 1))
            for k in range(3):
                box(f"tray{x}{y}{k}", (1.2, 0.9, 0.1), (ox + x - 2.5 + k * 2.5, y + rng.uniform(-0.6, 0.6), 2.6),
                    rng.choice(NEON[:4])[:3] + (1,), bevel=0)
            for dx in (-3.5, 3.5):
                box(f"ctleg{x}{y}{dx}", (0.3, 0.3, 2.3), (ox + x + dx, y, 1.15), (0.3, 0.3, 0.32, 1), bevel=0)
    # serving counter + glowing menu
    box("counter", (16, 2.2, 3.0), (ox, 11.5, 1.5), (0.7, 0.72, 0.75, 1))
    box("counter_glass", (15, 1.0, 1.2), (ox, 11.2, 3.6), (0.8, 0.9, 1.0, 1), bevel=0)
    _glow_box("menu", (10, 0.2, 2.6), (ox, 13.8, 7.5), (0.2, 0.25, 0.3, 1), 1.5)
    for k in range(4):
        _glow_box(f"menu_line{k}", (rng.uniform(3, 7), 0.25, 0.25), (ox - 1 + rng.uniform(-1, 1), 13.65, 8.4 - k * 0.6),
                  (1.0, 0.9, 0.5, 1), 5)
    _glow_box("vending", (2.4, 1.8, 5.0), (ox + 11, 12.5, 2.5), (1.0, 0.25, 0.3, 1), 2.5)
    _glow_box("vending2", (2.4, 1.8, 5.0), (ox - 11, 12.5, 2.5), (0.2, 0.6, 1.0, 1), 2.5)
    for y in (-8, 0, 7):
        _glow_box(f"cwin{y}", (0.1, 5, 5), (ox - 12.9, y, 6), (0.75, 0.88, 1.0, 1), 4)
    _area("caf_window", (ox - 11, 0, 6), 6, 350, (0.85, 0.92, 1.0)).rotation_euler = (0, math.radians(-90), 0)
    _area("caf_light1", (ox - 5, 0, 10.6), 7, 500)
    _area("caf_light2", (ox + 6, 3, 10.6), 7, 500)


def build_gym(ox, rng):
    _room(ox, 30, 16, 14, rng.choice([(0.75, 0.75, 0.78, 1), (0.85, 0.80, 0.70, 1)]), (0.78, 0.55, 0.30, 1))
    floor = box("gym_floor", (30, 40, 0.05), (ox, -4, 0.02), (0.80, 0.56, 0.30, 1), bevel=0)
    floor.data.materials[0] = material((0.80, 0.56, 0.30, 1), 0.3)
    team = rng.choice([(0.8, 0.1, 0.12, 1), (0.1, 0.3, 0.8, 1), (0.1, 0.55, 0.3, 1)])
    box("centre_line", (0.25, 40, 0.06), (ox, -4, 0.04), (1, 1, 1, 1), bevel=0)
    box("key_paint", (8, 6, 0.055), (ox, 10, 0.035), team, bevel=0)
    # bleachers along the back wall
    for k in range(4):
        box(f"bleach{k}", (24, 1.6, 0.9 + k * 1.0), (ox - 2, 13.5 - k * 0.1 + k * 0.0, (0.9 + k * 1.0) / 2),
            (0.6, 0.62, 0.66, 1))
    # hoop on a side so it is visible behind actors
    box("backboard", (4.5, 0.2, 3.0), (ox + 9, 14.6, 9.0), (0.95, 0.95, 0.95, 1), bevel=0)
    box("backboard_sq", (1.8, 0.22, 1.2), (ox + 9, 14.5, 8.6), team, bevel=0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.8, minor_radius=0.08, location=(ox + 9, 13.6, 7.8))
    rim = bpy.context.active_object
    rim.data.materials.append(material((1.0, 0.4, 0.05, 1)))
    for k in range(3):
        box(f"banner{k}", (2.4, 0.1, 4), (ox - 10 + k * 3.2, 15.8, 10.5), team if k % 2 == 0 else (1, 0.85, 0.2, 1),
            bevel=0)
    _glow_box("scoreboard", (6, 0.3, 2.6), (ox - 3, 15.7, 11.2), (0.05, 0.05, 0.05, 1), 0.5)
    for k in range(3):
        _glow_box(f"score{k}", (1.2, 0.35, 1.4), (ox - 4.8 + k * 1.8, 15.5, 11.2), (1.0, 0.3, 0.1, 1), 7)
    for x in (-9, 0, 9):
        for y in (-6, 6):
            _glow_box(f"gymlamp{x}{y}", (2.2, 2.2, 0.2), (ox + x, y, 13.9), (1, 1, 0.95, 1), 6)
    _area("gym_light1", (ox - 6, 0, 13.4), 9, 2000)
    _area("gym_light2", (ox + 7, 4, 13.4), 9, 1800)


def _pine(x, y, s, rgba):
    box(f"ptrunk{x:.1f}{y:.1f}", (0.6 * s, 0.6 * s, 2 * s), (x, y, s), (0.35, 0.22, 0.12, 1))
    for k, w in enumerate((3.4, 2.6, 1.7)):
        box(f"pleaf{x:.1f}{y:.1f}{k}", (w * s, w * s, 1.6 * s), (x, y, (2.3 + k * 1.4) * s), rgba)


def build_forest(ox, rng):
    box("f_ground", (130, 200, 1), (ox, 40, -0.5), (0.12, 0.25, 0.12, 1), bevel=0)
    greens = [(0.08, 0.30, 0.15, 1), (0.10, 0.35, 0.18, 1), (0.06, 0.25, 0.12, 1)]
    for i in range(45):
        x = rng.uniform(-35, 35)
        y = rng.uniform(9, 60)
        if abs(x) < 4 and y < 14:
            continue
        _pine(ox + x, y, rng.uniform(1.2, 2.2), rng.choice(greens))
    for i in range(8):  # a few in front-sides for depth
        _pine(ox + rng.choice((-1, 1)) * rng.uniform(11, 18), rng.uniform(-6, 6), rng.uniform(1.4, 2.0),
              rng.choice(greens))
    # campfire
    fx, fy = ox + 4, 3
    for k in range(4):
        lg = box(f"log{k}", (2.2, 0.4, 0.4), (fx, fy, 0.25), (0.35, 0.2, 0.1, 1))
        lg.rotation_euler = (0, 0, math.radians(45 * k))
    for k, (h, c) in enumerate(((1.6, (1.0, 0.35, 0.05, 1)), (1.1, (1.0, 0.7, 0.1, 1)), (0.6, (1.0, 0.95, 0.6, 1)))):
        fl = _glow_box(f"flame{k}", (0.9 - k * 0.2, 0.9 - k * 0.2, h), (fx, fy, 0.4 + h / 2), c, 12)
        fl.rotation_euler = (0, 0, math.radians(20 * k))
    _point("fire_light", (fx, fy, 2.0), 2500, (1.0, 0.5, 0.15)).data.shadow_soft_size = 1.0
    for k in range(5):  # stones
        ang = k * 2 * math.pi / 5
        box(f"stone{k}", (0.6, 0.6, 0.4), (fx + 1.4 * math.cos(ang), fy + 1.4 * math.sin(ang), 0.2), (0.4, 0.4, 0.42, 1))
    # tent
    tent = rng.choice([(0.9, 0.5, 0.1, 1), (0.2, 0.5, 0.8, 1), (0.8, 0.2, 0.2, 1)])
    for sx in (-1, 1):
        t = box(f"tent{sx}", (0.15, 4.5, 3.6), (ox - 6 + sx * 1.2, 7, 1.6), tent, bevel=0)
        t.rotation_euler = (0, math.radians(sx * 35), 0)
    box("log_seat", (3, 0.8, 0.8), (fx - 0.5, fy - 3, 0.4), (0.4, 0.25, 0.12, 1))
    for i in range(30):  # fireflies
        _sphere(f"firefly{i}", 0.07, (ox + rng.uniform(-14, 14), rng.uniform(2, 20), rng.uniform(1, 6)),
                (0.8, 1.0, 0.3, 1), emit=25, segs=4)
    _area("moon_key", (ox - 10, -8, 14), 10, 900, (0.55, 0.65, 1.0)).rotation_euler = (math.radians(45), 0,
                                                                                    math.radians(-30))
    _moon(ox, (18, 150, 50), 5)
    _stars(ox, rng)


def _palm(x, y, s, rng):
    lean = rng.uniform(-14, 14)
    for k in range(6):
        seg = box(f"palm{x:.0f}{y:.0f}{k}", (0.55 * s, 0.55 * s, 1.3 * s),
                  (x + math.sin(math.radians(lean)) * k * 1.25 * s, y, (0.65 + k * 1.25) * s), (0.55, 0.4, 0.25, 1))
        seg.rotation_euler = (0, math.radians(lean), 0)
    tx = x + math.sin(math.radians(lean)) * 6 * 1.25 * s
    tz = 7.6 * s
    for k in range(6):
        leaf = box(f"frond{x:.0f}{y:.0f}{k}", (3.6 * s, 0.9 * s, 0.15 * s), (tx, y, tz), (0.2, 0.6, 0.2, 1))
        leaf.rotation_euler = (math.radians(0), math.radians(25), math.radians(k * 60))
        leaf.location = (tx + math.cos(math.radians(k * 60)) * 1.6 * s, y + math.sin(math.radians(k * 60)) * 1.6 * s,
                         tz - 0.4 * s)


def build_beach(ox, rng):
    box("sand", (130, 40, 1), (ox, 0, -0.5), (0.95, 0.82, 0.55, 1), bevel=0)
    sea = box("sea", (130, 200, 0.5), (ox, 120, -0.6), (0.1, 0.4, 0.6, 1), bevel=0)
    sea.data.materials[0] = material((0.08, 0.35, 0.55, 1), 0.08)
    box("foam", (130, 1.2, 0.08), (ox, 20.3, -0.02), (0.95, 0.97, 1.0, 1), bevel=0)
    for x in (-16, -9, 13, 19):
        _palm(ox + x + rng.uniform(-1.5, 1.5), rng.uniform(6, 13), rng.uniform(0.9, 1.2), rng)
    # lifeguard tower
    for dx in (-1.2, 1.2):
        for dy in (-1.2, 1.2):
            box(f"lgleg{dx}{dy}", (0.3, 0.3, 4.5), (ox + 7 + dx, 12 + dy, 2.25), (0.9, 0.9, 0.9, 1), bevel=0)
    box("lg_hut", (3.4, 3.4, 2.6), (ox + 7, 12, 5.8), (0.9, 0.2, 0.15, 1))
    box("lg_roof", (4.0, 4.0, 0.3), (ox + 7, 12, 7.25), (0.95, 0.95, 0.95, 1))
    # umbrella + towel
    um = rng.choice(NEON[:4])
    box("um_pole", (0.15, 0.15, 4.2), (ox - 5, 4, 2.1), (0.9, 0.9, 0.9, 1), bevel=0)
    bpy.ops.mesh.primitive_cone_add(radius1=2.6, depth=1.0, vertices=10, location=(ox - 5, 4, 4.4))
    cone = bpy.context.active_object
    cone.data.materials.append(material(um))
    box("towel", (2.0, 3.6, 0.05), (ox - 3, 5, 0.03), rng.choice(NEON[:4]), bevel=0)
    _cylinder("ball", 0.5, 1.0, (ox + 3, 6, 0.5), (0, 0, 0), (1, 1, 1, 1), None)
    _sphere("sun_disc", 9, (ox + 10, 190, 8), (1.0, 0.6, 0.25, 1), emit=6, segs=24)


def build_basement(ox, rng):
    _room(ox, 14, 10, 8, (0.32, 0.32, 0.34, 1), (0.25, 0.25, 0.26, 1))
    for k, z in enumerate((6.8, 7.3)):
        _cylinder(f"pipe{k}", 0.25, 30, (ox, 9.3 - k * 0.6, z), (0, math.radians(90), 0), (0.45, 0.35, 0.3, 1), None)
    for x in (-5, 5):
        box(f"shelf{x}", (3.2, 1.4, 6), (ox + x, 9, 3), (0.35, 0.3, 0.25, 1))
        for k in range(3):
            box(f"crate{x}{k}", (rng.uniform(0.8, 1.4), 1.0, 0.9), (ox + x + rng.uniform(-0.8, 0.8), 8.8, 1.3 + k * 1.8),
                (0.6, 0.45, 0.25, 1))
    # wall of screens
    scr = rng.choice([(0.2, 0.9, 1.0, 1), (0.3, 1.0, 0.4, 1), (1.0, 0.3, 0.3, 1)])
    for i in range(3):
        for j in range(2):
            box(f"monframe{i}{j}", (1.9, 0.3, 1.3), (ox - 1.9 + i * 1.9, 9.7, 3.3 + j * 1.4), (0.05, 0.05, 0.05, 1),
                bevel=0)
            _glow_box(f"mon{i}{j}", (1.7, 0.1, 1.1), (ox - 1.9 + i * 1.9, 9.5, 3.3 + j * 1.4), scr, 3)
    box("console", (6, 1.6, 2.4), (ox, 8.0, 1.2), (0.15, 0.15, 0.17, 1))
    _point("screen_glow", (ox, 7.0, 4), 300, scr[:3])
    box("bulb_wire", (0.04, 0.04, 1.4), (ox - 2, 2, 7.3), (0.05, 0.05, 0.05, 1), bevel=0)
    _sphere("bulb", 0.3, (ox - 2, 2, 6.5), (1.0, 0.85, 0.5, 1), emit=15)
    _point("bulb_light", (ox - 2, 2, 6.2), 600, (1.0, 0.8, 0.5))
    _point("alarm_red", (ox + 5.5, 4, 6.5), 450, (1.0, 0.1, 0.1))
    _area("base_fill", (ox, -6, 5), 5, 300, (0.6, 0.7, 1.0))


def build_snow_town(ox, rng):
    snow = (0.92, 0.95, 1.0, 1)
    box("snow_ground", (130, 200, 1), (ox, 40, -0.5), snow, bevel=0)
    box("snow_path", (130, 5, 0.06), (ox, 0.5, 0.02), (0.75, 0.78, 0.85, 1), bevel=0)
    walls = [(0.75, 0.25, 0.2, 1), (0.35, 0.5, 0.7, 1), (0.9, 0.8, 0.6, 1), (0.3, 0.55, 0.35, 1)]
    for i, x in enumerate((-18, -9, 10, 19)):
        w, h = rng.uniform(5.5, 6.5), rng.uniform(5, 6.5)
        _house(ox + x, 11, w, h, rng.choice(walls), snow, rng)
        cols = [NEON[0], NEON[4], NEON[3], NEON[1]]
        for k in range(9):  # christmas lights along the eaves
            _sphere(f"xl{i}_{k}", 0.16, (ox + x - w / 2 + k * w / 8, 8.9, h + 0.05), cols[k % 4], emit=12, segs=6)
        _glow_box(f"xwin{i}", (1.0, 0.12, 1.0), (ox + x + 1.4, 8.95, h * 0.68), (1.0, 0.75, 0.4, 1), 5)
    # christmas tree on the square
    tx = ox + rng.choice((-3, 3))
    box("xtrunk", (0.8, 0.8, 1.2), (tx, 16, 0.6), (0.35, 0.22, 0.12, 1))
    for k, w in enumerate((6, 4.6, 3.2, 1.8)):
        box(f"xtree{k}", (w, w, 2.2), (tx, 16, 1.8 + k * 2.0), (0.08, 0.35, 0.15, 1))
    for k in range(26):
        lvl = rng.randint(0, 3)
        w = (6, 4.6, 3.2, 1.8)[lvl] / 2 + 0.1
        ang = rng.uniform(0, math.pi)  # front half, facing the camera
        _sphere(f"orn{k}", 0.2, (tx + math.cos(ang) * w, 16 - math.sin(ang) * w, 1.2 + lvl * 2.0 + rng.uniform(0, 1.6)),
                rng.choice(NEON), emit=10, segs=6)
    star = _glow_box("xstar", (0.9, 0.3, 0.9), (tx, 16, 10.3), (1.0, 0.85, 0.2, 1), 15)
    star.rotation_euler = (0, math.radians(45), 0)
    _point("tree_glow", (tx, 11, 3), 500, (1.0, 0.7, 0.4))
    # snowman
    sx = ox + rng.choice((-7, 7))
    _sphere("sm1", 1.2, (sx, 5, 1.1), snow)
    _sphere("sm2", 0.85, (sx, 5, 2.85), snow)
    _sphere("sm3", 0.6, (sx, 5, 4.1), snow)
    box("sm_nose", (0.15, 0.6, 0.15), (sx, 4.3, 4.1), (1.0, 0.45, 0.05, 1), bevel=0)
    box("sm_hat", (0.8, 0.8, 0.7), (sx, 5, 4.9), (0.05, 0.05, 0.05, 1))
    for x in (-5, 6):
        _street_lamp(ox + x, 4.5, (1.0, 0.8, 0.55))
    _snow(ox, rng)
    _moon(ox, (-20, 150, 45), 4)
    _stars(ox, rng, 60)


def _snow(ox, rng, n=900):
    """Falling snow: flakes hang from an empty that a driver moves down with the frame number."""
    holder = bpy.data.objects.new("snow_holder", None)
    bpy.context.collection.objects.link(holder)
    holder.location = (0, 0, 0)
    base = _sphere("flake0", 0.07, (0, 0, 0), (1, 1, 1, 1), segs=4)
    for i in range(n):
        f = base if i == 0 else base.copy()
        if i:
            bpy.context.collection.objects.link(f)
        f.location = (ox + rng.uniform(-18, 18), rng.uniform(-16, 14), rng.uniform(0, 130))
        f.parent = holder
    drv = holder.driver_add("location", 2).driver
    drv.type = "SCRIPTED"
    drv.expression = "-frame * 0.035"


def build_train(ox, rng):
    seat = rng.choice([(0.25, 0.35, 0.65, 1), (0.6, 0.2, 0.25, 1), (0.25, 0.5, 0.4, 1)])
    _room(ox, 9, 30, 7.5, (0.82, 0.84, 0.80, 1), (0.35, 0.36, 0.38, 1))
    for y in range(-14, 28, 5):
        for sx in (-1, 1):
            box(f"seat{sx}{y}", (1.8, 3.6, 0.5), (ox + sx * 3.4, y, 1.4), seat)
            box(f"seatback{sx}{y}", (0.4, 3.6, 2.0), (ox + sx * 4.2, y, 2.4), seat)
            _glow_box(f"trainwin{sx}{y}", (0.1, 3.2, 2.0), (ox + sx * 4.45, y, 4.4), (0.08, 0.10, 0.22, 1), 1.5)
        box(f"tpole{y}", (0.12, 0.12, 7.5), (ox + 1.8, y + 2.5, 3.75), (0.8, 0.8, 0.82, 1), bevel=0)
    for y in range(-16, 30, 6):
        _glow_box(f"tlamp{y}", (1.2, 4.5, 0.1), (ox, y, 7.45), (0.9, 1.0, 0.9, 1), 5)
    _glow_box("tdoor", (3.0, 0.15, 5.5), (ox, 29.8, 2.75), (0.5, 0.52, 0.55, 1), 0.6)
    _glow_box("tsign", (2.6, 0.15, 0.6), (ox, 29.6, 6.2), (1.0, 0.3, 0.1, 1), 6)
    for y in (-8, 6, 20):
        _area(f"train_light{y}", (ox, y, 7.1), 4, 600, (0.92, 1.0, 0.9))


BUILDERS = {"hallway": build_hallway, "classroom": build_classroom, "bedroom": build_bedroom,
            "rooftop": build_rooftop, "cafeteria": build_cafeteria, "gym": build_gym, "forest": build_forest,
            "neon_street": build_neon_street, "beach": build_beach, "basement": build_basement,
            "snow_town": build_snow_town, "train": build_train}

# Sky and sun for outdoor shots: (horizon, zenith, sky strength, sun energy, sun colour, sun rotation deg)
LOOKS = {
    "day": ((0.75, 0.86, 1.0), (0.22, 0.48, 0.95), 1.0, 3.2, (1.0, 0.96, 0.9), (50, 0, -35)),
    "sunset": ((1.0, 0.55, 0.28), (0.30, 0.22, 0.55), 1.0, 2.6, (1.0, 0.62, 0.35), (76, 0, -55)),
    "dusk": ((0.60, 0.38, 0.60), (0.06, 0.08, 0.28), 0.9, 0.9, (0.85, 0.6, 0.9), (70, 0, 30)),
    "night": ((0.05, 0.07, 0.18), (0.005, 0.01, 0.04), 0.8, 0.35, (0.55, 0.65, 1.0), (55, 0, 20)),
}


def shot_time(set_name, shot_time_value, episode_time):
    if shot_time_value in LOOKS:
        return shot_time_value
    return SET_TIME.get(set_name, episode_time if episode_time in LOOKS else "day")


def setup_sky():
    """World = vertical gradient from horizon to zenith colour, plus one sun. Returns (mix node, background, sun)."""
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.55
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix.inputs["Factor"])
    out_col = [o for o in mix.outputs if o.type == "RGBA"][0]
    nt.links.new(out_col, bg.inputs["Color"])
    d = bpy.data.lights.new("sun", "SUN")
    d.angle = math.radians(3)
    sun = bpy.data.objects.new("sun", d)
    bpy.context.collection.objects.link(sun)
    return mix, bg, sun


def key_look(sky, look, frame):
    mix, bg, sun = sky
    hor, zen, strength, energy, color, rot = LOOKS[look]
    a, b = [i for i in mix.inputs if i.type == "RGBA"][:2]
    for sock, val in ((a, hor + (1,)), (b, zen + (1,))):
        sock.default_value = val
        sock.keyframe_insert("default_value", frame=frame)
    bg.inputs["Strength"].default_value = strength
    bg.inputs["Strength"].keyframe_insert("default_value", frame=frame)
    sun.data.energy = energy
    sun.data.keyframe_insert("energy", frame=frame)
    sun.data.color = color
    sun.data.keyframe_insert("color", frame=frame)
    sun.rotation_euler = tuple(math.radians(v) for v in rot)
    sun.keyframe_insert("rotation_euler", frame=frame)


def build(sets_used, time="day", seed=0):
    """Build every set the episode uses, each at its own x offset.

    sets_used: {set name: set of looks used in it}. seed varies colours/layout per episode.
    """
    if not isinstance(sets_used, dict):
        sets_used = {n: {shot_time(n, None, time)} for n in sets_used}
    for name, looks in sets_used.items():
        ox = SET_OFFSET[name]
        rng = random.Random(f"{seed}-{name}")
        if name in ("town", "park"):
            build_town(name, "night" if "night" in looks else time, seed=rng.randint(0, 9999), ox=ox)
        else:
            BUILDERS[name](ox, rng)
