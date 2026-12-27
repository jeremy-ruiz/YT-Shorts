"""Detailed scenery in one common scale (figures are ~5.4 tall, so a door is 6.4 high and a car 10 long).

Every function builds one object standing at (x, y) on height z, front towards -Y, and returns it.
"""
import math
import random

import bpy
import numpy as np

from geo import Geo, mat

WHITE, OFF, BLACK = (.82, .82, .80), (.72, .70, .64), (.02, .02, .025)
STEEL, BRASS, WOOD, DWOOD = (.55, .57, .6), (.8, .5, .12), (.38, .20, .09), (.16, .075, .035)
SIDINGS = [(.80, .78, .70), (.82, .60, .26), (.24, .42, .60), (.70, .34, .30), (.36, .52, .36), (.62, .52, .40), (.40, .30, .50)]
BRICKS = [(.42, .12, .065), (.50, .20, .11), (.34, .13, .10)]
ROOFS = [(.055, .065, .085), (.24, .055, .04), (.12, .075, .05), (.07, .11, .17)]
DOORS = [(.45, .03, .04), (.03, .12, .30), (.04, .22, .13), (.55, .30, .04), (.25, .05, .22)]
SNOW = (.86, .90, .97)
_shared = {}


def dark(c, k=.6):
    return tuple(v * k for v in c[:3])


def light(c, k=.35):
    return tuple(v + (1 - v) * k for v in c[:3])


def put(g, name, at, rot=0.0, scale=1.0):
    """Place a Geo, or a mesh made earlier (shared), in the scene."""
    me = g if isinstance(g, bpy.types.Mesh) else g.mesh(name)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (0, 0, rot)
    o.scale = (scale,) * 3 if np.isscalar(scale) else scale
    return o


def shared(key, make):
    if key not in _shared:
        _shared[key] = make().mesh(str(key)[:40])
    return _shared[key]


# ---------------------------------------------------------------- houses
def window(g, x, y, z, w, h, frame=WHITE, lit=False, shutters=None, box=None, curtain=(.75, .70, .62), snow=False, cols=2, rows=3):
    """Sash window in a wall at depth y: casing, recessed glass, mullions, curtains, sill; z = centre."""
    f = mat(frame, "plastic")
    for sx in (-1, 1):
        g.box((.28, .22, h + .5), (x + sx * (w / 2 + .1), y - .1, z), f)
    g.box((w + .9, .3, .34), (x, y - .13, z + h / 2 + .2), f)
    g.box((w + 1.0, .36, .1), (x, y - .16, z + h / 2 + .4), f)
    g.rbox((w + 1.0, .56, .2), (x, y - .24, z - h / 2 - .14), f, .04)
    glass = mat((1.0, .62, .25), glow=2.6) if lit else mat((.10, .16, .24), "leather")
    g.box((w, .06, h), (x, y - .02, z), glass)
    cu = mat((1.0, .50, .2), glow=1.2) if lit else mat(curtain, "cloth")
    for sx in (-1, 1):  # gathered curtains behind the glass bars
        for k in range(4):
            g.box((w * .085, .05, h * (.98 - .02 * k)), (x + sx * (w / 2 - w * (.05 + .085 * k)), y - .06 - .02 * (k % 2), z + .01 * h * k), cu)
    for k in range(1, cols):
        g.box((.09, .1, h), (x - w / 2 + w * k / cols, y - .1, z), f)
    for k in range(1, rows):
        g.box((w, .1, .16 if k == rows // 2 + (rows % 2) else .08), (x, y - .1, z - h / 2 + h * k / rows), f)
    if shutters:
        s = mat(shutters)
        for sx in (-1, 1):
            c = x + sx * (w / 2 + .62)
            g.rbox((.8, .14, h + .2), (c, y - .1, z), s, .03)
            for k in range(int(h / .3)):
                g.box((.58, .06, .12), (c, y - .19, z - h / 2 + .2 + k * .3), mat(dark(shutters, .75)), r=(.5, 0, 0))
    if box:   # flower box
        g.rbox((w + .3, .6, .5), (x, y - .55, z - h / 2 - .45), mat(DWOOD, "wood"), .05)
        rng = random.Random(x * 7 + z)
        for k in range(int(w * 5)):
            px = x - w / 2 + rng.random() * w
            g.ball(.17, (px, y - .55 - rng.uniform(-.2, .2), z - h / 2 - .12 + rng.uniform(0, .12)), mat((.08, .28, .06), "cloth"), seg=6)
            g.ball(.11, (px + .05, y - .62 - rng.uniform(0, .2), z - h / 2 + .06 + rng.uniform(0, .16)), mat(box), seg=6)
    if snow:
        g.rbox((w + .95, .5, .16), (x, y - .28, z - h / 2 + .02), mat(SNOW, "cloth"), .07)


def door(g, x, y, z, col, frame=WHITE, w=2.9, h=6.4, lit=False, wreath=False, lamp=True):
    """Panelled front door with casing, transom, knob, letter slot, mat and a wall lamp; z = threshold."""
    f, d = mat(frame), mat(col)
    for sx in (-1, 1):
        g.box((.34, .3, h + .2), (x + sx * (w / 2 + .15), y - .14, z + h / 2), f)
    g.box((w + 1.0, .36, .4), (x, y - .16, z + h + .25), f)
    g.box((w + 1.2, .48, .12), (x, y - .2, z + h + .5), f)
    g.box((w, .12, h), (x, y - .06, z + h / 2), d)
    g.box((w - .5, .06, .7), (x, y - .14, z + h - .6), mat((1, .62, .25), glow=2.5) if lit else mat((.10, .16, .24), "leather"))
    for sx in (-1, 1):
        g.box((.07, .1, .7), (x + sx * .4, y - .16, z + h - .6), d)
        for zz, hh in ((1.3, 1.7), (3.75, 2.3)):
            g.rbox((w * .36, .1, hh), (x + sx * w * .22, y - .13, z + zz), mat(dark(col, .8)), .045)
            g.rbox((w * .27, .12, hh - .3), (x + sx * w * .22, y - .15, z + zz), d, .05)
    g.ball(.14, (x + w * .4, y - .3, z + 2.75), mat(BRASS, "metal"))
    g.cyl(.17, .05, (x + w * .4, y - .15, z + 2.75), mat(BRASS, "metal"), r=(1.57, 0, 0))
    g.rbox((.8, .06, .2), (x, y - .2, z + 2.42), mat(BRASS, "metal"), .02)
    g.rbox((w - .1, 1.2, .08), (x, y - .95, z + .05), mat((.30, .19, .09), "knit"), .03)
    if lamp:
        lx = x + (w / 2 + .85)
        g.box((.24, .14, .5), (lx, y - .08, z + 4.9), mat(BLACK))
        g.tube([(lx, y - .1, z + 5.0), (lx, y - .4, z + 5.25), (lx, y - .5, z + 5.05)], .04, mat(BLACK))
        g.cyl(.13, .5, (lx, y - .5, z + 4.65), mat((1, .7, .35), glow=9 if lit else .8), r2=.19)
        g.cyl(.28, .14, (lx, y - .5, z + 4.98), mat(BLACK), r2=.08)
    if wreath:
        rng = random.Random(3)
        for k in range(26):
            a = k * 2 * math.pi / 26
            g.ball(.17, (x + .62 * math.cos(a), y - .3, z + 4.75 + .62 * math.sin(a)), mat((.03, .16, .06), "cloth"), seg=6)
            if k % 4 == 0:
                g.ball(.09, (x + .62 * math.cos(a), y - .46, z + 4.75 + .62 * math.sin(a)), mat((.7, .03, .03)), seg=7)
        for sx in (-1, 1):
            g.rbox((.4, .12, .24), (x + sx * .2, y - .46, z + 4.15), mat((.7, .03, .04), "cloth"), .05, r=(0, sx * .4, 0))


def roof_side(g, x0, x1, eave, ridge, roof, snow):
    """One roof slope made of overlapping shingle courses, eave=(y, z) to ridge=(y, z)."""
    (y0, z0), (y1, z1) = eave, ridge
    run, rise = y1 - y0, z1 - z0
    ln = math.hypot(run, rise)
    ang = math.atan2(rise, abs(run)) * (1 if run > 0 else -1)
    n = max(5, int(ln / .85))
    m = mat(roof, "shingle")
    for k in range(n):
        t = (k + .5) / n
        g.box((x1 - x0, ln / n + .22, .16), ((x0 + x1) / 2, y0 + run * t, z0 + rise * t), m, r=(ang * (1 - .045 / max(.2, abs(ang))) - .06 * (1 if run > 0 else -1), 0, 0))
    g.box((x1 - x0 - .1, ln, .14), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .3), mat(WHITE), r=(ang, 0, 0))
    if snow:
        g.rbox((x1 - x0 + .1, ln * .96, .42), ((x0 + x1) / 2, (y0 + y1) / 2 + run * .02, (z0 + z1) / 2 + .26), mat(SNOW, "cloth"), .19, r=(ang, 0, 0))


def house(x, y, rng, name="house", detail=True, lit=False, snow=False, lights=None, wall=None, roof=None, width=None, z=0.0):
    """Family house, front wall at y. Returns (object, width)."""
    g = Geo()
    w = width or rng.uniform(17, 21)
    d, floors = 14.0, rng.choice((1, 2, 2))
    fh, base = 8.2, 1.0
    h = fh * floors
    brick = rng.random() < .35 and wall is None
    wc = tuple(wall[:3]) if wall else rng.choice(BRICKS if brick else SIDINGS)
    rc = tuple(roof[:3]) if roof and not snow else rng.choice(ROOFS)
    trim, body = mat(WHITE), mat(wc, "brick" if brick else "siding")
    top = base + h
    # y runs from 0 (front) to d (back)
    g.rbox((w + .4, d + .4, base + .2), (0, d / 2, base / 2 - .1), mat((.33, .33, .34), "brick"), .06)
    g.box((w, d, h), (0, d / 2, base + h / 2), body)
    if not brick:   # overlapping clapboards on the front and the sides
        n = int(h / .55)
        bm = mat(wc)
        for k in range(n):
            zz = base + (k + .5) * h / n
            g.box((w + .02, .1, h / n + .05), (0, -.02, zz), bm, r=(-.13, 0, 0))
            if detail:
                for sx in (-1, 1):
                    g.box((.1, d, h / n + .05), (sx * (w / 2 + .02), d / 2, zz), bm, r=(0, sx * -.13, 0))
        for sx in (-1, 1):
            g.box((.55, .3, h), (sx * (w / 2 - .18), -.08, base + h / 2), trim)
    # roof: ridge along x, gables left and right
    rise, over = rng.uniform(5.4, 6.8), 1.3
    slope = rise / (d / 2)
    ez = top - over * slope
    roof_side(g, -w / 2 - .9, w / 2 + .9, (-over, ez), (d / 2, top + rise), rc, snow)
    roof_side(g, -w / 2 - .9, w / 2 + .9, (d + over, ez), (d / 2, top + rise), rc, snow)
    g.cyl(.24, w + 1.9, (0, d / 2, top + rise + .06), mat(SNOW if snow else dark(rc, .7), "cloth" if snow else "plastic"), r=(0, 1.5708, 0))
    for sx in (-1, 1):
        g.add([(sx * w / 2, 0, top), (sx * w / 2, d, top), (sx * w / 2, d / 2, top + rise)], [(0, 1, 2) if sx > 0 else (0, 2, 1)], body, flat=True)
        ln = math.hypot(d / 2 + over, rise + over * slope)
        for s in (-1, 1):   # white barge boards
            g.box((.16, ln, .6), (sx * (w / 2 + .95), d / 2 - s * (d / 2 + over) / 2, (ez + top + rise) / 2 - .1), trim, r=(s * math.atan(slope), 0, 0))
    g.tube([(-w / 2 - .9, -over - .16, ez - .08), (w / 2 + .9, -over - .16, ez - .08)], .2, trim, seg=8)   # gutter
    for sx in (-1, 1):
        g.tube([(sx * (w / 2 + .5), -over - .1, ez - .2), (sx * (w / 2 + .3), -.3, ez - 1.4), (sx * (w / 2 + .1), -.3, base + .4), (sx * (w / 2 + .1), -.8, base)], .13, trim, seg=7)
    if snow:   # icicles on the gutter
        for k in range(int(w * 1.1)):
            ix, q = -w / 2 + rng.random() * w, rng.uniform(.3, 1.0)
            g.cyl(.02, q, (ix, -over - .16, ez - .24 - q / 2), mat((.7, .85, 1), "leather"), r2=.08, seg=6, edge=.004)
    if rng.random() < .75:
        cx, ch = rng.choice((-1, 1)) * w * .3, rise + 2.2
        cb = mat(rng.choice(BRICKS), "brick")
        g.box((1.8, 1.8, ch), (cx, d * .62, top + ch / 2), cb)
        g.rbox((2.2, 2.2, .35), (cx, d * .62, top + ch), mat((.3, .3, .3)), .05)
        for sx in (-.4, .4):
            g.cyl(.3, .8, (cx + sx, d * .62, top + ch + .5), mat((.45, .16, .08)))
        if snow:
            g.rbox((2.1, 2.1, .3), (cx, d * .62, top + ch + .3), mat(SNOW, "cloth"), .13)
    sh = rng.choice((None, rng.choice(DOORS), rng.choice(DOORS)))
    side = rng.choice((-1, 1))
    dx = side * w * .24
    dc = rng.choice(DOORS)
    wx = -side * w * .2
    fl = rng.choice(((.75, .06, .10), (.85, .55, .05), (.55, .15, .6))) if detail and not snow and rng.random() < .6 else None
    on = lambda: lit and rng.random() < .7
    porch = rng.random() < .65
    door(g, dx, -.14, base, dc, lit=lit, wreath=snow)
    window(g, wx, -.16, base + 4.2, 4.6, 3.8, lit=on(), shutters=sh, box=fl, snow=snow, cols=3)
    if floors == 2:
        for k in (-1, 0, 1) if w > 18.5 else (-1, 1):
            window(g, k * w * .31, -.16, base + fh + 4.3, 2.4, 3.6, lit=on(), shutters=sh if w > 18.5 or k else None, snow=snow)
    else:   # dormer
        q = d * .2
        zz = top + q * slope
        g.box((3.6, 3.4, 3.2), (wx, q + 1.2, zz + 1.0), mat(wc))
        window(g, wx, q - .52, zz + 1.2, 1.7, 1.8, lit=on(), snow=snow)
        for s in (-1, 1):
            g.box((2.9, 4.4, .2), (wx + s * 1.15, q + 1.0, zz + 3.3), mat(SNOW if snow else rc, "cloth" if snow else "shingle"), r=(0, s * .65, 0))
        g.poly([(wx - 1.8, zz + 2.5), (wx + 1.8, zz + 2.5), (wx, zz + 3.95)], .2, mat(wc), at=(0, q - .5, 0))
    # steps, porch
    dep = 4.6 if porch else 0
    for k in range(3):
        g.rbox((4.4, 1.0, base * (3 - k) / 3 + .02), (dx, -dep - .55 - k * .85, base * (3 - k) / 6), mat((.42, .41, .40)), .05)
    if porch:
        pw = w * .5
        px = side * (w / 2 - pw / 2)
        g.rbox((pw + .3, dep + .1, .3), (px, -dep / 2, base - .15), mat((.36, .25, .16), "wood"), .05)
        for k in range(int(dep / .5)):
            g.box((pw + .2, .03, .02), (px, -.4 - k * .5, base + .005), mat((.15, .1, .06)))
        g.box((pw, .2, base - .3), (px, -dep + .2, (base - .3) / 2), mat(dark(wc, .5)))
        ph = 7.7
        g.box((pw + .6, .45, .6), (px, -dep + .4, base + ph - .2), trim)
        g.box((pw + .3, dep, .16), (px, -dep / 2, base + ph + .05), trim)
        roof_side(g, px - pw / 2 - .5, px + pw / 2 + .5, (-dep - .5, base + ph + .1), (0, base + ph + 1.5), rc, snow)
        for k in range(4 if pw > 9 else 3):
            c = px - pw / 2 + .4 + k * (pw - .8) / (3 if pw > 9 else 2)
            g.rbox((.75, .75, .5), (c, -dep + .4, base + .25), trim, .05)
            g.rbox((.75, .75, .35), (c, -dep + .4, base + ph - .65), trim, .05)
            g.cyl(.25, ph - 1.2, (c, -dep + .4, base + ph / 2 - .15), trim, r2=.21, seg=14)
        if detail:   # railing with balusters, open in front of the steps
            for a, b in ((px - pw / 2 + .4, dx - 2.1), (dx + 2.1, px + pw / 2 - .4)):
                if b - a > .8:
                    for zz in (.45, 2.3):
                        g.rbox((b - a, .18, .16), ((a + b) / 2, -dep + .4, base + zz), trim, .04)
                    for k in range(int((b - a) / .42) + 1):
                        g.box((.1, .1, 1.8), (a + k * .42, -dep + .4, base + 1.35), trim)
    if lights:   # string of coloured bulbs along the gutter
        P = [(-w / 2 - .8 + k * (w + 1.6) / 30, -over - .42, ez - .28 - .16 * (k % 3 == 1)) for k in range(31)]
        g.tube(P, .03, mat((.02, .06, .03)), seg=5)
        for k, p in enumerate(P):
            g.ball(.15, (p[0], p[1], p[2] - .16), mat(lights[k % len(lights)][:3], glow=9), scale=(1, 1, 1.35), seg=7)
    if detail:
        hedge = mat((.045, .19, .05), "cloth")
        for k in range(26):   # hedge under the window
            hx = wx - 3.2 + k * .25
            g.ball(rng.uniform(.5, .68), (hx, -1.3 + rng.uniform(-.25, .25), .55 + rng.uniform(0, .5)), hedge, seg=7)
            if snow:
                g.ball(.5, (hx, -1.3, 1.22), mat(SNOW, "cloth"), scale=(1.2, 1.1, .5), seg=7)
        mx = w / 2 - .8   # letterbox
        g.box((.25, .25, 2.7), (mx, -8.2, 1.35), mat(DWOOD, "wood"))
        g.rbox((.8, 1.5, .5), (mx, -8.3, 2.85), mat(dc), .06)
        g.rings([((mx, yy, 3.08), np.array([1., 0, 0]), np.array([0, 0, 1.]), .4, .36) for yy in (-9.05, -7.55)], mat(dc), seg=14)
        g.box((.05, .1, .6), (mx + .45, -8.0, 3.3), mat((.7, .03, .03)))
        g.poly([(-.35 + dx - 2.5, base + 5.2), (.35 + dx - 2.5, base + 5.2), (.35 + dx - 2.5, base + 5.8), (-.35 + dx - 2.5, base + 5.8)], .05, mat(BLACK), at=(0, -.2, 0))
    return put(g, name, (x, y, z)), w


# ---------------------------------------------------------------- street
def car_mesh(c, seed):
    g, r = Geo(), random.Random(seed)
    paint, blk, gl, chrome = mat(c, "plastic"), mat(BLACK, "leather"), mat((.05, .08, .12), "glass" if False else "leather"), mat(STEEL, "metal")
    X, Z = np.array([0, 1., 0]), np.array([0, 0, 1.])
    # lower body: loft along the length with bonnet and boot; car points to +x
    body = [(-5.1, 1.95, .35, 1.55), (-5.0, 2.15, .62, 1.6), (-4.4, 2.25, .82, 1.72), (-2.0, 2.3, .9, 1.78), (1.4, 2.3, .9, 1.78),
            (2.2, 2.28, .84, 1.72), (4.2, 2.2, .68, 1.6), (4.95, 2.05, .5, 1.5), (5.1, 1.85, .3, 1.45)]
    g.rings([((x, 0, zc), X, Z, w, hh) for x, w, hh, zc in body], paint, e=4.5, seg=36)
    cab = [(-3.9, 1.7, 2.35, .06), (-3.0, 1.9, 2.95, .72), (-2.0, 1.92, 3.12, .92), (.4, 1.9, 3.12, .92), (1.4, 1.85, 2.85, .62), (2.5, 1.7, 2.35, .06)]
    g.rings([((x, 0, zc), X, Z, w, hh) for x, w, zc, hh in cab], gl, e=5, seg=36)
    g.rings([((x, 0, 4.0 - q), X, Z, w, .1) for x, w, q in ((-2.95, 1.72, .22), (-2.4, 1.85, .03), (.3, 1.83, .03), (1.0, 1.7, .2))], paint, e=4, seg=30)
    for sy in (-1, 1):   # pillars, sills, doors, handles, mirrors
        for xa, xb in ((-3.8, -2.85), (-.75, -.75), (2.4, 1.05)):
            g.tube([(xa, sy * 1.86, 2.5), (xb, sy * 1.76, 3.92)], .11, paint, seg=7)
        g.tube([(-4.6, sy * 2.27, 1.95), (4.0, sy * 2.2, 1.9)], .035, chrome, seg=5)
        for x in (-2.7, -.75, 1.55):
            g.tube([(x, sy * 2.315, 1.0), (x, sy * 2.325, 1.8), (x, sy * 2.24, 2.45)], .02, blk, seg=5)
        for x in (-1.25, .95):
            g.rbox((.55, .1, .12), (x, sy * 2.34, 2.1), chrome, .04)
        g.rbox((.4, .5, .36), (1.75, sy * 2.35, 2.65), paint, .12)
        g.rbox((7.0, .12, .3), (-.3, sy * 2.2, .85), blk, .05)
        for x in (-3.1, 3.1):   # wheels with spoked rims in dark arches
            g.cyl(1.12, .5, (x, sy * 2.05, 1.12), blk, r=(1.5708, 0, 0), seg=28)
            at = (x, sy * 2.14, .98)
            g.cyl(.98, .62, at, mat((.025, .025, .028), "cloth"), r=(1.5708, 0, 0), seg=28, edge=.16)
            g.cyl(.6, .66, at, chrome, r=(1.5708, 0, 0), seg=22)
            for k in range(5):
                a = k * 1.2566
                g.rbox((.5, .1, .16), (x + .32 * math.cos(a), sy * 2.48, .98 + .32 * math.sin(a)), mat((.25, .26, .28), "metal"), .04, r=(0, -a, 0))
    for sy in (-1, 1):
        g.rbox((.3, .85, .42), (4.92, sy * 1.35, 1.72), mat((1, .93, .75), glow=2.5), .12)
        g.rbox((.24, .8, .4), (-5.0, sy * 1.4, 1.75), mat((.7, .02, .02), glow=.8), .09)
    g.rbox((.2, 1.5, .35), (5.03, 0, 1.6), blk, .08)
    for x, s in ((5.05, 1), (-5.05, -1)):
        g.rbox((.4, 4.0, .4), (x, 0, 1.0), chrome, .15)
        g.rbox((.06, 1.1, .32), (x + s * .22, 0, 1.12), mat(WHITE), .02)
    for sy in (-.7, .7):
        g.tube([(2.5, sy * .5, 2.44), (1.75, sy * 1.5, 2.95)], .025, blk, seg=5)
    return g


CARS = [(.55, .03, .035), (.03, .14, .45), (.75, .75, .74), (.03, .035, .04), (.80, .45, .04), (.05, .28, .22)]


def car(x, y, rng, face=0.0, name="car", color=None):
    c = tuple(color[:3]) if color else rng.choice(CARS)
    return put(shared(("car", c), lambda: car_mesh(c, 1)), name, (x, y, 0), math.radians(face) + (math.pi if rng.random() < .5 else 0))


def lamp(x, y, name="lamp", on=False, color=(1.0, .72, .38), h=11.0):
    """Cast-iron street lamp with a lantern."""
    def make():
        g, m = Geo(), mat((.02, .028, .03), "leather")
        g.cyl(.62, .35, (0, 0, .18), m)
        g.zloft([(.3, .45, .45), (.8, .3, .3), (1.3, .34, .34), (1.5, .2, .2), (2.2, .16, .16), (h - 2.4, .12, .12), (h - 2.2, .2, .2), (h - 2.0, .13, .13)], m, e=2, seg=16)
        for sx in (-1, 1):
            g.tube([(0, 0, h - 2.7), (sx * .5, 0, h - 2.5), (sx * .55, 0, h - 2.2)], .05, m, seg=6)
        g.cyl(.3, .16, (0, 0, h - 1.9), m, seg=6)
        g.cyl(.36, 1.15, (0, 0, h - 1.25), mat(color, glow=11 if on else .5), r2=.52, seg=6, edge=.02)
        for k in range(6):
            a = k * math.pi / 3
            g.tube([(.37 * math.cos(a), .37 * math.sin(a), h - 1.85), (.55 * math.cos(a), .55 * math.sin(a), h - .65)], .035, m, seg=5)
        g.cyl(.72, .5, (0, 0, h - .42), m, r2=.12, seg=6, edge=.03)
        g.ball(.13, (0, 0, h - .08), m)
        return g
    return put(shared(("lamp", on, tuple(color), h), make), name, (x, y, 0))


def tree(x, y, rng, s=1.0, name="tree"):
    k = rng.randrange(4)
    def make():
        g, r = Geo(), random.Random(k)
        bark = mat((.14, .075, .04), "wood")
        g.tube([(0, 0, -.2), (.1, 0, 1.2), (-.05, .1, 3.0), (.1, 0, 5.2)], [.62, .42, .36, .26], bark, seg=10)
        for a in range(5):
            t = a * 1.2566
            g.tube([(0, 0, .25), (.55 * math.cos(t), .55 * math.sin(t), -.05)], [.25, .08], bark, seg=6)
        tips = []
        for j in range(7):
            a, q, z = j * .9 + r.random(), r.uniform(1.4, 2.4), r.uniform(5.2, 8.6)
            tip = (q * math.cos(a), q * math.sin(a), z)
            g.tube([(.05, 0, 3.4 + j * .22), (tip[0] * .5, tip[1] * .5, (3.6 + z) / 2 + .4), tip], [.17, .12, .05], bark, seg=6)
            tips.append(tip)
        hue = [(.075, .27, .045), (.10, .33, .05), (.055, .22, .06), (.14, .34, .05)][k]
        for t in tips + [(0, 0, 9.2), (.5, .3, 7.4)]:
            for i in range(15):   # leaf clumps
                d = np.array([r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .8)])
                d /= np.linalg.norm(d)
                p = np.array(t) + d * r.uniform(.75, 1.25)
                g.ball(r.uniform(.42, .72), p, mat(tuple(c * (.8 + .16 * (i % 4) + .12 * d[2]) for c in hue), "cloth"), scale=(1, 1, .8), seg=7)
        return g
    return put(shared(("tree", k), make), name, (x, y, 0), rng.uniform(0, 6.28), s)


def pine(x, y, rng, s=1.0, snow=False, name="pine"):
    k = rng.randrange(3)
    def make():
        g, r = Geo(), random.Random(k + 9)
        g.cyl(.5, 2.4, (0, 0, 1.1), mat((.12, .065, .035), "wood"), r2=.4)
        gr = [(.02, .13, .055), (.03, .16, .06), (.02, .11, .05)][k]
        n = 9
        for i in range(n):
            t = i / (n - 1)
            R, z = 3.5 * (1 - t) ** .85 + .3, 2.0 + 9.6 * t
            cnt = int(17 - 9 * t)
            for j in range(cnt):   # drooping boughs
                a = j * 2 * math.pi / cnt + i * .5 + r.uniform(-.08, .08)
                q = R * r.uniform(.9, 1.08)
                c, sn = math.cos(a), math.sin(a)
                P = [(0, 0, z + .75), (c * q * .55, sn * q * .55, z + .35), (c * q, sn * q, z - .35)]
                g.tube(P, [.5 * (1 - .5 * t), .62 * (1 - .55 * t), .07], mat(tuple(v * (1 + .25 * (j % 3)) for v in gr), "cloth"), flat=(1, .42), ref=(-sn, c, 0), seg=7)
                if snow:
                    g.tube([(p[0] * .98, p[1] * .98, p[2] + .2) for p in P], [.3 * (1 - .5 * t), .5 * (1 - .55 * t), .05], mat(SNOW, "cloth"), flat=(1, .3), ref=(-sn, c, 0), seg=6)
        g.cyl(.3, 1.3, (0, 0, 12.2), mat(SNOW if snow else gr, "cloth"), r2=.03, seg=8, edge=.01)
        return g
    return put(shared(("pine", k, snow), make), name, (x, y, 0), rng.uniform(0, 6.28), s)


def bench(x, y, rot=0.0, snow=False, name="bench"):
    def make():
        g, w, m = Geo(), mat((.32, .15, .06), "wood"), mat((.02, .03, .03), "leather")
        for k in range(4):
            g.rbox((5.2, .34, .13), (0, -.62 + k * .41, 1.22), w, .04)
        for k in range(3):
            g.rbox((5.2, .12, .34), (0, .86 + k * .09, 1.75 + k * .44), w, .04, r=(-.2, 0, 0))
        for sx in (-2.1, 2.1):
            g.tube([(sx, -.8, 0), (sx, -.66, 1.12), (sx, .7, 1.12), (sx, 1.12, 2.95)], .09, m)
            g.tube([(sx, .72, 1.12), (sx, 1.05, 0)], .09, m)
            g.tube([(sx, -.7, 1.12), (sx, -.75, 1.95), (sx, .85, 2.0)], .07, m)
        if snow:
            g.rbox((5.0, 1.4, .22), (0, 0, 1.38), mat(SNOW, "cloth"), .1)
            g.rbox((5.1, .3, .2), (0, 1.1, 2.98), mat(SNOW, "cloth"), .09)
        return g
    return put(shared(("bench", snow), make), name, (x, y, 0), rot)


def hydrant(x, y, name="hydrant"):
    def make():
        g, r = Geo(), mat((.60, .03, .025))
        g.cyl(.42, .16, (0, 0, .08), r)
        g.cyl(.3, 1.5, (0, 0, .8), r)
        g.cyl(.38, .14, (0, 0, 1.5), r)
        g.ball(.31, (0, 0, 1.56), r)
        g.cyl(.09, .2, (0, 0, 1.92), mat(BRASS, "metal"), seg=6)
        for a in (0, math.pi / 2, math.pi):
            g.cyl(.16, .42, (.36 * math.cos(a), -.36 * math.sin(a), 1.1), r, r=(1.57, 0, a - math.pi / 2 + math.pi))
            g.cyl(.11, .5, (.4 * math.cos(a), -.4 * math.sin(a), 1.1), mat(BRASS, "metal"), r=(1.57, 0, a + math.pi / 2), seg=6)
        return g
    return put(shared("hydrant", make), name, (x, y, 0))


def bin_(x, y, col, name="bin"):
    def make():
        g, m, d = Geo(), mat(col), mat(dark(col, .7))
        g.rbox((1.5, 1.6, 2.7), (0, 0, 1.55), m, .12, top=(1.14, 1.12))
        g.rbox((1.85, 1.95, .2), (0, 0, 2.98), d, .09)
        g.rbox((1.1, .16, .14), (0, -1.02, 2.88), d, .05)
        for sx in (-.75, .75):
            g.cyl(.3, .18, (sx, .7, .3), mat(BLACK), r=(0, 1.57, 0))
        for k in (-.4, 0, .4):
            g.rbox((.1, .08, 1.7), (k, -.86, 1.5), d, .03, r=(.06, 0, 0))
        return g
    return put(shared(("bin", tuple(col)), make), name, (x, y, 0))


def bike(x, y, col, rot=0.0, name="bike"):
    def make():
        g, m, b, s = Geo(), mat(col), mat(BLACK), mat(STEEL, "metal")
        A, B, C, D, E = (-1.35, 0, .85), (0, 0, .85), (-.45, 0, 2.1), (1.0, 0, 2.05), (1.4, 0, .85)
        for w in (A, E):
            g.torus(.8, .075, w, b, r=(1.57, 0, 0), seg=28)
            g.torus(.72, .03, w, s, r=(1.57, 0, 0), seg=28)
            g.cyl(.1, .25, w, s, r=(1.57, 0, 0), seg=10)
            for k in range(10):
                a = k * math.pi / 5
                g.tube([w, (w[0] + .72 * math.cos(a), 0, w[2] + .72 * math.sin(a))], .009, s, seg=4)
        for p, q in ((A, B), (A, C), (B, C), (B, D), (C, D), (D, E)):
            g.tube([p, q], .06, m, seg=8)
        g.tube([C, (-.55, 0, 2.45)], .045, s)
        g.rbox((.75, .34, .16), (-.5, 0, 2.52), b, .07)
        g.tube([D, (.9, 0, 2.5), (.98, 0, 2.6)], .05, s)
        g.tube([(.62, -.62, 2.62), (.95, -.5, 2.66), (1.0, 0, 2.6), (.95, .5, 2.66), (.62, .62, 2.62)], .05, s)
        for sy in (-1, 1):
            g.tube([(.64, sy * .61, 2.62), (.42, sy * .64, 2.6)], .075, b)
        g.cyl(.24, .05, (0, -.1, .85), s, r=(1.57, 0, 0))
        g.tube([(0, -.16, .85), (.2, -.16, .45)], .035, s)
        g.rbox((.32, .22, .06), (.22, -.28, .42), b, .02)
        return g
    return put(shared(("bike", tuple(col)), make), name, (x, y, 0), rot)


def fence(x, y, length, col=WHITE, rot=0.0, snow=False, name="fence"):
    def make():
        g, m = Geo(), mat(col)
        n = int(length / .62)
        for k in range(n + 1):
            px = -length / 2 + k * length / n
            g.poly([(px - .19, .15), (px + .19, .15), (px + .19, 2.5), (px, 2.85), (px - .19, 2.5)], .1, m)
            if snow:
                g.rbox((.42, .2, .16), (px, .05, 2.72), mat(SNOW, "cloth"), .07)
        for z in (.75, 2.05):
            g.box((length, .14, .22), (0, .16, z), m)
        return g
    return put(shared(("fence", round(length, 1), tuple(col), snow), make), name, (x, y, 0), rot)


def power_pole(x, y, name="pole", h=18.0):
    def make():
        g, w = Geo(), mat((.17, .10, .06), "wood")
        g.cyl(.34, h, (0, 0, h / 2), w, r2=.25)
        g.rbox((5.0, .3, .36), (0, -.25, h - 1.0), w, .04)
        for sx in (-1, 1):
            g.tube([(sx * 1.5, -.25, h - 1.1), (0, -.2, h - 2.4)], .06, mat(STEEL, "metal"))
        for sx in (-2.2, 0, 2.2):
            g.cyl(.14, .22, (sx, -.25, h - .72), mat((.35, .5, .45), "leather"))
            g.cyl(.19, .1, (sx, -.25, h - .62), mat((.35, .5, .45), "leather"))
        g.cyl(.62, 1.9, (.75, -.1, h - 3.6), mat((.35, .37, .39)))
        for k in range(6):
            g.tube([(.3, 0, 3 + k * 1.4), (.62, 0, 3 + k * 1.4)], .04, mat(STEEL, "metal"), seg=5)
        return g
    return put(shared(("pole", h), make), name, (x, y, 0))


def wire(p, q, sag=1.4, name="wire", bulbs=None, glow=9):
    """Hanging cable from p to q, optionally as a string of coloured bulbs."""
    g = Geo()
    n = max(8, int(math.dist(p, q) / (1.1 if bulbs else 2.5)))
    P = [tuple(a + (b - a) * i / n for a, b in zip(p, q)) for i in range(n + 1)]
    P = [(a, b, c - sag * 4 * (i / n) * (1 - i / n)) for i, (a, b, c) in enumerate(P)]
    g.tube(P, .035, mat(BLACK), seg=5)
    if bulbs:
        for i, (a, b, c) in enumerate(P[1:-1]):
            g.cyl(.07, .14, (a, b, c - .1), mat(BLACK), seg=6)
            g.ball(.17, (a, b, c - .3), mat(bulbs[i % len(bulbs)][:3], glow=glow), scale=(1, 1, 1.3), seg=8)
    return put(g, name, (0, 0, 0))


def bird(x, y, z, name="bird"):
    def make():
        g, m = Geo(), mat((.03, .03, .04), "cloth")
        g.ball(.22, (0, 0, .2), m, scale=(1.4, .9, .9), r=(0, -.4, 0), seg=10)
        g.ball(.13, (.24, 0, .42), m, seg=9)
        g.cyl(.045, .16, (.4, 0, .41), mat((.7, .35, .03)), r=(0, 1.57, 0), r2=.005, seg=6, edge=.002)
        g.rbox((.4, .14, .04), (-.38, 0, .1), m, .015, r=(0, .3, 0))
        return g
    return put(shared("bird", make), name, (x, y, z))


# ---------------------------------------------------------------- furniture
def chair(x, y, rot=0.0, col=(.05, .18, .55), z=0.0, name="chair"):
    """Shell chair on a steel frame, seat top at 1.2 (= render.SEAT)."""
    def make():
        g, m, s = Geo(), mat(col), mat(STEEL, "metal")
        g.rings([((0, yy, zz), np.array([1., 0, 0]), np.array([0, n1, n2]), w, .06) for yy, zz, n1, n2, w in
                 ((-.85, 1.08, .3, 1, .72), (-.7, 1.14, .1, 1, .82), (0, 1.12, 0, 1, .86), (.6, 1.18, -.5, .8, .84), (.82, 1.5, -1, .3, .78),
                  (.92, 2.0, -1, .12, .8), (1.02, 2.8, -1, .12, .8), (1.05, 2.98, -1, .12, .66))], m, e=4, seg=20)
        for sx in (-1, 1):
            g.tube([(sx * .72, -.8, 0), (sx * .64, -.6, 1.04), (sx * .64, .55, 1.04), (sx * .72, .85, 0)], .05, s)
        return g
    return put(shared(("chair", tuple(col)), make), name, (x, y, z), rot)


def school_desk(x, y, rng, name="sdesk"):
    top = (.62, .40, .20)
    g, s = Geo(), mat(STEEL, "metal")
    g.rbox((3.0, 2.0, .16), (0, 0, 2.72), mat(top, "wood"), .06)
    g.rbox((2.6, 1.6, .06), (0, .05, 2.3), mat((.3, .32, .35)), .02)
    for sx in (-1, 1):
        g.rbox((.06, 1.6, .4), (sx * 1.3, .05, 2.48), mat((.3, .32, .35)), .02)
        g.tube([(sx * 1.3, -.8, .04), (sx * 1.3, -.72, 2.6)], .055, s)
        g.tube([(sx * 1.3, .85, .04), (sx * 1.3, .78, 2.6)], .055, s)
        g.tube([(sx * 1.3, -.78, .5), (sx * 1.3, .83, .5)], .04, s)
    a = rng.uniform(-.2, .2)
    px = rng.uniform(-.7, .2)
    for sx in (-1, 1):   # open exercise book with lines
        g.rbox((.72, 1.0, .05), (px + sx * .36, -.1, 2.83), mat(WHITE), .02, r=(0, sx * .06, 0))
        for k in range(6):
            g.box((.52, .015, .004), (px + sx * .36, -.42 + k * .13, 2.862), mat((.2, .3, .6)), r=(0, sx * .06, 0))
    g.cyl(.04, .9, (px + 1.0, 0, 2.85), mat((.85, .5, .03)), r=(1.57, 0, a * 3), seg=6)
    g.rbox((.8, .3, .2), (1.0, .65, 2.9), mat(rng.choice(DOORS), "cloth"), .09, r=(0, 0, a))
    if rng.random() < .5:
        g.rbox((.75, .55, 1.0), (-1.45, .2, 1.6), mat(rng.choice(DOORS), "cloth"), .16)   # bag on the hook
    o = put(g, name, (x, y, 0))
    chair(x, y + 1.9, 0, (.05, .18, .55), name=name + "c").rotation_euler = (0, 0, rng.uniform(-.15, .15))
    return o


def table(x, y, z=0.0, size=(4.4, 2.6), col=WOOD, h=2.7, rot=0.0, name="table"):
    g, m = Geo(), mat(col, "wood")
    w, d = size
    g.rbox((w, d, .2), (0, 0, h - .1), m, .07)
    g.box((w - .6, .1, .35), (0, -d / 2 + .3, h - .36), m)
    g.box((w - .6, .1, .35), (0, d / 2 - .3, h - .36), m)
    for sx in (-1, 1):
        g.box((.1, d - .6, .35), (sx * (w / 2 - .3), 0, h - .36), m)
        for sy in (-1, 1):
            g.zloft([(0, .09, .09), (.15, .12, .12), (h - 1, .15, .15), (h - .9, .19, .19), (h - .2, .19, .19)], m, at=(sx * (w / 2 - .3), sy * (d / 2 - .3), 0), e=3, seg=12)
    return put(g, name, (x, y, z), rot)


def books(g, x0, x1, y, z, rng, h=1.15):
    """A row of books with spines and titles, some leaning."""
    x = x0
    while x < x1 - .3:
        w, hh, c = rng.uniform(.13, .3), h * rng.uniform(.7, 1), rng.choice(DOORS + SIDINGS + [(.03, .03, .05)])
        g.rbox((w, .8, hh), (x + w / 2, y, z + hh / 2), mat(c), .02)
        for q in (.2, .8):
            g.box((w * 1.01, .02, .03), (x + w / 2, y - .4, z + hh * q), mat(BRASS))
        x += w + .015
        if rng.random() < .08:
            x += .35


def shelf(x, y, rng, z=0.0, w=4.6, h=8.0, col=WOOD, rot=0.0, name="shelf"):
    g, m = Geo(), mat(col, "wood")
    d, n = 1.3, int(h / 1.55)
    for sx in (-1, 1):
        g.rbox((.16, d, h), (sx * (w / 2 - .08), 0, h / 2), m, .03)
    g.box((w - .2, .08, h - .1), (0, d / 2 - .04, h / 2), mat(dark(col), "wood"))
    g.rbox((w + .3, d + .15, .2), (0, -.03, h), m, .05)
    for k in range(n):
        zz = .12 + k * (h - .2) / n
        g.rbox((w - .2, d - .05, .13), (0, 0, zz), m, .02)
        r = rng.random()
        if r < .6:
            books(g, -w / 2 + .25, w / 2 - .25, -.05, zz + .07, rng)
        elif r < .8:   # boxes, a globe, a plant
            books(g, -w / 2 + .25, 0, -.05, zz + .07, rng)
            g.ball(.42, (w * .22, -.1, zz + .75), mat((.08, .25, .55)), seg=14)
            g.cyl(.25, .1, (w * .22, -.1, zz + .12), mat(BRASS, "metal"))
        else:
            for q in (-.25, .22):
                g.rbox((w * .38, .9, .8), (q * w, -.05, zz + .47), mat(rng.choice(SIDINGS), "knit"), .08)
                g.rbox((.5, .05, .16), (q * w, -.53, zz + .55), mat(DWOOD), .02)
    return put(g, name, (x, y, z), rot)


def bed(x, y, rng, col=(.05, .13, .42), rot=0.0, name="bed", pillows=1):
    """Bed with its head at -x: frame, mattress, folded duvet, pillow."""
    g, w = Geo(), mat(WOOD, "wood")
    L, W = 8.0, 4.4
    g.rbox((.3, W + .3, 3.9), (-L / 2, 0, 1.95), w, .1)
    g.rbox((.06, W - .6, 1.5), (-L / 2 + .17, 0, 2.7), mat(dark(WOOD, .7), "wood"), .02)
    g.rbox((.3, W + .3, 2.0), (L / 2, 0, 1.0), w, .1)
    for sy in (-1, 1):
        g.rbox((L, .22, .7), (0, sy * W / 2, .75), w, .05)
    g.rbox((L - .3, W - .1, .85), (0, 0, 1.15), mat(WHITE, "cloth"), .22)
    for k in range(pillows):
        g.ball(1.0, (-L / 2 + 1.05, (k - (pillows - 1) / 2) * 2.0, 1.82), mat((.8, .82, .86), "cloth"), scale=(.72, 1.25 if pillows == 1 else .9, .32), r=(0, .12, 0), seg=18)
    # duvet: quilted squares that fall over the sides
    c2 = light(col, .3)
    for i in range(6):
        for j in range(5):
            xx, yy = -L / 2 + 2.45 + i * .98, -W / 2 + .42 + j * .89
            g.rbox((1.02, .93, .34), (xx, yy, 1.72 + rng.uniform(-.02, .03)), mat(col if (i + j) % 2 else c2, "cloth"), .16)
        for sy in (-1, 1):
            g.rbox((1.02, .26, .95), (-L / 2 + 2.45 + i * .98, sy * (W / 2 + .04), 1.36), mat(col if i % 2 else c2, "cloth"), .12)
    g.rbox((.6, W + .25, .22), (-L / 2 + 1.98, 0, 1.92), mat(WHITE, "cloth"), .1)
    return put(g, name, (x, y, 0), rot)


def nightstand(x, y, rng, name="nstand", lamp_on=True, h=2.0):
    g, w = Geo(), mat(WOOD, "wood")
    g.rbox((2.0, 1.7, h), (0, 0, h / 2), w, .06)
    for z in (h * .3, h * .72):
        g.rbox((1.7, .1, h * .36), (0, -.85, z), mat(light(WOOD, .1), "wood"), .03)
        g.ball(.08, (0, -.95, z), mat(BRASS, "metal"))
    g.cyl(.34, .12, (-.3, 0, h + .06), mat(BRASS, "metal"))
    g.zloft([(h + .1, .1, .1), (h + .35, .26, .26), (h + .7, .22, .22), (h + .95, .08, .08), (h + 1.2, .05, .05)], mat((.05, .25, .30)), at=(-.3, 0, 0), e=2)
    g.zloft([(h + 1.1, .68, .68), (h + 2.0, .42, .42)], mat((1, .62, .28), glow=5 if lamp_on else 0), at=(-.3, 0, 0), e=2, seg=24, cap=False)
    g.rbox((.5, .35, .42), (.6, -.25, h + .21), mat((.03, .03, .04)), .06)   # alarm clock
    g.box((.36, .02, .2), (.6, -.43, h + .23), mat((.9, .08, .03), glow=4))
    return put(g, name, (x, y, 0))


def sofa(x, y, col=(.24, .045, .07), rot=0.0, name="sofa"):
    g, m, d = Geo(), mat(col, "cloth"), mat(dark(col, .75), "cloth")
    g.rbox((6.4, 2.6, .8), (0, 0, .75), d, .15)
    for sx in (-1, 1):
        g.rbox((2.7, 2.2, .6), (sx * 1.38, -.15, 1.25), m, .22)
        g.rbox((2.7, .75, 1.9), (sx * 1.38, .95, 2.3), m, .28, r=(-.12, 0, 0))
        g.rbox((.8, 2.6, 1.9), (sx * 3.15, 0, 1.15), m, .3)
        g.ball(.75, (sx * 2.2, .35, 2.0), mat(rng_col(sx)), scale=(1, .42, 1), r=(-.25, 0, sx * .2), seg=14)
        for sy in (-1, 1):
            g.cyl(.1, .4, (sx * 3.1, sy * 1.0, .18), mat(DWOOD, "wood"), r2=.15)
    return put(g, name, (x, y, 0), rot)


def rng_col(s):
    return (.80, .45, .05) if s > 0 else (.05, .28, .30)


def clock(x, y, z, r=.9, hour=10.2, name="clock", glow=0.0, g=None):
    """Wall clock with numerals' ticks, both hands at the given time and a glass rim."""
    own = g is None
    g = g or Geo()
    a0 = np.array((0, 0, 0)) if own else np.array((x, y, z))
    g.torus(r, r * .09, a0, mat((.03, .03, .035)), r=(1.5708, 0, 0), seg=36)
    g.cyl(r * .97, .08, a0 + (0, .05, 0), mat((.85, .83, .75), glow=glow) if glow else mat((.82, .81, .76)), r=(1.5708, 0, 0), seg=36)
    blk = mat(BLACK)
    for k in range(60 if r > .8 else 12):
        a = k * 2 * math.pi / (60 if r > .8 else 12)
        big = (k % 5 == 0) if r > .8 else True
        g.box((r * (.05 if big else .02), .03, r * (.15 if big else .06)), a0 + (math.sin(a) * r * .82, -.01, math.cos(a) * r * .82), blk, r=(0, a, 0))
    for ang, ln, w in (((hour % 12) * math.pi / 6, .5, .07), ((hour % 1) * 2 * math.pi, .72, .045)):
        g.rbox((w * r, .03, ln * r), a0 + (math.sin(ang) * ln * r * .42, -.05, math.cos(ang) * ln * r * .42), blk, .01, r=(0, ang, 0))
    g.cyl(r * .06, .06, a0 + (0, -.05, 0), mat((.6, .04, .03)), r=(1.5708, 0, 0), seg=12)
    return put(g, name, (x, y, z)) if own else g


def tv(x, y, z, col=(.3, .5, .9), glow=2.2, w=4.6, name="tv"):
    g = Geo()
    g.rbox((w, .22, w * .58), (0, 0, 0), mat(BLACK), .05)
    g.box((w - .24, .02, w * .58 - .26), (0, -.115, .02), mat(col, glow=glow))
    g.rbox((1.4, .8, .1), (0, 0, -w * .29 - .35), mat(BLACK), .04)
    g.box((.3, .16, .5), (0, .04, -w * .29 - .1), mat(BLACK))
    return put(g, name, (x, y, z))


def plant(x, y, rng, z=0.0, s=1.0, name="plant"):
    g = Geo()
    g.cyl(.55, 1.1, (0, 0, .55), mat((.50, .17, .07)), r2=.72)
    g.torus(.72, .08, (0, 0, 1.1), mat((.50, .17, .07)), seg=20)
    g.cyl(.66, .06, (0, 0, 1.05), mat((.05, .03, .02)))
    for k in range(16):
        a, ln, up = k * 2.4, rng.uniform(1.2, 2.2), rng.uniform(1.2, 2.6)
        c, sn = math.cos(a), math.sin(a)
        g.tube([(0, 0, 1.05), (c * ln * .35, sn * ln * .35, 1.05 + up * .8), (c * ln * .8, sn * ln * .8, 1.05 + up), (c * ln * 1.15, sn * ln * 1.15, .9 + up * .75)],
               [.12, .55, .8, .08], mat((.03, .20 + .06 * (k % 3), .05), "leather"), flat=(.3, .05), ref=(-sn, c, 0), seg=8)
    return put(g, name, (x, y, z), 0, s)


def rug(x, y, w, d, col, name="rug"):
    g = Geo()
    for k, (q, c) in enumerate(((0, col), (.35, light(col, .55)), (.6, dark(col, .7)), (.95, light(col, .3)))):
        g.rbox((w - 2 * q, d - 2 * q, .05 + .012 * k), (0, 0, .03 + .006 * k), mat(c, "knit"), .02)
    for sx in (-1, 1):
        for k in range(int(d / .22)):
            g.tube([(sx * w / 2, -d / 2 + .1 + k * .22, .04), (sx * (w / 2 + .3), -d / 2 + .1 + k * .22, .02)], .025, mat(light(col, .6)), seg=4)
    return put(g, name, (x, y, 0))


def frame(x, y, z, w, h, rng, name="frame", kind=None):
    """Framed picture: a landscape, a rocket poster, a portrait-like shape - never an empty coloured rectangle."""
    g = Geo()
    kind = kind or rng.choice(("hills", "rocket", "stripes", "planet"))
    for sx in (-1, 1):
        g.box((.14, .14, h + .14), (sx * w / 2, -.05, 0), mat(DWOOD, "wood"))
        g.box((w - .14, .14, .14), (0, -.05, sx * h / 2), mat(DWOOD, "wood"))   # between the uprights: overlapping corners render black
    sky = {"hills": (.25, .55, .80), "rocket": (.02, .03, .12), "stripes": (.80, .75, .62), "planet": (.03, .02, .10), "family": (.55, .62, .70)}[kind]
    g.box((w, .04, h), (0, 0, 0), mat(sky))
    P = lambda pts, c, d=.03: g.poly([(a * w, b * h) for a, b in pts], .02, mat(c), at=(0, -.02 - d, 0))
    if kind == "hills":
        g.cyl(.1 * w, .02, (.22 * w, -.03, .22 * h), mat((.95, .65, .1)), r=(1.57, 0, 0))
        P([(-.5, -.5), (.5, -.5), (.5, -.05), (.3, .08), (.05, -.12), (-.2, .1), (-.5, -.1)], (.10, .30, .12))
        P([(-.5, -.5), (.5, -.5), (.5, -.3), (.1, -.18), (-.5, -.34)], (.05, .18, .06), .05)
    elif kind == "rocket":
        P([(-.1, -.2), (.1, -.2), (.13, .1), (0, .36), (-.13, .1)], (.8, .8, .8), .03)
        P([(-.22, -.28), (-.1, -.2), (-.12, 0)], (.7, .05, .05), .03)
        P([(.22, -.28), (.12, 0), (.1, -.2)], (.7, .05, .05), .03)
        P([(-.07, -.2), (0, -.42), (.07, -.2)], (.95, .5, .05), .02)
        g.cyl(.05 * w, .02, (0, -.07, .08 * h), mat((.1, .4, .7)), r=(1.57, 0, 0))
        for k in range(14):
            g.ball(.025, (rng.uniform(-.45, .45) * w, -.03, rng.uniform(-.45, .45) * h), mat(WHITE, glow=.5), seg=5)
    elif kind == "family":   # a family photo: mom, dad and one kid (ep19: only three people in every picture)
        for fx, hh, c in ((-.28, .62, (.15, .45, .2)), (.28, .66, (.55, .12, .1)), (0, .42, (.95, .4, .05))):
            P([(fx - .11, -.5), (fx + .11, -.5), (fx + .11, -.5 + hh * .7), (fx - .11, -.5 + hh * .7)], c)
            g.ball(.075 * min(w, h * 1.3), (fx * w, -.06, (-.5 + hh * .7 + .1) * h), mat((.85, .6, .45)), scale=(1, .3, 1.15), seg=10)
    elif kind == "planet":
        g.cyl(.26 * w, .02, (0, -.03, 0), mat((.75, .32, .10)), r=(1.57, 0, 0), seg=30)
        g.torus(.36 * w, .02, (0, -.06, 0), mat((.85, .65, .35)), r=(1.45, .35, 0), sc=(1, .28))
    else:
        for k in range(5):
            P([(-.5, -.5 + k * .2), (.5, -.5 + k * .2), (.5, -.38 + k * .2), (-.5, -.38 + k * .2)], [(.65, .1, .08), (.85, .45, .05), (.1, .35, .35), (.05, .12, .3), (.6, .1, .08)][k])
    return put(g, name, (x, y, z))


def lockers(x, y0, y1, side, cols, name="lockers"):
    """Row of school lockers along a side wall (side -1 = left wall, doors look into the room)."""
    g = Geo()
    n = int((y1 - y0) / 1.7)
    for k in range(n):
        y, c = y0 + (k + .5) * 1.7, cols[(k // 6) % len(cols)]
        m, dk = mat(c), mat(dark(c, .45))
        g.rbox((1.3, 1.66, 7.6), (0, y, 4.0), dk, .02)
        g.rbox((.12, 1.54, 7.4), (-side * .66, y, 4.0), m, .035)
        for q in range(5):
            for zz in (6.9, 1.3):
                g.box((.03, .9, .06), (-side * .73, y, zz + q * .16 - .3), dk)
        g.rbox((.09, .26, .7), (-side * .74, y - .5 * side, 4.1), mat(STEEL, "metal"), .03)
        g.cyl(.13, .1, (-side * .76, y - .5 * side, 4.75), mat(BLACK), r=(0, 1.57, 0), seg=14)
        g.box((.03, .55, .24), (-side * .73, y, 5.9), mat(WHITE))
    g.box((1.35, y1 - y0, .2), (0, (y0 + y1) / 2, .1), mat((.12, .12, .13)))
    g.box((1.35, y1 - y0, .15), (0, (y0 + y1) / 2, 7.88), mat((.25, .26, .28)))
    return put(g, name, (x, 0, 0))


def snowman(x, y, rng, s=1.0, name="snowman"):
    def make():
        g, w, k = Geo(), mat(SNOW, "cloth"), mat((.02, .02, .025))
        for r, z in ((1.35, 1.15), (1.0, 2.95), (.72, 4.3)):
            g.ball(r, (0, 0, z), w, scale=(1, 1, .92), seg=22)
        for a in (-.26, .26):
            g.ball(.09, (a, -.66, 4.46), k)
        for i in range(5):
            t = -.5 + i * .25
            g.ball(.055, (t * .55, -.68 + abs(t) * .06, 4.05 - .1 * (1 - 4 * t * t)), k, seg=7)
        g.cyl(.12, .85, (0, -1.05, 4.28), mat((.85, .25, .02)), r=(1.45, 0, 0), r2=.015, edge=.01)
        for z in (2.55, 2.95, 3.35):
            g.ball(.09, (0, -.96 + abs(z - 2.95) * .15, z), k)
        for sx in (-1, 1):
            g.tube([(sx * .8, 0, 3.1), (sx * 1.6, -.2, 3.6), (sx * 2.1, -.2, 4.2)], [.07, .055, .03], mat(DWOOD, "wood"), seg=6)
            g.tube([(sx * 1.6, -.2, 3.6), (sx * 2.05, -.35, 3.6)], [.045, .02], mat(DWOOD, "wood"), seg=5)
        sc = mat((.60, .03, .04), "knit")
        g.torus(.72, .17, (0, 0, 3.72), sc)
        g.rbox((.36, .14, 1.3), (.45, -.85, 3.1), sc, .06, r=(-.12, 0, 0))
        g.cyl(1.0, .1, (0, 0, 4.85), k)
        g.cyl(.62, .95, (0, 0, 5.3), k, r2=.68)
        g.cyl(.66, .2, (0, 0, 5.0), mat((.6, .03, .04), "cloth"))
        return g
    return put(shared("snowman", make), name, (x, y, 0), rng.uniform(-.3, .3), s)


# ---------------------------------------------------------------- landmark: the clock tower (it can also walk)
def _tower_body(hour, snow, glow, windows=True):
    g, b, st, tr = Geo(), mat((.30, .115, .07), "brick", scale=1.5), mat((.42, .40, .36), "brick", scale=3), mat((.52, .49, .43))
    dk = mat((.05, .06, .075), "shingle")
    g.box((9, 9, 24), (0, 0, 14), b)
    g.rbox((10.4, 10.4, 3), (0, 0, 1.5), st, .15)
    for z in (3.1, 12.5, 21.6, 25.9):
        g.rbox((9.9, 9.9, .55), (0, 0, z), tr, .12)
    for sx in (-1, 1):
        for sy in (-1, 1):   # corner stones
            for k in range(14):
                q = 1.5 if k % 2 else 1.1
                g.rbox((q, q, 1.0), (sx * (4.62 - q / 2 + .25), sy * (4.62 - q / 2 + .25), 4.4 + k * 1.62 + (.1 if k > 10 else 0)), tr, .07, seg=1)
    # arched door and slit windows
    g.poly([(-1.5, 0), (1.5, 0), (1.5, 4.6), (1.05, 5.6), (0, 6.1), (-1.05, 5.6), (-1.5, 4.6)], .3, mat((.12, .05, .025), "wood"), at=(0, -5.3, 0))
    g.torus(1.65, .24, (0, -5.25, 4.5), tr, r=(1.57, 0, 0), arc=(0, 180), sc=(1, 1))
    for sx in (-1, 1):
        g.rbox((.5, .5, 4.5), (sx * 1.65, -5.25, 2.25), tr, .08)
        g.tube([(sx * .25, -5.4, 2.6), (sx * .25, -5.55, 2.2), (sx * .25, -5.4, 1.8)], .06, mat(BRASS, "metal"))
    for a in range(4):
        for z in (8.2, 16.9):
            c, s = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
            for q in (-2.3, 2.3) if z > 10 else (0,):
                P = np.array([(q, -4.56, z)]) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
                g.rbox((1.5, .2, 3.4), P[0], tr, .06, r=(0, 0, a * math.pi / 2))
                P = np.array([(q, -4.68, z)]) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
                g.box((1.0, .1, 2.9), P[0], mat((1, .6, .2), glow=2.5) if glow and windows else mat((.05, .07, .1)), r=(0, 0, a * math.pi / 2))
    # clock storey
    g.box((9.6, 9.6, 9.2), (0, 0, 30.6), b)
    for a in range(4):
        r = (0, 0, a * math.pi / 2)
        R = np.array([[math.cos(r[2]), -math.sin(r[2]), 0], [math.sin(r[2]), math.cos(r[2]), 0], [0, 0, 1]])
        g.torus(3.75, .38, R @ (0, -4.95, 30.6), tr, r=(1.5708, 0, r[2]), seg=48)
        g.cyl(3.6, .3, R @ (0, -4.85, 30.6), mat((1.0, .80, .42), glow=glow) if glow else mat((.80, .76, .64)), r=(1.5708, 0, r[2]), seg=48)
        for k in range(60):
            t, big = k * math.pi / 30, k % 5 == 0
            p = R @ np.array((math.sin(t) * 3.05, -5.05, 30.6 + math.cos(t) * 3.05))
            ry = np.array([0, t, 0])
            if a == 0 or big:
                q = Geo()
                q.box((.3 if big else .08, .1, .95 if big else .3), (0, 0, 0), mat(BLACK), r=(0, t, 0))
                for v, n in zip(q.v, q.n):
                    v[:] = v @ R.T + p
                    n[:] = n @ R.T
                _merge(g, q)
        for ang, ln, w in (((hour % 12) * math.pi / 6, 2.0, .3), ((hour % 1) * 2 * math.pi, 2.9, .2)):
            q = Geo()
            q.poly([(-w * .5, -.5), (w * .5, -.5), (w * .7, ln * .55), (w * 1.5, ln * .68), (0, ln), (-w * 1.5, ln * .68), (-w * .7, ln * .55)], .1, mat(BLACK), at=(0, 0, 0))
            Q = np.array([[math.cos(ang), 0, math.sin(ang)], [0, 1, 0], [-math.sin(ang), 0, math.cos(ang)]])
            for v, n in zip(q.v, q.n):
                v[:] = (v @ Q.T + (0, -5.28, 30.6)) @ R.T
                n[:] = (n @ Q.T) @ R.T
            _merge(g, q)
        g.ball(.32, R @ (0, -5.3, 30.6), mat(BRASS, "metal"))
    # belfry with bell, spire
    g.rbox((11.2, 11.2, .7), (0, 0, 35.6), tr, .15)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.rbox((1.2, 1.2, 5), (sx * 3.8, sy * 3.8, 38.4), tr, .1)
            g.cyl(.35, 2.2, (sx * 4.8, sy * 4.8, 37.0), dk, r2=.03, seg=8, edge=.01)
    g.zloft([(36.9, 1.9, 1.9), (37.2, 1.7, 1.7), (38.4, 1.15, 1.15), (39.6, .95, .95), (39.9, .3, .3)], mat(BRASS, "metal"), e=2, seg=24)
    g.ball(.38, (0, 0, 36.8), mat(BLACK))
    g.rbox((9.8, 9.8, .6), (0, 0, 41.1), tr, .12)
    prof = [(41.3, 5.7, 5.7), (42.6, 4.5, 4.5), (45, 3.2, 3.2), (49, 1.5, 1.5), (53, .25, .25)]
    g.zloft(prof, dk, e=9, seg=32)
    if snow:
        g.shell([(41.35, 5.7, 5.7), (42.6, 4.55, 4.55), (44.2, 3.6, 3.6)], mat(SNOW, "cloth"), .32, e=9)
        g.rbox((11.3, 11.3, .4), (0, 0, 36.05), mat(SNOW, "cloth"), .18)
        g.rbox((10.4, 10.4, .3), (0, 0, 3.3), mat(SNOW, "cloth"), .13)
    g.ball(.5, (0, 0, 53.2), mat(BRASS, "metal"))
    g.tube([(0, 0, 53), (0, 0, 56)], .08, mat(BRASS, "metal"))
    g.poly([(-1.2, 55), (.6, 54.8), (1.5, 55.2), (.6, 55.6)], .08, mat(BRASS, "metal"))
    return g


def _merge(a, b):
    ix = [a._mat(m) for m in b.mats]
    a.v += b.v
    a.n += b.n
    a.f.extend(tuple(i + a.count for i in f) for f in b.f)
    a.m.extend(ix[k] for k in b.m)
    a.count += b.count


def clock_tower(x, y, s=1.0, hour=11.9, snow=False, glow=3.0, name="tower", windows=True):
    me = shared(("tower", round(hour, 2), snow, glow, windows), lambda: _tower_body(hour, snow, glow, windows))
    return put(me, name, (x, y, 0), 0, s)


HIP, THIGH = 17.8, 9.4   # hip height of the walking tower, length of each half of a leg


def tower_walker(x, y, hour=0.0, snow=True, glow=6.0, name="walker"):
    """The clock tower off its foundation, on two iron clockwork legs with stone feet (faces -y).

    Returns its parts for pose_walker(); parts["root"] carries position, turn and size."""
    def empty(n, parent=None):
        o = bpy.data.objects.new(f"{name}_{n}", None)
        bpy.context.collection.objects.link(o)
        o.parent = parent
        return o
    q = {"root": empty("root")}
    q["root"].location = (x, y, 0)
    q["body"] = empty("body", q["root"])
    tower = clock_tower(0, 0, 1.0, hour, snow, glow, name + "_t")
    tower.parent = q["body"]
    iron, brass, rock = mat((.030, .034, .042), "leather"), mat(BRASS, "metal"), mat((.33, .31, .28), "brick", scale=3)

    def joint(g, at, r):   # a clock wheel in every joint
        g.cyl(r, .7, at, iron, r=(0, 1.5708, 0), seg=26)
        g.cyl(r * .55, .95, at, brass, r=(0, 1.5708, 0), seg=20)
        for k in range(12):
            a = k * math.pi / 6
            g.box((.62, .3, .3), np.array(at) + (0, math.cos(a) * r, math.sin(a) * r), iron, r=(a, 0, 0))

    def bone(r0, r1, w):
        g = Geo()
        g.tube([(0, 0, 0), (0, 0, -THIGH * .22), (0, 0, -THIGH * .75), (0, 0, -THIGH)], [r0, r0 * 1.15, r1 * 1.1, r1], iron, seg=16)
        for sx in (-1, 1):
            g.tube([(sx * r0 * .8, -r0 * .9, -.6), (sx * r1 * .8, -r1 * .9, -THIGH + .6)], .15, brass, seg=8)
        for k in range(4):
            g.torus(r0 * 1.12 - k * .06, .11, (0, 0, -1.8 - k * 1.9), brass, seg=20)
        joint(g, (0, 0, 0), w)
        return g
    foot = Geo()
    foot.rbox((3.2, 5.4, 1.5), (0, -.7, -1.15), rock, .4, top=(.8, .8))
    for k in (-1, 0, 1):
        foot.rbox((.95, 1.7, .95), (k * 1.05, -3.6, -1.4), rock, .3)
    joint(foot, (0, 0, 0), .8)
    for s_ in "LR":
        q["thigh" + s_] = put(bone(.95, .62, 1.35), f"{name}_thigh{s_}", (0, 0, 0))
        q["shin" + s_] = put(bone(.70, .45, 1.05), f"{name}_shin{s_}", (0, 0, 0))
        q["foot" + s_] = put(foot, f"{name}_foot{s_}", (0, 0, 0))
        for k in ("thigh", "shin", "foot"):
            q[k + s_].parent = q["root"]
    rub, r = Geo(), random.Random(2)   # torn-off foundation hanging under the walls
    for k in range(40):
        a, d = r.uniform(0, 6.28), r.uniform(1, 4.7)
        rub.rbox((r.uniform(.5, 1.3), r.uniform(.4, .9), r.uniform(.4, .9)), (d * math.cos(a), d * math.sin(a), -r.uniform(0, 1.1)), rock, .08,
                 r=(r.random(), r.random(), a), seg=1)
    for k in range(9):
        a = k * .7
        rub.tube([(4 * math.cos(a), 4 * math.sin(a), -.4), (4.4 * math.cos(a), 4.3 * math.sin(a), -1.8), (4.0 * math.cos(a + .1), 4.2 * math.sin(a + .1), -2.9)],
                 [.16, .1, .03], mat(DWOOD, "wood"), seg=6)
    put(rub, name + "_rubble", (0, 0, 0)).parent = q["body"]
    pose_walker(q)
    return q


def pose_walker(q, phase=None, lean=0.0, crouch=0.0):
    """phase = step cycles walked so far (None = standing); lean = bend towards the front in radians;
    crouch 0..1 lowers the hips. Feet stay flat on the ground while they carry weight."""
    hip = HIP * (1 - .55 * crouch)
    bob = 0.0 if phase is None else .5 * abs(math.sin(phase * 2 * math.pi))
    q["body"].location = (0, 0, hip - .8 + bob)
    q["body"].rotation_euler = (lean, 0 if phase is None else .035 * math.sin(phase * 2 * math.pi), 0)
    for sx, s_ in ((-1, "L"), (1, "R")):
        fy, fz = 0.0, 0.0
        if phase is not None:
            u = (phase + (0 if sx > 0 else .5)) % 1
            if u < .5:   # on the ground: the body moves over it
                fy = -5 + 20 * u
            else:        # swings forward
                v = (u - .5) * 2
                fy, fz = 5 - 10 * (v * v * (3 - 2 * v)), 3.2 * math.sin(math.pi * v)
        h, a = np.array((sx * 2.9, 0, hip + bob)), np.array((sx * 3.5, fy, 1.9 + fz))
        d = a - h
        ln = min(np.linalg.norm(d), 2 * THIGH * .999)
        d = d / np.linalg.norm(d)
        side = np.array((sx * .35, -1.0, 0))      # knees point to the front and a little outwards
        side = side - d * side.dot(d)
        side /= np.linalg.norm(side)
        knee = h + d * ln / 2 + side * math.sqrt(max(0, THIGH ** 2 - (ln / 2) ** 2))
        for part, p0, p1 in (("thigh", h, knee), ("shin", knee, a)):
            v = (p1 - p0) / np.linalg.norm(p1 - p0)
            o = q[part + s_]
            o.location = tuple(p0)
            # rotation that takes -z to v: first about x, then about y
            o.rotation_euler = (math.asin(max(-1, min(1, v[1]))), math.atan2(-v[0], -v[2]), 0)
        q["foot" + s_].location = tuple(a)
    return q


def footprint(x, y, rot=0.0, s=1.0, name="fprint"):
    """Giant three-toed print pressed into snow (dark blue floor, raised rim)."""
    g, d, w = Geo(), mat((.20, .27, .42), "cloth"), mat(SNOW, "cloth")
    def blob(cx, cy, rx, ry):
        g.zloft([(.02, rx, ry), (.06, rx, ry)], d, at=(cx, cy, 0), e=3, seg=24)
        g.torus(1, .16, (cx, cy, .06), w, sc=(rx, ry), seg=26)
    blob(0, 0, 1.7, 2.7)
    for k in (-1, 0, 1):
        blob(k * 1.15, -3.3, .5, .85)
    return put(g, name, (x, y, 0), rot, s)


# ---------------------------------------------------------------- rooms
def trim(ox, w, back, h, front=-24, side_only=False, col=(.62, .60, .55)):
    """Skirting boards, cornice, sockets."""
    g, m = Geo(), mat(col)
    if not side_only:
        g.rbox((w, .16, .6), (0, back - .08, .3), m, .05)
        g.rbox((w, .3, .3), (0, back - .15, h - .15), m, .1)
        for sx in (-.3, .22):
            g.rbox((.5, .08, .7), (sx * w, back - .05, 1.5), mat(WHITE), .04)
            for z in (1.35, 1.62):
                g.cyl(.09, .03, (sx * w, back - .1, z), mat((.1, .1, .1)), r=(1.57, 0, 0), seg=10)
    for sx in (-1, 1):
        g.rbox((.16, back - front, .6), (sx * (w / 2 - .08), (back + front) / 2, .3), m, .05)
        g.rbox((.3, back - front, .3), (sx * (w / 2 - .15), (back + front) / 2, h - .15), m, .1)
    return put(g, "trim", (ox, 0, 0))


def night_window(x, y, z, w, h, rng, name="nwin", snow=True):
    """Room window seen from inside: night sky, the roofs across the street, curtains on a rod."""
    g = Geo()
    g.box((w, .04, h), (0, .02, 0), mat((.02, .045, .16), glow=1.4))
    g.cyl(.32, .03, (w * .24, -.02, h * .28), mat((.95, .92, .75), glow=6), r=(1.57, 0, 0), seg=24)
    for k in range(12):
        g.ball(.028, (rng.uniform(-.47, .47) * w, -.02, rng.uniform(-.02, .47) * h), mat((1, 1, 1), glow=5), seg=5)
    for k in range(4):
        q = -w * .42 + k * w * .28
        g.poly([(q - w * .15, -h / 2), (q + w * .15, -h / 2), (q + w * .15, -h * .22), (q, -h * .06), (q - w * .15, -h * .22)], .02, mat((.012, .018, .05)), at=(0, -.02 - .012 * (k % 2), 0))
        g.box((.24, .02, .26), (q, -.05, -h * .34), mat((1, .6, .2), glow=4))
    f = mat(WHITE)
    for sx in (-1, 0, 1):
        g.box((.22 if sx else .12, .22, h + .2), (sx * (w / 2 + .05), -.1, 0), f)
        g.box((w + .3, .22, .22 if sx else .12), (0, -.1, sx * (h / 2 + .05)), f)
    g.rbox((w + .8, .8, .2), (0, -.35, -h / 2 - .15), f, .06)
    if snow:
        for sx in (-1, 0):
            g.ball(.5, (sx * w * .5 + w * .1, -.05, -h / 2 + .05), mat(SNOW, "cloth"), scale=(1.6, .1, .35), seg=12)
    g.cyl(.07, w + 2.4, (0, -.45, h / 2 + .55), mat(BRASS, "metal"), r=(0, 1.57, 0))
    cu = mat((.50, .16, .08), "cloth")
    for sx in (-1, 1):
        g.ball(.16, (sx * (w / 2 + 1.2), -.45, h / 2 + .55), mat(BRASS, "metal"))
        for k in range(6):
            g.tube([(sx * (w / 2 + .95 - k * .24), -.45 - .1 * (k % 2), h / 2 + .5), (sx * (w / 2 + .9 - k * .16), -.45 - .1 * (k % 2), -h * .15), (sx * (w / 2 + .95 - k * .22), -.48 - .1 * (k % 2), -h / 2 - 1.0)],
                   [.15, .12, .17], cu, seg=8)
    return put(g, name, (x, y, z))


def desk_stuff(x, y, z, rng):
    """Open laptop, mug with pens, books, a snack, headphones cable: what lies on a real desk."""
    g = Geo()
    s = mat((.30, .32, .35), "metal")
    g.rbox((1.5, 1.0, .07), (0, -.1, .04), s, .03)
    for i in range(4):
        for j in range(10):
            g.box((.1, .13, .02), (-.56 + j * .125, .1 - i * .16, .08), mat(BLACK))
    g.rbox((1.5, .06, 1.0), (0, .48, .52), s, .025, r=(-.22, 0, 0))
    g.box((1.36, .01, .84), (0, .44, .53), mat((.35, .6, 1.0), glow=2.5), r=(-.22, 0, 0))
    g.cyl(.2, .5, (1.3, .4, .25), mat((.75, .72, .65)))
    for k in range(4):
        g.cyl(.03, .7, (1.25 + .05 * k, .4, .55), mat(DOORS[k]), r=(.1 * (k - 1), .12 * (k - 2), 0), seg=6)
    for k in range(3):
        g.rbox((1.1, .8, .16), (-1.5, .2, .08 + k * .165), mat(rng.choice(DOORS + SIDINGS)), .03, r=(0, 0, rng.uniform(-.3, .3)))
    return put(g, "deskstuff", (x, y, z), math.radians(-90))


def floor_clutter(ox, rng):
    """Trainers, a football, a skateboard and comics left on the floor."""
    g = Geo()
    m = mat((.05, .05, .06))
    g.rings([((0, yy, zz), np.array([1., 0, 0]), np.array([0, 0, 1.]), w, .05) for yy, zz, w in ((-1.6, .62, .3), (-1.35, .48, .42), (1.35, .48, .42), (1.6, .62, .3))], m, at=(8.6, -.5, 0), r=(0, 0, .5), e=4)
    for a in (-1, 1):
        for sx in (-.36, .36):
            c, s = math.cos(.5), math.sin(.5)
            g.cyl(.17, .16, (8.6 + c * sx - s * a, -.5 + s * sx + c * a, .2), mat((.8, .6, .1)), r=(0, 1.57, .5))
    g.ball(.62, (-3.2, 6.6, .62), mat(WHITE), seg=20)
    for k in range(12):
        a, e = k * 2.4, math.asin(-1 + 2 * (k + .5) / 12)
        g.ball(.2, (-3.2 + .5 * math.cos(a) * math.cos(e), 6.6 + .5 * math.sin(a) * math.cos(e), .62 + .5 * math.sin(e)), mat(BLACK), seg=8)
    for k in range(4):
        g.rbox((.9, 1.25, .05), (-1.8 + k * .5, 5.4 + rng.uniform(-.4, .4), .04 + k * .04), mat(DOORS[k]), .015, r=(0, 0, rng.uniform(-1, 1)))
    return put(g, "clutter", (ox, 0, 0))


def side_door(x, y, side, rng, name="sdoor"):
    g, c = Geo(), rng.choice([(.30, .14, .06), (.04, .16, .22)])
    door(g, 0, 0, 0, c, frame=(.45, .44, .42), w=3.4, h=7.2, lamp=False)
    g.rbox((1.4, .08, .5), (0, -.2, 5.2), mat(BLACK), .03)
    g.box((1.0, .02, .1), (0, -.25, 5.2), mat(WHITE))
    return put(g, name, (x, y, 0), math.radians(90 * side))   # -y front turns into the room


def noticeboard(x, y, z, side, rng, name="notice"):
    g = Geo()
    g.rbox((3.6, .14, 1.9), (0, -.07, 0), mat(WOOD, "wood"), .04)
    g.box((3.3, .06, 1.6), (0, -.14, 0), mat((.42, .24, .11), "cloth"))
    for k in range(9):
        px, pz = -1.3 + (k % 5) * .65, .35 - (k // 5) * .75
        g.box((rng.uniform(.4, .56), .02, rng.uniform(.45, .62)), (px, -.18 - .004 * k, pz), mat(rng.choice([WHITE, (.8, .7, .2), (.35, .6, .8), (.8, .4, .45)])), r=(0, rng.uniform(-.15, .15), 0))
        for q in range(3):
            g.box((.28, .01, .03), (px, -.225, pz + .12 - q * .1), mat((.1, .1, .15)))
        g.ball(.04, (px, -.23, pz + .24), mat((.7, .03, .03)), seg=6)
    return put(g, name, (x, y, z), math.radians(90 * side))


def text(body, at, size, col, glow=0.0, depth=.03, rot=0.0, font=None):
    cu = bpy.data.curves.new("text", "FONT")
    cu.body, cu.size, cu.extrude = body, size, depth
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    o = bpy.data.objects.new("text", cu)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = at, (math.pi / 2, 0, rot)
    cu.materials.append(mat(col, glow=glow))
    return o


def banner(x, y, z, body, w=8.0, col=(.45, .03, .04), name="banner"):
    g = Geo()
    g.rings([((q, .06 * math.sin(q * 2), 0), np.array([0, 0, 1.]), np.array([0, 1., 0]), .8, .03) for q in np.linspace(-w / 2, w / 2, 24)], mat(col, "cloth"), e=8)
    for sx in (-1, 1):
        g.tube([(sx * w / 2, 0, .75), (sx * (w / 2 + 1.6), 0, 1.3)], .03, mat(WHITE), seg=5)
    o = put(g, name, (x, y, z))
    text(body, (0, -.14, 0), 1.0, WHITE).parent = o
    return o


def exit_doors(x, y):
    g = Geo()
    for sx in (-1, 1):
        g.rbox((2.7, .2, 7.4), (sx * 1.4, 0, 3.7), mat((.05, .17, .22)), .04)
        g.box((1.3, .06, 3.0), (sx * 1.4, -.12, 5.0), mat((.55, .75, 1.0), glow=1.6))
        g.cyl(.1, 2.1, (sx * 1.4, -.3, 3.1), mat(STEEL, "metal"), r=(0, 1.57, 0))
    g.rbox((2.0, .3, .8), (0, -.1, 8.3), mat((.02, .35, .10), glow=1.5), .05)
    o = put(g, "exit", (x, y, 0))
    text("EXIT", (0, -.32, 8.3), .6, WHITE, 3).parent = o
    return o


def ceiling_lamp(x, y, z, w=4.0):
    g = Geo()
    g.rbox((w, 1.2, .16), (0, 0, 0), mat((.6, .6, .58)), .04)
    for sy in (-.28, .28):
        g.cyl(.12, w - .3, (0, sy, -.12), mat((1, .96, .88), glow=7), r=(0, 1.57, 0), seg=10)
    return put(g, "clamp", (x, y, z))


# ---------------------------------------------------------------- winter fair and workshop
FAIR = [(.60, .03, .04), (.03, .25, .10), (.75, .38, .03), (.04, .12, .38), (.40, .05, .28)]


def stall(x, y, rng, kind="cocoa", rot=0.0, name="stall"):
    """Wooden market stall with striped awning, goods, price board and warm light. kind: cocoa, donuts, toys."""
    g, w, c = Geo(), mat(WOOD, "wood"), rng.choice(FAIR)
    g.rbox((7.6, 2.4, .22), (0, 0, 3.0), w, .05)
    for k in range(15):
        g.box((.48, .1, 2.8), (-3.5 + k * .5, -1.05, 1.5), mat((.30 + .04 * (k % 3), .15 + .02 * (k % 3), .07), "wood"))
    for sx in (-1, 1):
        for yy, h in ((-1.2, 7.6), (1.5, 8.8)):
            g.rbox((.28, .28, h), (sx * 3.7, yy, h / 2), w, .04)
        g.box((.1, 2.6, 3), (sx * 3.7, .1, 1.5), w)
    g.box((7.4, .1, 6.5), (0, 1.6, 3.25), mat(DWOOD, "wood"))
    for k in range(12):   # awning: striped cloth with scalloped edge and snow on top
        px, m = -4.0 + (k + .5) * 8.0 / 12, mat(c if k % 2 else WHITE, "cloth")
        g.box((8.0 / 12 + .01, 4.1, .08), (px, -.35, 8.15), m, r=(.30, 0, 0))
        g.cyl(.333, .08, (px, -2.33, 7.45), m, r=(1.57, 0, 0), seg=16)
        g.box((.667, .08, .35), (px, -2.33, 7.55), m)
    g.rbox((7.9, 3.4, .3), (0, -.1, 8.42), mat(SNOW, "cloth"), .14, r=(.30, 0, 0))
    for k in range(9):
        g.ball(.16, (-3.7 + k * .92, -2.25, 7.05), mat(((1, .55, .2), (.9, .05, .05), (.1, .6, .1))[k % 3], glow=9), seg=8)
    z = 3.12
    if kind == "cocoa":
        for sx in (-2.4, -.9):   # urns with taps
            g.cyl(.62, 1.7, (sx, .3, z + 1.0), mat((.55, .30, .10), "metal"))
            g.ball(.6, (sx, .3, z + 1.8), mat((.55, .30, .10), "metal"), scale=(1, 1, .45))
            g.ball(.1, (sx, .3, z + 2.12), mat(BLACK))
            g.tube([(sx, -.3, z + .5), (sx, -.62, z + .5), (sx, -.66, z + .32)], .07, mat(BRASS, "metal"))
        for k in range(8):
            cup(g, (1.0 + (k % 4) * .55, -.6 + (k // 4) * .6, z), FAIR[k % 5])
        g.cyl(.4, .7, (3.1, .4, z + .35), mat((.7, .8, .85), "leather"))
        for k in range(12):
            g.rbox((.17, .17, .15), (3.1 + rng.uniform(-.25, .25), .4 + rng.uniform(-.25, .25), z + .72), mat(WHITE, "cloth"), .05)
        sign_ = "HOT COCOA"
    elif kind == "donuts":
        for row in range(3):
            g.rbox((6.8, .85, .1), (0, -.7 + row * .7, z + .1 + row * .5), mat((.5, .5, .5), "metal"), .03, r=(.3, 0, 0))
            for k in range(9):
                donut(g, (-3.0 + k * .75, -.72 + row * .7, z + .27 + row * .5), k + row, (.35, 0, 0))
        sign_ = "DONUTS"
    else:
        for k in range(7):
            cc = FAIR[k % 5]
            g.rbox((.75, .75, .75), (-3 + k, .2 + .3 * (k % 2), z + .38), mat(cc), .05)
            g.box((.78, .14, .78), (-3 + k, .2 + .3 * (k % 2), z + .38), mat(WHITE))
            g.box((.14, .78, .78), (-3 + k, .2 + .3 * (k % 2), z + .38), mat(WHITE))
        sign_ = "GIFTS"
    g.rbox((4.6, .2, 1.1), (0, -2.45, 8.55), mat(DWOOD, "wood"), .06)
    t = text(sign_, (0, -2.6, 8.55), .78, (1, .75, .35), 3)
    o = put(g, name, (x, y, 0), rot)
    t.parent = o
    return o


def cup(g, at, col, s=1.0, full=True):
    x, y, z = at
    g.zloft([(0, .15 * s, .15 * s), (.03 * s, .17 * s, .17 * s), (.42 * s, .21 * s, .21 * s), (.45 * s, .2 * s, .2 * s)], mat(col), at=(x, y, z), e=2, seg=16)
    g.torus(.12 * s, .032 * s, (x + .23 * s, y, z + .23 * s), mat(col), r=(1.57, 0, 0), seg=12)
    if full:
        g.cyl(.18 * s, .02, (x, y, z + .45 * s), mat((.13, .05, .02), "leather"), seg=14)
        for k in range(3):
            g.rbox((.1 * s, .1 * s, .08 * s), (x + (k - 1) * .09 * s, y + .05 * s * (k % 2), z + .48 * s), mat(WHITE, "cloth"), .03 * s)


def donut(g, at, k=0, r=(0, 0, 0)):
    glaze = [(.75, .15, .30), (.13, .045, .02), (.8, .75, .65), (.25, .10, .45)][k % 4]
    g.torus(.2, .115, at, mat((.55, .28, .10)), r=r, seg=16)
    g.torus(.2, .118, np.array(at) + (0, -.012, .025), mat(glaze), r=r, seg=16)
    q = random.Random(k)
    for i in range(9):
        a = q.uniform(0, 6.28)
        g.box((.02, .055, .02), np.array(at) + (.2 * math.cos(a), .19 * math.sin(a) - .04, .14), mat(FAIR[i % 5]), r=(0, 0, a * 3))


def stage(x, y, w=16.0, name="stage", title="HAPPY NEW YEAR"):
    """Open-air stage: planks, steps, truss with spotlights, speakers, drum kit and microphone."""
    g, p, s = Geo(), mat((.26, .14, .07), "wood"), mat((.3, .31, .33), "metal")
    g.box((w, 7, 1.6), (0, 0, .8), mat((.10, .02, .03), "cloth"))
    for k in range(14):
        g.box((w + .3, .48, .16), (0, -3.25 + k * .5, 1.68), p)
    for k in range(24):
        g.rings([((-w / 2 + (k + .5) * w / 24, -3.6, zz), np.array([1., 0, 0]), np.array([0, 1., 0]), .3, .12) for zz in (.05, 1.55)], mat((.42, .025, .04), "cloth"), e=2)
    for sx in (-1, 1):
        for q in (0, .7):
            for yy in (2.6, 3.3):
                g.cyl(.07, 11, (sx * (w / 2 - .5 - q), yy, 7), s, seg=8)
        for k in range(12):
            g.tube([(sx * (w / 2 - .5 - (k % 2) * .7), 2.6, 1.8 + k * .85), (sx * (w / 2 - .5 - ((k + 1) % 2) * .7), 2.6, 2.65 + k * .85)], .04, s, seg=5)
        for k in range(2):   # speakers
            g.rbox((1.9, 1.5, 2.3), (sx * (w / 2 - 1.6), -1.8, 2.95 + k * 2.35), mat(BLACK), .08)
            g.cyl(.72, .1, (sx * (w / 2 - 1.6), -2.56, 2.65 + k * 2.35), mat((.05, .05, .055)), r=(1.57, 0, 0), seg=24)
            g.ball(.28, (sx * (w / 2 - 1.6), -2.58, 2.65 + k * 2.35), mat((.12, .12, .13)), scale=(1, .4, 1))
            g.cyl(.3, .1, (sx * (w / 2 - 1.6), -2.56, 3.65 + k * 2.35), mat((.1, .1, .11)), r=(1.57, 0, 0))
    for z in (11.6, 12.3):
        g.cyl(.07, w - 1, (0, 2.6, z), s, r=(0, 1.57, 0), seg=8)
    for k in range(6):
        px = -w / 2 + 2 + k * (w - 4) / 5
        g.cyl(.34, .8, (px, 2.2, 11.2), mat(BLACK), r=(.7, 0, 0))
        g.cyl(.3, .06, (px, 1.93, 10.88), mat(((1, .3, .1), (.2, .5, 1), (1, .8, .2))[k % 3], glow=12), r=(.7, 0, 0))
    g.box((w - 2, .1, 9), (0, 3.2, 6.2), mat((.025, .04, .13), "cloth"))
    for k in range(40):
        q = random.Random(k)
        g.ball(.09, (q.uniform(-.44, .44) * w, 3.1, q.uniform(2.2, 10.3)), mat((1, .85, .5), glow=6), seg=5)
    dr, br = mat((.5, .03, .04)), mat(BRASS, "metal")   # drums
    g.cyl(.95, .9, (0, 1.2, 2.75), dr, r=(1.57, 0, 0), seg=26)
    g.cyl(.88, .94, (0, 1.2, 2.75), mat(WHITE), r=(1.57, 0, 0), seg=26)
    for px, pz, q in ((-1.15, 3.3, .5), (1.15, 3.3, .5), (-.45, 4.0, .4), (.45, 4.0, .4)):
        g.cyl(q, .55, (px, 1.1, pz), dr, r=(.25, 0, 0))
        g.cyl(q * .95, .58, (px, 1.1, pz), mat(WHITE), r=(.25, 0, 0))
    for px in (-1.9, 1.9):
        g.cyl(.65, .04, (px, 1.3, 4.9), br, r=(.2, .15 * px, 0))
        g.cyl(.04, 3.2, (px, 1.3, 3.3), s, seg=6)
    g.cyl(.42, .08, (2.8, -2.4, 1.8), s)
    g.cyl(.04, 3.4, (2.8, -2.4, 3.5), s, seg=6)
    g.ball(.17, (2.8, -2.5, 5.25), mat((.08, .08, .09)))
    for k in range(3):
        g.rbox((3, .8, .5 * (3 - k)), (-w / 2 + 3, -4.1 - k * .75, .25 * (3 - k)), p, .04)
    o = put(g, name, (x, y, 0))
    if title:
        text(title, (0, 3.05, 9.4), min(1.35, 1.25 * w / max(8, len(title))), (1, .72, .25), 7).parent = o
    return o


def fir(x, y, s=1.0, name="xmas"):
    """The big decorated tree on the square."""
    o = put(shared(("pine", 1, True), lambda: None) if ("pine", 1, True) in _shared else _pine_mesh(1, True), name, (x, y, 0), .4, 1.7 * s)
    g, r = Geo(), random.Random(8)
    for k in range(120):
        t = r.random() ** 1.3
        R, z = 3.5 * (1 - t) ** .85 + .25, 1.75 + 9.6 * t
        a = r.uniform(0, 6.28)
        if k % 2:
            g.ball(.2, (R * math.cos(a), R * math.sin(a), z), mat(r.choice([(.65, .02, .03), (.75, .42, .06), (.05, .16, .5)]), "metal"), seg=12)
        else:
            g.ball(.11, (R * math.cos(a), R * math.sin(a), z), mat(r.choice([(1, .55, .15), (.95, .06, .04), (.1, .6, .12), (.1, .3, 1)]), glow=11), seg=6)
    v = [(.95 * math.sin(math.pi * k / 5) * (1 if k % 2 == 0 else .42), -.14, 13.2 + .95 * math.cos(math.pi * k / 5) * (1 if k % 2 == 0 else .42)) for k in range(10)]
    v += [(a, .14, c) for a, b, c in v]
    g.add(v, [tuple(range(9, -1, -1)), tuple(range(10, 20))] + [(k, (k + 1) % 10, (k + 1) % 10 + 10, k + 10) for k in range(10)], mat((1, .68, .12), glow=8), flat=True)
    for k in range(9):
        c, a = FAIR[k % 5], k * .7 + 3.3
        q = r.uniform(.5, .85)
        at = np.array((2.4 * math.cos(a), 2.4 * math.sin(a), q / 2))
        g.rbox((q, q, q), at, mat(c), .04)
        g.box((q * 1.03, .1, q * 1.03), at, mat((.8, .6, .2)))
        g.box((.1, q * 1.03, q * 1.03), at, mat((.8, .6, .2)))
    d = put(g, name + "d", (x, y, 0), 0, 1.7 * s)
    return o, d


def _pine_mesh(k, snow):
    rr = random.Random(0)
    while True:   # pine() draws the variant from the rng; look for the wanted one
        o = pine(0, 0, rr, 1, snow)
        me = o.data
        bpy.data.objects.remove(o)
        if ("pine", k, snow) in _shared:
            return _shared[("pine", k, snow)]


def grandfather_clock(x, y, hour=8.4, s=1.0, name="gclock"):
    g, w, d = Geo(), mat((.20, .08, .035), "wood"), mat((.10, .04, .02), "wood")
    g.rbox((2.4, 1.4, 1.6), (0, 0, .8), w, .07)
    g.rbox((1.9, 1.2, 4.6), (0, 0, 3.8), w, .05)
    g.rbox((2.3, 1.4, 2.4), (0, 0, 7.2), w, .06)
    for z in (1.65, 6.05, 8.45):
        g.rbox((2.65, 1.6, .22), (0, 0, z), d, .07)
    g.poly([(-1.2, 8.5), (1.2, 8.5), (.7, 9.2), (.18, 9.0), (0, 9.5), (-.18, 9.0), (-.7, 9.2)], .4, d, at=(0, -.5, 0))
    g.rbox((1.3, .08, 3.7), (0, -.6, 3.8), mat((.03, .02, .015)), .03)
    g.cyl(.025, 2.4, (.1, -.68, 4.1), mat(BRASS, "metal"), seg=6)
    g.cyl(.36, .08, (.13, -.68, 2.75), mat(BRASS, "metal"), r=(1.57, 0, 0))
    for sx in (-.38, .42):
        g.cyl(.11, .9, (sx, -.68, 4.6 - sx), mat(BRASS, "metal"))
    clock(0, -.76, 7.25, .85, hour, g=g)
    return put(g, name, (x, y, 0), 0, s)


def workbench(x, y, rng, name="wbench"):
    """Clockmaker's bench: vice, gears, half-open clock, tools, magnifier lamp, drawers."""
    g, w, br, st = Geo(), mat(WOOD, "wood"), mat(BRASS, "metal"), mat(STEEL, "metal")
    g.rbox((8.4, 2.8, .3), (0, 0, 3.0), w, .06)
    for sx in (-1, 1):
        g.rbox((2.3, 2.4, 2.8), (sx * 2.9, 0, 1.45), mat(dark(WOOD, .8), "wood"), .05)
        for k in range(3):
            g.rbox((2.0, .1, .75), (sx * 2.9, -1.22, .6 + k * .88), w, .04)
            g.ball(.1, (sx * 2.9, -1.33, .6 + k * .88), br)
    def gear(cx, cy, z, r, n, m, t=.1, rr=(0, 0, 0)):
        g.torus(r * .82, t * .9, (cx, cy, z), m, r=rr, seg=24)
        g.cyl(r * .22, t * 1.6, (cx, cy, z), m, r=rr)
        q = Geo()
        for k in range(n):
            a = k * 2 * math.pi / n
            q.box((r * .24, r * .16, t * 1.4), (r * .96 * math.cos(a), r * .96 * math.sin(a), 0), m, r=(0, 0, a))
        for k in range(4):
            q.box((r * 1.6, r * .12, t), (0, 0, 0), m, r=(0, 0, k * math.pi / 4))
        from geo import rot
        R = rot(*rr)
        for v, nn in zip(q.v, q.n):
            v[:] = v @ R.T + (cx, cy, z)
            nn[:] = nn @ R.T
        _merge(g, q)
    for k in range(7):
        gear(-3.4 + k * .95 + rng.uniform(-.1, .1), -.7 + .5 * (k % 2), 3.22, rng.uniform(.25, .5), 12, br if k % 2 else st)
    clock(.2, .5, 4.35, 1.05, 11.98, g=g)
    gear(1.75, .45, 4.1, .75, 16, br, rr=(1.57, 0, 0))
    gear(2.65, .4, 3.75, .45, 12, st, rr=(1.57, 0, 0))
    g.rbox((.7, .9, .7), (-3.6, .4, 3.5), mat((.06, .18, .12)), .1)
    g.cyl(.08, 1.4, (-3.6, -.3, 3.55), st, r=(1.57, 0, 0))
    g.tube([(3.6, .9, 3.1), (3.7, .9, 5.0), (3.0, .3, 6.0), (2.6, -.1, 5.6)], .06, mat(BLACK))
    g.cyl(.3, .7, (2.45, -.2, 5.45), mat((.05, .25, .14)), r2=.62, r=(math.pi + .3, .3, 0))
    g.ball(.24, (2.4, -.25, 5.2), mat((1, .75, .4), glow=14))
    for k in range(6):
        g.cyl(.045, 1.0, (-1.4 + k * .3, .95, 3.65), mat(DOORS[k % 5]), r=(0, .08 * (k - 3), 0), seg=8)
        g.cyl(.02, .7, (-1.4 + k * .3, .95, 4.35), st, r=(0, .08 * (k - 3), 0), seg=6)
    cup(g, (3.4, -.8, 3.15), (.05, .20, .28), 1.3)
    return put(g, name, (x, y, 0))


def stool(x, y, col=WOOD, name="stool"):
    g, w = Geo(), mat(col, "wood")
    g.cyl(.8, .2, (0, 0, 1.1), w)
    for k in range(4):
        a = k * math.pi / 2 + .78
        g.tube([(.5 * math.cos(a), .5 * math.sin(a), 1.05), (.75 * math.cos(a), .75 * math.sin(a), 0)], .09, w)
    g.torus(.58, .05, (0, 0, .5), w, seg=20)
    return put(g, name, (x, y, 0))


def bus_stop(x, y, snow=False, night=False, name="busstop"):
    g, m, gl = Geo(), mat((.05, .07, .09), "leather"), mat((.5, .7, .8), "glass")
    for sx in (-3.4, 3.4):
        for yy in (-1.1, 1.1):
            g.rbox((.18, .18, 7.4), (sx, yy, 3.7), m, .05)
        g.box((.05, 2.0, 5.6), (sx, 0, 3.8), gl)
    g.box((6.6, .05, 5.6), (0, 1.1, 3.8), gl)
    g.rbox((7.6, 3.4, .3), (0, -.2, 7.5), m, .12)
    g.box((5.6, .3, .08), (0, 0, 7.3), mat((.9, .95, 1), glow=6 if night else 1))
    if snow:
        g.rbox((7.4, 3.2, .4), (0, -.2, 7.85), mat(SNOW, "cloth"), .18)
    for k in range(3):
        g.rbox((5.0, .36, .12), (0, .2 + k * .4, 1.2), mat(WOOD, "wood"), .04)
    for sx in (-2, 2):
        g.rbox((.14, 1.1, 1.15), (sx, .6, .57), m, .03)
    g.rbox((2.0, .1, 3.0), (-2.0, .98, 4.6), mat(WHITE), .03)
    for k in range(9):
        g.box((1.5, .02, .07), (-2.0, .92, 5.7 - k * .27), mat((.05, .12, .35)))
    g.cyl(.07, 7.8, (4.6, -1.0, 3.9), mat(STEEL, "metal"), seg=8)
    g.cyl(.75, .1, (4.6, -1.05, 7.4), mat((.03, .15, .45)), r=(1.57, 0, 0), seg=26)
    g.rbox((.8, .06, .4), (4.6, -1.12, 7.4), mat(WHITE), .1)
    return put(g, name, (x, y, 0))


# ---------------------------------------------------------------- small story pieces
def crate(x, y, s=1.4, col=(.36, .20, .08), rot=0.0, name="crate"):
    g, m, d, h = Geo(), mat(col, "wood"), mat(dark(col, .7), "wood"), s / 2
    g.box((s * .94, s * .94, s * .94), (0, 0, h), d)
    for a in range(4):
        c, n = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
        f = lambda px, pz, w, q, t=0: g.box((w, .06 * s, q), (c * px + n * h * .97, n * px - c * h * .97, pz), m, r=(0, t, a * math.pi / 2))
        for k in range(4):
            f((k - 1.5) * s * .24, h, s * .22, s * .96)
        for z in (s * .08, s * .92):
            f(0, z, s * 1.02, s * .16)
        f(0, h, s * 1.05, s * .12, .72)
    for k in range(5):
        g.box((s * .19, s, .06 * s), ((k - 2) * s * .2, 0, s), m)
    return put(g, name, (x, y, 0), rot)


def bush(x, y, rng, s=1.5, col=(.05, .20, .05), snow=False, name="bush"):
    g = Geo()
    for k in range(38):
        a, e = k * 2.4, rng.uniform(0, 1.35)
        q = rng.uniform(.24, .36) * s
        at = (math.cos(a) * math.cos(e) * s * .62, math.sin(a) * math.cos(e) * s * .5, .22 * s + math.sin(e) * s * .62)
        g.ball(q, at, mat(SNOW if snow and e > .8 else light(col, .08 * (k % 3)), "cloth"), seg=7, scale=(1, 1, .8), r=(a, e, 0))
    return put(g, name, (x, y, 0))


def rock(x, y, rng, s=1.0, col=(.24, .24, .25), name="rock"):
    g = Geo()
    v, f = __import__("geo").sphere(14)
    v = np.array(v, float)
    for k in range(7):   # cut flat faces into a ball
        n = np.array([rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(.3, 1)])
        n /= np.linalg.norm(n)
        over = np.maximum(0, v @ n - rng.uniform(.62, .8))
        v = v - over[:, None] * n
    g.add(v * np.array((.8, .62, .55)) * s, f, mat(col, "cloth"), at=(0, 0, .3 * s), flat=True)
    return put(g, name, (x, y, 0), rng.uniform(0, 6.28))


def grave(x, y, rng, col=(.27, .28, .29), rot=0.0, body="R.I.P.", name="grave"):
    g, m = Geo(), mat(col, "cloth")
    top = [(1.0 * math.cos(a), 2.4 + 1.0 * math.sin(a)) for a in np.linspace(0, math.pi, 14)]
    g.poly([(-1.0, 0), (1.0, 0)] + top, .45, m, at=(0, -.22, .2))
    g.rbox((2.7, 1.1, .4), (0, 0, .2), mat(dark(col, .8), "cloth"), .08)
    for k in range(7):
        g.ball(rng.uniform(.12, .26), (rng.uniform(-1.2, 1.2), -.5, rng.uniform(.3, .6)), mat((.05, .15, .04), "cloth"), seg=7, scale=(1, .5, .7))
    o = put(g, name, (x, y, 0), rot)
    o.rotation_euler = (math.radians(rng.uniform(-5, 5)), math.radians(rng.uniform(-4, 4)), rot)
    text(body, (0, -.24, 2.5), .52, dark(col, .25)).parent = o
    return o


def candle(x, y, z, name="candle", h=.8):
    g, w = Geo(), mat((.80, .74, .60), "skin")
    g.cyl(.32, .05, (0, 0, .03), mat(BRASS, "metal"))
    g.torus(.12, .03, (.38, 0, .06), mat(BRASS, "metal"), seg=12)
    g.zloft([(.05, .16, .16), (.12, .13, .13), (h - .05, .12, .12), (h, .1, .1)], w, e=2, seg=14)
    for k in range(5):
        g.ball(.035, (.12 * math.cos(k * 1.3), .12 * math.sin(k * 1.3), h - .1 - .06 * k), w, scale=(1, 1, 2.4), seg=6)
    g.cyl(.012, .1, (0, 0, h + .04), mat(BLACK), seg=5)
    g.zloft([(h + .06, .02, .02), (h + .13, .065, .065), (h + .24, .035, .035), (h + .34, .004, .004)], mat((1, .55, .12), glow=22), e=2, seg=10)
    return put(g, name, (x, y, z))


def pumpkin(x, y, s=1.0, name="pumpkin"):
    g, m, f = Geo(), mat((.80, .24, .015)), mat((1, .62, .1), glow=9)
    for k in range(12):
        a = k * math.pi / 6
        g.ball(.5, (.36 * math.cos(a), .36 * math.sin(a), .55), m, scale=(.75, .75, 1.05), seg=12)
    g.tube([(0, 0, 1.0), (.03, 0, 1.25), (.14, .02, 1.42)], [.11, .07, .06], mat((.10, .13, .03), "wood"), seg=7)
    for sx in (-1, 1):
        g.poly([(sx * .3 - .13, 0), (sx * .3 + .13, 0), (sx * .3 - sx * .04, .24)], .12, f, at=(0, -.77, .66), r=(.1, 0, sx * .3))
    z = [(-.42, .12), (-.28, .0), (-.2, .07), (-.08, -.06), (.02, .04), (.12, -.06), (.24, .07), (.3, 0), (.42, .12), (.25, .2), (.1, .12), (-.1, .16), (-.25, .2)]
    g.poly(z, .12, f, at=(0, -.84, .34))
    return put(g, name, (x, y, 0), 0, s)


def cobweb(x, y, z, r=1.8, name="cobweb"):
    g, m = Geo(), mat((.7, .7, .72))
    for k in range(9):
        a = k * math.pi * 2 / 9
        g.tube([(0, 0, 0), (math.cos(a) * r, 0, math.sin(a) * r)], .012, m, seg=4)
        for q in range(1, 6):
            b, d = a + math.pi * 2 / 9, r * q / 5.4
            g.tube([(math.cos(a) * d, 0, math.sin(a) * d), (math.cos((a + b) / 2) * d * .86, 0, math.sin((a + b) / 2) * d * .86), (math.cos(b) * d, 0, math.sin(b) * d)], .008, m, seg=4)
    return put(g, name, (x, y, z))


def fireplace(x, y, col=(.32, .10, .06), name="fireplace"):
    g, b, st = Geo(), mat(col, "brick", scale=1.5), mat((.48, .45, .40))
    for sx in (-1, 1):
        g.box((1.5, 1.8, 5.2), (sx * 2.25, 0, 2.6), b)
    g.box((2.98, 1.76, 2.0), (0, 0, 4.2), b)   # fits between the pillars: shared front faces render black
    g.box((2.98, .2, 3.4), (0, .8, 1.7), mat((.02, .018, .016), "brick"))
    g.box((4.0, 1.5, 6.0), (0, .15, 8.2), b)
    g.rbox((6.6, 2.4, .35), (0, -.1, 5.35), mat(WOOD, "wood"), .08)
    g.rbox((6.6, 3.2, .3), (0, -.5, .15), st, .06)
    for k, (px, r) in enumerate(((-.55, .1), (.5, -.15), (0, .55))):
        g.cyl(.24, 2.2, (px * .4, -.1 + .3 * (k % 2), .6 + .38 * (k == 2)), mat(DWOOD, "wood"), r=(0, 1.57, r), seg=10)
    for k in range(9):
        q = .5 + .35 * math.sin(k * 2.1)
        g.zloft([(.7, .02, .02), (.95, .24, .16), (1.3 + q * .4, .14, .1), (1.6 + q, .005, .005)], mat(((1, .30, .03), (1, .55, .08))[k % 2], glow=9), at=(-1 + k * .25, -.15 + .1 * (k % 3), 0), e=2, seg=10)
    clock(0, -.6, 6.35, .62, 11.9, g=g)
    for sx in (-2.4, 2.4):
        g.cyl(.14, .8, (sx, -.4, 5.95), mat(WHITE))
    return put(g, name, (x, y, 0))


def sign(x, y, body="", col=(.75, .70, .55), rot=0.0, name="sign"):
    g, w = Geo(), mat(DWOOD, "wood")
    for sx in (-1.3, 1.3):
        g.rbox((.24, .24, 5.0), (sx, .1, 2.5), w, .04)
    for k in range(3):
        g.rbox((3.9, .18, .62), (0, -.08, 3.5 + k * .64), mat(dark(col, .92 + .04 * k), "wood"), .05, r=(0, .008 * (k - 1), 0))
    for sx in (-1.3, 1.3):
        for k in range(3):
            g.ball(.05, (sx, -.19, 3.5 + k * .64), mat(STEEL, "metal"), seg=6)
    o = put(g, name, (x, y, 0), rot)
    if body:
        text(body, (0, -.2, 4.14), min(.85, 5.6 / max(4, len(body))), (.03, .02, .015)).parent = o
    return o


def well(x, y, name="well"):
    g, r = Geo(), random.Random(5)
    for j in range(5):
        for k in range(16):
            a = (k + .5 * (j % 2)) * math.pi / 8
            v = r.uniform(.25, .42)
            g.rbox((.72, .5, .44), (1.75 * math.cos(a), 1.75 * math.sin(a), .24 + j * .45), mat((v, v, v * .95), "cloth"), .1, r=(0, 0, a + 1.57), seg=2)
    g.cyl(1.55, .05, (0, 0, 1.5), mat((.02, .10, .18), "leather"))
    w = mat(WOOD, "wood")
    for sx in (-1, 1):
        g.rbox((.25, .25, 4.6), (sx * 1.8, 0, 4.0), w, .05)
        for k in range(6):
            g.box((.75, 2.9 - .001 * k, .1), (sx * (.3 + k * .36), 0, 7.35 - k * .30), mat((.22 + .03 * (k % 2), .07, .04), "wood"), r=(0, sx * .72, 0))
    g.cyl(.16, 3.8, (0, 0, 5.2), w, r=(0, 1.57, 0))
    g.tube([(1.95, 0, 5.2), (2.3, 0, 5.2), (2.3, -.5, 4.9), (2.6, -.5, 4.9)], .05, mat(STEEL, "metal"))
    g.cyl(.03, 2.0, (0, 0, 4.2), mat((.5, .38, .2)), seg=6)
    g.cyl(.36, .6, (0, 0, 2.95), w, r2=.44)
    for z in (2.75, 3.12):
        g.torus(.41, .025, (0, 0, z), mat(STEEL, "metal"), seg=18)
    return put(g, name, (x, y, 0))


def lights(p, q, sag=1.2, name="lights"):
    """String of coloured party bulbs between two points."""
    return wire(p, q, sag, name, bulbs=FAIR[:4] + [(1, .55, .2)], glow=9)


def heap(x, y, rng, s=1.0, name="heap"):
    """Shovelled pile of snow."""
    g = Geo()
    for k in range(9):
        g.ball(rng.uniform(.5, .9) * s, (rng.uniform(-1.1, 1.1) * s, rng.uniform(-.5, .5) * s, rng.uniform(0, .3) * s), mat(SNOW, "cloth"), scale=(1.2, 1, .7), seg=10)
    return put(g, name, (x, y, 0))


# ---------------------------------------------------------------- New Year's Eve (ep18)
COCOA = (.13, .05, .02)


def cocoa_urn(x, y, name="urn"):
    """Table with a copper cocoa urn, cups and a price card. The tap handle is at (-0.25, 0.1, 4.0): a figure standing
    behind the table at x - 1.65, y + 2.0 with action "reach" has the right hand on it."""
    g, cu, br = Geo(), mat((.50, .22, .09), "metal"), mat(BRASS, "metal")
    g.rbox((3.6, 2.4, .2), (0, 0, 2.6), mat(WOOD, "wood"), .06)
    g.zloft([(1.0, 1.95, 1.35), (2.71, 1.84, 1.24)], mat((.45, .03, .04), "cloth"), e=8)
    g.rbox((3.75, 2.55, .06), (0, 0, 2.72), mat(WHITE, "cloth"), .02)
    for sx in (-1.5, 1.5):
        for sy in (-.95, .95):
            g.box((.16, .16, 2.5), (sx, sy, 1.25), mat(DWOOD, "wood"))
    g.zloft([(2.75, .75, .75), (2.95, .62, .62), (3.1, .8, .8), (4.7, .8, .8), (5.0, .62, .62), (5.15, .66, .66), (5.3, .5, .5), (5.45, .1, .1)], cu, at=(.75, .1, 0), e=2, seg=30)
    g.ball(.12, (.75, .1, 5.52), mat(BLACK))
    for z in (3.15, 4.65):
        g.torus(.81, .04, (.75, .1, z), br, seg=30)
    g.tube([(-.02, .1, 3.75), (-.42, .1, 3.75), (-.46, .1, 3.6)], .075, br)
    g.tube([(-.25, .1, 3.8), (-.25, .1, 4.0)], .03, br, seg=6)
    g.rbox((.42, .1, .09), (-.25, .1, 4.03), mat(BLACK), .03)
    cup(g, (-.47, .1, 2.75), (.04, .20, .32), 1.25)
    for k in range(4):
        cup(g, (-1.35 + .42 * (k % 2), .65 - .5 * (k // 2) - .35, 2.75), FAIR[k], 1.0, full=False)
    g.poly([(-.35, 0), (.35, 0), (.35, .5), (-.35, .5)], .04, mat(WHITE), at=(1.1, -1.05, 2.76), r=(-.25, 0, 0))
    o = put(g, name, (x, y, 0))
    text("50c", (1.1, -1.03, 3.02), .3, (.05, .03, .03)).parent = o
    return o


def cocoa_spill(x, y, name="spill"):
    """What happens when nobody closes the tap: stream, overflowing cup, puddle on the cloth, drips to the snow."""
    g, m = Geo(), mat(COCOA, "leather")
    g.tube([(-.46, .1, 3.6), (-.47, .1, 3.4), (-.47, .1, 3.25)], [.06, .045, .05], m, seg=8)
    g.ball(.26, (-.47, .1, 3.3), m, scale=(1, 1, .3))
    for a in range(5):
        c, s = math.cos(a * 1.26 + 4), math.sin(a * 1.26 + 4)
        g.tube([(-.47 + .24 * c, .1 + .24 * s, 3.32), (-.47 + .28 * c, .1 + .28 * s, 3.1), (-.47 + .27 * c, .1 + .27 * s, 2.77)], [.05, .035, .06], m, seg=6)
    g.ball(1, (-.6, -.3, 2.765), m, scale=(.95, .85, .025), seg=20)
    g.ball(1, (-.9, -.85, 2.765), m, scale=(.5, .45, .022), seg=16)
    for k, (px, ln) in enumerate(((-1.15, 1.3), (-.85, 2.0), (-.55, .9))):
        g.tube([(px, -1.15, 2.76), (px, -1.31, 2.7), (px, -1.36, 2.7 - ln * .5), (px, -1.40, 2.7 - ln)], [.12, .09, .06, .1], m, seg=8)
    g.ball(1, (-.85, -1.75, .03), m, scale=(.9, .55, .03), seg=20)
    return put(g, name, (x, y, 0))


def party_hat(x, y, z, name="phat"):
    g = Geo()
    for k in range(6):
        g.zloft([(k * .2, .5 - k * .08, .5 - k * .08), ((k + 1) * .2, .5 - (k + 1) * .08, .5 - (k + 1) * .08)], mat(((.75, .04, .25), (.85, .55, .05), (.04, .35, .6))[k % 3]), e=2, seg=24)
    g.torus(.5, .05, (0, 0, .02), mat((.85, .8, .7), "cloth"))
    for k in range(9):
        g.ball(.09, (.1 * math.cos(k * 2.4), .1 * math.sin(k * 2.4), 1.22 + .03 * (k % 3)), mat((.85, .8, .7), "cloth"), seg=6)
    return put(g, name, (x, y, z))


def tower_hole(x, y, name="hole"):
    """Where the clock tower stood: a dark square pit with a broken stone rim, snapped pipes and scattered bricks."""
    g, r, st = Geo(), random.Random(3), mat((.33, .31, .28), "brick", scale=3)
    g.box((10.4, 10.4, .04), (0, 0, .03), mat((.003, .003, .004), "cloth"))
    for k in range(4):   # steps of masonry vanish into the dark (drawn as ever darker frames)
        q = 5.0 - k * .55
        for a in range(4):
            c, s = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
            v = .16 / (1 + k * 1.6)
            g.box((q * 2, .5, .02), (c * 0 - s * q, s * 0 + c * q, .06 + .002 * k), mat((v, v * .95, v * .88), "cloth"), r=(0, 0, a * math.pi / 2))
    for k in range(70):
        a = k * 2 * math.pi / 70
        d = 5.5 / max(abs(math.cos(a)), abs(math.sin(a))) + r.uniform(-.25, .5)
        s = r.uniform(.5, 1.25)
        g.rbox((s * 1.2, s, s * .8), (d * math.cos(a), d * math.sin(a), s * .3), st, .1, r=(r.uniform(-.4, .4), r.uniform(-.4, .4), a), seg=1)
    for k in range(45):
        a, d = r.uniform(0, 6.28), r.uniform(7.5, 13)
        g.rbox((.7, .34, .3), (d * math.cos(a), d * math.sin(a), .16), mat((.30, .115, .07)), .04, r=(r.uniform(-.5, .5), 0, a), seg=1)
        if k % 3 == 0:
            g.ball(r.uniform(.4, 1.0), (d * .85 * math.cos(a), d * .85 * math.sin(a), 0), mat(SNOW, "cloth"), scale=(1.3, 1, .6), seg=9)
    for k in range(5):
        a = k * 1.3
        g.tube([(3.9 * math.cos(a), 3.9 * math.sin(a), 0), (4.0 * math.cos(a), 4.0 * math.sin(a), .8), (3.4 * math.cos(a + .1), 3.4 * math.sin(a + .1), 1.5)], .13, mat((.35, .15, .07), "metal"))
    o = put(g, name, (x, y, 0))
    o.location.z = .1   # above streets and paths of the backdrop
    return o


def clock_wall(x, y, z, size, rng):
    """Clocks of every size and wood colour, closely hung without touching; all show slightly different times."""
    w, h = size
    done, out = [], []
    for _ in range(400):
        r = rng.choice((.38, .5, .5, .65, .85, 1.05))
        cx, cz = rng.uniform(-w / 2 + r, w / 2 - r), rng.uniform(-h / 2 + r, h / 2 - r)
        if all(math.hypot(cx - a, cz - b) > r + q + .16 for a, b, q in done):
            done.append((cx, cz, r))
            g = Geo()
            if rng.random() < .6:   # wooden case
                g.cyl(r * 1.18, .16, (0, .12, 0), mat(rng.choice([WOOD, DWOOD, (.33, .10, .04), BRASS]), "wood"), r=(1.5708, 0, 0), seg=32)
            elif r < .9:            # square case with a pendulum
                g.rbox((r * 2.3, .2, r * 2.3), (0, .14, 0), mat(rng.choice([WOOD, DWOOD]), "wood"), .06)
            clock(0, 0, 0, r, rng.uniform(0, 12), g=g)
            out.append(put(g, "wclock", (x + cx, y, z + cz)))
    return out


# ---------------------------------------------------------------- Christmas stockings (ep19)
KNIT_W = (.80, .79, .74)


def _star_pts(R, r, z0=0.0):
    return [(R * math.sin(math.pi * k / 5) * (1 if k % 2 == 0 else r), z0 + R * math.cos(math.pi * k / 5) * (1 if k % 2 == 0 else r)) for k in range(10)]


def stocking_geo(g, at, col, s=1.0, bell=False, stripes=True):
    """Knitted stocking hanging from `at` (top of the cuff); toe points to +x."""
    x, y, z = at
    kn, wh = mat(col, "knit"), mat(KNIT_W, "knit")
    g.torus(.14 * s, .025 * s, (x - .25 * s, y, z + .1 * s), mat(dark(col, .7), "cloth"), r=(1.57, 0, 0), seg=10)
    g.rbox((.95 * s, .42 * s, .44 * s), (x, y, z - .22 * s), wh, .16 * s)
    g.rbox((.78 * s, .34 * s, 1.35 * s), (x, y, z - .44 * s - .66 * s), kn, .15 * s)
    g.rbox((1.28 * s, .36 * s, .62 * s), (x + .22 * s, y, z - 1.75 * s), kn, .26 * s)
    g.ball(.3 * s, (x + .66 * s, y, z - 1.77 * s), wh, scale=(.8, .62, .9), seg=10)
    g.ball(.28 * s, (x - .3 * s, y, z - 1.8 * s), wh, scale=(.6, .6, .85), seg=10)
    if stripes:
        for k in range(2):
            g.rbox((.8 * s, .36 * s, .12 * s), (x, y, z - .78 * s - .36 * s * k), wh, .05 * s)
    if bell:
        g.ball(.13 * s, (x + .42 * s, y - .2 * s, z - .4 * s), mat((.85, .62, .12), "metal"), seg=10)
        g.tube([(x + .42 * s, y - .2 * s, z - .3 * s), (x + .38 * s, y - .21 * s, z - .1 * s)], .015 * s, mat((.6, .04, .05), "cloth"), seg=5)


def stocking(x, y, z, col=(.6, .03, .04), body="", s=1.0, bell=False, name="stocking"):
    g = Geo()
    stocking_geo(g, (0, 0, 0), col, s, bell)
    o = put(g, name, (x, y, z))
    if body:
        text(body, (0, -.23 * s, -.22 * s), min(.24, 1.5 / max(3, len(body))) * s, (.45, .03, .04)).parent = o
    return o


NAMES = ["ANNA", "TOM", "ROSA", "BEN", "LILY", "MAX", "IVY", "SAM", "NORA", "LEO", "ZOE", "OTTO", "MAE", "JAY", "ELSA", "FINN",
         "RUTH", "KAI", "GUS", "NELL", "PIA", "AMOS", "LOU", "VERA"]


def stocking_line(p, q, rng, count=9, sag=.6, names=True, name="sline"):
    """A string across a room with named stockings pegged on it (Mrs. Holloway's ceiling)."""
    o = wire(p, q, sag, name)
    g = Geo()
    P0, Q0 = np.array(p, float), np.array(q, float)
    for k in range(count):
        t = (k + .5) / count
        at = P0 + (Q0 - P0) * t - np.array((0, 0, sag * 4 * t * (1 - t)))
        col = FAIR[rng.randrange(len(FAIR))]
        stocking_geo(g, (at[0], at[1], at[2] - .1), col, .62, stripes=rng.random() < .6)
        g.box((.08, .1, .25), (at[0] - .1, at[1], at[2] - .02), mat(WOOD, "wood"))
    s = put(g, name + "s", (0, 0, 0))
    if names:
        for k in range(0, count, 2):
            t = (k + .5) / count
            at = P0 + (Q0 - P0) * t - np.array((0, 0, sag * 4 * t * (1 - t)))
            text(rng.choice(NAMES), (at[0], at[1] - .16, at[2] - .24), .11, (.4, .03, .03))
    return o, s


def bunk_bed(x, y, rng, col=(.75, .30, .05), rot=0.0, name="bunk"):
    """Bunk bed along x (head at -x): made-up lower bed, bare slats above (no mattress), flower-painted ladder at +x."""
    g, w, wd = Geo(), mat((.70, .55, .36), "wood"), mat((.55, .40, .24), "wood")
    L, W, H = 7.6, 3.6, 7.6
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.rbox((.34, .34, H), (sx * L / 2, sy * W / 2, H / 2), w, .06)
            g.ball(.24, (sx * L / 2, sy * W / 2, H + .05), w, seg=10)
    for zz in (.55, 4.7):
        for sy in (-1, 1):
            g.rbox((L, .2, .55 if zz > 1 else .4), (0, sy * W / 2, zz), wd, .05)
        for sx in (-1, 1):
            g.rbox((.2, W, .55), (sx * L / 2, 0, zz), wd, .05)
    for sx in (-1, 1):   # head and foot boards
        g.rbox((.12, W - .3, 1.6), (sx * (L / 2 - .02), 0, 2.2), w, .04)
        g.rbox((.12, W - .3, 1.3), (sx * (L / 2 - .02), 0, 6.3), w, .04)
    g.rbox((L * .6, .14, .25), (-L * .15, -W / 2, 6.6), w, .05)   # guard rail
    for k in range(3):
        g.rbox((.14, .14, 1.8), (-L * .45 + k * L * .3, -W / 2, 5.7), w, .03)
    for k in range(12):   # bare slats up top
        g.rbox((.42, W - .2, .1), (-L / 2 + .45 + k * (L - .9) / 11, 0, 4.98), mat((.62, .48, .30), "wood"), .03)
    g.rbox((L - .3, W - .2, .5), (0, 0, .95), mat(WHITE, "cloth"), .2)   # lower mattress + duvet (top at seat height)
    c2 = light(col, .3)
    for i in range(5):
        for j in range(4):
            g.rbox((1.02, .86, .22), (-L / 2 + 2.3 + i * .98, -W / 2 + .45 + j * .9, 1.28), mat(col if (i + j) % 2 else c2, "cloth"), .1)
    g.ball(1.0, (-L / 2 + .95, 0, 1.4), mat((.8, .82, .86), "cloth"), scale=(.62, 1.1, .3), seg=16)
    lx, ly = L / 2 + .55, -W / 2 + .7   # ladder, leaning a little
    for sy in (-.55, .55):
        g.rbox((.18, .18, 6.4), (lx + .25, ly + sy, 3.1), w, .04, r=(0, -.08, 0))
    fl = [(.95, .35, .55), (.95, .78, .2), (.55, .35, .9), (.3, .7, .95)]
    for k in range(6):
        zz = .8 + k * .95
        g.rbox((.14, 1.1, .14), (lx + .25 - zz * .08 + .25, ly, zz), w, .03)
        for sy in (-.55, .55):   # painted flowers on the rails
            c = fl[(k + (sy > 0)) % 4]
            fx = lx + .25 - (zz + .45) * .08 + .25 - .1
            for a in range(5):
                g.ball(.06, (fx - .02, ly + sy + .09 * math.cos(a * 1.26), zz + .45 + .09 * math.sin(a * 1.26)), mat(c), scale=(.4, 1, 1), seg=6)
            g.ball(.04, (fx - .04, ly + sy, zz + .45), mat((.95, .85, .2)), seg=6)
    return put(g, name, (x, y, 0), rot)


def drawing_geo(g, at, s=1.0, tilt=0.0, k=0):
    """Crayon drawing on paper (facing -y): girl in a yellow coat holding hands with a boy in an orange hoodie under a big tree."""
    x, y, z = at
    R = (0, tilt, 0)
    def P(pts, col, d=.006, dy=-.012):
        g.poly([(px * s, pz * s) for px, pz in pts], d, mat(col), at=(x, y + dy, z), r=R)
    g.box((1.7 * s, .012, 1.25 * s), (x, y, z), mat((.88, .86, .80), "cloth"), r=R)
    P([(.82, -.6), (-.82, -.6), (-.82, -.5), (.82, -.5)][::-1], (.15, .55, .12))
    P([(.42, -.5), (.52, -.5), (.52, -.05), (.42, -.05)], (.35, .18, .06))
    P([(.18, -.1), (.76, -.1), (.47, .5)], (.08, .45, .1), dy=-.016)
    g.ball(.07 * s, (x + .47 * s, y - .02, z + .52 * s), mat((1, .78, .1), glow=1.5), seg=6)
    # boy (taller, orange) and girl (smaller, yellow), side by side holding hands
    P([(-.18, -.5), (-.02, -.5), (-.02, -.08), (-.18, -.08)], (.95, .4, .05))
    g.ball(.1 * s, (x - .1 * s, y - .02, z + .02 * s), mat((.9, .66, .5)), scale=(1, .2, 1), seg=10)
    P([(-.2, .06), (0, .06), (-.02, .13), (-.18, .13)], (.35, .16, .05), dy=-.02)
    P([(-.56, -.5), (-.34, -.5), (-.42, -.2), (-.48, -.2)], (1, .82, .08))
    g.ball(.085 * s, (x - .45 * s, y - .02, z - .12 * s), mat((.9, .66, .5)), scale=(1, .2, 1), seg=10)
    g.ball(.03 * s, (x - .39 * s, y - .025, z - .06 * s), mat((.85, .05, .05)), scale=(1, .3, 1), seg=6)
    g.tube([(x - .38 * s, y - .02, z - .3 * s), (x - .28 * s, y - .02, z - .26 * s), (x - .18 * s, y - .02, z - .27 * s)], .012 * s, mat((.9, .66, .5)), seg=5)
    for hx, hz in ((-.68, .32), (.7, -.35)):   # crayon hearts
        g.ball(.05 * s, (x + (hx - .03) * s, y - .02, z + hz * s), mat((.85, .05, .1)), scale=(1, .2, 1), seg=6)
        g.ball(.05 * s, (x + (hx + .03) * s, y - .02, z + hz * s), mat((.85, .05, .1)), scale=(1, .2, 1), seg=6)
        g.ball(.04 * s, (x + hx * s, y - .02, z + (hz - .05) * s), mat((.85, .05, .1)), scale=(1, .2, 1), seg=6)


def drawing(x, y, z, s=1.0, tilt=0.0, body="ME AND MILO", rot=0.0, name="drawing"):
    g = Geo()
    drawing_geo(g, (0, 0, 0), s, tilt)
    o = put(g, name, (x, y, z), rot)
    if body:
        text(body, (0, -.03, .44 * s), .13 * s, (.30, .08, .55)).parent = o
    return o


def mitten_geo(g, at, col=(.95, .75, .08), s=1.0, r=(0, 0, 0)):
    kn = mat(col, "knit")
    g.rbox((.5 * s, .2 * s, .6 * s), (at[0], at[1], at[2] + .3 * s), kn, .2 * s, r=r)
    g.rbox((.18 * s, .17 * s, .3 * s), (at[0] + .3 * s, at[1], at[2] + .32 * s), kn, .08 * s, r=(r[0], r[1] - .5, r[2]))
    g.rbox((.54 * s, .22 * s, .14 * s), (at[0], at[1], at[2] + .05 * s), mat((.7, .05, .05), "knit"), .06 * s, r=r)


def mitten(x, y, z, s=1.0, lying=True, name="mitten"):
    g = Geo()
    mitten_geo(g, (0, 0, 0), s=s)
    o = put(g, name, (x, y, z + (.1 * s if lying else 0)))
    if lying:
        o.rotation_euler = (1.45, 0, .5)
    return o


def star_light(x, y, z, glow=6.0, s=1.0, name="starlight"):
    """Small yellow plastic star night light on a round foot, with a pink cord."""
    g = Geo()
    g.poly([(px * s, pz * s + .55 * s) for px, pz in _star_pts(.42, .45)][::-1], .16 * s, mat((1, .82, .2), glow=glow), at=(0, -.08 * s, 0))
    g.cyl(.25 * s, .12 * s, (0, 0, .06 * s), mat((.95, .6, .7)))
    g.cyl(.05 * s, .2 * s, (0, 0, .2 * s), mat((.95, .6, .7)))
    g.tube([(0, .2 * s, .06 * s), (.2 * s, .6 * s, .02), (.6 * s, .8 * s, .02)], .02 * s, mat((.95, .5, .65)), seg=5)
    return put(g, name, (x, y, z))


def closet(x, y, wall=(.62, .70, .78), opened=False, taped=True, rng=None, name="closet"):
    """Small built-in corner closet with flowers painted on its door at kid height. Closed: thick tape and a
    note 'DONT OPEN'. Open: a little girl's corner (yellow raincoat, red boots, star night light, drawings)."""
    rng = rng or random.Random(4)
    g, wm = Geo(), mat(light(wall, .25), "wood")
    W, D, H = 4.2, 2.6, 7.4
    g.rbox((.25, D, H), (-W / 2, D / 2, H / 2), wm, .04)
    g.rbox((.25, D, H), (W / 2, D / 2, H / 2), wm, .04)
    g.rbox((W + .3, D, .3), (0, D / 2, H), wm, .05)
    g.rbox((W + .6, .3, .5), (0, -.05, H + .35), wm, .05)
    g.box((W - .2, .1, H - .1), (0, D - .05, H / 2), mat(dark(wall, .55), "cloth"))
    g.box((W - .2, D - .2, .06), (0, D / 2, .04), mat((.30, .17, .08), "wood"))
    dw, dh = W - .4, H - .4
    def door_geo(dg, ox, oy):
        dg.rbox((dw, .14, dh), (ox + dw / 2, oy, dh / 2 + .1), mat(light(wall, .4), "wood"), .04)
        for k, (fx, fz) in enumerate(((.7, 1.4), (1.5, 2.1), (2.6, 1.6), (3.2, 2.5), (1.1, 2.9))):
            c = [(.95, .35, .55), (.95, .78, .2), (.55, .35, .9), (.3, .7, .95)][k % 4]
            dg.tube([(ox + fx, oy - .08, .2), (ox + fx + .05, oy - .08, fz - .3)], .025, mat((.15, .55, .15)), seg=5)
            for a in range(5):
                dg.ball(.12, (ox + fx + .05 + .14 * math.cos(a * 1.26), oy - .09, fz + .14 * math.sin(a * 1.26)), mat(c), scale=(1, .3, 1), seg=8)
            dg.ball(.08, (ox + fx + .05, oy - .1, fz), mat((.95, .85, .2)), scale=(1, .3, 1), seg=6)
        dg.ball(.12, (ox + dw - .3, oy - .12, 3.4), mat(BRASS, "metal"), seg=10)
    if not opened:
        door_geo(g, -dw / 2, -.05)
        if taped:
            tp = mat((.70, .62, .42), "cloth")
            for k, zz in enumerate((1.4, 2.9, 4.4, 5.9)):
                g.box((.9, .03, .32), (dw / 2 - .05, -.14, zz), tp, r=(0, .08 * (k % 2 - .5), 0))
            for k in range(3):
                g.box((dw - .5, .03, .28), (0, -.15, 2.2 + k * 1.6), tp, r=(0, .35 * (k - 1), 0))
            g.box((1.5, .02, 1.1), (-.2, -.17, 4.4), mat((.9, .9, .86), "cloth"), r=(0, .05, 0))
    else:
        dg = Geo()
        door_geo(dg, 0, 0)
        d = put(dg, name + "door", (-dw / 2, -.05, 0), -1.95)
        # inside: hook rail, a small yellow raincoat on a hanger, red boots, shelf with the star night light
        g.cyl(.06, W - .5, (0, D - .6, H - 1.3), mat(STEEL, "metal"), r=(0, 1.57, 0))
        y0, yc = mat((1, .80, .06), "leather"), D - .62
        g.torus(.12, .025, (0, yc, H - 1.25), mat(STEEL, "metal"), r=(1.57, 0, 0), seg=10)
        g.tube([(-.55, yc, 5.55), (0, yc, 5.95), (.55, yc, 5.55)], .04, mat(WOOD, "wood"), seg=6)
        g.zloft([(3.6, .62, .26, 0, yc), (4.2, .56, .25, 0, yc), (5.0, .5, .24, 0, yc), (5.45, .55, .22, 0, yc), (5.6, .3, .16, 0, yc)], y0, e=2.6, seg=24)
        g.zloft([(3.58, .64, .28, 0, yc), (3.72, .64, .28, 0, yc)], mat((.9, .68, .04), "leather"), e=2.6, seg=24)
        for sx in (-1, 1):
            g.tube([(sx * .5, yc - .02, 5.45), (sx * .66, yc - .04, 4.9), (sx * .62, yc - .06, 4.2)], [.16, .14, .13], y0, seg=8)
            g.rbox((.32, .08, .22), (sx * .3, yc - .26, 4.1), mat((.9, .68, .04), "leather"), .04)
        g.ball(.32, (0, yc + .12, 5.55), y0, scale=(1, .6, .7), seg=12)
        for k in range(4):
            g.ball(.05, (0, yc - .27, 3.9 + k * .4), mat((.15, .35, .7)), seg=6)
        for sx in (-.22, .22):
            g.rbox((.32, .55, .6), (-1.2 + sx, .9, .3), mat((.7, .04, .05), "leather"), .12)
            g.rbox((.34, .7, .22), (-1.2 + sx, .8, .11), mat((.7, .04, .05), "leather"), .1)
        g.rbox((W - .5, 1.4, .12), (0, D - .8, 1.9), wm, .03)
        DR = ((-1.25, 4.7, .06), (1.25, 4.9, -.08), (-1.3, 3.1, -.05), (1.3, 3.3, .07), (1.25, 6.4, 0))
        for k, (dx, dz, t) in enumerate(DR):
            drawing_geo(g, (dx, D - .2, dz), .85, t)
            g.box((.25, .02, .12), (dx, D - .23, dz + .55), mat((.7, .62, .42), "cloth"))
        d.parent = None
        o = put(g, name, (x, y, 0))
        d.location = (x - dw / 2, y - .05, 0)
        for dx, dz, t in DR:
            tx = text("ME AND MILO", (dx, D - .24, dz + .37), .11, (.30, .08, .55))
            tx.rotation_euler = (math.pi / 2, -t, 0)
            tx.parent = o
        return o
    o = put(g, name, (x, y, 0))
    if not opened and taped:
        text("DONT", (-.2, -.2, 4.62), .32, (.08, .05, .3)).parent = o
        text("OPEN", (-.2, -.2, 4.2), .32, (.08, .05, .3)).parent = o
    return o


def basket(x, y, body="MOVED AWAY", name="basket"):
    """Wicker basket with a paper label, stockings sticking out."""
    g, wk = Geo(), mat((.55, .36, .14), "wood")
    for k in range(7):
        g.zloft([(k * .22, 1.0 + k * .04, .75 + k * .03), (k * .22 + .2, 1.02 + k * .04, .77 + k * .03)], mat(dark((.55, .36, .14), .8 + .2 * (k % 2)), "wood"), e=3, seg=24)
    g.torus(1.0, .08, (0, 0, 1.55), wk, sc=(1.3, 1.03), seg=24)
    for k, c in enumerate(FAIR[:4]):
        stocking_geo(g, (-.6 + k * .4, .1 - .1 * (k % 2), 2.1 + .1 * (k % 2)), c, .55, stripes=False)
    g.box((1.4, .03, .5), (0, -.85, .8), mat((.88, .86, .8), "cloth"))
    o = put(g, name, (x, y, 0))
    text(body, (0, -.88, .8), .16, (.08, .05, .05)).parent = o
    return o


def yarn_shelf(x, y, rng, w=5.0, h=8.6, rot=0.0, name="yarn"):
    """Shelf full of yarn balls in every colour, a few with needles stuck in."""
    g, wd = Geo(), mat(WOOD, "wood")
    for sx in (-1, 1):
        g.rbox((.22, 1.6, h), (sx * w / 2, 0, h / 2), wd, .04)
    g.box((w, .1, h), (0, .75, h / 2), mat(dark(WOOD, .55), "wood"))
    cols = [(.75, .1, .1), (.95, .7, .1), (.1, .4, .75), (.2, .6, .25), (.85, .45, .65), (.9, .9, .85), (.5, .25, .6), (.95, .45, .1)]
    for j in range(5):
        zz = .2 + j * h / 5
        g.rbox((w, 1.6, .16), (0, 0, zz), wd, .03)
        n = int(w / .62)
        for k in range(n):
            r = rng.uniform(.24, .3)
            cx = -w / 2 + .4 + k * (w - .8) / (n - 1)
            c = rng.choice(cols)
            g.ball(r, (cx, rng.uniform(-.2, .2), zz + .08 + r), mat(c, "knit"), seg=12)
            g.torus(r * .9, .03, (cx, -.05, zz + .08 + r), mat(dark(c, .8), "knit"), r=(rng.uniform(0, 3), .6, 0), seg=14)
            if rng.random() < .15:
                g.tube([(cx - .1, -.1, zz + .3), (cx + .4, -.4, zz + 1.0)], .025, mat((.85, .8, .7)), seg=5)
    return put(g, name, (x, y, 0), rot)


def rocking_chair(x, y, rot=0.0, col=(.32, .16, .07), name="rocker"):
    g, w = Geo(), mat(col, "wood")
    for sx in (-1, 1):
        g.torus(3.0, .1, (sx * .95, 0, 3.0), w, r=(1.57, 0, 1.57), arc=(245, 295), seg=20)
        g.rbox((.16, .16, 1.0), (sx * .95, -.6, .6), w, .04)
        g.rbox((.16, .16, 3.8), (sx * .95, .75, 1.9), w, .04, r=(-.12, 0, 0))
        g.rbox((.16, 1.6, .14), (sx * 1.0, -.05, 2.0), w, .04)
    g.rbox((2.1, 1.7, .2), (0, 0, 1.05), w, .06)
    for k in range(5):
        g.rbox((.16, .1, 2.6), (-.7 + k * .35, .85, 2.5), w, .03, r=(-.12, 0, 0))
    g.rbox((2.1, .2, .3), (0, 1.05, 3.8), w, .05, r=(-.12, 0, 0))
    g.rbox((1.8, 1.5, .25), (0, -.05, 1.25), mat((.6, .1, .1), "plaid"), .1)
    return put(g, name, (x, y, 0), rot)


def present(g, at, col, s=1.0, rib=(.85, .7, .2)):
    q = np.array(at, float)
    g.rbox((s, s * .8, s * .7), (q[0], q[1], q[2] + s * .35), mat(col), .04)
    g.box((s * 1.02, .1 * s, s * .72), (q[0], q[1], q[2] + s * .35), mat(rib))
    g.box((.1 * s, s * .82, s * .72), (q[0], q[1], q[2] + s * .35), mat(rib))
    g.torus(.12 * s, .04 * s, (q[0] - .1 * s, q[1], q[2] + s * .75), mat(rib), r=(1.57, 0, .5), seg=10)
    g.torus(.12 * s, .04 * s, (q[0] + .1 * s, q[1], q[2] + s * .75), mat(rib), r=(1.57, 0, -.5), seg=10)


def presents(x, y, rng, count=6, name="presents"):
    g = Geo()
    for k in range(count):
        a = k * 2.3
        present(g, (math.cos(a) * (1 + .3 * k), math.sin(a) * .8, 0), FAIR[k % 5], rng.uniform(.8, 1.3))
    return put(g, name, (x, y, 0))


# ---------------------------------------------------------------- things in a hand (sets.held: "holds": name). Up = +z like a cup.
def _h_needles(g):
    for sx in (-1, 1):
        g.tube([(sx * .25, 0, -.1), (-sx * .3, -.05, .75)], .025, mat((.85, .80, .70), "plastic"), seg=6)
        g.ball(.06, (sx * .25, 0, -.12), mat((.6, .05, .1)), seg=6)
    g.rbox((.55, .12, .45), (0, -.02, .2), mat((.95, .75, .08), "knit"), .1)
    g.tube([(0, 0, .45), (.15, .1, .6), (.4, .2, .4), (.6, .3, -.3)], .02, mat((.95, .75, .08), "knit"), seg=5)


def _h_drawing(g):
    drawing_geo(g, (0, -.05, .55), .7, 0)


def _h_hose(g):
    gm = mat((.08, .45, .12), "plastic")
    g.tube([(0, .4, -.6), (0, .2, -.2), (0, 0, .1), (0, -.3, .25)], .1, gm, seg=8)
    g.cyl(.12, .5, (0, -.5, .28), mat(BRASS, "metal"), r=(1.57, 0, 0), r2=.07)
    for k in range(7):
        g.ball(.05, (0, -.85 - k * .22, .26 - .02 * k * k), mat((.75, .9, 1.0), "glass"), seg=6)


def _h_shovel(g):
    g.cyl(.07, 4.2, (0, 0, .2), mat(WOOD, "wood"), seg=8)
    g.rbox((.5, .12, .2), (0, 0, 2.3), mat((.1, .1, .1)), .05)
    g.rbox((1.3, .12, 1.5), (0, -.1, -2.4), mat((.75, .15, .1), "metal"), .08, r=(.2, 0, 0))


def _h_flashlight(g):
    g.cyl(.12, 1.0, (0, -.3, 0), mat((.08, .08, .1), "metal"), r=(1.57, 0, 0), seg=12)
    g.cyl(.18, .3, (0, -.9, 0), mat((.08, .08, .1), "metal"), r=(1.57, 0, 0), r2=.13, seg=12)
    g.cyl(.15, .02, (0, -1.06, 0), mat((1, .95, .8), glow=12), r=(1.57, 0, 0), seg=12)


def _h_present(g):
    present(g, (0, 0, -.35), (.6, .03, .05), .9)


def _h_star(g):
    g.poly([(px, pz + .45) for px, pz in _star_pts(.36, .45)][::-1], .14, mat((1, .82, .2), glow=6), at=(0, -.07, 0))
    g.cyl(.2, .1, (0, 0, .05), mat((.95, .6, .7)))


HELD = {"needles": _h_needles, "drawing": _h_drawing, "hose": _h_hose, "shovel": _h_shovel, "flashlight": _h_flashlight,
        "present": _h_present, "star": _h_star}


# ---------------------------------------------------------------- the split town (ep20): summer side, winter side
GRASS = (.10, .42, .08)


def sprinkler(x, y, on=True, rng=None, name="sprinkler"):
    """Little brass lawn sprinkler; on = two glittering arcs of water drops."""
    rng = rng or random.Random(int(x * 7 + y * 3))
    g, br = Geo(), mat(BRASS, "metal")
    g.cyl(.35, .12, (0, 0, .06), mat((.1, .3, .1), "plastic"))
    g.cyl(.08, .7, (0, 0, .4), br, seg=10)
    g.rbox((1.0, .12, .12), (0, 0, .78), br, .05)
    for sx in (-1, 1):
        g.cyl(.07, .14, (sx * .5, 0, .86), br, seg=8)
    if on:
        w = mat((.78, .92, 1.0), glow=1.2)
        for sx in (-1, 1):
            for k in range(22):
                t = (k + 1) / 22
                r = 4.2 * t
                a = sx * (.35 + rng.uniform(-.15, .15))
                g.ball(rng.uniform(.05, .09), (sx * r * math.cos(a), r * math.sin(a) * .6, .9 + 3.2 * t * (1 - t) * 2.2), w, seg=6)
    return put(g, name, (x, y, 0))


def roots(x, y, s=1.0, rng=None, name="roots"):
    """Pale roots that grow out of a figure's feet into the lawn (stand the figure on this spot)."""
    rng = rng or random.Random(int(x * 13 + y))
    g, m = Geo(), mat((.78, .70, .52), "wood")
    for k in range(11):
        a = k * 2 * math.pi / 11 + rng.uniform(-.2, .2)
        sx = -.32 if k % 2 else .32
        L = rng.uniform(1.0, 2.2) * s
        p0 = (sx * s, 0, .25 * s)
        p1 = (sx * s + math.cos(a) * L * .4, math.sin(a) * L * .4, .08)
        p2 = (sx * s + math.cos(a) * L, math.sin(a) * L, .02)
        g.tube([p0, p1, p2], [.11 * s, .07 * s, .03 * s], m, seg=6)
    for sx in (-.32, .32):
        g.zloft([(0, .28 * s, .3 * s, sx * s, 0), (.5 * s, .2 * s, .22 * s, sx * s, 0)], m, e=2.2, seg=12)
    for k in range(40):   # grass growing around the ankles
        a, d = rng.uniform(0, 6.28), rng.uniform(.2, .9) * s
        g.tube([(math.cos(a) * d, math.sin(a) * d, 0), (math.cos(a) * d * 1.05, math.sin(a) * d * 1.05, rng.uniform(.35, .7) * s)], [.035, .005], mat(light(GRASS, .1), "plastic"), seg=4)
    return put(g, name, (x, y, 0))


def grass_tufts(x, y, w=2.0, d=1.2, count=60, h=.6, rng=None, name="tufts"):
    """Blades of long grass (curling over a shoe, edging a lawn)."""
    rng = rng or random.Random(int(x * 5 + y * 11))
    g = Geo()
    for k in range(count):
        px, py = rng.uniform(-w / 2, w / 2), rng.uniform(-d / 2, d / 2)
        hh = rng.uniform(.5, 1.0) * h
        lean = rng.uniform(-.3, .3)
        g.tube([(px, py, 0), (px + lean * .5, py, hh * .6), (px + lean, py - .05, hh)], [.04, .025, .004],
               mat(light(GRASS, rng.uniform(0, .25)), "plastic"), seg=4)
    return put(g, name, (x, y, 0))


def ground_patch(x, y, w, d, col, kind=None, name="patch"):
    """Big flat layer of ground (a snow field, a lawn) laid 2 cm over the set's own ground."""
    g = Geo()
    g.box((w, d, .04), (0, 0, .02), mat(col, "cloth"))
    o = put(g, name, (x, y, 0))
    return o


def guard_booth(x, y, lit=True, name="booth"):
    """Small striped guard booth with a lamp and a window (the line on Main Street)."""
    g = Geo()
    wd, rf = mat((.12, .15, .32), "wood"), mat((.75, .05, .05), "metal")
    g.rbox((3.4, 3.0, .25), (0, 0, .12), mat((.4, .4, .42)), .04)
    for sx in (-1, 1):
        g.rbox((.2, 3.0, 6.4), (sx * 1.6, 0, 3.4), wd, .04)
    g.rbox((3.4, .2, 6.4), (0, 1.4, 3.4), wd, .04)
    g.rbox((3.4, .2, 2.2), (0, -1.4, 1.3), wd, .04)
    g.box((2.8, .05, 2.6), (0, -1.45, 4.0), mat((.55, .75, .95), "glass"))
    g.rbox((4.0, 3.6, .3), (0, 0, 6.75), rf, .08)
    g.rbox((3.0, 2.6, .5), (0, 0, 7.1), rf, .1)
    for k in range(4):
        g.box((3.42, .22, .3), (0, -1.52, .6 + k * .45), mat(((.95, .85, .1), (.05, .05, .05))[k % 2]))
    g.ball(.3, (0, -1.6, 7.0), mat((1, .85, .5), glow=8 if lit else 0), seg=10)
    g.rbox((1.4, .9, .12), (0, -1.1, 2.4), mat(WOOD, "wood"), .03)
    return put(g, name, (x, y, 0))


def ice_cream_cart(x, y, rot=0.0, name="icecart"):
    """Ice cream cart with a striped umbrella and painted cones."""
    g, wh = Geo(), mat((.92, .92, .9))
    g.rbox((4.0, 2.2, 2.4), (0, 0, 2.0), wh, .25)
    g.rbox((4.1, 2.3, .3), (0, 0, 3.3), mat((.95, .45, .65)), .1)
    for sx in (-1.4, 1.4):
        g.cyl(.6, .25, (sx, -1.2, .65), mat(BLACK), r=(1.57, 0, 0), seg=16)
        g.cyl(.25, .27, (sx, -1.22, .65), mat(STEEL, "metal"), r=(1.57, 0, 0), seg=12)
    g.cyl(.06, 5.0, (0, 0, 5.8), mat(STEEL, "metal"))
    for k in range(8):
        a0 = k * 45
        g.torus(.01, .01, (0, 0, 8.3), mat(WHITE))
        g.zloft([(7.6, 2.6, 2.6), (8.3, .2, .2)], mat(((.9, .2, .25), (.95, .95, .9))[k % 2], "cloth"), e=2, seg=24)
        break
    for k, c in enumerate(((.95, .55, .7), (.95, .85, .4), (.55, .35, .2))):
        g.zloft([(2.6, .02, .02), (3.3, .22, .22)], mat((.85, .6, .3)), at=(-1.2 + k * 1.2, -1.15, 0), e=2, seg=10)
        g.ball(.26, (-1.2 + k * 1.2, -1.15, 3.42), mat(c), seg=10)
    return put(g, name, (x, y, 0), rot)


def kiddie_pool(x, y, r=2.4, name="pool"):
    g = Geo()
    g.torus(r, .35, (0, 0, .35), mat((.2, .55, .95)), seg=36)
    g.cyl(r, .5, (0, 0, .25), mat((.2, .55, .95)), seg=36)
    g.cyl(r - .1, .02, (0, 0, .52), mat((.5, .8, 1.0), "glass"), seg=36)
    g.ball(.35, (r * .4, .3, .7), mat((.95, .85, .1)), scale=(1.2, 1, .6), seg=10)
    return put(g, name, (x, y, 0))


def hammock(x, y, rot=0.0, name="hammock"):
    g, w = Geo(), mat(WOOD, "wood")
    for sx in (-1, 1):
        g.rbox((.3, .3, 5.0), (sx * 4.2, 0, 2.5), w, .05)
    pts = [(sx, 0, 3.6 - 1.6 * (1 - (sx / 3.4) ** 2)) for sx in np.linspace(-3.4, 3.4, 12)]
    g.tube(pts, 1, mat((.95, .55, .15), "stripes", (.9, .9, .85)), flat=(.9, .06), ref=(0, 1, 0))
    for sx in (-1, 1):
        g.tube([(sx * 3.4, 0, 3.6), (sx * 4.1, 0, 4.4)], .03, mat(WHITE), seg=5)
    return put(g, name, (x, y, 0), rot)


def hose_coil(x, y, z=0.0, name="hose"):
    g, gm = Geo(), mat((.08, .45, .12), "plastic")
    for k in range(4):
        g.torus(.7 - k * .05, .08, (0, 0, .1 + k * .14), gm, seg=24)
    g.tube([(.7, 0, .2), (1.6, -.6, .08), (3.0, -.4, .08), (4.2, -1.0, .08)], .08, gm, seg=6)
    return put(g, name, (x, y, z))


def water_tower(x, y, s=1.0, text_="", name="wtower"):
    g, st = Geo(), mat((.70, .72, .75), "metal")
    for a in range(4):
        c, sn = math.cos(a * 1.57 + .78), math.sin(a * 1.57 + .78)
        g.tube([(c * 4.2 * s, sn * 4.2 * s, 0), (c * 3.2 * s, sn * 3.2 * s, 18 * s)], .3 * s, st, seg=8)
    for zz in (6, 12):
        g.torus(3.75 * s - zz * .055 * s, .12 * s, (0, 0, zz * s), st, seg=24)
    g.zloft([(18 * s, 4.6 * s, 4.6 * s), (24 * s, 4.6 * s, 4.6 * s), (26 * s, 3.0 * s, 3.0 * s), (27 * s, .3 * s, .3 * s)], mat((.82, .84, .86), "metal"), e=2, seg=32)
    g.torus(4.7 * s, .15 * s, (0, 0, 18.4 * s), st, seg=32)
    return put(g, name, (x, y, 0))


# ---------------------------------------------------------------- the snoring hill (ep21)
SKIN_G = (.80, .55, .42)


def _dome_z(x, y, rx, ry, rz):
    q = 1 - (x / rx) ** 2 - (y / ry) ** 2
    return rz * math.sqrt(q) if q > 0 else 0.0


def giant_face(x, y, rx=110.0, ry=80.0, rz=38.0, snow=1.0, rng=None, name="giant"):
    """A sleeping giant's face lying in the ground, looking up (+z): forehead towards +y, chin towards -y.
    snow = 1: a smooth snowy hill (the face cannot be read); snow < 1: the snow has melted to patches and the
    face shows: closed eyes with lashes, brows, a big nose whose nostrils are the Twin Ponds, lips, a beard of pines."""
    rng = rng or random.Random(21)
    g = Geo()
    skin, sn = mat(SKIN_G, "skin"), mat(SNOW, "cloth")
    g.ball(1.0, (0, 0, 0), sn if snow >= 1 else skin, scale=(rx, ry, rz), seg=48)
    if snow >= 1:
        for k in range(40):
            a, d = rng.uniform(0, 6.28), rng.uniform(.1, .85)
            px, py = math.cos(a) * d * rx, math.sin(a) * d * ry
            g.ball(rng.uniform(4, 9), (px, py, _dome_z(px, py, rx, ry, rz) - 1.5), sn, scale=(1.6, 1.2, .35), seg=12)
        return put(g, name, (x, y, 0))
    dz = lambda px, py, up=0.0: _dome_z(px, py, rx, ry, rz) + up
    ex, ey = .30 * rx, .12 * ry
    for sx in (-1, 1):   # closed eyes: lid bulge, lash line, brow
        cx = sx * ex
        g.ball(1.0, (cx, ey, dz(cx, ey, -1.5)), skin, scale=(.16 * rx, .09 * ry, 3.2), seg=24)
        g.tube([(cx - .14 * rx + .28 * rx * t, ey - .05 * ry - .03 * ry * math.sin(math.pi * t), dz(cx - .14 * rx + .28 * rx * t, ey - .05 * ry, 1.6)) for t in np.linspace(0, 1, 9)],
               .7, mat((.10, .05, .03), "hair"), seg=6)
        for k in range(9):
            t = (k + .5) / 9
            px = cx - .13 * rx + .26 * rx * t
            g.tube([(px, ey - .06 * ry, dz(px, ey - .06 * ry, 1.4)), (px + sx * .6, ey - .10 * ry, dz(px, ey - .1 * ry, 1.2))], .25, mat((.10, .05, .03), "hair"), seg=5)
        g.tube([(cx - .16 * rx + .32 * rx * t, ey + .16 * ry + .03 * ry * math.sin(math.pi * t), dz(cx - .16 * rx + .32 * rx * t, ey + .16 * ry, 1.8)) for t in np.linspace(0, 1, 9)],
               [1.6, 2.1, 2.3, 2.3, 2.2, 2.0, 1.7, 1.4, 1.0], mat((.32, .2, .12), "hair"), seg=8)
    ny = -.12 * ry   # nose: a ridge down the middle ending in a big tip with two nostrils (the Twin Ponds)
    g.ball(1.0, (0, ny + .05 * ry, dz(0, ny, 0) - 2), skin, scale=(.09 * rx, .22 * ry, 9), seg=24)
    g.ball(1.0, (0, ny - .12 * ry, dz(0, ny - .12 * ry, 3)), skin, scale=(.13 * rx, .1 * ry, 7), seg=24)
    for sx in (-1, 1):
        g.ball(1.0, (sx * .1 * rx, ny - .15 * ry, dz(sx * .1 * rx, ny - .15 * ry, 2)), skin, scale=(.07 * rx, .06 * ry, 5), seg=18)
    my = -.42 * ry   # lips, a slight smile
    lip = mat((.66, .30, .26), "skin")
    g.tube([(-.2 * rx + .4 * rx * t, my + .02 * ry * math.sin(math.pi * t), dz(-.2 * rx + .4 * rx * t, my, 1.2)) for t in np.linspace(0, 1, 13)],
           [1.2, 2.2, 2.8, 3.0, 3.0, 2.8, 2.6, 2.8, 3.0, 3.0, 2.8, 2.2, 1.2], lip, seg=10)
    g.tube([(-.18 * rx + .36 * rx * t, my - .03 * ry - .03 * ry * math.sin(math.pi * t), dz(-.18 * rx + .36 * rx * t, my - .03 * ry, 1.0)) for t in np.linspace(0, 1, 11)],
           [1.0, 2.0, 2.8, 3.2, 3.4, 3.4, 3.2, 2.8, 2.0, 1.0, .8], lip, seg=10)
    for sx in (-1, 1):   # cheeks blush, ears at the sides
        g.ball(1.0, (sx * .5 * rx, -.2 * ry, dz(sx * .5 * rx, -.2 * ry, -2)), mat((.86, .5, .42), "skin"), scale=(.14 * rx, .14 * ry, 4), seg=18)
        g.ball(1.0, (sx * .97 * rx, .05 * ry, 6), skin, scale=(.08 * rx, .16 * ry, 10), seg=18)
    for k in range(int(140 * snow) + 20):   # what is left of the snow: patches in the hollows and on the forehead
        a, d = rng.uniform(0, 6.28), rng.uniform(.3, .97)
        px, py = math.cos(a) * d * rx, math.sin(a) * d * ry
        if abs(px) < .45 * rx and -.5 * ry < py < .25 * ry:
            continue
        g.ball(rng.uniform(2.5, 6), (px, py, dz(px, py, -1.2)), sn, scale=(1.5, 1.1, .3), seg=10)
    for k in range(70):   # hair: dark pines along the top of the forehead
        a = rng.uniform(.25, 2.9)
        px, py = math.cos(a) * .86 * rx * rng.uniform(.95, 1.05), math.sin(a) * .9 * ry
        g.zloft([(0, 1.6, 1.6), (6, .1, .1)], mat((.04, .16, .06), "plastic"), at=(px, py, dz(px, py * .97, -1)), e=2, seg=8)
    return put(g, name, (x, y, 0))


def giant_eye(x, y, s=1.0, look=(0, -1, .25), name="geye"):
    """A gigantic open eye in cracked snow: white, brown iris, dark pupil, a wet shine, lids and lashes."""
    g = Geo()
    L = np.array(look, float); L /= np.linalg.norm(L)
    R = 10 * s
    g.ball(R, (0, 0, R * .2), mat((.92, .9, .86), "plastic"), scale=(1.25, .9, .75), seg=36)
    c = np.array((0, 0, R * .2)) + L * np.array((R * 1.2, R * .86, R * .72))
    g.ball(R * .42, tuple(c), mat((.38, .2, .07), "plastic"), scale=(1, .25, 1), r=(0, 0, 0), seg=28)
    g.ball(R * .2, tuple(c + L * .2), mat((.01, .01, .012), "plastic"), scale=(1, .25, 1), seg=20)
    g.ball(R * .07, tuple(c + L * .35 + np.array((-R * .12, 0, R * .15))), mat((1, 1, 1), glow=4), seg=10)
    sk = mat(SKIN_G, "skin")
    for sz in (1, -1):   # lids
        g.ball(1.0, (0, R * .05, R * .2 + sz * R * .78), sk, scale=(R * 1.45, R * 1.0, R * .32), seg=28)
    for k in range(13):
        t = (k + .5) / 13
        px = -R * 1.2 + 2.4 * R * t
        g.tube([(px, -R * .55, R * .2 + R * .55 * (1 - (2 * t - 1) ** 2) * .5 + R * .45), (px * 1.1, -R * 1.1, R * 1.4)], [.5 * s, .1 * s], mat((.08, .04, .02), "hair"), seg=5)
    rng = random.Random(7)
    for k in range(50):   # broken snow crust around it
        a = k * 2 * math.pi / 50
        d = R * rng.uniform(1.5, 2.3)
        sz = rng.uniform(1.5, 3.5) * s
        g.rbox((sz * 1.4, sz, sz * .7), (d * math.cos(a) * 1.2, d * math.sin(a) * .8, rng.uniform(-.5, 1.5) * s), mat(SNOW, "cloth"), .3 * s, r=(rng.uniform(-.5, .5), rng.uniform(-.5, .5), a), seg=1)
    return put(g, name, (x, y, 0))


def snow_machine(x, y, on=True, rng=None, name="snowmachine"):
    """Old rusty snow machine behind the church bell: boiler, brass pipes into the roof, fan, gauges, red lever.
    on: lever up (ON) and snow blasting up through the roof; off: lever down, quiet."""
    rng = rng or random.Random(3)
    g = Geo()
    rust, br, ir = mat((.42, .20, .09), "metal"), mat(BRASS, "metal"), mat((.18, .18, .2), "metal")
    g.rbox((7.0, 4.0, .5), (0, 0, .25), ir, .08)
    g.zloft([(.5, 2.4, 1.8), (5.8, 2.4, 1.8), (6.6, 1.6, 1.2)], rust, at=(-1.2, .6, 0), e=2.2, seg=28)
    for zz in (1.4, 3.0, 4.6):
        g.torus(2.42, .1, (-1.2, .6, zz), ir, sc=(1, .75), seg=28)
    for k in range(3):   # pipes up into the roof
        px = -2.6 + k * 1.4
        g.tube([(px, .6, 6.2), (px, .8, 8.0), (px + .2, .8, 11.5)], .32, br, seg=12)
        g.torus(.4, .08, (px, .8, 8.0), ir, seg=12)
    g.cyl(1.6, .5, (2.4, -.6, 4.8), ir, r=(1.57, 0, 0), seg=24)   # big fan housing
    for k in range(6):
        a = k * 1.047
        g.rbox((1.4, .08, .4), (2.4 + .7 * math.cos(a), -.9, 4.8 + .7 * math.sin(a)), mat((.6, .6, .62), "metal"), .05, r=(0, -a, 0))
    g.ball(.25, (2.4, -.95, 4.8), br, seg=10)
    for k, (gx, gz) in enumerate(((-2.0, 3.6), (-.6, 3.9), (.6, 3.4))):   # gauges
        g.cyl(.42, .15, (gx, -1.25, gz), br, r=(1.57, 0, 0), seg=18)
        g.cyl(.35, .05, (gx, -1.35, gz), mat((.9, .88, .8)), r=(1.57, 0, 0), seg=18)
        g.box((.04, .02, .3), (gx + .05, -1.4, gz + .1), mat((.7, .05, .05)), r=(0, .6 - k * .5, 0))
    g.rbox((1.2, .5, 1.6), (2.6, -1.6, 1.6), ir, .08)
    lev = (0, -.6, .6) if on else (0, -1.4, -.4)   # the lever: up = ON, pulled down = OFF
    g.tube([(2.6, -1.9, 2.0), (2.6 + lev[0], -1.9 + lev[1], 2.0 + 1.6 + lev[2] * 1.4)], .1, mat((.75, .04, .04), "metal"), seg=8)
    g.ball(.28, (2.6 + lev[0], -1.9 + lev[1], 2.0 + 1.6 + lev[2] * 1.4), mat((.75, .04, .04), "plastic"), seg=12)
    if on:
        for k in range(140):   # snow blasting up through the hole in the roof
            t = rng.random()
            g.ball(rng.uniform(.06, .14), (-1.2 + rng.gauss(0, .6 + t * 1.2), .8 + rng.gauss(0, .5 + t), 8 + t * 14), mat(SNOW, "cloth", glow=.4), seg=5)
    o = put(g, name, (x, y, 0))
    return o


def church_bell(x, y, z, s=1.0, name="bell"):
    g, br = Geo(), mat((.62, .42, .14), "metal")
    g.zloft([(-3.6 * s, 2.4 * s, 2.4 * s), (-3.2 * s, 2.3 * s, 2.3 * s), (-2.4 * s, 1.75 * s, 1.75 * s), (-.6 * s, 1.35 * s, 1.35 * s), (0, 1.1 * s, 1.1 * s), (.3 * s, .6 * s, .6 * s)], br, e=2, seg=36)
    g.torus(2.35 * s, .14 * s, (0, 0, -3.5 * s), br, seg=36)
    g.ball(.45 * s, (0, 0, -3.3 * s), mat((.3, .2, .1), "metal"), seg=12)
    g.rbox((5.5 * s, .7 * s, .7 * s), (0, 0, .6 * s), mat(DWOOD, "wood"), .1)
    return put(g, name, (x, y, z))


def spiral_stairs(x, y, h=16.0, r=3.4, name="stairs"):
    g, w = Geo(), mat((.38, .22, .10), "wood")
    g.cyl(.45, h, (0, 0, h / 2), mat((.30, .17, .08), "wood"), seg=14)
    n = int(h / .55)
    for k in range(n):
        a = k * .42
        g.rbox((r, 1.1, .2), (math.cos(a) * r / 2, math.sin(a) * r / 2, .3 + k * .55), w, .04, r=(0, 0, a))
        g.cyl(.06, 2.6, (math.cos(a) * r, math.sin(a) * r, 1.6 + k * .55), mat(DWOOD, "wood"), seg=6)
    g.tube([(math.cos(k * .42) * r, math.sin(k * .42) * r, 2.9 + k * .55) for k in range(n)], .08, mat(DWOOD, "wood"), seg=6)
    return put(g, name, (x, y, 0))


def snowplow(x, y, rot=0.0, name="plow"):
    """Old orange snowplow truck with a big yellow blade and a flashing light on top."""
    g, o, bl = Geo(), mat((.85, .38, .04)), mat((.9, .75, .05), "metal")
    g.rbox((11.0, 4.6, 3.0), (0, 0, 3.0), o, .3)
    g.rbox((4.4, 4.4, .5), (-2.6, 0, 4.6), o, .1)   # cab: floor, pillars, roof; open glass so the driver shows
    for sx in (-4.6, -.6):
        for sy in (-2.0, 2.0):
            g.rbox((.3, .3, 3.6), (sx, sy, 6.6), o, .06)
    g.rbox((4.6, 4.6, .45), (-2.6, 0, 8.55), o, .12)
    g.box((3.6, .06, 3.0), (-2.6, -2.2, 6.7), mat((.55, .7, .85), "glass"))
    g.box((.06, 3.6, 3.0), (-4.6, 0, 6.7), mat((.55, .7, .85), "glass"))
    g.rbox((1.6, 1.4, 1.2), (-2.2, 1.0, 5.3), mat((.15, .15, .17), "leather"), .15)
    g.torus(.5, .07, (-3.9, -.4, 6.4), mat((.1, .1, .1)), r=(0, 1.2, 0), seg=16)
    for sx in (-3.6, 3.2):
        for sy in (-1, 1):
            g.cyl(1.25, .9, (sx, sy * 2.25, 1.25), mat(BLACK, "leather"), r=(1.57, 0, 0), seg=20)
            g.cyl(.55, .95, (sx, sy * 2.25, 1.25), mat(STEEL, "metal"), r=(1.57, 0, 0), seg=14)
    g.rings([((-7.8 + .5 * math.sin(t * 3.14) * 0, sy, 1.6 + 1.3 * math.sin(t * 3.14) * 0), np.array([1., 0, 0]), np.array([0, 0, 1.]), .25, 1.6)
             for t, sy in zip(np.linspace(0, 1, 2), (-3.4, 3.4))], bl, e=6, seg=16)
    g.rbox((.6, 6.8, 2.8), (-7.4, 0, 1.7), bl, .15, r=(0, -.25, 0))
    for k in range(5):
        g.box((.2, 6.9, .2), (-7.7, 0, .6 + k * .55), mat((.1, .1, .1)), r=(0, -.25, 0))
    g.ball(.4, (-2.6, 0, 9.0), mat((1, .55, .05), glow=10), seg=12)
    g.rbox((.8, 6.0, .5), (-1.0, 0, 4.7), mat((.1, .1, .1)), .1)
    return put(g, name, (x, y, 0), rot)


def firewood(x, y, w=4.0, h=3.0, name="firewood"):
    g, rng = Geo(), random.Random(int(x * 3 + y))
    for j in range(int(h / .5)):
        for k in range(int(w / .5)):
            g.cyl(.24, 1.6, (-w / 2 + .25 + k * .5 + .25 * (j % 2), 0, .25 + j * .46), mat(rng.choice([(.38, .22, .1), (.45, .28, .14), (.32, .18, .08)]), "wood"), r=(1.57, 0, 0), seg=8)
            g.cyl(.18, .02, (-w / 2 + .25 + k * .5 + .25 * (j % 2), -.81, .25 + j * .46), mat((.72, .55, .32), "wood"), r=(1.57, 0, 0), seg=8)
    g.rbox((w + .4, 1.8, .2), (0, 0, h + .2), mat(SNOW, "cloth"), .1)
    return put(g, name, (x, y, 0))


def icicles(x, y, z, w=6.0, name="icicles"):
    g, rng = Geo(), random.Random(int(x * 9 + y))
    for k in range(int(w / .3)):
        L = rng.uniform(.3, 1.4)
        g.zloft([(-L, .005, .005), (0, .09, .09)], mat((.8, .9, 1.0), "glass"), at=(-w / 2 + k * .3, 0, 0), e=2, seg=6)
    return put(g, name, (x, y, z))


def steam(x, y, z=0.0, r=3.0, count=26, rng=None, name="steam"):
    """Soft, see-through wisps rising from warm water (the Twin Ponds breathing out)."""
    rng = rng or random.Random(int(x + y * 7))
    g, m = Geo(), mat((.9, .92, .95), "glass")
    for k in range(count):
        t = rng.random()
        g.ball(rng.uniform(.3, .6) * (1 + 1.5 * t), (rng.gauss(0, r * .35) * (1 + t), rng.gauss(0, r * .35) * (1 + t), .3 + t * 6), m, scale=(1, 1, .7), seg=10)
    return put(g, name, (x, y, z))


def pond(x, y, r=6.0, name="pond"):
    g, rng = Geo(), random.Random(int(x * 5 + y))
    g.cyl(r, .1, (0, 0, .03), mat((.02, .06, .09), "glass"), seg=40)
    g.cyl(r - .2, .05, (0, 0, .02), mat((.03, .08, .1)), seg=40)
    for k in range(34):
        a = k * 2 * math.pi / 34
        g.ball(rng.uniform(.35, .7), ((r + .2) * math.cos(a), (r + .2) * math.sin(a), .1), mat((.35, .34, .33), "cloth"), scale=(1.3, 1, .6), seg=8)
    for k in range(12):
        a = rng.uniform(0, 6.28)
        g.tube([((r + .5) * math.cos(a), (r + .5) * math.sin(a), 0), ((r + .6) * math.cos(a), (r + .6) * math.sin(a), rng.uniform(1.2, 2.2))], [.06, .02], mat((.55, .5, .3)), seg=4)
    return put(g, name, (x, y, 0))
