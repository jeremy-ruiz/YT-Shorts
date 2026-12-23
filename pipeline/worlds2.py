"""Models for whole story worlds, part 2: the clockwork town (ep25), the town on a train (ep26), the painted faces (ep27).

Same conventions as worlds.py: figure scale, front towards -Y, PIECES maps a piece type to fn(x, y, z, p, rng) -> objects.
Endless motion (gears, wheels, landscape rushing past, rain) comes from "spin" / "drift" on the piece (sets.py, LOOPS).
"""
import math
import os
import random
import tempfile

import bpy
from mathutils import Vector
import numpy as np

import figure
import props3d as P
import worlds as W
from geo import Geo, mat
from props3d import BLACK, BRASS, DWOOD, STEEL, WHITE, WOOD, dark, light, put, shared

GOLD, IRON, PAPER = (.86, .55, .13), (.07, .07, .08), (.80, .74, .58)
UP = (1.5708, 0, 0)       # turns a cylinder or ring so that it faces the camera


def _light(at, power, col=(1, .72, .4), size=.4, name="w2l"):
    d = bpy.data.lights.new(name, "POINT")
    d.energy, d.color, d.shadow_soft_size = power, col, size
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = at
    return o


def _picture(name, img, w, h, at, alpha=False, glow=0.0, rough=.8):
    """A drawn image (PIL) as a panel facing the camera, centre at `at`."""
    path = os.path.join(tempfile.gettempdir(), f"bh_{name}_{os.getpid()}.png")
    img.save(path)
    m = bpy.data.materials.new("pic_" + name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if alpha:
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if glow:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = glow
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = q
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.location = at
    return o


def _srgb(c, k=1.0):
    import faces
    return faces._rgb(c, k)


def _font(size):
    from PIL import ImageFont
    return ImageFont.load_default(size)


# ================================================================ ep25: the clockwork town
def brass_plate(x, y, z, p, rng):
    """The town's ground: a brass gear wheel "r" with cobbles in the middle (top = z), standing in an empty golden plain."""
    r, g = p.get("r", 74.0), Geo()
    br, dk = mat((.62, .38, .10), "metal"), mat((.30, .18, .06), "metal")
    g.cyl(r, 5.0, (0, 0, -2.5), br, seg=120, edge=.4)
    n = int(p.get("teeth", 44))
    for k in range(n):
        a = 2 * math.pi * k / n
        g.rbox((6.5, 2 * math.pi * r / n * .52, 4.4), ((r + 2.4) * math.cos(a), (r + 2.4) * math.sin(a), -2.6), br, .5, r=(0, 0, a), top=(.8, .8))
    for q in (.985, .90):
        g.torus(r * q, .32, (0, 0, .06), dk, seg=110)
    for k in range(60):
        a = 2 * math.pi * k / 60
        g.ball(.55, (r * .943 * math.cos(a), r * .943 * math.sin(a), .05), mat(GOLD, "metal"), scale=(1, 1, .5), seg=10)
    g.cyl(r * .3, 4, (0, 0, -7), dk, seg=40)
    out = [put(g, "bplate", (x, y, z))]
    import sets
    t = Geo()
    t.cyl(r * .885, .3, (0, 0, -.10), mat((.5, .5, .5)), seg=100, edge=.05)
    top = put(t, "bplatetop", (x, y, z))
    top.data.materials[0] = sets.pattern_material(tuple(p.get("color", (.50, .42, .34))) + (1,), "stone", .5)
    e = Geo()   # the plain around it, slightly rolling
    m1, m2 = mat((.62, .44, .16), "cloth"), mat((.54, .37, .13), "cloth")
    e.cyl(196, 1, (0, 0, -9.5), m1, seg=90)
    rr = random.Random(3)
    for k in range(34):
        a, q = rr.uniform(0, 6.28), rr.uniform(r + 34, 172)
        s = rr.uniform(8, 20)
        e.ball(s, (q * math.cos(a), q * math.sin(a), -9.6), m1 if k % 2 else m2, scale=(1.6, 1.1, .16), seg=20)
    return out + [top, put(e, "plain", (x, y, z))]


def rim_key(x, y, z, p, rng):
    """The giant wind-up key in the side of the town's plate."""
    g = Geo()
    figure.back_key(g, (0, 0, 0), 1.0)
    return [put(g, "rimkey", (x, y, z), 0, p.get("scale", 14.0))]


def kitchen_unit(x, y, z, p, rng):
    """Kitchen counter "w" wide against a wall (its back at y): cupboards, sink under a tap, tiles, wall cupboards, dishes."""
    w, g = p.get("w", 9.0), Geo()
    c, c2 = tuple(p.get("color", (.30, .46, .40))), (.62, .50, .34)
    wm, tm, top = mat(c), mat((.86, .84, .76)), mat(c2, "wood")
    g.box((w, 2.3, 2.7), (0, -1.15, 1.5), wm)
    g.box((w - .1, 2.0, .3), (0, -1.1, .15), mat(dark(c, .4)))
    g.rbox((w + .2, 2.6, .25), (0, -1.25, 2.95), top, .06)
    n = max(2, int(w / 1.9))
    for k in range(n):
        cx = -w / 2 + (k + .5) * w / n
        g.rbox((w / n - .16, .12, 1.7), (cx, -2.34, 1.25), mat(light(c, .12)), .05)
        g.rbox((w / n - .5, .06, 1.35), (cx, -2.41, 1.25), wm, .03)
        g.rbox((w / n - .16, .12, .6), (cx, -2.34, 2.48), mat(light(c, .12)), .05)
        g.ball(.09, (cx + w / n * .3, -2.48, 1.6), mat(BRASS, "metal"), seg=8)
        g.ball(.09, (cx, -2.44, 2.48), mat(BRASS, "metal"), seg=8)
    for i in range(int(w / .7)):   # tiles
        for j in range(4):
            g.rbox((.66, .06, .66), (-w / 2 + .35 + i * .7, -.04, 3.45 + j * .7), tm if (i + j) % 5 else mat((.45, .60, .62)), .03, seg=1)
    sx = p.get("sink", w * .2)
    g.rbox((2.0, 1.4, .1), (sx, -1.3, 3.05), mat(STEEL, "metal"), .05)
    g.rbox((1.7, 1.1, .1), (sx, -1.3, 3.08), mat((.2, .21, .22), "leather"), .05)
    g.tube([(sx, -.35, 3.05), (sx, -.35, 4.3), (sx, -.7, 4.6), (sx, -1.1, 4.3)], .09, mat(STEEL, "metal"), seg=8)
    for s in (-1, 1):   # wall cupboards left and right, open shelf with plates in the middle
        cw = w * .3
        cx = s * (w / 2 - cw / 2)
        g.rbox((cw, 1.2, 2.6), (cx, -.6, 7.7), wm, .05)
        for q in (-1, 1):
            g.rbox((cw / 2 - .1, .1, 2.3), (cx + q * cw / 4, -1.24, 7.7), mat(light(c, .12)), .04)
            g.ball(.08, (cx + q * .2, -1.36, 7.1), mat(BRASS, "metal"), seg=8)
    g.rbox((w * .4, .9, .14), (0, -.5, 6.7), top, .03)
    for k in range(5):
        g.cyl(.42, .05, (-w * .16 + k * w * .08, -.35, 7.2), mat([(.85, .83, .78), (.55, .70, .78)][k % 2]), r=(1.35, 0, 0), seg=20)
    for k in range(4):   # jars and a mug tree on the counter
        g.cyl(.24, .6, (-w * .42 + k * .62, -.6, 3.4), mat([(.75, .22, .12), (.85, .6, .15), (.35, .5, .3), (.85, .8, .7)][k]), seg=14)
        g.cyl(.2, .1, (-w * .42 + k * .62, -.6, 3.75), mat(DWOOD, "wood"), seg=12)
    return [put(g, "kitchen", (x, y, z), 0)]


def stove(x, y, z, p, rng):
    """Enamel stove with oven window, pot and kettle; back at y."""
    g, e = Geo(), mat((.82, .78, .68))
    g.rbox((3.2, 2.5, 3.0), (0, -1.25, 1.55), e, .12)
    g.rbox((3.3, 2.6, .16), (0, -1.28, 3.08), mat(BLACK, "leather"), .05)
    g.rbox((2.5, .12, 1.4), (0, -2.52, 1.25), mat(light((.82, .78, .68), .3)), .06)
    g.rbox((1.7, .1, .7), (0, -2.60, 1.35), mat((1, .45, .12), glow=1.4), .05)
    g.cyl(.07, 2.2, (0, -2.75, 2.1), mat(STEEL, "metal"), r=(0, 1.57, 0), seg=10)
    for k in range(4):
        g.cyl(.16, .14, (-1.1 + k * .73, -2.56, 2.62), mat(BLACK), r=UP, seg=12)
    for sx in (-.8, .8):
        for sy in (-.75, -1.8):
            g.torus(.45, .06, (sx, sy, 3.2), mat(IRON, "metal"), seg=20)
    g.cyl(.62, .8, (-.8, -1.8, 3.65), mat((.66, .10, .07)), seg=24)
    g.cyl(.66, .08, (-.8, -1.8, 4.08), mat((.66, .10, .07)), seg=24)
    g.ball(.1, (-.8, -1.8, 4.2), mat(BLACK), seg=8)
    g.zloft([(3.22, .5, .5), (3.6, .56, .56), (4.0, .3, .3)], mat((.35, .52, .60)), at=(.8, -.75, 0), e=2, seg=20)
    g.tube([(1.2, -.75, 3.6), (1.6, -.8, 4.0)], [.12, .07], mat((.35, .52, .60)), seg=8)
    g.torus(.42, .05, (.8, -.75, 3.95), mat(BLACK), r=UP, arc=(0, 180), seg=18)
    g.box((3.2, .2, 1.4), (0, -.1, 3.8), e)
    g.cyl(.4, 5.5, (0, -.4, 6.9), mat((.2, .2, .21), "metal"), seg=16)
    return [put(g, "stove", (x, y, z), 0)]


def pendant_lamp(x, y, z, p, rng):
    """Lamp hanging from the ceiling, z = ceiling height, "h" = length of the cord, "power"."""
    g, h = Geo(), p.get("h", 3.4)
    c = tuple(p.get("color", (.62, .10, .06)))
    g.cyl(.03, h, (0, 0, -h / 2), mat(BLACK), seg=6)
    g.cyl(.25, .12, (0, 0, -.06), mat(BRASS, "metal"), seg=14)
    g.shell([(-h - .9, 1.15, 1.15), (-h - .5, .8, .8), (-h - .1, .28, .28), (-h + .1, .16, .16)], mat(c), .05, e=2, seg=30)
    g.ball(.36, (0, 0, -h - .75), mat((1, .8, .5), glow=7), seg=14)
    o = [put(g, "plamp", (x, y, z))]
    if p.get("power", 420):
        o.append(_light((x, y, z - h - 1.4), p.get("power", 420), (1, .74, .45)))
    return o


def soup_bowl(x, y, z, p, rng):
    """Deep plate of tomato soup on a napkin with bread; z = table top."""
    g = Geo()
    g.rbox((1.7, 1.3, .03), (0, 0, .015), mat((.75, .70, .55), "cloth"), .01)
    g.zloft([(.03, .3, .3), (.1, .42, .42), (.32, .64, .64), (.36, .66, .66)], mat((.88, .86, .80)), e=2, seg=30)
    g.cyl(.60, .05, (0, 0, .375), mat((.72, .16, .03), "leather"), seg=28)
    for k in range(6):
        g.ball(.05, (.3 * math.cos(k * 2.1), .3 * math.sin(k * 1.7), .405), mat((.12, .36, .08)), scale=(1, 1, .4), seg=6)
    g.rbox((.5, .3, .22), (.95, .25, .14), mat((.66, .38, .14), "cloth"), .09)
    if p.get("spoon", False):
        g.tube([(.75, -.5, .06), (.75, .3, .08)], .035, mat(STEEL, "metal"), seg=6)
    return [put(g, "soup", (x, y, z), 0)]


def _milk_jug(g, at=(0, 0, 0), s=1.0):
    x, y, z = at
    c = mat((.86, .86, .82))
    g.zloft([(z, .3 * s, .3 * s, x, y), (z + .25 * s, .4 * s, .4 * s, x, y), (z + .7 * s, .3 * s, .3 * s, x, y), (z + 1.0 * s, .34 * s, .34 * s, x, y)], c, e=2, seg=24)
    g.cyl(.29 * s, .03, (x, y, z + .99 * s), mat((.95, .95, .92)), seg=20)
    g.tube([(x + .3 * s, y, z + .85 * s), (x + .62 * s, y, z + .7 * s), (x + .55 * s, y, z + .35 * s), (x + .36 * s, y, z + .25 * s)], .05 * s, c, seg=8)
    g.torus(.36 * s, .02 * s, (x, y, z + .5 * s), mat((.15, .3, .6)), seg=24)


def milk_jug(x, y, z, p, rng):
    g = Geo()
    _milk_jug(g)
    return [put(g, "jug", (x, y, z), 0, p.get("scale", 1.0))]


def milk_glass(x, y, z, p, rng):
    g = Geo()
    g.cyl(.24, .62, (0, 0, .31), mat((.92, .92, .89)), r2=.28, seg=20)
    g.shell([(0, .27, .27), (.85, .33, .33)], mat((.75, .85, .92), "glass"), .02, e=2, seg=24)
    return [put(g, "glass", (x, y, z), 0, p.get("scale", 1.0))]


def milk_spill(x, y, z, p, rng):
    """Puddle of milk on the table with drops beside it."""
    g, m = Geo(), mat((.93, .93, .90), "leather")
    pts = [(.62 * (1 + .25 * math.sin(3 * a) + .12 * math.sin(5 * a + 1)) * math.cos(a), .4 * (1 + .2 * math.sin(2 * a)) * math.sin(a)) for a in [2 * math.pi * k / 26 for k in range(26)]]
    g.add([(a, b, 0) for a, b in pts] + [(a * .93, b * .93, .035) for a, b in pts], [(k, (k + 1) % 26, (k + 1) % 26 + 26, k + 26) for k in range(26)] + [tuple(range(26, 52))], m)
    for a, b, q in ((.95, -.2, .09), (.8, .4, .06), (-.85, .3, .07), (1.15, .1, .05)):
        g.cyl(q, .03, (a, b, .015), m, seg=12)
    return [put(g, "milkspill", (x, y, z), 0, p.get("scale", 1.0))]


def mark_frame(x, y, z, p, rng):
    """Door frame with pencil height lines: MILO on the left post climbs year by year, JUNO on the right post never does.
    Door opening 3.6 x 6.8, posts 1.9 wide, wall line at y."""
    from PIL import Image, ImageDraw
    g, f = Geo(), mat((.86, .84, .78))
    for s in (-1, 1):
        g.rbox((1.95, .34, 7.2), (s * 2.8, -.12, 3.6), f, .06)
        g.rbox((.16, .42, 7.2), (s * 1.86, -.16, 3.6), mat((.74, .72, .66)), .04)
        g.rbox((.16, .42, 7.2), (s * 3.74, -.16, 3.6), mat((.74, .72, .66)), .04)
    g.rbox((7.9, .5, .9), (0, -.16, 7.4), f, .08)
    g.box((3.5, .1, 6.8), (0, .0, 3.4), mat((.10, .08, .07)))
    g.rbox((3.4, .2, 6.7), (0, -.02, 3.35), mat((.34, .20, .10), "wood"), .05)
    for zz, hh in ((1.7, 2.5), (4.9, 2.9)):
        g.rbox((2.4, .12, hh), (0, -.12, zz), mat((.28, .16, .08), "wood"), .06)
    g.ball(.17, (1.3, -.3, 3.2), mat(BRASS, "metal"), seg=14)
    out = [put(g, "markframe", (x, y, z))]
    r = random.Random(8)
    for s, who in ((-1, "MILO"), (1, "JUNO")):
        W_, H_ = 340, 1360
        im = Image.new("RGBA", (W_, H_), (120, 110, 100, 0))
        d = ImageDraw.Draw(im)
        ink = (52, 48, 60, 235)
        d.text((W_ / 2, 60), who, font=_font(74), fill=(170, 40, 40, 245) if s < 0 else (90, 50, 150, 245), anchor="mm")
        for k in range(15 if s < 0 else 12):
            h = 1.55 + k * .235 if s < 0 else 4.86 + r.uniform(-.025, .025)     # height in units
            yy = H_ - h / 6.8 * H_
            for q in range(3):
                d.line([(40 + r.uniform(-8, 8), yy + r.uniform(-2, 2)), (205 + r.uniform(-14, 14), yy + r.uniform(-2, 2))], fill=ink, width=5)
            if s < 0:
                d.text((262, yy), str(k + 1), font=_font(40), fill=ink, anchor="mm")
        if s > 0:
            for k in range(12):
                d.text((74 + (k % 4) * 58, H_ - 4.86 / 6.8 * H_ + 44 + 42 * (k // 4)), str(k + 4), font=_font(36), fill=ink, anchor="mm")
        out.append(_picture("marks" + who, im, 1.7, 6.8, (x + s * 2.8, y - .30, z + 3.4), alpha=True))
    return out


def _shopfront(g, w, h, wall, trim, goods, lit=True):
    """Shop front "w" x "h", front at y = 0: door on the right, big window on the left with goods on shelves."""
    wm, tm = mat(wall), mat(trim, "wood")
    ww = w - 5.6                       # window from x0 to x0 + ww
    x0 = -w / 2 + .7
    cx = x0 + ww / 2
    g.box((w, .4, h - 7.6), (0, .2, 7.6 + (h - 7.6) / 2), wm)
    g.box((w, .4, 1.7), (0, .2, .85), wm)
    for a, b in ((-w / 2, x0), (x0 + ww, w / 2)):
        g.box((b - a, .4, 6.2), ((a + b) / 2, .2, 4.6), wm)
    for a in (x0, cx, x0 + ww):
        g.rbox((.26, .4, 6.0), (a, -.08, 4.65), tm, .05)
    for zz in (1.7, 7.6):
        g.rbox((ww + .5, .6, .3), (cx, -.12, zz), tm, .06)
    for k in range(int(w / 1.6)):
        g.rbox((1.3, .12, 1.2), (-w / 2 + .8 + k * 1.6, -.03, .85), mat(dark(wall, .8)), .05)
    P.door(g, w / 2 - 2.4, 0, 0, trim, frame=light(trim, .5), w=2.8, lit=lit, lamp=False)
    g.box((ww, .1, 6.2), (cx, 3.2, 4.6), mat((.62, .42, .24), "wood") if goods != "dark" else mat((.03, .035, .05)))
    for s in (-1, 1):
        g.box((.1, 3.2, 6.2), (cx + s * ww / 2, 1.6, 4.6), mat((.5, .34, .2), "wood") if goods != "dark" else mat((.03, .035, .05)))
    g.box((ww, 3.2, .12), (cx, 1.6, 1.7), tm)
    g.box((ww, 3.2, .12), (cx, 1.6, 7.7), tm)
    r = random.Random(goods)
    if goods in ("bread", "paint"):
        for j, zz in enumerate((1.8, 3.6, 5.4)):
            if j:
                g.box((ww - .2, 1.6, .12), (cx, 2.2, zz - .06), tm)
            for k in range(int(ww / .95)):
                px, py = x0 + .55 + k * .95, (1.0 if j == 0 else 2.0)
                if goods == "bread":
                    c = r.choice([(.62, .34, .10), (.72, .45, .16), (.50, .25, .07)])
                    if (k + j) % 3 == 0:
                        g.ball(.42, (px, py, zz + .3), mat(c, "cloth"), scale=(1, 1, .7), seg=14)
                    elif (k + j) % 3 == 1:
                        g.rbox((.78, .5, .5), (px, py, zz + .27), mat(c, "cloth"), .2)
                        for q in (-.2, 0, .2):
                            g.box((.05, .4, .03), (px + q, py, zz + .53), mat(light(c, .4)), r=(0, 0, .5))
                    else:
                        g.torus(.26, .13, (px, py - .1, zz + .42), mat(c, "cloth"), r=(1.3, 0, 0), seg=16)
                else:
                    c = [(.75, .08, .06), (.9, .55, .06), (.1, .4, .7), (.15, .5, .2), (.6, .2, .55), (.9, .8, .7), (.2, .12, .08)][(k * 3 + j) % 7]
                    g.cyl(.3, .75, (px, py, zz + .38), mat(c), seg=14)
                    g.cyl(.32, .1, (px, py, zz + .8), mat((.75, .75, .72), "metal"), seg=14)


def _awning(g, w, at, c1, c2, d=2.8):
    x, y, z = at
    n = int(w / 1.1)
    for k in range(n):
        m = mat(c1 if k % 2 else c2, "cloth")
        g.box((w / n, math.hypot(d, 1.2), .08), (x - w / 2 + (k + .5) * w / n, y - d / 2, z - .6), m, r=(math.atan2(1.2, d), 0, 0))
        g.ball(w / n / 2, (x - w / 2 + (k + .5) * w / n, y - d, z - 1.25), m, scale=(1, .1, 1), seg=12)
    for s in (-1, 1):
        g.tube([(x + s * w / 2, y, z - 1.9), (x + s * w / 2, y - d, z - 1.2)], .05, mat(IRON, "metal"), seg=6)


def _shop(goods, wall, trim, c1, c2, default):
    def make(x, y, z, p, rng):
        w, h, g = p.get("w", 15.0), p.get("h", 13.0), Geo()
        a, t = tuple(p.get("color", wall)), tuple(p.get("trim", trim))
        _shopfront(g, w, h, a, t, goods, p.get("lit", True))
        if goods != "dark":
            g.rbox((w - .6, .3, 1.7), (0, -.2, 10.3), mat(dark(t, .7), "wood"), .1)
        _awning(g, w - 1.0, (0, -.1, 9.2), c1, c2)
        g.box((w + .4, .8, .5), (0, .05, h), mat(t, "wood"))
        g.box((w, 9, h), (0, 7.7, h / 2), mat(dark(a, .6)))
        o = [put(g, "shop_" + goods, (x, y, z), 0)]
        if goods != "dark":
            t_ = P.text(str(p.get("text", default)), (0, -.38, 10.3), min(1.25, 1.55 * (w - 1.6) / max(4, len(str(p.get("text", default)))) ), (1, .88, .6), .5)
            t_.parent = o[0]
            if p.get("lit", True):
                lx = -w / 2 + .7 + (w - 5.6) / 2
                q = _light((lx, 1.2, 6.9), p.get("power", 260), (1, .75, .42))
                q.parent = o[0]
                o.append(q)
        return [o[0]]
    return make


def _gear_geo(g, r, n, th, m, dk, holes=True):
    """Gear wheel facing the camera, axis along y, centre at the origin."""
    ri = r * .86
    seg = n * 4
    pts = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        q = r if k % 4 in (1, 2) else ri
        pts.append((q * math.cos(a), q * math.sin(a)))
    if holes:   # rim, spokes and hub
        inner = [(r * .66 * math.cos(2 * math.pi * k / seg), r * .66 * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
        v = [(a, -th / 2, b) for a, b in pts] + [(a, th / 2, b) for a, b in pts] + [(a, -th / 2, b) for a, b in inner] + [(a, th / 2, b) for a, b in inner]
        f = []
        for k in range(seg):
            j = (k + 1) % seg
            f += [(k, j, j + seg, k + seg)[::-1], (k, j, j + 2 * seg, k + 2 * seg)[::1], (k + seg, j + seg, j + 3 * seg, k + 3 * seg)[::-1], (k + 2 * seg, j + 2 * seg, j + 3 * seg, k + 3 * seg)]
        g.add(v, f, m, flat=True)
        for k in range(5):
            a = 2 * math.pi * k / 5
            g.box((r * .52, th * .7, r * .13), (r * .42 * math.cos(a), 0, r * .42 * math.sin(a)), m, r=(0, -a, 0))
    else:
        g.poly(pts, th, m, at=(0, -th / 2, 0))
    g.cyl(r * .2, th * 1.5, (0, 0, 0), dk, r=UP, seg=24)
    g.cyl(r * .08, th * 2.2, (0, 0, 0), m, r=UP, seg=16)


def gear(x, y, z, p, rng):
    """Clockwork gear "r", "teeth", "th"; give it "spin": {"axis": "y", "dps": 30}."""
    r, n, th = p.get("r", 3.0), int(p.get("teeth", 18)), p.get("th", .5)
    c = tuple(p.get("color", (.70, .44, .12)))
    g = Geo()
    _gear_geo(g, r, n, th, mat(c, "metal"), mat(dark(c, .55), "metal"))
    return [put(g, "gear", (x, y, z))]


def gear_stairs(x, y, z, p, rng):
    """Inside of a brick clock tower: wooden stairs climbing the back wall from the left up to the right, "w", "h"."""
    w, h, g = p.get("w", 16.0), p.get("h", 12.0), Geo()
    n, m = 15, mat((.40, .24, .11), "wood")
    for k in range(n):
        px, pz = -w / 2 + (k + .5) * w / n, h * (k + 1) / n
        g.rbox((w / n + .35, 3.4, .28), (px, 0, pz - .14), m, .05)
        g.box((.12, 3.2, h / n), (px - w / n / 2, 0, pz - h / n / 2 - .1), mat((.30, .17, .08), "wood"))
        g.cyl(.07, 2.7, (px, -1.6, pz + 1.3), mat(IRON, "metal"), seg=6)
    ang = math.atan2(h, w)
    ln = math.hypot(w, h)
    for yy in (-1.75, 1.6):
        g.box((ln, .24, .7), (0, yy, h / 2 - .1), mat(DWOOD, "wood"), r=(0, -ang, 0))
    g.cyl(.11, ln, (0, -1.6, h / 2 + 2.95), mat((.5, .3, .12), "wood"), r=(0, 1.5708 - ang, 0), seg=10)
    return [put(g, "gstairs", (x, y, z))]


def clock_glass(x, y, z, p, rng):
    """The tower's clock face seen from inside: glowing milk glass, numbers mirrored, hands, iron ring. Centre at z."""
    r, hr = p.get("r", 5.6), p.get("hour", 7.1)
    g = Geo()
    g.cyl(r, .12, (0, 0, 0), mat((1.0, .70, .34), glow=p.get("glow", 1.5)), r=UP, seg=72)
    ir = mat(IRON, "metal")
    g.torus(r + .15, .42, (0, -.1, 0), mat((.36, .22, .08), "metal"), r=UP, seg=72)
    g.torus(r * .70, .06, (0, -.12, 0), ir, r=UP, seg=60)
    for k in range(60):
        a = k * math.pi / 30
        ln = .7 if k % 5 == 0 else .25
        g.box((.24 if k % 5 == 0 else .07, .08, ln), (math.sin(a) * r * .87, -.12, math.cos(a) * r * .87), ir, r=(0, a, 0))
    for a, ln, w in ((-(hr % 12) * math.pi / 6, r * .5, .36), (-(hr % 1) * 2 * math.pi, r * .8, .24)):
        q = Geo()
        q.poly([(-w * .5, -r * .12), (w * .5, -r * .12), (w * .8, ln * .6), (0, ln), (-w * .8, ln * .6)], .1, ir)
        Q = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        for v, nn in zip(q.v, q.n):
            v[:] = v @ Q.T + (0, -.3, 0)
            nn[:] = nn @ Q.T
        P._merge(g, q)
    g.cyl(.45, .5, (0, -.3, 0), mat(GOLD, "metal"), r=UP, seg=24)
    o = [put(g, "clockglass", (x, y, z))]
    if p.get("power", 500):
        o.append(_light((x, y - 3.0, z), p.get("power", 500), (1, .70, .36), 2.5))
    return o


CELL_W, CELL_H = 1.95, 1.18


def drawer_wall(x, y, z, p, rng):
    """Wall of small drawers with name tags, "cols" x "rows"; "names": {"row,col": "ROOK"} (row 0 = bottom), "gap": "row,col"
    = no drawer there, only a dark hole. Front at y."""
    nc, nr = int(p.get("cols", 8)), int(p.get("rows", 8))
    g, w1, w2 = Geo(), mat((.36, .20, .09), "wood"), mat((.46, .27, .12), "wood")
    w, h = nc * CELL_W, nr * CELL_H
    g.box((w + .5, 1.6, h + .5), (0, .95, h / 2 + .2), mat(DWOOD, "wood"))
    names, gap, texts = p.get("names", {}), str(p.get("gap", "")), []
    pool = P.NAMES
    for j in range(nr):
        for i in range(nc):
            cx, cz = -w / 2 + (i + .5) * CELL_W, .2 + (j + .5) * CELL_H
            if f"{j},{i}" == gap:
                g.box((CELL_W - .14, .1, CELL_H - .14), (cx, .10, cz), mat((.015, .01, .008)))
                continue
            g.rbox((CELL_W - .12, .2, CELL_H - .12), (cx, .06, cz), w1 if (i * 3 + j * 5) % 4 else w2, .05, seg=2)
            g.ball(.11, (cx, -.14, cz - .27), mat(BRASS, "metal"), seg=8)
            g.box((1.25, .03, .42), (cx, -.055, cz + .18), mat(PAPER, "cloth"))
            nm = names.get(f"{j},{i}")
            if nm:
                texts.append((nm, cx, cz + .18, .38))
            elif p.get("tags", True):
                texts.append((pool[(i * 5 + j * 11) % len(pool)], cx, cz + .18, .30))
    o = put(g, "drawerwall", (x, y, z), 0)
    for body, cx, cz, s in texts:
        P.text(body, (cx, -.08, cz), s, (.06, .03, .03), 0, .005).parent = o
    return [o]


def _spring(g, at, r, h, n, q, m, r2=None):
    x, y, z = at
    pts = [(x + (r + ((r2 or r) - r) * k / (n * 14)) * math.cos(k * 2 * math.pi / 14), y + (r + ((r2 or r) - r) * k / (n * 14)) * math.sin(k * 2 * math.pi / 14), z + h * k / (n * 14)) for k in range(n * 14 + 1)]
    g.tube(pts, q, m, seg=8)


def _gold_spring(g, at=(0, 0, 0), s=1.0):
    """Coiled golden mainspring with a hub."""
    m = mat((.95, .62, .12), "metal")
    _spring(g, at, .5 * s, 1.0 * s, 6, .075 * s, m)
    g.cyl(.12 * s, 1.3 * s, (at[0], at[1], at[2] + .5 * s), mat((.55, .32, .07), "metal"), seg=12)


def open_drawer(x, y, z, p, rng):
    """A drawer pulled out of the wall towards the camera: "kind" spring | hands | gold | photo, "text" on its tag, "w"."""
    w, kind, g = p.get("w", 2.6), p.get("kind", "spring"), Geo()
    m = mat((.46, .27, .12), "wood")
    g.box((w, 2.4, .1), (0, -1.0, .05), m)
    for s in (-1, 1):
        g.box((.1, 2.4, 1.0), (s * w / 2, -1.0, .5), m)
    g.rbox((w + .2, .16, 1.2), (0, -2.25, .5), mat((.36, .20, .09), "wood"), .05)
    g.ball(.13, (0, -2.42, .2), mat(BRASS, "metal"), seg=10)
    g.box((w * .8, .03, .5), (0, -2.35, .68), mat(PAPER, "cloth"))
    if kind == "spring":
        for k in range(4):
            _spring(g, (-w * .34 + k * w * .23, -1.3 + .3 * (k % 2), .15), .22, .95, 5, .04, mat(STEEL if k % 2 else (.75, .5, .2), "metal"))
    elif kind == "gold":
        _gold_spring(g, (0, -1.2, .15), 1.35)
    elif kind == "hands":
        hm = mat((.62, .40, .20), "wood")
        for s in (-1, 1):
            g.rbox((.36, .32, .8), (s * .5, -1.3, .55), hm, .1)
            for q in range(3):
                g.rbox((.10, .16, .42), (s * .5 - .12 + q * .12, -1.36, 1.1), hm, .045)
            g.rbox((.12, .16, .34), (s * .5 - s * .24, -1.36, .85), hm, .05, r=(0, -s * .5, 0))
            g.cyl(.14, .2, (s * .5, -1.3, .1), mat(BRASS, "metal"), seg=12)
    o = put(g, "odrawer", (x, y, z), 0)
    t = str(p.get("text", ""))
    if t:
        P.text(t, (0, -2.38, .68), min(.44, 1.35 * w / max(3, len(t))), (.06, .03, .03), 0, .005).parent = o
    return [o]


def mannequin(x, y, z, p, rng):
    """Unfinished wooden townsperson on an iron stand: no face, brass joints, "arms" 0-2, key hole in the chest."""
    g, w, b = Geo(), mat((.62, .40, .20), "wood"), mat(BRASS, "metal")
    h = p.get("scale", 1.0)
    g.cyl(1.0, .14, (0, .2, .07), mat(IRON, "metal"), seg=24)
    g.cyl(.09, 2.4, (0, .35, 1.2), mat(IRON, "metal"), seg=8)
    g.zloft([(1.95, .72, .42), (2.4, .84, .47), (3.4, .92, .5), (3.85, .62, .40)], w, e=4, seg=32)
    g.cyl(.2, .4, (0, 0, 4.0), b, seg=16)
    g.rbox((1.32, 1.22, 1.26), (0, 0, 4.78), w, .32)
    g.torus(.30, .05, (0, -.5, 3.0), b, r=UP, seg=20)
    g.box((.1, .06, .3), (0, -.5, 3.0), mat(BLACK))
    for k, s in enumerate((-1, 1)):
        g.ball(.24, (s * 1.05, 0, 3.62), b, seg=12)
        if k < int(p.get("arms", 1)):
            g.rbox((.40, .40, 1.0), (s * 1.12, 0, 3.0), w, .12)
            g.ball(.19, (s * 1.12, 0, 2.4), b, seg=10)
            g.rbox((.36, .36, .95), (s * 1.12, -.1, 1.85), w, .12, r=(.15, 0, 0))
    for s in (-1, 1):
        g.ball(.2, (s * .4, 0, 1.85), b, seg=10)
    return [put(g, "mannequin", (x, y, z), 0, h)]


def photo_back(x, y, z, p, rng):
    """Back of an old photo with handwriting: "lines": [text, ...], 7 x 5, tape corners. Centre at z."""
    from PIL import Image, ImageDraw
    w, h = p.get("w", 7.0), p.get("h", 8.4)
    im = Image.new("RGB", (int(w * 110), int(h * 110)), (214, 196, 156))
    d = ImageDraw.Draw(im)
    r = random.Random(2)
    for k in range(900):
        a, b = r.uniform(0, im.width), r.uniform(0, im.height)
        q = r.uniform(1, 5)
        c = r.randint(-12, 10)
        d.ellipse((a - q, b - q, a + q, b + q), fill=(214 + c, 196 + c, 156 + c))
    d.rectangle((14, 14, im.width - 15, im.height - 15), outline=(170, 146, 104), width=5)
    f = _font(p.get("size", 82))
    for i, t in enumerate(p.get("lines", [])):
        L = Image.new("RGBA", (im.width, 130), (0, 0, 0, 0))
        ImageDraw.Draw(L).text((im.width / 2, 64), t, font=f, fill=(44, 34, 74, 255), anchor="mm")
        L = L.transform(L.size, Image.AFFINE, (1, .22, -14, .012 * (-1) ** i, 1, 0), Image.BICUBIC)   # slanted like handwriting
        im.paste(L, (0, int(70 + i * 1.42 * p.get("size", 82))), L)
    o = [_picture("photoback" + str(abs(hash(tuple(p.get("lines", [])))) % 9999), im, w, h, (x, y, z))]
    g = Geo()
    g.rbox((w + .06, .06, h + .06), (0, .05, 0), mat((.55, .47, .34)), .02)
    o.append(put(g, "pback", (x, y, z)))
    return o


def suitcase(x, y, z, p, rng):
    g, c = Geo(), tuple(p.get("color", (.34, .17, .07)))
    s = p.get("scale", 1.0)
    g.rbox((2.4, .85, 1.6), (0, 0, .85), mat(c, "leather"), .16)
    for sx in (-.8, .8):
        g.rbox((.2, .92, 1.66), (sx, 0, .85), mat(dark(c, .5), "leather"), .05)
        g.rbox((.26, .1, .2), (sx, -.48, 1.2), mat(BRASS, "metal"), .03)
    g.torus(.34, .07, (0, 0, 1.66), mat(dark(c, .5), "leather"), r=UP, arc=(0, 180), seg=18)
    return [put(g, "suitcase", (x, y, z), 0, s)]


# ================================================================ ep26: the town on a train
DECK = 3.0        # height of a wagon floor
WAGON = 28.0      # distance from wagon to wagon


def _spoked(g, r, th, at, m, dk, n=8):
    x, y, z = at
    g.torus(r * .9, r * .13, (x, y, z), m, r=(0, 1.5708, 0), seg=28)
    g.cyl(r * .22, th * 1.8, (x, y, z), dk, r=(0, 1.5708, 0), seg=14)
    for k in range(n // 2):
        g.box((th * .6, r * 1.75, r * .13), (x, y, z), m, r=(k * 2 * math.pi / n, 0, 0))


def _frame(g, L, w):
    """Under-frame of a wagon: beams, two bogies, buffers, steps, coupling hooks."""
    ir, rd = mat(IRON, "metal"), mat((.30, .05, .03))
    for s in (-1, 1):
        g.box((.5, L, .7), (s * w * .36, 0, DECK - .75), ir)
        for yy in (-L * .32, L * .32):
            g.rbox((.4, 5.6, .8), (s * 4.55, yy, 1.35), ir, .1)
            for q in (-1.7, 1.7):
                g.cyl(.34, .3, (s * 4.8, yy + q, 1.2), mat((.45, .3, .1), "metal"), r=(0, 1.5708, 0), seg=14)
                g.torus(1.02, .14, (s * 4.0, yy + q, 1.2), mat((.24, .24, .26), "metal"), r=(0, 1.5708, 0), seg=26)
                for k in range(4):
                    g.box((.12, 1.9, .14), (s * 4.0, yy + q, 1.2), mat((.24, .24, .26), "metal"), r=(k * math.pi / 4 + .3, 0, 0))
        for e in (-1, 1):
            g.cyl(.18, .8, (s * 3.6, e * (L / 2 + .35), DECK - .7), ir, r=UP, seg=10)
            g.cyl(.62, .16, (s * 3.6, e * (L / 2 + .75), DECK - .7), ir, r=UP, seg=20)
    for e in (-1, 1):
        g.box((w * .9, .4, .8), (0, e * (L / 2 - .2), DECK - .75), rd)
        g.rbox((.5, 1.0, .35), (0, e * (L / 2 + .35), DECK - .8), ir, .1)


def house_wagon(x, y, z, p, rng):
    """A flat wagon with a whole little house on it. Travels towards +y; the porch with its railing is at the -y end
    (figures stand at y -10 .. -11.5, z 3; house walls y -5.5 .. 8.5, free platform behind it up to y 13). "k" = house design, "kind": home | school | bakery | rich, "gate": false = no railing at the end."""
    k, kind = int(p.get("k", 0)), p.get("kind", "home")
    L, w = 26.0, 16.0

    def make():
        g, wd = Geo(), mat((.40, .24, .12), "wood")
        r = random.Random(k * 7 + 1)
        _frame(g, L, w)
        for j in range(int(L / 1.0)):
            g.box((w, .95, .3), (0, -L / 2 + .5 + j, DECK - .15), mat(tuple(c * (.85 + .08 * (j % 4)) for c in (.40, .24, .12)), "wood"))
        for s in (-1, 1):
            g.box((.3, L, .5), (s * w / 2, 0, DECK - .2), mat((.62, .42, .10) if kind == "rich" else (.30, .05, .03)))
        rail = mat((.80, .56, .14), "metal") if kind == "rich" else mat((.80, .78, .72))
        for s in (-1, 1):   # porch railing at the sides (and the end, with a gap to step over)
            for yy in (-12.6, -10.4, -8.2):
                g.cyl(.09, 2.7, (s * 7.6, yy, DECK + 1.35), rail, seg=8)
            for zz in (1.4, 2.65):
                g.cyl(.08, 4.6, (s * 7.6, -10.4, DECK + zz), rail, r=UP, seg=8)
            for q in range(4):
                g.cyl(.09, 2.7, (s * (7.6 - q * 1.5), -12.7, DECK + 1.35), rail, seg=8)
            for zz in (1.4, 2.65):
                g.cyl(.08, 4.5, (s * 5.35, -12.7, DECK + zz), rail, r=(0, 1.5708, 0), seg=8)
        # garden boxes along the house, barrel, crate of coal, laundry
        for s in (-1, 1):
            g.rbox((.9, 9.0, .8), (s * 7.55, 2.0, DECK + .4), mat(DWOOD, "wood"), .08)
            for q in range(26):
                yy = -2.2 + q * .33
                c = [(.8, .12, .10), (.9, .65, .08), (.55, .2, .6), (.9, .85, .8)][q % 4]
                g.ball(.26, (s * 7.55 + r.uniform(-.2, .2), yy, DECK + 1.0), mat((.08, .27, .06), "cloth"), seg=7)
                if q % 2:
                    g.ball(.15, (s * 7.6 + r.uniform(-.2, .2), yy, DECK + 1.32 + r.uniform(0, .1)), mat(c), seg=7)
        g.rbox((1.0, .8, .75), (-6.9, -8.4, DECK + 3.0), mat((.60, .06, .05)), .2)   # mailbox
        g.cyl(.08, 2.7, (-6.9, -8.4, DECK + 1.35), mat(DWOOD, "wood"), seg=8)
        if kind == "school":
            g.rbox((5.4, .3, 1.5), (0, -5.75, DECK + 9.4), mat((.05, .17, .10)), .08)
            g.zloft([(0, .75, .75), (.3, .65, .65), (1.0, .35, .35), (1.25, .1, .1)], mat(BRASS, "metal"), at=(5.4, -6.4, DECK + 7.2), e=2, seg=18)
        for q in range(3):   # windows in the side walls and at the back (the cottage itself only has a front)
            h = Geo()
            for a in (-3.2, 3.2):
                P.window(h, a, 0, 4.6, 2.6, 3.2, lit=(q + k) % 2 == 0)
            P.window(h, 0, 0, 9.3, 1.9, 2.0, lit=q == 1)
            R = [np.array([[0, -1], [1, 0]]), np.array([[0, 1], [-1, 0]]), np.array([[-1, 0], [0, -1]])][q]   # right, left, back
            off = [(W.HOUSE_W / 2 + .02, 1.5), (-W.HOUSE_W / 2 - .02, 1.5), (0, 8.52)][q]
            for v, n in zip(h.v, h.n):
                v[:, :2] = v[:, :2] @ R.T + off
                v[:, 2] += DECK
                n[:, :2] = n[:, :2] @ R.T
            P._merge(g, h)
        if kind == "bakery":
            _awning(g, 8.0, (0, -5.5, DECK + 8.6), (.85, .82, .74), (.70, .12, .08), 2.2)
        return g
    o = [put(shared(("hwagon", k, kind), make), "hwagon", (x, y, z)), put(W._cottage(k), "whouse", (x, y - 5.5, z + DECK), 0)]
    if kind == "school":
        o.append(P.text("SCHOOL", (x, y - 5.94, z + DECK + 9.4), 1.15, (.92, .92, .86), .4))
    if kind == "home" and k % 2 == 0:
        g = Geo()   # laundry line from the house to a pole at the back
        g.cyl(.07, 5.0, (7.2, -12.3, DECK + 2.5), mat(DWOOD, "wood"), seg=8)
        g.tube([(7.2, -12.3, DECK + 4.8), (7.2, -9.8, DECK + 4.6), (6.9, -5.6, DECK + 4.8)], .025, mat(WHITE), seg=5)
        for q, c in enumerate(((.85, .85, .82), (.75, .15, .12), (.2, .4, .7))):
            g.box((.05, 1.2, 1.4), (7.2, -11.4 + q * 1.5, DECK + 3.95), mat(c, "cloth"), r=(.03 * q, .06, 0))
        o.append(put(g, "laundry", (x, y, z)))
    if p.get("rot"):   # sets.py only turns around each object's own origin; keep the parts together
        a = math.radians(p["rot"])
        for q in o:
            dx, dy = q.location.x - x, q.location.y - y
            q.location.x, q.location.y = x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a)
    return o


def steam_engine(x, y, z, p, rng):
    """Big old steam engine travelling towards +y (rot 180 = towards the camera): boiler, funnel, lamp, cab with glowing fire,
    cow catcher, coal tender. 34 long, centre at y."""
    g = Geo()
    ir, bk, rd, br = mat(IRON, "metal"), mat((.05, .09, .08), "leather"), mat((.50, .05, .03)), mat((.80, .52, .14), "metal")
    g.box((9, 32, .8), (0, 0, 2.6), ir)
    for s in (-1, 1):   # driving wheels, rods, small wheels
        for yy in (-1.5, 3.8, 9.1):
            _spoked(g, 2.3, .5, (s * 4.2, yy, 2.4), rd, ir, 12)
            g.cyl(.25, .5, (s * 4.7, yy, 1.7), br, r=(0, 1.5708, 0), seg=12)
        g.rbox((.22, 11.4, .5), (s * 4.85, 3.8, 1.7), mat(STEEL, "metal"), .08)
        _spoked(g, 1.2, .4, (s * 4.2, 13.6, 1.25), rd, ir, 8)
        for yy in (-13.0, -9.0):
            _spoked(g, 1.3, .4, (s * 4.2, yy, 1.35), rd, ir, 8)
        g.rbox((1.6, 3.4, 1.7), (s * 4.9, 12.2, 2.7), bk, .25)
        g.rbox((1.4, 17, .25), (s * 4.6, 5.0, 4.9), mat((.40, .05, .03)), .06)
        g.tube([(s * 3.7, -3.5, 8.0), (s * 3.75, 14.5, 8.0)], .08, br, seg=8)
    g.cyl(3.4, 17.5, (0, 5.8, 7.0), bk, r=UP, seg=44, edge=.2)
    for yy in (-2.4, 1.6, 5.6, 9.6, 13.2):
        g.torus(3.44, .12, (0, yy, 7.0), br, r=UP, seg=44)
    g.cyl(3.55, 1.6, (0, 15.0, 7.0), ir, r=UP, seg=44)
    g.cyl(2.7, .3, (0, 15.95, 7.0), mat((.12, .12, .13), "metal"), r=UP, seg=36)
    g.torus(1.2, .1, (0, 16.15, 7.0), br, r=UP, seg=26)
    for k in range(10):
        a = k * math.pi / 5
        g.ball(.16, (3.1 * math.cos(a), 15.85, 7.0 + 3.1 * math.sin(a)), br, seg=8)
    g.zloft([(10.0, 1.1, 1.1), (12.8, .95, .95), (13.6, 1.0, 1.0), (15.2, 1.9, 1.9), (15.7, 1.7, 1.7)], ir, at=(0, 13.6, 0), e=2, seg=28)
    g.torus(1.85, .16, (0, 13.6, 15.2), br, seg=30)
    g.zloft([(9.8, 1.4, 1.4), (11.0, 1.35, 1.35), (11.9, .8, .8), (12.1, .1, .1)], br, at=(0, 6.4, 0), e=2, seg=26)
    g.zloft([(9.8, 1.2, 1.2), (11.2, 1.1, 1.1), (11.8, .4, .4)], bk, at=(0, 1.8, 0), e=2, seg=26)
    g.cyl(.9, 1.0, (0, 15.4, 11.3), ir, r=UP, seg=24)   # head lamp
    g.cyl(.78, .1, (0, 15.95, 11.3), mat((1, .85, .5), glow=14), r=UP, seg=24)
    # cab: open at the back
    cw = 9.6
    for s in (-1, 1):
        g.box((.3, 5.0, 3.0), (s * cw / 2, -5.6, 4.4), rd)
        g.box((.3, .7, 5.0), (s * cw / 2, -3.3, 8.2), rd)
        g.box((.3, .7, 5.0), (s * cw / 2, -7.8, 8.2), rd)
        g.rbox((.4, 5.2, .24), (s * cw / 2, -5.6, 5.95), br, .06)
    g.box((cw, .3, 8.0), (0, -3.0, 7.0), rd)
    for s in (-1, 1):
        g.box((1.7, .1, 1.9), (s * 3.1, -2.82, 8.9), mat((1, .62, .25), glow=1.6))
    g.cyl(1.0, .2, (0, -3.25, 5.4), mat((1, .38, .08), glow=8), r=UP, seg=24)
    for q in range(9):
        a = -1.2 + q * .3
        g.box((1.62, 6.6, .22), (6.0 * math.sin(a) * .92, -5.6, 8.2 + 3.4 * math.cos(a)), bk, r=(0, a * .62, 0))
    # tender
    g.rbox((9.2, 8.2, 4.2), (0, -12.6, 5.0), rd, .2)
    g.rbox((9.5, 8.5, .3), (0, -12.6, 7.1), br, .08)
    r = random.Random(4)
    for k in range(90):
        g.ball(r.uniform(.5, .95), (r.uniform(-3.8, 3.8), -12.6 + r.uniform(-3.3, 3.3), 7.0 + r.uniform(0, 1.1)), mat((.02, .02, .025), "leather"), scale=(1, .8, .8), seg=6)
    # cow catcher
    for k in range(9):
        q = (k - 4) / 4
        g.tube([(q * 4.2, 15.8, 2.8), (q * 2.2, 18.8 - abs(q) * 1.6, .55)], .18, rd, seg=6)
    g.tube([(-4.3, 15.9, .8), (-2.2, 17.4, .5), (0, 18.9, .5), (2.2, 17.4, .5), (4.3, 15.9, .8)], .2, br, seg=8)
    g.box((9.6, .5, 1.0), (0, 15.8, 2.9), rd)
    return [put(g, "engine", (x, y, z), 0)]


def rails(x, y, z, p, rng):
    """Railway line along y: "part": bed (gravel and rails) or ties (sleepers every 3 units, for "drift" with span 3), "length"."""
    L, g = p.get("length", 300.0), Geo()
    if p.get("part", "bed") == "bed":
        g.add(
            [(-9, -L / 2, -.6), (9, -L / 2, -.6), (6.8, -L / 2, .1), (-6.8, -L / 2, .1), (-9, L / 2, -.6), (9, L / 2, -.6), (6.8, L / 2, .1), (-6.8, L / 2, .1)],
            [(3, 2, 6, 7), (0, 3, 7, 4), (2, 1, 5, 6), (0, 1, 2, 3)], mat((.30, .25, .21), "cloth"), flat=True)
        for s in (-1, 1):
            g.box((.55, L, .12), (s * 4.0, 0, .32), mat((.25, .17, .12), "metal"))
            g.box((.26, L, .4), (s * 4.0, 0, .5), mat((.60, .58, .56), "metal"))
    else:
        for k in range(int(L / 3)):
            g.box((11.4, 1.15, .3), (0, -L / 2 + k * 3, .18), mat((.22, .13, .07) if k % 1 == 0 else WOOD, "wood"))
        r = random.Random(6)
        for k in range(int(L / 3)):   # stones repeat with the sleepers, so the loop is not seen
            for a, b, q in ((-5.9, 1.3, .22), (5.8, 1.7, .26), (-2.2, 1.6, .2), (2.7, 1.4, .24), (.4, 1.8, .18), (-7.2, .4, .25), (7.0, 2.4, .2)):
                g.ball(q, (a, -L / 2 + k * 3 + b, .15 if abs(a) < 6.5 else -.15), mat((.42, .36, .31), "cloth"), seg=5)
    return [put(g, "rails", (x, y, z))]


def mesa(x, y, z, p, rng):
    """Red table mountain of layered rock: "r", "h", "k" = shape."""
    R, h, k = p.get("r", 24.0), p.get("h", 30.0), int(p.get("k", 0))

    def make():
        g, r, seg = Geo(), random.Random(k + 40), 36
        ph = [r.uniform(0, 6.28) for _ in range(4)]
        prof = [(0, 1.45), (.14, 1.18), (.26, 1.02), (.27, .96), (.5, .93), (.52, .99), (.70, .95), (.72, .88), (.93, .85), (.95, .90), (1.0, .87)]
        cols = [(.50, .20, .09), (.55, .23, .10), (.62, .29, .13), (.46, .17, .08), (.58, .25, .11), (.66, .34, .17), (.50, .20, .09), (.60, .27, .12), (.48, .18, .08), (.64, .32, .16)]
        rows = []
        for t, q in prof:
            row = []
            for j in range(seg):
                a = 2 * math.pi * j / seg
                w = 1 + .16 * math.sin(2 * a + ph[0]) + .07 * math.sin(5 * a + ph[1]) + .045 * math.sin(11 * a + ph[2] + t * 3)
                row.append((R * q * w * math.cos(a), R * .8 * q * w * math.sin(a), h * t))
            rows.append(row)
        for i in range(len(rows) - 1):
            g.add(rows[i] + rows[i + 1], [(j, (j + 1) % seg, seg + (j + 1) % seg, seg + j) for j in range(seg)], mat(cols[i], "cloth"), flat=True)
        g.add(rows[-1], [tuple(range(seg))], mat((.66, .34, .17), "cloth"))
        return g
    return [put(shared(("mesa", k, R, h), make), "mesa", (x, y, z))]


def cactus(x, y, z, p, rng):
    def make():
        g, m = Geo(), mat((.10, .32, .12), "cloth")
        g.zloft([(0, .55, .55), (.6, .7, .7), (6.0, .66, .66), (6.8, .35, .35), (7.0, .05, .05)], m, e=2, seg=14)
        for s, zz, hh in ((-1, 2.6, 2.6), (1, 3.5, 2.0)):
            g.tube([(0, 0, zz), (s * 1.3, 0, zz + .1), (s * 1.75, 0, zz + .7), (s * 1.75, 0, zz + hh)], [.38, .42, .44, .3], m, seg=12)
            g.ball(.3, (s * 1.75, 0, zz + hh), m, seg=10)
        for k in range(8):
            a = k * math.pi / 4
            g.box((.05, .05, 5.6), (.69 * math.cos(a), .69 * math.sin(a), 3.4), mat((.22, .46, .2)))
        g.ball(.24, (.1, -.2, 7.0), mat((.9, .3, .45)), seg=8)
        return g
    return [put(shared("cactus", make), "cactus", (x, y, z), 0, p.get("scale", 1.0))]


def coupling_pin(x, y, z, p, rng):
    """Iron bolt with a ring and a red grip; pull it up with "keys"."""
    g, ir = Geo(), mat((.22, .22, .24), "metal")
    g.cyl(.2, 2.2, (0, 0, .4), ir, seg=14)
    g.cyl(.36, .18, (0, 0, 1.5), ir, seg=16)
    g.torus(.42, .1, (0, 0, 2.0), mat((.75, .05, .03)), r=UP, seg=22)
    return [put(g, "cpin", (x, y, z), 0, p.get("scale", 1.0))]


def _chain_geo(g, a, b, sag=0.6, s=1.0, col=(.13, .12, .12)):
    a, b = np.array(a, float), np.array(b, float)
    ln = np.linalg.norm(b - a)
    n = max(3, int(ln / (.62 * s)))
    m = mat(col, "metal")
    d = (b - a) / ln
    rz, el = math.atan2(d[1], d[0]), math.asin(max(-1, min(1, d[2])))
    for k in range(n):
        t = (k + .5) / n
        q = a + (b - a) * t - np.array([0, 0, sag * 4 * t * (1 - t)])
        pts = [(.42 * s * math.cos(u) , .22 * s * math.sin(u), 0) for u in [i * math.pi / 6 for i in range(12)]]
        R = P_rot(0 if k % 2 else 1.5708, -(el - math.atan2(sag * 4 * (1 - 2 * t), ln)), rz)
        g.tube([tuple(R @ np.array(v) + q) for v in pts], .085 * s, m, closed=True, seg=6)


def P_rot(rx, ry, rz):
    import geo
    return geo.rot(rx, ry, rz)


def train_chain(x, y, z, p, rng):
    """Heavy chain from "at" to "to" with "sag" and link size "s"."""
    q = list(p.get("to", [x, y + 4, z]))
    g = Geo()
    px = (list(p.get("at", [0, 0, 0])) + [0, 0, 0])[:3]
    _chain_geo(g, (0, 0, 0), (q[0] - px[0], q[1] - px[1], q[2] - px[2]), p.get("sag", .5), p.get("s", 1.0))
    return [put(g, "tchain", (x, y, z))]


def _padlock(g, at=(0, 0, 0), s=1.0, open_=False):
    x, y, z = at
    g.rbox((1.0 * s, .42 * s, .9 * s), (x, y, z), mat((.80, .52, .14), "metal"), .1 * s)
    g.torus(.32 * s, .09 * s, (x, y, z + .45 * s + (.18 * s if open_ else 0)), mat(STEEL, "metal"), r=UP, arc=(0, 180), sc=(1, 1.3), seg=22)
    g.cyl(.14 * s, .06 * s, (x, y - .22 * s, z + .02 * s), mat(BLACK), r=UP, seg=14)
    g.box((.08 * s, .06 * s, .26 * s), (x, y - .22 * s, z - .12 * s), mat(BLACK))


def padlock(x, y, z, p, rng):
    g = Geo()
    _padlock(g, (0, 0, 0), 1.0, p.get("open", False))
    return [put(g, "padlock", (x, y, z), 0, p.get("scale", 1.0))]


def _small_key(g, at=(0, 0, 0), s=1.0):
    x, y, z = at
    m = mat((.90, .62, .16), "metal")
    g.torus(.26 * s, .07 * s, (x, y, z + .5 * s), m, r=UP, seg=20)
    g.cyl(.065 * s, .9 * s, (x, y, z - .15 * s), m, seg=10)
    for k in range(2):
        g.box((.26 * s, .08 * s, .1 * s), (x + .14 * s, y, z - .52 * s + k * .2 * s), m)
    g.tube([(x, y, z + .75 * s), (x + .3 * s, y, z + 1.1 * s), (x + .15 * s, y, z + 1.6 * s), (x + .5 * s, y, z + 2.0 * s)], 1, mat((.75, .04, .04), "cloth"), flat=(.09 * s, .02 * s), ref=(1, 0, 0), seg=6)


def small_key(x, y, z, p, rng):
    g = Geo()
    _small_key(g)
    return [put(g, "skey", (x, y, z), 0, p.get("scale", 1.0))]


def _sandwich(g, at, k=0, r=0.0):
    x, y, z = at
    for q, (c, h, s) in enumerate((((.80, .58, .30), .13, 1), ((.20, .50, .12), .05, 1.12), ((.80, .14, .10), .06, .98), ((.92, .70, .15), .05, 1.05), ((.80, .58, .30), .13, 1))):
        zz = z + (.065, .155, .21, .265, .355)[q]
        t = [(-.42 * s, -.3 * s), (.42 * s, -.3 * s), (0, .42 * s)]
        c_, s_ = math.cos(r), math.sin(r)
        v = [(x + a * c_ - b * s_, y + a * s_ + b * c_, zz + e * h / 2) for e in (-1, 1) for a, b in t]
        g.add(v, [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], mat(c, "cloth"), flat=True)


def sandwiches(x, y, z, p, rng):
    """Plate with a pile of sandwiches, checked cloth and a lunch basket; z = table top."""
    g = Geo()
    for i in range(6):
        for j in range(4):
            g.box((.5, .5, .02), (-1.25 + i * .5, -.75 + j * .5, .012), mat((.75, .10, .08) if (i + j) % 2 else (.88, .86, .80), "cloth"))
    g.cyl(.85, .08, (-.35, -.1, .07), mat((.85, .84, .80)), seg=28)
    for k, (a, b, c) in enumerate(((-.7, -.15, .11), (-.05, -.2, .11), (-.4, .25, .11), (-.38, -.05, .52))):
        _sandwich(g, (a, b, c), k, k * .9)
    if p.get("basket", True):
        g.zloft([(0, .55, .4), (.75, .7, .5)], mat((.55, .36, .16), "knit"), at=(1.0, .35, .02), e=3, seg=24)
        g.torus(.6, .06, (1.0, .35, .75), mat((.42, .26, .11), "wood"), r=UP, arc=(0, 180), seg=20)
        _sandwich(g, (.9, .3, .65), 0, .4)
    return [put(g, "sandw", (x, y, z), 0, p.get("scale", 1.0))]


def coal_heap(x, y, z, p, rng):
    r, g, s = random.Random(3), Geo(), p.get("scale", 1.0)
    for k in range(70):
        a, q = r.uniform(0, 6.28), r.random() ** .6 * 2.2
        g.rbox((r.uniform(.4, .8),) * 3, (q * math.cos(a), q * .7 * math.sin(a), max(.2, 1.5 * (1 - q / 2.4)) + r.uniform(-.1, .1)), mat((.025, .025, .03), "leather"), .12, r=(r.uniform(0, 3), r.uniform(0, 3), 0), seg=1)
    return [put(g, "coal", (x, y, z), 0, s)]


def chain_heap(x, y, z, p, rng):
    """Coiled heavy chain with an open brass padlock on top."""
    g = Geo()
    for j in range(3):
        R = 1.25 - j * .2
        pts = [(R * math.cos(a), R * math.sin(a), .16 + j * .3) for a in [k * 2 * math.pi / 12 for k in range(13)]]
        for a, b in zip(pts, pts[1:]):
            _chain_geo(g, a, b, 0.0, .8)
    _padlock(g, (.2, -.9, 1.15), .8, True)
    return [put(g, "chainheap", (x, y, z), 0, p.get("scale", 1.0))]


def _car_shell(g, w, h, y0, y1, wall, wz=(3.0, 6.6), step=6.0, win=3.8):
    """Side walls of a railway car with open windows, floor boards, curved ceiling with ribs."""
    wm, tr = mat(wall, "wood"), mat((.62, .42, .18), "wood")
    L = y1 - y0
    for s in (-1, 1):
        g.box((.3, L, wz[0]), (s * w / 2, (y0 + y1) / 2, wz[0] / 2), wm)
        g.box((.3, L, h - wz[1]), (s * w / 2, (y0 + y1) / 2, (h + wz[1]) / 2), wm)
        n = int(L / step)
        for k in range(n + 1):
            yy = y0 + k * L / n
            g.box((.3, L / n - win, wz[1] - wz[0]), (s * w / 2, yy, sum(wz) / 2), wm)
            g.rbox((.5, .3, h), (s * (w / 2 - .12), yy, h / 2), tr, .06)
            if k < n:
                for e in (-1, 1):
                    g.box((.4, .16, wz[1] - wz[0]), (s * (w / 2 - .08), yy + L / n / 2 + e * win / 2, sum(wz) / 2), tr)
                g.box((.44, win, .14), (s * (w / 2 - .08), yy + L / n / 2, sum(wz) / 2 + .5), tr)
        g.box((.6, L, .2), (s * (w / 2 - .2), (y0 + y1) / 2, wz[0]), tr)
        g.box((.42, L, .3), (s * (w / 2 - .1), (y0 + y1) / 2, .3), mat(DWOOD, "wood"))
    for k in range(int(w / .9) + 1):
        g.box((.86, L, .3), (-w / 2 + .45 + k * .9, (y0 + y1) / 2, -.15), mat(tuple(c * (.85 + .09 * (k % 3)) for c in (.40, .25, .13)), "wood"))
    for k in range(9):
        a = -1.2 + k * .3
        g.box((w * .19, L, .2), (w * .5 * math.sin(a) / math.sin(1.2), (y0 + y1) / 2, h - .3 + 1.9 * (math.cos(a) - math.cos(1.2))), mat((.70, .62, .46), "wood"), r=(0, a * .46, 0))


def school_car(x, y, z, p, rng):
    """The classroom inside a railway wagon: 14 wide, from y -16 to 26, door with a blackboard at the far end."""
    g = Geo()
    _car_shell(g, 14, 9.6, -16, 26, (.20, .40, .34))
    g.box((14, .3, 11.6), (0, 26, 5.6), mat((.20, .40, .34), "wood"))
    P.door(g, 0, 25.8, 0, (.45, .20, .08), frame=(.62, .42, .18), w=3.2, h=6.6, lit=True, lamp=False)
    for s in (-1, 1):
        g.rbox((3.6, .2, 2.8), (s * 4.4, 25.7, 5.2), mat((.05, .13, .09)), .05)
        g.rbox((3.9, .14, 3.1), (s * 4.4, 25.78, 5.2), mat((.55, .35, .15), "wood"), .05)
        for k in range(3):
            g.box((2.4 - k * .5, .04, .06), (s * 4.4 - .2, 25.58, 6.0 - k * .6), mat((.85, .85, .8), glow=.4))
    return [put(g, "schoolcar", (x, y, z))]


def engine_cab(x, y, z, p, rng):
    """Driver's cab from inside, looking at the boiler wall (y 6): fire door, gauges, pipes, valves, an empty seat on the right,
    the notched brake quadrant with a snapped-off stump on the left. 14 wide, open windows left and right."""
    g = Geo()
    ir, br, rd = mat((.10, .11, .12), "metal"), mat((.80, .52, .14), "metal"), mat((.42, .06, .04))
    for k in range(12):   # riveted floor plates
        g.rbox((1.14, 20, .3), (-6.4 + k * 1.16, -4, -.15), mat((.17, .17, .18) if k % 2 else (.14, .14, .15), "leather"), .03, seg=1)
    g.box((14, .4, 13), (0, 6.2, 6.5), mat((.11, .15, .14), "leather"))
    for s in (-1, 1):
        g.box((.3, 20, 3.4), (s * 7, -4, 1.7), rd)
        g.box((.3, 20, 3.0), (s * 7, -4, 10.2), rd)
        for yy in (5.5, .6, -7):
            g.box((.3, 1.2, 6), (s * 7, yy, 6), rd)
        g.rbox((.6, 20, .3), (s * 6.9, -4, 3.45), br, .08)
    for q in range(9):
        a = -1.2 + q * .3
        g.box((2.4, 20, .24), (7.4 * math.sin(a), -4, 10.6 + 3.0 * (math.cos(a) - math.cos(1.2))), mat((.13, .13, .14), "leather"), r=(0, a * .5, 0))
    for k in range(14):
        for zz in (.6, 12.0):
            g.ball(.13, (-6.5 + k, 5.95, zz), br, seg=8)
    g.cyl(4.2, .7, (0, 5.8, 6.4), mat((.08, .12, .11), "leather"), r=UP, seg=48)   # boiler end
    g.torus(4.2, .2, (0, 5.45, 6.4), br, r=UP, seg=48)
    for k in range(18):
        a = k * math.pi / 9
        g.ball(.15, (3.8 * math.cos(a), 5.4, 6.4 + 3.8 * math.sin(a)), br, seg=8)
    # fire door, glowing
    g.cyl(1.75, .3, (0, 5.35, 3.9), ir, r=UP, seg=36)
    g.cyl(1.4, .34, (0, 5.3, 3.9), mat((1, .34, .05), glow=6), r=UP, seg=32)
    for k in range(4):
        g.box((2.7, .12, .12), (0, 5.08, 3.05 + k * .56), ir)
    for s in (-1, 1):
        g.rbox((.3, .3, 3.0), (s * 1.9, 5.2, 3.9), ir, .06)
    # gauges and pipes
    for gx, gz, q in ((-1.6, 8.0, .75), (0, 8.6, .95), (1.6, 8.0, .75), (-3.0, 6.9, .5), (3.0, 6.9, .5)):
        g.cyl(q, .3, (gx, 5.3, gz), br, r=UP, seg=28)
        g.cyl(q * .84, .32, (gx, 5.27, gz), mat((.92, .88, .74), glow=.25), r=UP, seg=28)
        for k in range(9):
            a = -2.2 + k * .55
            g.box((.05, .04, q * .2), (gx + q * .65 * math.sin(a), 5.08, gz + q * .65 * math.cos(a)), mat(BLACK), r=(0, a, 0))
        a = 1.7
        g.box((.07, .04, q * .66), (gx + q * .28 * math.sin(a), 5.05, gz + q * .28 * math.cos(a)), mat((.7, .03, .03)), r=(0, a, 0))
    for s in (-1, 1):
        g.tube([(s * 1.0, 5.2, 8.9), (s * 2.4, 5.2, 10.3), (s * 5.2, 5.2, 10.3), (s * 5.6, 5.2, 9.0), (s * 5.6, 5.2, .4)], .16, mat((.62, .30, .14), "metal"), seg=8)
        g.tube([(s * 3.0, 5.2, 6.4), (s * 3.2, 5.0, 4.4), (s * 4.7, 5.0, 4.0), (s * 4.8, 5.1, .4)], .12, br, seg=8)
        g.torus(.55, .1, (s * 4.6, 4.6, 6.0), rd, r=UP, seg=22)
        for k in range(3):
            g.box((1.0, .1, .1), (s * 4.6, 4.6, 6.0), rd, r=(0, k * 1.047, 0))
        g.cyl(.1, .8, (s * 4.6, 5.0, 6.0), br, r=UP, seg=8)
    # driver's seat, empty, dust on it
    g.cyl(.2, 1.8, (4.6, 1.8, .9), ir, seg=12)
    g.rbox((2.0, 1.9, .4), (4.6, 1.8, 1.95), mat((.30, .10, .05), "leather"), .16)
    g.rbox((2.0, .4, 2.4), (4.6, 2.75, 3.3), mat((.30, .10, .05), "leather"), .16)
    W_ = mat((.55, .55, .52), "cloth")
    g.tube([(5.55, 2.6, 4.4), (5.2, 2.3, 4.0), (4.6, 2.5, 4.3), (3.9, 2.4, 4.45)], .02, W_, seg=4)   # cobweb over the seat
    g.tube([(5.55, 2.6, 4.4), (4.9, 1.9, 2.3)], .02, W_, seg=4)
    g.tube([(3.65, 2.6, 4.4), (4.4, 1.8, 2.25)], .02, W_, seg=4)
    g.tube([(5.2, 2.3, 4.0), (4.75, 2.1, 3.1), (4.1, 2.2, 3.7)], .02, W_, seg=4)
    # brake quadrant with the stump
    bx, by = -4.3, 1.2
    g.rbox((1.6, 1.8, .4), (bx, by, .2), ir, .08)
    g.rbox((1.0, 1.2, 2.2), (bx, by, 1.4), mat((.45, .06, .04)), .1)
    g.torus(1.5, .16, (bx, by, 2.2), br, r=UP, arc=(25, 155), seg=40)
    for k in range(11):
        a = math.radians(35 + k * 11)
        g.box((.12, .4, .3), (bx + 1.5 * math.cos(a), by, 2.2 + 1.5 * math.sin(a)), br, r=(0, 1.57 - a, 0))
    g.zloft([(2.2, .17, .17), (3.5, .15, .15)], mat(STEEL, "metal"), at=(bx, by - .3, 0), e=2, seg=14)
    for k in range(6):   # jagged break
        a = k * 1.05
        g.cyl(.05, .3 + .12 * (k % 3), (bx + .09 * math.cos(a), by - .3 + .09 * math.sin(a), 3.6), mat((.78, .79, .8), "metal"), r2=.005, seg=5)
    o = [put(g, "cab", (x, y, z)), P.text("BRAKE", (x + bx, y + by - .63, z + 1.5), .42, (.95, .88, .7), .4)]
    o.append(_light((x, y + 3.6, z + 3.9), p.get("power", 420), (1, .42, .12), .8))
    return o


def loose_lever(x, y, z, p, rng):
    """The snapped-off brake lever with its red handle lying on the floor."""
    g = Geo()
    g.cyl(.15, 3.4, (0, 0, .16), mat(STEEL, "metal"), r=(0, 1.5708, 0), seg=14)
    g.cyl(.26, 1.1, (1.9, 0, .26), mat((.75, .05, .03)), r=(0, 1.5708, 0), seg=16)
    for k in range(5):
        g.cyl(.05, .4, (-1.8, .08 * math.cos(k * 1.3), .16 + .08 * math.sin(k * 1.3)), mat((.78, .79, .8), "metal"), r=(0, -1.5708, 0), r2=.005, seg=5)
    return [put(g, "lever", (x, y, z), 0)]


def route_map(x, y, z, p, rng):
    """The conductor's map, 6.6 x 9: the line through the desert, forty little houses, 34 with a green check mark, the last
    flat stretch in yellow, then the broken bridge with a red cross."""
    from PIL import Image, ImageDraw
    w, h = p.get("w", 6.6), p.get("h", 9.0)
    k_ = 130
    W_, H_ = int(w * k_), int(h * k_)
    im = Image.new("RGB", (W_, H_), (222, 204, 160))
    d = ImageDraw.Draw(im)
    r = random.Random(9)
    for k in range(700):
        a, b, q, c = r.uniform(0, W_), r.uniform(0, H_), r.uniform(1, 7), r.randint(-10, 8)
        d.ellipse((a - q, b - q, a + q, b + q), fill=(222 + c, 204 + c, 160 + c))
    n = 1000
    path = [(W_ * (.5 + .34 * math.sin(t / n * 5 * math.pi + .4)), H_ * (.95 - .80 * t / n)) for t in range(n + 1)]
    d.line(path, fill=(70, 46, 30), width=15, joint="curve")
    for t in range(0, n, 11):
        (a, b), (c, e) = path[t], path[t + 1]
        ln = math.hypot(c - a, e - b) or 1
        nx, ny = -(e - b) / ln * 17, (c - a) / ln * 17
        d.line((a - nx, b - ny, a + nx, b + ny), fill=(70, 46, 30), width=5)
    d.line(path[850:925], fill=(240, 178, 20), width=30, joint="curve")
    for k in range(40):
        t = int(20 + k * 20.5)
        a, b = path[t]
        s = 1 if k % 2 else -1
        a, b, q = a + s * 0, b + s * 44, 21
        col = [(196, 70, 50), (70, 110, 160), (220, 160, 60), (110, 140, 80)][k % 4]
        d.rectangle((a - q, b - q * .4, a + q, b + q), fill=col, outline=(50, 30, 20), width=3)
        d.polygon([(a - q - 5, b - q * .4), (a + q + 5, b - q * .4), (a, b - q * 1.5)], fill=(90, 40, 30), outline=(50, 30, 20))
        if k < 34:
            d.line([(a - 10, b + 2), (a + 2, b + 18), (a + 34, b - 30)], fill=(30, 150, 50), width=11, joint="curve")
    a, b = path[960]
    for s in (-1, 1):
        d.line((a - 62, b - s * 62, a + 62, b + s * 62), fill=(205, 22, 22), width=24)
    d.text((W_ * .5, H_ * .06), "BRIDGE OUT", font=_font(74), fill=(205, 22, 22), anchor="mm")
    a, b = path[888]
    d.text((W_ * .225 if a > W_ / 2 else W_ * .775, b - 14), "LAST FLAT", font=_font(36), fill=(170, 110, 0), anchor="mm")
    d.rectangle((10, 10, W_ - 11, H_ - 11), outline=(120, 90, 50), width=10)
    o = _picture("routemap", im, w, h, (x, y - .09, z), glow=p.get("glow", .22))
    g = Geo()
    g.rbox((w + .7, .16, h + .7), (0, 0, 0), mat((.30, .17, .07), "wood"), .06)
    for s in (-1, 1):
        for q in (-1, 1):
            g.ball(.13, (s * (w / 2 - .15), -.16, q * (h / 2 - .15)), mat((.75, .05, .04)), seg=8)
    return [put(g, "mapboard", (x, y, z)), o]


def canyon(x, y, z, p, rng):
    """Two red plateaus (top z = 0) with a deep gorge between y0 and y1 ("gap": [y0, y1]), river far below, 380 wide."""
    a, b = p.get("gap", [-60, 30])
    D, g, r = p.get("h", 70.0), Geo(), random.Random(12)
    cols = [(.52, .21, .10), (.60, .28, .13), (.46, .17, .08), (.64, .33, .17), (.50, .19, .09), (.40, .14, .07)]
    for e, s in ((b, 1), (a, -1)):       # cliff wall at y = e, plateau behind it in direction s
        n = 60
        rows = []
        prof = [(0, 0), (-3, .6), (-9, 1.0), (-10, 3.5), (-24, 4.2), (-26, 8), (-44, 9), (-46, 14), (-D, 20)]
        for zz, out in prof:
            rows.append([(-190 + 380 * i / n, e - s * (out + 3.2 * math.sin(i * .9 + zz * .05) * (1 if zz else .0) + 2.0 * math.sin(i * 2.3)), zz + (r.uniform(-.8, .8) if zz else 0)) for i in range(n + 1)])
        for i in range(len(rows) - 1):
            q = [(j, j + 1, n + 2 + j, n + 1 + j) for j in range(n)]
            g.add(rows[i] + rows[i + 1], q if s < 0 else [f[::-1] for f in q], mat(cols[i % 6], "cloth"), flat=True)
        far = e + s * 170
        g.add(rows[0] + [(-190, far, 0), (190, far, 0)], [tuple(range(n + 1)) + (n + 2, n + 1)] if s > 0 else [(tuple(range(n + 1)) + (n + 2, n + 1))[::-1]], mat((.58, .29, .14), "cloth"))
    g.box((380, abs(b - a) + 40, 1), (0, (a + b) / 2, -D), mat((.34, .13, .07), "cloth"))
    g.box((380, 12, .4), (0, (a + b) / 2, -D + .8), mat((.05, .20, .30), "leather"))
    return [put(g, "canyon", (x, y, z))]


def trestle(x, y, z, p, rng):
    """Wooden railway bridge along y from "y0" to "y1" (rail bed top = z), its end towards y1 broken off: splintered beams, bent rails."""
    y0, y1, D = p.get("y0", 30.0), p.get("y1", -8.0), p.get("h", 60.0)
    g, wd, dk, r = Geo(), mat((.34, .20, .10), "wood"), mat((.24, .13, .06), "wood"), random.Random(5)
    s = 1 if y1 > y0 else -1
    L = abs(y1 - y0)
    for k in range(int(L / 9) + 1):   # legs
        yy = y0 + s * (k * 9 + 2)
        if (yy - y1) * s > -2:
            break
        for q in (-1, 1):
            g.tube([(q * 4.5, yy, -1), (q * 9, yy, -D)], .7, wd, seg=6)
            g.tube([(q * 1.8, yy, -1), (q * 3.4, yy, -D)], .55, dk, seg=6)
        for j in range(5):
            z0, z1 = -2 - j * D / 5, -2 - (j + 1) * D / 5
            w0, w1 = 4.5 + 4.5 * (-z0 / D), 4.5 + 4.5 * (-z1 / D)
            g.box((2 * w0 + 1.5, .7, .8), (0, yy, z0), dk)
            for q in (-1, 1):
                g.tube([(q * w0, yy - .4, z0), (-q * w1, yy - .4, z1)], .32, dk, seg=5)
        if k:
            for q in (-1, 1):
                g.tube([(q * 4.6, yy, -8), (q * 4.6, yy - s * 9, -2)], .3, dk, seg=5)
    for q in (-5.4, -3.8, 3.8, 5.4):
        g.box((.9, L - abs(q) * .6, 1.2), (q, (y0 + y1) / 2 - s * abs(q) * .3, -.9), wd)
    n = int(L / 1.9)
    for k in range(n):
        yy = y0 + s * k * 1.9
        late = k > n - 4
        g.box((12.6 if not late else r.uniform(5, 9), .95, .4), (0 if not late else r.uniform(-2, 2), yy, -.1), dk, r=(0, 0, 0 if not late else r.uniform(-.5, .5)))
    for q in (-1, 1):   # rails run out into the air and hang down
        g.tube([(q * 4, y0, .42), (q * 4, y1 - s * 4, .42), (q * 4 + .3, y1 + s * 2, .2), (q * 4 + .5 * q, y1 + s * 6, -1.6), (q * 4 + 1.4 * q, y1 + s * 8.5, -5.0)], .24, mat((.55, .53, .52), "metal"), seg=7)
        for k in range(5):
            g.cyl(.4, r.uniform(2, 5), (q * r.uniform(2, 6), y1 + s * r.uniform(-1, 1.5), r.uniform(-2.5, -.6)), wd, r=(1.57 + r.uniform(-.4, .4), 0, r.uniform(-.3, .3)), r2=.04, seg=6)
    return [put(g, "trestle", (x, y, z))]


def smoke_trail(x, y, z, p, rng):
    """Steam puffs drifting back from a funnel along "dy", growing; "count"."""
    n, g = int(p.get("count", 16)), Geo()
    r = random.Random(21)
    for k in range(n):
        t = k / n
        s = .9 + 3.4 * t
        c = .74 - .12 * t
        for q in range(3):   # every puff is a little heap of balls
            g.ball(s * r.uniform(.6, .85), (r.uniform(-1, 1) * (1 + 3 * t) + r.uniform(-.7, .7) * s, p.get("dy", -60) * t + r.uniform(-.7, .7) * s, 1 + p.get("rise", 24) * t ** .7 + r.uniform(-.5, .5) * s),
                   mat((round(c, 2), round(c, 2), round(c * 1.05, 2)), "cloth"), seg=12)
    return [put(g, "smoke", (x, y, z))]


# ================================================================ ep27: faces are paint
UMB = [(.78, .06, .05), (.92, .58, .05), (.05, .34, .62), (.08, .48, .26), (.55, .14, .50), (.90, .30, .12), (.06, .55, .58), (.88, .28, .46), (.30, .22, .62)]


def _umbrella_geo(g, col, at=(0, 0, 0), s=1.0, pole=True):
    """Open umbrella; at = lower end of the handle, canopy rim 4.6 s above it, radius 2.7 s."""
    x, y, z = at
    seg, n = 8, 5
    c, m2 = mat(col, "cloth"), mat(dark(col, .72), "cloth")
    top, R, H = z + 5.7 * s, 2.7 * s, 1.15 * s
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        v, f = [], []
        for i in range(n + 1):
            t = i / n
            for j in range(4):
                a = a0 + (a1 - a0) * j / 3
                sag = 1 - .10 * t * math.sin(math.pi * j / 3)
                v.append((x + R * math.sin(t * 1.45) / math.sin(1.45) * sag * math.cos(a), y + R * math.sin(t * 1.45) / math.sin(1.45) * sag * math.sin(a), top - H * (1 - math.cos(t * 1.45)) / (1 - math.cos(1.45))))
        for i in range(n):
            for j in range(3):
                q = i * 4 + j
                f.append((q, q + 4, q + 5, q + 1))
        g.add(v, f, c if k % 2 else m2)
        g.tube([v[i * 4] for i in range(n + 1)], .03 * s, mat(STEEL, "metal"), seg=5)
        g.ball(.06 * s, v[n * 4], mat(STEEL, "metal"), seg=6)
    g.cyl(.05 * s, .5 * s, (x, y, top + .2 * s), mat(STEEL, "metal"), seg=8)
    if pole:
        g.cyl(.05 * s, 5.4 * s, (x, y, z + 2.9 * s), mat(STEEL, "metal"), seg=8)
        g.tube([(x, y, z + .5 * s), (x, y, z), (x + .12 * s, y, z - .22 * s), (x + .36 * s, y, z - .24 * s), (x + .46 * s, y, z - .02 * s)], .085 * s, mat(DWOOD, "wood"), seg=8)


def umbrella(x, y, z, p, rng):
    """Open umbrella standing on its handle end at z ("closed": true = rolled up), "color", "scale", "tilt"."""
    g, col = Geo(), tuple(p.get("color", UMB[0]))
    if p.get("closed"):
        g.zloft([(1.0, .10, .10), (1.6, .26, .26), (4.6, .20, .20), (5.0, .07, .07)], mat(col, "cloth"), e=2, seg=12)
        g.cyl(.05, 5.8, (0, 0, 2.9), mat(STEEL, "metal"), seg=8)
        g.tube([(0, 0, .6), (0, 0, .1), (.14, 0, -.1), (.36, 0, -.1), (.46, 0, .1)], .09, mat(DWOOD, "wood"), seg=8)
    else:
        _umbrella_geo(g, col)
    return [put(g, "umbrella", (x, y, z), 0, p.get("scale", 1.0))]


def umbrella_roof(x, y, z, p, rng):
    """A roof of hanging open umbrellas over a street: "w" x "d", rim about height z, on wires, "gap" between them."""
    w, d, gp = p.get("w", 22.0), p.get("d", 60.0), p.get("gap", 5.0)
    r, out = random.Random(17), []
    ms = []
    for k, c in enumerate(UMB):
        def make(c=c):
            g = Geo()
            _umbrella_geo(g, c, (0, 0, -4.6), 1.0)
            return g
        ms.append(shared(("umbh", k), make))
    nx, ny = max(1, int(w / gp)), max(1, int(d / gp))
    wires = Geo()
    for j in range(ny):
        yy = y - d / 2 + (j + .5) * d / ny
        for i in range(nx):
            xx = x - w / 2 + (i + .5 + (.25 if j % 2 else -.25)) * w / nx
            sag = -1.4 * math.cos((xx - x) / w * math.pi)
            o = put(ms[(i * 4 + j * 7 + (i * j) % 3) % 9], "umbh", (xx, yy + r.uniform(-.4, .4), z + sag + r.uniform(-.35, .35)), r.uniform(0, .7), r.uniform(.98, 1.16))
            o.rotation_euler.x, o.rotation_euler.y = r.uniform(-.16, .16), r.uniform(-.16, .16)
            out.append(o)
        wires.tube([(-w / 2 - 3 + (w + 6) * q / 12, yy - y, 1.6 - 1.4 * math.cos((q / 12 - .5) * math.pi)) for q in range(13)], .035, mat(BLACK), seg=5)
    out.append(put(wires, "umbwire", (x, y, z)))
    return out


def _clear(name, col, strength, alpha):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o, mx, tr, em = (nt.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeEmission"))
    em.inputs[0].default_value, em.inputs[1].default_value = tuple(col) + (1,), strength
    mx.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs[0])
    return m


def wisps(x, y, z, p, rng):
    """Thin curls of steam over hot food; "h" height, "count", "w" spread."""
    g, m = Geo(), _clear("wisp", (1, .97, .92), 1.0, .16)
    h, w = p.get("h", 1.3), p.get("w", .35)
    for k in range(int(p.get("count", 3))):
        a, dx = rng.uniform(0, 6), (k - (p.get("count", 3) - 1) / 2) * w
        g.tube([(dx + .13 * math.sin(a + j * .9), .05 * math.cos(a + j), j * h / 9) for j in range(10)], [.015 + .012 * j * (1 if j < 6 else (9.4 - j) / 4) for j in range(10)], m, seg=8)
    o = put(g, "wisps", (x, y, z))
    o.visible_shadow = False
    return [o]


def rain(x, y, z, p, rng):
    """Falling rain in a box "w" x "d", height "h" (z = its floor). Needs "drift": {"axis": "z", "v": -50, "lo": z - h, "span": h}."""
    w, d, h, n = p.get("w", 40.0), p.get("d", 40.0), p.get("h", 26.0), int(p.get("count", 500))
    r = random.Random(p.get("seed", 1))
    v, f = [], []
    for k in range(n):
        a, b, c, ln = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), r.uniform(0, h), r.uniform(1.1, 2.0)
        for q in (0, h):
            i = len(v)
            v += [(a - .014, b, c + q), (a + .014, b, c + q), (a + .03 + .014, b, c + q + ln), (a + .03 - .014, b, c + q + ln)]
            f.append((i, i + 1, i + 2, i + 3))
    me = bpy.data.meshes.new("rain")
    me.from_pydata(v, [], f)
    me.materials.append(_clear("rainmat", (.70, .82, 1.0), p.get("strength", .8), p.get("alpha", .42)))
    o = bpy.data.objects.new("beam", me)       # named like light: rain hides nobody (sets.check_places)
    bpy.context.collection.objects.link(o)
    o.location = (x, y, z)
    W._ghost(o)
    return [o]


def color_stream(x, y, z, p, rng):
    """Washed-off face paint running along the ground: ribbons of skin, black, red and brown, "length" along x, ends in a drain."""
    L, g, r = p.get("length", 9.0), Geo(), random.Random(3)
    for k, c in enumerate(((.84, .52, .35), (.05, .04, .05), (.62, .06, .07), (.30, .13, .05), (.90, .86, .82), (.84, .52, .35))):
        ph = r.uniform(0, 6)
        pts = [(q * L / 24, (k - 2.5) * .15 + .18 * math.sin(q * .55 + ph), .035 + .004 * k) for q in range(25)]
        g.tube(pts, [1.0 * (.4 + .6 * min(1, q / 4)) for q in range(25)], mat(c, "leather"), flat=(.11, .03), ref=(0, 1, 0), seg=8)
    g.rbox((1.8, 1.5, .08), (L + .7, 0, .04), mat((.08, .08, .09), "metal"), .03)
    for k in range(5):
        g.box((.16, 1.2, .1), (L + .1 + k * .3, 0, .05), mat((.01, .01, .01)))
    return [put(g, "cstream", (x, y, z), 0)]


def raincoat_hooks(x, y, z, p, rng):
    """Board with hooks, raincoats and rain hats, "count"; z = height of the board."""
    n, g = int(p.get("count", 3)), Geo()
    w = n * 2.1 + .4
    g.rbox((w, .2, .6), (0, 0, 0), mat((.50, .32, .15), "wood"), .05)
    for k in range(n):
        cx = (k - (n - 1) / 2) * 2.1
        c = [(.90, .62, .04), (.08, .30, .58), (.72, .10, .08), (.10, .42, .24)][k % 4]
        g.tube([(cx, -.1, .1), (cx, -.45, .0), (cx, -.45, .25)], .05, mat(BRASS, "metal"), seg=6)
        g.zloft([(-3.9, .98, .34), (-2.2, .86, .32), (-.75, .74, .30), (-.3, .36, .24), (-.1, .14, .12)], mat(c, "leather"), at=(cx, -.42, 0), e=3, seg=24)
        for s in (-1, 1):
            g.tube([(cx + s * .62, -.42, -.75), (cx + s * .95, -.45, -1.8), (cx + s * 1.0, -.45, -2.7)], [.24, .22, .2], mat(dark(c, .85), "leather"), seg=10)
        g.box((.05, .05, 3.2), (cx, -.77, -2.1), mat(dark(c, .6)))
        for q in range(4):
            g.cyl(.07, .05, (cx + .1, -.79, -1.0 - q * .75), mat(BLACK), r=UP, seg=10)
        g.ball(.5, (cx, -.5, .12), mat(c, "leather"), scale=(1, .5, .6), seg=14)
    return [put(g, "coats", (x, y, z), 0)]


def window_frame(x, y, z, p, rng):
    """Wall with a real window opening: "w" x "h" opening, centre z, wall "ww" x "hh" around it, cross bars, sill, curtains
    ("side": in = seen from the room). Nothing in the opening (put a fog_pane there)."""
    w, h, ww, hh = p.get("w", 6.0), p.get("h", 7.0), p.get("ww", 24.0), p.get("hh", 18.0)
    g, c = Geo(), tuple(p.get("color", (.46, .55, .64)))
    m, tr = mat(c, "cloth" if p.get("side") == "in" else "brick"), mat((.84, .82, .76))
    for s in (-1, 1):
        g.box(((ww - w) / 2, .5, hh), (s * (w + ww) / 4, .3, 0), m)
        g.box((w, .5, (hh - h) / 2), (0, .3, s * (h + hh) / 4), m)
        g.rbox((.5, .8, h + .8), (s * (w / 2 + .1), .2, 0), tr, .08)
        g.rbox((w + 1.2, .86, .5), (0, .2, s * (h / 2 + .1)), tr, .08)
    g.rbox((w + 1.8, 1.5, .3), (0, -.2, -h / 2 - .3), tr, .08)
    if p.get("bars", True):
        g.box((.2, .3, h), (0, .3, 0), tr)
        g.box((w, .24, .2), (0, .3, h * .12), tr)
    if p.get("side") == "in":
        for s in (-1, 1):
            for k in range(5):
                g.cyl(.32, h + 1.6, (s * (w / 2 + .5 + k * .42), -.35 - .12 * (k % 2), -.2), mat((.62, .30, .16), "cloth"), seg=10)
        g.cyl(.1, w + 7, (0, -.4, h / 2 + .8), mat(BRASS, "metal"), r=(0, 1.5708, 0), seg=10)
    return [put(g, "wframe", (x, y, z), 0)]


def fog_pane(x, y, z, p, rng):
    """Fogged window glass "w" x "h" (centre z) with rain drops; "face": true = eyes and a crooked smile drawn with a finger."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h, k = p.get("w", 6.0), p.get("h", 7.0), 120
    W_, H_ = int(w * k), int(h * k)
    a = Image.new("L", (W_, H_), int(255 * p.get("fog", .50)))
    d = ImageDraw.Draw(a)
    r = random.Random(4)
    for q in range(260):
        cx, cy, s = r.uniform(0, W_), r.uniform(0, H_), r.uniform(2, 8)
        d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=r.choice([40, 90, 190]))
    for q in range(16):
        cx, cy = r.uniform(0, W_), r.uniform(0, H_ * .6)
        d.line([(cx, cy), (cx + r.uniform(-6, 6), cy + r.uniform(60, 300))], fill=60, width=6)
    if p.get("face"):
        fx, fz, s = W_ / 2 + p.get("dx", 0) * k, H_ / 2 - p.get("dz", 0) * k, p.get("size", 1.0) * k
        def stroke(pts, wd=.17):
            pts = [(fx + u * s, fz - v * s) for u, v in pts]
            d.line(pts, fill=6, width=int(wd * s), joint="curve")
            for q in (pts[0], pts[-1]):
                e = wd * s / 2
                d.ellipse((q[0] - e, q[1] - e, q[0] + e, q[1] + e), fill=6)
        for sx in (-1, 1):
            stroke([(sx * .55 + .22 * math.cos(t), .40 + .30 * math.sin(t)) for t in [i * math.pi / 10 for i in range(21)]], .13)
        stroke([(-.62, -.38), (-.36, -.62), (0, -.70), (.38, -.58), (.72, -.22)])
        for u, v, ln in ((-.6, .05, .9), (.62, .02, .6), (.05, -.8, .8), (.70, -.3, .5)):   # drops run down from the strokes
            d.line([(fx + u * s, fz - v * s), (fx + (u + .02) * s, fz - (v - ln) * s)], fill=20, width=int(.045 * s))
    a = a.filter(ImageFilter.GaussianBlur(2.0))
    im = Image.merge("RGBA", [Image.new("L", a.size, c) for c in (196, 212, 224)] + [a])
    o = _picture("fog" + ("f" if p.get("face") else ""), im, w, h, (x, y, z), alpha=True, glow=p.get("glow", .12), rough=.3)
    o.name = "bubble"     # see-through (sets.check_places)
    o.visible_shadow = False
    return [o]


def face_wall(x, y, z, p, rng):
    """Miss Dot's wall: "cols" x "rows" round plates, each with a different painted face and a name tag; "milo": "row,col"
    (row 0 = top) is Milo's plate. z = centre, plates 2.1 apart."""
    from PIL import Image, ImageDraw
    import faces
    nc, nr, c = int(p.get("cols", 6)), int(p.get("rows", 4)), 210
    px, pz = 2.3, 2.75
    big = Image.new("RGBA", (int(nc * c), int(nr * c * pz / px)), (0, 0, 0, 0))
    r, names = random.Random(31), list(P.NAMES)
    old, faces.S = faces.S, 2 * c
    ch = c * pz / px
    g = Geo()
    mi = str(p.get("milo", ""))
    for j in range(nr):
        for i in range(nc):
            me_ = f"{j},{i}" == mi
            q = figure.random_person(random.Random(j * 31 + i * 7 + 5))
            look = figure.look_of(q)
            if me_:
                look = {"skin": (.84, .52, .35), "eyes": (.10, .30, .12), "brow": (.15, .06, .022), "bandaid": True}
            im = faces.draw(look, "smile" if me_ else r.choice(["neutral", "smile", "smirk", "neutral"]), "closed").resize((c, c), Image.LANCZOS)
            plate = Image.new("RGBA", (c, c), (0, 0, 0, 0))
            d = ImageDraw.Draw(plate)
            d.ellipse((16, 16, c - 17, c - 17), fill=faces._rgb(look["skin"]) + (255,), outline=(240, 236, 226, 255), width=7)
            f = im.resize((int(c * .80), int(c * .80)))
            plate.alpha_composite(f, (int(c * .10), int(c * .08)))
            d = ImageDraw.Draw(big)
            X, Y = int(i * c), int(j * ch)
            big.alpha_composite(plate, (X, Y))
            d.rounded_rectangle((X + c * .2, Y + c * .97, X + c * .8, Y + c * 1.16), 6, fill=(236, 224, 190, 255), outline=(120, 90, 50, 255), width=3)
            d.text((X + c / 2, Y + c * 1.065), "MILO" if me_ else names[(j * 7 + i * 3) % len(names)], font=_font(30), fill=(60, 30, 30), anchor="mm")
            cx, cz = (i - (nc - 1) / 2) * px, ((nr - 1) / 2 - j) * pz + pz / 2 - px / 2
            g.cyl(px * .44, .16, (cx, .1, cz), mat((.86, .84, .78)), r=UP, seg=30)
            g.cyl(.06, .3, (cx, .0, cz + px * .47), mat(BRASS, "metal"), r=UP, seg=8)
    faces.S = old
    g.rbox((nc * px + .6, .3, nr * pz + .5), (0, .35, 0), mat(tuple(p.get("color", (.24, .13, .10))), "wood"), .08)
    return [put(g, "facewall", (x, y, z)), _picture("facewall", big, nc * px, nr * pz, (x, y - .03, z), alpha=True, glow=.10)]


PAINTS = [(.75, .08, .06), (.9, .55, .06), (.1, .4, .7), (.15, .5, .2), (.6, .2, .55), (.9, .8, .7), (.2, .12, .08), (.84, .52, .35)]


def paint_jars(x, y, z, p, rng):
    """Jars of paint, brushes in a glass, a palette and rags; "w" long, z = the surface they stand on."""
    w, g, r = p.get("w", 3.4), Geo(), random.Random(int(p.get("k", 0)))
    n = int(w / .62)
    for k in range(n):
        c, cx = r.choice(PAINTS), -w / 2 + .3 + k * .62
        h = r.uniform(.5, .8)
        if k == n // 2:
            g.cyl(.24, .7, (cx, 0, .35), mat((.70, .80, .86), "glass"), seg=14)
            for q in range(6):
                a = q * 1.05
                tip = (cx + .3 * math.cos(a), .3 * math.sin(a), 1.55 + .1 * (q % 3))
                g.tube([(cx + .06 * math.cos(a), .06 * math.sin(a), .1), tip], .035, mat((.60, .36, .14), "wood"), seg=6)
                g.ball(.09, tip, mat(PAINTS[q]), scale=(1, 1, 1.9), seg=8)
            continue
        g.cyl(.25, h, (cx, r.uniform(-.12, .12), h / 2), mat(c), seg=16)
        g.cyl(.27, .08, (cx, 0, h + .02), mat((.72, .70, .64), "metal"), seg=16)
    g.zloft([(0, .62, .42), (.06, .62, .42)], mat((.62, .42, .20), "wood"), at=(w / 2 - .5, -.75, 0), e=2, seg=24)
    for k in range(6):
        a = k * .9
        g.ball(.12, (w / 2 - .5 + .38 * math.cos(a), -.75 + .24 * math.sin(a), .09), mat(PAINTS[k]), scale=(1, 1, .5), seg=8)
    return [put(g, "jars", (x, y, z), 0)]


def high_chair(x, y, z, p, rng):
    """Barber-style chair for customers: seat height 1.9."""
    g, ch, le = Geo(), mat(STEEL, "metal"), mat((.45, .05, .05), "leather")
    g.cyl(1.1, .16, (0, 0, .08), ch, seg=28)
    g.cyl(.22, 1.5, (0, 0, .85), ch, seg=16)
    g.rbox((2.3, 2.1, .45), (0, 0, 1.68), le, .18)
    g.rbox((2.2, .45, 2.5), (0, 1.0, 3.1), le, .18)
    for s in (-1, 1):
        g.tube([(s * 1.15, .9, 2.0), (s * 1.3, .8, 2.75), (s * 1.3, -.7, 2.75), (s * 1.15, -.8, 2.0)], .1, ch, seg=8)
        g.rbox((.35, 1.5, .18), (s * 1.3, 0, 2.86), le, .08)
    g.rbox((1.6, .5, .12), (0, -1.5, .6), ch, .04)
    return [put(g, "hchair", (x, y, z), 0)]


def paint_counter(x, y, z, p, rng):
    """Old shop counter "w" wide, 3 high, covered in paint drips."""
    w, g, r = p.get("w", 7.0), Geo(), random.Random(6)
    g.rbox((w, 1.9, 2.8), (0, 0, 1.4), mat((.34, .19, .09), "wood"), .08)
    g.rbox((w + .5, 2.4, .24), (0, 0, 2.92), mat((.50, .31, .15), "wood"), .08)
    for k in range(int(w / 1.7)):
        g.rbox((1.4, .1, 1.9), (-w / 2 + .95 + k * 1.7, -.97, 1.4), mat((.42, .24, .11), "wood"), .05)
    for k in range(int(w * 2.2)):
        cx, ln = r.uniform(-w / 2, w / 2), r.uniform(.3, 1.5)
        c = r.choice(PAINTS)
        g.tube([(cx, -1.21, 3.0), (cx, -1.23, 2.8), (cx, -1.23, 2.75)], .07, mat(c, "leather"), seg=6)
        g.tube([(cx, -1.05, 2.78), (cx, -1.05, 2.78 - ln)], [.07, .05], mat(c, "leather"), seg=6)
        g.ball(.08, (cx, -1.05, 2.78 - ln), mat(c, "leather"), seg=7)
    return [put(g, "pcounter", (x, y, z), 0)]


def mirror_pane(x, y, z, p, rng):
    """Dark shop window that mirrors what stands in front of it: "w" x "h", centre z, wooden frame."""
    w, h = p.get("w", 9.0), p.get("h", 7.4)
    m = bpy.data.materials.get("mirrorpane") or bpy.data.materials.new("mirrorpane")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (.78, .84, .92, 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 1.0, .015
    me = bpy.data.meshes.new("mirror")
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    o = bpy.data.objects.new("mirror", me)
    bpy.context.collection.objects.link(o)
    o.location = (x, y, z)
    g, t = Geo(), mat(tuple(p.get("trim", (.10, .24, .22))), "wood")
    for s in (-1, 1):
        g.rbox((.5, .5, h + .9), (s * (w / 2 + .2), 0, 0), t, .08)
        g.rbox((w + .9, .56, .5), (0, 0, s * (h / 2 + .2)), t, .08)
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:     # lamps must not show up as white discs in the mirror
        if o.type == "LIGHT" and (o.matrix_world.translation - Vector((x, y, z))).length < 90:
            o.visible_glossy = False
    return [o, put(g, "mframe", (x, y, z))]


def open_house(x, y, z, p, rng):
    """Lone house front with its door wide open: warm hallway behind the doorway (3.6 x 6.6 at x, floor z 1), three steps, porch
    roof with a lamp, lit windows, flower boxes. Front wall at y, 20 wide; stand on the top step at y - 1.6, z 1.0."""
    g, sd, tr, wd = Geo(), mat((.44, .54, .50), "siding"), mat(WHITE), mat(WOOD, "wood")
    w, h, b = 20.0, 9.4, 1.0
    g.rbox((w + .5, 14.4, b), (0, 7, b / 2 - .02), mat((.33, .33, .34), "brick"), .06)
    for s in (-1, 1):
        g.box((w / 2 - 1.8, .5, h), (s * (w / 4 + .9), .25, b + h / 2), sd)
        for k in range(int(h / .55)):
            zz = b + .3 + k * .55
            for x0, x1 in (((1.8, 4.3), (7.7, w / 2)) if 2.2 < zz - b < 6.6 else ((1.8, w / 2),)):   # leave the windows free
                g.box((x1 - x0, .1, .62), (s * (x0 + x1) / 2, -.03, zz), mat((.44, .54, .50)), r=(-.13, 0, 0))
        g.box((.5, 14, h), (s * (w / 2 - .25), 7, b + h / 2), sd)
        g.box((.55, .3, h), (s * (w / 2 - .2), -.1, b + h / 2), tr)
        g.rbox((.45, .8, 6.9), (s * 1.98, .1, b + 3.45), tr, .06)
        P.window(g, s * 6.0, -.02, b + 4.4, 3.2, 3.8, lit=True, shutters=(.42, .06, .05), box=(.75, .10, .12))
    g.box((3.6, .5, h - 6.6), (0, .25, b + 6.6 + (h - 6.6) / 2), sd)
    g.rbox((4.7, .84, .5), (0, .1, b + 6.85), tr, .06)
    # hallway: floor, walls, stairs, picture, rug, coat hooks
    pw = mat((.78, .55, .30), "cloth")
    g.box((7, 8, .1), (0, 4.4, b + .03), wd)
    for s in (-1, 1):
        g.box((.2, 8, 9), (s * 3.5, 4.4, b + 4.5), pw)
    g.box((7.2, .2, 9), (0, 8.4, b + 4.5), pw)
    g.box((7.2, 8, .2), (0, 4.4, b + 8.6), pw)
    for k in range(7):
        g.rbox((2.4, .9, .24), (1.9, 3.6 + k * .7, b + .55 + k * .62), wd, .04)
        g.box((2.3, .1, .6), (1.9, 3.25 + k * .7, b + .28 + k * .62), tr)
        g.cyl(.06, 2.2, (.72, 3.6 + k * .7, b + 1.6 + k * .62), tr, seg=6)
    g.rbox((1.5, .12, 1.9), (-1.4, 8.26, b + 4.8), mat((.40, .22, .08), "wood"), .05)
    g.box((1.2, .14, 1.6), (-1.4, 8.22, b + 4.8), mat((.30, .48, .56)))
    g.ball(.34, (-1.4, 8.12, b + 5.0), mat((.84, .52, .35)), scale=(1, .2, 1), seg=14)
    g.ball(.38, (-1.4, 8.16, b + 5.12), mat((.19, .075, .03)), scale=(1, .2, 1), seg=14)
    g.rbox((.8, .08, .6), (-1.4, 8.12, b + 4.35), mat((.95, .27, .03)), .04)
    g.rbox((2.4, 5.0, .05), (-.8, 3.6, b + .1), mat((.45, .08, .07), "knit"), .02)
    # door leaf swung inside, hinge on the left
    g.rbox((.2, 3.2, 6.4), (-1.72, 2.1, b + 3.25), mat((.62, .07, .05), "wood"), .05)
    g.ball(.17, (-1.52, 3.4, b + 3.1), mat(BRASS, "metal"), seg=12)
    # steps, porch roof on two posts
    for k in range(3):
        g.rbox((7.4 - 0 * k, 1.1 + .0 * k, .34 * (k + 1)), (0, -5.3 + k * 1.0, .17 * (k + 1)), mat((.50, .49, .47), "brick"), .05)
    g.rbox((7.4, 3.0, b), (0, -1.7, b / 2 - .005), mat((.50, .49, .47), "brick"), .06)
    g.rbox((3.0, 1.5, .08), (0, -1.0, b + .04), mat((.24, .14, .07), "knit"), .03)
    for s in (-1, 1):
        g.zloft([(0, .36, .36), (.4, .26, .26), (7.6, .22, .22), (8.0, .4, .4)], tr, at=(s * 3.4, -2.9, b), e=3, seg=16)
        g.cyl(.4, .7, (s * 3.0, -1.0, b + .35), mat((.45, .16, .08)), r2=.5, seg=14)
        for j in range(9):
            g.ball(.24, (s * 3.0 + .36 * math.cos(j * 1.3), -1.0 + .36 * math.sin(j * 1.3), b + .95 + .14 * (j % 3)), mat([(.8, .1, .15), (.9, .6, .1), (.08, .28, .06)][j % 3]), seg=7)
    P.roof_side(g, -4.4, 4.4, (-3.9, b + 7.9), (.2, b + 9.3), (.16, .07, .05), False)
    g.rbox((8.6, 3.6, .25), (0, -1.7, b + 8.0), tr, .05)
    P.roof_side(g, -w / 2 - .9, w / 2 + .9, (-1.2, b + h - .6), (7, b + h + 6), (.16, .07, .05), False)
    g.box((w + 1.8, .16, .5), (0, -1.25, b + h - .7), tr)
    # porch lamp
    g.cyl(.04, .7, (0, -2.0, b + 7.6), mat(IRON, "metal"), seg=6)
    g.ball(.34, (0, -2.0, b + 7.0), mat((1, .78, .42), glow=9), seg=16)
    g.cyl(.42, .16, (0, -2.0, b + 7.3), mat(IRON, "metal"), r2=.2, seg=16)
    return [put(g, "openhouse", (x, y, z)), _light((x, y - 2.0, z + b + 6.3), p.get("power", 700), (1, .72, .40)), _light((x - .6, y + 3.4, z + b + 7.0), p.get("power", 700) * 1.3, (1, .70, .38))]


def boots(x, y, z, p, rng):
    """Pair of rubber boots, "color"."""
    g, c = Geo(), tuple(p.get("color", (.92, .66, .04)))
    for s in (-1, 1):
        g.zloft([(.05, .34, .36), (.5, .32, .34), (1.5, .36, .38), (1.6, .40, .42)], mat(c, "leather"), at=(s * .48, 0, 0), e=3, seg=20)
        g.rbox((.66, 1.25, .55), (s * .48, -.35, .3), mat(c, "leather"), .24)
        g.rbox((.72, 1.32, .14), (s * .48, -.34, .07), mat(dark(c, .45)), .05)
        g.cyl(.30, .04, (s * .48, 0, 1.6), mat((.05, .04, .03)), seg=16)
    return [put(g, "boots", (x, y, z), 0, p.get("scale", 1.0))]


PIECES = {
    "wisps": wisps, "open_house": open_house,
    "brass_plate": brass_plate, "rim_key": rim_key, "kitchen_unit": kitchen_unit, "stove": stove, "pendant_lamp": pendant_lamp, "soup_bowl": soup_bowl,
    "milk_jug": milk_jug, "milk_glass": milk_glass, "milk_spill": milk_spill, "mark_frame": mark_frame,
    "bread_shop": _shop("bread", (.80, .62, .40), (.36, .18, .08), (.85, .82, .74), (.70, .12, .08), "BAKERY"),
    "paint_shop": _shop("paint", (.22, .34, .42), (.55, .20, .10), (.85, .82, .74), (.10, .38, .50), "MISS DOT'S FACES"),
    "awning_shop": _shop("dark", (.20, .24, .28), (.10, .24, .22), (.70, .68, .62), (.12, .34, .30), ""),
    "gear": gear, "gear_stairs": gear_stairs, "clock_glass": clock_glass, "drawer_wall": drawer_wall, "open_drawer": open_drawer, "mannequin": mannequin,
    "photo_back": photo_back, "suitcase": suitcase,
    "steam_engine": steam_engine, "house_wagon": house_wagon, "rails": rails, "mesa": mesa, "cactus": cactus, "coupling_pin": coupling_pin, "train_chain": train_chain,
    "padlock": padlock, "small_key": small_key, "sandwiches": sandwiches, "coal_heap": coal_heap, "chain_heap": chain_heap, "school_car": school_car,
    "engine_cab": engine_cab, "route_map": route_map, "loose_lever": loose_lever, "canyon": canyon, "trestle": trestle, "smoke_trail": smoke_trail,
    "umbrella": umbrella, "umbrella_roof": umbrella_roof, "rain": rain, "color_stream": color_stream, "raincoat_hooks": raincoat_hooks, "window_frame": window_frame,
    "fog_pane": fog_pane, "face_wall": face_wall, "paint_jars": paint_jars, "high_chair": high_chair, "paint_counter": paint_counter, "mirror_pane": mirror_pane, "boots": boots,
}


# ---------------------------------------------------------------- things in the hand (figure field "holds")
def _h_spoon(g):
    m = mat((.80, .81, .83), "metal")
    g.tube([(.0, -.05, -.5), (0, -.08, .3), (0, -.1, .75)], .05, m, seg=8)
    g.ball(.2, (0, -.12, 1.0), m, scale=(.8, .4, 1.25), seg=14)
    g.ball(.15, (0, -.17, 1.0), mat((.72, .16, .03), "leather"), scale=(.8, .4, 1.2), seg=12)


def _h_loaf(g):
    c = (.66, .38, .13)
    g.rbox((1.9, .8, .75), (-.75, -.35, .1), mat(c, "cloth"), .33)
    for k in range(4):
        g.box((.09, .5, .04), (-1.35 + k * .4, -.35, .47), mat(light(c, .45)), r=(0, 0, .5))


def _h_stop_sign(g):
    g.cyl(.08, 4.6, (0, -.1, 1.4), mat((.62, .42, .2), "wood"), seg=10)
    pts = [(1.05 * math.cos(math.pi / 8 + k * math.pi / 4), 1.05 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    g.poly([(a * 1.12, b * 1.12) for a, b in pts], .10, mat((.88, .88, .85)), at=(0, -.12, 4.4))
    g.poly(pts, .18, mat((.72, .03, .03)), at=(0, -.16, 4.4))
    g.rbox((1.3, .06, .26), (0, -.2, 4.4), mat((.92, .92, .9)), .03)


def _h_tape_key(g):
    figure.back_key(g, (0, -.55, .15), 1.0, shaft=False)
    tp = mat((.80, .74, .55), "cloth")
    for a, dx in ((.5, -.25), (-.5, .25)):
        g.rbox((1.0, .03, .24), (dx, -.10, .1), tp, .01, r=(0, a, 0))
    g.tube([(-.55, -.12, -.1), (-.7, -.2, -.5), (-.6, -.25, -.85)], 1, tp, flat=(.12, .015), ref=(1, 0, 0), seg=6)


def _up(fn):
    """The same thing for a raised hand (action hold_up): it stays upright and faces the front."""
    def f(g):
        n = len(g.v)
        fn(g)
        for q in g.v[n:] + g.n[n:]:
            q[:] = np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)
    return f


def _h_photo_baby(g):
    """Old brown photo in a frame: an empty town, an old man with a baby."""
    g.rbox((2.7, .14, 2.1), (-.7, -.18, .1), mat((.30, .16, .06), "wood"), .05)
    q = lambda c: mat(c, "cloth")
    g.box((2.3, .04, 1.7), (-.7, -.26, .1), q((.66, .54, .36)))
    g.box((2.3, .05, .5), (-.7, -.265, -.5), q((.45, .34, .20)))
    for k in range(6):
        x, h = -1.66 + k * .385, (.62, .8, .55, .72, .86, .6)[k]
        g.box((.32, .05, h), (x, -.27, -.25 + h / 2), q(((.40, .29, .17), (.50, .38, .24))[k % 2]))
        g.poly([(-.19, 0), (.19, 0), (0, .24)], .05, q((.24, .15, .08)), at=(x, -.27, -.25 + h))
        for j in range(2):
            g.box((.08, .02, .1), (x - .07 + j * .14, -.3, -.02 + h * .3), q((.20, .13, .08)))
    g.rbox((.40, .06, .62), (-.7, -.32, -.32), q((.26, .16, .09)), .04)
    g.ball(.20, (-.7, -.34, .14), q((.72, .56, .40)), scale=(1, .3, 1), seg=14)
    g.ball(.17, (-.7, -.36, .02), q((.90, .84, .72)), scale=(1, .3, 1), seg=12)
    g.rbox((.44, .07, .2), (-.66, -.36, -.22), q((.88, .82, .70)), .06)
    g.ball(.1, (-.46, -.39, -.15), q((.74, .58, .42)), scale=(1, .4, 1), seg=12)


def _h_gold_spring(g):
    _gold_spring(g, (-.35, -.25, -.35), .95)


def _h_baby(g):
    """A small child wrapped in a blanket."""
    b = mat((.62, .70, .80), "knit")
    g.zloft([(-1.0, .34, .3), (-.4, .48, .42), (.5, .5, .42), (.95, .38, .34)], b, at=(-.9, -.45, 0), r=(0, .95, 0), e=2.4, seg=26)
    g.ball(.42, (-.02, -.5, .62), mat((.86, .57, .42), "skin"), seg=20)
    g.torus(.42, .1, (-.08, -.44, .58), b, r=(1.1, .5, 0), seg=24)
    for s in (-1, 1):
        g.tube([(-.02 + s * .15 - .05, -.90, .66), (-.02 + s * .15, -.92, .63), (-.02 + s * .15 + .05, -.90, .66)], .018, mat(BLACK), seg=5)
    g.ball(.1, (.0, -.52, 1.05), mat((.19, .075, .03), "hair"), scale=(1.4, 1, .7), seg=8)


def _h_milk_jug(g):
    _milk_jug(g, (-.35, -.2, -.5), 1.1)


def _h_chain(g):
    pts = [(-1.5, -.3, -.3), (-.8, -.35, -.1), (0, -.35, 0), (.3, -.3, -.8), (.35, -.3, -1.8)]
    for a, b in zip(pts, pts[1:]):
        _chain_geo(g, a, b, .1, .75)


def _h_lock_chain(g):
    pts = [(.05, -.3, .1), (.3, -.3, -.6), (.32, -.3, -1.5)]
    for a, b in zip(pts, pts[1:]):
        _chain_geo(g, a, b, 0, .7)
    _padlock(g, (-.15, -.42, .1), 1.0)


def _h_stopwatch(g):
    m = mat((.85, .60, .18), "metal")
    g.cyl(.42, .16, (-.1, -.28, .2), m, r=UP, seg=26)
    g.cyl(.35, .18, (-.1, -.29, .2), mat((.94, .92, .84), glow=.3), r=UP, seg=26)
    g.cyl(.08, .2, (-.1, -.28, .7), m, seg=10)
    g.box((.04, .03, .28), (-.1, -.4, .32), mat(BLACK))
    g.box((.2, .03, .04), (-.02, -.4, .2), mat((.7, .03, .03)))


def _h_pin(g):
    m = mat((.22, .22, .24), "metal")
    g.cyl(.17, 1.9, (0, -.1, -1.0), m, seg=12)
    g.torus(.4, .1, (0, -.1, .1), mat((.75, .05, .03)), r=UP, seg=20)


def _h_basket(g):
    g.zloft([(-1.5, .6, .45), (-.75, .78, .55)], mat((.55, .36, .16), "knit"), at=(0, -.1, 0), e=3, seg=24)
    g.torus(.68, .06, (0, -.1, -.75), mat((.42, .26, .11), "wood"), r=UP, arc=(0, 180), sc=(1, 1.1), seg=20)
    for k in range(3):
        _sandwich(g, (-.4 + k * .4, -.1, -.95), k, k * .8)


def _umb(col):
    def f(g):
        _umbrella_geo(g, col, (0, -.08, -.35), 1.0)
    return f


def _h_paint_brush(g):
    g.cyl(.05, 1.5, (0, -.1, .4), mat((.60, .36, .14), "wood"), seg=8)
    g.cyl(.075, .25, (0, -.1, 1.2), mat(STEEL, "metal"), seg=10)
    g.zloft([(1.3, .09, .09), (1.55, .12, .12), (1.85, .01, .01)], mat((.75, .08, .06), "leather"), at=(0, -.1, 0), e=2, seg=10)


def _h_briefcase(g):
    g.rbox((2.2, .5, 1.5), (0, -.1, -1.0), mat((.22, .10, .04), "leather"), .1)
    g.torus(.3, .06, (0, -.1, -.22), mat((.12, .05, .02), "leather"), r=UP, arc=(0, 180), seg=16)


def _h_towel(g):
    w, s = mat((.88, .86, .80), "knit"), mat((.10, .34, .60), "knit")
    g.rbox((2.4, .5, 1.0), (-.8, -.3, .15), w, .2)
    g.rbox((2.42, .52, .16), (-.8, -.3, .32), s, .06)
    g.rbox((2.42, .52, .16), (-.8, -.3, -.02), s, .06)


P.HELD.update({"spoon": _h_spoon, "loaf": _h_loaf, "stop_sign": _h_stop_sign, "tape_key": _h_tape_key, "stop_sign_up": _up(_h_stop_sign), "tape_key_up": _up(_h_tape_key), "photo_baby": _h_photo_baby, "gold_spring": _h_gold_spring, "baby": _h_baby,
               "milk_jug": _h_milk_jug, "chain": _h_chain, "lock_chain": _h_lock_chain, "stopwatch": _h_stopwatch, "pin": _h_pin, "basket": _h_basket,
               "umbrella": _umb(UMB[0]), "umbrella_black": _umb((.03, .03, .04)), "umbrella_blue": _umb(UMB[2]), "umbrella_yellow": _umb(UMB[1]),
               "umbrella_green": _umb(UMB[3]), "umbrella_pink": _umb(UMB[7]), "paint_brush": _h_paint_brush, "briefcase": _h_briefcase, "towel": _h_towel})
