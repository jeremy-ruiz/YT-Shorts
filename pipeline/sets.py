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


def _house(x, y, w, h, wall, roof, rng, **kw):
    """Old call sites: a house centred at (x, y). Now always the detailed house with a real gable roof."""
    _suburb_house(f"h{int(x * 10)}_{int(y)}", x, y - 2, rng, wall=wall, roof=roof, **kw)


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


def _town_backdrop(ox, rng, y0=32, rows=2, snow=False, night=False, lights=None, tag="bk"):
    """Rows of houses, back streets, trees and a landmark behind a set, so wide and drone shots show a
    big, detailed town instead of a few houses on empty ground (Jeremy 17.12.2026)."""
    snow_roof = (0.93, 0.95, 1.0, 1)
    street = (0.78, 0.8, 0.86, 1) if snow else (0.32, 0.32, 0.35, 1)
    for r in range(rows):
        y = y0 + r * 24
        box(f"{tag}road{r}", (150, 6, 0.06), (ox, y - 5.5, 0.03), street, bevel=0)
        box(f"{tag}walk{r}", (150, 1.6, 0.18), (ox, y - 1.9, 0.09), (0.8, 0.8, 0.78, 1), bevel=0)
        crowd(ox, rng, 10, (-60, 60), (y - 2.4, y - 1.4), tag=f"{tag}cr{r}")   # people on the back streets too
        x, n = -72 + rng.uniform(0, 6), 0
        while x < 66:
            slot = rng.uniform(12.5, 15.5)
            _suburb_house(f"{tag}{r}_{n}", ox + x + slot / 2, y, rng, roof=snow_roof if snow else None, detail=False,
                          lights=lights if (lights and rng.random() < 0.7) else None,
                          lit=night and rng.random() < 0.6)
            tx = ox + x + slot - rng.uniform(0.2, 1.0)
            if snow:
                _pine(tx, y + rng.uniform(-1, 2), rng.uniform(1.0, 1.5), (0.1, 0.33, 0.2, 1))
            elif rng.random() < 0.7:
                _round_tree(f"{tag}t{r}_{n}", tx, y - 1 + rng.uniform(-0.5, 1.5), rng.uniform(0.9, 1.3), rng)
            x += slot
            n += 1
        for k in range(4):  # lamps along the back street
            lx = ox + rng.uniform(-60, 60)
            box(f"{tag}lp{r}{k}", (0.25, 0.25, 6), (lx, y - 2.8, 3), (0.12, 0.12, 0.13, 1), bevel=0)
            hd = box(f"{tag}lh{r}{k}", (0.7, 0.7, 0.3), (lx, y - 3.0, 6.1), (0.12, 0.12, 0.13, 1), bevel=0.05)
            if night:
                hd.data.materials[0] = _emissive((1.0, 0.85, 0.6, 1), 8)
        for k in range(rng.randint(1, 3)):
            _car(f"{tag}c{r}{k}", ox + rng.uniform(-55, 55), y - 4.2, rng)
    # the near side of town (only seen from high cameras, which all stand in front of y = -22): park trees,
    # hedges and parked cars, so establish/far shots do not start over an empty lawn
    for k in range(18):
        fx, fy = ox + rng.uniform(-62, 62), rng.uniform(-48, -26)
        if snow:
            _pine(fx, fy, rng.uniform(1.0, 1.6), (0.1, 0.33, 0.2, 1))
        else:
            _round_tree(f"{tag}f{k}", fx, fy, rng.uniform(0.9, 1.4), rng)
    for k in range(6):
        box(f"{tag}fh{k}", (rng.uniform(4, 9), 1.2, 1.2), (ox + rng.uniform(-60, 60), rng.uniform(-46, -27), 0.6),
            (0.9, 0.93, 1.0, 1) if snow else (0.3, 0.58, 0.27, 1), bevel=0.4)
    box(f"{tag}fpath", (150, 4, 0.05), (ox, -36, 0.03), (0.75, 0.72, 0.66, 1) if not snow else (0.8, 0.82, 0.88, 1), bevel=0)
    # landmark (clock tower or church) and hills on the horizon
    ly = y0 + rows * 24 + 6
    _clock_tower(ox + rng.choice((-1, 1)) * rng.uniform(18, 32), ly)
    for k in range(6):
        hc = (0.9, 0.93, 1.0, 1) if snow else rng.choice([(0.3, 0.55, 0.25, 1), (0.35, 0.6, 0.3, 1)])
        o = _sphere(f"{tag}hill{k}", rng.uniform(25, 40), (ox - 100 + k * 40 + rng.uniform(-8, 8), ly + 60, -12), hc, segs=20)
        o.scale = (1.6, 1.0, 0.6)
        for pl in o.data.polygons:
            pl.use_smooth = True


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
        for x in (-40, -27, -14, 14, 27, 40):
            _house(ox + x, 11, 0, 0, rng.choice(walls), rng.choice(roofs), rng, lit=night)
        for k, (x, y) in enumerate(((-21, 8), (20, 8.5), (-6, 22), (6, 23), (-33, 8), (34, 8))):
            _round_tree(f"tt{k}", ox + x, y, rng.uniform(0.9, 1.2), rng)
        for k in range(3):
            _car(f"tc{k}", ox + rng.choice((-1, 1)) * rng.uniform(24, 50), -3.2, rng)
        _town_backdrop(ox, rng, y0=36, rows=2, night=night, tag="tb")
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
    elif name == "scarf":  # knitted scarf held up by both ends, stripes, fringe
        yel, red = (1.0, 0.82, 0.12, 1), (0.85, 0.2, 0.15, 1)
        for k in range(7):
            z = 0.2 + k * 0.28
            box(f"scarf{k}", (0.55, 0.14, 0.26), (0, 0, z), red if k % 3 == 2 else yel, bevel=0.08).parent = root
        for k in range(4):
            box(f"fringe{k}", (0.06, 0.06, 0.2), (-0.21 + k * 0.14, 0, 0.0), yel, bevel=0).parent = root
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


def _text(name, body, loc, size, rgba, emit=0.6, rot=(math.radians(90), 0, 0)):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = "CENTER"
    cu.extrude = 0.01
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.data.materials.append(_emissive(rgba, emit) if emit else material(rgba))
    return o


def _clock(name, x, y, z, r=0.9):
    _cylinder(f"{name}_rim", r, 0.25, (x, y, z), (math.radians(90), 0, 0), (0.1, 0.1, 0.1, 1), None)
    _cylinder(f"{name}_face", r * 0.88, 0.27, (x, y - 0.01, z), (math.radians(90), 0, 0), (0.97, 0.97, 0.95, 1), None)
    for k in range(12):
        a = k * math.pi / 6
        box(f"{name}_tick{k}", (0.06, 0.05, 0.16 if k % 3 else 0.26),
            (x + math.sin(a) * r * 0.72, y - 0.16, z + math.cos(a) * r * 0.72), (0.1, 0.1, 0.1, 1), bevel=0
            ).rotation_euler = (0, a, 0)
    for ang, ln in ((300, 0.5), (60, 0.68)):
        h = box(f"{name}_hand{ang}", (0.07, 0.05, ln), (x, y - 0.18, z), (0.08, 0.08, 0.08, 1), bevel=0)
        a = math.radians(ang)
        h.location = (x + math.sin(a) * ln / 2, y - 0.18, z + math.cos(a) * ln / 2)
        h.rotation_euler = (0, a, 0)


BOARD_TEXT = ["A B C\n1 + 1 = ?", "2x + 3 = 11\nx = ?", "TEST FRIDAY!\nch. 4-6", "H2O + CO2\n= ?",
              "The Water Cycle", "Homework:\np. 112 #1-9"]


def _school_desk(n, x, y, rng):
    box(f"sdtop{n}", (2.6, 1.8, 0.16), (x, y, 2.5), (0.93, 0.80, 0.55, 1), bevel=0.05)
    box(f"sdbox{n}", (2.3, 1.5, 0.35), (x, y + 0.05, 2.25), (0.55, 0.58, 0.62, 1), bevel=0.03)
    for dx in (-1.1, 1.1):
        for dy in (-0.7, 0.7):
            box(f"sdleg{n}{dx}{dy}", (0.12, 0.12, 2.2), (x + dx, y + dy, 1.1), (0.6, 0.62, 0.66, 1), bevel=0)
    paper = box(f"sdpaper{n}", (1.0, 1.25, 0.02), (x + rng.uniform(-0.5, 0.5), y, 2.59), (0.98, 0.98, 0.96, 1),
                bevel=0)
    paper.rotation_euler = (0, 0, math.radians(rng.uniform(-12, 12)))
    pen = box(f"sdpen{n}", (1.0, 0.09, 0.09), (x + 0.5, y + 0.4, 2.62), (0.98, 0.82, 0.15, 1), bevel=0.02)
    pen.rotation_euler = (0, 0, math.radians(rng.uniform(-40, 40)))
    seat = rng.choice([(0.25, 0.50, 0.85, 1), (0.25, 0.45, 0.80, 1)])
    box(f"chseat{n}", (1.6, 1.5, 0.2), (x, y + 1.7, 1.55), seat, bevel=0.08)
    box(f"chback{n}", (1.6, 0.2, 1.3), (x, y + 2.45, 2.4), seat, bevel=0.08)
    for dx in (-0.65, 0.65):
        box(f"chleg{n}{dx}", (0.1, 1.3, 1.45), (x + dx, y + 1.7, 0.72), (0.6, 0.62, 0.66, 1), bevel=0)


def build_classroom(ox, rng=None):
    rng = rng or random.Random(0)
    wall = rng.choice([(0.96, 0.91, 0.80, 1), (0.93, 0.92, 0.86, 1), (0.88, 0.93, 0.90, 1)])
    _room(ox, 26, 12, 11, wall, (0.80, 0.56, 0.34, 1))
    for k in range(-12, 13):  # wood planks
        box(f"plank{k}", (0.04, 36, 0.02), (ox + k * 1.05, -6, 0.005), (0.66, 0.44, 0.26, 1), bevel=0)
    box("baseboard", (26, 0.2, 0.5), (ox, 11.85, 0.25), (0.55, 0.42, 0.3, 1), bevel=0)
    # chalkboard with chalk writing
    box("board_frame", (13.6, 0.2, 5.4), (ox + 2.5, 11.9, 5.6), (0.55, 0.38, 0.22, 1), bevel=0.04)
    board = box("board", (13, 0.25, 4.8), (ox + 2.5, 11.85, 5.6), (0.16, 0.30, 0.22, 1), bevel=0)
    board.data.materials[0] = material((0.14, 0.30, 0.22, 1), 0.95)
    box("chalk_tray", (13, 0.6, 0.15), (ox + 2.5, 11.55, 3.15), (0.55, 0.38, 0.22, 1), bevel=0)
    _text("chalk", rng.choice(BOARD_TEXT), (ox + 2.5, 11.68, 6.6), 1.4, (0.95, 0.95, 0.92, 1), emit=0.8)
    _clock("clock", ox - 6.5, 11.85, 8.6)
    # bulletin board with notes
    box("cork", (4, 0.15, 3), (ox - 7.5, 11.9, 5.2), (0.72, 0.52, 0.32, 1), bevel=0.03)
    for k in range(6):
        box(f"note{k}", (rng.uniform(0.7, 1.1), 0.05, rng.uniform(0.6, 1.0)),
            (ox - 8.9 + (k % 3) * 1.3, 11.8, 5.9 - (k // 3) * 1.3),
            rng.choice([(0.98, 0.95, 0.5, 1), (0.6, 0.85, 1.0, 1), (1.0, 0.7, 0.75, 1), (0.98, 0.98, 0.98, 1)]),
            bevel=0).rotation_euler = (0, math.radians(rng.uniform(-8, 8)), 0)
    # posters on the right wall
    for k, y in enumerate((-4, 4)):
        box(f"poster{k}", (0.08, 2.6, 3.2), (ox + 12.92, y, 6.2), rng.choice(NEON[:5]), bevel=0)
        box(f"posterin{k}", (0.1, 2.0, 1.3), (ox + 12.9, y, 6.6), (0.98, 0.98, 0.96, 1), bevel=0)
    # windows with frames on the left wall
    for y in (-8, -1, 6):
        box(f"winframe{y}", (0.25, 5.0, 4.5), (ox - 12.95, y, 6.0), TRIM, bevel=0.03)
        win = box(f"window{y}", (0.27, 4.5, 4.0), (ox - 12.95, y, 6.0), (0.7, 0.85, 1.0, 1), bevel=0)
        win.data.materials[0] = _emissive((0.85, 0.93, 1.0, 1), 1.6)
        box(f"winbar{y}", (0.3, 0.12, 4.0), (ox - 12.95, y, 6.0), TRIM, bevel=0)
        box(f"winsill{y}", (0.7, 5.2, 0.2), (ox - 12.7, y, 3.85), TRIM, bevel=0)
        _area(f"window_light{y}", (ox - 11.5, y, 6.0), 4.5, 420, (0.95, 0.97, 1.0)).rotation_euler = (
            0, math.radians(-90), 0)
    # desks: rows on both sides, centre aisle free for the actors
    n = 0
    for x in (-10, -5.8, 5.8, 10):
        for y in (-7, -2.5, 2.5):
            _school_desk(n, ox + x, y, rng)
            n += 1
    # teacher desk
    box("tdesk", (5, 2.4, 2.6), (ox + 8, 8.5, 1.3), (0.62, 0.42, 0.25, 1), bevel=0.05)
    for k in range(3):
        box(f"book{k}", (1.0, 0.7, 0.22), (ox + 6.5, 8.5, 2.72 + k * 0.23), NEON[k], bevel=0.02)
    _sphere("apple", 0.28, (ox + 9.5, 8.3, 2.9), (0.85, 0.1, 0.1, 1))
    for k, x in enumerate((-6, 0, 6)):
        _glow_box(f"panel{k}", (3.5, 2.0, 0.1), (ox + x, 1, 10.95), (1, 1, 0.97, 1), 4)
    _area("class_light1", (ox - 4, 0, 10.6), 8.0, 520)
    _area("class_light2", (ox + 6, 4, 10.6), 8.0, 420)
    _area("class_fill", (ox, -14, 6), 10.0, 380, (1.0, 0.97, 0.92)).rotation_euler = (math.radians(80), 0, 0)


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
    cols = [NEON[0], NEON[4], NEON[3], NEON[1]]
    for i, x in enumerate((-40, -27, -14, 14, 27, 40)):
        _house(ox + x, 12, 0, 0, rng.choice(walls), snow, rng, lights=cols, lit=True)
    _town_backdrop(ox, rng, y0=36, rows=2, snow=True, night=True, lights=cols, tag="sb")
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
    "day": ((0.62, 0.80, 1.0), (0.18, 0.48, 1.0), 1.0, 3.0, (1.0, 0.96, 0.9), (42, 0, -32)),
    "sunset": ((1.0, 0.55, 0.28), (0.30, 0.22, 0.55), 1.0, 2.6, (1.0, 0.62, 0.35), (76, 0, -55)),
    "dusk": ((0.60, 0.38, 0.60), (0.06, 0.08, 0.28), 0.9, 0.9, (0.85, 0.6, 0.9), (70, 0, 30)),
    "night": ((0.05, 0.07, 0.18), (0.005, 0.01, 0.04), 0.8, 0.35, (0.55, 0.65, 1.0), (55, 0, 20)),
    "underwater": ((0.10, 0.55, 0.85), (0.0, 0.12, 0.45), 1.0, 2.4, (0.65, 0.9, 1.0), (28, 0, 12)),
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
    d.angle = math.radians(10)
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
        if name == "town":
            build_suburb(ox, rng, night="night" in looks)
        elif name == "park":
            build_town(name, "night" if "night" in looks else time, seed=rng.randint(0, 9999), ox=ox)
        else:
            BUILDERS[name](ox, rng)
        if name in ("town", "park", "snow_town", "neon_street", "beach"):
            crowd(ox, random.Random(f"{seed}-{name}-crowd"), 22, tag=f"{name}cr")


# ---------------------------------------------------------------- detailed suburb (v3 look)
def _prism(name, w, d, rise, loc, rgba, bevel=0.0):
    """Triangular prism along X: base d deep (Y), ridge `rise` above the base. loc = centre of the base."""
    def fill(bm):
        hw, hd = w / 2, d / 2
        vs = [bm.verts.new(c) for c in ((-hw, -hd, 0), (-hw, hd, 0), (-hw, 0, rise),
                                         (hw, -hd, 0), (hw, hd, 0), (hw, 0, rise))]
        f = bm.faces.new
        f((vs[0], vs[2], vs[1]))
        f((vs[3], vs[4], vs[5]))
        f((vs[0], vs[3], vs[5], vs[2]))
        f((vs[1], vs[2], vs[5], vs[4]))
        f((vs[0], vs[1], vs[4], vs[3]))
    o = _new_mesh_object(name, fill)
    o.location = loc
    o.data.materials.append(material(rgba))
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
    return o


SIDING = [(0.96, 0.95, 0.90, 1), (0.98, 0.90, 0.65, 1), (0.70, 0.82, 0.92, 1), (0.95, 0.80, 0.78, 1),
          (0.80, 0.90, 0.78, 1), (0.92, 0.86, 0.78, 1)]
BRICK = [(0.72, 0.36, 0.22, 1), (0.80, 0.45, 0.30, 1), (0.66, 0.40, 0.32, 1)]
ROOFS = [(0.28, 0.30, 0.34, 1), (0.55, 0.25, 0.20, 1), (0.35, 0.28, 0.24, 1), (0.30, 0.38, 0.48, 1)]
TRIM = (0.98, 0.98, 0.96, 1)


def _window(x, y, z, w, h, n):
    box(f"wf{n}", (w + 0.3, 0.2, h + 0.3), (x, y - 0.06, z), TRIM, bevel=0.03)
    g = box(f"wg{n}", (w, 0.22, h), (x, y - 0.08, z), (0.62, 0.80, 0.95, 1), bevel=0)
    g.data.materials[0] = material((0.55, 0.75, 0.95, 1), 0.15)
    box(f"wmv{n}", (0.1, 0.26, h), (x, y - 0.1, z), TRIM, bevel=0)
    box(f"wmh{n}", (w, 0.26, 0.1), (x, y - 0.1, z), TRIM, bevel=0)
    box(f"wsill{n}", (w + 0.6, 0.45, 0.14), (x, y - 0.2, z - h / 2 - 0.18), TRIM, bevel=0.02)


def _suburb_house(n, x, y, rng, wall=None, roof=None, detail=True, lights=None, lit=False):
    """A detailed house whose front wall is at y (faces -Y). detail=False skips the small parts for far rows.
    lights: list of colours for christmas lights along the eaves; lit: warm glowing windows (night)."""
    w = rng.uniform(9, 11.5)
    d = 8.0
    floors = rng.choice((1, 2, 2))
    h = 3.6 * floors + 0.6
    brick = rng.random() < 0.35
    wall = wall or rng.choice(BRICK if brick else SIDING)
    roof = roof or rng.choice(ROOFS)
    cy = y + d / 2
    box(f"found{n}", (w + 0.2, d + 0.2, 0.6), (x, cy, 0.3), (0.62, 0.62, 0.64, 1), bevel=0.02)
    box(f"body{n}", (w, d, h), (x, cy, 0.6 + h / 2), wall, bevel=0.02)
    # siding boards (front only) or brick rows
    step = 0.42 if not brick else 0.32
    darker = tuple(c * 0.9 for c in wall[:3]) + (1,)
    z = 0.9 if detail else h + 9
    k = 0
    while z < h + 0.4:
        box(f"sid{n}_{k}", (w - 0.1, 0.06, 0.05), (x, y - 0.02, z), darker, bevel=0)
        z += step
        k += 1
    for sx in (-1, 1):  # corner boards
        box(f"corner{n}{sx}", (0.3, 0.3, h), (x + sx * (w / 2 - 0.1), y + 0.05, 0.6 + h / 2), TRIM, bevel=0)
    # roof: two shingled slabs with thickness and overhang, ridge cap, gable triangles in wall colour
    rise = rng.uniform(3.0, 4.2)
    top = 0.6 + h
    half = d / 2 + 0.8                      # horizontal run incl. overhang
    ang = math.atan2(rise, d / 2)
    slope = half / math.cos(ang)
    shingle = pattern_material(roof, "planks", 0.6)
    for sy in (-1, 1):
        sl = box(f"roof{n}{sy}", (w + 1.0, slope, 0.32),
                 (x, cy + sy * half / 2, top + rise - half / 2 * math.tan(ang) + 0.1), roof, bevel=0.03)
        sl.rotation_euler = (-sy * ang, 0, 0)
        sl.data.materials[0] = shingle
    box(f"ridge{n}", (w + 1.1, 0.45, 0.3), (x, cy, top + rise + 0.05), tuple(c * 0.7 for c in roof[:3]) + (1,), bevel=0.05)
    _prism(f"gable{n}", w - 0.02, d, rise, (x, cy, top), wall)
    for sy in (-1, 1):  # gutters along the eaves
        box(f"gutter{n}{sy}", (w + 1.1, 0.22, 0.22), (x, cy + sy * (half - 0.05), top - 0.15 + (d / 2 - half) * math.tan(ang)),
            TRIM, bevel=0)
    if floors == 2 or rng.random() < 0.5:  # dormer: a little box with its own roof and a window, sitting on the slope
        dx = x + rng.uniform(-w * 0.2, w * 0.2)
        dy = cy - d * 0.22
        dz = top + (d / 2 - (cy - dy)) * math.tan(ang)
        box(f"dormer{n}", (1.9, 1.6, 1.7), (dx, dy, dz + 0.55), wall, bevel=0.02)
        _prism(f"dormroof{n}", 2.3, 2.0, 0.9, (dx, dy + 0.05, dz + 1.4), tuple(c * 0.9 for c in roof[:3]) + (1,))
        _window(dx, dy - 0.82, dz + 0.6, 1.0, 0.9, f"{n}d")
    if rng.random() < 0.7:  # chimney
        cx = x + rng.choice((-1, 1)) * w * 0.3
        box(f"chim{n}", (0.9, 0.9, rise + 1.6), (cx, cy + d * 0.18, top + (rise + 1.6) / 2), rng.choice(BRICK),
            bevel=0.03)
        box(f"chimcap{n}", (1.1, 1.1, 0.2), (cx, cy + d * 0.18, top + rise + 1.7), (0.4, 0.4, 0.42, 1), bevel=0)
    # door + windows
    door_x = x + rng.choice((-1, 1)) * w * 0.22
    box(f"doorframe{n}", (1.7, 0.2, 2.9), (door_x, y - 0.06, 0.6 + 1.45), TRIM, bevel=0.02)
    box(f"door{n}", (1.3, 0.24, 2.6), (door_x, y - 0.08, 0.6 + 1.3), rng.choice(
        [(0.55, 0.15, 0.15, 1), (0.15, 0.25, 0.45, 1), (0.25, 0.4, 0.3, 1), (0.95, 0.95, 0.95, 1)]), bevel=0.02)
    box(f"knob{n}", (0.12, 0.3, 0.12), (door_x + 0.45, y - 0.25, 0.6 + 1.25), (0.9, 0.75, 0.2, 1), bevel=0)
    wx = x - (door_x - x)
    _window(wx, y, 0.6 + 1.8, 1.6, 1.5, f"{n}a")
    if floors == 2:
        for k, xx in enumerate((x - w * 0.25, x + w * 0.25)):
            _window(xx, y, 0.6 + 3.6 + 1.8, 1.4, 1.4, f"{n}u{k}")
    # porch
    if rng.random() < 0.65:
        pw = w * 0.62
        px = door_x if abs(door_x - x) < 1 else (x + (door_x - x) * 0.6)
        box(f"porch{n}", (pw, 2.6, 0.5), (px, y - 1.3, 0.35), (0.75, 0.72, 0.68, 1), bevel=0.02)
        box(f"porchroof{n}", (pw + 0.4, 3.0, 0.25), (px, y - 1.4, 0.6 + 3.3), roof, bevel=0.02)
        box(f"porchtrim{n}", (pw + 0.45, 0.2, 0.4), (px, y - 2.9, 0.6 + 3.1), TRIM, bevel=0)
        for k in range(4):
            cxp = px - pw / 2 + 0.25 + k * (pw - 0.5) / 3
            box(f"col{n}{k}", (0.28, 0.28, 3.2), (cxp, y - 2.55, 0.6 + 1.6), TRIM, bevel=0.04)
        for sx in (-1, 1):  # railings left/right of the steps
            box(f"rail{n}{sx}", (pw * 0.3, 0.12, 0.12), (px + sx * pw * 0.33, y - 2.55, 0.6 + 1.0), TRIM, bevel=0)
            for k in range(5 if detail else 0):
                box(f"bal{n}{sx}{k}", (0.08, 0.08, 0.9), (px + sx * (pw * 0.2 + k * pw * 0.05), y - 2.55, 0.6 + 0.5),
                    TRIM, bevel=0)
        box(f"step{n}", (1.8, 0.8, 0.25), (door_x, y - 2.9, 0.12), (0.7, 0.7, 0.7, 1), bevel=0.02)
    if lights:  # christmas lights along the front eave
        ez = top - 0.35 + (d / 2 - half) * math.tan(ang)
        for k in range(int(w * 1.4)):
            _sphere(f"xl{n}_{k}", 0.15, (x - w / 2 + 0.3 + k * (w - 0.6) / max(1, int(w * 1.4) - 1), cy - half - 0.1, ez),
                    lights[k % len(lights)], emit=12, segs=6)
    if lit:  # warm light behind the ground-floor window
        _glow_box(f"litwin{n}", (1.4, 0.05, 1.3), (wx, y - 0.13, 0.6 + 1.8), (1.0, 0.78, 0.45, 1), 4)
    # garden: hedge, flowers, mailbox
    if not detail:
        return
    if rng.random() < 0.7:
        box(f"hedge{n}", (rng.uniform(2.5, 4), 1.1, 1.1), (wx, y - 1.2, 0.55), (0.30, 0.62, 0.28, 1), bevel=0.4)
    if rng.random() < 0.6:
        box(f"mailpost{n}", (0.15, 0.15, 1.3), (x + w / 2 - 0.8, 2.9, 0.65), (0.4, 0.3, 0.2, 1), bevel=0)
        box(f"mailbox{n}", (0.5, 0.9, 0.45), (x + w / 2 - 0.8, 2.9, 1.45), rng.choice(
            [(0.2, 0.25, 0.3, 1), (0.8, 0.15, 0.15, 1), (0.95, 0.95, 0.95, 1)]), bevel=0.15)


def _round_tree(n, x, y, s, rng):
    box(f"rtrunk{n}", (0.55 * s, 0.55 * s, 3.2 * s), (x, y, 1.6 * s), (0.45, 0.30, 0.18, 1), bevel=0.08)
    g = rng.choice([(0.35, 0.68, 0.25, 1), (0.30, 0.60, 0.25, 1), (0.42, 0.72, 0.30, 1)])
    for k, (dx, dy, dz, r) in enumerate(((0, 0, 4.2, 1.9), (-1.1, 0.3, 3.6, 1.3), (1.1, -0.2, 3.7, 1.4),
                                         (0.2, 0.4, 5.2, 1.3))):
        o = _sphere(f"rleaf{n}_{k}", r * s, (x + dx * s, y + dy * s, dz * s), g, segs=14)
        for p in o.data.polygons:
            p.use_smooth = True


def _cloud(n, x, y, z, s, rng):
    m = material((1, 1, 1, 1), 1.0)
    for k in range(rng.randint(4, 6)):
        o = _sphere(f"cloud{n}_{k}", rng.uniform(2.5, 4.2) * s,
                    (x + rng.uniform(-6, 6) * s, y + rng.uniform(-1, 1), z + rng.uniform(-1, 1.5) * s),
                    (1, 1, 1, 1), segs=16)
        o.data.materials[0] = _emissive((1, 1, 1, 1), 0.9)
        o.visible_shadow = False
        for p in o.data.polygons:
            p.use_smooth = True


def _car(n, x, y, rng, face=0):
    c = rng.choice([(0.85, 0.15, 0.15, 1), (0.15, 0.35, 0.75, 1), (0.95, 0.95, 0.95, 1), (0.2, 0.2, 0.22, 1),
                    (0.95, 0.75, 0.2, 1)])
    box(f"carb{n}", (5.6, 2.4, 1.2), (x, y, 1.0), c, bevel=0.35)
    box(f"cart{n}", (3.2, 2.2, 1.1), (x - 0.3, y, 2.1), c, bevel=0.3)
    g = box(f"carg{n}", (3.0, 2.25, 0.8), (x - 0.3, y, 2.15), (0.3, 0.4, 0.5, 1), bevel=0.2)
    g.data.materials[0] = material((0.25, 0.35, 0.45, 1), 0.1)
    for dx in (-1.8, 1.8):
        for dy in (-1.15, 1.15):
            _cylinder(f"tire{n}{dx}{dy}", 0.55, 0.4, (x + dx, y + dy, 0.55), (math.radians(90), 0, 0),
                      (0.08, 0.08, 0.08, 1), None)
    box(f"hl{n}", (0.1, 1.8, 0.25), (x + 2.82, y, 1.2), (1, 1, 0.85, 1), bevel=0)


def build_suburb(ox, rng, night=False):
    """Bright suburban street: characters stand on the sidewalk (y≈0), houses behind, road in front."""
    g = box("sub_ground", (160, 220, 1), (ox, 60, -0.5), (0.33, 0.64, 0.24, 1), bevel=0)
    _set_pattern(g, (0.33, 0.64, 0.24, 1), "grass")
    # sidewalk tiles + curb
    for k in range(-40, 41):
        box(f"tile{k}", (1.9, 3.6, 0.2), (ox + k * 2, 0.4, 0.1), (0.84, 0.84, 0.82, 1), bevel=0.02)
    box("curb", (160, 0.5, 0.3), (ox, -1.65, 0.15), (0.9, 0.9, 0.88, 1), bevel=0.03)
    road = box("sub_road", (160, 10, 0.06), (ox, -7, 0.0), (0.30, 0.30, 0.33, 1), bevel=0)
    road.data.materials[0] = material((0.3, 0.3, 0.33, 1), 0.85)
    box("edge_line", (160, 0.2, 0.08), (ox, -2.3, 0.02), (0.95, 0.95, 0.95, 1), bevel=0)
    for k in range(-20, 21):
        box(f"dash{k}", (2.4, 0.22, 0.08), (ox + k * 4.5, -7, 0.02), (0.95, 0.95, 0.95, 1), bevel=0)
    # houses on both sides along the street
    x = -64
    n = 0
    while x < 64:
        w_slot = rng.uniform(13, 16)
        _suburb_house(n, ox + x + w_slot / 2, rng.uniform(6.2, 7.0), rng)
        # picket fence segment between houses
        if rng.random() < 0.5:
            fx = ox + x + w_slot - 0.5
            for k in range(6):
                box(f"picket{n}_{k}", (0.15, 0.1, 1.2), (fx - k * 0.5, 2.6, 0.6), TRIM, bevel=0)
            box(f"fencerail{n}", (2.8, 0.08, 0.12), (fx - 1.25, 2.58, 0.85), TRIM, bevel=0)
        if rng.random() < 0.6:
            _round_tree(n, ox + x + w_slot - rng.uniform(0.3, 1.2), rng.uniform(4.0, 5.0), rng.uniform(0.9, 1.2), rng)
        x += w_slot
        n += 1
    # street lamps with an arm over the road
    for k, lx in enumerate((-55, -33, -11, 11, 33, 55)):
        px = ox + lx
        box(f"slpole{k}", (0.28, 0.28, 7.5), (px, 2.7, 3.75), (0.12, 0.12, 0.13, 1), bevel=0.03)
        box(f"slarm{k}", (0.2, 2.4, 0.2), (px, 1.6, 7.4), (0.12, 0.12, 0.13, 1), bevel=0)
        head = box(f"slhead{k}", (0.9, 1.0, 0.3), (px, 0.5, 7.3), (0.12, 0.12, 0.13, 1), bevel=0.08)
        if night:
            head.data.materials[0] = _emissive((1.0, 0.85, 0.6, 1), 8)
            _point(f"sllight{k}", (px, 0.5, 6.8), 900, (1.0, 0.8, 0.55))
    for k in range(5):  # parked cars
        _car(k, ox + rng.choice((-1, 1)) * rng.uniform(14, 55), -4.6, rng)
    for k in range(9):
        _cloud(k, ox + rng.uniform(-110, 110), rng.uniform(140, 190), rng.uniform(35, 70), rng.uniform(1.2, 2.2), rng)
    _town_backdrop(ox, rng, y0=34, rows=2, night=night, tag="subbd")
    street_dressing(ox, rng, "subdr", road_y=-7, curb_y=-1.9)


# ---------------------------------------------------------------- custom sets (built from the episode JSON)
# A story can define its own location under "custom_sets" when no catalog set fits (haunted house, lighthouse,
# hospital room, bus …). Coordinates are relative to the set: actors stand around y=0 and face -Y (camera
# side); x from about -12 to 12; back wall / background at larger y; z is up (a character is ~5.2 tall).
#
# "custom_sets": {"lighthouse": {
#     "kind": "room" | "outdoor",
#     "size": [width, back_y, height]          # room only, default [20, 12, 10]
#     "wall": [r,g,b], "floor": [r,g,b],        # room colours / outdoor ground colour ("floor")
#     "time": "day" | "sunset" | "dusk" | "night" | "underwater"   # outdoor sky (default night)
#     "floor_pattern": "tiles" | "planks" | "checker" | "stone"   # optional pattern on floor/ground
#     "light": "bright" | "dim" | "dark"            # room light level (default bright)
#     "pieces": [ {"type": "box", "size": [w,d,h], "at": [x,y,z], "color": [r,g,b]}, ... ] }}
#
# Piece types (all take "at" [x,y,z]; "color" [r,g,b] where it makes sense; optional "rot" degrees about z):
#   box (size, bevel) · glow (size, strength: a lit panel/screen/window) · cylinder (r, h) · sphere (r)
#   text (text, size: chalk/sign text on a wall facing the camera) · point_light (power, color)
#   house · tree · pine · palm · car · school_desk · desk · bed · shelf · lamp_post · clock · window (w, h)
#   door (color) · fence (length) · bush (size) · rock (size) · crate · table · sofa · tv · fireplace · grave
#   candle · pumpkin · cobweb
#   surreal: fish_school (count, size) · coral (scale) · seaweed · bubbles (count) · bucket (scale, full)
#   faucet (scale; z = spout height) · puddle (r, stretch, color) · drip (w, h, color; z = top) · pancake_stack
#   (scale, count) · mini_town (r, count; z = surface height) · plate (scale) · giant_cup (scale) · flower (h)
#   balloon (z = height) · mushroom (scale) · well · bench · sign (text)
PIECE_TYPES = ["box", "glow", "cylinder", "sphere", "text", "point_light", "house", "tree", "pine", "palm",
               "car", "school_desk", "desk", "bed", "shelf", "lamp_post", "clock", "window", "door", "fence",
               "bush", "rock", "crate", "table", "sofa", "tv", "fireplace", "grave", "candle", "pumpkin", "cobweb",
               # surreal "In this town" worlds (giant everyday objects, underwater, liquids)
               "fish_school", "coral", "seaweed", "bubbles", "bucket", "faucet", "puddle", "drip", "pancake_stack",
               "mini_town", "plate", "giant_cup", "flower", "balloon", "mushroom", "well", "bench", "sign",
               "group", "snowman"]

HOUSE_COLS = [(0.95, 0.85, 0.6, 1), (0.6, 0.8, 0.95, 1), (0.95, 0.6, 0.6, 1), (0.7, 0.9, 0.6, 1), (1, 1, 1, 1),
              (0.95, 0.7, 0.9, 1)]
ROOF_COLS = [(0.8, 0.2, 0.15, 1), (0.2, 0.35, 0.7, 1), (0.25, 0.25, 0.3, 1), (0.9, 0.5, 0.15, 1)]

PATTERNS = ("tiles", "planks", "checker", "stone", "grass")


def pattern_material(rgba, kind, scale=1.0):
    """Floor/ground material with a procedural pattern (tiles, planks, checker, stone)."""
    key = f"pat_{kind}_{tuple(round(c, 2) for c in rgba)}_{scale}"
    m = bpy.data.materials.get(key)
    if m:
        return m
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.35 if kind in ("tiles", "checker") else 0.6
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    dark = tuple(c * 0.72 for c in rgba[:3]) + (1,)
    if kind == "checker":
        t = nt.nodes.new("ShaderNodeTexChecker")
        t.inputs["Scale"].default_value = 0.25 / scale
        t.inputs["Color1"].default_value = rgba
        t.inputs["Color2"].default_value = (0.95, 0.95, 0.95, 1)
    elif kind == "grass":  # lawn with lighter/darker patches instead of one flat green
        t = nt.nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = 0.09 / scale
        t.inputs["Detail"].default_value = 6
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = tuple(c * 0.8 for c in rgba[:3]) + (1,)
        ramp.color_ramp.elements[1].position = 0.7
        ramp.color_ramp.elements[1].color = tuple(min(1, c * 1.15) for c in rgba[:3]) + (1,)
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.85
        return m
    elif kind == "stone":
        t = nt.nodes.new("ShaderNodeTexVoronoi")
        t.inputs["Scale"].default_value = 0.35 / scale
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = dark
        ramp.color_ramp.elements[1].position = 0.08
        ramp.color_ramp.elements[1].color = rgba
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Distance"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        return m
    else:
        t = nt.nodes.new("ShaderNodeTexBrick")
        t.inputs["Color1"].default_value = rgba
        t.inputs["Color2"].default_value = tuple(min(1, c * 1.08) for c in rgba[:3]) + (1,)
        t.inputs["Mortar"].default_value = dark
        if kind == "tiles":
            t.offset = 0.0
            t.inputs["Scale"].default_value = 0.22 / scale
            t.inputs["Brick Width"].default_value = 1.0
            t.inputs["Row Height"].default_value = 1.0
            t.inputs["Mortar Size"].default_value = 0.03
        else:  # planks
            t.inputs["Scale"].default_value = 0.2 / scale
            t.inputs["Brick Width"].default_value = 6.0
            t.inputs["Row Height"].default_value = 0.9
            t.inputs["Mortar Size"].default_value = 0.012
    nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def _set_pattern(o, rgba, kind):
    if kind in PATTERNS:
        o.data.materials[0] = pattern_material(rgba, kind)


def _glossy(rgba, rough=0.08, alpha=1.0):
    key = f"gloss_{tuple(round(c, 2) for c in rgba)}_{rough}_{alpha}"
    m = bpy.data.materials.get(key)
    if m:
        return m
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgba[:3] + (1,)
    b.inputs["Roughness"].default_value = rough
    if alpha < 1:
        b.inputs["Transmission Weight"].default_value = 1 - alpha
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.6
    return m

_LIGHT = {"bright": 1.0, "dim": 0.3, "dark": 0.12}


def _c(p, default=(0.7, 0.7, 0.7)):
    c = p.get("color", default)
    return tuple(c[:3]) + (1,)


def _piece(i, p, ox, rng):
    t = p["type"]
    x, y, z = (list(p.get("at", [0, 0, 0])) + [0, 0, 0])[:3]
    X = ox + x
    n = f"cp{i}"
    rot = math.radians(p.get("rot", 0))
    made = []

    def b(*a, **k):
        o = box(*a, **k)
        made.append(o)
        return o

    if t == "box":
        b(n, p.get("size", [1, 1, 1]), (X, y, z), _c(p), bevel=p.get("bevel", 0.04))
    elif t == "glow":
        made.append(_glow_box(n, p.get("size", [2, 0.1, 1.5]), (X, y, z), _c(p, (1, 0.95, 0.8)), p.get("strength", 4)))
    elif t == "cylinder":
        made.append(_cylinder(n, p.get("r", 0.5), p.get("h", 1), (X, y, z), (0, 0, 0), _c(p), None))
        if p.get("strength"):  # glowing disc / tube (light pools, neon rings)
            made[-1].data.materials[0] = _emissive(_c(p), p["strength"])
            made[-1].visible_shadow = False
    elif t == "sphere":
        made.append(_sphere(n, p.get("r", 0.5), (X, y, z), _c(p), emit=p.get("strength", 0), segs=p.get("segs", 12)))
        if p.get("glass"):  # see-through (snow globes, bubbles, windows)
            made[-1].data.materials[0] = _glossy(_c(p, (0.85, 0.95, 1.0)), 0.02, 0.1)
            made[-1].visible_shadow = False
        if p.get("smooth"):
            for poly in made[-1].data.polygons:
                poly.use_smooth = True
    elif t == "text":
        made.append(_text(n, str(p.get("text", "")), (X, y, z), p.get("size", 1.0), _c(p, (0.95, 0.95, 0.92)),
                          emit=p.get("strength", 0.8)))
    elif t == "point_light":
        _point(n, (X, y, z), p.get("power", 500), _c(p, (1, 0.8, 0.55))[:3])
    elif t == "house":
        _suburb_house(f"c{i}", X, y, rng, detail=p.get("detail", True), lit=p.get("lit", False),
                      wall=tuple(p["color"])[:3] + (1,) if p.get("color") else None)
    elif t == "tree":
        _round_tree(f"c{i}", X, y, p.get("scale", 1.0), rng)
    elif t == "pine":
        _pine(X, y, p.get("scale", 1.6), _c(p, (0.08, 0.32, 0.16)))
    elif t == "palm":
        _palm(X, y, p.get("scale", 1.0), rng)
    elif t == "car":
        _car(f"c{i}", X, y, rng)
    elif t == "school_desk":
        _school_desk(f"c{i}", X, y, rng)
    elif t == "desk":
        _desk(X, y, _c(p, (0.75, 0.6, 0.4)), chair=p.get("chair", True))
    elif t == "bed":
        col = _c(p, (0.3, 0.4, 0.75))
        b(n + "f", (6, 3.6, 1.2), (X, y, 0.6), (0.45, 0.32, 0.22, 1), bevel=0.08)
        b(n + "b", (4.6, 3.7, 0.45), (X + 0.6, y, 1.4), col, bevel=0.15)
        b(n + "p", (1.3, 2.4, 0.5), (X - 2.2, y, 1.5), (0.95, 0.95, 0.95, 1), bevel=0.2)
        b(n + "h", (0.3, 3.6, 2.6), (X - 3.0, y, 1.3), (0.45, 0.32, 0.22, 1), bevel=0.05)
    elif t == "shelf":
        b(n, (3.2, 1.2, 6), (X, y, 3), _c(p, (0.45, 0.32, 0.22)), bevel=0.04)
        for k in range(4):
            for j in range(rng.randint(3, 6)):
                b(f"{n}bk{k}{j}", (0.3, 0.8, rng.uniform(0.7, 1.1)), (X - 1.2 + j * 0.45, y - 0.15, 0.9 + k * 1.4),
                  rng.choice(NEON[:4] + [(0.6, 0.2, 0.2, 1), (0.2, 0.3, 0.6, 1)]), bevel=0.02)
    elif t == "lamp_post":
        _street_lamp(X, y, _c(p, (1.0, 0.8, 0.5))[:3])
    elif t == "clock":
        _clock(n, X, y, z or 7, p.get("r", 0.9))
    elif t == "window":
        w, h = p.get("w", 2.0), p.get("h", 2.0)
        _window(X, y, z or 5, w, h, n)
    elif t == "door":
        b(n + "fr", (2.2, 0.25, 4.4), (X, y, 2.2), TRIM, bevel=0.03)
        b(n, (1.8, 0.3, 4.0), (X, y - 0.05, 2.0), _c(p, (0.45, 0.28, 0.16)), bevel=0.03)
        b(n + "k", (0.15, 0.35, 0.15), (X + 0.6, y - 0.25, 2.0), (0.9, 0.75, 0.2, 1), bevel=0)
    elif t == "fence":
        ln = p.get("length", 6)
        for k in range(int(ln / 0.5)):
            b(f"{n}_{k}", (0.15, 0.1, 1.2), (X - ln / 2 + k * 0.5, y, 0.6), _c(p, TRIM[:3]), bevel=0)
        b(n + "r", (ln, 0.08, 0.12), (X, y - 0.02, 0.85), _c(p, TRIM[:3]), bevel=0)
    elif t == "bush":
        s = p.get("size", 1.5)
        b(n, (s * 1.6, s, s), (X, y, s / 2), _c(p, (0.3, 0.6, 0.28)), bevel=s * 0.35)
    elif t == "rock":
        s = p.get("size", 1.0)
        o = b(n, (s * 1.3, s, s * 0.8), (X, y, s * 0.35), _c(p, (0.5, 0.5, 0.52)), bevel=s * 0.25)
        o.rotation_euler = (0.1, 0.05, rng.uniform(0, 3))
    elif t == "crate":
        b(n, (1.4, 1.4, 1.4), (X, y, z + 0.7), _c(p, (0.6, 0.45, 0.25)), bevel=0.05)
    elif t == "table":
        b(n, (4, 2.4, 0.2), (X, y, 2.4), _c(p, (0.6, 0.42, 0.25)), bevel=0.05)
        for dx in (-1.7, 1.7):
            for dy in (-0.9, 0.9):
                b(f"{n}l{dx}{dy}", (0.2, 0.2, 2.3), (X + dx, y + dy, 1.15), (0.35, 0.25, 0.15, 1), bevel=0)
    elif t == "sofa":
        col = _c(p, (0.55, 0.25, 0.3))
        b(n, (5, 2.2, 1.2), (X, y, 0.9), col, bevel=0.2)
        b(n + "b", (5, 0.7, 2.0), (X, y + 1.0, 1.6), col, bevel=0.25)
        for sx in (-1, 1):
            b(f"{n}a{sx}", (0.7, 2.2, 1.7), (X + sx * 2.6, y, 1.1), col, bevel=0.25)
    elif t == "tv":
        b(n, (4.2, 0.3, 2.5), (X, y, z or 3.5), (0.05, 0.05, 0.06, 1), bevel=0.05)
        made.append(_glow_box(n + "s", (3.9, 0.32, 2.2), (X, y - 0.02, z or 3.5), _c(p, (0.5, 0.7, 1.0)),
                              p.get("strength", 2.5)))
    elif t == "fireplace":
        b(n, (5, 1.6, 4.5), (X, y, 2.25), _c(p, (0.65, 0.35, 0.25)), bevel=0.05)
        b(n + "h", (2.6, 1.7, 2.2), (X, y - 0.05, 1.3), (0.08, 0.06, 0.05, 1), bevel=0)
        made.append(_glow_box(n + "f", (1.6, 0.5, 0.9), (X, y - 0.3, 0.7), (1.0, 0.45, 0.1, 1), 10))
        _point(n + "l", (X, y - 1.5, 1.5), 900, (1.0, 0.5, 0.2))
    elif t == "grave":
        o = b(n, (1.6, 0.5, 2.2), (X, y, 1.1), _c(p, (0.55, 0.55, 0.58)), bevel=0.3)
        o.rotation_euler = (math.radians(rng.uniform(-8, 8)), 0, rot)
    elif t == "candle":
        b(n, (0.25, 0.25, 0.7), (X, y, z + 0.35), (0.95, 0.92, 0.85, 1), bevel=0.03)
        made.append(_glow_box(n + "f", (0.12, 0.12, 0.25), (X, y, z + 0.85), (1.0, 0.7, 0.2, 1), 15))
        _point(n + "l", (X, y - 0.3, z + 1.1), p.get("power", 60), (1.0, 0.65, 0.3))
    elif t == "pumpkin":
        made.append(_sphere(n, 0.7, (X, y, 0.6), (1.0, 0.5, 0.05, 1), segs=12))
        made.append(_glow_box(n + "e", (0.7, 0.1, 0.25), (X, y - 0.68, 0.75), (1.0, 0.8, 0.2, 1), 8))
    elif t == "cobweb":
        for k in range(5):
            o = b(f"{n}{k}", (2.4, 0.02, 0.02), (X, y, z or 8), (0.9, 0.9, 0.92, 1), bevel=0)
            o.rotation_euler = (0, math.radians(k * 36), 0)
    elif t == "fish_school":  # a swarm of small fish, all facing one way
        col = _c(p, (0.75, 0.85, 0.95))
        cnt, rad = int(p.get("count", 40)), p.get("size", 4.0)
        for k in range(cnt):
            fx, fy, fz = X + rng.gauss(0, rad), y + rng.gauss(0, rad * 0.5), (z or 8) + rng.gauss(0, rad * 0.4)
            o = b(f"{n}_{k}", (0.6, 0.12, 0.28), (fx, fy, fz), col, bevel=0.05)
            o.rotation_euler = (0, 0, rot + rng.uniform(-0.15, 0.15))
            o = b(f"{n}_t{k}", (0.2, 0.06, 0.3), (fx - 0.38, fy, fz), col, bevel=0)
            o.rotation_euler = (0, 0, rot)
    elif t == "coral":
        col = _c(p, rng.choice([(0.6, 0.2, 0.75), (1.0, 0.45, 0.35), (0.95, 0.3, 0.55), (1.0, 0.65, 0.2)]))
        sc = p.get("scale", 1.0)
        for k in range(rng.randint(4, 7)):
            h = rng.uniform(1.2, 3.2) * sc
            o = made.append(_cylinder(f"{n}_{k}", 0.22 * sc, h, (X + rng.uniform(-0.8, 0.8) * sc,
                                      y + rng.uniform(-0.5, 0.5) * sc, h / 2), (rng.uniform(-0.3, 0.3),
                                      rng.uniform(-0.3, 0.3), 0), col, None))
            made.append(_sphere(f"{n}_b{k}", 0.3 * sc, (made[-1].location.x, made[-1].location.y, h), col, segs=8))
    elif t == "seaweed":
        col = _c(p, (0.15, 0.6, 0.3))
        for k in range(rng.randint(3, 5)):
            h = rng.uniform(2.5, 6.0) * p.get("scale", 1.0)
            o = b(f"{n}_{k}", (0.35, 0.12, h), (X + rng.uniform(-1, 1), y + rng.uniform(-0.6, 0.6), h / 2), col,
                  bevel=0.1)
            o.rotation_euler = (0, rng.uniform(-0.2, 0.2), rng.uniform(0, 3))
    elif t == "bubbles":
        for k in range(int(p.get("count", 14))):
            made.append(_sphere(f"{n}_{k}", rng.uniform(0.08, 0.3), (X + rng.uniform(-1.5, 1.5),
                        y + rng.uniform(-1, 1), (z or 1) + rng.uniform(0, 9)), (0.85, 0.95, 1.0, 1), emit=0.4, segs=8))
    elif t == "bucket":
        col = _c(p, rng.choice([(0.15, 0.4, 0.85), (0.85, 0.15, 0.15), (0.7, 0.72, 0.75)]))
        sc = p.get("scale", 1.0)
        o = _new_mesh_object(n, lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=24,
                             radius1=0.7 * sc, radius2=0.9 * sc, depth=1.4 * sc))
        o.location = (X, y, z + 0.7 * sc)
        o.data.materials.append(_glossy(col, 0.2))
        made.append(o)
        if p.get("full", True):
            made.append(_cylinder(n + "w", 0.82 * sc, 0.05, (X, y, z + 1.3 * sc), (0, 0, 0), (0.6, 0.85, 1.0, 1), None))
    elif t == "faucet":  # big brass tap with a red wheel and a stream of water
        sc = p.get("scale", 1.0)
        brass = (0.85, 0.62, 0.22, 1)
        h = (z or 6) * 1.0
        made.append(_cylinder(n + "p", 0.5 * sc, h, (X, y, h / 2), (0, 0, 0), brass, None))
        o = made.append(_cylinder(n + "s", 0.42 * sc, 2.4 * sc, (X, y - 1.1 * sc, h), (1.5708, 0, 0), brass, None))
        made.append(_cylinder(n + "m", 0.38 * sc, 0.8 * sc, (X, y - 2.3 * sc, h - 0.4 * sc), (0, 0, 0), brass, None))
        made.append(_cylinder(n + "w", 0.9 * sc, 0.18 * sc, (X, y, h + 0.9 * sc), (0, 0, 0), (0.85, 0.1, 0.1, 1), None))
        made.append(_cylinder(n + "ws", 0.12 * sc, 0.9 * sc, (X, y, h + 0.45 * sc), (0, 0, 0), brass, None))
        if p.get("running", True):
            o = _cylinder(n + "water", 0.3 * sc, h - 0.8 * sc, (X, y - 2.3 * sc, (h - 0.8 * sc) / 2),
                          (0, 0, 0), (0.7, 0.9, 1.0, 1), None)
            o.data.materials[0] = _glossy((0.75, 0.92, 1.0), 0.02, 0.4)
            made.append(o)
        for o in made:
            if o.data and o.data.materials and o.data.materials[0].name.startswith("mat_") and o.name[-1] in "psm":
                o.data.materials[0] = _glossy(brass, 0.15)
    elif t == "puddle":  # glossy liquid on the ground (syrup, slime, water...)
        col = _c(p, (1.0, 0.55, 0.05))
        r = p.get("r", 2.5)
        o = _cylinder(n, r, 0.08, (X, y, z + 0.04), (0, 0, 0), col, None)
        o.scale = (1.0, p.get("stretch", 0.7), 1)
        o.data.materials[0] = _glossy(col, 0.05)
        made.append(o)
    elif t == "drip":  # liquid running down a surface
        col = _c(p, (1.0, 0.55, 0.05))
        h = p.get("h", 4.0)
        o = b(n, (p.get("w", 0.5), 0.2, h), (X, y, z - h / 2), col, bevel=0.09)
        o.data.materials[0] = _glossy(col, 0.05)
        o2 = made.append(_sphere(n + "d", p.get("w", 0.5) * 0.6, (X, y, z - h), col, segs=10))
        made[-1].data.materials[0] = _glossy(col, 0.05)
    elif t == "pancake_stack":  # giant stack of pancakes with syrup
        sc = p.get("scale", 1.0)
        n_cakes = int(p.get("count", 8))
        cake, edge = (1.0, 0.62, 0.18, 1), (0.88, 0.42, 0.1, 1)
        for k in range(n_cakes):
            rr = (4.0 + rng.uniform(-0.15, 0.15)) * sc
            made.append(_cylinder(f"{n}_{k}", rr, 0.7 * sc, (X, y, (k * 0.72 + 0.35) * sc), (0, 0, 0),
                                  cake if k % 2 else edge, None))
        top = n_cakes * 0.72 * sc
        syr = (1.0, 0.55, 0.05)
        o = _cylinder(n + "syr", 3.2 * sc, 0.12, (X, y, top + 0.05), (0, 0, 0), syr + (1,), None)
        o.data.materials[0] = _glossy(syr, 0.04)
        made.append(o)
        for k in range(6):
            a = rng.uniform(0, 6.28)
            hh = rng.uniform(1.5, top * 0.8)
            o = b(f"{n}_dr{k}", (0.45 * sc, 0.25, hh), (X + math.cos(a) * 4.05 * sc, y + math.sin(a) * 4.05 * sc,
                  top - hh / 2), syr + (1,), bevel=0.1)
            o.rotation_euler = (0, 0, a + 1.5708)
            o.data.materials[0] = _glossy(syr, 0.04)
        made.append(b(n + "butter", (1.4 * sc, 1.4 * sc, 0.5 * sc), (X, y, top + 0.3 * sc), (1.0, 0.92, 0.55, 1),
                      bevel=0.08))
    elif t == "mini_town":  # tiny colourful houses scattered on a surface (giant-world scale)
        cnt, rad = int(p.get("count", 24)), p.get("r", 3.5)
        for k in range(cnt):
            a, rr = rng.uniform(0, 6.28), rad * math.sqrt(rng.random())
            hx, hy = X + math.cos(a) * rr, y + math.sin(a) * rr
            s_ = rng.uniform(0.25, 0.4)
            b(f"{n}_h{k}", (s_, s_, s_), (hx, hy, z + s_ / 2), rng.choice(HOUSE_COLS), bevel=0.02)
            r_ = b(f"{n}_r{k}", (s_ * 1.1, s_ * 0.8, s_ * 0.3), (hx, hy, z + s_ + 0.08), rng.choice(ROOF_COLS), bevel=0.02)
            if rng.random() < 0.4:
                made.append(_sphere(f"{n}_t{k}", s_ * 0.6, (hx + s_, hy, z + s_ * 0.6), (0.25, 0.65, 0.25, 1), segs=8))
    elif t == "plate":
        sc = p.get("scale", 1.0)
        made.append(_cylinder(n, 6.0 * sc, 0.3, (X, y, z + 0.15), (0, 0, 0), _c(p, (0.97, 0.97, 1.0)), None))
        made[-1].data.materials[0] = _glossy(_c(p, (0.97, 0.97, 1.0)), 0.1)
        made.append(_cylinder(n + "r", 6.2 * sc, 0.12, (X, y, z + 0.32), (0, 0, 0), (0.2, 0.35, 0.8, 1), None))
    elif t == "giant_cup":
        sc = p.get("scale", 1.0)
        col = _c(p, (0.3, 0.75, 0.75))
        o = made.append(_cylinder(n, 2.5 * sc, 5 * sc, (X, y, z + 2.5 * sc), (0, 0, 0), col, None))
        made[-1].data.materials[0] = _glossy(col, 0.12)
        made.append(_cylinder(n + "c", 2.3 * sc, 0.1, (X, y, z + 4.9 * sc), (0, 0, 0), (0.35, 0.2, 0.1, 1), None))
        h_ = b(n + "h", (0.4 * sc, 1.6 * sc, 2.6 * sc), (X + 2.8 * sc, y, z + 2.6 * sc), col, bevel=0.35 * sc)
    elif t == "flower":
        col = _c(p, rng.choice([(1.0, 0.35, 0.5), (1.0, 0.85, 0.2), (0.6, 0.4, 1.0), (1.0, 0.55, 0.2)]))
        h = p.get("h", rng.uniform(1.0, 2.2))
        b(n + "s", (0.1, 0.1, h), (X, y, h / 2), (0.2, 0.55, 0.2, 1), bevel=0)
        for k in range(5):
            a = k * 1.2566
            made.append(_sphere(f"{n}_p{k}", 0.22, (X + math.cos(a) * 0.25, y, h + math.sin(a) * 0.25), col, segs=8))
        made.append(_sphere(n + "c", 0.17, (X, y - 0.08, h), (1.0, 0.9, 0.3, 1), segs=8))
    elif t == "balloon":
        col = _c(p, rng.choice([(1.0, 0.2, 0.25), (0.2, 0.5, 1.0), (1.0, 0.8, 0.1), (0.5, 0.9, 0.3)]))
        h = z or 6
        o = _sphere(n, 0.7, (X, y, h), col, segs=14)
        o.scale = (1, 1, 1.2)
        o.data.materials[0] = _glossy(col, 0.15)
        made.append(o)
        b(n + "s", (0.03, 0.03, h - 0.8), (X, y, (h - 0.8) / 2), (0.9, 0.9, 0.9, 1), bevel=0)
    elif t == "mushroom":
        sc = p.get("scale", 1.0)
        made.append(_cylinder(n + "s", 0.35 * sc, 1.4 * sc, (X, y, 0.7 * sc), (0, 0, 0), (0.95, 0.92, 0.85, 1), None))
        o = _sphere(n, 1.1 * sc, (X, y, 1.5 * sc), _c(p, (0.9, 0.15, 0.15)), segs=14)
        o.scale = (1, 1, 0.55)
        made.append(o)
        for k in range(5):
            a = rng.uniform(0, 6.28)
            made.append(_sphere(f"{n}_d{k}", 0.15 * sc, (X + math.cos(a) * 0.7 * sc, y + math.sin(a) * 0.7 * sc,
                                1.95 * sc), (1, 1, 1, 1), segs=6))
    elif t == "well":
        made.append(_cylinder(n, 1.8, 1.6, (X, y, 0.8), (0, 0, 0), _c(p, (0.92, 0.88, 0.78)), None))
        _set_pattern(made[-1], _c(p, (0.92, 0.88, 0.78)), "stone")
        made.append(_cylinder(n + "w", 1.5, 0.05, (X, y, 1.45), (0, 0, 0), (0.2, 0.5, 0.8, 1), None))
        made[-1].data.materials[0] = _glossy((0.2, 0.5, 0.8), 0.03)
    elif t == "bench":
        col = _c(p, (0.6, 0.4, 0.22))
        b(n, (4, 1.2, 0.2), (X, y, 1.2), col, bevel=0.04)
        b(n + "b", (4, 0.2, 1.0), (X, y + 0.55, 1.9), col, bevel=0.04)
        for dx in (-1.7, 1.7):
            b(f"{n}l{dx}", (0.2, 1.1, 1.2), (X + dx, y, 0.6), (0.2, 0.2, 0.22, 1), bevel=0)
    elif t == "sign":
        b(n + "p", (0.2, 0.2, 3.2), (X, y, 1.6), (0.45, 0.3, 0.2, 1), bevel=0)
        b(n, (3.2, 0.2, 1.4), (X, y - 0.05, 3.2), _c(p, (0.95, 0.9, 0.75)), bevel=0.06)
        if p.get("text"):
            made.append(_text(n + "t", str(p["text"])[:18], (X, y - 0.2, 3.2), 0.45, (0.15, 0.1, 0.08, 1), emit=0))
    if rot and t not in ("grave", "fish_school"):
        for o in made:
            o.rotation_euler.z += rot


def _pattern_last_floor(fcol, spec):
    """_room names its floor "floor" (Blender adds .001 etc.); pattern the newest one."""
    floors = [o for o in bpy.data.objects if o.name.split(".")[0] == "floor"]
    if floors:
        _set_pattern(floors[-1], fcol, spec.get("floor_pattern", "planks"))


def build_custom(name, spec, ox, rng):
    if spec.get("kind", "room") == "room":
        w, back, h = (list(spec.get("size", [20, 12, 10])) + [20, 12, 10])[:3]
        fcol = tuple(spec.get("floor", [0.6, 0.45, 0.3]))[:3] + (1,)
        _room(ox, w, back, h, tuple(spec.get("wall", [0.9, 0.88, 0.82]))[:3] + (1,), fcol)
        _pattern_last_floor(fcol, spec)
        k = _LIGHT.get(spec.get("light", "bright"), 1.0)
        _area(f"{name}_l1", (ox - w * 0.2, 0, h - 0.4), 7, 650 * k)
        _area(f"{name}_l2", (ox + w * 0.2, 4, h - 0.4), 7, 500 * k)
        _area(f"{name}_fill", (ox, -14, h * 0.6), 9, 380 * k, (1.0, 0.97, 0.92)).rotation_euler = (math.radians(80), 0, 0)
    else:
        gcol = tuple(spec.get("floor", [0.33, 0.6, 0.25]))[:3] + (1,)
        if spec.get("time") == "underwater":  # everything under water reads blue-green
            gcol = tuple(c * 0.55 + w for c, w in zip(gcol[:3], (0.0, 0.18, 0.3))) + (1,)
        g = box(f"{name}_ground", (130, 220, 1), (ox, 60, -0.5), gcol, bevel=0)
        greenish = gcol[1] > gcol[0] * 1.15 and gcol[1] > gcol[2] * 1.15
        _set_pattern(g, gcol, spec.get("floor_pattern", "grass" if greenish else ""))
        if spec.get("time", "night") == "night":
            if spec.get("moon", True):  # "moon": false when the story builds its own moon
                _moon(ox)
            _stars(ox, rng, 80)
        elif spec.get("time") == "underwater":
            for k in range(8):
                _piece(f"{name}_auto_fish{k}", {"type": "fish_school", "at": [rng.uniform(-40, 40), rng.uniform(20, 70),
                       rng.uniform(8, 25)], "count": 25, "size": 3, "rot": rng.uniform(-30, 30)}, ox, rng)
        elif spec.get("time") == "day":
            for k in range(6):
                _cloud(f"{name}{k}", ox + rng.uniform(-100, 100), rng.uniform(140, 190), rng.uniform(35, 65), 1.6, rng)
    for i, p in enumerate(spec.get("pieces", [])):
        _build_piece(f"{name}_{i}", p, ox, rng)
    if spec.get("kind", "room") != "room" and spec.get("dressing", True):
        street_dressing(ox, rng, f"{name}dr", road_y=spec.get("road_y", -5.5), curb_y=-2.2,
                        night=spec.get("time", "night") == "night", snow=spec.get("backdrop") == "snow")
    if spec.get("kind", "room") != "room":
        c = spec.get("crowd", 24)   # passers-by on the sidewalk behind the actors; "crowd": 0 for empty places
        if isinstance(c, dict):
            crowd(ox, rng, c.get("count", 24), tuple(c.get("x", (-48, 48))), tuple(c.get("y", (2.6, 3.9))), f"{name}cr")
            for k, ry in enumerate(c.get("rows", [])):   # more people on back streets (seen from above)
                crowd(ox, rng, c.get("row_count", 10), tuple(c.get("x", (-48, 48))), (ry - 1, ry + 1), f"{name}cr{k}")
        elif c:
            crowd(ox, rng, int(c), tag=f"{name}cr")
    # outdoor story sets sit in a big town: rows of houses behind them (Jeremy 17.12.2026: "grössere Stadt").
    # "backdrop": false for places outside any town (open sea, space, the edge of a globe), "snow" for winter.
    bd = spec.get("backdrop", True)
    if spec.get("kind", "room") != "room" and bd:
        far = max([float((p.get("at") or [0, 0])[1]) for p in spec.get("pieces", []) if p.get("type") != "group"] + [10])
        _town_backdrop(ox, rng, y0=min(far, 40) + 14, rows=2, snow=(bd == "snow"),
                       night=spec.get("time", "night") == "night", tag=f"{name}_bd",
                       lights=[NEON[0], NEON[4], NEON[3], NEON[1]] if bd == "snow" else None)


# ---------------------------------------------------------------- story-driven pieces
# Any piece may carry
#   "show": [from_line, to_line]       visible only during these lines (index into "lines"; null = open end)
#   "keys": [{"line": n, "at": [x,y,z], "rot": deg, "dur": s, "t": 0..1}]
#                                      at the start of line n (+ t of the line) it moves/turns to this pose
#                                      over dur seconds (0 = jump). "at" is relative to the set like "at".
# "group" pieces combine parts that move together: {"type": "group", "at": [x,y,z], "rot": deg,
#   "parts": [pieces with "at" relative to the group]}; "snowman" (scale, hat, scarf, face: false) is built in.
ANIM = []  # (pivot empty, objects, spec, set x offset)


def _new_objects(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def _snowman_parts(p):
    s = p.get("scale", 1.0)
    W = [0.96, 0.97, 1.0]
    parts = [{"type": "sphere", "r": 1.1 * s, "at": [0, 0, 1.0 * s], "color": W},
             {"type": "sphere", "r": 0.8 * s, "at": [0, 0, 2.55 * s], "color": W},
             {"type": "sphere", "r": 0.58 * s, "at": [0, 0, 3.65 * s], "color": W}]
    if p.get("face", True):
        parts += [{"type": "sphere", "r": 0.09 * s, "at": [sx * 0.2 * s, -0.52 * s, 3.8 * s], "color": [0.03, 0.03, 0.03]}
                  for sx in (-1, 1)]
        parts += [{"type": "box", "size": [0.14 * s, 0.6 * s, 0.14 * s], "at": [0, -0.75 * s, 3.62 * s],
                   "color": [1.0, 0.5, 0.05]}]
        parts += [{"type": "sphere", "r": 0.07 * s, "at": [0, -0.78 * s, z * s], "color": [0.03, 0.03, 0.03]}
                  for z in (2.3, 2.6, 2.9)]
    if p.get("scarf", True):
        parts += [{"type": "box", "size": [1.4 * s, 1.3 * s, 0.25 * s], "at": [0, 0, 3.1 * s],
                   "color": p.get("scarf") if isinstance(p.get("scarf"), list) else [0.85, 0.15, 0.15]}]
    if p.get("hat"):
        parts += [{"type": "cylinder", "r": 0.45 * s, "h": 0.7 * s, "at": [0, 0, 4.45 * s], "color": [0.05, 0.05, 0.06]},
                  {"type": "cylinder", "r": 0.7 * s, "h": 0.08 * s, "at": [0, 0, 4.12 * s], "color": [0.05, 0.05, 0.06]}]
    for sx in (-1, 1):  # stick arms
        parts += [{"type": "box", "size": [1.3 * s, 0.1 * s, 0.1 * s], "at": [sx * 1.3 * s, 0, 2.8 * s],
                   "color": [0.4, 0.25, 0.12], "rot": 0}]
    return parts


def _build_piece(name, p, ox, rng):
    t = p.get("type")
    if t not in PIECE_TYPES:
        return []
    x, y, z = (list(p.get("at", [0, 0, 0])) + [0, 0, 0])[:3]
    if t in ("group", "snowman"):
        parts = p.get("parts", []) if t == "group" else _snowman_parts(p)
        objs = _new_objects(lambda: [_piece(f"{name}_{k}", q, 0, rng) for k, q in enumerate(parts)
                                     if q.get("type") in PIECE_TYPES and q.get("type") not in ("group", "snowman")])
        pivot = bpy.data.objects.new(f"{name}_pivot", None)
        bpy.context.collection.objects.link(pivot)
        pivot.location = (ox + x, y, z)
        pivot.rotation_euler = (0, 0, math.radians(p.get("rot", 0)))
        for o in objs:
            if o.parent is None:
                o.parent = pivot
    else:
        objs = _new_objects(lambda: _piece(name, p, ox, rng))
        pivot = None
        if p.get("keys") or p.get("show"):
            pivot = bpy.data.objects.new(f"{name}_pivot", None)
            bpy.context.collection.objects.link(pivot)
            pivot.location = (ox + x, y, z)
            for o in objs:
                if o.parent is None:
                    o.parent = pivot
                    o.location = (o.location.x - (ox + x), o.location.y - y, o.location.z - z)
    if pivot is not None and (p.get("keys") or p.get("show")):
        ANIM.append((pivot, objs, p, ox))
    return objs


def animate(line_start, line_end, fps, last_frame):
    """Key visibility and moves of story-driven pieces. line_start/line_end(i) -> seconds."""
    def fr(sec):
        return int(round(sec * fps)) + 1
    for pivot, objs, p, ox in ANIM:
        if p.get("show"):
            a, b = (list(p["show"]) + [None, None])[:2]
            on_f = fr(line_start(a)) if a is not None else 1
            off_f = fr(line_end(b)) if b is not None else None
            keys = [(1, on_f > 1)]
            if on_f > 1:
                keys.append((on_f, False))
            if off_f and off_f <= last_frame:
                keys.append((off_f, True))
            for o in objs:
                for f, hidden in keys:
                    o.hide_render = hidden
                    o.keyframe_insert("hide_render", frame=f)
        loc = tuple(pivot.location)
        rz = pivot.rotation_euler.z
        pivot.keyframe_insert("location", frame=1)
        pivot.keyframe_insert("rotation_euler", frame=1)
        for k in sorted(p.get("keys", []), key=lambda k: (k.get("line", 0), k.get("t", 0))):
            ln = k.get("line", 0)
            t0 = line_start(ln) + k.get("t", 0) * (line_end(ln) - line_start(ln))
            f0 = fr(t0)
            f1 = f0 + max(0, int(round(k.get("dur", 0) * fps)))
            pivot.location = loc
            pivot.rotation_euler = (0, 0, rz)
            pivot.keyframe_insert("location", frame=max(1, f0 - (1 if f1 == f0 else 0)))
            pivot.keyframe_insert("rotation_euler", frame=max(1, f0 - (1 if f1 == f0 else 0)))
            if "at" in k:
                kx, ky, kz = (list(k["at"]) + [0, 0, 0])[:3]
                loc = (ox + kx, ky, kz)
            if "rot" in k:
                rz = math.radians(k["rot"])
            pivot.location = loc
            pivot.rotation_euler = (0, 0, rz)
            pivot.keyframe_insert("location", frame=f1)
            pivot.keyframe_insert("rotation_euler", frame=f1)


def register_custom(custom):
    """Make the episode's custom sets known to render.py (offsets, camera limits, sky)."""
    for k, (name, spec) in enumerate(sorted((custom or {}).items())):
        SET_OFFSET[name] = 5000 + 400 * k
        if spec.get("kind", "room") == "room":
            w, back, h = (list(spec.get("size", [20, 12, 10])) + [20, 12, 10])[:3]
            ROOM_HALF_WIDTH[name] = w / 2 - 1.0
            ROOM_CEIL[name] = h
        else:
            OUTDOOR.add(name)
            SET_TIME[name] = spec.get("time", "night")
        BUILDERS[name] = (lambda nm, sp: (lambda ox, rng: build_custom(nm, sp, ox, rng)))(name, spec)


# ---------------------------------------------------------------- crowd: townspeople walking around in the background
# Jeremy 18.12.2026: "viel mehr Figuren als Statisten ... wenn der Town von oben gezeigt wird, sollen ganz viele
# andere Personen rumlaufen". Simple blocky passers-by (no lines, no faces at distance), auto-added to outdoor sets.
CROWD = []  # (root, [leg pivots], [arm pivots], spec)
_SHIRTS = [(0.85, 0.25, 0.2, 1), (0.2, 0.45, 0.85, 1), (0.95, 0.75, 0.2, 1), (0.3, 0.65, 0.35, 1), (0.6, 0.35, 0.7, 1),
           (0.95, 0.55, 0.65, 1), (0.25, 0.25, 0.28, 1), (0.95, 0.95, 0.92, 1), (0.15, 0.6, 0.65, 1), (0.8, 0.45, 0.15, 1)]
_PANTS = [(0.2, 0.25, 0.45, 1), (0.15, 0.15, 0.17, 1), (0.45, 0.35, 0.25, 1), (0.35, 0.4, 0.45, 1), (0.6, 0.55, 0.45, 1)]
_SKIN = [(0.96, 0.78, 0.62, 1), (0.85, 0.62, 0.45, 1), (0.62, 0.42, 0.28, 1), (0.42, 0.28, 0.18, 1), (0.98, 0.84, 0.7, 1)]
_HAIR = [(0.1, 0.07, 0.05, 1), (0.35, 0.2, 0.1, 1), (0.85, 0.7, 0.35, 1), (0.6, 0.6, 0.6, 1), (0.55, 0.15, 0.1, 1)]


def _pedestrian(n, x, y, rng, scale=1.0):
    root = bpy.data.objects.new(f"ped{n}", None)
    bpy.context.collection.objects.link(root)
    root.location = (x, y, 0)
    root.scale = (scale, scale, scale)
    shirt, pants, skin, hair = rng.choice(_SHIRTS), rng.choice(_PANTS), rng.choice(_SKIN), rng.choice(_HAIR)
    legs, arms = [], []
    for sx in (-1, 1):
        hip = bpy.data.objects.new(f"ped{n}hip{sx}", None)
        bpy.context.collection.objects.link(hip)
        hip.parent = root
        hip.location = (sx * 0.42, 0, 2.0)
        box(f"ped{n}leg{sx}", (0.78, 0.8, 2.0), (0, 0, -1.0), pants, hip, bevel=0.04)
        box(f"ped{n}shoe{sx}", (0.8, 1.0, 0.3), (0, -0.1, -1.9), (0.12, 0.12, 0.12, 1), hip, bevel=0.04)
        legs.append(hip)
        sh = bpy.data.objects.new(f"ped{n}sh{sx}", None)
        bpy.context.collection.objects.link(sh)
        sh.parent = root
        sh.location = (sx * 1.25, 0, 3.85)
        box(f"ped{n}arm{sx}", (0.66, 0.7, 1.9), (0, 0, -0.85), shirt, sh, bevel=0.04)
        box(f"ped{n}hand{sx}", (0.6, 0.62, 0.45), (0, 0, -1.95), skin, sh, bevel=0.05)
        arms.append(sh)
    box(f"ped{n}torso", (1.85, 0.95, 2.0), (0, 0, 3.0), shirt, root, bevel=0.05)
    box(f"ped{n}head", (1.15, 1.1, 1.15), (0, 0, 4.6), skin, root, bevel=0.12)
    box(f"ped{n}hair", (1.25, 1.2, 0.4), (0, 0.05, 5.2), hair, root, bevel=0.08)
    for sx in (-1, 1):
        box(f"ped{n}eye{sx}", (0.14, 0.05, 0.2), (sx * 0.25, -0.56, 4.68), (0.05, 0.05, 0.05, 1), root, bevel=0)
    extra = rng.random()
    if extra < 0.25:   # cap
        box(f"ped{n}cap", (1.3, 1.25, 0.3), (0, 0, 5.3), rng.choice(_SHIRTS), root, bevel=0.06)
        box(f"ped{n}visor", (1.0, 0.6, 0.1), (0, -0.85, 5.2), rng.choice(_SHIRTS), root, bevel=0.02)
    elif extra < 0.45:  # backpack
        box(f"ped{n}bag", (1.3, 0.6, 1.5), (0, 0.75, 3.1), rng.choice(_SHIRTS), root, bevel=0.1)
    elif extra < 0.55:  # long hair
        box(f"ped{n}long", (1.25, 0.4, 1.3), (0, 0.55, 4.5), hair, root, bevel=0.08)
    return root, legs, arms


def crowd(ox, rng, count=24, x_range=(-48, 48), y_range=(2.6, 3.9), tag="cr", scale=1.0):
    """Passers-by that walk back and forth along x for the whole episode (animated in animate())."""
    for k in range(count):
        x = rng.uniform(*x_range)
        y = rng.uniform(*y_range)
        root, legs, arms = _pedestrian(f"{tag}{k}", ox + x, y, rng, scale)
        CROWD.append((root, legs, arms, {"x0": ox + x_range[0], "x1": ox + x_range[1], "x": ox + x, "y": y,
                                         "v": rng.uniform(1.1, 2.0) * rng.choice((-1, 1)), "ph": rng.uniform(0, 6.3),
                                         "stop": rng.random() < 0.2}))


def animate_crowd(fps, last_frame, step=3):
    for root, legs, arms, sp in CROWD:
        x, v = sp["x"], sp["v"]
        if sp["stop"]:  # some just stand around (chatting, waiting), turned a little
            root.rotation_euler = (0, 0, math.radians(rng_angle(sp)))
            continue
        for f in range(1, last_frame + step, step):
            t = (f - 1) / fps
            # bounce between the ends of the street
            span = sp["x1"] - sp["x0"]
            pos = (x - sp["x0"] + v * t) % (2 * span)
            going = 1 if pos < span else -1
            px = sp["x0"] + (pos if pos < span else 2 * span - pos)
            dirn = going * (1 if v > 0 else -1)
            root.location = (px, sp["y"], 0)
            root.rotation_euler = (0, 0, math.radians(90 if dirn > 0 else -90))
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_euler", frame=f)
            sw = 0.55 * math.sin(2 * math.pi * 1.7 * t + sp["ph"])
            for k, leg in enumerate(legs):
                leg.rotation_euler = (sw if k == 0 else -sw, 0, 0)
                leg.keyframe_insert("rotation_euler", frame=f)
            for k, arm in enumerate(arms):
                arm.rotation_euler = (-sw * 0.8 if k == 0 else sw * 0.8, 0, 0)
                arm.keyframe_insert("rotation_euler", frame=f)


def rng_angle(sp):
    return (sp["ph"] * 57) % 360



# ---------------------------------------------------------------- street dressing: the small things that make a street real
# Jeremy 18.12.2026: "noch viel umfangreicher / detaillierter". Power poles with sagging wires and birds, hydrants,
# trash bins, mailboxes, manholes, crosswalks, a bus stop, bikes, flower beds, garden gnomes, balls, kerb puddles.
def street_dressing(ox, rng, tag, road_y=-5.5, curb_y=-2.2, night=False, snow=False):
    dark = (0.16, 0.16, 0.18, 1)
    wood = (0.42, 0.3, 0.2, 1)
    # power poles along the lawns with three wires and a few birds
    poles = list(range(-60, 61, 20))
    for k, px in enumerate(poles):
        x = ox + px + rng.uniform(-1.5, 1.5)
        box(f"{tag}pole{k}", (0.35, 0.35, 11), (x, 4.6, 5.5), wood, bevel=0.03)
        box(f"{tag}bar{k}", (3.2, 0.2, 0.25), (x, 4.6, 10.3), wood, bevel=0.02)
        for sx in (-1.3, 0, 1.3):
            box(f"{tag}ins{k}{sx}", (0.15, 0.15, 0.3), (x + sx, 4.6, 10.6), (0.85, 0.9, 0.95, 1), bevel=0)
        if k % 3 == 1:
            box(f"{tag}trafo{k}", (0.9, 0.9, 1.3), (x, 5.0, 8.4), (0.55, 0.57, 0.6, 1), bevel=0.08)
    for k in range(len(poles) - 1):
        x0, x1 = ox + poles[k], ox + poles[k + 1]
        for sx in (-1.3, 0, 1.3):
            for seg in range(4):  # sagging wire from 4 pieces
                a, b = seg / 4, (seg + 1) / 4
                z = lambda f: 10.7 - 0.9 * 4 * f * (1 - f)
                box(f"{tag}w{k}{sx}{seg}", ((x1 - x0) / 4 + 0.05, 0.04, 0.04),
                    (x0 + (a + b) / 2 * (x1 - x0) + sx * 0.0, 4.6 + sx * 0.08, (z(a) + z(b)) / 2), dark, bevel=0)
        if rng.random() < 0.6:  # birds on the middle wire
            for j in range(rng.randint(2, 4)):
                f = rng.uniform(0.2, 0.8)
                bx = x0 + f * (x1 - x0)
                bz = 10.7 - 0.9 * 4 * f * (1 - f) + 0.2
                box(f"{tag}bird{k}{j}", (0.35, 0.22, 0.3), (bx, 4.6, bz), (0.12, 0.12, 0.14, 1), bevel=0.08)
                box(f"{tag}birdh{k}{j}", (0.18, 0.18, 0.18), (bx + 0.18, 4.6, bz + 0.2), (0.12, 0.12, 0.14, 1), bevel=0.05)
    # road: manholes, crosswalks, a puddle or two, drain grates at the curb
    for k, mx in enumerate((-45, -12, 21, 50)):
        _cylinder(f"{tag}mh{k}", 0.75, 0.04, (ox + mx + rng.uniform(-3, 3), road_y + rng.uniform(-1.5, 1.5), 0.08),
                  (0, 0, 0), (0.2, 0.2, 0.22, 1), None)
    for cx in (-36, 36):
        for j in range(6):
            box(f"{tag}zebra{cx}{j}", (0.7, 5.6, 0.05), (ox + cx - 2.5 + j * 1.0, road_y, 0.07), (0.95, 0.95, 0.95, 1), bevel=0)
    for k in range(6):
        box(f"{tag}grate{k}", (1.0, 0.45, 0.04), (ox + rng.uniform(-55, 55), curb_y - 0.4, 0.07), (0.1, 0.1, 0.1, 1), bevel=0)
    # sidewalk / lawn edge props (kept out of the middle x -10..10 where the actors usually stand)
    def spot(lo=12, hi=58):
        return ox + rng.choice((-1, 1)) * rng.uniform(lo, hi)
    for k in range(3):  # hydrants
        x = spot()
        _cylinder(f"{tag}hyd{k}", 0.32, 1.0, (x, 1.2, 0.5), (0, 0, 0), (0.85, 0.15, 0.12, 1), None)
        _cylinder(f"{tag}hydt{k}", 0.22, 0.3, (x, 1.2, 1.1), (0, 0, 0), (0.85, 0.15, 0.12, 1), None)
        box(f"{tag}hydn{k}", (0.8, 0.2, 0.2), (x, 1.2, 0.7), (0.75, 0.12, 0.1, 1), bevel=0.04)
    for k in range(5):  # trash bins in pairs
        x = spot()
        for j, col in enumerate(((0.2, 0.45, 0.25, 1), (0.2, 0.3, 0.6, 1))):
            box(f"{tag}bin{k}{j}", (0.9, 0.9, 1.4), (x + j * 1.05, 2.6, 0.7), col, bevel=0.06)
            box(f"{tag}lid{k}{j}", (1.0, 1.0, 0.12), (x + j * 1.05, 2.6, 1.46), tuple(c * 0.8 for c in col[:3]) + (1,), bevel=0.04)
    for k in range(4):  # bikes leaning on fences / lawns
        x = spot()
        col = rng.choice(_SHIRTS)
        for sx in (-0.9, 0.9):
            _cylinder(f"{tag}wheel{k}{sx}", 0.6, 0.12, (x + sx, 3.2, 0.6), (math.radians(90), 0, 0), (0.08, 0.08, 0.08, 1), None)
        box(f"{tag}frame{k}", (1.9, 0.12, 0.14), (x, 3.2, 1.0), col, bevel=0)
        box(f"{tag}seat{k}", (0.5, 0.25, 0.12), (x - 0.5, 3.2, 1.45), dark, bevel=0.03)
        box(f"{tag}bars{k}", (0.12, 0.8, 0.12), (x + 0.8, 3.2, 1.55), dark, bevel=0)
    for k in range(10):  # flower beds along the lawns
        x = spot(6, 60)
        for j in range(rng.randint(4, 7)):
            c = rng.choice(((1.0, 0.35, 0.4, 1), (1.0, 0.85, 0.2, 1), (0.95, 0.95, 1.0, 1), (0.7, 0.4, 0.9, 1), (1.0, 0.55, 0.15, 1)))
            fx, fy = x + rng.uniform(-1.2, 1.2), 3.6 + rng.uniform(-0.4, 0.4)
            box(f"{tag}stem{k}{j}", (0.06, 0.06, 0.5), (fx, fy, 0.25), (0.2, 0.5, 0.2, 1), bevel=0)
            box(f"{tag}fl{k}{j}", (0.3, 0.3, 0.2), (fx, fy, 0.55), c, bevel=0.06)
    for k in range(4):  # garden gnomes and balls: tiny bits of life
        x = spot(6, 55)
        if k % 2:
            box(f"{tag}gn{k}", (0.4, 0.35, 0.6), (x, 4.2, 0.3), (0.2, 0.35, 0.7, 1), bevel=0.06)
            box(f"{tag}gnh{k}", (0.3, 0.3, 0.3), (x, 4.2, 0.75), (0.96, 0.8, 0.65, 1), bevel=0.05)
            box(f"{tag}gnc{k}", (0.32, 0.32, 0.4), (x, 4.2, 1.05), (0.85, 0.15, 0.15, 1), bevel=0.04)
        else:
            _cylinder(f"{tag}ball{k}", 0.35, 0.7, (x, 3.9, 0.35), (0, 0, 0), rng.choice(_SHIRTS), None)
    # bus stop with a bench and timetable
    bx = ox + rng.choice((-1, 1)) * rng.uniform(25, 45)
    box(f"{tag}bsroof", (5, 2.2, 0.2), (bx, 2.2, 3.6), (0.3, 0.32, 0.36, 1), bevel=0.03)
    for sx in (-2.3, 2.3):
        box(f"{tag}bspost{sx}", (0.15, 0.15, 3.6), (bx + sx, 2.9, 1.8), (0.3, 0.32, 0.36, 1), bevel=0)
    box(f"{tag}bsglass", (4.6, 0.08, 2.6), (bx, 3.2, 1.9), (0.75, 0.85, 0.95, 1), bevel=0)
    box(f"{tag}bsbench", (3.4, 0.8, 0.2), (bx, 2.6, 1.0), wood, bevel=0.03)
    box(f"{tag}bssign", (0.9, 0.1, 0.9), (bx + 2.9, 1.8, 3.4), (0.2, 0.4, 0.8, 1), bevel=0.02)
    box(f"{tag}bssp", (0.12, 0.12, 3.0), (bx + 2.9, 1.85, 1.5), (0.5, 0.5, 0.52, 1), bevel=0)
    if night:
        _point(f"{tag}bslight", (bx, 2.2, 3.3), 250, (0.9, 0.95, 1.0))
    if snow:  # snow caps on bins and the bus stop
        box(f"{tag}bssnow", (5.1, 2.3, 0.25), (bx, 2.2, 3.8), (0.95, 0.96, 1.0, 1), bevel=0.1)
