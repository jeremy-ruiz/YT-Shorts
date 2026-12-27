"""Brickhollow sets (backgrounds). Characters stand around y=0 facing -Y (towards camera)."""
import math
import random

import bpy

import bmesh
from mathutils import Matrix

import figure
import props3d as P
import worlds as W
import worlds2 as W2
import worlds3 as W3
import worlds4 as W4
import worlds5 as W5
import worlds6 as W6
import characters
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
    """Old call sites: a house centred at (x, y)."""
    _suburb_house("h", x, y, rng, wall=wall, roof=roof, **kw)


def _tree(x, y, s):
    P.tree(x, y, random.Random(int(x * 31 + y)), s)


def _clock_tower(x, y, hour=11.9, s=1.0, snow=False):
    """The landmark of Brickhollow (also a story piece, see "clock_tower")."""
    return P.clock_tower(x, y, s, hour, snow)


def _town_backdrop(ox, rng, y0=32, rows=2, snow=False, night=False, lights=None, tag="bk", tower=True):
    """Rows of houses, back streets, trees and a landmark behind a set, so wide and drone shots show a
    big, detailed town instead of a few houses on empty ground (Jeremy 17.12.2026)."""
    street = (0.70, 0.74, 0.82, 1) if snow else (0.085, 0.085, 0.095, 1)
    pool = {}
    for r in range(rows):
        y = y0 + r * 40
        box(f"{tag}road{r}", (190, 11, 0.06), (ox, y - 16, 0.03), street, bevel=0)
        box(f"{tag}walk{r}", (190, 5.2, 0.1), (ox, y - 8.7, 0.0), (0.55, 0.55, 0.53, 1), bevel=0)
        crowd(ox, rng, 10, (-70, 70), (y - 9.8, y - 7.6), tag=f"{tag}cr{r}", stand_y=y - 6.2)   # people on the back streets too
        x, n = -92 + rng.uniform(0, 6), 0
        while x < 88:
            k = rng.randrange(7)   # seven house designs per episode for the far rows
            if k not in pool:
                o, w = P.house(0, 0, rng, detail=False, snow=snow, lit=night, width=rng.uniform(16, 19),
                               lights=XMAS if lights and k % 3 else None)
                pool[k] = (o.data, w)
                bpy.data.objects.remove(o)
            me, w = pool[k]
            P.put(me, f"{tag}h{r}_{n}", (ox + x + w / 2, y, 0))
            tx = ox + x + w + 2.0
            if snow:
                P.pine(tx, y + rng.uniform(0, 5), rng, rng.uniform(0.9, 1.4), True)
            elif rng.random() < 0.8:
                P.tree(tx, y + rng.uniform(0, 5), rng, rng.uniform(0.9, 1.3))
            x += w + rng.uniform(3.4, 5.0)
            n += 1
        for k in range(5):  # lamps along the back street
            P.lamp(ox - 72 + k * 36 + rng.uniform(-4, 4), y - 10, on=night)
        for k in range(rng.randint(2, 4)):
            P.car(ox + rng.uniform(-60, 60), y - 13.2, rng)
    # the near side of town (only seen from high cameras, which all stand in front of y = -22)
    for k in range(16):
        fx, fy = ox + rng.uniform(-62, 62), rng.uniform(-52, -30)
        if snow:
            P.pine(fx, fy, rng, rng.uniform(0.8, 1.2), True)
        else:
            P.tree(fx, fy, rng, rng.uniform(0.7, 1.0))
    box(f"{tag}fpath", (190, 5, 0.05), (ox, -40, 0.03), (0.75, 0.72, 0.66, 1) if not snow else (0.72, 0.76, 0.84, 1), bevel=0)
    ly = y0 + rows * 40 + 4
    if tower:
        _clock_tower(ox + rng.choice((-1, 1)) * rng.uniform(18, 32), ly, snow=snow)
    for k in range(6):   # hills on the horizon
        hc = (0.80, 0.85, 0.95, 1) if snow else rng.choice([(0.07, 0.20, 0.05, 1), (0.09, 0.24, 0.06, 1)])
        o = _sphere(f"{tag}hill{k}", rng.uniform(32, 48), (ox - 120 + k * 48 + rng.uniform(-8, 8), ly + 70, -12), hc, segs=28)
        o.scale = (1.6, 1.0, 0.7)
        for pl in o.data.polygons:
            pl.use_smooth = True


def _street_lamp(x, y, color=(1.0, 0.8, 0.5)):
    P.lamp(x, y, on=True, color=(1.0, 0.70, 0.36))
    _point(f"lamp{x}_{y}", (x, y - 1.2, 9.2), 1500, color)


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
    def take(o, at=(0, 0, 0)):
        o.parent, o.location = root, at
    if name == "bike":
        take(P.bike(0, 0, (0.6, 0.04, 0.05)))
    elif name == "donut":   # held or lying: pink glaze with sprinkles
        g = P.Geo()
        P.donut(g, (0, 0, 0.12), 0)
        take(P.put(g, "donut", (0, 0, 0), 0, 1.5))
    elif name == "cup":
        g = P.Geo()
        P.cup(g, (0, 0, 0), (0.6, 0.03, 0.04), 1.3)
        take(P.put(g, "cup", (0, 0, 0)))
    elif name == "party_hat":
        take(P.party_hat(0, 0, 0))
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
        take(P.table(0, 0, size=(3.4, 2.0)))
    elif name == "chair":
        take(P.chair(0, 0))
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
ROOM_HALF_WIDTH = {"hallway": 4.6, "classroom": 12.0, "bedroom": 9.5, "cafeteria": 11.5, "gym": 13.0,
                   "basement": 5.5, "train": 3.6}
# indoor sets: ceiling height and front wall (y); cameras stay inside
ROOM_CEIL = {"hallway": 11, "classroom": 11, "bedroom": 11, "cafeteria": 11, "gym": 14, "basement": 8, "train": 7.5}
ROOM_FRONT = -24
# Every set lives at its own x offset (grounds up to 298 wide, or they shine through each other), so one episode can cut between many of them.
SET_OFFSET = {"town": 0, "park": 4200, "hallway": 300, "classroom": 600, "bedroom": 900, "rooftop": 1200,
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
    P.table(x, y, size=(3.6, 2.0), col=tuple(c * 0.55 for c in rgba[:3]))
    if chair:
        P.chair(x, y + 1.9)


def build_hallway(ox, rng=None):
    """School corridor: lockers with vents and dials, noticeboards, doors, trophy case, fountain, ceiling grid."""
    rng = rng or random.Random(0)
    _room(ox, 13, 38, 11, rng.choice(WALLS), (0.42, 0.41, 0.38, 1))
    _pattern_last_floor((0.42, 0.41, 0.38, 1), {"floor_pattern": "tiles"})
    P.trim(ox, 13, 38, 11, side_only=True)
    cols = [c[:3] for c in rng.choice([[(0.03, 0.12, 0.42), (0.45, 0.04, 0.05)], [(0.03, 0.24, 0.14), (0.62, 0.36, 0.03)],
                                       [(0.14, 0.05, 0.30), (0.05, 0.05, 0.06)]])]
    for sx in (-1, 1):
        for a, b in ((-12, 5), (10, 22), (27, 37)):
            P.lockers(ox + sx * 5.85, a, b, sx, cols)
        for y in (7.5, 24.5):
            P.side_door(ox + sx * 6.45, y, sx, rng)
        for y in (0, 16):
            P.noticeboard(ox + sx * 6.45, y, 9.4, sx, rng)
    P.banner(ox, 12, 10.6, "GO HOLLOWS!")
    P.exit_doors(ox, 37.9)
    for k in range(5):   # paper on the floor, a lost glove, a ball
        o = box(f"paper{k}", (0.7, 0.9, 0.02), (ox + rng.uniform(-3, 3), rng.uniform(4, 30), 0.02), (0.8, 0.8, 0.78, 1), bevel=0)
        o.rotation_euler = (0, 0, rng.uniform(0, 3))
    for y in range(-14, 36, 7):
        P.ceiling_lamp(ox, y, 10.95)
    # few big lights render much faster on CPU than one light per ceiling lamp
    for y in (-10, 6, 24):
        _area(f"hall_light{y}", (ox, y, 10.4), 6.0, 1000)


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


def _clock(name, x, y, z, r=0.9, hour=10.2):
    P.clock(x, y - 0.1, z, r, hour)


BOARD_TEXT = ["A B C\n1 + 1 = ?", "2x + 3 = 11\nx = ?", "TEST FRIDAY!\nch. 4-6", "H2O + CO2\n= ?",
              "The Water Cycle", "Homework:\np. 112 #1-9"]


def _school_desk(n, x, y, rng):
    P.school_desk(x, y, rng)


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
    P.table(ox + 8, 8.0, size=(5.4, 2.4), h=2.8)
    P.chair(ox + 8, 10.0)
    P.desk_stuff(ox + 7.4, 8.0, 2.8, rng).rotation_euler = (0, 0, math.pi)
    P.trim(ox, 26, 12, 11)
    P.plant(ox + 11.6, 10.6, rng)
    P.shelf(ox - 11.6, 11.2, rng, w=2.6, h=6.5)
    _sphere("apple", 0.28, (ox + 9.9, 7.6, 3.05), (0.85, 0.1, 0.1, 1))
    for k, x in enumerate((-6, 0, 6)):
        P.ceiling_lamp(ox + x, 1, 10.95)
    _area("class_light1", (ox - 4, 0, 10.6), 8.0, 520)
    _area("class_light2", (ox + 6, 4, 10.6), 8.0, 420)
    _area("class_fill", (ox, -14, 6), 10.0, 380, (1.0, 0.97, 0.92)).rotation_euler = (math.radians(80), 0, 0)


def build_bedroom(ox, rng=None):
    """A teenager's room: bed, desk with laptop, shelves, posters, string lights, window with a street view."""
    rng = rng or random.Random(0)
    wall = rng.choice([(0.10, 0.15, 0.30, 1), (0.20, 0.10, 0.22, 1), (0.06, 0.20, 0.19, 1), (0.24, 0.17, 0.11, 1)])
    _room(ox, 22, 10, 11, wall, (0.30, 0.17, 0.09, 1))
    _pattern_last_floor((0.30, 0.17, 0.09, 1), {"floor_pattern": "planks"})
    P.trim(ox, 22, 10, 11)
    P.bed(ox + 5.6, 7.2, rng, col=rng.choice([(0.04, 0.12, 0.42), (0.30, 0.05, 0.08), (0.05, 0.22, 0.20)]))
    P.nightstand(ox + 0.4, 8.6, rng)
    _point("bed_lamp", (ox + 0.1, 7.4, 4.6), 420, (1.0, 0.66, 0.36))
    P.night_window(ox - 5.2, 9.9, 6.0, 4.6, 4.4, rng)
    _area("moon", (ox - 5.2, 8.4, 6.0), 4, 420, (0.55, 0.65, 1.0)).rotation_euler = (math.radians(-90), 0, 0)
    P.shelf(ox - 9.6, 8.9, rng, w=2.6, h=8.4)
    P.table(ox - 8.4, 3.0, size=(5.0, 2.4), rot=math.radians(90))
    P.desk_stuff(ox - 8.4, 3.0, 2.7, rng)
    P.chair(ox - 6.4, 3.0, math.radians(-100), (0.45, 0.05, 0.05))
    P.rug(ox + 0.2, 1.6, 9.5, 5.5, rng.choice([(0.45, 0.08, 0.06), (0.06, 0.16, 0.38), (0.45, 0.27, 0.07)]))
    P.frame(ox + 3.4, 9.93, 7.0, 2.5, 3.4, rng, kind="rocket")
    P.frame(ox + 6.6, 9.93, 7.4, 2.6, 2.0, rng, kind="planet")
    P.frame(ox + 9.2, 9.93, 6.8, 1.7, 2.3, rng, kind="stripes")
    P.wire((ox - 10.9, 9.8, 10.2), (ox + 0.3, 9.8, 10.2), 0.9, bulbs=[(1, .6, .25)], glow=6)
    P.wire((ox + 0.3, 9.8, 10.2), (ox + 10.9, 9.8, 10.2), 0.9, bulbs=[(1, .6, .25)], glow=6)
    P.floor_clutter(ox, rng)
    P.plant(ox + 10.0, 3.6, rng)
    _area("fill", (ox, -6, 8.5), 7.0, 620, (0.75, 0.78, 1.0))
    _area("face_fill", (ox + 2, -5, 6.5), 5.0, 420, (1.0, 0.92, 0.82))  # keeps faces readable in close-ups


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


def _moon(ox, loc=(-25, 140, 55), r=5):
    _sphere("moon_disc", r, (ox + loc[0], loc[1], loc[2]), (0.95, 0.95, 1.0, 1), emit=4, segs=24)


def _stars(ox, rng, n=120):
    for i in range(n):
        _sphere(f"star{i}", rng.uniform(0.15, 0.35),
                (ox + rng.uniform(-160, 160), rng.uniform(150, 200), rng.uniform(25, 120)),
                (1, 1, 1, 1), emit=rng.uniform(3, 8), segs=4)


def build_snow_town(ox, rng):
    snow = (0.92, 0.95, 1.0, 1)
    box("snow_ground", (298, 420, 1), (ox, 40, -0.5), snow, bevel=0)
    _set_pattern(bpy.data.objects["snow_ground"], snow, "snow")
    box("snow_path", (130, 5, 0.06), (ox, 0.5, 0.02), (0.75, 0.78, 0.85, 1), bevel=0)
    walls = [(0.75, 0.25, 0.2, 1), (0.35, 0.5, 0.7, 1), (0.9, 0.8, 0.6, 1), (0.3, 0.55, 0.35, 1)]
    cols = [NEON[0], NEON[4], NEON[3], NEON[1]]
    for i, x in enumerate((-66, -44, -22, 0, 22, 44, 66)):
        _house(ox + x, 21, 0, 0, rng.choice(walls), snow, rng, lights=cols, lit=True)
    _town_backdrop(ox, rng, y0=58, rows=2, snow=True, night=True, lights=cols, tag="sb")
    street_dressing(ox, rng, "snowdr", road_y=-8.5, night=True, snow=True)
    P.fir(ox + rng.choice((-1, 1)) * 5.5, 12, 0.9)
    _point("tree_glow", (ox, 6, 5), 700, (1.0, 0.7, 0.4))
    P.snowman(ox + rng.choice((-1, 1)) * 8.5, 5, rng)
    for k in range(5):
        P.heap(ox + rng.choice((-1, 1)) * rng.uniform(7, 40), rng.uniform(4.5, 6.5), rng, rng.uniform(0.8, 1.4))
    for k, x in enumerate((-15, 16)):
        P.stall(ox + x, 9.5, rng, ("cocoa", "donuts")[k])
        _point(f"stall{k}", (ox + x, 7.6, 6.6), 380, (1.0, 0.72, 0.42))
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


BUILDERS = {"hallway": build_hallway, "classroom": build_classroom, "bedroom": build_bedroom, "snow_town": build_snow_town}   # the others: places.py

# Sky and sun for outdoor shots: (horizon, zenith, sky strength, sun energy, sun colour, sun rotation deg)
LOOKS = {
    "day": ((0.62, 0.80, 1.0), (0.18, 0.48, 1.0), 1.0, 3.0, (1.0, 0.96, 0.9), (42, 0, -32)),
    "sunset": ((1.0, 0.55, 0.28), (0.30, 0.22, 0.55), 1.0, 2.6, (1.0, 0.62, 0.35), (76, 0, -55)),
    "dusk": ((0.60, 0.38, 0.60), (0.06, 0.08, 0.28), 0.9, 0.9, (0.85, 0.6, 0.9), (70, 0, 30)),
    "night": ((0.05, 0.07, 0.18), (0.005, 0.01, 0.04), 0.8, 0.35, (0.55, 0.65, 1.0), (55, 0, 20)),
    "abyss": ((0.010, 0.014, 0.030), (0.001, 0.002, 0.006), 1.0, 0.16, (0.55, 0.68, 1.0), (40, 0, 25)),   # black above, no star
    "void": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0, 0.0, (1.0, 1.0, 1.0), (40, 0, 25)),   # nothing at all, only what glows
    "fog": ((0.52, 0.60, 0.68), (0.40, 0.48, 0.58), 0.75, 0.5, (0.85, 0.92, 1.0), (40, 0, 20)),   # inside a white night fog
    "eclipse": ((0.62, 0.27, 0.13), (0.012, 0.022, 0.10), 0.75, 0.55, (0.95, 0.72, 0.55), (62, 0, 176)),   # dusk all around, dark above, light from behind the crowd's view
    "lostrain": ((0.72, 0.30, 0.52), (0.13, 0.05, 0.26), 0.95, 2.3, (1.0, 0.72, 0.56), (52, 0, -38)),   # purple storm light over the desert (ep34)
    "deepsea": ((0.012, 0.10, 0.19), (0.0, 0.015, 0.07), 1.0, 0.9, (0.55, 0.85, 1.0), (22, 0, 12)),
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


def figure_lights(meshes):
    """A soft key from the camera side and a rim from behind that light ONLY the figures (light linking), so faces
    stay readable at night and in dark rooms while the place around them stays dark."""
    col = bpy.data.collections.new("figures")
    for o in meshes:
        col.objects.link(o)
    out = []
    for name, rot, rgb, share in (("fig_key", (58, 0, -28), (1.0, 0.90, 0.80), 1.0), ("fig_rim", (-52, 0, 32), (0.70, 0.82, 1.0), 1.5)):
        d = bpy.data.lights.new(name, "SUN")
        d.color, d.angle, d.use_shadow = rgb, math.radians(20), False
        o = bpy.data.objects.new(name, d)
        o.rotation_euler = tuple(math.radians(v) for v in rot)
        bpy.context.collection.objects.link(o)
        o.light_linking.receiver_collection = col
        out.append((d, share))
    return out


FIGURE_LIGHT = {"day": 0.25, "sunset": 0.5, "dusk": 0.8, "night": 1.15, "abyss": 1.3, "void": 0.7, "eclipse": 0.75, "fog": 0.7, "lostrain": 0.6, "deepsea": 0.5, "underwater": 0.4,   # outdoors
                "bright": 0.2, "dim": 0.75, "dark": 0.85}                                      # rooms


def key_figure_lights(lights, set_name, look, frame):
    k = FIGURE_LIGHT.get(look if set_name in OUTDOOR else ROOM_LIGHT.get(set_name, "bright"), 0.3)
    for d, share in lights:
        d.energy = k * share
        d.keyframe_insert("energy", frame=frame)


ROOM_LIGHT = {"bedroom": "dim", "basement": "dark", "train": "dim", "cafeteria": "bright"}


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
            places.park(ox, rng, night="night" in looks)
        else:
            BUILDERS[name](ox, rng)
        if name in ("town", "park", "snow_town", "neon_street", "beach") and name not in places.EMPTY:
            lane = {"park": (2.5, 4.7), "neon_street": (3.0, 5.2), "beach": (14.0, 16.0)}.get(name, (2.4, 4.6))
            crowd(ox, random.Random(f"{seed}-{name}-crowd"), 22, y_range=lane, tag=f"{name}cr")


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
XMAS = [(.9, .04, .04), (.03, .55, .08), (.95, .5, .03), (.05, .25, .9)]


def _window(x, y, z, w, h, n, lit=False):
    g = P.Geo()
    P.window(g, 0, 0, 0, w, h, lit=lit, cols=2 if w < 3 else 3)
    return P.put(g, f"win{n}", (x, y, z))


def _suburb_house(n, x, y, rng, wall=None, roof=None, detail=True, lights=None, lit=False, snow=False, width=None):
    """A detailed house whose front wall is at y (faces -Y); 17-21 wide, 14 deep, door height 6.4 (figure scale)."""
    snow = snow or (roof is not None and min(roof[:3]) > 0.85)
    return P.house(x, y, rng, detail=detail, lights=lights and [c[:3] for c in lights], lit=lit, snow=snow, wall=wall, roof=roof, width=width)


def _round_tree(n, x, y, s, rng):
    P.tree(x, y, rng, s)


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


def _car(n, x, y, rng, face=0, color=None):
    P.car(x, y, rng, face, color=color)


def build_suburb(ox, rng, night=False):
    """Suburban street: characters stand on the sidewalk (y≈0), houses behind, road in front."""
    g = box("sub_ground", (240, 260, 1), (ox, 70, -0.5), (0.33, 0.64, 0.24, 1), bevel=0)
    _set_pattern(g, (0.12, 0.30, 0.07, 1), "grass")
    walk = P.Geo()
    for k in range(-48, 49):   # paving slabs with real joints
        for j in range(4):
            v = 0.42 + 0.05 * ((k * 7 + j * 3) % 5) / 4
            walk.rbox((1.94, 1.74, 0.2), (k * 2, -0.5 + j * 1.8, 0.05), P.mat((v, v, v * 0.97)), 0.04, seg=1)
    for k in range(-24, 25):
        walk.rbox((3.94, 0.5, 0.36), (k * 4, -1.75, 0.08), P.mat((0.5, 0.5, 0.49)), 0.06, seg=2)
    P.put(walk, "sidewalk", (ox, 0, 0))
    road = box("sub_road", (190, 13, 0.06), (ox, -8.5, 0.0), (0.075, 0.075, 0.085, 1), bevel=0)
    road.data.materials[0] = material((0.075, 0.075, 0.085, 1), 0.85)
    for k in range(-20, 21):
        box(f"dash{k}", (2.6, 0.26, 0.08), (ox + k * 4.8, -8.5, 0.02), (0.8, 0.8, 0.78, 1), bevel=0)
    x, n = -84, 0
    while x < 80:
        o, w = _suburb_house(n, ox + x + 10, rng.uniform(13.5, 15), rng, lit=night)
        if rng.random() < 0.8:
            P.fence(ox + x + 10 + rng.choice((-1, 1)) * w * 0.3, 8.0, w * 0.36)
        P.tree(ox + x + 22, rng.uniform(7.0, 10.0), rng, rng.uniform(0.9, 1.15))
        x += 24
        n += 1
    for k, lx in enumerate((-66, -42, -18, 18, 42, 66)):
        P.lamp(ox + lx, 6.2, on=night)
        TAKEN.append((ox + lx, 6.2, 0.6))
        if night:
            _point(f"sllight{k}", (ox + lx, 4.9, 9.0), 1800, (1.0, 0.8, 0.55))
    for k in range(5):  # parked cars at the kerb
        P.car(ox + rng.choice((-1, 1)) * (16 + k * 11 + rng.uniform(-2, 2)), -4.6, rng)
    for k in range(9):
        _cloud(k, ox + rng.uniform(-110, 110), rng.uniform(170, 210), rng.uniform(55, 95), rng.uniform(1.4, 2.4), rng)
    _town_backdrop(ox, rng, y0=52, rows=2, night=night, tag="subbd")
    street_dressing(ox, rng, "subdr", road_y=-8.5, curb_y=-1.9, night=night)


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
#     "establish": [[0, [x,y,z], [aim], lens], …]   # own path for the camera "establish" (cliff town, bubble …)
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
#   look v5: window (w, h, lit; "view": "night" = seen from inside, with curtains) · clock (r, hour) · chair · stool ·
#   nightstand · grandfather_clock (hour) · workbench · desk_stuff (z = table top) · plant · rug (size) · frame (w, h, kind:
#   hills/rocket/planet/stripes) · cup · donut · party_hat · clock_wall (size) · hydrant · bike · bin · power_pole · bus_stop ·
#   string_lights ("to": [x,y,z], sag) · banner (text, w) · snow_heap (size) · stall (goods: cocoa/donuts/toys) · stage (w, text) ·
#   xmas_tree (scale) · cocoa_urn · cocoa_spill · clock_tower (hour, snow) · tower_hole · footprint ·
#   tower_walker (walks on "keys": at, rot, lean, crouch, dur) · person (see _person). "snow": true on house, pine, bench, bush.
#   ep19: stocking (text = stitched name, scale, bell; "at" z = hook height) · stocking_line ("to", count, names) ·
#   bunk_bed (color of the duvet; top bunk bare) · drawing (scale, tilt, text; crayon girl in yellow + boy in orange) ·
#   mitten (lying) · star_light (strength) · closet (open, taped, color = wall) · basket (text) · yarn_shelf (w, h) ·
#   rocking_chair · presents (count)
#   ep20: sprinkler (on) · roots (scale; stand a figure on it) · grass_tufts (w, d, count, h) · ground_patch (size [w, d],
#   color: a snow field or lawn 2 cm over the ground) · guard_booth · ice_cream_cart · kiddie_pool (r) · hammock · hose_coil ·
#   water_tower (scale)
#   ep21: giant_face (size [rx, ry, rz], snow 0..1: 1 = smooth snowy hill, less = melted, the face shows) · giant_eye (scale,
#   look [x, y, z]) · snow_machine (on) · church_bell (scale; z = top) · spiral_stairs (h) · snowplow · firewood (w, h) ·
#   icicles (w; z = eave height) · steam (r, count) · pond (r)
#   ep22 (worlds.py): leg_house (house on four jointed legs: style 0-6, up 0 folded .. 1 standing, scale, acts: [{line, t, to
#   [x, y], rot, up, dur}] = it walks with real steps) · maw_house + maw_door (side) + maw_teeth (row) + pupil + eyelid + kitchen_door (open): Milo's
#   house that is a face · throat (length, r) · lure_lamp (z = ceiling) · mail_bag · cap_item · rope_ladder (h; z = top) ·
#   bell_frame · water (size) · pier (length, w, h) · boat (kind: fishing/row, heel) · reeds (count)
#   ep23: tall_house (style: pastel/harbor, k 0-11, lit) · cliff (r [rx, ry], h; set "ground": false) · cloud_sea (r; z = top) ·
#   bell_tower (open bell room at z 48, barred window at z 9.5) · fountain · stone_wall (w, h) · dog (pose: stand/sleep/up) · thread ("to", sag, r) ·
#   red_thread (a, b = [x, y, z] or "id" of a person piece / actor name + .L/.R wrist; follows them; until 0..1 = snaps) ·
#   window_wall (w, h, cx, ww, sill, wh: a window with a room behind it) · roof_walk (w; walk at z = 0) · chimney (h) · broken_end (h) · attic (round window at y 8) · wall_stairs (w, h)
#   ep24: beam (searchlight cone ending at "at": r, h, dx, dy, power) · diving_bell + bell_door (rot) · bell_cabin (inside) · lantern (lit, power) ·
#   street_lantern (lit) · street_clock (hour) · siren (z = top of its post) · drops (z -> to_z, count, w, d) · tin_bucket · barrel · fish_net (z = top) ·
#   chest · photo_frame (w, h) · gull · anchor · starfish · big_fish / whale (nose to +x, spin) · bubble (r) · searchlight (dip) · lifebelt · crane (reach, h) ·
#   ship_deck · ship_far · newspaper · sea_map · timber_wall (sign) · paint_patch (k 0-2). "time": "abyss" = no sky at all, "deepsea" = far down
#   ep25 (worlds2.py): brass_plate (gear-wheel ground; r, teeth) · rim_key (scale) · kitchen_unit (w, sink) · stove · pendant_lamp (z = ceiling, h, power) ·
#   soup_bowl (spoon) · milk_jug / milk_glass / milk_spill · mark_frame (pencil height lines) · bread_shop / paint_shop / awning_shop (w, h, text) ·
#   gear (r, teeth, th) · gear_stairs (w, h) · clock_glass (r, hour, power) · drawer_wall (cols, rows, names, gap) · open_drawer (kind, text) · mannequin (arms) · photo_back (lines)
#   ep26: suitcase · steam_engine · house_wagon (k, kind) · rails (part: bed/ties, length) · mesa (r, h, k) · cactus · coupling_pin · train_chain (to, sag, s) ·
#   padlock (open) · small_key · sandwiches (basket) · coal_heap · chain_heap · school_car · engine_cab · route_map (w, h) · loose_lever · canyon (gap [y0, y1], h) ·
#   trestle (y0, y1) · smoke_trail (count, dy, rise) · wisps (thin steam over food: h, count, w; use it instead of "steam" for small things)
#   ep27: umbrella (closed, tilt, scale) · umbrella_roof (w, d, gap) · rain (w, d, h, count; needs "drift") · color_stream (length) · raincoat_hooks (count; z = board) ·
#   window_frame (w, h, ww, hh, side in, bars) · fog_pane (w, h, fog, face, size, dx, dz) · face_wall (cols, rows, milo "row,col") · paint_jars (w, k) · high_chair ·
#   paint_counter (w) · mirror_pane (w, h: a real mirror; add it last) · boots · open_house (door open, hallway, porch at y - 1.6, z 1)
#   ep28 (worlds3.py): earth_slab (r, th: floating disc of earth, grass on top, ice below; set "ground": false) · sun_tower (ice; wheel tower with the arm over the
#   edge, arm tip at y - 34, z 34) · capstan (ice; use "spin" axis z) · sun_ball (r, strength, power) · sun_rope (pts, r, torn 0..1) · rope_knots (h; needs "drift") ·
#   under_town (z = underside: the second town, upside down) · earth_wall (w, h) · iron_bar · odd_lamp (k 0-5, power) · deck_chair · parasol · soccer_ball ·
#   star_field (r) · ice_block · text_board (text, w, h). Person: "orbit": {"c": [x, y], "r", "dps", "a0"} = walks in a circle in step with a piece that has the same "spin"
#   ep29: fog_sheet (w, h, alpha, strength: upright veil) · fog_puffs (w, d, count, s: low rolling fog) · lighthouse (h, on) · light_beams (len; "spin" z) · round_wall (r, h, window) ·
#   lock_door (open deg) · big_key (scale) · lamp_room (on) · ferry_wreck · list_paper (w, names) · missing_wall (cols, rows, named) · earmuffs (count > 1 = basket) · sea_cap
#   ep30: parcel (size, label, open) · glass_tube (pts, r, posts = ground z) · tube_flap (up) · post_hill (r, h) · post_office (crack, lit) · dam (w, h, drip, broken) ·
#   shelf_wall (w, h; turn with rot) · round_window (w, h, r, cz) · packing_desk (power) · photo_board (cols, rows, named) · crossed_shelf · bus_front (lit) · roll_gate (w, h) ·
#   rubber_boat · birthday_cake (candles) · drowned_tower (under)
#   ep31 (worlds4.py): number (num, nums [[line, share, text]], scale: glowing number in the air) · eclipse (r) · town_bus (side view, lit, luggage) · clothes_wagon ·
#   bread_shelf (w, h) · cake_counter (w) · eye_chart · hospital_bed (mattress top z 2.5) · monitor_cart · motes (w, d, h, count) · telescope. Numbers over heads: actor "num",
#   person "num"/"nums", set "crowd_nums" (see worlds4.py). Person "acc": [...] = wears this as well (eclipse_glasses, sunglasses). "time": "eclipse"
#   ep32 (worlds5.py): green_hill (r, h) · stork (pose stand|fly|carry|head, bundle, sling, flap, glow, k) · nest_tower (h) · cottage (k, lit, power) · pram (color) · baby (who, side, look,
#   nod, face, blanket) · baby_arm · cradle · tap_ring (r) · zero_cake · family_wall (who, text, step) · story_room (size, wx, wall, bars) · room_roof · window_boards · bird_shadow · pane ·
#   night_block (w, d, h, k) · hospital_far · hospital_front (cols, rows, c0, r0) · ward_crib (text) · foil_balloon (kind, text) · tiny_laundry (w)
#   ep33: hull_house (kind hull|stern|tank, k, lit) · air_dome (r, flat; shrink it with "scale" keys) · air_gauge + gauge_needle (tilt) · drowned_playground · sunken_school · airlock (text) ·
#   wet_rope · mom_photo (who) · ship_lamp (lit, power) · glass_crack (r, arms, k) · hull_ribs (w, d, h, rise) · sea_floor (r) · kelp (count, h) · silt (w, d, h, count). Action "hush",
#   person accessory "dive_helmet"
#   ep34: lost_thing (kind sock|key|teddy|...|piano, k, turn) · lost_rain (w, d, h, count, clear; needs "drift" axis z) · lost_heap (r, h, count, kinds) · storm_eye (r, hole, power; "spin" z) ·
#   light_shaft (h, r, r2) · junk_house (k, w, h, roof pitch|flat) · welcome_arch (text) · scrap_tower (deck z 24) · climb_rope (len) · e_torch (on, len) · lost_poster (who, name, line) ·
#   big_wheel (part stand|wheel) · tin_roof (24 x 18, z 0) · catch_net · lost_box (w, d, h). Accessories "harness", "goggles"; "time": "lostrain" = purple storm light
#   ep35 (worlds6.py): bed_house (k 0-5, lit, steps, power) · monster_eyes (look, blink, sad) · monster (c 0-7, pose stand|kneel|up, hands, hold, cap, walk) · furry_hand (from, fwd, grip) ·
#   red_shoes (knot 0-2, one) · dad_photo (who, cap, ribbon) · big_bed (k, bump) · sleeper (who, face, arm) · drop_pit (s, h; "ground": false) · plank (l) · monster_pack (s, count) ·
#   eye_field (s, count) · big_drum (cart, r). Person/character accessory "nightcap"
#   ep36: game_board (154 x 154, START at "at") · toy_house (k, lit) · toy_tree (k 0-2) · giant_die (s, top, front) · card_deck (text) · jail_cage · beach_square · dust_fall (w, d, h; needs
#   "drift" axis z) · dust_cover (w, d, things) · table_plain (z = surface) · big_mug (s, text, face) · big_glasses (r) · table_town (the board as a tiny town, scale) · dust_puff (r) ·
#   round_table (r) · wait_chair (cushion, dusty) · old_calendar (text) · grandpa_photo (who) · armchair · human_arm (from, skin, sleeve, open). Accessory "dusty". "all_acc": ["base"] = everybody stands on a playing-piece disc ("plain": true = not this one)
#   ep37: glow_word (text, size, sparks, dir, power; flies on keys) · word_swarm (w, d, h, count; drift axis z) · jar_house (k, lit, r, h, name; lid top at 1.15 h) · jar_light (r, h: a house full of
#   words) · terraces (n, w, d, s) · jar_hill (r, h) · jar_room (r, h; "ground": false) · school_stage (w) · hush_sign (text) · paint_word (text, size) · mailbox · cat · storybook (open) · word_jar (fill).
#   Accessories jar_full/jar_half/jar_low/jar_dark = word jar on the chest; holds word_jar, storybook, storybook_open
#   "keys" may also hold "scale" (size0 = size before the first key)
#   every piece: "drift": {"axis", "v", "lo", "span"} = endless movement, "spin": {"axis", "dps"} = turns (neither together with "keys")
#   "rot" is applied here for every piece: a builder in worlds*.py must not turn itself. "all_acc": ["backkey"] in the episode = everybody wears it
PIECE_TYPES = ["box", "glow", "cylinder", "sphere", "text", "point_light", "house", "tree", "pine", "palm",
               "car", "school_desk", "desk", "bed", "shelf", "lamp_post", "clock", "window", "door", "fence",
               "bush", "rock", "crate", "table", "sofa", "tv", "fireplace", "grave", "candle", "pumpkin", "cobweb",
               # surreal "In this town" worlds (giant everyday objects, underwater, liquids)
               "fish_school", "coral", "seaweed", "bubbles", "bucket", "faucet", "puddle", "drip", "pancake_stack",
               "mini_town", "plate", "giant_cup", "flower", "balloon", "mushroom", "well", "bench", "sign",
               "group", "snowman",
               # look v5 (22.12.2026): furniture, street and fair, all modelled in figure scale (props3d.py)
               "chair", "stool", "nightstand", "grandfather_clock", "workbench", "desk_stuff", "plant", "rug", "frame", "cup", "donut",
               "hydrant", "bike", "bin", "power_pole", "bus_stop", "string_lights", "banner", "snow_heap",
               "stall", "stage", "xmas_tree", "cocoa_urn", "cocoa_spill", "party_hat", "tower_hole", "clock_wall", "clock_tower", "tower_walker", "footprint",
               # ep19 Christmas: stockings, bunk bed, crayon drawings, closet, knitting shop
               "stocking", "stocking_line", "bunk_bed", "drawing", "mitten", "star_light", "closet", "basket", "yarn_shelf",
               "rocking_chair", "presents",
               # ep20 split town: summer side / winter side
               "sprinkler", "roots", "grass_tufts", "ground_patch", "guard_booth", "ice_cream_cart", "kiddie_pool", "hammock",
               "hose_coil", "water_tower",
               # ep21 the hill that snores: a sleeping giant under the town
               "giant_face", "giant_eye", "snow_machine", "church_bell", "spiral_stairs", "snowplow", "firewood", "icicles",
               "steam", "pond",
               # ep22 the town whose houses walk (worlds.py)
               "leg_house", "maw_house", "maw_door", "maw_teeth", "pupil", "eyelid", "kitchen_door", "throat", "lure_lamp", "mail_bag", "cap_item",
               "rope_ladder", "bell_frame", "water", "pier", "boat", "reeds",
               # ep23 the cliff town tied together by red threads
               "tall_house", "cliff", "cloud_sea", "bell_tower", "fountain", "stone_wall", "window_wall", "roof_walk", "chimney", "dog", "thread", "red_thread", "broken_end", "attic", "wall_stairs",
               # ep24 the dark harbor at the bottom of the sea
               "beam", "diving_bell", "bell_door", "bell_cabin", "lantern", "street_lantern", "street_clock", "siren", "drops", "tin_bucket", "barrel",
               "fish_net", "chest", "photo_frame", "gull", "anchor", "starfish", "big_fish", "whale", "bubble", "searchlight", "lifebelt", "crane",
               "ship_deck", "ship_far", "newspaper", "sea_map", "timber_wall", "paint_patch",
               # ep25 the clockwork town (worlds2.py)
               "brass_plate", "rim_key", "kitchen_unit", "stove", "pendant_lamp", "soup_bowl", "milk_jug", "milk_glass", "milk_spill", "mark_frame", "bread_shop", "gear", "gear_stairs",
               "clock_glass", "drawer_wall", "open_drawer", "mannequin", "photo_back", "suitcase", "wisps",
               # ep26 the town on a train
               "steam_engine", "house_wagon", "rails", "mesa", "cactus", "coupling_pin", "train_chain", "padlock", "small_key", "sandwiches", "coal_heap", "chain_heap",
               "school_car", "engine_cab", "route_map", "loose_lever", "canyon", "trestle", "smoke_trail",
               # ep27 the town where faces are paint
               "umbrella", "umbrella_roof", "rain", "color_stream", "raincoat_hooks", "window_frame", "fog_pane", "face_wall", "paint_jars", "high_chair", "paint_counter", "paint_shop",
               "awning_shop", "mirror_pane", "boots", "open_house",
               # ep28 the sun on a rope (worlds3.py)
               "earth_slab", "sun_tower", "capstan", "sun_ball", "sun_rope", "rope_knots", "under_town", "earth_wall", "iron_bar", "odd_lamp", "deck_chair", "parasol",
               "soccer_ball", "star_field", "ice_block", "text_board",
               # ep29 the fog that calls names
               "fog_sheet", "fog_puffs", "lighthouse", "light_beams", "round_wall", "lock_door", "big_key", "lamp_room", "ferry_wreck", "list_paper", "missing_wall", "earmuffs", "sea_cap",
               # ep30 one box per person: pneumatic mail, dam, endless shelves
               "parcel", "glass_tube", "tube_flap", "post_hill", "post_office", "dam", "shelf_wall", "round_window", "packing_desk", "photo_board", "crossed_shelf",
               "bus_front", "roll_gate", "rubber_boat", "birthday_cake", "drowned_tower",
               # ep31 the town of numbers (worlds4.py)
               "number", "eclipse", "town_bus", "clothes_wagon", "bread_shelf", "cake_counter", "eye_chart", "hospital_bed", "monitor_cart", "motes", "telescope",
               # ep32 the town where everybody grows younger (worlds5.py)
               "stork", "nest_tower", "green_hill", "cottage", "baby", "baby_arm", "tap_ring", "pram", "zero_cake", "family_wall", "story_room", "room_roof", "window_boards", "cradle", "bird_shadow", "pane",
               "night_block", "hospital_far", "hospital_front", "ward_crib", "foil_balloon", "tiny_laundry",
               # ep33 the town in a bubble at the bottom of the sea
               "hull_house", "air_gauge", "gauge_needle", "drowned_playground", "sunken_school", "airlock", "wet_rope", "mom_photo", "ship_lamp", "glass_crack", "hull_ribs",
               "sea_floor", "kelp", "silt", "air_dome",
               # ep34 it rains everything you ever lost
               "lost_thing", "lost_rain", "lost_heap", "storm_eye", "light_shaft", "junk_house", "welcome_arch", "scrap_tower", "climb_rope", "e_torch", "lost_poster", "big_wheel",
               "tin_roof", "catch_net", "lost_box",
               # ep35 the town of beds, every bed has a monster (worlds6.py)
               "bed_house", "monster_eyes", "monster", "furry_hand", "red_shoes", "dad_photo", "big_bed", "sleeper", "drop_pit", "plank", "monster_pack", "eye_field", "big_drum",
               # ep36 the town that is a board game
               "game_board", "toy_house", "toy_tree", "giant_die", "card_deck", "jail_cage", "beach_square", "dust_fall", "dust_cover", "table_plain", "big_mug", "big_glasses", "table_town", "dust_puff",
               "round_table", "wait_chair", "old_calendar", "grandpa_photo", "armchair", "human_arm",
               # ep37 the town of jars where words glow
               "glow_word", "word_swarm", "jar_house", "jar_light", "terraces", "jar_hill", "jar_room", "school_stage", "hush_sign", "paint_word", "mailbox", "cat", "storybook", "word_jar",
               # a real figure with its own face, clothes and action (named character or townsperson number)
               "person"]

HOUSE_COLS = [(0.95, 0.85, 0.6, 1), (0.6, 0.8, 0.95, 1), (0.95, 0.6, 0.6, 1), (0.7, 0.9, 0.6, 1), (1, 1, 1, 1),
              (0.95, 0.7, 0.9, 1)]
ROOF_COLS = [(0.8, 0.2, 0.15, 1), (0.2, 0.35, 0.7, 1), (0.25, 0.25, 0.3, 1), (0.9, 0.5, 0.15, 1)]

PATTERNS = ("tiles", "planks", "checker", "stone", "grass", "snow")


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
    elif kind == "snow":   # soft drifts, trampled patches, a faint cold glow so it stays snow at night
        rgba = tuple(c * 0.82 for c in rgba[:3]) + (1,)   # pure white burns out in the day look
        t = nt.nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = 0.55 / scale
        t.inputs["Detail"].default_value = 8
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.32, 0.62
        ramp.color_ramp.elements[0].color = tuple(c * 0.80 for c in rgba[:3]) + (1,)
        ramp.color_ramp.elements[1].color = rgba
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.55, 0.5
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(t.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        bsdf.inputs["Emission Strength"].default_value = 0.07
        bsdf.inputs["Roughness"].default_value = 0.9
        return m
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
        t.inputs["Color2"].default_value = tuple(min(1, c * (1.25 if kind == "planks" else 1.08)) for c in rgba[:3]) + (1,)
        t.inputs["Mortar"].default_value = dark
        if kind == "tiles":
            t.offset = 0.0
            t.inputs["Scale"].default_value = 0.4 / scale
            t.inputs["Brick Width"].default_value = 1.0
            t.inputs["Row Height"].default_value = 1.0
            t.inputs["Mortar Size"].default_value = 0.03
        else:  # planks
            t.inputs["Scale"].default_value = 0.2 / scale
            t.inputs["Brick Width"].default_value = 1.9
            t.inputs["Row Height"].default_value = 0.24
            t.inputs["Mortar Size"].default_value = 0.004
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


# furniture that stands on the floor by itself: "at" z lifts it (onto a stage, a roof, a table)
ON_TOP = {"house", "tree", "pine", "car", "school_desk", "desk", "bed", "lamp_post", "fence", "bush", "rock", "crate", "table", "sofa",
          "fireplace", "grave", "pumpkin", "clock_tower", "stall", "stage", "xmas_tree", "grandfather_clock", "workbench", "stool",
          "chair", "plant", "rug", "nightstand", "hydrant", "bike", "bin", "bench", "sign", "well", "bus_stop", "snow_heap", "footprint"}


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

    if t in W.PIECES:
        made += W.PIECES[t](X, y, z, p, rng)
    elif t in W2.PIECES:
        made += W2.PIECES[t](X, y, z, p, rng)
    elif t in W3.PIECES:
        made += W3.PIECES[t](X, y, z, p, rng)
    elif t in W4.PIECES:
        made += W4.PIECES[t](X, y, z, p, rng)
    elif t in W5.PIECES:
        made += W5.PIECES[t](X, y, z, p, rng)
    elif t in W6.PIECES:
        made += W6.PIECES[t](X, y, z, p, rng)
    elif t == "_snowman":
        made.append(P.snowman(X, y, rng, p.get("scale", 1.0)))
    elif t == "box":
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
        made.append(_suburb_house(f"c{i}", X, y, rng, detail=p.get("detail", True), lit=p.get("lit", False), snow=p.get("snow", False),
                                  wall=tuple(p["color"])[:3] if p.get("color") else None)[0])
    elif t == "tree":
        made.append(P.tree(X, y, rng, p.get("scale", 1.0)))
    elif t == "pine":
        made.append(P.pine(X, y, rng, p.get("scale", 1.2), p.get("snow", False)))
    elif t == "palm":
        _palm(X, y, p.get("scale", 1.0), rng)
    elif t == "car":
        made.append(P.car(X, y, rng, color=p["color"][:3] if p.get("color") else None))
    elif t == "school_desk":
        _school_desk(f"c{i}", X, y, rng)
    elif t == "desk":
        _desk(X, y, _c(p, (0.75, 0.6, 0.4)), chair=p.get("chair", True))
    elif t == "bed":
        made.append(P.bed(X, y, rng, col=p.get("color", (0.05, 0.13, 0.42))[:3], pillows=p.get("pillows", 1)))
    elif t == "shelf":
        made.append(P.shelf(X, y, rng, z, w=p.get("w", 4.0), h=p.get("h", 8.0), col=p.get("color", P.WOOD)[:3]))
    elif t == "lamp_post":
        made.append(P.lamp(X, y, on=p.get("on", True)))
        if p.get("on", True):
            _point(n + "l", (X, y - 1.2, 9.2), p.get("power", 1300), _c(p, (1.0, 0.8, 0.5))[:3])
    elif t == "clock":
        made.append(P.clock(X, y, z or 7, p.get("r", 0.9), p.get("hour", 10.2), glow=p.get("strength", 0)))
    elif t == "window":
        w, h = p.get("w", 3.4), p.get("h", 3.4)
        if p.get("view") == "night":   # seen from inside a room: night sky, roofs, curtains
            made.append(P.night_window(X, y, z or 5.5, w, h, rng, snow=p.get("snow", False)))
        else:
            made.append(_window(X, y, z or 5.5, w, h, n, lit=p.get("lit", False)))
    elif t == "door":
        g = P.Geo()
        P.door(g, 0, 0, 0, p.get("color", (0.30, 0.13, 0.05))[:3], lit=p.get("lit", False), wreath=p.get("wreath", False), lamp=p.get("lamp", False))
        made.append(P.put(g, n, (X, y, z)))
    elif t == "fence":
        made.append(P.fence(X, y, p.get("length", 6), col=p.get("color", P.WHITE)[:3], snow=p.get("snow", False)))
    elif t == "bush":
        made.append(P.bush(X, y, rng, p.get("size", 1.5), p.get("color", (0.05, 0.20, 0.05))[:3], p.get("snow", False)))
    elif t == "rock":
        made.append(P.rock(X, y, rng, p.get("size", 1.0), p.get("color", (0.24, 0.24, 0.25))[:3]))
    elif t == "crate":
        made.append(P.crate(X, y, p.get("size", 1.6), p.get("color", (0.36, 0.20, 0.08))[:3]))
    elif t == "table":
        made.append(P.table(X, y, size=p.get("size", (4.4, 2.6)), h=p.get("h", 2.7), col=p.get("color", P.WOOD)[:3]))
    elif t == "sofa":
        made.append(P.sofa(X, y, col=p.get("color", (0.24, 0.045, 0.07))[:3]))
    elif t == "tv":
        made.append(P.tv(X, y, z or 4.2, col=p.get("color", (0.3, 0.5, 0.9))[:3], glow=p.get("strength", 2.2)))
    elif t == "fireplace":
        made.append(P.fireplace(X, y, p.get("color", (0.32, 0.10, 0.06))[:3]))
        _point(n + "l", (X, y - 2.2, 1.8), 900, (1.0, 0.5, 0.2))
    elif t == "grave":
        made.append(P.grave(X, y, rng, p.get("color", (0.27, 0.28, 0.29))[:3], body=str(p.get("text", "R.I.P."))))
    elif t == "candle":
        made.append(P.candle(X, y, z))
        _point(n + "l", (X, y - 0.3, z + 1.3), p.get("power", 60), (1.0, 0.65, 0.3))
    elif t == "pumpkin":
        made.append(P.pumpkin(X, y, p.get("scale", 1.2)))
    elif t == "cobweb":
        made.append(P.cobweb(X, y, z or 8, p.get("r", 1.8)))
    elif t == "clock_tower":   # the landmark; "hour" sets its hands (11.98 = almost midnight)
        made.append(P.clock_tower(X, y, p.get("scale", 1.0), p.get("hour", 11.9), p.get("snow", False), windows=p.get("lit", True)))   # "lit": false = dark windows, the dials still glow
    elif t == "footprint":
        made.append(P.footprint(X, y, 0, p.get("scale", 1.0)))
    elif t == "stall":   # market stall; "goods": cocoa | donuts | toys
        made.append(P.stall(X, y, rng, p.get("goods", "cocoa")))
        _point(n + "l", (X, y - 1.6, 6.6), p.get("power", 420), (1.0, 0.72, 0.42))
    elif t == "stage":
        made.append(P.stage(X, y, p.get("w", 16.0), title=str(p.get("text", ""))))
        _point(n + "l", (X, y - 2.0, 9.5), p.get("power", 900), (1.0, 0.75, 0.5))
    elif t == "xmas_tree":
        made += P.fir(X, y, p.get("scale", 1.0))
        _point(n + "l", (X, y - 6.5, 5), p.get("power", 600), (1.0, 0.7, 0.4))
    elif t == "string_lights":
        q = list(p.get("to", [x + 8, y, z])) + [z]
        made.append(P.lights((0, 0, 0), (q[0] - x, q[1] - y, q[2] - z), p.get("sag", 1.2)))
        made[-1].location = (X, y, z)
    elif t == "grandfather_clock":
        made.append(P.grandfather_clock(X, y, p.get("hour", 8.4)))
    elif t == "workbench":
        made.append(P.workbench(X, y, rng))
    elif t == "cocoa_urn":   # table with a cocoa urn and a cup; "pour": [from_line, to_line] is made of a second piece "cocoa_spill"
        made.append(P.cocoa_urn(X, y))
    elif t == "cocoa_spill":
        made.append(P.cocoa_spill(X, y))
    elif t == "party_hat":
        made.append(P.party_hat(X, y, z))
    elif t == "tower_hole":
        made.append(P.tower_hole(X, y))
    elif t == "clock_wall":   # a wall full of ticking clocks, "size" [w, h]
        made += P.clock_wall(X, y, z, p.get("size", [8, 5]), rng)
    elif t == "stool":
        made.append(P.stool(X, y))
    elif t == "chair":
        made.append(P.chair(X, y, col=p.get("color", (0.05, 0.18, 0.55))[:3]))
    elif t == "plant":
        made.append(P.plant(X, y, rng, s=p.get("scale", 1.0)))
    elif t == "rug":
        w, d = p.get("size", [8, 5])[:2]
        made.append(P.rug(X, y, w, d, p.get("color", (0.45, 0.08, 0.06))[:3]))
    elif t == "frame":
        made.append(P.frame(X, y, z or 6.5, p.get("w", 2.6), p.get("h", 2.0), rng, kind=p.get("kind")))
    elif t == "nightstand":
        made.append(P.nightstand(X, y, rng))
        _point(n + "l", (X - 0.3, y - 1.2, 4.4), p.get("power", 300), (1.0, 0.66, 0.36))
    elif t == "desk_stuff":   # laptop, mug with pens, books; "at" z = height of the table top
        made.append(P.desk_stuff(X, y, z, rng))
        made[-1].rotation_euler = (0, 0, 0)
    elif t == "hydrant":
        made.append(P.hydrant(X, y))
    elif t == "bike":
        made.append(P.bike(X, y, p.get("color", (0.6, 0.04, 0.05))[:3]))
    elif t == "bin":
        made.append(P.bin_(X, y, p.get("color", (0.05, 0.17, 0.07))[:3]))
    elif t == "power_pole":
        made.append(P.power_pole(X, y))
    elif t == "bus_stop":
        made.append(P.bus_stop(X, y, p.get("snow", False), p.get("on", True)))
    elif t == "stocking":
        made.append(P.stocking(X, y, z or 5.2, _c(p, (0.6, 0.03, 0.04))[:3], str(p.get("text", "")), p.get("scale", 1.0), p.get("bell", False)))
        made[-1].rotation_euler.z = rot
    elif t == "stocking_line":
        q = list(p.get("to", [x + 8, y, z])) + [z]
        made += P.stocking_line((X, y, z), (ox + q[0], q[1], q[2]), rng, int(p.get("count", 9)), p.get("sag", 0.6), p.get("names", True))
    elif t == "bunk_bed":
        made.append(P.bunk_bed(X, y, rng, _c(p, (0.75, 0.30, 0.05))[:3], rot))
    elif t == "drawing":
        made.append(P.drawing(X, y, z or 5, p.get("scale", 1.0), p.get("tilt", 0.0), str(p.get("text", "ME AND MILO")), rot))
    elif t == "mitten":
        made.append(P.mitten(X, y, z, p.get("scale", 1.0), p.get("lying", True)))
    elif t == "star_light":
        made.append(P.star_light(X, y, z, p.get("strength", 6.0), p.get("scale", 1.0)))
        if p.get("strength", 6.0) > 0:
            _point(n + "l", (X, y - 0.6, z + 0.6), p.get("power", 40), (1.0, 0.8, 0.35))
    elif t == "closet":
        before = set(bpy.data.objects)
        P.closet(X, y, tuple(p.get("color", (0.62, 0.70, 0.78)))[:3], p.get("open", False), p.get("taped", True), rng)
        made += [o for o in bpy.data.objects if o not in before]
        if p.get("open"):
            _point(n + "l", (X, y + 1.2, 6.2), p.get("power", 120), (1.0, 0.78, 0.45))
    elif t == "basket":
        made.append(P.basket(X, y, str(p.get("text", "MOVED AWAY"))))
    elif t == "yarn_shelf":
        made.append(P.yarn_shelf(X, y, rng, p.get("w", 5.0), p.get("h", 8.6), rot))
    elif t == "rocking_chair":
        made.append(P.rocking_chair(X, y, rot))
    elif t == "presents":
        made.append(P.presents(X, y, rng, int(p.get("count", 6))))
    elif t == "sprinkler":
        made.append(P.sprinkler(X, y, p.get("on", True), rng))
    elif t == "roots":
        made.append(P.roots(X, y, p.get("scale", 1.0), rng))
    elif t == "grass_tufts":
        made.append(P.grass_tufts(X, y, p.get("w", 2.0), p.get("d", 1.2), int(p.get("count", 60)), p.get("h", 0.6), rng))
    elif t == "ground_patch":
        w, d = (list(p.get("size", [40, 40])) + [40])[:2]
        col = _c(p, (0.86, 0.9, 0.97))
        made.append(P.ground_patch(X, y, min(w, 298), d, col[:3]))
        made[-1].location.z = z
        if p.get("pattern", "snow"):
            _set_pattern(made[-1], tuple(col[:3]) + (1,), p.get("pattern", "snow"))
    elif t == "guard_booth":
        made.append(P.guard_booth(X, y, p.get("on", True)))
        made[-1].rotation_euler.z = rot
        _point(n + "l", (X, y - 2.4, 6.8), p.get("power", 200), (1.0, 0.8, 0.5))
    elif t == "ice_cream_cart":
        made.append(P.ice_cream_cart(X, y, rot))
    elif t == "kiddie_pool":
        made.append(P.kiddie_pool(X, y, p.get("r", 2.4)))
    elif t == "hammock":
        made.append(P.hammock(X, y, rot))
    elif t == "hose_coil":
        made.append(P.hose_coil(X, y, z))
        made[-1].rotation_euler.z = rot
    elif t == "water_tower":
        made.append(P.water_tower(X, y, p.get("scale", 1.0)))
    elif t == "giant_face":
        rx, ry, rz = (list(p.get("size", [110, 80, 38])) + [110, 80, 38])[:3]
        made.append(P.giant_face(X, y, rx, ry, rz, p.get("snow", 1.0), rng))
        made[-1].location.z = z
    elif t == "giant_eye":
        made.append(P.giant_eye(X, y, p.get("scale", 1.0), tuple(p.get("look", (0, -1, 0.25)))))
        made[-1].location.z = z
    elif t == "snow_machine":
        made.append(P.snow_machine(X, y, p.get("on", True), rng))
        made[-1].rotation_euler.z = rot
    elif t == "church_bell":
        made.append(P.church_bell(X, y, z or 9, p.get("scale", 1.0)))
    elif t == "spiral_stairs":
        made.append(P.spiral_stairs(X, y, p.get("h", 16.0)))
    elif t == "snowplow":
        made.append(P.snowplow(X, y, rot))
        if p.get("on", True):
            _point(n + "l", (X - 2.6, y, 9), 150, (1.0, 0.55, 0.1))
    elif t == "firewood":
        made.append(P.firewood(X, y, p.get("w", 4.0), p.get("h", 3.0)))
        made[-1].rotation_euler.z = rot
    elif t == "icicles":
        made.append(P.icicles(X, y, z or 6, p.get("w", 6.0)))
        made[-1].rotation_euler.z = rot
    elif t == "steam":
        made.append(P.steam(X, y, z, p.get("r", 3.0), int(p.get("count", 26)), rng))
    elif t == "pond":
        made.append(P.pond(X, y, p.get("r", 6.0)))
    elif t == "banner":
        made.append(P.banner(X, y, z or 9, str(p.get("text", "")), p.get("w", 8.0), p.get("color", (0.45, 0.03, 0.04))[:3]))
    elif t == "snow_heap":
        made.append(P.heap(X, y, rng, p.get("size", 1.0)))
    elif t == "cup":
        g = P.Geo()
        P.cup(g, (0, 0, 0), p.get("color", (0.6, 0.03, 0.04))[:3], p.get("scale", 1.0))
        made.append(P.put(g, n, (X, y, z)))
    elif t == "donut":
        g = P.Geo()
        P.donut(g, (0, 0, 0.12), i if isinstance(i, int) else len(n))
        made.append(P.put(g, n, (X, y, z), 0, p.get("scale", 1.0)))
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
        made.append(P.well(X, y))
    elif t == "bench":
        made.append(P.bench(X, y, snow=p.get("snow", False)))
    elif t == "sign":
        made.append(P.sign(X, y, str(p.get("text", ""))[:18], p.get("color", (0.75, 0.70, 0.55))[:3]))
    if rot and t != "fish_school":
        for o in made:
            o.rotation_euler.z += rot
    if z and t in ON_TOP:
        for o in made:
            o.location.z += z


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
        g = box(f"{name}_ground", (420, 420, 1), (ox, 60, -0.5 if spec.get("ground", True) else -900), gcol, bevel=0)   # "ground": false = the pieces bring their own
        greenish = gcol[1] > gcol[0] * 1.15 and gcol[1] > gcol[2] * 1.15
        _set_pattern(g, gcol, spec.get("floor_pattern", "grass" if greenish else "snow" if spec.get("backdrop") == "snow" else ""))
        if spec.get("time", "night") == "night":
            if spec.get("moon", True):  # "moon": false when the story builds its own moon
                _moon(ox)
            if spec.get("stars", True):   # false when the same place is also shown by day
                _stars(ox, rng, 80)
        elif spec.get("time") == "underwater":
            for k in range(8):
                _piece(f"{name}_auto_fish{k}", {"type": "fish_school", "at": [rng.uniform(-40, 40), rng.uniform(20, 70),
                       rng.uniform(8, 25)], "count": 25, "size": 3, "rot": rng.uniform(-30, 30)}, ox, rng)
        elif spec.get("time") == "day":
            for k in range(6):
                _cloud(f"{name}{k}", ox + rng.uniform(-100, 100), rng.uniform(140, 190) + spec.get("cloud_dy", 0), rng.uniform(35, 65) + spec.get("cloud_dz", 0), 1.6, rng)
    if spec.get("freeze"):   # [from_line, to_line] or a list of such ranges: everybody in this place stands still like statues
        fz = spec["freeze"]
        FREEZE[ox] = [(list(r) + [None])[:2] for r in (fz if isinstance(fz[0], list) else [fz])]
    for i, p in enumerate(spec.get("pieces", [])):
        _build_piece(f"{name}_{i}", p, ox, rng)
    if spec.get("kind", "room") != "room" and spec.get("dressing", True):
        street_dressing(ox, rng, f"{name}dr", road_y=spec.get("road_y", -5.5), curb_y=-2.2,
                        night=spec.get("time", "night") == "night", snow=spec.get("backdrop") == "snow")
    if spec.get("kind", "room") != "room":
        c = spec.get("crowd", 24)   # passers-by on the sidewalk behind the actors; "crowd": 0 for empty places
        if isinstance(c, dict):
            crowd(ox, rng, c.get("count", 24), tuple(c.get("x", (-60, 60))), tuple(c.get("y", (2.4, 4.6))), f"{name}cr")
            for k, ry in enumerate(c.get("rows", [])):   # more people on back streets (seen from above)
                crowd(ox, rng, c.get("row_count", 10), tuple(c.get("x", (-60, 60))), (ry - 1.1, ry + 1.1), f"{name}cr{k}")
        elif c:
            crowd(ox, rng, int(c), tag=f"{name}cr")
    # outdoor story sets sit in a big town: rows of houses behind them (Jeremy 17.12.2026: "grössere Stadt").
    # "backdrop": false for places outside any town (open sea, space, the edge of a globe), "snow" for winter.
    bd = spec.get("backdrop", True)
    if spec.get("kind", "room") != "room" and bd:
        own_tower = any(p.get("type") in ("clock_tower", "tower_walker") for p in spec.get("pieces", []))   # there is only one
        far = max([float((p.get("at") or [0, 0])[1]) for p in spec.get("pieces", []) if p.get("type") != "group"] + [10])
        _town_backdrop(ox, rng, y0=min(far, 40) + 14, rows=2, snow=(bd == "snow"), tower=not own_tower,
                       night=spec.get("time", "night") == "night", tag=f"{name}_bd",
                       lights=[NEON[0], NEON[4], NEON[3], NEON[1]] if bd == "snow" else None)


# ---------------------------------------------------------------- story-driven pieces
# Any piece may carry
#   "show": [from_line, to_line]       visible only during these lines (index into "lines"; null = open end)
#   "keys": [{"line": n, "at": [x,y,z], "rot": deg, "dur": s, "t": 0..1}]
#   or [{"line": n, "t": 0.1, "t1": 0.9, "path": [[x,y,z], ...]}] = travels evenly through all points during that share of the line
#                                      at the start of line n (+ t of the line) it moves/turns to this pose
#                                      over dur seconds (0 = jump). "at" is relative to the set like "at".
# "group" pieces combine parts that move together: {"type": "group", "at": [x,y,z], "rot": deg,
#   "parts": [pieces with "at" relative to the group]}; "snowman" (scale, hat, scarf, face: false) is built in.
WALKERS = []  # (parts, spec, set x offset) of walking clock towers
ANIM = []  # (pivot empty, objects, spec, set x offset)
LOOPS = []  # (pivot empty, spec): "drift" and "spin", endless motion for the whole episode (not together with "keys")
#   "drift": {"axis": "y", "v": -20, "lo": -60, "span": 300}   scenery rushing past: moves with v units/s and comes back
#                                                              at the other end of lo .. lo + span
#   "spin": {"axis": "y", "dps": 40}                           turning gear or wheel


def animate_loops(fps, last_frame):
    from render import all_fcurves
    for pivot, p in LOOPS:
        d, s = p.get("drift"), p.get("spin")
        if d:
            i = "xyz".index(d.get("axis", "y"))
            at, v, lo, span = pivot.location[i], d["v"], d["lo"], d["span"]
            t, q = 0.0, (at - lo) % span
            end = last_frame / fps
            while t < end:
                dt = (span - q if v > 0 else q) / abs(v)
                for tt, val in ((t, lo + q), (t + dt - .02 / fps, lo + (span if v > 0 else 0))):
                    pivot.location[i] = val
                    pivot.keyframe_insert("location", index=i, frame=1 + tt * fps)
                t, q = t + dt, 0.0 if v > 0 else span
        if s:
            i = "xyz".index(s.get("axis", "y"))
            r0 = pivot.rotation_euler[i]
            for f in (1, last_frame + 1):
                pivot.rotation_euler[i] = r0 + math.radians(s["dps"]) * (f - 1) / fps
                pivot.keyframe_insert("rotation_euler", index=i, frame=f)
        for fc in all_fcurves(pivot.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _new_objects(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def _build_piece(name, p, ox, rng):
    t = p.get("type")
    if t not in PIECE_TYPES:
        return []
    x, y, z = (list(p.get("at", [0, 0, 0])) + [0, 0, 0])[:3]
    if t == "person":
        return _person(name, p, ox, rng)
    if t == "leg_house":
        q = W.leg_house(ox + x, y, z, p, rng, name=name)
        W.LEGHOUSES.append((q, p, ox))
        return q["objs"]
    if t == "red_thread":   # taut thread between two people/points, tied when the cast exists (render.py)
        W.THREADS.append((p, ox))
        return []
    if t == "tower_walker":
        q = P.tower_walker(ox + x, y, p.get("hour", 0.0), p.get("snow", True), name=name)
        q["root"].rotation_euler.z = math.radians(p.get("rot", 0))
        s_ = p.get("scale", 1.0)
        q["root"].scale = (s_, s_, s_)
        WALKERS.append((q, p, ox))
        objs = [o for o in bpy.data.objects if o.name.startswith(name + "_") and o.type == "MESH"]
        if p.get("show"):
            ANIM.append((q["root"], objs, {"show": p["show"]}, ox))
        return objs
    if t == "snowman":
        p = dict(p, type="group", parts=[dict(p, type="_snowman", at=[0, 0, 0], rot=0, show=None, keys=None)])
        t = "group"
    if t == "group":
        parts = p.get("parts", [])
        objs = _new_objects(lambda: [_piece(f"{name}_{k}", q, 0, rng) for k, q in enumerate(parts)
                                     if q.get("type") in PIECE_TYPES + ["_snowman"] and q.get("type") not in ("group", "snowman", "person", "tower_walker", "leg_house", "red_thread")])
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
        if p.get("keys") or p.get("show") or p.get("drift") or p.get("spin"):
            pivot = bpy.data.objects.new(f"{name}_pivot", None)
            bpy.context.collection.objects.link(pivot)
            pivot.location = (ox + x, y, z)
            for o in objs:
                if o.parent is None:
                    o.parent = pivot
                    o.location = (o.location.x - (ox + x), o.location.y - y, o.location.z - z)
    if pivot is not None and (p.get("keys") or p.get("show")):
        ANIM.append((pivot, objs, p, ox))
    if pivot is not None and (p.get("drift") or p.get("spin")):
        if p.get("drift", {}).get("axis") == "x":   # "lo" is written in the coordinates of the set
            p = dict(p, drift=dict(p["drift"], lo=p["drift"]["lo"] + ox))
        LOOPS.append((pivot, p))
    return objs


def animate(line_start, line_end, fps, last_frame):
    """Key visibility and moves of story-driven pieces. line_start/line_end(i) -> seconds."""
    from render import all_fcurves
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
        rz, ry = pivot.rotation_euler.z, math.radians(p.get("tilt", 0))
        pivot.rotation_euler.y = ry
        pivot.keyframe_insert("location", frame=1)
        pivot.keyframe_insert("rotation_euler", frame=1)
        if any("scale" in k for k in p.get("keys") or []):
            pivot.scale = (p.get("size0", 1.0),) * 3   # "size0": size before the first scale key
            pivot.keyframe_insert("scale", frame=1)
        for k in sorted(p.get("keys", []), key=lambda k: (k.get("line", 0), k.get("t", 0))):
            ln = k.get("line", 0)
            t0 = line_start(ln) + k.get("t", 0) * (line_end(ln) - line_start(ln))
            f0 = fr(t0)
            if k.get("path"):   # travels evenly through all points and arrives at the share "t1" of the line
                f1, n = fr(line_start(ln) + k.get("t1", 1.0) * (line_end(ln) - line_start(ln))), len(k["path"])
                for i, q in enumerate(k["path"]):
                    loc = (ox + q[0], q[1], q[2])
                    pivot.location = loc
                    pivot.keyframe_insert("location", frame=f0 + (f1 - f0) * i / max(1, n - 1))
                for o_ in all_fcurves(pivot.animation_data.action):
                    for kp in o_.keyframe_points:
                        kp.interpolation = "LINEAR"
                continue
            f1 = f0 + max(0, int(round(k.get("dur", 0) * fps)))
            pivot.location = loc
            pivot.rotation_euler = (0, ry, rz)
            pivot.keyframe_insert("location", frame=max(1, f0 - (1 if f1 == f0 else 0)))
            pivot.keyframe_insert("rotation_euler", frame=max(1, f0 - (1 if f1 == f0 else 0)))
            if "at" in k:
                kx, ky, kz = (list(k["at"]) + [0, 0, 0])[:3]
                loc = (ox + kx, ky, kz)
            if "rot" in k:
                rz = math.radians(k["rot"])
            if "scale" in k:   # grows or shrinks to this share of its size
                pivot.keyframe_insert("scale", frame=max(1, f0 - (1 if f1 == f0 else 0)))
                pivot.scale = (k["scale"],) * 3
                pivot.keyframe_insert("scale", frame=f1)
            if "tilt" in k:   # sideways swing (a bell, a boat, a lamp)
                ry = math.radians(k["tilt"])
            pivot.location = loc
            pivot.rotation_euler = (0, ry, rz)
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
            ROOM_LIGHT[name] = spec.get("light", "bright")
        else:
            OUTDOOR.add(name)
            SET_TIME[name] = spec.get("time", "night")
        BUILDERS[name] = (lambda nm, sp: (lambda ox, rng: build_custom(nm, sp, ox, rng)))(name, spec)


# ---------------------------------------------------------------- crowd: townspeople walking around in the background
# Jeremy 18.12.2026: "viel mehr Figuren als Statisten ... wenn der Town von oben gezeigt wird, sollen ganz viele
# andere Personen rumlaufen". Simple blocky passers-by (no lines, no faces at distance), auto-added to outdoor sets.
# 22.12.2026 Jeremy: "Nebendarsteller sind echte Figuren": they come out of the same figure builder as the cast,
# each with an own face, hairstyle, outfit and something to do (walking somewhere, chatting in pairs, on the phone).
CROWD = []  # (parts, spec)
_SHIRTS = [(0.85, 0.25, 0.2, 1), (0.2, 0.45, 0.85, 1), (0.95, 0.75, 0.2, 1), (0.3, 0.65, 0.35, 1), (0.6, 0.35, 0.7, 1),
           (0.95, 0.55, 0.65, 1), (0.25, 0.25, 0.28, 1), (0.95, 0.95, 0.92, 1), (0.15, 0.6, 0.65, 1), (0.8, 0.45, 0.15, 1)]
TOWNSPEOPLE = 18   # different people per episode; far away streets reuse them
CROWD_FACES = ["neutral", "smile", "shock", "nervous"]


def townsperson(name, k):
    """Townsperson number k (0..TOWNSPEOPLE-1): always the same person for the same number."""
    spec = figure.random_person(random.Random(f"brickhollow-{k}"))
    return figure.figure(name, spec, exprs=CROWD_FACES, cell=256, key=f"town{k}")


LANE = 2.2          # distance between the two walking lanes of a pavement (nobody walks through anybody)
WALK_V = 2.5        # everybody in a lane walks at the same speed
TAKEN = []          # (x, y, radius) of things standing on the pavement, so nobody stands inside them
FREEZE = {}         # set x offset -> [(first line, last line)] during which everybody there stands still


def _free(x, y, r=1.4):
    return all(math.hypot(x - a, y - b) > r + q for a, b, q in TAKEN)


def crowd(ox, rng, count=24, x_range=(-60, 60), y_range=(2.4, 4.6), tag="cr", scale=1.0, stand_y=None):
    """Townspeople along a street: most walk (one lane per direction), some chat in pairs or look at their phone."""
    order = list(range(TOWNSPEOPLE))
    rng.shuffle(order)
    x0, x1 = ox + x_range[0], ox + x_range[1]
    y0, y1 = y_range[0], max(y_range[1], y_range[0] + LANE)
    k, stand_y = 0, stand_y or y1 + 1.9
    while k < count // 3:   # standing people, off the lanes and clear of lamps, bins and bikes
        pair = rng.random() < 0.7 and k + 1 < count
        for _ in range(30):
            x = rng.uniform(x0, x1)
            if _free(x, stand_y, 3.0 if pair else 1.5):
                break
        else:
            break
        TAKEN.append((x, stand_y, 3.0 if pair else 1.5))
        for side in ((-1, 1) if pair else (0,)):
            p = townsperson(f"{tag}{k}", order[k % TOWNSPEOPLE])
            CROWD.append((p, {"do": "chat" if pair else "phone", "x": x + side * 1.7, "y": stand_y, "ox": ox,
                              "face": 62 * -side if pair else rng.uniform(-40, 40), "ph": rng.uniform(0, 6.3), "lead": side > 0}))
            k += 1
    loop, n = 2 * (x1 - x0), count - k
    for i in range(n):   # walkers share one loop: down one lane, back up the other, always a gap between them
        p = townsperson(f"{tag}{k}", order[k % TOWNSPEOPLE])
        s0 = loop * (i + rng.uniform(0, 0.55)) / n
        CROWD.append((p, {"do": "walk", "x0": x0, "x1": x1, "y0": y0, "y1": y1, "s": s0, "ox": ox, "ph": rng.uniform(0, 6.3)}))
        k += 1


HOLDS = ("cup", "donut", "phone")
PEOPLE = {}         # "id" of a person piece -> its parts (red threads are tied to them)


def held(name, parts, what, k=0):
    """Put a thing into the right hand of a figure (actor or person field "holds")."""
    if what == "phone":
        return figure.phone(name, parts["twistR"])
    g = P.Geo()
    if what == "cup":
        P.cup(g, (0, 0, -0.2), P.FAIR[k % len(P.FAIR)], 1.15)
    elif what in P.HELD:
        P.HELD[what](g)
    else:
        P.donut(g, (0, 0, 0), k)
    o = g.obj(name + "_held", parts["twistR"], (0, -0.30, -1.12))
    o.rotation_euler = (math.radians(90), 0, 0)
    return o


def _person(name, p, ox, rng):
    """Side figure with a job in the story. {"type": "person", "who": "Mom" | 7, "at": [x, y, z], "rot": 0 (faces the
    camera, 90 = right), "action": "wave", "face": "smile", "talk": true, "holds": "cup" | "donut" | "phone",
    "acts": [{"line": 5, "t": 0.5, "action": ..., "face": ..., "rot": ..., "to": [x, y]}], "freeze": [from, to], "show": [from, to]}"""
    who = p.get("who", rng.randrange(TOWNSPEOPLE))
    import faces
    ex = {"neutral"}
    for a in [p] + list(p.get("acts", [])):
        ex |= {a.get("face") or "neutral", faces.face_for(set(a.get("action", p.get("action", "idle")).split("+")))}
    ex = sorted(ex)
    if p.get("acc"):   # wears something on top of the usual clothes
        spec = characters.CHARACTERS[who] if isinstance(who, str) else figure.random_person(random.Random(f"brickhollow-{who % TOWNSPEOPLE}"))
        eyes = {"eclipse_glasses", "sunglasses"} & set(p["acc"])
        spec = dict(spec, acc=[a for a in spec.get("acc", []) if not (eyes and a in ("glasses", "round_glasses", "monocle"))] + list(p["acc"]),
                    card=[(.82, .14, .10), (.08, .30, .70), (.90, .60, .08), (.12, .50, .25)][sum(map(ord, name)) % 4])
        parts = figure.figure(name, spec, exprs=ex, cell=320, key=(who, tuple(p["acc"]), spec["card"], tuple(ex)))
    elif isinstance(who, str):
        parts = characters.build_extra(name, who, ex)
    else:
        parts = figure.figure(name, figure.random_person(random.Random(f"brickhollow-{who % TOWNSPEOPLE}")), exprs=ex, cell=320, key=(who % TOWNSPEOPLE, tuple(ex)))
    x, y, z = (list(p.get("at", [0, 0, 0])) + [0, 0, 0])[:3]
    h = p.get("holds")
    if h:
        held(name, parts, h, rng.randrange(9))
    if p.get("id"):
        PEOPLE[p["id"]] = parts
    TAKEN.append((ox + x, y, 1.2))
    CROWD.append((parts, {"do": "act", "p": p, "ox": ox, "at": (ox + x, y, z), "ph": rng.uniform(0, 6.3), "name": name}))
    return []


def _cycle(obj):
    """Repeat the keyed limb motion for the whole episode (a dozen keys instead of thousands)."""
    from render import all_fcurves
    for fc in all_fcurves(obj.animation_data.action):
        fc.modifiers.new("CYCLES")


def _lane(sp, s):
    """Position and heading on the walkers' loop at distance s."""
    ln = sp["x1"] - sp["x0"]
    s %= 2 * ln
    out = s < ln
    x = sp["x0"] + s if out else sp["x1"] - (s - ln)
    turn = min(1.0, (s if out else s - ln) / 2.0)   # the first two units after an end: over to the other lane
    turn = turn * turn * (3 - 2 * turn)
    a, b = (sp["y1"], sp["y0"]) if out else (sp["y0"], sp["y1"])
    return x, a + (b - a) * turn, (90 if out else -90) + (0 if out else 0), s


def _show_keys(objs, spans, last_frame):
    """objs are only visible during spans [(frame, frame)]."""
    for o in objs:
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=0)
        for a, b in spans:
            o.hide_render = False
            o.keyframe_insert("hide_render", frame=a)
            if b <= last_frame:
                o.hide_render = True
                o.keyframe_insert("hide_render", frame=b)


def animate_crowd(fps, last_frame, line_start, line_end, step=3):
    import faces
    import render

    def fr(sec):
        return int(round(sec * fps)) + 1
    for p, sp in CROWD:
        root, h = p["root"], p["height"]
        joints = [p["body"], p["head"]] + [p[j + s] for j in ("arm", "elbow", "twist", "leg", "knee") for s in "LR"]
        if sp["do"] == "act":
            _act(p, sp, fps, last_frame, line_start, line_end, step)
            continue
        fz = [(fr(line_start(a)), fr(line_end(b)) if b is not None else last_frame + 9) for a, b in FREEZE.get(sp["ox"], [])]

        def own(f):
            """The person's own time in seconds: it stands still while the town is frozen."""
            return (f - sum(min(f, b) - a for a, b in fz if f > a)) / fps
        frames = [f for f in range(1, last_frame + step, step) if not any(a < f < b for a, b in fz)]
        if fz:
            frames = sorted(set(frames) | {min(q, last_frame + step) for ab in fz for q in ab})
        if sp["do"] == "walk":
            stride = 3.6 * h
            root.rotation_mode = "XYZ"
            prev = None
            for f in frames if fz else sorted({1, last_frame + 1} | {fr(((k * (sp["x1"] - sp["x0"]) + d) - sp["s"]) / WALK_V) for k in range(12)
                                                                      for d in (0.0, 0.5, 1.0, 1.5, 2.0)} & set(range(1, last_frame + 1))):
                x, y, rz, s_ = _lane(sp, sp["s"] + own(f) * WALK_V)
                if prev is not None:
                    while rz < prev - 1:
                        rz += 360
                prev = rz
                root.location = (x, y, 0)
                root.keyframe_insert("location", frame=f)
                root.rotation_euler = (0, 0, math.radians(rz))
                root.keyframe_insert("rotation_euler", frame=f)
            for fc in render.all_fcurves(root.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
            if fz:
                for f in frames:
                    render.key_pose(p, f, render.pose(0.0, "walk", 0.0, gait=(sp["ph"] + own(f) * WALK_V) / stride))
            else:
                for i in range(13):
                    render.key_pose(p, 1 + stride / WALK_V * fps * i / 12, render.pose(0.0, "walk", 0.0, gait=i / 12))
        else:
            root.location = (sp["x"], sp["y"], 0)
            root.rotation_euler = (0, 0, math.radians(sp["face"]))
            loop = 6.0   # seconds
            act, talk = ("phone", False) if sp["do"] == "phone" else ("idle", True)
            if fz:
                for f in frames:
                    t = own(f)
                    render.key_pose(p, f, render.pose(t, act, sp["ph"], talk and (sp["lead"] == (t % loop < loop / 2))))
            else:
                for i in range(25):
                    t = loop * i / 24
                    a = render.pose(t, act, sp["ph"], talk and (sp["lead"] == (t < loop / 2)))
                    if i == 24:
                        a = first
                    first = a if i == 0 else first
                    render.key_pose(p, 1 + t * fps, a)
        if not fz:
            for o in joints:
                _cycle(o)
        # blinking, and moving lips while chatting
        t, mood = sp["ph"] % 3, "smile" if sp["do"] == "chat" or sp["ph"] > 3 else "neutral"
        render.key_face(p, 1, mood, "closed")
        f = 1 + t * fps
        while f < last_frame:
            if not any(a - 40 < f < b for a, b in fz):
                render.key_face(p, f, mood, "blink")
                render.key_face(p, f + 3, mood, "closed")
                if sp["do"] == "chat" and sp["lead"] == (((f - 1) / fps) % 6 < 3):
                    for i in range(8):
                        render.key_face(p, f + 8 + i * 4, mood, ("half", "open", "closed")[i % 3])
            f += (2.6 + sp["ph"] * 0.3) * fps
        render.set_interp(p["face"], "CONSTANT")
        if sp["do"] == "phone":
            figure.phone("cr", p["twistR"])
    for q, p, ox in WALKERS:
        _walk_tower(q, p, ox, fps, last_frame, line_start, line_end)


def _act(p, sp, fps, last_frame, line_start, line_end, step):
    """Animate a "person" piece: follows its list of acts, blends between them, walks to "to" points."""
    import faces
    import render
    d, h, ph = sp["p"], p["height"], sp["ph"]
    end = last_frame / fps + 0.2
    acts = [dict(d, line=None)] + sorted(d.get("acts", []), key=lambda a: (a["line"], a.get("t", 0)))
    cues, cur = [], {"action": "idle", "face": None, "rot": 0, "talk": False}
    for a in acts:
        t0 = 0.0 if a["line"] is None else line_start(a["line"]) + a.get("t", 0) * (line_end(a["line"]) - line_start(a["line"]))
        cur = dict(cur, **{k: a[k] for k in ("action", "face", "rot", "talk", "seat", "key") if k in a}, to=None if a["line"] is None else a.get("to"), t0=t0,
                   dur=a.get("dur"))
        if "action" in a and "face" not in a and a["line"] is not None:
            cur["face"] = None
        cues.append(cur)
    fz = [(line_start(a), line_end(b) if b is not None else 1e9) for a, b in ([d["freeze"]] if d.get("freeze") else FREEZE.get(sp["ox"], []))]
    sh = d.get("show")
    va = line_start(sh[0]) if sh and sh[0] is not None else 0.0
    vb = line_end(sh[1]) if sh and len(sh) > 1 and sh[1] is not None else end
    pos, rz0, prev, last_key = sp["at"], math.radians(d.get("rot", 0)), None, None
    root = p["root"]
    f0, f1 = max(1, int(va * fps) - 1), min(last_frame, int(vb * fps) + 2)
    state, face_keys = {}, None
    for i, c in enumerate(cues):   # where each cue starts and ends (walks)
        c["from"] = pos
        if c["to"]:
            c["goal"] = (sp["ox"] + c["to"][0], c["to"][1], c["to"][2] if len(c["to"]) > 2 else pos[2])
            c["dist"] = math.dist(pos, c["goal"])
            c["dur"] = c["dur"] or c["dist"] / 3.0
            c["fly"] = len(c["to"]) > 2   # [x, y, z]: floats there without walking
            c["dir"] = math.atan2(c["goal"][0] - pos[0], -(c["goal"][1] - pos[1]))
            pos = c["goal"]
    f = f0
    while f <= f1:
        t = (f - 1) / fps
        i = max(k for k, c in enumerate(cues) if c["t0"] <= t + 1e-6)
        c = cues[i]
        fa = next((a for a, b in fz if a <= t < b), None)
        hold = fa is not None
        action = c["action"]
        alive = not hold or "acts" in d and c["t0"] > fa   # an own cue during the freeze breaks the statue
        tt = (t if alive else fa) - c["t0"] if c["t0"] > 0 else (t if alive else fa) + ph
        rz, at, gait = math.radians(c["rot"]), c["from"], None
        if d.get("orbit"):   # walks in a circle around "c" (people pushing a capstan)
            ob = d["orbit"]
            a = math.radians(ob.get("a0", 0) + ob["dps"] * (f - 1) / fps)
            at = (sp["ox"] + ob["c"][0] + ob["r"] * math.cos(a), ob["c"][1] + ob["r"] * math.sin(a), sp["at"][2])
            rz = a + (math.pi if ob["dps"] > 0 else 0)
            gait = abs(math.radians(ob["dps"])) * ob["r"] * (f - 1) / fps / (3.6 * h)
        if c["to"]:
            k = min(1.0, max(0.0, tt / c["dur"]))
            at = tuple(a + (b - a) * k for a, b in zip(c["from"], c["goal"]))
            if c["fly"]:
                pass
            elif k < 1:
                rz, gait = c["dir"], c["dist"] * k / (3.6 * h)
                action = action if {"walk", "run"} & set(action.split("+")) else "walk"
            elif {"walk", "run"} & set(action.split("+")):
                action = "idle"
        frozen = not alive or "freeze" in action.split("+")
        ps = render.pose(tt, action, ph, bool(c["talk"]) and not frozen, gait=gait, seat=c.get("seat", render.SEAT), height=h)
        if prev and i and t - c["t0"] < 0.3 and alive:
            m = (t - c["t0"]) / 0.3
            ps = render.mix_pose(prev, ps, m * m * (3 - 2 * m))
        elif alive or prev is None:
            prev = ps
        sig = (repr(ps), at, rz)
        if sig != last_key or f + step > f1:
            render.key_pose(p, f, ps)
            root.location, root.rotation_euler = at, (0, 0, rz)
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_euler", frame=f)
            held = False
        if p.get("key"):
            figure.turn_key(p, f, step, fps, 0.0 if frozen else c.get("key", 1.0))
        last_key = sig
        expr = c["face"] or faces.face_for(set(c["action"].split("+")))
        st = "closed" if frozen else render.mouth_state(t, expr, bool(c["talk"]), ph)
        if (expr, st) != face_keys:
            render.key_face(p, f, expr, st)
            face_keys = (expr, st)
        f += step
    for o in [root] + [p["body"], p["head"]] + [p[j + s] for j in ("arm", "elbow", "twist", "leg", "knee") for s in "LR"]:
        render.set_interp(o, "LINEAR")
    render.set_interp(p["face"], "CONSTANT")
    if sh:
        objs = [o for o in bpy.data.objects if o.name.startswith(sp["name"] + "_") and o.type == "MESH"]
        _show_keys(objs, [(f0 + 1, f1)], last_frame)
        for o in objs:
            render.set_interp(o, "CONSTANT") if o is not p["face"] else None


def _walk_tower(q, p, ox, fps, last_frame, line_start, line_end):
    """keys: [{"line", "t", "at", "rot", "lean" (degrees towards its front), "crouch" 0..1, "dur"}]; it takes real
    steps whenever "at" changes. Moves in ticks like a second hand when "ticks" is true."""
    x, y = (list(p.get("at", [0, 0])) + [0, 0])[:2]
    now = {"x": ox + x, "y": y, "rot": p.get("rot", 0), "lean": p.get("lean", 0), "crouch": p.get("crouch", 0)}
    segs, scale = [], p.get("scale", 1.0)
    for k in sorted(p.get("keys", []), key=lambda k: (k["line"], k.get("t", 0))):
        t0 = line_start(k["line"]) + k.get("t", 0) * (line_end(k["line"]) - line_start(k["line"]))
        goal = dict(now, **{a: k[a] for a in ("rot", "lean", "crouch") if a in k})
        if "at" in k:
            goal.update(x=ox + k["at"][0], y=k["at"][1])
        segs.append((t0, max(k.get("dur", 1.5), 0.04), now, goal))
        now = goal
    first = dict(segs[0][2]) if segs else now
    root, parts = q["root"], [q["body"]] + [q[a + s] for a in ("thigh", "shin", "foot") for s in "LR"]
    phase, last = 0.0, None
    for f in range(1, last_frame + 2, 2):
        t, st, moving = (f - 1) / fps, first, None
        for t0, dur, a, b in segs:
            if t >= t0:
                m = min(1.0, (t - t0) / dur)
                if p.get("ticks"):   # half a second per tick: quick move, then rest
                    n = max(1, round(dur / 0.5))
                    m = min(1.0, (math.floor(m * n) + min(1.0, (m * n % 1) * 3)) / n)
                dist = math.hypot(b["x"] - a["x"], b["y"] - a["y"])
                if not dist:
                    m = m * m * (3 - 2 * m)
                st = {k: a[k] + (b[k] - a[k]) * m for k in a}
                moving = dist * m / (20 * scale) if dist and m < 1 else None
        if st == last and moving is None:
            continue
        last = st
        pose = P.pose_walker(q, moving, math.radians(st["lean"]), st["crouch"])
        root.location = (st["x"], st["y"], 0)
        root.rotation_euler = (0, 0, math.radians(st["rot"]))
        for o in [root] + parts:
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    import render
    for o in [root] + parts:
        render.set_interp(o, "LINEAR")


def check_places(shots, specs, default_set, seat, fps):
    """Nobody floats, sits on air or stands inside furniture. Runs before the cast exists, so rays only hit the set.

    A sitting actor without "seat" gets the height of the furniture below; if there is none, a chair is put there."""
    parked = [(r, r.location.copy()) for r in [p["root"] for p, _ in CROWD] + [q["root"] for q, *_ in WALKERS]]
    for r, _ in parked:   # they only move to their places later; until then they stand at the origin
        r.location.z = -500
    bpy.context.view_layer.update()
    dg, scene, chairs = bpy.context.evaluated_depsgraph_get(), bpy.context.scene, {}

    def blocked(cam, head):
        """Something solid between the camera and a face?"""
        d = [b - a for a, b in zip(cam, head)]
        ln = math.sqrt(sum(v * v for v in d))
        u, start, left = [v / ln for v in d], cam, max(0.1, ln - 1.4)
        for _ in range(6):
            hit, loc, _, _, ob, _ = scene.ray_cast(dg, start, u, distance=left)
            if not hit:
                return None
            if ob.name.split(".")[0] not in ("beam", "beamdisc", "bubble"):   # light and air hide nobody
                return ob.name
            left -= math.dist(start, loc) + 0.02
            if left <= 0:
                return None
            start = tuple(p + 0.02 * v for p, v in zip(loc, u))
        return None

    def down(x, y, z):
        for _ in range(8):   # fog and light carry nobody and stand in nobody's way
            hit, loc, _, _, ob, _ = scene.ray_cast(dg, (x, y, z), (0, 0, -1))
            if not hit or ob.name.split(".")[0] not in ("beam", "beamdisc", "bubble"):
                break
            z = loc.z - 0.02
        return loc.z if hit else None
    for s, shot in zip(shots, specs):
        ox = SET_OFFSET[shot.get("set", default_set)]
        import render
        cam = shot.get("camera", "wide")
        focus = cam.rstrip("!").partition(":")[2].split(">")[-1]
        if focus in shot["actors"]:   # close-ups: the face must not be hidden by furniture, poles or walls
            fr_, loc, aim, _ = render.camera_path(cam, shot["actors"], ox, shot.get("path"))[-1]
            half, ceil = ROOM_HALF_WIDTH.get(shot.get("set", default_set)), ROOM_CEIL.get(shot.get("set", default_set))
            if half:
                loc = (min(max(loc[0], ox - half), ox + half),) + tuple(loc[1:])
            if ceil:
                loc = (loc[0], max(loc[1], ROOM_FRONT + 1.5), min(loc[2], ceil - 0.6))
            what = blocked(loc, render.head_pos(shot["actors"], focus, ox, end=True))
            if what:
                print(f"WARN line {s['line'] + 1} shot {s['shot'] + 1}: {what} stands between the camera and {focus}'s face")
        for who, a in shot["actors"].items():
            acts, x, y, z = set(a.get("action", "idle").split("+")), a.get("x", 0) + ox, a.get("y", 0), a.get("z", 0)
            tag = f"line {s['line'] + 1} shot {s['shot'] + 1} {who}"
            if acts & {"sit", "type"}:
                if "seat" in a:
                    continue
                top = down(x, y, z + 2.4)
                if top is not None and 0.7 < top - z < 2.2:
                    a["seat"] = top - z
                else:
                    fc = a.get("face", "front")
                    rz = math.radians({"front": 0, "back": 180, "left": -90, "right": 90}.get(fc, 0) if isinstance(fc, str) else fc)
                    chairs.setdefault((round(x, 2), round(y, 2), z, round(rz, 2)), []).append(
                        (int(round(s["start"] * fps)) + 1, int(round(s["end"] * fps)) + 1))
            elif not a.get("air"):   # "air": true = floats on purpose
                top = down(x, y, z + 4.6)
                if top is not None and abs(top - z) > 0.35:
                    print(f"WARN {tag}: " + (f"stands inside something {top - z:.1f} high" if top > z else f"floats {z - top:.1f} above the ground"))
    for r, loc in parked:
        r.location = loc
    for (x, y, z, rz), spans in chairs.items():
        _show_keys([P.chair(x, y, rz, z=z, name="autochair")], spans, 10 ** 9)


# ---------------------------------------------------------------- street dressing: the small things that make a street real
# Jeremy 18.12.2026: "noch viel umfangreicher / detaillierter". Power poles with sagging wires and birds, hydrants,
# trash bins, mailboxes, manholes, crosswalks, a bus stop, bikes, flower beds, garden gnomes, balls, kerb puddles.
def street_dressing(ox, rng, tag, road_y=-5.5, curb_y=-2.2, night=False, snow=False):
    dark = (0.16, 0.16, 0.18, 1)
    wood = (0.42, 0.3, 0.2, 1)
    poles = [ox + px + rng.uniform(-1.5, 1.5) for px in range(-84, 85, 24)]   # power line along the front gardens
    for k, x in enumerate(poles):
        P.power_pole(x, 7.0)
        TAKEN.append((x, 7.0, 0.5))
        if k:
            for sx in (-0.12, 0, 0.12):
                P.wire((poles[k - 1], 6.75 + sx, 17.5), (x, 6.75 + sx, 17.5), 1.5)
            for j in range(rng.randint(0, 3)):
                f = rng.uniform(0.15, 0.85)
                P.bird(poles[k - 1] + f * (x - poles[k - 1]), 6.75, 17.5 - 6 * f * (1 - f))
    # road: manholes, crosswalks, a puddle or two, drain grates at the curb (all under the snow in winter)
    for k, mx in enumerate(() if snow else (-45, -12, 21, 50)):
        _cylinder(f"{tag}mh{k}", 0.75, 0.04, (ox + mx + rng.uniform(-3, 3), road_y + rng.uniform(-1.5, 1.5), 0.08),
                  (0, 0, 0), (0.2, 0.2, 0.22, 1), None)
    for cx in () if snow else (-36, 36):
        for j in range(6):
            box(f"{tag}zebra{cx}{j}", (0.7, 5.6, 0.05), (ox + cx - 2.5 + j * 1.0, road_y, 0.07), (0.95, 0.95, 0.95, 1), bevel=0)
    for k in range(0 if snow else 6):
        box(f"{tag}grate{k}", (1.0, 0.45, 0.04), (ox + rng.uniform(-55, 55), curb_y - 0.4, 0.07), (0.1, 0.1, 0.1, 1), bevel=0)
    # sidewalk / lawn edge props (kept out of the middle x -10..10 where the actors usually stand)
    def spot(lo=12, hi=58, r=1.5):
        for _ in range(40):
            x = ox + rng.choice((-1, 1)) * rng.uniform(lo, hi)
            if _free(x, 6.2, r):
                break
        TAKEN.append((x, 6.2, r))
        return x
    for k in range(3):
        P.hydrant(spot(), 6.0)
    for k in range(5):  # bins in pairs
        x = spot(r=2.8)
        for j, col in enumerate(((0.05, 0.17, 0.07), (0.04, 0.10, 0.30))):
            P.bin_(x - 1 + j * 1.95, 6.4, col)
    for k in range(4):
        P.bike(spot(r=2.6), 6.2, rng.choice([(.6, .04, .05), (.04, .2, .5), (.05, .3, .15)]), rng.uniform(-0.2, 0.2))
    for k in range(0 if snow else 10):  # flower beds along the lawns
        x = spot(6, 60)
        for j in range(rng.randint(4, 7)):
            c = rng.choice(((1.0, 0.35, 0.4, 1), (1.0, 0.85, 0.2, 1), (0.95, 0.95, 1.0, 1), (0.7, 0.4, 0.9, 1), (1.0, 0.55, 0.15, 1)))
            fx, fy = x + rng.uniform(-1.2, 1.2), 7.8 + rng.uniform(-0.4, 0.4)
            box(f"{tag}stem{k}{j}", (0.06, 0.06, 0.5), (fx, fy, 0.25), (0.2, 0.5, 0.2, 1), bevel=0)
            box(f"{tag}fl{k}{j}", (0.3, 0.3, 0.2), (fx, fy, 0.55), c, bevel=0.06)
    for k in range(4):  # garden gnomes and balls: tiny bits of life
        x = spot(6, 55)
        if k % 2:
            box(f"{tag}gn{k}", (0.4, 0.35, 0.6), (x, 8.6, 0.3), (0.2, 0.35, 0.7, 1), bevel=0.06)
            box(f"{tag}gnh{k}", (0.3, 0.3, 0.3), (x, 8.6, 0.75), (0.96, 0.8, 0.65, 1), bevel=0.05)
            box(f"{tag}gnc{k}", (0.32, 0.32, 0.4), (x, 8.6, 1.05), (0.85, 0.15, 0.15, 1), bevel=0.04)
        else:
            _cylinder(f"{tag}ball{k}", 0.35, 0.7, (x, 8.4, 0.35), (0, 0, 0), rng.choice(_SHIRTS), None)
    # bus stop with a bench and timetable
    bx = ox + rng.choice((-1, 1)) * rng.uniform(25, 45)
    P.bus_stop(bx, 7.2, snow, night)
    TAKEN.append((bx, 6.4, 5.0))
    if night:
        _point(f"{tag}bslight", (bx, 6.6, 6.6), 500, (0.9, 0.95, 1.0))


import places  # noqa: E402  (needs the helpers above)

BUILDERS.update(places.BUILDERS)
