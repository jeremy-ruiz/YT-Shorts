"""Detailed ready-made places: cafeteria, gym, train, basement, rooftop, neon street, forest, beach, park.

Same scale as props3d (figure 5.4, door 6.4, seat 1.2, table 2.7). Every builder takes (ox, rng). The middle
(x -3..3, y -3..3) stays free for the actors. EMPTY holds the places that must have no side figures ("empty_sets").
"""
import math
import random

import bpy
import numpy as np

import props3d as P
import sets as S
from geo import Geo, mat
from props3d import BLACK, BRASS, DWOOD, OFF, STEEL, WHITE, WOOD, dark, light, put, text

EMPTY = set()
NEONS = [(1.0, .08, .40), (.05, .65, 1.0), (1.0, .45, .04), (.45, .12, 1.0), (.08, 1.0, .45), (1.0, .80, .10)]
METAL = lambda c=STEEL: mat(c, "metal")
R90 = math.pi / 2


def folk(place, ox, rng, spots):
    """Side figures: [(x, y, z, rot, action, extra fields)], each a different townsperson."""
    if place in EMPTY:
        return
    want = {"cafeteria": ("teen", "adult"), "gym": ("teen", "kid", "adult")}.get(place)
    who = rng.sample(range(S.TOWNSPEOPLE), S.TOWNSPEOPLE)
    if want:   # school: pupils first, grown-ups only behind the counter
        who.sort(key=lambda k: want.index(age(k)) if age(k) in want else 9)
        if place == "cafeteria":
            staff = [k for k in who if age(k) == "adult"][:2]
            who = staff + [k for k in who if k not in staff]
    for k, (w, (x, y, z, r, act, more)) in enumerate(zip(who, spots)):
        S._person(f"{place}p{k}", dict({"who": w, "at": [x, y, z], "rot": r, "action": act}, **more), ox, rng)


def age(k):
    """Age group of townsperson k (same first dice as figure.random_person)."""
    r = random.Random(f"brickhollow-{k}")
    r.random()
    return r.choice(["kid", "teen", "teen", "adult", "adult", "adult", "old"])


def floor(size, at, col, pattern, rough=None, scale=1.0):
    o = S.box("floor2", size, at, tuple(col) + (1,), bevel=0)
    m = S.pattern_material(tuple(col) + (1,), pattern, scale)
    if rough is not None:
        m = m.copy()
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = rough
    o.data.materials[0] = m
    return o


def tower_mat(col, seed, warm=True):
    """City block at night: a grid of windows, some lit, each with its own brightness."""
    m = bpy.data.materials.new("block")
    m.use_nodes = True
    nt, L = m.node_tree, m.node_tree.links
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = tuple(col) + (1,)
    b.inputs["Roughness"].default_value = .7
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])

    def op(kind, a, c=0.0):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate((a, c)):
            if hasattr(v, "links"):
                L.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]
    u = op("DIVIDE", op("ADD", sep.outputs[0], sep.outputs[1]), 1.5)
    w = op("DIVIDE", sep.outputs[2], 2.4)
    inside = op("MULTIPLY", op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", op("FRACT", u), .5)), .30),
                op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", op("FRACT", w), .5)), .28))
    com, wn = nt.nodes.new("ShaderNodeCombineXYZ"), nt.nodes.new("ShaderNodeTexWhiteNoise")
    L.new(op("FLOOR", u), com.inputs[0])
    L.new(op("FLOOR", w), com.inputs[1])
    com.inputs[2].default_value = seed
    L.new(com.outputs[0], wn.inputs["Vector"])
    lit = op("MULTIPLY", op("GREATER_THAN", wn.outputs[0], .58), op("SUBTRACT", wn.outputs[0], .35))
    b.inputs["Emission Color"].default_value = (1.0, .70, .34, 1) if warm else (.62, .80, 1.0, 1)
    L.new(op("MULTIPLY", op("MULTIPLY", inside, lit), 3.2), b.inputs["Emission Strength"])
    if hasattr(m.cycles, "emission_sampling"):
        m.cycles.emission_sampling = "NONE"
    return m


def skyline(ox, rng, y0=45, base=-80, count=30, spread=75, top=(2, 38)):
    """City blocks with ledges, window grids, water tanks, masts and a few big signs."""
    for i in range(count):
        x, y = ox + (i + rng.random()) / count * 2 * spread - spread, y0 + rng.uniform(0, 60)
        w, d, z = rng.uniform(7, 14), rng.uniform(7, 12), rng.uniform(*top)
        c = rng.choice([(.035, .040, .070), (.060, .045, .070), (.030, .035, .050), (.070, .045, .040)])
        g, h = Geo(), z - base
        g.box((w, d, h), (0, 0, -h / 2), tower_mat(c, i * 7.3, rng.random() < .7))
        m = mat(dark(c, 1.5), "cloth")
        g.box((w + .5, d + .5, .7), (0, 0, .1), m)
        k = rng.randrange(4)
        if k == 0:
            g.box((w * .6, d * .6, 3.5), (0, 0, 2), tower_mat(c, i * 3.1))
            g.cyl(.12, 7, (0, 0, 7), m)
            g.ball(.35, (0, 0, 10.6), mat((1, .05, .04), glow=14), seg=8)
        elif k == 1:
            g.cyl(1.5, 2.6, (w * .2, 0, 3.4), m, seg=14)
            g.cyl(1.7, 1.1, (w * .2, 0, 5.2), m, r2=.1, seg=14)
            for sx in (-1, 1):
                g.box((.2, .2, 2.4), (w * .2 + sx, -.8, 1.2), m)
        elif k == 2:
            for q in range(3):
                g.box((1.6, 1.6, 1.4), (-w * .3 + q * w * .3, 0, .9), m)
        put(g, f"block{i}", (x, y, z))
        if rng.random() < .22:
            text(rng.choice(["HOTEL", "RADIO", "BANK", "CINEMA"]), (x, y - d / 2 - .3, z - 2.2), 2.3, rng.choice(NEONS), 7)


# ---------------------------------------------------------------- indoor helpers
def wainscot(ox, w, back, col, h=3.6, front=-24):
    """Tiled lower wall with a coloured line on top (back and both sides)."""
    g, a, b = Geo(), mat(light(col, .55), "leather"), mat(col)
    joint = mat(light(col, .25))
    g.box((w, .1, h), (0, back - .05, h / 2), a)
    g.box((w, .16, .22), (0, back - .08, h), b)
    for k in range(int(w / 1.2)):
        g.box((.03, .11, h), (-w / 2 + k * 1.2, back - .06, h / 2), joint)
    for z in (1.2, 2.4):
        g.box((w, .11, .03), (0, back - .06, z), joint)
    for sx in (-1, 1):
        x, ln, cy = sx * (w / 2 - .05), back - front, (back + front) / 2
        g.box((.1, ln, h), (x, cy, h / 2), a)
        g.box((.16, ln, .22), (x - sx * .03, cy, h), b)
        for k in range(int(ln / 1.2)):
            g.box((.11, .03, h), (x - sx * .01, front + k * 1.2, h / 2), joint)
        for z in (1.2, 2.4):
            g.box((.11, ln, .03), (x - sx * .01, cy, z), joint)
    return put(g, "wains", (ox, 0, 0))


def side_window(x, y, z, side, w=4.6, h=4.6, sky=(.55, .78, 1.0), glow=2.2):
    """Bright window in a side wall (side -1 = left) with frame, bars, sill and radiator."""
    g, f = Geo(), mat(WHITE)
    g.box((.05, w, h), (0, 0, 0), mat(sky, glow=glow))
    for q in (-1, 1):
        g.rbox((.24, .24, h + .4), (-side * .08, q * w / 2, 0), f, .04)
        g.rbox((.24, w + .4, .24), (-side * .08, 0, q * h / 2), f, .04)
    for q in (-1, 1):
        g.box((.14, .12, h), (-side * .05, q * w / 6, 0), f)
    g.box((.14, w, .12), (-side * .05, 0, h * .12), f)
    g.rbox((.6, w + .7, .14), (-side * .25, 0, -h / 2 - .1), f, .04)
    for k in range(9):
        g.rbox((.3, .34, 1.6), (-side * .28, -w * .4 + k * w * .1, -z + 1.3), mat(OFF), .08)
    return put(g, "swin", (x, y, z))


def poster(x, y, z, w, h, title, col, kind=0, name="poster"):
    g = Geo()
    g.rbox((w, .06, h), (0, 0, 0), mat(col), .02)
    g.box((w * .86, .02, h * .56), (0, -.04, -h * .1), mat(light(col, .6)))
    if kind == 0:   # apple
        g.ball(w * .2, (0, -.06, -h * .1), mat((.55, .03, .03)), scale=(1, .15, 1))
        g.box((.05, .05, .2), (0, -.08, -h * .1 + w * .22), mat(DWOOD))
    elif kind == 1:   # ball
        g.ball(w * .2, (0, -.06, -h * .1), mat((.75, .25, .03)), scale=(1, .15, 1))
        g.torus(w * .1, .012, (0, -.1, -h * .1), mat(BLACK), r=(R90, 0, 0))
    else:   # star
        pts = [((.24 if i % 2 == 0 else .1) * w * math.sin(i * math.pi / 5), (.24 if i % 2 == 0 else .1) * w * math.cos(i * math.pi / 5)) for i in range(9, -1, -1)]
        g.poly(pts, .03, mat((.9, .6, .05)), at=(0, -.09, -h * .1))
    o = put(g, name, (x, y, z))
    text(title, (0, -.06, h * .34), min(.5, 1.5 * w / len(title)), WHITE).parent = o
    return o


def vending(x, y, col, rng, name="vend"):
    g, m = Geo(), mat(col)
    g.rbox((3.0, 2.0, 6.2), (0, 0, 3.15), m, .1)
    g.box((2.0, .06, 4.0), (-.3, -1.0, 3.8), mat((.10, .11, .13), glow=.4))
    for r in range(5):
        g.box((2.0, .3, .06), (-.3, -1.1, 2.05 + r * .76), mat(STEEL, "metal"))
        for k in range(5):
            c, at = rng.choice(P.FAIR + P.SIDINGS[:4]), (-1.08 + k * .39, -1.1, 2.36 + r * .76)
            if r % 2:
                g.cyl(.13, .5, at, mat(c, "leather", glow=.25), seg=10)
            else:
                g.rbox((.3, .14, .5), at, mat(c, glow=.25), .05)
    for sx in (-1.36, .76):
        g.rbox((.1, .34, 4.2), (sx, -1.12, 3.8), m, .03)
    g.box((2.1, .02, 4.0), (-.3, -1.27, 3.8), mat((.8, .9, 1), "glass"))
    g.rbox((2.4, .2, .7), (-.2, -1.0, 1.0), mat(BLACK), .05)
    g.rbox((.5, .1, 1.5), (1.12, -1.02, 3.9), mat((.03, .03, .035)), .04)
    for k in range(9):
        g.rbox((.1, .05, .1), (.98 + .14 * (k % 3), -1.08, 3.6 + .16 * (k // 3)), mat(OFF, glow=.4), .02)
    g.box((.36, .03, .16), (1.12, -1.08, 4.4), mat((.1, .9, .3), glow=3))
    g.rbox((2.8, .14, .7), (0, -1.0, 6.0 - .25), mat(light(col, .3), glow=1.6), .05)
    o = put(g, name, (x, y, 0))
    text(rng.choice(["SNACKS", "COLD DRINKS", "SODA"]), (0, -1.1, 5.75), .4, WHITE, 3).parent = o
    return o


def lunch(g, x, y, z, rng, turn=1):
    """Tray with a plate of food, a milk carton and an apple."""
    g.rbox((1.35, .95, .07), (x, y, z + .04), mat(rng.choice([(.45, .12, .05), (.05, .20, .35), (.10, .28, .12)])), .03)
    g.torus(.62, .03, (x, y, z + .1), mat((.3, .3, .3)), sc=(1, .68), seg=20)
    g.cyl(.33, .05, (x - .2, y, z + .11), mat(WHITE, "leather"), seg=18)
    k = rng.randrange(3)
    if k == 0:   # pizza slice
        g.poly([(-.2, 0), (.2, 0), (0, .44)], .06, mat((.75, .42, .08), "cloth"), at=(x - .2, y - .16, z + .2), r=(-R90, 0, 0))
        g.cyl(.045, .42, (x - .2, y - .17, z + .18), mat((.42, .20, .06), "cloth"), r=(0, R90, 0), seg=8)
        for a, b in ((-.08, -.05), (.07, -.02), (0, .1)):
            g.cyl(.05, .03, (x - .2 + a, y + b, z + .21), mat((.5, .05, .03)), seg=10)
    elif k == 1:   # burger
        g.ball(.21, (x - .2, y, z + .26), mat((.55, .27, .08)), scale=(1, 1, .7))
        g.cyl(.22, .07, (x - .2, y, z + .24), mat((.12, .04, .02), "cloth"), seg=14)
        g.cyl(.24, .03, (x - .2, y, z + .29), mat((.15, .42, .05), "cloth"), seg=9)
    else:   # spaghetti
        for q in range(4):
            g.torus(.19 - q * .035, .028, (x - .2, y, z + .15 + q * .035), mat((.80, .58, .20)), seg=14)
        g.ball(.13, (x - .2, y, z + .27), mat((.45, .05, .02), "cloth"), scale=(1, 1, .6))
    g.rbox((.24, .24, .4), (x + .38, y + .18, z + .28), mat(WHITE), .03)
    g.box((.25, .25, .12), (x + .38, y + .18, z + .25), mat((.05, .25, .65)))
    g.rbox((.05, .24, .12), (x + .38, y + .18, z + .52), mat(WHITE), .01)
    g.ball(.12, (x + .36, y - .22, z + .2), mat((.6, .04, .03)), seg=10)


def canteen_table(x, y, col, rng, seats=4, name="ctable"):
    g, st = Geo(), mat((.25, .26, .28), "metal")
    g.rbox((8.2, 2.5, .2), (0, 0, 2.6), mat(col), .09)
    g.rbox((8.28, 2.58, .09), (0, 0, 2.59), mat((.12, .12, .13)), .04)
    for sx in (-2.9, 2.9):
        g.tube([(sx, -2.1, .12), (sx, -.5, .12), (sx, 0, 2.45), (sx, .5, .12), (sx, 2.1, .12)], .09, st)
        for sy in (-2.1, 2.1):
            g.tube([(sx, sy, .1), (sx, sy, 1.1)], .09, st)
            g.cyl(.14, .1, (sx, sy, .05), mat(BLACK), seg=10)
    for sy in (-2.1, 2.1):
        g.rbox((8.0, 1.0, .16), (0, sy, 1.12), mat(col), .07)
    for k in range(seats):
        lunch(g, -2.9 + k * 1.95, .55 * (1 if k % 2 else -1), 2.7, rng)
    for q in (-.3, .3):
        g.cyl(.12, .5, (3.5, q, 2.95), mat((.6, .04, .03) if q < 0 else (.8, .5, .04)), r2=.09, seg=12)
        g.cyl(.04, .2, (3.5, q, 3.28), mat(WHITE), r2=.015, seg=8)
    return put(g, name, (x, y, 0))


def cafeteria(ox, rng):
    wall = rng.choice([(.80, .70, .45), (.50, .68, .62), (.78, .52, .42)])
    team = rng.choice([(.03, .16, .40), (.42, .04, .04), (.03, .25, .12)])
    S._room(ox, 26, 14, 11, wall + (1,), (.6, .6, .58, 1))
    S._pattern_last_floor((.52, .50, .46, 1), {"floor_pattern": "tiles"})
    P.trim(ox, 26, 14, 11)
    wainscot(ox, 26, 14, team)
    # serving counter: steel front, tray rail, pans of food under a glass guard and heat lamps
    g, st, front = Geo(), METAL(), mat(team)
    g.rbox((16, 2.2, 2.8), (0, 0, 1.5), mat((.40, .42, .44), "leather"), .06)
    for k in range(8):
        g.rbox((1.8, .08, 1.9), (-7 + k * 2, -1.12, 1.5), front, .04)
    g.box((16, .1, .25), (0, -1.1, .15), mat(BLACK))
    g.rbox((16.3, 2.4, .14), (0, 0, 2.95), st, .04)
    for q in range(3):
        g.cyl(.06, 16, (0, -1.4 - q * .3, 2.75), st, r=(0, R90, 0), seg=8)
    for k in range(5):
        g.box((.1, .9, .1), (-7 + k * 3.5, -1.65, 2.62), st)
    foods = [((.07, .35, .04), 0), ((.80, .55, .15), 1), ((.45, .06, .02), 0), ((.80, .70, .45), 1), ((.70, .28, .03), 0), ((.35, .15, .05), 1)]
    rng.shuffle(foods)
    for k, (c, kind) in enumerate(foods):
        x = -5.6 + k * 1.75
        g.rbox((1.55, 1.3, .16), (x, .1, 3.05), st, .04)
        g.box((1.35, 1.1, .1), (x, .1, 3.1), mat(dark(c), "cloth"))
        for j in range(34 if kind == 0 else 16):
            r = .1 if kind == 0 else .17
            g.ball(r * rng.uniform(.8, 1.15), (x + rng.uniform(-.55, .55), .1 + rng.uniform(-.42, .42), 3.17), mat(tuple(v * rng.choice((.85, 1, 1.15)) for v in c), "cloth"), scale=(1, 1, .7), seg=7)
        g.tube([(x + .35, .1, 3.25), (x + .5, .45, 3.75)], .03, st)
        g.cyl(.4, .4, (x, .1, 5.3), mat((.45, .04, .03)), r2=.13, seg=16)
        g.cyl(.3, .04, (x, .1, 5.1), mat((1, .6, .25), glow=9), seg=14)
        g.tube([(x, .1, 5.5), (x, .1, 6.6)], .025, mat(BLACK), seg=5)
    g.box((11, .04, 1.1), (-1.2, -.85, 3.9), mat((.8, .92, 1), "glass"))
    g.tube([(-6.8, -.85, 4.47), (4.3, -.85, 4.47)], .05, st)
    for x in (-6.8, -1.2, 4.3):
        g.tube([(x, -.85, 3.0), (x, -.85, 4.47)], .05, st)
    for q in range(7):   # trays, plates, register
        g.rbox((1.3, 1.0, .06), (-7.3, 0, 3.08 + q * .08), mat([(.45, .12, .05), (.05, .20, .35)][q % 2]), .02)
        g.cyl(.4, .05, (5.1, .2, 3.08 + q * .06), mat(WHITE, "leather"), seg=18)
    g.rbox((1.3, 1.2, .5), (6.9, 0, 3.3), mat((.12, .12, .14)), .06)
    g.rbox((1.1, .12, .7), (6.9, .3, 4.0), mat((.1, .3, .4), glow=1.2), .04, r=(-.2, 0, 0))
    for k in range(12):
        g.rbox((.16, .16, .06), (6.55 + .22 * (k % 4), -.35 + .2 * (k // 4), 3.58), mat(OFF), .02)
    put(g, "counter", (ox, 11.2, 0))
    S.TAKEN.append((ox, 11.2, 8))
    # chalk menu boards
    items = [["TODAY", "Pizza 2.50", "Tacos 3.00"], ["SOUP", "Tomato", "Mystery ???"], ["DESSERT", "Jelly", "Banana pie"]]
    for k, it in enumerate(items):
        g = Geo()
        g.rbox((4.6, .16, 2.9), (0, 0, 0), mat(WOOD, "wood"), .05)
        g.box((4.2, .06, 2.5), (0, -.08, 0), mat((.025, .035, .03), "cloth"))
        o = put(g, "menu", (ox - 5 + k * 5, 13.8, 8.2))
        for j, t in enumerate(it):
            text(t, (0, -.14, .75 - j * .72), .62 if j == 0 else .46, (1, .72, .2) if j == 0 else WHITE, 1.2).parent = o
    vending(ox + 11, 12.6, (.45, .03, .04), rng)
    vending(ox - 11, 12.6, (.03, .12, .42), rng)
    col = rng.choice([(.62, .60, .55), (.62, .28, .05), (.08, .25, .50), (.55, .42, .22)])
    for x in (-7.6, 7.6):
        for y in (-3.5, 4.2):
            canteen_table(ox + x, y, col, rng)
    for y in (-10, -2, 6):
        for sx in (-1, 1):
            side_window(ox + sx * 12.9, y, 6.6, sx)
    P.clock(ox + 9.0, 13.8, 8.6, .9, 12.2)
    poster(ox - 10.9, 13.85, 8.4, 2.4, 3.2, "EAT FRUIT", (.05, .28, .12), 0)
    P.banner(ox, 13.6, 10.4 - .2, "HOLLOWS LUNCH", 11, team)
    P.bin_(ox + 9.0, 8.6, (.05, .17, .07))
    P.bin_(ox - 9.0, 8.6, (.04, .10, .30))
    for x in (-8, 0, 8):
        for y in (-12, -4, 4, 11):
            P.ceiling_lamp(ox + x, y, 10.95)
    folk("cafeteria", ox, rng, [
        (-2.2, 12.95, 0, 0, "idle", {"talk": True, "face": "smile"}), (2.6, 12.95, 0, 0, "idle", {}),
        (-9.4, 6.4, 0, 0, "sit+eat", {"holds": "donut", "seat": 1.2}), (-6.1, 6.4, 0, 10, "sit", {"talk": True, "face": "smile", "seat": 1.2}),
        (6.2, 6.4, 0, -12, "sit", {"holds": "phone", "seat": 1.2}), (9.4, 6.4, 0, 0, "sit+eat", {"holds": "donut", "seat": 1.2}),
        (-8.2, -1.3, 0, 0, "sit", {"talk": True, "seat": 1.2}), (8.2, -1.3, 0, 0, "sit", {"seat": 1.2})])
    for y in (-10, 5):
        S._area("caf", (ox, y, 10.3), 9, 1100, (1, .95, .86))
    S._area("cafwin", (ox - 12, 0, 6.8), 6, 420, (.8, .9, 1.0)).rotation_euler = (0, math.radians(-80), 0)


def hoop(x, y, z, team, name="hoop"):
    g, o = Geo(), mat((.85, .20, .02), "leather")
    g.box((5.0, .1, 3.2), (0, 0, 1.0), mat((.75, .82, .85), "leather"))
    for q in (-1, 1):
        g.rbox((.16, .2, 3.4), (q * 2.5, 0, 1.0), mat(WHITE), .04)
        g.rbox((5.1, .2, .16), (0, 0, 1.0 + q * 1.6), mat(WHITE), .04)
        g.box((.1, .04, 1.2), (q * .9, -.08, .75), mat(team))
        g.box((1.9, .04, .1), (0, -.08, .75 + q * .6), mat(team))
        g.tube([(q * 1.2, .1, 1.6), (q * 1.2, 1.9, 2.4)], .08, METAL())
        g.tube([(q * 1.2, .1, .1), (q * 1.2, 1.9, 1.0)], .08, METAL())
    g.torus(.95, .06, (0, -1.15, 0), o)
    g.box((.7, .3, .1), (0, -.15, 0), o)
    net = mat(WHITE, "cloth")
    for k in range(14):   # knotted net
        a, b = k * math.tau / 14, (k + 1) * math.tau / 14
        for s in (0, 1):
            p = [(r * math.cos(a if (j + s) % 2 else b), -1.15 + r * math.sin(a if (j + s) % 2 else b), -j * .33) for j, r in enumerate((.93, .82, .70, .62, .60))]
            g.tube(p, .022, net, seg=4)
    return put(g, name, (x, y, z))


def basketball(g, at, r=.42):
    m = mat((.62, .20, .03), "cloth")
    g.ball(r, at, m, seg=18)
    for rr in ((0, 0, 0), (R90, 0, 0), (0, R90, .5)):
        g.torus(r * 1.0, .015, at, mat(BLACK), r=rr, seg=24)


def gym(ox, rng):
    team = rng.choice([(.42, .02, .03), (.02, .12, .42), (.02, .25, .10)])
    S._room(ox, 30, 17, 14, rng.choice([(.62, .60, .55, 1), (.66, .56, .42, 1)]), (.6, .3, .1, 1))
    floor((30, 41, .04), (ox, -3.5, .0), (.52, .29, .11), "planks", .18)
    P.trim(ox, 30, 17, 14)
    g, w, c = Geo(), mat(WHITE), mat(team)   # court markings
    g.cyl(3.0, .012, (0, 0, .028), c, seg=48, edge=.001)
    for R in (3.05, 1.0):
        g.torus(R, .09, (0, 0, .02), w, seg=56, r=(0, 0, 0))
    g.box((30, .16, .02), (0, 0, .034), w)
    for sx in (-1, 1):
        g.box((.16, 26, .02), (sx * 12, -2, .03), w)
    g.box((24, .16, .02), (0, 9.6, .03), w)
    text("H", (0, 0, .05), 2.0, WHITE).rotation_euler = (0, 0, 0)
    bpy.context.collection.objects[-1].location.x = ox
    put(g, "court", (ox, 0, 0))
    # wall pads, bleachers, hoops
    g = Geo()
    for k in range(20):
        g.rbox((1.44, .3, 5.2), (-14.2 + k * 1.5, 16.8, 2.9), c if k % 2 else mat(light(team, .12)), .1)
    for sx in (-1, 1):
        for k in range(20):
            g.rbox((.3, 1.44, 5.2), (sx * 14.8, -14 + k * 1.5, 2.9), c if k % 2 else mat(light(team, .12)), .1)
    put(g, "pads", (ox, 0, 0))
    g = Geo()
    for k in range(4):
        y, z = 10.6 + k * 1.7, 1.2 * (k + 1)
        g.rbox((18, .95, .16), (0, y, z - .08), mat((.50, .28, .11), "wood"), .05)
        g.box((18, .8, .1), (0, y + .85, z - 1.12), mat((.30, .31, .33), "metal"))
        g.box((18, .06, z - .3), (0, y + .42, (z - .3) / 2), mat((.10, .10, .11)))
        for q in range(7):
            g.box((.12, .7, z - .1), (-8.8 + q * 2.93, y, (z - .1) / 2), mat((.30, .31, .33), "metal"))
    for sx in (-1, 1):
        g.tube([(sx * 9.1, 10.3, 0), (sx * 9.1, 10.3, 4.2), (sx * 9.1, 15.9, 8.0), (sx * 9.1, 15.9, 0)], .07, METAL())
    put(g, "bleachers", (ox - 2, 0, 0))
    S.TAKEN.append((ox - 2, 13, 9))
    hoop(ox + 11.0, 14.9, 8.6, team)
    # scoreboard, banners, high windows
    g = Geo()
    g.rbox((8, .4, 3.0), (0, 0, 0), mat((.02, .022, .03)), .08)
    g.box((8.1, .3, .18), (0, -.1, 1.45), c)
    o = put(g, "score", (ox - 2, 16.7, 11.3))
    for body, x, z, s, col, gl in (("HOME", -2.7, .95, .5, WHITE, 1.5), ("GUEST", 2.7, .95, .5, WHITE, 1.5), (str(rng.randint(40, 79)), -2.7, -.3, 1.6, (1, .12, .04), 8),
                                   (str(rng.randint(40, 79)), 2.7, -.3, 1.6, (1, .12, .04), 8), ("04:13", 0, .1, 1.0, (1, .6, .05), 7), ("PERIOD 4", 0, -.95, .35, WHITE, 1.5)):
        text(body, (x, -.24, z), s, col, gl).parent = o
    for k, (t, cc) in enumerate((("CHAMPIONS 19", team), ("HOLLOWS", (.65, .40, .03)), ("CHAMPIONS 23", team))):
        g = Geo()
        g.poly([(-1.0, 0), (0, -.7), (1.0, 0), (1.0, 3.4), (-1.0, 3.4)], .05, mat(cc, "cloth"))
        g.cyl(.06, 2.3, (0, 0, 3.4), METAL(BRASS), r=(0, R90, 0))
        o = put(g, "pennant", (ox + (-11.4, 4.6, 7.2)[k], 16.75, 9.2))
        for j, part in enumerate(t.split()):
            text(part, (0, -.05, 2.6 - j * 1.1), .34 if j == 0 else .9, WHITE, .3).parent = o
    for sx in (-1, 1):
        for y in (-12, -4, 4, 12):
            side_window(ox + sx * 14.9, y, 9.6, sx, 5.0, 3.6)
    # ball rack, loose ball, climbing bars, whistle bench
    g, st = Geo(), METAL((.12, .13, .15))
    for z in (.7, 1.9, 3.1):
        for q in (-.3, .3):
            g.tube([(-1.8, q, z), (1.8, q, z)], .05, st)
        for k in range(4):
            basketball(g, (-1.3 + k * .87, 0, z + .4))
    for sx in (-1.8, 1.8):
        g.rbox((.12, .9, 3.9), (sx, 0, 2.05), st, .03)
        g.ball(.14, (sx, 0, .12), mat(BLACK))
    put(g, "rack", (ox + 9.5, 9.0, 0), -.25)
    S.TAKEN.append((ox + 9.5, 9, 2.4))
    g = Geo()
    basketball(g, (0, 0, .46))
    put(g, "ball", (ox + 5.6, 5.0, 0))
    for y in range(-12, 10, 7):   # roof trusses with lamps in cages
        g, st = Geo(), mat((.35, .36, .38), "leather")
        for z in (12.4, 13.7):
            g.box((30, .22, .2), (0, 0, z), st)
        for k in range(15):
            g.tube([(-15 + k * 2, 0, 12.4), (-14 + k * 2, 0, 13.7), (-13 + k * 2, 0, 12.4)], .06, st, seg=5)
        for x in (-11, -5.5, 5.5, 11):
            g.cyl(1.0, .8, (x, 0, 11.8), mat((.2, .21, .23), "leather"), r2=.35, seg=18)
            g.cyl(.85, .06, (x, 0, 11.42), mat((1, .97, .88), glow=9), seg=18)
            for q in range(3):
                g.torus(.3 + q * .3, .02, (x, 0, 11.36), st, seg=18)
        put(g, "truss", (ox, y, 0))
    folk("gym", ox, rng, [(-7.6, 10.7, 0, 5, "sit", {"seat": 1.2, "talk": True, "face": "smile"}), (-4.4, 12.4, 1.2, 0, "sit+clap", {"seat": 1.2, "face": "smile"}),
                          (-1.0, 14.1, 2.4, 0, "sit", {"seat": 1.2}), (2.4, 12.4, 1.2, -8, "sit", {"seat": 1.2, "holds": "phone"}),
                          (4.9, 14.1, 2.4, -5, "sit+clap", {"seat": 1.2, "face": "smile"}), (-9.0, 15.8, 3.6, 0, "sit", {"seat": 1.2, "holds": "cup"})])
    for x, y in ((-6, -4), (7, 5)):
        S._area("gym", (ox + x, y, 11.2), 9, 2300, (1, .96, .88))


def train(ox, rng):
    seat = rng.choice([(.05, .12, .36), (.40, .05, .07), (.04, .22, .17)])
    S._room(ox, 9, 30, 7.5, (.62, .63, .60, 1), (.10, .105, .115, 1))
    g, st, shell = Geo(), METAL((.7, .71, .73)), mat((.60, .61, .58), "leather")
    dk = mat((.05, .055, .065))
    for sx in (-1, 1):
        g.box((.3, 54, .08), (sx * 2.35, 3, .02), mat((.75, .50, .03)))       # yellow line
        g.tube([(sx * 2.7, -23, 6.2), (sx * 2.7, 29, 6.2)], .06, st)            # ceiling rail
        g.rbox((1.5, 53, .9), (sx * 4.0, 3, 6.95), shell, .3)                   # sloped shoulder with ads
        for y in range(-21, 30, 10):   # bays: seats, window, then a double door
            for q in range(4):
                yy = y - 2.55 + q * 1.7
                g.rbox((1.5, 1.6, .28), (sx * 3.62, yy, 1.08), mat(seat, "knit"), .12)
                g.rbox((.3, 1.6, 1.9), (sx * 4.25, yy, 2.15), mat(seat, "knit"), .12, r=(0, sx * .1, 0))
                g.rbox((.1, 1.5, .1), (sx * 4.1, yy, 3.16), mat(light(seat, .3)), .03)
            g.box((1.2, 6.9, .8), (sx * 3.85, y, .5), dk)
            for q in range(10):
                g.box((.03, .4, .04), (sx * 3.24, y - 2.9 + q * .64, .5), st)
            g.box((.05, 6.2, 2.3), (sx * 4.42, y, 4.75), mat((.012, .016, .03), "glass"))
            g.box((.04, 6.2, 2.3), (sx * 4.46, y, 4.75), mat((.015, .02, .045), glow=.6))
            for k in range(4):   # tunnel lamps rushing by
                g.box((.03, rng.uniform(.4, 1.2), .07), (sx * 4.41, y + rng.uniform(-2.4, 2.4), rng.uniform(4.2, 5.6)), mat((1, .65, .25), glow=5))
            for q in (-1, 1):
                g.rbox((.14, .2, 2.6), (sx * 4.38, y + q * 3.15, 4.75), mat(BLACK), .05)
                g.rbox((.14, 6.4, .2), (sx * 4.38, y, 4.75 + q * 1.2), mat(BLACK), .05)
                g.tube([(sx * 2.85, y + q * 3.6, 0), (sx * 2.85, y + q * 3.6, 7.0)], .075, st)
                g.tube([(sx * 2.85, y + q * 3.6, 3.3), (sx * 4.2, y + q * 3.6, 3.3)], .05, st)
                g.rbox((1.5, .06, 1.7), (sx * 3.6, y + q * 3.6, 2.1), mat((.6, .75, .85), "glass"), .02)
            for q in range(5):   # straps
                yy = y - 2.6 + q * 1.3
                g.tube([(sx * 2.7, yy, 6.2), (sx * 2.7, yy, 5.5)], .035, dk, seg=5)
                g.torus(.2, .04, (sx * 2.7, yy, 5.3), mat(WHITE), r=(R90, 0, R90), seg=16)
            yd = y + 5.0   # doors
            for q in (-.78, .78):
                g.rbox((.12, 1.5, 6.0), (sx * 4.42, yd + q, 3.05), mat((.50, .52, .54), "leather"), .04)
                g.box((.05, .95, 2.6), (sx * 4.34, yd + q, 4.3), mat((.012, .016, .03), "leather"))
                g.rbox((.08, .1, 5.8), (sx * 4.36, yd + q * .06, 3.05), dk, .02)
            g.rbox((.16, .5, .5), (sx * 4.38, yd + 1.95, 3.6), mat((.55, .03, .03)), .05)
    for y in range(-8, 30, 6):
        g.rbox((1.5, 4.8, .14), (0, y, 7.42), mat((.55, .56, .56)), .05)
        g.box((1.1, 4.4, .05), (0, y, 7.33), mat((.95, 1, .95), glow=5))
    # end wall: door with window, sign, extinguisher
    g.rbox((3.0, .14, 6.1), (0, 29.88, 3.1), mat((.42, .44, .46), "leather"), .06)
    g.box((1.7, .06, 2.4), (0, 29.78, 4.4), mat((.02, .03, .05), glow=.8))
    g.tube([(1.1, 29.7, 2.6), (1.1, 29.7, 3.4)], .06, st)
    g.cyl(.24, 1.2, (2.6, 29.6, 1.6), mat((.6, .03, .02)), seg=14)
    g.rbox((3.6, .2, .8), (0, 29.75, 6.75), dk, .05)
    put(g, "car", (ox, 0, 0))
    text(rng.choice(["NEXT: HOLLOW ST", "LAST TRAIN", "LINE 13"]), (ox, 29.6, 6.75), .42, (1, .35, .04), 6)
    for sx in (-1, 1):   # ads and line map on the shoulders
        for k, y in enumerate(range(-6, 26, 6)):
            g = Geo()
            c = P.FAIR[(k + (sx > 0) * 2) % 5]
            g.rbox((.05, 3.4, .8), (0, 0, 0), mat(c, glow=.25), .02)
            if k % 2:
                g.box((.03, 3.0, .06), (-sx * .04, 0, 0), mat(WHITE, glow=.5))
                for q in range(7):
                    g.ball(.08, (-sx * .05, -1.4 + q * .46, 0), mat((.9, .1, .05) if q == 3 else WHITE, glow=.8), seg=8)
            o = put(g, "ad", (ox + sx * 3.22, y, 6.95))
            if not k % 2:
                text(rng.choice(["DONUTS!", "BUY SOCKS", "SMILE", "PETS 4 U", "NO HUMMING"]), (-sx * .05, 0, 0), .44, WHITE, .8, rot=-sx * R90).parent = o
    spots = []
    for k, (sx, y, act, more) in enumerate(((-1, 5.0, "sit", {"holds": "phone"}), (1, 6.4, "sit", {"talk": True, "face": "smile"}), (1, 9.4, "sit", {"face": "smile"}),
                                            (-1, 9.9, "sit", {"holds": "cup"}), (-1, 17.4, "sit", {}), (1, 18.0, "sit", {"holds": "phone"}))):
        spots.append((sx * 3.5, y + 1.6 if y > 5 else 6.6, 0, -sx * 78, act, dict(more, seat=1.22)))
    folk("train", ox, rng, spots)
    for y in (-10, 4, 18):
        S._area("train", (ox, y, 7.0), 4, 640, (.95, 1.0, .93))


def basement(ox, rng):
    S._room(ox, 14, 10, 8, (.24, .24, .25, 1), (.18, .175, .17, 1))
    floor((14, 34, .04), (ox, -7, .0), (.21, .20, .185), "grass", .7, .25)
    g, br, st = Geo(), mat((.20, .13, .10), "brick", scale=1.4), METAL((.35, .36, .38))
    g.box((14, .1, 8), (0, 9.95, 4), br)
    for sx in (-1, 1):
        g.box((.1, 34, 8), (sx * 6.95, -7, 4), br)
    g.box((14, 34, .06), (0, -7, 7.96), mat((.20, .115, .06), "wood"))
    for k in range(4):   # joists
        g.box((14, .35, .4), (0, 1.2 + k * 2.6, 7.75), mat(DWOOD, "wood"))
    cop = METAL((.55, .24, .10))
    for z, r, m in ((7.0, .22, cop), (6.4, .15, st)):   # pipes with flanges, an elbow, a valve
        g.tube([(-6.9, 9.4, z), (5.2, 9.4, z), (5.5, 9.4, z - .3), (5.5, 9.4, 0)] if m is cop else [(-6.9, 9.5, z), (6.9, 9.5, z)], r, m, seg=12)
        for x in (-5, -2, 1, 4):
            g.cyl(r * 1.45, .22, (x, 9.4 if m is cop else 9.5, z), m, r=(0, R90, 0), seg=14)
    g.torus(.42, .06, (5.5, 8.95, 3.2), mat((.55, .03, .02)), r=(R90, 0, 0))
    for a in range(3):
        g.box((.8, .05, .06), (5.5, 8.95, 3.2), mat((.55, .03, .02)), r=(0, a * 1.047, 0))
    g.tube([(5.5, 9.3, 3.2), (5.5, 8.95, 3.2)], .07, st)
    g.rbox((1.5, .3, 2.2), (-6.0, 9.7, 5.0 - .3), mat((.25, .27, .28)), .06)   # fuse box
    g.poly([(-.18, 0), (.18, 0), (0, .34)], .03, mat((.85, .6, .03)), at=(-6.0, 9.5, 4.6))
    put(g, "cellar", (ox, 0, 0))
    # monitors: cameras of the town in grey-green, static on one
    scr = rng.choice([(.12, .75, .85), (.15, .8, .25), (.8, .25, .15)])
    g = Geo()
    for i in range(4):
        for j in range(2):
            x, z = -2.55 + i * 1.7, 3.75 + j * 1.5
            g.rbox((1.6, 1.0, 1.36), (x, .1, z), mat((.045, .045, .05)), .1)
            g.rbox((1.3, .06, .96), (x, -.42, z + .05), mat(dark(scr, .28), glow=1.0), .06)
            s, q = mat(scr, glow=2.4), (i + j * 4)
            if q == 5:
                for _ in range(40):
                    g.box((rng.uniform(.05, .3), .02, .03), (x + rng.uniform(-.48, .48), -.46, z + rng.uniform(-.36, .46)), s)
            elif q % 3 == 0:   # house
                g.poly([(-.3, -.25), (.3, -.25), (.3, .08), (0, .32), (-.3, .08)], .02, s, at=(x, -.47, z))
                g.box((.12, .02, .2), (x, -.49, z - .15), mat(dark(scr, .2)))
            elif q % 3 == 1:   # street
                g.poly([(-.5, -.35), (.5, -.35), (.08, .1), (-.08, .1)], .02, mat(dark(scr, .6), glow=1.6), at=(x, -.47, z))
                g.tube([(x + .38, -.47, z - .2), (x + .38, -.47, z + .3)], .02, s, seg=4)
            else:   # a lonely figure
                g.box((.16, .02, .3), (x + .1, -.47, z - .1), s)
                g.ball(.09, (x + .1, -.47, z + .13), s, scale=(1, .2, 1), seg=10)
            for k in range(3):
                g.ball(.03, (x + .45 + k * .1, -.42, z - .54), mat((.9, .1, .05) if k == 0 else (.2, .2, .2), glow=2 if k == 0 else 0), seg=6)
    g.rbox((7.4, 1.6, .16), (0, -.4, 2.8), mat((.12, .125, .14), "leather"), .05)
    g.rbox((7.2, 1.3, .7), (0, -.3, 2.4), mat((.09, .095, .11)), .06)
    for sx in (-3.2, 3.2):
        g.rbox((.7, 1.3, 2.4), (sx, -.3, 1.2), mat((.09, .095, .11)), .05)
    for k in range(46):
        c = rng.choice([(.8, .06, .04), (.05, .7, .2), (.9, .6, .05), (.5, .5, .5), (.5, .5, .5)])
        g.rbox((.14, .12, .08), (-3.2 + (k % 23) * .29, -.95 + .24 * (k // 23), 2.93), mat(c, glow=1.6 if k % 4 == 0 else .1), .03)
    for k in range(5):
        g.cyl(.04, .3, (-1 + k * .35, -.45, 3.0), st)
        g.ball(.07, (-1 + k * .35, -.45, 3.18), mat(BLACK), seg=8)
    P.cup(g, (2.7, -.7, 2.88), (.45, .04, .04), 1.1)
    g.tube([(-3.4, .2, 2.2), (-4.2, .4, .3), (-5.0, .5, .1)], .06, mat(BLACK))
    g.tube([(3.4, .2, 2.0), (3.9, .3, .4), (4.8, .4, .1)], .05, mat((.5, .05, .04)))
    put(g, "monitors", (ox, 8.7, 0))
    P.chair(ox + 2.6, 6.3, math.radians(150), (.10, .10, .12))
    P.shelf(ox - 5.4, 6.2, rng, w=3.4, h=6.4, col=(.20, .13, .08), rot=math.radians(62))
    # boiler with a glowing grate and gauges
    g, b = Geo(), mat((.12, .15, .14), "leather")
    g.cyl(1.35, 4.4, (0, 0, 2.7), b, seg=28)
    g.ball(1.33, (0, 0, 4.9), b, scale=(1, 1, .4), seg=24)
    for z in (1.0, 2.7, 4.5):
        g.torus(1.37, .06, (0, 0, z), st, seg=32)
        for k in range(16):
            a = k * math.tau / 16
            g.ball(.05, (1.42 * math.cos(a), 1.42 * math.sin(a), z), st, seg=6)
    g.rbox((1.2, .3, 1.0), (0, -1.28, 1.6), mat(BLACK), .08)
    for k in range(4):
        g.box((.12, .06, .66), (-.33 + k * .22, -1.46, 1.6), mat((1, .28, .03), glow=9))
    for sx in (-.42, .42):
        g.cyl(.27, .12, (sx, -1.36, 3.6), mat(WHITE), r=(R90, 0, 0), seg=18)
        g.torus(.27, .04, (sx, -1.42, 3.6), METAL(BRASS), r=(R90, 0, 0))
        g.box((.03, .03, .2), (sx + .04, -1.45, 3.66), mat((.7, .03, .02)), r=(0, .6, 0))
    g.tube([(0, 0, 5.2), (0, 0, 6.6), (0, 1.6, 7.0)], .3, st, seg=12)
    for k in range(4):
        a = k * R90 + .78
        g.cyl(.12, .55, (.95 * math.cos(a), .95 * math.sin(a), .27), st)
    put(g, "boiler", (ox + 5.3, 5.6, 0))
    S._point("boiler_glow", (ox + 4.9, 3.5, 1.7), 160, (1, .35, .08))
    P.crate(ox - 5.6, 2.4, 1.7)
    P.crate(ox - 5.3, 2.5, 1.2)
    bpy.context.collection.objects[-1].location.z = 1.7
    g = Geo()
    for k in range(5):   # paint cans and a toolbox
        g.cyl(.28, .62, (k * .62 - 1, .2 * (k % 2), .31), METAL((.5, .5, .52)), seg=16)
        g.cyl(.285, .3, (k * .62 - 1, .2 * (k % 2), .3), mat(P.FAIR[k]), seg=16)
    put(g, "cans", (ox - 5.3, .2, 0), 1.3)
    P.cobweb(ox - 6.2, 9.6, 7.3)
    P.cobweb(ox + 6.3, 9.6, 7.4, 1.3)
    g = Geo()
    g.tube([(0, 0, 0), (.03, 0, -1.2)], .025, mat(BLACK), seg=5)
    g.cyl(.14, .3, (.03, 0, -1.3), METAL(BRASS))
    g.ball(.24, (.03, 0, -1.62), mat((1, .75, .4), glow=14), scale=(1, 1, 1.2))
    for k in range(6):
        a = k * math.tau / 6
        g.tube([(.03 + .14 * math.cos(a), .14 * math.sin(a), -1.3), (.03 + .36 * math.cos(a), .36 * math.sin(a), -1.65), (.03, 0, -2.05)], .015, st, seg=4)
    put(g, "bulb", (ox - 1.2, 3.0, 7.6))
    S._point("bulb_light", (ox - 1.2, 2.4, 5.6), 620, (1.0, .74, .42))
    S._point("screen_glow", (ox, 6.6, 4.6), 260, light(scr, .2))
    S._area("base_fill", (ox + 1, -7, 6.4), 5, 420, (.70, .78, 1.0)).rotation_euler = (math.radians(50), 0, 0)


# ---------------------------------------------------------------- outdoors
def rooftop(ox, rng):
    floor((44, 34, 1), (ox, 0, -.5), (.17, .165, .17), "tiles", .85)
    S.box("body", (44, 34, 80), (ox, 0, -41), (.10, .05, .04, 1), bevel=0)
    g, br, cap = Geo(), mat((.30, .10, .07), "brick"), mat((.40, .39, .37), "cloth")
    g.box((44, .7, 2.0), (0, 16.6, 1.0), br)
    for k in range(15):
        g.rbox((2.9, 1.1, .25), (-20.5 + k * 2.93, 16.6, 2.1), cap, .06)
    for sx in (-1, 1):
        g.box((.7, 34, 2.0), (sx * 21.6, 0, 1.0), br)
        g.rbox((1.1, 34, .25), (sx * 21.6, 0, 2.1), cap, .06)
    # stair house with door, lamp and wall ladder
    g.box((6.2, 4.4, 7.6), (6.6, 13.6, 3.8), br)
    g.rbox((6.8, 5.0, .35), (6.6, 13.6, 7.7), cap, .08)
    P.door(g, 6.6, 11.34, 0, (.10, .16, .18), frame=(.3, .3, .3))
    g.rbox((.6, .5, .3), (6.6, 11.1, 7.1), mat(BLACK), .08)
    g.ball(.2, (6.6, 10.95, 6.9), mat((1, .75, .4), glow=14), seg=10)
    # water tank on legs
    w, st = mat((.24, .12, .06), "wood"), METAL((.22, .23, .25))
    for a in range(26):
        t = a * math.tau / 26
        g.box((.66, .12, 5.0), (-9 + 2.6 * math.cos(t), 13 + 2.6 * math.sin(t), 7.2), mat((.24 + .04 * (a % 3), .12 + .02 * (a % 3), .06), "wood"), r=(0, 0, t + R90))
    for z in (5.2, 7.2, 9.2):
        g.torus(2.7, .05, (-9, 13, z), st, seg=36)
    g.cyl(3.0, 1.9, (-9, 13, 10.6), mat((.10, .10, .12), "leather"), r2=.12, seg=26)
    g.cyl(2.7, .2, (-9, 13, 4.6), st, seg=26)
    for sx in (-1.7, 1.7):
        for sy in (-1.7, 1.7):
            g.rbox((.26, .26, 4.5), (-9 + sx, 13 + sy, 2.25), st, .04)
        g.tube([(-9 - 1.7, 13 + sx, .4), (-9 + 1.7, 13 + sx, 4.2)], .06, st)
    for q in (-.3, .3):
        g.tube([(-9 + q, 10.2, 0), (-9 + q, 10.2, 9.8)], .05, st)
    for k in range(13):
        g.tube([(-9.3, 10.2, .6 + k * .7), (-8.7, 10.2, .6 + k * .7)], .04, st)
    # air conditioners with fans, ducts, vents, dishes, mast
    for x, y in ((-15.5, 6.5), (13.8, 6.5), (-15.5, -3)):
        g.rbox((3.4, 2.6, 2.6), (x, y, 1.55), mat((.46, .48, .50), "leather"), .1)
        g.torus(.95, .06, (x, y - 1.33, 1.65), st, r=(R90, 0, 0))
        g.cyl(.95, .05, (x, y - 1.28, 1.65), mat(BLACK), r=(R90, 0, 0))
        for k in range(5):
            g.rbox((.3, .05, .85), (x + .42 * math.sin(k * 1.257), y - 1.33, 1.65 + .42 * math.cos(k * 1.257)), mat((.25, .26, .28)), .02, r=(0, k * 1.257, 0))
        for k in range(3):
            g.torus(.25 + k * .25, .018, (x, y - 1.4, 1.65), st, r=(R90, 0, 0))
        g.tube([(x + 1.7, y, .8), (x + 2.6, y, .8), (x + 2.8, y, .3), (x + 2.8, y + 8, .3)], .28, mat((.5, .51, .53), "leather"), seg=12)
    for x, y in ((-5.2, 9.5), (-4.2, 10.3), (11.5, 3.0)):
        g.cyl(.3, 2.2, (x, y, 1.1), st)
        g.cyl(.55, .4, (x, y, 2.4), st, r2=.12)
    for x in (1.4, -2.6):
        g.tube([(x, 15.6, 0), (x, 15.6, 3.0)], .08, st)
        g.zloft([(0, .05, .05), (.12, .6, .6), (.35, 1.0, 1.0), (.4, 1.0, 1.0)], mat((.6, .6, .6)), at=(x, 15.3, 3.2), r=(1.0, 0, .3), e=2, seg=22)
        g.tube([(x, 15.2, 3.3), (x + .1, 14.3, 4.0)], .03, st)
    g.tube([(-3.2, 14.6, 0), (-3.2, 14.6, 12)], [.12, .05], st)
    for k in range(5):
        g.tube([(-3.2 - .9 + k * .12, 14.6, 8 + k * .8), (-3.2 + .9 - k * .12, 14.6, 8 + k * .8)], .03, st)
    g.ball(.22, (-3.2, 14.6, 12.1), mat((1, .05, .04), glow=16), seg=8)
    # hang-out corner: pallets, crate table, potted plants
    for x in (-8.2, 9.6):
        for k in range(5):
            g.box((2.9, .42, .1), (x, 6.6 + k * .5, .95), w)
        for k in range(3):
            g.box((.3, 2.5, .8), (x - 1.2 + k * 1.2, 7.6, .5), w)
        g.rbox((2.9, 2.4, .35), (x, 7.6, 1.15), mat(rng.choice(P.FAIR), "knit"), .14)
        g.rbox((2.9, .4, 1.5), (x, 8.8, 1.9), mat(rng.choice(P.FAIR), "knit"), .16)
    put(g, "roof", (ox, 0, 0))
    P.crate(ox - 5.6, 5.4, 1.4)
    P.plant(ox - 11.2, 7.4, rng)
    P.plant(ox + 12.0, 9.4, rng)
    for x, y in ((-12, -1.0), (-4, 8.4), (4, 8.4), (12, -1.0)):   # lamp poles carry the string lights
        g = Geo()
        g.cyl(.45, .3, (0, 0, .15), mat((.3, .3, .3), "cloth"))
        g.tube([(0, 0, 0), (0, 0, 7.4)], .07, st)
        put(g, "pole", (ox + x, y, 0))
        S.TAKEN.append((ox + x, y, .5))
    pts = [(-12, -1.0), (-4, 8.4), (4, 8.4), (12, -1.0)]
    for a, b in zip(pts, pts[1:]):
        P.wire((ox + a[0], a[1], 7.4), (ox + b[0], b[1], 7.4), 1.1, bulbs=[(1, .62, .25)], glow=12)
    for k in range(4):
        P.bird(ox - 14 + rng.uniform(0, 26), 16.6, 2.22)
    folk("rooftop", ox, rng, [(-8.9, 7.5, 0, 14, "sit", {"seat": 1.35, "talk": True, "face": "smile"}), (9.6, 7.5, 0, -14, "sit", {"seat": 1.35, "holds": "cup"}),
                              (12.6, 13.6, 0, 160, "idle", {}), (0.4, 14.2, 0, 175, "idle", {})])
    S._point("string_glow1", (ox - 6, 5, 6), 900, (1.0, .72, .42))
    S._point("string_glow2", (ox + 6, 5, 6), 900, (1.0, .72, .42))
    S._point("door_glow", (ox + 6.6, 9.8, 6.4), 260, (1.0, .7, .4))
    S._area("roof_key", (ox + 6, -10, 9), 8, 1300, (.65, .75, 1.0)).rotation_euler = (math.radians(55), 0, 0)
    skyline(ox, rng)
    S._moon(ox)
    S._stars(ox, rng)


SHOPS = ["RAMEN", "ARCADE", "RECORDS", "PIZZA", "COMICS", "24H", "KARAOKE", "TOYS", "NOODLES", "CAMERA"]


def shop(x, y, w, title, c, rng, name="shop"):
    """Two lit floors over a shop: display window with goods, door, awning, neon sign, blade sign, fire escape."""
    h = rng.choice((17.6, 21.8, 26.0))
    wall = rng.choice([(.16, .06, .05), (.07, .075, .10), (.12, .08, .06), (.09, .06, .11)])
    g, br, st = Geo(), mat(wall, "brick"), METAL((.10, .11, .12))
    g.box((w - .1, 6, h - 7.4), (0, 3, 7.4 + (h - 7.4) / 2), br)
    g.box((w - .1, 4.2, 7.4), (0, 3.9, 3.7), mat(dark(wall, .7)))
    g.rbox((w + .1, 6.6, .5), (0, 3, h), mat(light(wall, .15), "cloth"), .1)
    for sx in (-1, 1):
        g.rbox((.7, 2.0, 7.4), (sx * (w / 2 - .4), .9, 3.7), mat(light(wall, .10), "cloth"), .06)
    g.rbox((w, .5, 1.6), (0, -.1, 7.2), mat((.03, .03, .04)), .08)
    # interior behind the glass
    dw = w - 4.6
    x0 = -w / 2 + .75
    g.box((w - 1.4, .1, 6.4), (0, 1.75, 3.2), mat((.95, .66, .36), glow=1.1))
    g.box((w - 1.4, 1.9, .1), (0, .85, 6.4), mat((1, .85, .6), glow=2.2))
    g.rbox((dw, 1.8, 1.4), (x0 + dw / 2, .7, .7), mat(dark(c, .35)), .05)
    for r in range(2):
        g.box((dw, .5, .08), (x0 + dw / 2, 1.4, 2.9 + r * 1.4), mat(DWOOD, "wood"))
    for k in range(int(dw / .55)):   # goods
        for r in range(3):
            cc, at = rng.choice(P.FAIR + P.SIDINGS), (x0 + .3 + k * .55, (.4, 1.35, 1.35)[r], (1.4, 2.94, 4.34)[r])
            s = rng.uniform(.3, .46)
            if (k + r) % 3 == 0:
                g.ball(s * .55, (at[0], at[1], at[2] + s * .5), mat(cc), seg=10)
            elif (k + r) % 3 == 1:
                g.rbox((.36, .3, s * 1.6), (at[0], at[1], at[2] + s * .8), mat(cc), .05)
            else:
                g.cyl(.16, s * 1.5, (at[0], at[1], at[2] + s * .75), mat(cc, "leather"), seg=12)
    g.box((dw, .04, 5.0), (x0 + dw / 2, -.1, 3.9), mat((.8, .9, 1), "glass"))
    for q in range(3):
        g.rbox((.14, .2, 5.0), (x0 + q * dw / 2, -.1, 3.9), st, .03)
    g.rbox((dw + .2, .3, .2), (x0 + dw / 2, -.12, 1.42), st, .04)
    dx = w / 2 - 2.35   # glass door
    for q in (-1, 1):
        g.rbox((.2, .2, 6.3), (dx + q * 1.35, -.1, 3.15), st, .03)
    g.box((2.5, .04, 6.0), (dx, -.05, 3.1), mat((.8, .9, 1), "glass"))
    g.tube([(dx - .9, -.2, 2.6), (dx - .9, -.2, 3.8)], .06, METAL(BRASS))
    g.rbox((1.1, .05, .5), (dx + .1, -.12, 4.6), mat((.9, .1, .1), glow=2.5), .04)
    for k in range(int(w / .8)):   # awning
        m = mat(c if k % 2 else WHITE, "cloth")
        g.box((w / int(w / .8), 2.2, .07), (-w / 2 + (k + .5) * w / int(w / .8), -1.0, 6.35), m, r=(.42, 0, 0))
        g.box((w / int(w / .8), .06, .4), (-w / 2 + (k + .5) * w / int(w / .8), -2.0, 5.72), m)
    for r in range(int((h - 9.5) / 4.2)):   # upper floors
        for q in (-1, 0, 1):
            P.window(g, q * w * .3, 0, 10.6 + r * 4.2, 1.7, 2.6, frame=(.35, .34, .32), lit=rng.random() < .6)
        if rng.random() < .7:
            g.rbox((1.3, .8, .9), (rng.choice((-1, 0, 1)) * w * .3, -.5, 8.75 + r * 4.2), mat((.45, .46, .46), "leather"), .06)
    n = mat(c, glow=9)   # neon outline
    g.tube([(-w / 2 + .5, -.42, 6.6), (w / 2 - .5, -.42, 6.6), (w / 2 - .5, -.42, 7.85), (-w / 2 + .5, -.42, 7.85)], .05, n, closed=True, seg=6)
    if rng.random() < .55:   # blade sign
        sx, word = rng.choice((-1, 1)), rng.choice(["OPEN", "HOTEL", "CAFE", "BAR"][:3])
        g.rbox((.35, 1.7, len(word) * 1.35 + .5), (sx * (w / 2 - .5), -1.2, 12.6), mat((.02, .02, .03)), .08)
        blade = (sx * (w / 2 - .5), word)
    else:
        blade = None
    o = put(g, name, (x, y, 0))
    text(title, (0, -.45, 7.22), min(1.15, (w - 1.6) * 1.35 / len(title)), light(c, .35), 9).parent = o
    if blade:
        for j, ch in enumerate(blade[1]):
            for s in (-1, 1):
                text(ch, (blade[0] + s * .2, -1.2, 12.6 + (len(blade[1]) / 2 - j - .5) * 1.35), 1.15, rng.choice(NEONS[:3]), 8, rot=s * R90).parent = o
    return o


def neon_street(ox, rng):
    S.box("n_ground", (298, 420, 1), (ox, 60, -.62), (.02, .02, .03, 1), bevel=0)
    floor((160, 16, .1), (ox, -13.5, -.05), (.018, .018, .024), "stone", .10)
    floor((160, 16, .1), (ox, 2.5, -.0), (.075, .075, .09), "tiles", .16)
    g = Geo()
    g.rbox((160, .45, .3), (0, -5.6, -.02), mat((.28, .28, .29), "cloth"), .06)
    for k in range(9):
        g.box((1.3, 6.5, .02), (-8 + k * 2.4, -10.5, .012), mat((.5, .5, .5), "cloth"))
    put(g, "curb", (ox, 0, 0))
    names, x, i, cols = rng.sample(SHOPS, len(SHOPS)), -46.0, 0, []
    while x < 46:
        w, c = rng.uniform(9.5, 12.5), NEONS[(i * 2 + 1) % len(NEONS)]
        shop(ox + x + w / 2, 10.5, w, names[i % len(names)], c, rng)
        cols.append((x + w / 2, c))
        i, x = i + 1, x + w
    for cx, c in cols:
        if abs(cx) < 20:
            S._point("neon_fill", (ox + cx, 6.5, 6.2), 1000, light(c, .25))
    for q in (-16, -7.5, 8.5, 18):
        P.lamp(ox + q, -4.2, on=True, color=(1.0, .72, .42))
        S.TAKEN.append((ox + q, -4.2, .8))
    P.car(ox - 13, -9.0, rng)
    P.car(ox + 15, -9.0, rng, face=math.pi)
    vending(ox + 21.5, 9.2, (.03, .14, .42), rng)
    vending(ox - 21.5, 9.2, (.45, .03, .05), rng)
    for q, c in ((-10.5, (.05, .17, .07)), (11.5, (.04, .10, .30))):
        P.bin_(ox + q, 8.7, c)
        S.TAKEN.append((ox + q, 8.7, 1.2))
    P.hydrant(ox + 5.8, -4.6)
    P.bike(ox - 6.0, 8.9, (.5, .04, .06), .1)
    for k in range(6):   # wires and lanterns across the street
        a = (-34, -24, -14, 14, 24, 34)[k] + rng.uniform(-1.5, 1.5)
        P.wire((ox + a, 10.2, 12.5), (ox + a + rng.uniform(-3, 3), -22, 13.5), 1.6, bulbs=[(1, .25, .08)] if k % 2 else None, glow=7)
    S._area("n_key", (ox - 4, -11, 9), 7, 620, (.80, .82, 1.0)).rotation_euler = (math.radians(52), 0, math.radians(-15))
    skyline(ox, rng, y0=48, base=-5, count=20, top=(18, 60))
    S._moon(ox, (30, 170, 78), 4)


def ferns(x, y, rng, s=1.0, col=(.05, .20, .05), name="fern"):
    k = rng.randrange(3)

    def make():
        g, r = Geo(), random.Random(k)
        for j in range(11):
            a, q = j * .571 + r.uniform(-.2, .2), r.uniform(.8, 1.2)
            c, n = math.cos(a), math.sin(a)
            g.tube([(0, 0, 0), (c * q * .5, n * q * .5, .75), (c * q, n * q, .55)], [.05, .15, .01], mat(tuple(v * r.uniform(.8, 1.3) for v in col), "cloth"), flat=(1, .2), ref=(-n, c, 0), seg=6)
        return g
    return put(P.shared(("fern", k, col), make), name, (x, y, 0), rng.uniform(0, 6), s)


def grass(x, y, rng, s=1.0, col=(.08, .24, .05), name="grass"):
    k = rng.randrange(3)

    def make():
        g, r = Geo(), random.Random(k + 40)
        for j in range(16):
            a, q, h = r.uniform(0, 6.3), r.uniform(0, .3), r.uniform(.3, .75)
            c, n = math.cos(a), math.sin(a)
            g.tube([(c * q, n * q, 0), (c * (q + .1), n * (q + .1), h * .7), (c * (q + .28), n * (q + .28), h)], [.035, .025, .004], mat(tuple(v * r.uniform(.8, 1.4) for v in col), "cloth"), seg=4)
        return g
    return put(P.shared(("grass", k, col), make), name, (x, y, 0), rng.uniform(0, 6), s)


def mushroom(x, y, rng, s=1.0):
    g = Geo()
    for k in range(3):
        a, q = k * 2.1, .0 if k == 0 else .42
        h, m = (.7, .45, .35)[k], mat((.55, .03, .025))
        px, py = q * math.cos(a), q * math.sin(a)
        g.cyl(.1 * (h + .4), h, (px, py, h / 2), mat(OFF, "cloth"), r2=.07 * (h + .4))
        g.zloft([(0, .28, .28), (.06, .33, .33), (.2, .27, .27), (.3, .13, .13), (.33, .01, .01)], m, at=(px, py, h - .06), e=2, seg=16)
        for j in range(6):
            g.ball(.04, (px + .24 * math.cos(j * 1.05), py + .24 * math.sin(j * 1.05), h + .13), mat(WHITE), seg=6)
    return put(g, "mush", (x, y, 0), 0, s)


def campfire(x, y):
    g, r = Geo(), random.Random(3)
    for k in range(11):
        a, v = k * math.tau / 11, r.uniform(.14, .24)
        g.ball(.36, (1.35 * math.cos(a), 1.35 * math.sin(a), .16), mat((v, v, v), "cloth"), scale=(1, r.uniform(.8, 1.1), .8), seg=9)
    g.cyl(1.2, .08, (0, 0, .03), mat((.03, .025, .022), "cloth"))
    for k in range(6):
        a = k * math.tau / 6
        g.tube([(.95 * math.cos(a), .95 * math.sin(a), .15), (.05 * math.cos(a), .05 * math.sin(a), 1.15)], .14, mat(DWOOD, "wood"), seg=8)
    for k in range(13):
        a, q, h = k * 2.4, .1 + .32 * r.random(), r.uniform(.9, 2.0)
        g.zloft([(.1, .05, .05), (.35, .2, .2), (.75, .12, .12), (h, .006, .006, r.uniform(-.15, .15), 0)], mat(((1, .24, .02), (1, .48, .05), (1, .75, .25))[k % 3], glow=11), at=(q * math.cos(a), q * math.sin(a), .15), e=2, seg=9)
    for k in range(14):
        g.ball(.03, (r.uniform(-.6, .6), r.uniform(-.5, .5), r.uniform(1.8, 4.2)), mat((1, .5, .1), glow=14), seg=4)
    return put(g, "campfire", (x, y, 0))


def tent(x, y, col, rot=0.0):
    g, c = Geo(), mat(col, "cloth")
    w, h, d = 2.6, 4.0, 5.4
    for sx in (-1, 1):   # curved sides
        for k in range(8):
            t0, t1 = k / 8, (k + 1) / 8
            f = lambda t: (sx * w * (1 - t) ** .85, h * t)
            (a, za), (b, zb) = f(t0), f(t1)
            g.box((math.hypot(b - a, zb - za) + .03, d, .06), ((a + b) / 2, 0, (za + zb) / 2), c if k % 4 else mat(light(col, .35), "cloth"), r=(0, -math.atan2(zb - za, b - a), 0))
    g.poly([(-w, 0), (w, 0), (0, h)], .06, mat(dark(col, .75), "cloth"), at=(0, d / 2, 0))
    g.poly([(-w, 0), (-w * .35, 0), (0, h)], .06, mat(dark(col, .85), "cloth"), at=(0, -d / 2, 0))
    g.poly([(w * .62, 0), (w, 0), (0, h)], .06, mat(dark(col, .85), "cloth"), at=(0, -d / 2, 0))
    g.box((4.4, d - .4, .1), (0, 0, .05), mat((.12, .10, .08), "cloth"))
    g.rbox((1.5, 3.6, .4), (-.2, .4, .3), mat((.05, .16, .38), "knit"), .18)
    g.rbox((1.2, .7, .35), (-.2, 1.9, .55), mat(OFF, "cloth"), .15)
    for sy in (-1, 1):
        g.tube([(0, sy * (d / 2 + .05), 0), (0, sy * (d / 2 + .05), h + .15)], .06, METAL())
        g.tube([(0, sy * d / 2, h), (0, sy * (d / 2 + 2.0), .05)], .02, mat(OFF), seg=4)
        for sx in (-1, 1):
            g.tube([(sx * w * .6, sy * d / 2, h * .45), (sx * (w + 1.0), sy * (d / 2 + .7), .05)], .02, mat(OFF), seg=4)
    g.tube([(0, -1.6, h - .1), (0, -1.6, h - .7)], .02, mat(BLACK), seg=4)
    g.cyl(.16, .4, (0, -1.6, h - .9), mat((1, .7, .3), glow=9), seg=10)
    return put(g, "tent", (x, y, 0), rot)


def forest(ox, rng):
    floor((298, 420, 1), (ox, 60, -.5), (.055, .085, .035), "grass", .95)
    g, r = Geo(), random.Random(rng.random())
    for k in range(26):   # trodden path and clearing
        a = k * .7
        g.cyl(r.uniform(1.6, 3.2), .01, (r.uniform(-3.5, 4.5), r.uniform(-9, 4.5), k * .0006), mat((.12, .075, .042), "cloth"), seg=26, edge=.002)
    for k in range(150):   # pebbles, twigs, needles
        x, y = r.uniform(-15, 15), r.uniform(-8, 14)
        if k % 3:
            g.ball(r.uniform(.05, .14), (x, y, .04), mat((.17, .16, .15), "cloth"), scale=(1, 1, .6), seg=6)
        else:
            a, q = r.uniform(0, 3.1), r.uniform(.2, .6)
            g.tube([(x, y, .05), (x + q * math.cos(a), y + q * math.sin(a), .07)], .025, mat(DWOOD, "wood"), seg=4)
    put(g, "ground", (ox, 0, 0))
    for i in range(62):
        x, y = rng.uniform(-42, 42), rng.uniform(11, 66)
        if not (abs(x) < 4 and y < 17):
            P.pine(ox + x, y, rng, rng.uniform(1.1, 2.1))
    for i in range(10):
        P.pine(ox + rng.choice((-1, 1)) * rng.uniform(11, 20), rng.uniform(-7, 8), rng, rng.uniform(1.1, 1.8))
    for k in range(70):
        x, y = rng.uniform(-20, 20), rng.uniform(-6, 18)
        if abs(x) > 4.6 or y > 7:
            (ferns if k % 3 == 0 else grass)(ox + x, y, rng, rng.uniform(.8, 1.7))
    for x, y in ((-9.5, 3.4), (8.8, 7.6), (-3.8, 9.5)):
        mushroom(ox + x, y, rng, rng.uniform(.9, 1.4))
    for x, y, s in ((10.4, 2.6, 1.5), (-11, 6.6, 1.8), (1.5, 11.0, 1.1)):
        P.rock(ox + x, y, rng, s)
    fx, fy = ox + 5.6, 4.6
    campfire(fx, fy)
    S._point("fire_light", (fx, fy - .3, 1.9), 2300, (1.0, .47, .14)).data.shadow_soft_size = 1.0
    for x, y, a in ((2.6, 7.4, .25), (9.4, 5.6, 1.35)):   # log benches with bark and rings
        g = Geo()
        g.cyl(.6, 4.0, (0, 0, .62), mat((.13, .075, .04), "wood"), r=(0, R90, 0), seg=14)
        for sx in (-1, 1):
            for q in (.5, .34, .18):
                g.cyl(q, .02, (sx * (2.0 + .02 * (3 - q * 5)), 0, .62), mat((.42, .26, .12) if q != .34 else (.28, .15, .07), "wood"), r=(0, R90, 0), seg=16)
        put(g, "logseat", (ox + x, y, 0), a)
    S.TAKEN.append((fx, fy, 2))
    tent(ox - 6.4, 8.2, rng.choice([(.62, .22, .03), (.04, .20, .42), (.45, .04, .04)]), .35)
    g = Geo()   # backpack and cooking pot on a tripod
    g.rbox((1.0, .7, 1.4), (0, 0, .72), mat((.30, .05, .04), "cloth"), .22)
    g.rbox((.8, .3, .6), (0, -.42, .5), mat((.22, .04, .03), "cloth"), .12)
    g.cyl(.2, 1.3, (0, 0, 1.6), mat((.05, .16, .10), "knit"), r=(0, R90, 0))
    put(g, "pack", (ox - 3.4, 6.0, 0), .3)
    for i in range(40):
        g = S._sphere("firefly", .05, (ox + rng.uniform(-14, 14), rng.uniform(4, 22), rng.uniform(1, 7)), (.8, 1.0, .3, 1), emit=25, segs=4)
    folk("forest", ox, rng, [(2.4, 7.4, 0, 28, "sit", {"seat": 1.2, "talk": True, "face": "smile"}), (9.3, 6.2, 0, -52, "sit", {"seat": 1.2, "holds": "cup"})])
    S._area("moon_key", (ox - 10, -8, 14), 10, 1250, (.55, .66, 1.0)).rotation_euler = (math.radians(45), 0, math.radians(-30))
    S._moon(ox, (18, 170, 72), 6)
    S._stars(ox, rng)


def palm(x, y, rng, s=1.0):
    k = rng.randrange(3)

    def make():
        g, r = Geo(), random.Random(k + 5)
        lean = r.choice((-1, 1)) * r.uniform(1.2, 2.6)
        P_ = [(lean * (t / 10) ** 2, 0, t * 1.02) for t in range(11)]
        for a, b in zip(P_, P_[1:]):   # ringed trunk
            g.tube([a, b], [.40 - .017 * a[2], .30 - .015 * a[2]], mat((.26, .16, .08) if int(a[2] * 2) % 2 else (.32, .20, .10), "wood"), seg=12)
        top = np.array(P_[-1])
        for j in range(12):
            a, q = j * math.tau / 12 + r.uniform(-.12, .12), r.uniform(3.4, 4.4)
            c, n, up = math.cos(a), math.sin(a), r.uniform(.5, 1.2)
            pt = lambda t: top + np.array([c * q * t, n * q * t, up * 2.2 * t - 3.1 * t * t])
            col = tuple(v * r.uniform(.8, 1.25) for v in (.07, .30, .05))
            g.tube([pt(t / 6) for t in range(7)], [.07, .06, .05, .045, .035, .025, .01], mat(dark(col, .8), "cloth"), seg=5)
            for i in range(2, 16):
                t = i / 15
                p, ln = pt(t), 1.15 * math.sin(math.pi * min(1, t * .85 + .1)) + .12
                for sd in (-1, 1):
                    g.tube([p, p + np.array([-n * sd * ln * .6 + c * .25, c * sd * ln * .6 + n * .25, -.08]), p + np.array([-n * sd * ln + c * .5, c * sd * ln + n * .5, -.5 * ln])], [.10, .09, .01], mat(col, "cloth"), flat=(1, .15), ref=(c, n, 0), seg=4)
        for j in range(4):
            g.ball(.32, top + np.array([.36 * math.cos(j * 1.57), .36 * math.sin(j * 1.57), -.25]), mat((.16, .08, .03), "wood"), seg=10)
        return g
    return put(P.shared(("palm", k), make), "palm", (x, y, 0), rng.uniform(0, 6), s)


def beach(ox, rng):
    sand = (.62, .45, .25)
    o = floor((298, 60, 1), (ox, -9, -.5), sand, "snow", .95)
    o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0
    g, r = Geo(), random.Random(rng.random())
    n, m = 90, 46   # sea with rolling waves
    v = [(-149 + 298 * i / n, 20.5 + 230 * (j / m) ** 1.8, (.22 * math.sin(j * 1.9 + .5 * math.sin(i * .5)) + .1 * math.sin(i * 1.1 + j)) * min(1, j / 4) - .08) for j in range(m + 1) for i in range(n + 1)]
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]
    sea = mat((.02, .20, .27), "leather").copy()
    sea.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .12
    g.add(v, f, sea)
    for k, (y, q) in enumerate(((19.8, .5), (21.6, .32), (25.0, .26), (31, .3))):   # foam lines
        g.tube([(-80 + i * 2.0, y + .7 * math.sin(i * .55 + k) + .3 * math.sin(i * 1.7), .03 + .04 * k) for i in range(81)], [q * (1 + .4 * math.sin(i * 2.3 + k)) for i in range(81)], mat((.85, .88, .88), "cloth"), flat=(1, .16), ref=(0, 1, 0), seg=6)
    g.box((298, 5, .02), (0, 17.6, .012), mat((.36, .25, .14), "leather"))
    for k in range(60):   # shells, pebbles, seaweed
        x, y = r.uniform(-16, 16), r.uniform(-5, 18)
        if k % 4 == 0:
            for q in range(5):
                a = -.8 + q * .4
                g.tube([(x, y, .04), (x + .2 * math.sin(a), y + .2 * math.cos(a), .06)], [.015, .05], mat((.8, .55, .48)), seg=5)
        else:
            g.ball(r.uniform(.05, .11), (x, y, .03), mat((.5, .42, .35)), scale=(1, .8, .5), seg=6)
    for x, y in ((-4.6, 5.0), (6.4, -.6)):   # starfish
        for q in range(5):
            a = q * math.tau / 5
            g.tube([(x, y, .08), (x + .42 * math.cos(a), y + .42 * math.sin(a), .05)], [.13, .03], mat((.70, .20, .06), "cloth"), seg=7)
    put(g, "shore", (ox, 0, 0))
    for x, y in ((-17, 9), (-12, 13.5), (13.5, 12.5), (19, 8), (-28, 12), (29, 11), (38, 14), (-40, 9)):
        palm(ox + x + rng.uniform(-1, 1), y, rng, rng.uniform(1.0, 1.3))
    # lifeguard tower
    g, w, red = Geo(), mat(WHITE, "wood"), mat((.55, .04, .03))
    for sx in (-1.5, 1.5):
        for sy in (-1.5, 1.5):
            g.rbox((.3, .3, 5), (sx, sy, 2.5), w, .04)
        g.tube([(sx, -1.5, .3), (sx, 1.5, 4.6)], .07, w)
        g.tube([(-sx, -1.55, .3), (sx, -1.55, 4.6)], .07, w)
    g.rbox((5.2, 5.6, .25), (0, -.4, 5.0), mat((.42, .26, .13), "wood"), .05)
    for k in range(8):
        g.box((3.6, .1, .42), (0, 1.7, 5.35 + k * .42), red if k % 2 else w)
        for sx in (-1.8, 1.8):
            g.box((.1, 3.0, .42), (sx, .25, 5.35 + k * .42), red if k % 2 else w)
    g.box((3.6, .1, 1.3), (0, -1.25, 5.8), red)
    for sx in (-1, 1):
        g.box((2.7, 4.4, .16), (sx * 1.15, 0, 9.0), red, r=(0, sx * .42, 0))
        g.rbox((.2, .2, 3.4), (sx * 1.75, -1.25, 6.8), w, .04)
    for q in np.linspace(-2.5, 2.5, 7):
        g.tube([(q, -3.1, 5.1), (q, -3.1, 6.3)], .05, w)
    g.tube([(-2.5, -3.1, 6.3), (2.5, -3.1, 6.3)], .07, w)
    for sx in (-.5, .5):
        g.tube([(2.2 + sx, -3.2, 5.1), (2.2 + sx, -5.4, 0)], .08, w)
    for k in range(7):
        g.tube([(1.7, -3.4 - k * .3, 4.6 - k * .68), (2.7, -3.4 - k * .3, 4.6 - k * .68)], .06, w)
    g.torus(.55, .15, (-1.0, -3.25, 5.75), mat((.75, .2, .03)), r=(R90, 0, 0))
    g.tube([(-1.9, 1.5, 8.4), (-1.9, 1.5, 12)], .05, METAL())
    g.box((1.6, .04, 1.0), (-1.05, 1.5, 11.4), mat((.75, .5, .02), "cloth"))
    o = put(g, "tower", (ox + 8.4, 12.6, 0))
    text("LIFEGUARD", (0, -1.36, 5.85), .48, WHITE).parent = o
    S.TAKEN.append((ox + 8.4, 11, 4))

    def umbrella(x, y, c, tilt=.12):
        g, m1, m2 = Geo(), mat(c, "cloth"), mat(WHITE, "cloth")
        g.tube([(0, 0, 0), (0, 0, 6.0)], .08, METAL((.8, .8, .8)))
        for k in range(12):
            a, b = k * math.tau / 12, (k + 1) * math.tau / 12
            rows = [(.05, 6.0), (1.2, 5.75), (2.3, 5.2), (3.0, 4.5)]
            for (p, zp), (q, zq) in zip(rows, rows[1:]):
                g.add([(p * math.cos(a), p * math.sin(a), zp), (q * math.cos(a), q * math.sin(a), zq), (q * math.cos(b), q * math.sin(b), zq), (p * math.cos(b), p * math.sin(b), zp)], [(0, 1, 2, 3)], m1 if k % 2 else m2, flat=True)
            g.poly([(-.78, 0), (.78, 0), (0, -.35)][::-1], .03, m1 if k % 2 else m2, at=(3.0 * math.cos((a + b) / 2) * .97, 3.0 * math.sin((a + b) / 2) * .97, 4.5), r=(0, 0, (a + b) / 2 + R90))
        g.ball(.13, (0, 0, 6.05), m2, seg=8)
        o = put(g, "umbrella", (x, y, 0), rng.uniform(0, .5))
        o.rotation_euler.y = tilt
    spots = []
    for k, (x, y) in enumerate(((-7.6, 7.6), (15.4, 5.4), (-19.5, 4.2), (24, 6), (-13, -13), (12, -17), (-20, -27), (21, -30))):
        c = P.FAIR[(k * 2 + rng.randrange(2)) % 5]
        umbrella(ox + x, y, c, rng.choice((-.12, .12)))
        g = Geo()
        for q in range(8):   # striped towel, cooler, bag, flip-flops
            g.box((1.9, .52, .05), (0, -1.9 + q * .52, .06), mat(c if q % 2 else WHITE, "cloth"))
        g.rbox((1.3, .9, .9), (2.0, .6, .5), mat((.05, .25, .5)), .08)
        g.rbox((1.4, 1.0, .22), (2.0, .6, 1.02), mat(WHITE), .08)
        for q in (0, .3):
            g.rbox((.2, .5, .06), (1.5 + q, -1.1, .06), mat((.7, .1, .2)), .03)
        put(g, "towel", (ox + x + 1.0, y - .6, 0), rng.uniform(-.2, .2))
        S.TAKEN.append((ox + x + 1, y, 3))
        spots.append((x - .9, y - .9, 0, 10, "sit", {"seat": .2 + .16, "face": "smile"}))
    g = Geo()   # footprints across the sand
    for j, (x0, y0, a, n_) in enumerate(((-1.0, -34, .05, 26), (4.5, -26, -.25, 20), (-14, -20, .9, 18))):
        for k in range(n_):
            side = .22 * (1 - 2 * (k % 2))
            g.cyl(.2, .02, (x0 + math.sin(a) * k * 1.05 + side, y0 + math.cos(a) * k * 1.05, j * .004), mat(dark(sand, .62), "cloth"), seg=10, edge=.004)
    put(g, "prints", (ox, 0, .01), 0, (1, 1, 1))
    g = Geo()   # sandcastle with bucket and spade
    sm = mat(dark(sand, .85), "cloth")
    g.rbox((2.2, 1.9, .8), (0, 0, .4), sm, .1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.cyl(.42, 1.5, (sx * 1.05, sy * .9, .75), sm, r2=.36)
            g.cyl(.44, .5, (sx * 1.05, sy * .9, 1.7), sm, r2=.04)
            for k in range(6):
                g.box((.13, .13, .14), (sx * 1.05 + .33 * math.cos(k * 1.05), sy * .9 + .33 * math.sin(k * 1.05), 1.52), sm)
    g.cyl(.55, 1.1, (0, 0, 1.2), sm, r2=.48)
    g.tube([(0, 0, 1.7), (0, 0, 2.6)], .03, mat(DWOOD))
    g.poly([(0, 0), (.5, .16), (0, .34)], .02, mat((.7, .05, .04), "cloth"), at=(0, 0, 2.24))
    g.poly([(-.2, 0), (.2, 0), (.2, .35), (.12, .5), (-.12, .5), (-.2, .35)], .05, mat(dark(sand, .35)), at=(0, -.97, .05))
    g.cyl(.36, .75, (1.9, -.9, .38), mat((.05, .25, .6)), r2=.45)
    g.torus(.44, .02, (1.9, -.9, .85), mat(WHITE), r=(1.1, 0, 0), arc=(0, 180))
    put(g, "castle", (ox - 4.4, 10.4, 0))
    S.TAKEN.append((ox - 4.4, 10.4, 2.6))
    g = Geo()   # beach ball
    for k in range(6):
        v, f = [], []
        for i in range(7):
            for j in range(9):
                a, b = (k + i / 6) * math.tau / 6, -R90 + j * math.pi / 8
                v.append((.75 * math.cos(b) * math.cos(a), .75 * math.cos(b) * math.sin(a), .75 * math.sin(b)))
        f = [(i * 9 + j, (i + 1) * 9 + j, (i + 1) * 9 + j + 1, i * 9 + j + 1) for i in range(6) for j in range(8)]
        g.add(v, f, mat([(.65, .04, .04), WHITE, (.04, .2, .6), WHITE, (.8, .5, .03), WHITE][k]), at=(0, 0, .75), r=(.5, .4, 0))
    put(g, "beachball", (ox + 5.4, 4.4, 0))
    for k, x in enumerate((-10.8, -12.2)):   # surfboards in the sand
        g, c = Geo(), P.FAIR[(k + 1) % 5]
        g.zloft([(0, .15, .05), (.8, .62, .08), (3.0, .80, .09), (5.4, .55, .08), (6.4, .03, .03)], mat(c), e=2.2, seg=24)
        g.box((.1, .2, 5.4), (0, 0, 3.0), mat(WHITE))
        o = put(g, "surf", (ox + x, 10.6, -.3))
        o.rotation_euler = (-.10, .08 * (1 - 2 * k), 0)
    for x, y, s in ((-46, 120, 2.2), (30, 150, 2.6)):   # sailing boats
        g = Geo()
        g.zloft([(0, 2.6, .8), (.7, 3.4, 1.1), (1.2, 3.6, 1.15)], mat(WHITE), e=2.4, seg=24)
        g.tube([(0, 0, 1), (0, 0, 9)], .1, mat(DWOOD))
        g.poly([(.2, 0), (3.2, 0), (.2, 7)], .05, mat(OFF, "cloth"), at=(0, 0, 1.8))
        g.poly([(-2.6, 0), (-.2, 0), (-.2, 6)], .05, mat((.6, .08, .05), "cloth"), at=(0, 0, 1.8))
        put(g, "boat", (ox + x, y, -.3), 0, s)
    folk("beach", ox, rng, spots[:3] + [(7.6, 10.9, 5.15, 0, "idle", {})])
    S._sphere("sun_disc", 11, (ox + 10, 290, 16), (1.0, .52, .18, 1), emit=7, segs=32)


def park(ox, rng, night=False):
    floor((298, 420, 1), (ox, 60, -.5), (.085, .22, .045), "grass", .95)
    floor((160, 9.0, .06), (ox, 1.1, .0), (.36, .30, .23), "tiles", .9, .42)
    g, r = Geo(), random.Random(rng.random())
    kerb = mat((.38, .37, .34), "cloth")
    for k in range(66):
        for y in (-3.5, 5.7):
            g.rbox((2.3, .35, .24), (-78 + k * 2.4, y, .06), kerb, .06)
    fx, fy = -7.5, 16.5   # round place with fountain
    g.cyl(7.2, .05, (fx, fy, .02), mat((.40, .35, .28), "cloth"), seg=48, edge=.01)
    st, water = mat((.46, .45, .42), "cloth"), mat((.05, .24, .34), "leather")
    g.torus(4.2, .42, (fx, fy, .55), st, seg=48)
    g.cyl(4.2, .7, (fx, fy, .35), st, seg=48)
    g.cyl(4.0, .06, (fx, fy, .74), water, seg=48, edge=.01)
    g.zloft([(.7, .9, .9), (1.2, .5, .5), (2.4, .38, .38), (2.7, .6, .6), (3.0, 2.0, 2.0), (3.2, 2.1, 2.1)], st, at=(fx, fy, 0), e=2, seg=32)
    g.cyl(1.9, .05, (fx, fy, 3.2), water, seg=32, edge=.01)
    g.zloft([(3.2, .35, .35), (4.4, .2, .2), (4.6, .9, .9), (4.8, .95, .95)], st, at=(fx, fy, 0), e=2, seg=24)
    jet = mat((.72, .86, .95), "glass", glow=.35)
    for k in range(16):
        a = k * math.tau / 16
        c, n = math.cos(a), math.sin(a)
        g.tube([(fx + 2.0 * c, fy + 2.0 * n, 3.2), (fx + 2.6 * c, fy + 2.6 * n, 2.6), (fx + 2.9 * c, fy + 2.9 * n, .8)], [.06, .07, .10], jet, seg=6)
        if k % 2:
            g.tube([(fx, fy, 4.9), (fx + .6 * c, fy + .6 * n, 6.4), (fx + 1.3 * c, fy + 1.3 * n, 5.6), (fx + 1.6 * c, fy + 1.6 * n, 3.3)], [.07, .06, .05, .06], jet, seg=6)
    g.cyl(.13, 2.4, (fx, fy, 6.0), jet, r2=.03, seg=8)
    # flower beds along the path
    for bx in (-17, 11.5, 27, -31):
        g.rbox((6.4, 1.7, .35), (bx, 7.3, .12), mat((.10, .055, .03), "cloth"), .15)
        for k in range(34):
            x, y, h = bx + r.uniform(-2.9, 2.9), 7.3 + r.uniform(-.6, .6), r.uniform(.45, .85)
            c = r.choice([(.75, .05, .08), (.85, .55, .03), (.8, .75, .75), (.40, .10, .55), (.85, .25, .30)])
            g.tube([(x, y, .2), (x, y, .25 + h)], .025, mat((.06, .25, .05), "cloth"), seg=4)
            for q in range(5):
                g.ball(.09, (x + .11 * math.cos(q * 1.257), y + .11 * math.sin(q * 1.257), .27 + h), mat(c, "cloth"), scale=(1, 1, .5), seg=6)
            g.ball(.06, (x, y, .31 + h), mat((.8, .5, .03)), seg=6)
    put(g, "parkground", (ox, 0, 0))
    S.TAKEN.append((ox + fx, fy, 5))
    # a second path leads towards the camera, with trees and bushes on both sides
    floor((5.0, 80, .05), (ox, -43.6, .0), (.36, .30, .23), "tiles", .9, .42)
    for k in range(20):
        sx, y = 1 - 2 * (k % 2), -13 - k * 2.6 + rng.uniform(-1, 1)
        P.tree(ox + sx * rng.uniform(13, 34), y, rng, rng.uniform(1.0, 1.4))
        P.bush(ox + sx * rng.uniform(6.5, 12), y - 1, rng, rng.uniform(.8, 1.3))
        for q in range(3):
            grass(ox + sx * rng.uniform(3.4, 10), y + q, rng, rng.uniform(.7, 1.2), (.09, .28, .045))
    # playground: swing set and slide
    g, red, blue, yel = Geo(), mat((.60, .05, .04)), mat((.03, .18, .50)), mat((.80, .48, .03))
    for sx in (-3.4, 3.4):
        for sy in (-1.6, 1.6):
            g.tube([(sx, sy, 0), (sx, 0, 7.4)], .13, red)
    g.tube([(-3.7, 0, 7.4), (3.7, 0, 7.4)], .14, red)
    for x in (-1.6, 1.6):
        for q in (-.55, .55):
            g.tube([(x + q, 0, 7.4), (x + q, 0, 1.4)], .03, METAL(), seg=5)
        g.rbox((1.5, .6, .1), (x, 0, 1.35), mat(BLACK), .04)
    for sx in (5.9, 7.5):
        for sy in (-.8, .8):
            g.rbox((.18, .18, 6.4), (sx, sy, 3.2), blue, .05)
    g.rbox((1.9, 1.9, .15), (6.7, 0, 4.0), yel, .04)
    for k in range(7):
        g.tube([(7.6, -.7, .5 + k * .55), (7.6, .7, .5 + k * .55)], .06, yel)
    g.zloft([(6.4, 1.4, 1.4), (7.6, .05, .05)], red, at=(6.7, 0, 0), e=4, seg=20)
    pts = [(5.8, 0, 4.0), (4.9, 0, 3.4), (3.9, -.0, 2.0), (3.1, 0, .9), (2.3, 0, .55)]
    g.tube([(x, y - 2.2 * (1 - i / 4) * 0, z) for i, (x, y, z) in enumerate(pts)], 1, yel, flat=(.75, .08), ref=(0, 1, 0), seg=10)
    for q in (-.75, .75):
        g.tube([(x, q, z + .2) for x, _, z in pts], .1, yel, seg=8)
    o = put(g, "playground", (ox + 9.5, 16.5, 0), 0)
    S.TAKEN.append((ox + 11, 16.5, 5))
    for x, y, a in ((6.6, 7.4, 0), (-4.4, 7.4, 0), (20, 7.4, 0), (-24, 7.4, 0)):
        P.bench(ox + x, y, a)
        S.TAKEN.append((ox + x, y, 2.4))
    for x in (-10.5, 2.0, 16.5, 32, -27, -40):
        P.lamp(ox + x, 6.5, on=night)
        S.TAKEN.append((ox + x, 6.5, .8))
        if night and abs(x) < 20:
            S._point("plamp", (ox + x, 5.5, 9.2), 700, (1.0, .74, .42))
    P.bin_(ox + 9.9, 7.0, (.05, .17, .07))
    for k in range(26):
        x, y = rng.uniform(-48, 48), rng.uniform(21, 44)
        P.tree(ox + x, y, rng, rng.uniform(.95, 1.4))
    for x, y in ((-16.5, 9.5), (17.5, 10), (0.6, 21), (-26, 11), (28, 12)):
        P.tree(ox + x, y, rng, rng.uniform(1.0, 1.25))
        S.TAKEN.append((ox + x, y, 1.5))
    for k in range(9):
        P.bush(ox + rng.choice((-1, 1)) * rng.uniform(12, 40), rng.uniform(8.5, 19), rng, rng.uniform(1.0, 1.6))
    for k in range(120):
        x, y = rng.uniform(-24, 24), rng.choice((rng.uniform(6.2, 22), rng.uniform(-9, -4)))
        if math.hypot(x - fx, y - fy) > 7.6 and abs(y - 7.4) > .9 and (y > 0 or abs(x) > 3.2):
            grass(ox + x, y, rng, rng.uniform(.6, 1.0), (.09, .28, .045))
    for k in range(5):   # pigeons on the path
        P.bird(ox + rng.uniform(4.2, 9) * rng.choice((-1, 1)), rng.uniform(-2, 2.5), .06)
    P.fence(ox, 47, 120)
    S._town_backdrop(ox, rng, y0=58, rows=2, night=night, tag="pb")
    if not night:
        for i in range(9):
            S._cloud(f"pc{i}", ox + rng.uniform(-90, 90), rng.uniform(120, 160), rng.uniform(34, 62), rng.uniform(1.2, 2.2), rng)
    folk("park", ox, rng, [(7.4, 7.1, 0, -8, "sit", {"holds": "donut", "seat": 1.35}), (-5.2, 7.1, 0, 6, "sit", {"talk": True, "face": "smile", "seat": 1.35}), (-3.0, 7.1, 0, -14, "sit", {"seat": 1.35})])


BUILDERS = {"cafeteria": cafeteria, "gym": gym, "train": train, "basement": basement, "rooftop": rooftop, "neon_street": neon_street,
            "forest": forest, "beach": beach}
