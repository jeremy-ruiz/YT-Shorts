"""Models for whole story worlds, part 5: the town of storks (ep32), the town in a bubble (ep33), the rain of lost things (ep34).

Same conventions as worlds.py .. worlds4.py: figure scale, front towards -Y, PIECES maps a piece type to
fn(x, y, z, p, rng) -> objects; sets.py applies "rot". Pieces with moving parts return one root empty, their meshes hang on it.
"""
import math
import random

import bpy
import numpy as np

import figure
import props3d as P
import worlds as W
import worlds2 as W2
import worlds3 as W3
from geo import Geo, mat, rot
from props3d import BLACK, BRASS, DWOOD, STEEL, WHITE, WOOD, put, shared
from worlds2 import GOLD, IRON, PAPER, UP, _light

X1 = np.array([1.0, 0, 0])


def _root(x, y, z):
    o = bpy.data.objects.new("w5root", None)
    bpy.context.collection.objects.link(o)
    o.location = (x, y, z)
    return o


def _hang(o, parent, at=(0, 0, 0), r=(0, 0, 0), s=1.0):
    o.parent, o.location, o.rotation_euler, o.scale = parent, at, r, (s,) * 3
    return o


def _swing(o, axis, mid, amp, sec, phase=0.0, fps=24):
    """Endless soft swing about one axis, in degrees (wings, hanging things)."""
    n = 8
    for k in range(n + 1):
        o.rotation_euler[axis] = math.radians(mid + amp * math.sin(2 * math.pi * k / n))
        o.keyframe_insert("rotation_euler", index=axis, frame=1 + (k / n - phase) * sec * fps)
    from render import all_fcurves
    for fc in all_fcurves(o.animation_data.action):
        fc.modifiers.new("CYCLES")


# ================================================================ ep32: the town where everybody grows younger
FEATHER, INKW, BILL = (.90, .90, .88), (.022, .024, .032), (.86, .22, .025)


def _wing(sx, folded):
    """One wing. Spread: 17 long in x with separate flight feathers; folded: lies along the body."""
    g, wh, bk = Geo(), mat(FEATHER, "cloth"), mat(INKW, "cloth")
    if folded:
        g.ball(1.0, (0, 0, 0), wh, scale=(.55, 3.7, 1.75), r=(.16, 0, 0), seg=22)
        for k in range(9):
            q = k / 8
            g.ball(1.0, (sx * (.12 + .05 * (k % 2)), 1.6 + q * 2.4, -.55 + q * .75), bk, scale=(.16, 2.3 - .5 * q, .30), r=(.30 - .10 * q, 0, 0), seg=10)
        for k in range(12):   # rows of small covering feathers
            g.ball(1.0, (sx * .42, -2.0 + (k % 6) * .8, .35 - .7 * (k // 6)), mat((.80, .81, .82), "cloth"), scale=(.18, .7, .34), r=(.2, 0, 0), seg=8)
        return g
    prof = [(-.6, .3, 1.2), (0, .9, 2.6), (3, .85, 3.5), (7, .62, 3.2), (11, .42, 2.6), (14.5, .2, 1.5)]   # arm of the wing: x, thickness, depth
    g.rings([((sx * a, -.3 - .04 * a, .22 * math.sin(a / 14.5 * math.pi) * 3), np.array([0, 1., 0]), np.array([0, 0, 1.]), d / 2, t / 2) for a, t, d in prof], wh, seg=14)
    for k in range(24):   # flight feathers: white near the body, black at the tips
        q = k / 23
        xx, ang = 1.2 + q * 13.6, q ** 2.2 * 1.35
        ln = 4.6 + 1.6 * math.sin(q * 2.6)
        zz = .66 * math.sin(xx / 14.5 * math.pi) - .05 - .02 * (k % 2)
        g.ball(1.0, (sx * (xx + math.sin(ang) * ln * .5), .7 + math.cos(ang) * ln * .5, zz), bk if k > 5 else wh, scale=(.42, ln * .55, .07), r=(0, 0, -sx * ang), seg=10)
    for k in range(20):
        q = k / 19
        xx = .8 + q * 12.6
        g.ball(1.0, (sx * xx, .55 - .3 * q, .66 * math.sin(xx / 14.5 * math.pi) + .16), mat((.82, .83, .84), "cloth"), scale=(.48, 1.7 - .6 * q, .09), r=(0, 0, -sx * q * .5), seg=9)
    return g


def _bez(a, b, c, d, n=16):
    a, b, c, d = map(np.array, (a, b, c, d))
    return [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d) for t in np.linspace(0, 1, n)]


def _sack(g, at, k=0, s=1.0):
    """White cloth with a sleeping baby in it, hanging from a beak at `at`."""
    x, y, z = at
    wh = mat((.93, .92, .88), "cloth")
    g.tube([(x, y, z + .1), (x, y, z - .5 * s), (x, y, z - 1.0 * s)], [.10, .20, .55 * s], wh, seg=12)
    for a in (-.5, .5):
        g.ball(.32 * s, (x + a * s, y, z + .25), wh, scale=(1.3, .5, .6), r=(0, -a, 0), seg=10)
    g.ball(1.35 * s, (x, y, z - 2.3 * s), wh, scale=(1.0, .85, 1.0), seg=20)
    sk = [(.86, .57, .42), (.62, .35, .21), (.90, .66, .52), (.36, .19, .11)][k % 4]
    g.ball(.62 * s, (x, y - .75 * s, z - 1.75 * s), mat(sk, "skin"), seg=16)
    g.ball(.3 * s, (x, y - .85 * s, z - 1.18 * s), mat([(.19, .075, .03), (.03, .02, .015), (.6, .36, .1)][k % 3], "hair"), scale=(1.3, 1, .6), seg=9)
    for e in (-1, 1):
        g.tube([(x + s * (e * .22 - .08), y - 1.34 * s, z - 1.72 * s), (x + s * e * .22, y - 1.38 * s, z - 1.78 * s), (x + s * (e * .22 + .08), y - 1.34 * s, z - 1.72 * s)], .025 * s, mat(BLACK), seg=5)


def _sling(g, at, s=1.0):
    x, y, z = at
    wh = mat((.94, .93, .90), "cloth")
    n, v = 22, []
    prof = [(-4.15, .1, 0), (-4.05, .8, 0), (-3.5, 1.35, 0), (-2.6, 1.5, 0), (-1.9, 1.36, .35)]
    for zz, r, wav in prof:   # soft bowl whose rim rises to four corners
        v += [(x + s * r * math.cos(2 * math.pi * j / n), y + s * r * .9 * math.sin(2 * math.pi * j / n), z + s * (zz + wav * math.cos(4 * 2 * math.pi * j / n + math.pi))) for j in range(n)]
    q = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    g.add(v, q, wh)
    for k in range(4):   # corners run up to the knot in the beak
        a = math.pi / 4 + k * math.pi / 2
        g.tube([(x + s * 1.30 * math.cos(a), y + s * 1.15 * math.sin(a), z - 1.75 * s), (x + s * .75 * math.cos(a), y + s * .7 * math.sin(a), z - .8 * s), (x, y, z)], [.24 * s, .13 * s, .16 * s], wh, seg=8)
        g.ball(.26 * s, (x + .3 * s * math.cos(a), y + .2 * s * math.sin(a), z + .22 * s), wh, scale=(1.2, .6, .7), r=(0, 0, a), seg=8)


def stork(x, y, z, p, rng):
    """Giant white stork, front to -y, 18 high when it stands. "pose": stand (feet at z) | fly (legs trail, body at z + 10) |
    carry (flies with hanging legs) | head (only neck and head, comes in from the top) · "head" [x, y, z] of the skull and "beak"
    [x, y, z] of the beak tip (from "at") · "bundle" true = carries a baby in a cloth · "flap" seconds per wing beat (0 = still)
    · "k" variety · "scale" · "glow" eye strength."""
    s, pose, root = p.get("scale", 1.0), p.get("pose", "stand"), _root(x, y, z)
    g, wh, bk, bl = Geo(), mat(FEATHER, "cloth"), mat(INKW, "cloth"), mat(BILL, "leather")
    fly = pose in ("fly", "carry")
    hd = np.array(p.get("head", (0, -9.5, 11.6) if fly else (0, -4.2, 16.6)), float)
    bt = np.array(p.get("beak", tuple(hd + ((0, -5.2, -1.0) if fly else (0, -4.6, -2.6)))), float)
    if pose != "head":
        tilt = .10 if fly else -.30
        g.ball(1.0, (0, 0, 10.4), wh, scale=(2.15, 4.3, 2.25), r=(tilt, 0, 0), seg=30)
        for k in range(7):   # tail
            a = (k - 3) * .16
            g.ball(1.0, (math.sin(a) * 2.2, 4.6, 9.7 if not fly else 10.2), wh if k % 6 else bk, scale=(.42, 2.0, .16), r=(-.35 if not fly else .02, 0, -a), seg=10)
        for sx in (-1, 1):
            if pose == "stand":
                pts = [(sx * .95, .5, 8.8), (sx * .95, .95, 4.6), (sx * .95, .3, .35)]
            elif pose == "carry":
                pts = [(sx * 1.15, 1.2, 8.9), (sx * 1.2, 1.9, 4.6), (sx * 1.2, 1.3, .3)]
            else:
                pts = [(sx * .7, 2.6, 9.5), (sx * .6, 7.0, 9.7), (sx * .5, 11.2, 9.5)]
            g.tube(pts, [.36, .30, .24], bl, seg=12)
            g.ball(.42, pts[1], bl, seg=12)
            g.ball(.95, pts[0], wh, scale=(.8, .9, 1.4), seg=14)
            f = np.array(pts[2])
            for a in (-.5, 0, .5, math.pi):   # toes
                d = np.array([math.sin(a), -math.cos(a), -.12]) if pose != "fly" else np.array([math.sin(a) * .5, 1.0, -.1 * a])
                g.tube([f, f + d * .8, f + d * 1.6], [.22, .17, .07], bl, seg=8)
        neck = _bez((0, -3.3, 11.2 if not fly else 10.8), (0, -5.8, 12.0) if not fly else (0, -5.5, 11.2), tuple(hd + ((0, 2.2, -3.2) if not fly else (0, 2.5, -.4))), tuple(hd))
    else:
        neck = _bez(tuple(hd + np.array(p.get("neck", (0, 9, 16)))), tuple(hd + (0, 7, 9)), tuple(hd + (0, 3.6, 2.4)), tuple(hd))
    g.tube(neck, list(np.linspace(1.35, .78, len(neck))), wh, seg=18)
    for k in range(9 if fly else 0):   # ruff
        a = (k - 4) * .30
        g.ball(1.0, (math.sin(a) * 1.0, -3.6 - .5 * math.cos(a), 10.0), wh, scale=(.26, .30, 1.2), r=(.25, a * .3, 0), seg=9)
    d = bt - hd
    ln = np.linalg.norm(d)
    d = d / ln
    side = np.cross(d, (0, 0, 1.0))
    side /= np.linalg.norm(side) + 1e-9
    up = np.cross(side, d)
    g.rings([(hd + d * a, side, up, b, c) for a, b, c in ((-1.25, .25, .25), (-1.0, .78, .72), (-.4, 1.06, 1.0), (.3, 1.0, .92), (.8, .62, .60), (1.0, .5, .48))], wh, seg=22)
    for q in (-1, 1):   # upper and lower bill
        op = .10 if p.get("bundle") or p.get("open") else .03
        g.rings([(hd + d * (.75 + (ln - .75) * t) + up * q * (.16 * (1 - t) + op * (t if p.get("open") else .2)), side, up, r, r * .62) for t, r in ((0, .52), (.25, .42), (.6, .28), (.9, .13), (1, .04))], bl, seg=14)
    for q in (-1, 1):
        e = hd + d * .22 + side * q * .93 + up * .22
        g.ball(.36, e, bk, scale=(1, 1, 1), seg=14)
        g.ball(.24, e + side * q * .18, mat((1.0, .74, .20), glow=p.get("glow", 1.2)), seg=14)
        g.ball(.13, e + side * q * .33, mat(BLACK), seg=10)
        g.tube([e + side * q * .12 + up * .30 - d * .42, e + side * q * .20 + up * .40, e + side * q * .12 + up * .26 + d * .42], .07, wh, seg=6)   # calm, heavy lid
    if p.get("bundle"):
        _sack(g, tuple(bt - d * .5), int(p.get("k", 0)), p.get("sack", 1.0))
    if p.get("sling"):   # an open cloth for a "baby" piece: its origin goes 3.9 * sling below the beak tip
        _sling(g, tuple(bt - d * .5), p["sling"])
    LIT.append(_hang(put(g, "stork", (0, 0, 0)), root))
    root.scale = (s,) * 3
    if pose != "head":
        for sx in (-1, 1):
            if fly:
                w = _hang(put(shared(("storkwing", sx), lambda: _wing(sx, False)), "storkwing", (0, 0, 0)), root, (sx * 1.3, -.6, 11.5))
                LIT.append(w)
                if p.get("flap", 2.2):
                    _swing(w, 1, -sx * 9, 17, p.get("flap", 2.2), 1 + p.get("k", 0) * .37 % 1)
                else:
                    w.rotation_euler.y = -sx * .18
            else:
                _hang(put(shared(("storkwingf", sx), lambda: _wing(sx, True)), "storkwing", (0, 0, 0)), root, (sx * 1.95, .7, 10.7), (-.32, 0, 0))
    return [root]


def nest_tower(x, y, z, p, rng):
    """Wooden tower "h" high with a stork's nest as big as a house on top (nest floor at z + h + 1.5), rope ladder of prams, lamps."""
    h, g, r = p.get("h", 46.0), Geo(), random.Random(5)
    w, w2 = mat((.34, .20, .10), "wood"), mat((.22, .12, .06), "wood")
    q = lambda zz: 6.2 - 2.6 * zz / h
    for a in range(4):
        c, sn = math.cos(a * 1.5708 + .785), math.sin(a * 1.5708 + .785)
        g.tube([(c * q(0) * 1.4, sn * q(0) * 1.4, 0), (c * q(h) * 1.4, sn * q(h) * 1.4, h)], [.75, .5], w, seg=10)
    n = int(h / 7)
    for k in range(n):
        z0, z1 = k * h / n, (k + 1) * h / n
        for a in range(4):
            a0, a1 = a * 1.5708 + .785, (a + 1) * 1.5708 + .785
            p0 = lambda aa, zz: (math.cos(aa) * q(zz) * 1.4, math.sin(aa) * q(zz) * 1.4, zz)
            g.tube([p0(a0, z0), p0(a1, z1)], .26, w2, seg=7)
            g.tube([p0(a1, z0), p0(a0, z1)], .26, w2, seg=7)
            g.tube([p0(a0, z1), p0(a1, z1)], .34, w, seg=8)
    g.cyl(8.2, .7, (0, 0, h), w, seg=30)
    for k in range(230):   # the nest: sticks woven into a ring
        a, zz = r.uniform(0, 6.283), r.uniform(.2, 4.6)
        R = 7.6 + zz * .55 + r.uniform(-.7, .7)
        t = r.uniform(.25, .55)
        m = mat([(.40, .27, .13), (.28, .17, .08), (.52, .38, .20), (.20, .12, .06)][k % 4], "wood")
        g.tube([(R * math.cos(a - t), R * math.sin(a - t), h + zz + r.uniform(-.8, .8)), ((R + .5) * math.cos(a), (R + .5) * math.sin(a), h + zz), ((R + .3) * math.cos(a + t), (R + .3) * math.sin(a + t), h + zz + r.uniform(-.8, .8))], r.uniform(.12, .26), m, seg=5)
    g.cyl(7.4, 1.0, (0, 0, h + 1.2), mat((.62, .50, .28), "cloth"), seg=30)
    for k in range(10):   # forgotten baby things in the nest
        a = k * .63
        g.ball(.6, (8.6 * math.cos(a), 8.6 * math.sin(a), h + 4.9), mat([(.85, .45, .55), (.35, .55, .85), (.9, .8, .4)][k % 3], "knit"), scale=(1.2, 1, .6), seg=9)
    for k in range(int(h / 1.3)):   # ladder at the front
        zz = .8 + k * 1.3
        yy = -q(zz) - .5
        g.tube([(-.8, yy, zz), (.8, yy, zz)], .09, w2, seg=6)
    for sx in (-1, 1):
        g.tube([(sx * .85, -q(0) - .5, 0), (sx * .85, -q(h) - .5, h)], .13, w, seg=7)
    out = [put(g, "nesttower", (x, y, z))]
    for k in range(4):
        zz = 6 + k * h / 4.4
        lg = Geo()
        lg.ball(.55, (0, 0, 0), mat((1.0, .66, .26), glow=6), seg=12)
        out.append(put(lg, "nestlamp", (x + 2.0, y - q(zz) - .8, z + zz)))
    if p.get("power", 500):
        out.append(_light((x + 2, y - 9, z + 8), p.get("power", 500), (1, .68, .36), .6))
    return out


def green_hill(x, y, z, p, rng):
    """Round grass hill, "r" [rx, ry], "h"; soft mowing stripes, tufts and little flowers."""
    rx, ry = p.get("r", [26, 18])
    h, g = p.get("h", 9.0), Geo()
    col = p.get("color", (.13, .40, .09))
    n, rows = 72, 20
    v = [(0, 0, h)]
    for i in range(1, rows + 1):
        t = i / rows
        v += [(rx * t * math.cos(2 * math.pi * j / n), ry * t * math.sin(2 * math.pi * j / n), h * math.cos(t * math.pi / 2) ** 1.25 - (.4 if i == rows else 0)) for j in range(n)]
    ma, mb = mat(col, "cloth"), mat(tuple(c * .82 for c in col), "cloth")
    g.add(v, [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)], ma)
    fa = [[], []]
    for i in range(rows - 1):
        a, b = 1 + i * n, 1 + (i + 1) * n
        fa[(i // 2) % 2] += [(a + j, b + j, b + (j + 1) % n, a + (j + 1) % n) for j in range(n)]
    g.add(v, fa[0], ma)
    g.add(v, fa[1], mb)
    r = random.Random(int(x * 7 + y * 3))
    for k in range(int(p.get("tufts", 60))):
        a, t = r.uniform(0, 6.283), math.sqrt(r.random()) * .95
        q = (rx * t * math.cos(a), ry * t * math.sin(a), h * math.cos(t * math.pi / 2) ** 1.25)
        if k % 3:
            for b in range(3):
                g.tube([q, (q[0] + .2 * (b - 1), q[1], q[2] + .9)], [.10, .02], mb, seg=4)
        else:
            g.ball(.22, (q[0], q[1], q[2] + .45), mat([(.95, .85, .2), (.95, .95, .95), (.9, .3, .4)][k // 3 % 3]), seg=7)
    return [put(g, "greenhill", (x, y, z))]


COT = [((.86, .76, .58), (.46, .27, .10), (.10, .36, .30)), ((.72, .80, .74), (.40, .16, .10), (.62, .16, .10)), ((.88, .70, .62), (.30, .26, .20), (.12, .26, .52)),
       ((.90, .86, .76), (.52, .36, .14), (.46, .20, .46)), ((.66, .74, .84), (.36, .20, .12), (.78, .48, .08))]


def cottage(x, y, z, p, rng):
    """Crooked storybook cottage with a fat thatched roof and a round door; "k" variety 0-4, "lit" windows, front to -y, about 13 wide, 15 high."""
    k, lit = int(p.get("k", 0)) % 5, p.get("lit", False)
    wall, roof, door = COT[k]

    def make():
        g = Geo()
        r, wm, tm, rm, rm2 = random.Random(k), mat(wall, "cloth"), mat(DWOOD, "wood"), mat(roof, "hair"), mat(tuple(c * .7 for c in roof), "hair")
        lean = [.5, -.6, .4, -.4, .6][k]
        e = lambda zz: lean * (zz / 8) ** 2
        g.zloft([(0, 6.3, 4.8), (.5, 6.2, 4.7), (4, 6.0, 4.6, e(4)), (8.4, 6.4, 5.0, e(8.4))], wm, e=5, seg=40)
        g.zloft([(0, 6.5, 5.0), (.9, 6.35, 4.85)], mat((.36, .35, .33), "brick"), e=5, seg=40)
        rows = [(7.6, 7.9, 6.7), (8.2, 8.2, 6.9), (9.4, 7.3, 6.0), (11, 5.7, 4.7), (13, 3.7, 3.0), (14.6, 1.6, 1.4), (15.4, .3, .3)]
        g.zloft([(a, b, c, e(a) * 1.1) for a, b, c in rows], rm, e=3, seg=44)
        for j in range(3):   # ropes over the thatch
            a, b, c = rows[2 + j]
            g.zloft([(a - .12, b + .10, c + .10, e(a) * 1.1), (a + .22, b - .05, c - .05, e(a) * 1.1)], rm2, e=3, seg=44)
        for j in range(26):
            a = j * 2 * math.pi / 26
            g.ball(.62, (e(8) * 1.1 + 8.0 * math.copysign(abs(math.cos(a)) ** .66, math.cos(a)), 6.7 * math.copysign(abs(math.sin(a)) ** .66, math.sin(a)), 7.65), rm2 if j % 2 else rm, scale=(1.1, 1.1, .8), seg=8)
        g.cyl(2.0, .5, (-2.2, -4.72, 2.75), mat(door, "wood"), r=UP, seg=34)   # round door
        g.torus(2.15, .28, (-2.2, -4.85, 2.75), tm, r=UP, seg=34)
        for q in (-1, 0, 1):
            g.box((.06, .1, 3.7 - abs(q) * .4), (-2.2 + q * .95, -5.0, 2.75), mat(tuple(c * .5 for c in door)))
        g.ball(.2, (-1.0, -5.1, 2.7), mat(BRASS, "metal"), seg=10)
        g.rbox((3.4, 1.8, .4), (-2.2, -5.5, .2), mat((.42, .41, .39), "brick"), .1)
        glass = mat((1.0, .66, .28), glow=2.4) if lit else mat((.14, .22, .30), "leather")
        for xx, zz, R in ((3.0, 4.3, 1.35), (e(11), 11.3, 1.0)):
            yy = -4.7 if zz < 8 else -5.2
            if zz > 8:
                g.cyl(R * 1.5, 2.0, (xx, yy + .9, zz), rm, r=UP, seg=26)
            g.cyl(R, .3, (xx, yy, zz), glass, r=UP, seg=26)
            g.torus(R + .08, .18, (xx, yy - .16, zz), mat(WHITE, "wood"), r=UP, seg=28)
            g.box((.12, .12, 2 * R), (xx, yy - .2, zz), mat(WHITE))
            g.box((2 * R, .12, .12), (xx, yy - .2, zz), mat(WHITE))
        g.rbox((3.2, .9, .6), (3.0, -5.1, 2.5), tm, .08)
        for j in range(9):
            g.ball(.27, (1.7 + j * .33, -5.2, 2.95 + .1 * (j % 2)), mat([(.9, .2, .25), (.95, .75, .2), (.9, .5, .8)][j % 3]), seg=7)
        g.zloft([(10, .95, .95, 3.4), (15.8, .8, .8, 3.7), (16.4, 1.0, 1.0, 3.7)], mat((.40, .30, .26), "brick"), at=(0, 1.4, 0), e=4, seg=18)
        g.cyl(.35, .9, (3.7, 1.4, 16.8), mat((.55, .24, .12)), seg=12)
        for sx in (-1, 1):   # timber
            g.tube([(sx * 6.0, -4.4, .8), (sx * 6.1 + e(8), -4.6, 7.6)], .24, tm, seg=6)
        return g
    out = [put(shared(("cottage", k, lit), make), "cottage", (x, y, z), 0, p.get("scale", 1.0))]
    if lit and p.get("power", 0):
        out.append(_light((x + 1, y - 8, z + 4), p["power"], (1, .66, .34), .5))
    return out


# ---- people as things: a baby in a cloth that uses the real head and face of a figure
def _custom(who):
    import characters
    return characters.CHARACTERS[who] if isinstance(who, str) else figure.random_person(random.Random(f"brickhollow-{who % 18}"))


def baby(x, y, z, p, rng):
    """A person as a bundle: the head of a figure ("who": character name or townsperson number) on a wrapped cloth body.
    "lie" degrees (0 = upright, 90 = on the back, head towards +y), "side" degrees = leans to the side (90 = lies across, head to +x),
    "look" degrees = head turned, "neck" = head higher out of the cloth, "face" expression, "state" closed/blink/open, "blanket" colour, "scale" (1 = grown up), "body" false = only
    the head, "arm" true = one small arm out of the cloth. The origin is the bottom of the bundle."""
    import faces
    spec, s = dict(_custom(p.get("who", 0))), p.get("scale", .5)
    ex = p.get("face", "smile")
    root = _root(x, y, z)
    root.scale = (s,) * 3
    tilt = _hang(_root(0, 0, 0), root, (0, 0, 0), (-math.radians(p.get("lie", 0)), math.radians(p.get("side", 0)), 0))
    hs = p.get("head", 1.35)
    if p.get("body", True):
        g, c = Geo(), p.get("blanket", (.42, .60, .82))
        cm, cd = mat(c, "knit"), mat(tuple(q * .75 for q in c), "knit")
        g.zloft([(0, .55, .5), (.25, .95, .85), (1.4, 1.25, 1.05), (2.5, 1.2, 1.0), (3.1, .85, .75)], cm, e=2.4, seg=30)
        g.tube([(-1.0, -.62, 2.75), (0, -1.12, 1.9), (1.02, -.72, .9)], 1, cd, flat=(.34, .07), ref=(0, 0, 1), seg=10)   # fold across the front
        g.tube([(1.0, -.6, 2.8), (.1, -1.16, 2.1), (-.9, -.8, 1.3)], 1, cm, flat=(.40, .07), ref=(0, 0, 1), seg=10)
        for k in range(16):   # raised edge like a nest around the head
            a = k * 2 * math.pi / 16
            g.ball(.26, (1.0 * math.cos(a), .82 * math.sin(a), 2.72), cd, seg=9)
        if p.get("arm"):
            sk = mat(spec["skin"], "skin")
            g.tube([(.9, -.5, 2.5), (1.5, -1.0, 2.9), (1.7, -1.5, 3.5)], [.34, .30, .26], cm, seg=12)
            g.ball(.32, (1.75, -1.6, 3.75), sk, seg=12)
        _hang(put(g, "babycloth", (0, 0, 0)), tilt)
    key = ("w5head", repr(sorted((k, str(v)) for k, v in spec.items())), ex)
    if key not in _HEADS:
        fm, exprs = figure.face_material(figure.look_of(spec), [ex], 320)
        _HEADS[key] = (figure.build_head(spec, random.Random(3)).mesh("babyhead"), figure.face_mesh("babyface", fm), exprs)
    hm, fc, exprs = _HEADS[key]
    hp = _hang(_root(0, 0, 0), tilt, (0, 0, (2.95 if p.get("body", True) else 0) + p.get("neck", 0)), (math.radians(p.get("nod", 0)), 0, math.radians(p.get("look", 0))), hs)
    for me, nm in ((hm, "babyhead"), (fc, "babyface")):
        o = bpy.data.objects.new(nm, me)
        bpy.context.collection.objects.link(o)
        _hang(o, hp)
        LIT.append(o)
    o["face"] = figure.face_cell(exprs, ex, p.get("state", "closed"))
    o.visible_shadow = False
    return [root]


_HEADS = {}
LIT = []   # heads and birds that get the soft figure light as well (render.py)


def baby_arm(x, y, z, p, rng):
    """Small arm that comes from +y/below and lays its flat hand against a glass at "at" (palm to -y); move it with keys to tap."""
    g, c = Geo(), p.get("color", (.42, .60, .82))
    s = p.get("scale", 1.0)
    sk = mat(p.get("skin", (.84, .52, .35)), "skin")
    g.tube([(.5, 2.0, -1.5), (.3, 1.2, -.9), (.05, .45, -.35)], [.42, .36, .30], mat(c, "knit"), seg=12)
    g.rbox((.62, .20, .60), (0, .14, .05), sk, .09)
    for k in range(4):
        g.tube([(-.23 + k * .155, .12, .28), (-.27 + k * .18, .08, .62 - .05 * abs(k - 1.5))], .082, sk, seg=8)
    g.tube([(.30, .14, -.05), (.52, .10, .20)], .09, sk, seg=8)
    return [put(g, "babyarm", (x, y, z), 0, s)]


def tap_ring(x, y, z, p, rng):
    """Ring of light on a window pane where somebody tapped, "r"."""
    g = Geo()
    for k, q in enumerate((1.0, 1.7)):
        g.torus(p.get("r", .5) * q, p.get("r", .5) * (.09 - .03 * k), (0, -.02, 0), mat((1.0, .90, .62), glow=5 - 2 * k), r=UP, seg=30)
    return [W._ghost(put(g, "tapring", (x, y, z)))]


def pram(x, y, z, p, rng):
    """Old-fashioned pram, hood at the back (+y), opening to the front; the mattress is at z + 2.7, handle at y + 3.2, z + 4.6."""
    c = tuple(p.get("color", (.035, .07, .20)))

    def make():
        g, m, d, st = Geo(), mat(c, "leather"), mat(tuple(q * .55 for q in c), "leather"), mat((.78, .80, .82), "metal")
        g.rings([((0, yy, zz), X1, np.array([0, 0, 1.]), a, b) for yy, zz, a, b in ((-2.3, 2.9, .5, .3), (-2.1, 2.5, 1.2, .75), (-1.0, 2.2, 1.45, 1.0), (.8, 2.2, 1.45, 1.0), (1.9, 2.5, 1.25, .85), (2.2, 2.9, .6, .4))], m, e=3, seg=26)
        g.rbox((2.7, 3.9, .3), (0, -.1, 3.05), mat((.90, .88, .82), "cloth"), .12)
        for k in range(7):   # hood: ribs and cloth in a fan at the back
            a = .15 + k * .21
            pts = [(1.42 * math.cos(t), 1.75 - 2.0 * math.cos(a) * math.sin(t) * .9, 3.05 + 2.75 * math.sin(a) * math.sin(t)) for t in np.linspace(0, math.pi, 16)]
            g.tube(pts, .06, st, seg=6)
        P0 = []
        for k in range(10):
            a = .10 + k * .162
            P0.append([(1.40 * math.cos(t), 1.75 - 1.95 * math.cos(a) * math.sin(t) * .9, 3.0 + 2.7 * math.sin(a) * math.sin(t)) for t in np.linspace(0, math.pi, 18)])
        for k in range(len(P0) - 1):
            v = P0[k] + P0[k + 1]
            n = 18
            g.add(v, [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)] + [(n + j, n + j + 1, j + 1, j) for j in range(n - 1)], m if k % 2 else d, flat=True)
        g.tube(P0[0], .11, mat((.85, .84, .80), "cloth"), seg=7)
        for sx in (-1, 1):
            for yy, R in ((-1.45, .85), (1.5, 1.05)):
                g.torus(R, .10, (sx * 1.6, yy, R + .05), mat((.80, .79, .75)), r=(0, 1.5708, 0), seg=30)
                g.torus(R - .1, .05, (sx * 1.6, yy, R + .05), st, r=(0, 1.5708, 0), seg=30)
                for k in range(6):
                    a = k * math.pi / 6
                    g.tube([(sx * 1.6, yy + math.cos(a) * R, R + .05 + math.sin(a) * R), (sx * 1.6, yy - math.cos(a) * R, R + .05 - math.sin(a) * R)], .02, st, seg=4)
                g.ball(.15, (sx * 1.68, yy, R + .05), mat(BRASS, "metal"), seg=10)
            g.tube([(sx * 1.55, -1.45, .9), (sx * 1.2, -.9, 1.5), (sx * 1.2, .9, 1.5), (sx * 1.55, 1.5, 1.1)], .08, st, seg=7)
            g.tube([(sx * 1.3, 1.6, 2.6), (sx * 1.25, 2.6, 3.7), (sx * 1.2, 3.2, 4.6)], .08, st, seg=8)
        g.tube([(-1.2, 3.2, 4.6), (1.2, 3.2, 4.6)], .15, mat((.85, .82, .74), "leather"), seg=10)
        for k in range(9):   # frill along the front edge
            g.ball(.2, (-1.3 + k * .325, -1.95 - .3 * math.sin(k / 8 * math.pi), 3.2), mat((.93, .91, .86), "cloth"), seg=8)
        return g
    return [put(shared(("pram", c), make), "pram", (x, y, z))]


def zero_cake(x, y, z, p, rng):
    """Birthday cake with a burning candle shaped like a 0, standing at z."""
    g = Geo()
    g.cyl(1.7, .14, (0, 0, .1), mat(WHITE), seg=34)
    g.cyl(1.05, .5, (0, 0, -.1 + .1), mat(WHITE), seg=24, r2=.3)
    g.cyl(1.4, 1.0, (0, 0, .68), mat((.94, .90, .82), "cloth"), seg=34, edge=.14)
    g.cyl(1.44, .28, (0, 0, 1.12), mat((.36, .60, .86)), seg=34, edge=.12)
    for k in range(12):
        a = k * 2 * math.pi / 12
        g.ball(.17, (1.42 * math.cos(a), 1.42 * math.sin(a), .95 - .18 * (k % 2)), mat((.36, .60, .86)), scale=(1, 1, 1.7), seg=9)
        g.ball(.16, (1.15 * math.cos(a), 1.15 * math.sin(a), 1.34), mat(WHITE), seg=9)
        g.ball(.15, (1.45 * math.cos(a), 1.45 * math.sin(a), .24), mat((.90, .35, .40)), seg=8)
    for k in range(18):
        a, q = k * 2.4, .9 * math.sqrt((k + .5) / 18)
        g.rbox((.16, .05, .05), (q * math.cos(a), q * math.sin(a), 1.29), mat([(.9, .2, .3), (.2, .6, .4), (.95, .75, .2)][k % 3]), .02, r=(0, 0, a))
    g.torus(.48, .15, (0, 0, 2.0), mat((.92, .22, .20)), r=UP, sc=(.80, 1.25), seg=34)
    g.torus(.48, .05, (0, -.14, 2.0), mat((.98, .85, .50)), r=UP, sc=(.80, 1.25), seg=34)
    g.cyl(.03, .25, (0, 0, 2.80), mat(BLACK), seg=6)
    g.ball(.15, (0, 0, 3.02), mat((1, .70, .22), glow=11), scale=(.8, .8, 1.8), seg=12)
    out = [put(g, "zerocake", (x, y, z), 0, p.get("scale", 1.0))]
    if p.get("power", 90):
        out.append(_light((x, y - .5, z + 3.4), p.get("power", 90), (1, .72, .36), .3))
    return out


def portrait(spec, w=300, h=360, bg=(150, 176, 196), expr="smile", sepia=0.0):
    """Drawn half-length portrait of a figure (PIL image)."""
    from PIL import Image, ImageDraw
    import faces
    old, faces.S = faces.S, 2 * w
    f = faces.draw(figure.look_of(spec), expr, "closed").resize((int(w * .62),) * 2, Image.LANCZOS)
    faces.S = old
    im = Image.new("RGBA", (w, h), tuple(bg) + (255,))
    d = ImageDraw.Draw(im)
    for k in range(5):
        d.ellipse((-w * .3 + k * 18, -h * .2 + k * 20, w * 1.3 - k * 18, h * .95 - k * 18), fill=tuple(min(255, c + 7 * k) for c in bg) + (255,))
    hc, sk, top = (faces._rgb(spec[k]) for k in ("hair", "skin", "shirt"))
    cx, cy, q = w / 2, h * .46, w * .34
    d.rounded_rectangle((cx - q * 1.3, cy + q * .98, cx + q * 1.3, h + 20), int(q * .3), fill=top + (255,))
    st = spec.get("hair_style", "crop")
    if st != "bald":
        d.rounded_rectangle((cx - q * 1.14, cy - q * 1.22, cx + q * 1.14, cy + q * (1.25 if st in ("long", "bob", "ponytail", "braids") else .1)), int(q * .5), fill=hc + (255,))
    d.rounded_rectangle((cx - q, cy - q * .95, cx + q, cy + q), int(q * .4), fill=sk + (255,))
    im.alpha_composite(f, (int(cx - f.width / 2), int(cy - f.height / 2 + q * .06)))
    if st not in ("bald", "grandpa"):
        d.rounded_rectangle((cx - q * 1.08, cy - q * 1.2, cx + q * 1.08, cy - q * .62), int(q * .28), fill=hc + (255,))
    elif st == "grandpa":
        for sx in (-1, 1):
            d.ellipse((cx + sx * q - q * .25, cy - q * .7, cx + sx * q + q * .25, cy + q * .2), fill=hc + (255,))
    acc = spec.get("acc", ())
    if "round_glasses" in acc:
        for sx in (-1, 1):
            d.ellipse((cx + sx * q * .37 - q * .33, cy - q * .36, cx + sx * q * .37 + q * .33, cy + q * .30), outline=(150, 105, 45, 255), width=max(3, int(q * .07)))
        d.line((cx - q * .07, cy - q * .05, cx + q * .07, cy - q * .05), fill=(150, 105, 45, 255), width=max(3, int(q * .07)))
    if "mustache" in acc or "beard" in acc:
        if "beard" in acc:
            d.pieslice((cx - q * .95, cy - q * .2, cx + q * .95, cy + q * 1.45), 20, 160, fill=hc + (255,))
        d.ellipse((cx - q * .45, cy + q * .28, cx + q * .02, cy + q * .52), fill=hc + (255,))
        d.ellipse((cx - q * .02, cy + q * .28, cx + q * .45, cy + q * .52), fill=hc + (255,))
    if sepia:
        g_ = im.convert("L").convert("RGBA")
        tint = Image.merge("RGBA", [g_.split()[0].point(lambda v, m=m: int(min(255, v * m))) for m in (1.05, .92, .72)] + [im.split()[3]])
        im = Image.blend(im, tint, sepia)
    return im


def family_wall(x, y, z, p, rng):
    """Framed portraits in a row that climb a wall, "who" = [character names], each frame 2.3 x 2.8, "step" distance, "rise" per frame, a
    small brass plate with "text"[k] under each; "at" = centre of the first frame."""
    out, g, s = [], Geo(), p.get("scale", 1.0)
    X, Y, Z, (x, y, z) = x, y, z, (0, 0, 0)
    for k, n in enumerate(p.get("who", [])):
        xx, zz = k * p.get("step", 2.9) / s, k * p.get("rise", 0) / s
        im = portrait(_custom(n), bg=[(168, 150, 128), (140, 160, 150), (150, 160, 184)][k % 3], sepia=max(0, .75 - .2 * k))
        o = W2._picture(f"fam{k}", im, 1.9, 2.28, (x + xx, y - .12, z + zz), glow=.12)
        out.append(o)
        for a, b, c, d in ((0, 1.3, 2.4, .28), (0, -1.3, 2.4, .28), (-1.08, 0, .28, 2.7), (1.08, 0, .28, 2.7)):
            g.rbox((c, .3, d), (xx + a, -.08, zz + b), mat([(.50, .28, .10), (.62, .42, .12), (.26, .12, .06)][k % 3], "wood"), .07)
        g.rbox((1.1, .08, .36), (xx, -.12, zz - 1.72), mat(BRASS, "metal"), .04)
        t = (p.get("text") or [])
        if k < len(t):
            import sets
            out.append(sets._text("famt", str(t[k]), (x + xx, y - .19, z + zz - 1.84), .30, (.05, .03, .02, 1), emit=0))
    root = _root(X, Y, Z)
    root.scale = (s,) * 3
    for o in out + [put(g, "famwall", (0, 0, 0))]:
        o.parent = root
    return [root]


def story_room(x, y, z, p, rng):
    """Attic bedroom without a front and without a roof: plank floor, papered walls ("size" [w, back, h]), beams, big round window in the back wall
    (r 2.4, centre at wx, z 5.4). The roof is its own piece "room_roof" at the same "at" so that it can be lifted off. "wall" colour."""
    w, b, h = p.get("size", [22, 9, 8.6])
    wx, R, cz = p.get("wx", 3.6), 2.4, 5.4
    g, r = Geo(), random.Random(2)
    wl, wl2, wd = mat(p.get("wall", (.30, .44, .52)), "cloth"), mat(tuple(c * .82 for c in p.get("wall", (.30, .44, .52))), "cloth"), mat((.30, .17, .08), "wood")
    for k in range(int(w)):
        g.rbox((.96, b + 13, .4), (-w / 2 + .5 + k, (b - 13) / 2, -.2), mat(tuple(c * (.82 + .09 * (k * 7 % 4)) for c in (.46, .28, .14)), "wood"), .03, seg=1)
    n = 44   # back wall with a round hole
    v, f = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        t = min(((w / 2 - wx) if c > 0 else (w / 2 + wx)) / max(1e-6, abs(c)), ((h - cz) if s > 0 else cz) / max(1e-6, abs(s)))
        v += [(wx + R * c, 0, cz + R * s), (wx + t * c, 0, cz + t * s), (wx + R * c, .8, cz + R * s)]
    for i in range(n):
        j = (i + 1) % n
        f += [(3 * i, 3 * i + 1, 3 * j + 1, 3 * j), (3 * i + 2, 3 * i, 3 * j, 3 * j + 2)]
    g.add(v, f, wl, at=(0, b, 0), flat=True)
    for sx in (-1, 1):   # the corners the fan of quads leaves open
        g.box((w / 2, .3, h), (sx * w / 4 + (0 if sx < 0 else 0), b + .85, h / 2), wl) if sx * wx < 0 else None
        g.box((.4, b + 13, h), (sx * (w / 2 + .2), (b - 13) / 2, h / 2), wl)
        for k in range(8):
            g.box((.06, .5, h), (sx * (w / 2 - .02), b - 1.2 - k * 2.4, h / 2), wl2)
        g.rbox((.5, b + 13, .6), (sx * (w / 2 - .1), (b - 13) / 2, .3), wd, .06)
        g.rbox((.6, b + 13, .6), (sx * (w / 2 - .1), (b - 13) / 2, h), wd, .08)
        g.rbox((.7, .7, h), (sx * (w / 2 - .25), b - .25, h / 2), wd, .1)
    for k in range(int(w / 1.6)):
        xx = -w / 2 + 1 + k * 1.6
        if abs(xx - wx) > R + .6:
            g.box((.5, .05, h), (xx, b - .02, h / 2), wl2)
    g.rbox((w, .5, .6), (0, b - .1, .3), wd, .06)
    g.rbox((w, .6, .6), (0, b - .1, h), wd, .08)
    g.torus(R, .26, (wx, b - .1, cz), mat(WHITE, "wood"), r=UP, seg=44)
    g.rbox((4.6, 1.0, .25), (wx, b - .4, cz - R - .25), mat(WHITE, "wood"), .06)
    if p.get("bars", True):
        g.box((.12, .14, 2 * R), (wx, b + .1, cz), mat(WHITE))
        g.box((2 * R, .14, .12), (wx, b + .1, cz), mat(WHITE))
    return [put(g, "storyroom", (x, y, z))]


def room_roof(x, y, z, p, rng):
    """Gable roof for story_room (same "size"), underside with rafters, shingles on top; origin at the top of the walls."""
    w, b, h = p.get("size", [22, 9, 8.6])
    g, rise = Geo(), p.get("rise", 6.0)
    ln, a = math.hypot(w / 2 + 1, rise), math.atan2(rise, w / 2 + 1)
    cy, d = (b - 13) / 2, b + 15
    for sx in (-1, 1):
        g.rbox((ln, d, .35), (sx * (w / 4 + .5), cy, rise / 2), mat((.42, .26, .13), "wood"), .05, r=(0, sx * a, 0))
        for k in range(int(ln / .9)):
            t = (k + .5) / int(ln / .9)
            g.rbox((1.25, d + .3, .2), (sx * (w / 2 + 1) * t, cy, rise * (1 - t) + .32), mat([(.40, .10, .06), (.34, .085, .05)][k % 2], "shingle"), .05, r=(0, sx * (a + .08), 0), seg=1)
        for k in range(8):
            g.rbox((ln, .42, .5), (sx * (w / 4 + .5), cy - d / 2 + 1.2 + k * (d - 2.4) / 7, rise / 2 - .38), mat((.27, .15, .07), "wood"), .06, r=(0, sx * a, 0))
    g.rbox((.8, d, .8), (0, cy, rise - .5), mat((.27, .15, .07), "wood"), .1)
    g.poly([(-w / 2, 0), (w / 2, 0), (0, rise)], .3, mat(p.get("wall", (.30, .44, .52)), "cloth"), at=(0, b + .1, 0))
    g.zloft([(1.4, 1.1, 1.1), (8.5, .95, .95), (9.2, 1.2, 1.2)], mat((.36, .22, .18), "brick"), at=(-w * .28, 2, 0), e=4, seg=18)
    return [put(g, "roomroof", (x, y, z))]


def cradle(x, y, z, p, rng):
    """Wooden rocking cradle on two runners, 5 long in x, mattress top at z 2.0; "color" of the blanket, a mobile with little storks above."""
    g, w, w2 = Geo(), mat((.46, .27, .12), "wood"), mat((.32, .18, .08), "wood")
    for sx in (-1, 1):
        g.torus(3.2, .16, (sx * 1.9, 0, 3.35), w2, r=(0, 1.5708, 0), arc=(-32, 32), seg=40)
        hh = 4.6 if sx < 0 else 3.4
        g.poly([(-1.5, .9), (1.5, .9), (1.75, hh - .7), (1.1, hh - .1), (0, hh), (-1.1, hh - .1), (-1.75, hh - .7)], .28, w, at=(sx * 2.4, 0, 0), r=(0, 0, 1.5708))
        g.cyl(.34, .32, (sx * 2.42, 0, hh - .95), mat((.80, .30, .28)), r=(0, 1.5708, 0), seg=18)
    for sy in (-1, 1):
        g.tube([(-2.3, sy * 1.62, 3.0), (2.3, sy * 1.62, 3.0)], .14, w, seg=8)
        g.rbox((4.7, .22, .5), (0, sy * 1.45, 1.2), w, .06)
        for k in range(11):
            g.cyl(.08, 1.7, (-2.1 + k * .42, sy * 1.55, 2.1), w2, seg=8)
    g.rbox((4.6, 2.8, .25), (0, 0, 1.05), w2, .05)
    g.rbox((4.4, 2.6, .8), (0, 0, 1.55), mat((.92, .90, .85), "cloth"), .22)
    g.rbox((2.4, 2.66, .3), (.9, 0, 1.95), mat(p.get("color", (.42, .60, .82)), "knit"), .14)
    g.tube([(-2.4, 0, 4.4), (-2.6, 0, 6.6), (-1.6, 0, 7.5), (-.2, 0, 7.4)], .09, w2, seg=8)
    g.torus(.95, .06, (-.2, 0, 7.1), w, seg=22)
    for k in range(5):
        a = k * 1.2566
        xx, yy, zz = -.2 + .95 * math.cos(a), .95 * math.sin(a), 6.2 - .25 * (k % 2)
        g.tube([(xx, yy, 7.1), (xx, yy, zz)], .015, mat(WHITE), seg=4)
        g.ball(.2, (xx, yy, zz - .1), mat(WHITE), scale=(1.5, .8, .8), seg=9)
        g.ball(.4, (xx, yy, zz), mat(WHITE), scale=(.3, 1.2, .12), seg=8)
        g.tube([(xx + .25, yy, zz), (xx + .55, yy, zz - .05)], [.05, .01], mat(BILL), seg=5)
    return [put(g, "cradle", (x, y, z))]


def bird_shadow(x, y, z, p, rng):
    """Shadow of a huge stork on a wall (dark see-through silhouette, beak to -x), "scale"; move it with keys."""
    s = p.get("scale", 1.0)
    pts = _bez((2.2, 0, 3.0), (-.6, 0, 3.4), (.4, 0, 6.6), (-1.6, 0, 7.6), 14)
    m = bpy.data.materials.get("w5shadow") or bpy.data.materials.new("w5shadow")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Alpha"].default_value, b.inputs["Roughness"].default_value = (0, 0, .005, 1), .72, 1
    o = Geo()
    o.tube(pts, [.95 - .035 * k for k in range(14)], m, seg=12)
    o.ball(.85, (-1.8, 0, 7.7), m, seg=16)
    o.tube([(-2.3, 0, 7.7), (-3.8, 0, 7.2), (-5.6, 0, 6.5)], [.42, .28, .04], m, seg=10)
    o.ball(2.6, (3.6, 0, 1.9), m, scale=(1.4, 1, 1), seg=20)
    return [W._ghost(put(o, "birdshadow", (x, y, z), 0, (s, .01, s)))]


def pane(x, y, z, p, rng):
    """Clean window pane "w" x "h", centre at "at", with two faint streaks of light."""
    g, w, h = Geo(), p.get("w", 6.6), p.get("h", 6.4)
    g.box((w, .05, h), (0, 0, 0), W._light_mat("w5pane", (.70, .86, 1.0), .5, .035, rim=.10))
    st = W._light_mat("w5streak", (.90, .96, 1.0), .6, .05, rim=.05)
    for k, q in enumerate((.5, .16)):
        g.poly([(-w * .42 + k * .9, -h * .42), (-w * .42 + k * .9 + q, -h * .42), (-w * .1 + k * .9 + q, h * .42), (-w * .1 + k * .9, h * .42)], .01, st, at=(0, -.04, 0))
    return [W._ghost(put(g, "bubble", (x, y, z)))]


def window_boards(x, y, z, p, rng):
    """Planks nailed crosswise over a window, "w" wide."""
    g, w = Geo(), p.get("w", 5.6)
    for k, (dz, a) in enumerate(((1.5, .10), (.35, -.16), (-.9, .07), (-1.9, -.09))):
        g.rbox((w, .22, .78), (0, -.12 * k - .1, dz), mat([(.52, .34, .18), (.40, .25, .12)][k % 2], "wood"), .04, r=(0, a, 0))
        for s in (-1, 1):
            g.cyl(.10, .1, (s * (w / 2 - .4), -.12 * k - .24, dz - s * a * (w / 2 - .4)), mat(STEEL, "metal"), r=UP, seg=10)
    return [put(g, "boards", (x, y, z))]


def night_block(x, y, z, p, rng):
    """City building at night: "w", "d", "h", "k" style; hundreds of windows, some lit, roof with tank and antenna."""
    w, d, h, k = p.get("w", 14.0), p.get("d", 14.0), p.get("h", 40.0), int(p.get("k", 0))
    g, r = Geo(), random.Random(k * 31 + int(h))
    c = [(.10, .12, .17), (.16, .12, .11), (.12, .15, .16), (.19, .17, .15), (.07, .09, .14)][k % 5]
    g.rbox((w, d, h), (0, 0, h / 2), mat(c, "cloth"), .3)
    g.rbox((w + .8, d + .8, 1.2), (0, 0, h), mat(tuple(q * 1.3 for q in c), "cloth"), .2)
    lit = [mat((1.0, .74, .38), glow=2.2), mat((.75, .88, 1.0), glow=1.7), mat((1.0, .58, .22), glow=1.8)]
    off = mat((.03, .045, .07), "leather")
    cols, rows = int(w / 2.6), int(h / 3.6)
    for i in range(cols):
        for j in range(rows):
            m = r.choice(lit) if r.random() < .40 else off
            xx, zz = (i - (cols - 1) / 2) * 2.5, 2.6 + j * 3.5
            g.box((1.5, .12, 2.0), (xx, -d / 2 - .03, zz), m)
            if i < int(d / 2.6):
                for s in (-1, 1):
                    g.box((.12, 1.5, 2.0), (s * (w / 2 + .03), (i - (int(d / 2.6) - 1) / 2) * 2.5, zz), r.choice(lit) if r.random() < .35 else off)
    if k % 3 == 0:
        g.cyl(2.0, 3.0, (w * .2, 0, h + 3.2), mat((.24, .15, .09), "wood"), seg=16)
        g.cyl(2.2, 1.0, (w * .2, 0, h + 5.2), mat((.12, .10, .10)), seg=16, r2=.2)
    elif k % 3 == 1:
        g.cyl(.15, 9, (0, 0, h + 4.5), mat(STEEL, "metal"), seg=8)
        g.ball(.45, (0, 0, h + 9), mat((1, .1, .08), glow=9), seg=10)
    for q in range(3):
        g.rbox((1.8, 1.5, 1.2), (-w * .3 + q * 2.4, d * .2, h + 1.1), mat(STEEL, "metal"), .1)
    return [put(g, "nightblock", (x, y, z))]


def hospital_far(x, y, z, p, rng):
    """The hospital as part of the city: white block with a big glowing red cross, lit windows, helipad light; about 34 wide, 44 high."""
    g, wh = Geo(), mat((.74, .77, .80), "cloth")
    lit = [mat((1.0, .84, .55), glow=2.4), mat((.80, .92, 1.0), glow=2.0)]
    for xx, w, h, dy in ((0, 20, 44, 0), (-15, 13, 28, 2), (15, 13, 28, 2)):
        g.rbox((w, 16, h), (xx, dy, h / 2), wh, .3)
        g.rbox((w + .8, 16.8, 1), (xx, dy, h), mat((.50, .54, .58)), .2)
        for i in range(int(w / 3)):
            for j in range(int(h / 4) - (3 if xx == 0 else 0)):
                g.box((1.9, .14, 2.2), (xx + (i - (int(w / 3) - 1) / 2) * 3, dy - 8.03, 3 + j * 4), lit[(i * 3 + j) % 2] if (i * 5 + j * 3) % 7 else mat((.06, .09, .13)))
    rd = mat((.95, .03, .03), glow=1.8)
    g.rbox((7.5, .5, 2.4), (0, -8.3, 38), rd, .2)
    g.rbox((2.4, .52, 7.5), (0, -8.3, 38), rd, .2)
    g.rbox((10, 5, .6), (0, -10.5, 5), mat((.80, .10, .08)), .15)
    return [put(g, "hospfar", (x, y, z)), _light((x, y - 16, z + 38), 9000, (1, .22, .16), 3), _light((x, y - 14, z + 6), 5000, (1, .85, .6), 3)]


HF = dict(dx=13.0, dz=11.5, w=6.6, h=6.4, sill=1.5)   # window grid of hospital_front


def hospital_front(x, y, z, p, rng):
    """Front of the maternity ward, "cols" x "rows" of windows 13 / 11.5 apart. The window at "at" (col "c0", row "r0") is the real one: open hole 6.6 x 6.4,
    sill 1.5 above z, no glass; behind every window a small room with its own light and wallpaper. A ledge 2.4 deep runs along every floor at z (stand
    on it at y -0.4 .. -2). "sign" true = big glowing cross and MATERNITY above."""
    nc, nr, c0, r0 = (int(p.get(k, d)) for k, d in (("cols", 5), ("rows", 5), ("c0", 2), ("r0", 2)))
    dx, dz, ww, hh, si = (HF[k] for k in ("dx", "dz", "w", "h", "sill"))

    def make():
        g, wl, tr = Geo(), mat((.50, .60, .64), "brick"), mat((.80, .83, .84), "wood")
        rooms = [((.95, .70, .52), 1.0), ((.62, .78, .95), .9), ((.95, .80, .50), 1.0), ((.80, .92, .72), .9), ((.96, .66, .70), .95)]
        for i in range(nc):
            for j in range(nr):
                cx, cz = (i - c0) * dx, (j - r0) * dz
                for a, b, c, d in ((-(dx + ww) / 4, dz / 2, (dx - ww) / 2, dz), ((dx + ww) / 4, dz / 2, (dx - ww) / 2, dz), (0, si / 2, ww, si), (0, (dz + si + hh) / 2, ww, dz - si - hh)):
                    g.box((c, .6, d), (cx + a, .3, cz + b), wl)
                for s in (-1, 1):
                    g.rbox((.4, 1.0, hh + .6), (cx + s * (ww / 2 + .1), .2, cz + si + hh / 2), tr, .06)
                g.rbox((ww + 1.0, 1.1, .4), (cx, .15, cz + si + hh + .15), tr, .06)
                g.rbox((ww + 1.0, 1.3, .3), (cx, .05, cz + si - .1), tr, .06)
                col, k = rooms[(i * 2 + j * 3) % 5]
                g.box((dx - .3, .2, dz - .4), (cx, 8.0, cz + dz / 2), mat(col, "cloth", glow=.34 * k))
                for s in (-1, 1):
                    g.box((.2, 7.4, dz - .4), (cx + s * (dx / 2 - .2), 4.2, cz + dz / 2), mat(tuple(q * .8 for q in col), "cloth", glow=.2))
                g.box((dx - .3, 7.4, .2), (cx, 4.2, cz + .1), mat((.55, .48, .40), "wood"))
                g.box((dx - .3, 7.4, .2), (cx, 4.2, cz + dz - .5), mat((.92, .90, .85), "cloth", glow=.35))
                for q in range(4):   # pennants on the back wall
                    g.poly([(-.6, 0), (0, -1.1), (.6, 0)], .05, mat([(.9, .3, .3), (.3, .5, .9), (.95, .8, .3), (.4, .75, .4)][q]), at=(cx - 2.4 + q * 1.6, 7.7, cz + 8.0))
                cu = mat([(.85, .88, .92), (.92, .80, .72), (.75, .86, .80)][(i + j) % 3], "cloth")
                for s in (-1, 1):
                    for q in range(3):
                        g.rbox((.42, .22, hh), (cx + s * (ww / 2 - .25 - q * .34), .75 + .1 * (q % 2), cz + si + hh / 2), cu, .1)
        W_ = nc * dx + 2
        for j in range(nr + 1):
            g.rbox((W_, 2.7, .5), ((nc - 1 - 2 * c0) * dx / 2, -1.15, (j - r0) * dz - .25), tr, .1)
            g.rbox((W_, .5, .5), ((nc - 1 - 2 * c0) * dx / 2, -.2, (j - r0) * dz - .7), mat((.40, .48, .52)), .1)
        return g
    out = [put(shared(("hospfront", nc, nr, c0, r0), make), "hospfront", (x, y, z))]
    cx, top = x + (nc - 1 - 2 * c0) * dx / 2, z + (nr - r0) * dz
    if p.get("sign", True):
        s = Geo()
        rd = mat((.95, .03, .03), glow=1.6)
        s.rbox((9, .8, 3), (0, 0, 7), rd, .25)
        s.rbox((3, .82, 9), (0, 0, 7), rd, .25)
        s.rbox((nc * dx + 3, 6, 2), (0, 2.4, 1), mat((.50, .60, .64), "brick"), .2)
        out.append(put(s, "hospcross", (cx, y - .3, top)))
        out.append(_light((cx, y - 7, top + 6), 2600, (1, .25, .2), 2))
    for i in range(nc):   # a few real lamps are enough: the rooms glow themselves
        if i % 2 == c0 % 2:
            out.append(_light((x + (i - c0) * dx, y + 3.2, z + 9.5), 260, (1, .82, .58), 1.0))
    return out


def ward_crib(x, y, z, p, rng):
    """Clear plastic hospital crib on a white trolley, mattress top at z 3.3, 4.4 long in x, name card "text" at the front."""
    g, wh, st = Geo(), mat((.88, .90, .92)), mat(STEEL, "metal")
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.cyl(.10, 2.4, (sx * 1.9, sy * .95, 1.5), st, seg=8)
            g.cyl(.26, .2, (sx * 1.9, sy * .95, .26), mat(BLACK), r=UP, seg=14)
    for zz in (.9, 2.6):
        g.rbox((4.3, 2.4, .22), (0, 0, zz), wh, .08)
    for k in range(3):
        g.rbox((1.1, 1.6, .5), (-1.3 + k * 1.3, 0, 1.28), mat([(.85, .87, .9), (.55, .72, .86), (.92, .78, .72)][k], "cloth"), .14)
    gl = mat((.80, .92, .98), "glass")
    for sy in (-1, 1):
        g.box((4.4, .07, 1.5), (0, sy * 1.2, 3.5), gl)
        g.tube([(-2.2, sy * 1.2, 4.28), (2.2, sy * 1.2, 4.28)], .07, wh, seg=8)
    for sx in (-1, 1):
        g.box((.07, 2.4, 1.5), (sx * 2.2, 0, 3.5), gl)
        g.tube([(sx * 2.2, -1.2, 4.28), (sx * 2.2, 1.2, 4.28)], .07, wh, seg=8)
    g.rbox((4.2, 2.2, .45), (0, 0, 3.0), mat((.93, .94, .95), "cloth"), .16)
    g.rbox((1.8, .08, .95), (.9, -1.27, 3.45), mat((.40, .64, .90)), .05)
    g.rbox((1.6, .1, .55), (.9, -1.29, 3.35), mat((.95, .95, .92)), .04)
    out = [put(g, "wardcrib", (x, y, z))]
    import sets
    for s, zz, q in ((p.get("text", "IT'S A BOY"), 3.2, .27), ("WELCOME", 3.68, .20)):
        out.append(sets._text("cribt", s, (x + .9, y - 1.36, z + zz), q, (.05, .06, .10, 1) if q > .25 else (1, 1, 1, 1), emit=.1))
    return out


def foil_balloon(x, y, z, p, rng):
    """Shiny foil balloon on a ribbon: "kind" star | heart | moon, "text"; "at" z = its centre."""
    g, c = Geo(), mat(p.get("color", (.20, .48, .90)), "metal")
    kind = p.get("kind", "star")
    if kind == "star":
        pts = [((1.5 if k % 2 == 0 else .82) * math.sin(k * math.pi / 5), (1.5 if k % 2 == 0 else .82) * math.cos(k * math.pi / 5)) for k in range(10)]
    elif kind == "heart":
        pts = [(1.35 * math.sin(t) ** 3, 1.35 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16) for t in np.linspace(0, 2 * math.pi, 33)[:-1]]
    else:
        pts = [(1.4 * math.sin(t), 1.4 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 29)[:-1]]
    n = len(pts)
    v = [(0, -.5, 0), (0, .5, 0)] + [(a * q, (-1 if q < 1 else 0) * .42 * (1 - q) * 2.2, b * q) for q in (.6, 1.0) for a, b in pts] + [(a * .6, .37, b * .6) for a, b in pts]
    f = []
    for j in range(n):
        k = (j + 1) % n
        f += [(0, 2 + j, 2 + k), (2 + j, 2 + n + j, 2 + n + k, 2 + k), (1, 2 + 2 * n + k, 2 + 2 * n + j), (2 + n + j, 2 + 2 * n + j, 2 + 2 * n + k, 2 + n + k)]
    g.add(v, f, c)
    g.tube([(0, 0, -1.4), (.15, 0, -2.6), (-.1, 0, -3.8), (0, 0, -min(5.2, max(4.0, z - .5)))], .03, mat(WHITE), seg=5)
    out = [put(g, "foil", (x, y, z), 0, p.get("scale", 1.0))]
    if p.get("text"):
        import sets
        out.append(sets._text("foilt", p["text"], (x, y - .56, z - .2), p.get("size", .55), (1, 1, 1, 1), emit=.4))
    return out


def tiny_laundry(x, y, z, p, rng):
    """Washing line between two posts, "w" long: grandpa vests next to tiny rompers."""
    g, w = Geo(), p.get("w", 12.0)
    for s in (-1, 1):
        g.cyl(.18, 7, (s * w / 2, 0, 3.5), mat(WOOD, "wood"), seg=10)
        g.rbox((.2, 1.6, .2), (s * w / 2, 0, 6.7), mat(WOOD, "wood"), .04)
    sag = lambda t: 6.6 - 1.0 * math.sin(math.pi * t)
    g.tube([(-w / 2 + w * t, 0, sag(t)) for t in np.linspace(0, 1, 14)], .04, mat(WHITE), seg=5)
    cols = [(.85, .30, .30), (.92, .92, .90), (.35, .55, .85), (.95, .78, .30), (.60, .80, .60)]
    for k in range(8):
        t = (k + .7) / 8.4
        big, xx, zz = k % 3 == 1, -w / 2 + w * t, sag(t)
        q = 1.0 if big else .5
        m = mat(cols[k % 5], "cloth" if k % 2 else "stripes", (.95, .95, .92))
        g.poly([(-.7 * q, -2.4 * q), (.7 * q, -2.4 * q), (.75 * q, -.9 * q), (1.15 * q, -.95 * q), (1.0 * q, 0), (-1.0 * q, 0), (-1.15 * q, -.95 * q), (-.75 * q, -.9 * q)], .10, m, at=(xx, -.05, zz))
        for s in (-1, 1):
            g.rbox((.08, .2, .3), (xx + s * .6 * q, -.02, zz + .05), mat((.75, .55, .25), "wood"), .02)
    return [put(g, "laundry", (x, y, z))]


def _h_lollipop(g):
    g.tube([(0, -.05, -.5), (0, -.05, .7)], .045, mat(WHITE), seg=6)
    g.cyl(.42, .16, (0, -.05, 1.0), mat((.92, .20, .30)), r=UP, seg=22)
    g.torus(.24, .05, (0, -.14, 1.0), mat(WHITE), r=UP, seg=18)


P.HELD.update({"lollipop": W2._up(_h_lollipop)})

PIECES = {"stork": stork, "nest_tower": nest_tower, "green_hill": green_hill, "cottage": cottage, "baby": baby, "baby_arm": baby_arm, "tap_ring": tap_ring,
          "pram": pram, "zero_cake": zero_cake, "family_wall": family_wall, "story_room": story_room, "room_roof": room_roof, "window_boards": window_boards, "cradle": cradle, "bird_shadow": bird_shadow, "pane": pane,
          "night_block": night_block, "hospital_far": hospital_far, "hospital_front": hospital_front, "ward_crib": ward_crib, "foil_balloon": foil_balloon,
          "tiny_laundry": tiny_laundry}


# ================================================================ ep33: the town in a bubble at the bottom of the sea
COPPER, RUST = (.58, .25, .10), (.33, .13, .06)


def _porthole(g, at, r=.8, lit=True, rz=0.0, wood=False):
    br = mat(BRASS, "metal")
    g.cyl(r, .22, at, mat((1.0, .70, .32), glow=2.6) if lit else mat((.05, .12, .18), "leather"), r=(1.5708, 0, rz), seg=26)
    g.torus(r + .10, .17, at, br, r=(1.5708, 0, rz), seg=28)
    c, s = math.cos(rz), math.sin(rz)
    for k in range(8):
        a = k * math.pi / 4
        q = (r + .10) * math.cos(a)
        g.ball(.085, (at[0] + q * c + .18 * s, at[1] + q * s - .18 * c, at[2] + (r + .10) * math.sin(a)), mat(GOLD, "metal"), seg=6)


HULLS = [((.10, .34, .42), (.62, .24, .10)), ((.62, .12, .09), (.80, .72, .55)), ((.16, .30, .16), (.70, .45, .14)), ((.72, .48, .10), (.24, .15, .09)), ((.30, .20, .42), (.70, .62, .50)), ((.70, .68, .62), (.10, .22, .42))]


def hull_house(x, y, z, p, rng):
    """House built from a ship: "k" 0-5 colour; "kind" hull (roof = upturned boat) | stern (carved stern of a galleon) | tank (riveted barrel with funnel).
    About 14 wide, 13-16 high, front to -y, round brass portholes, "lit"."""
    k, lit, kind = int(p.get("k", 0)) % 6, p.get("lit", True), p.get("kind", "hull")
    c1, c2 = HULLS[k]

    def make():
        g, r = Geo(), random.Random(k)
        pl = lambda i: mat(tuple(q * (.8 + .1 * (i * 7 % 4)) for q in (.40, .25, .13)), "wood")
        br, dk = mat(BRASS, "metal"), mat((.13, .07, .04), "wood")
        if kind == "tank":
            g.zloft([(0, 5.3, 5.0), (.4, 5.5, 5.2), (9.5, 5.5, 5.2), (11.2, 4.4, 4.2), (12.2, 2.2, 2.1), (12.4, .2, .2)], mat(c1, "metal"), e=2.2, seg=44)
            for zz in (.7, 3.5, 6.5, 9.4):
                g.torus(5.5, .20, (0, 0, zz), mat(COPPER, "metal"), sc=(1, .945), seg=46)
                for j in range(26):
                    a = j * 2 * math.pi / 26
                    g.ball(.13, (5.6 * math.cos(a), 5.3 * math.sin(a), zz + .45), br, seg=6)
            g.zloft([(11.2, .95, .95), (15.2, .85, .85)], mat(c2, "metal"), at=(2.2, .8, 0), e=2, seg=22)
            g.zloft([(14.2, 1.0, 1.0), (15.4, 1.0, 1.0)], mat(BLACK, "metal"), at=(2.2, .8, 0), e=2, seg=22)
            fy = -5.25
        else:
            n = 12
            for j in range(n):   # plank walls
                g.rbox((11.0 / n + .02, .5, 6.6), (-5.5 + 11.0 * (j + .5) / n, -4.2, 3.3), pl(j), .05, seg=1)
            g.rbox((11, 8.0, 6.4), (0, 0, 3.2), pl(1), .1)
            for sx in (-1, 1):
                g.rbox((.6, .7, 6.8), (sx * 5.5, -4.25, 3.4), dk, .08)
            fy = -4.55
            if kind == "hull":   # boat upside down
                Yv, Zv = np.array([0, 1.0, 0]), np.array([0, 0, 1.0])
                for q, m, dz in ((1.0, mat(c1, "wood"), 0), (.62, mat(c2, "wood"), 2.7)):
                    v, m_, nn = [], 15, 19
                    for i in range(nn):
                        t = i / (nn - 1) * 2 - 1
                        w = max(.05, (1 - abs(t) ** 2.6)) ** .6
                        for j in range(m_):
                            a = math.pi * j / (m_ - 1)
                            v.append((8.4 * t * (1.02 if q < 1 else 1), -5.6 * w * q * math.cos(a) * (1 + .1 * math.sin(a)), 6.3 + dz + (6.2 if q == 1 else 3.62) * w ** .55 * math.sin(a) ** .82 + .9 * t * t * (1 if q == 1 else 0)))
                    g.add(v, [(i * m_ + j, i * m_ + j + 1, (i + 1) * m_ + j + 1, (i + 1) * m_ + j) for i in range(nn - 1) for j in range(m_ - 1)], m)
                g.tube([(8.6 * t, 0, 12.6 - 5.2 * abs(t) ** 3.4) for t in np.linspace(-1, 1, 17)], .30, dk, seg=8)   # keel
                for i in range(1, 5):
                    zz = 6.4 + i * 1.15
                    ww = 5.75 * math.sqrt(max(0, 1 - ((zz - 6.3) / 6.4) ** 2))
                    g.tube([(8.0 * t, -ww * (max(.02, 1 - abs(t) ** 2.6)) ** .6 - .06, zz + .9 * t * t) for t in np.linspace(-.92, .92, 15)], .07, dk, seg=5)
                g.zloft([(10.5, .55, .55), (15.0, .5, .5), (15.4, .8, .8), (15.7, .75, .75)], mat(COPPER, "metal"), at=(3.4, 1.2, 0), e=2, seg=16)
                _porthole(g, (0, -4.85, 9.0), .85, lit)
            else:   # stern gallery
                g.poly([(-6.4, 0), (6.4, 0), (7.2, 5.6), (4.6, 8.0), (0, 8.8), (-4.6, 8.0), (-7.2, 5.6)], 7.6, mat(c1, "wood"), at=(0, -4.6, 6.4))
                for zz, w in ((6.4, 6.8), (10.0, 7.3), (12.3, 7.2)):
                    g.rbox((2 * w, .8, .5), (0, -4.8, zz), mat(GOLD, "metal"), .12)
                for j in range(5):
                    xx = -4.8 + j * 2.4
                    g.rbox((1.6, .3, 2.4), (xx, -4.75, 8.2), mat((1.0, .70, .32), glow=2.4) if lit else mat((.05, .12, .18)), .1)
                    g.box((.1, .4, 2.4), (xx, -4.85, 8.2), dk)
                    g.box((1.6, .4, .1), (xx, -4.85, 8.2), dk)
                g.ball(1.1, (0, -4.9, 13.4), mat(GOLD, "metal"), scale=(1.6, .4, 1), seg=16)
                for sx in (-1, 1):
                    g.tube([(sx * 6.9, -5, 14.2), (sx * 6.9, -5, 15.6)], .12, br, seg=7)
                    g.ball(.55, (sx * 6.9, -5, 16.1), mat((1, .7, .3), glow=5) if lit else br, seg=12)
        xd = -1.8 if kind != "tank" else 0.0
        g.rbox((2.9, .4, 5.4), (xd, fy, 2.7), mat(c2, "wood"), .35)
        g.torus(1.55, .16, (xd, fy - .1, 4.1), br, r=UP, arc=(0, 180), seg=26)
        _porthole(g, (xd, fy - .25, 4.0), .55, lit)
        g.torus(.3, .07, (xd + .95, fy - .35, 2.6), br, r=UP, seg=14)
        for xx in ((2.6,) if kind != "tank" else (-3.4, 3.4)):
            _porthole(g, (xx, fy - (0 if kind != "tank" else -1.15), 3.9), 1.0, lit, 0 if kind != "tank" else (.7 if xx > 0 else -.7))
        for j in range(7):   # shells and moss at the foot
            a = r.uniform(-5.4, 5.4)
            g.ball(r.uniform(.3, .6), (a, -4.6 - r.random() * .6, .2), mat([(.85, .45, .35), (.75, .70, .55), (.16, .40, .22)][j % 3], "cloth"), scale=(1.2, 1, .6), seg=8)
        return g
    out = [put(shared(("hullhouse", k, lit, kind), make), "hullhouse", (x, y, z), 0, p.get("scale", 1.0))]
    if lit and p.get("power", 0):
        out.append(_light((x + 1, y - 8, z + 5), p["power"], (1, .66, .34), .5))
    return out


def air_gauge(x, y, z, p, rng):
    """Big brass dial AIR on a post, 11 high, green to red scale. The needle is the piece "gauge_needle" at the same "at" (tilt -60 = full .. 60 = empty)."""
    g, br = Geo(), mat(BRASS, "metal")
    g.zloft([(0, 1.6, 1.6), (.8, 1.4, 1.4), (1.2, .5, .5), (5.4, .42, .42)], mat((.10, .17, .19), "metal"), e=2, seg=20)
    g.cyl(3.0, .9, (0, 0, 8.0), br, r=UP, seg=48)
    g.cyl(2.65, .1, (0, -.45, 8.0), mat((.90, .87, .76)), r=UP, seg=48)
    g.torus(2.8, .26, (0, -.45, 8.0), br, r=UP, seg=48)
    for k in range(13):
        a = math.radians(150 - k * 10)
        c = [(.10, .45, .20), (.85, .60, .08), (.75, .05, .04)][0 if k < 6 else 1 if k < 9 else 2]
        g.box((.62, .06, .16), (2.05 * math.cos(a), -.52, 8.0 + 2.05 * math.sin(a)), mat(c, glow=.5), r=(0, -a, 0))
    for s in (-1, 1):
        g.tube([(s * 2.8, .2, 7.2), (s * 3.4, .3, 5.0), (s * 1.0, .3, 3.0), (s * .4, .2, 1.4)], .22, mat(COPPER, "metal"), seg=9)
    import sets
    return [put(g, "airgauge", (x, y, z)), sets._text("agt", "AIR", (x, y - .52, z + 6.35), .95, (.06, .05, .04, 1), emit=0)]


def gauge_needle(x, y, z, p, rng):
    g = Geo()
    g.poly([(-.14, -.6), (.14, -.6), (.05, 2.0), (-.05, 2.0)], .06, mat((.75, .03, .03)), at=(0, -.62, 0))
    g.cyl(.26, .2, (0, -.62, 0), mat(IRON, "metal"), r=UP, seg=16)
    return [put(g, "needle", (x, y, z))]


def drowned_playground(x, y, z, p, rng):
    """Playground on the sea floor: slide with ladder, swing with two seats that drift upwards, seesaw, spring fish; overgrown. About 22 wide."""
    g, rd, yl, st = Geo(), mat((.72, .10, .07)), mat((.88, .62, .08)), mat(STEEL, "metal")
    g.add(*_chute(), rd, at=(-6, 0, 0))   # slide
    for s in (-1, 1):
        g.tube([(-6 + s * .8, 3.6, 0), (-6 + s * .8, 3.0, 6.0), (-6 + s * .8, 3.0, 7.8)], .13, yl, seg=8)
    for k in range(7):
        g.tube([(-6.8, 3.55 - k * .08, .8 + k * .8), (-5.2, 3.55 - k * .08, .8 + k * .8)], .1, yl, seg=6)
    g.rbox((2.0, 1.6, .25), (-6, 2.2, 6.0), yl, .06)
    for sx in (1.0, 9.0):   # swing frame
        for s in (-1, 1):
            g.tube([(sx, s * 2.2, 0), (sx, 0, 8.4)], .18, mat((.10, .35, .62)), seg=9)
    g.tube([(.6, 0, 8.4), (9.4, 0, 8.4)], .2, mat((.10, .35, .62)), seg=10)
    for xx, a in ((3.2, .5), (6.6, -.35)):
        for s in (-1, 1):
            pts = [(xx + s * .75, -math.sin(a * t) * 5.6 * t, 8.4 - math.cos(a * t) * 5.6 * t) for t in np.linspace(0, 1, 7)]
            g.tube(pts, .045, st, seg=5)
        g.rbox((1.8, .8, .18), (xx, -math.sin(a) * 5.6, 8.4 - math.cos(a) * 5.6), rd, .06, r=(a, 0, 0))
    g.rbox((8.5, .8, .22), (0, -4.2, 1.6), yl, .08, r=(0, .22, 0))
    g.cyl(.4, 1.5, (0, -4.2, .75), st, seg=12)
    r = random.Random(3)
    for k in range(26):   # weed and barnacles on everything
        q = [(-6, 3, r.uniform(1, 7)), (1, 1, r.uniform(1, 6)), (9, -1, r.uniform(1, 6)), (r.uniform(.6, 9.4), 0, 8.5), (-6, -r.uniform(0, 4), .8)][k % 5]
        g.tube([q, (q[0] + r.uniform(-.4, .4), q[1], q[2] + .9), (q[0] + r.uniform(-.6, .6), q[1], q[2] + 1.8)], [.12, .09, .02], mat((.12, .42, .20), "cloth"), seg=5)
    return [put(g, "playground", (x, y, z))]


def _chute():
    pts = [(2.0, 6.1), (1.2, 5.9), (.2, 4.9), (-1.4, 3.1), (-3.0, 1.5), (-4.2, .8), (-5.2, .75)]
    prof = [(-1.0, .75), (-.95, 0), (.95, 0), (1.0, .75), (.85, .75), (.8, .14), (-.8, .14), (-.85, .75)]
    v = [(a, yy, zz + b) for yy, zz in pts for a, b in prof]
    m = len(prof)
    f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(pts) - 1) for j in range(m)]
    return v, f


def sunken_school(x, y, z, p, rng):
    """Small brick school under water: bell turret, dark windows, sign SCHOOL, weed on the roof; 26 wide, 20 high."""
    g, bk, wh = Geo(), mat((.42, .13, .09), "brick"), mat((.72, .74, .70), "wood")
    g.rbox((26, 10, 10), (0, 5, 5), bk, .15)
    for s in (-1, 1):
        g.rbox((27, 6.6, .5), (0, 5 + s * 2.7, 12.0), mat((.12, .20, .22), "shingle"), .08, r=(-s * .72, 0, 0))
    g.poly([(-3.6, 0), (3.6, 0), (3.6, 7), (0, 10), (-3.6, 7)], 4, bk, at=(0, -1.6, 5))
    g.rbox((3.2, .4, 5.4), (0, -.3, 2.7), mat((.10, .22, .20), "wood"), .08)
    for xx in (-10, -6.2, 6.2, 10):
        for zz in (3.4, 7.4):
            g.rbox((2.4, .3, 2.6), (xx, -.05, zz), wh, .06)
            g.box((2.0, .34, 2.2), (xx, -.08, zz), mat((.02, .06, .09), "leather"))
            g.box((.1, .4, 2.2), (xx, -.1, zz), wh)
            g.box((2.0, .4, .1), (xx, -.1, zz), wh)
    for sx in (-1, 1):
        g.rbox((.4, .4, 3.4), (sx * 1.3, 1, 17.2), wh, .06)
    g.zloft([(18.9, 2.2, 2.2), (21.4, .2, .2)], mat((.12, .20, .22), "shingle"), at=(0, 1, 0), e=4, seg=20)
    g.zloft([(16.3, .9, .9), (16.8, .7, .7), (17.8, .3, .3)], mat(BRASS, "metal"), at=(0, 1, 0), e=2, seg=18)
    g.rbox((7.4, .3, 1.7), (0, -1.75, 9.6), wh, .08)
    r = random.Random(4)
    for k in range(34):
        xx, yy = r.uniform(-12, 12), r.uniform(-.4, .2)
        zz = r.choice([0, 0, 10.2])
        h = r.uniform(1.5, 4)
        g.tube([(xx, yy, zz), (xx + .4, yy, zz + h / 2), (xx - .2, yy, zz + h)], [.22, .18, .03], mat((.10, .36, .18), "cloth"), seg=5)
    import sets
    return [put(g, "sunkschool", (x, y, z)), sets._text("sst", "SCHOOL", (x, y - 1.93, z + 9.2), 1.25, (.06, .10, .12, 1), emit=0)]


def airlock(x, y, z, p, rng):
    """Airlock wall, 21 wide and 12 high: round riveted door (r 3.4, centre z 4.6) with a spoked wheel and a dark porthole, pipes, valves, warning lamp,
    five hooks on the right with two canvas diving suits; the middle hook is empty and has the name plate "text"."""
    g, st, br, cp = Geo(), mat((.17, .25, .27), "metal"), mat(BRASS, "metal"), mat(COPPER, "metal")
    for i in range(7):
        g.rbox((3.0, .4, 12), (-9 + i * 3, 0, 6), mat(tuple(c * (.85 + .1 * (i % 3)) for c in (.17, .25, .27)), "metal"), .05, seg=1)
        for j in range(9):
            for s in (-1, 1):
                g.ball(.09, (-9 + i * 3 + s * 1.35, -.22, .7 + j * 1.35), br, seg=6)
    g.torus(3.75, .5, (-3.6, -.3, 4.6), mat(RUST, "metal"), r=UP, seg=50)
    g.cyl(3.5, .7, (-3.6, -.35, 4.6), mat((.36, .40, .40), "metal"), r=UP, seg=50, edge=.15)
    for k in range(20):
        a = k * 2 * math.pi / 20
        g.cyl(.17, .3, (-3.6 + 3.05 * math.cos(a), -.75, 4.6 + 3.05 * math.sin(a)), br, r=UP, seg=8)
    g.torus(1.45, .15, (-3.6, -1.25, 4.6), mat((.72, .08, .05)), r=UP, seg=36)
    for k in range(3):
        a = k * math.pi / 3 + .3
        g.tube([(-3.6 - 1.45 * math.cos(a), -1.25, 4.6 - 1.45 * math.sin(a)), (-3.6 + 1.45 * math.cos(a), -1.25, 4.6 + 1.45 * math.sin(a))], .10, mat((.72, .08, .05)), seg=7)
    g.cyl(.35, .8, (-3.6, -1.0, 4.6), br, r=UP, seg=16)
    _porthole(g, (-3.6, -.72, 6.75), .52, False)
    for k, (pts, m, q) in enumerate(((((-9.5, 11), (-9.5, 2), (-8.6, 1)), cp, .28), (((-8.7, 11.5), (-8.7, 3.4), (-7.6, 2.6)), st, .2), (((-9.9, 10.4), (0, 10.4), (1.2, 9.2), (1.2, .4)), cp, .3), (((-8, 11.2), (9.5, 11.2)), br, .18), (((2.2, 11), (2.2, 9.6), (9.8, 9.6)), mat((.16, .36, .22), "metal"), .24))):
        g.tube([(a, -.75 - .12 * k, b) for a, b in pts], q, m, seg=12)
        for a, b in pts[1:-1]:
            g.ball(q * 1.5, (a, -.75 - .12 * k, b), br, seg=12)
    for xx, zz in ((-6.5, 10.4), (6.5, 9.6)):
        g.cyl(.55, .22, (xx, -1.35, zz), mat((.90, .88, .80)), r=UP, seg=22)
        g.torus(.58, .1, (xx, -1.4, zz), br, r=UP, seg=22)
        g.box((.06, .05, .45), (xx + .1, -1.5, zz + .12), mat((.7, .03, .03)), r=(0, .7, 0))
    g.rbox((8.0, .3, .7), (6.0, -.35, 7.4), mat(DWOOD, "wood"), .08)
    for k in range(5):
        xx = 2.8 + k * 1.6
        g.tube([(xx, -.5, 7.5), (xx, -.95, 7.4), (xx, -1.05, 7.75)], .08, br, seg=7)
        if k in (0, 4):
            cv = mat((.50, .42, .28), "cloth")
            g.zloft([(3.4, .55, .3), (5.0, .72, .38), (6.6, .74, .36), (7.2, .3, .2)], cv, at=(xx, -.95, 0), e=3, seg=20)
            for s in (-1, 1):
                g.tube([(xx + s * .55, -.95, 6.6), (xx + s * .82, -1.0, 5.4), (xx + s * .80, -1.0, 4.4)], .22, cv, seg=9)
                g.tube([(xx + s * .28, -.95, 3.6), (xx + s * .32, -1.0, 1.6)], .27, cv, seg=9)
                g.rbox((.5, .8, .5), (xx + s * .33, -1.1, 1.2), mat(BRASS, "metal"), .1)
            g.torus(.42, .12, (xx, -.95, 7.1), br, seg=18)
    g.rbox((1.5, .1, .5), (6.0, -.55, 8.25), br, .05)
    g.ball(.42, (-3.6, -.8, 9.2), mat((1.0, .12, .06), glow=6), seg=14)
    g.torus(.45, .07, (-3.6, -.8, 9.0), mat(IRON, "metal"), seg=16)
    import sets
    return [put(g, "airlock", (x, y, z)), _light((x - 3.6, y - 2.2, z + 9.0), 160, (1, .2, .12), .4), sets._text("alt", p.get("text", "MOM"), (x + 6.0, y - .63, z + 8.08), .42, (.05, .03, .02, 1), emit=0)]


def wet_rope(x, y, z, p, rng):
    """Thick diving rope that lies in loops on the wet floor and ends torn: from (-3.6, 0) at the airlock to a loose end near the front; puddles."""
    g, m, m2 = Geo(), mat((.62, .48, .28), "knit"), mat((.48, .35, .18), "knit")
    pts = [(-3.6, 5.0, 1.6), (-3.5, 3.6, .3), (-2.2, 2.6, .22), (-3.6, 1.5, .22), (-5.2, 2.2, .24), (-4.6, 3.3, .3), (-3.0, 3.0, .55), (-2.0, 1.2, .24), (-.8, .1, .22), (.4, -.2, .22)]
    P2 = []
    for i in range(len(pts) - 1):
        a, b, c, d = (np.array(pts[max(0, min(len(pts) - 1, i + q))]) for q in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, 7)[:-1]:
            P2.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    P2.append(pts[-1])
    g.tube(P2, .24, m, seg=10)
    for i in range(0, len(P2) - 1, 1):
        q = np.array(P2[i])
        g.ball(.255, q, m2, scale=(1, 1, .5), r=(0, .6, i), seg=8)
    for k in range(9):   # frayed end
        a = k * .7
        g.tube([(.4, -.2, .22), (.9, -.2 + .25 * math.cos(a), .25 + .16 * math.sin(a)), (1.4 + .2 * math.sin(k), -.25 + .5 * math.cos(a), .12 + .12 * max(0, math.sin(a)))], [.10, .07, .02], m, seg=5)
    out = [put(g, "wetrope", (x, y, z))]
    w = Geo()
    for cx, cy, r in ((-3.4, 2.2, 2.2), (-.6, 0, 1.2), (.9, -.3, .8)):
        w.cyl(r, .03, (cx, cy, .02), mat((.05, .10, .12), "glass"), seg=34, edge=.01)
    out.append(put(w, "bubble", (x, y, z)))
    return out


def mom_photo(x, y, z, p, rng):
    """Standing brass photo frame, 2.0 x 2.4: portrait of "who" in front of the sea."""
    im = portrait(_custom(p.get("who", "Mom")), bg=(70, 130, 170))
    g = Geo()
    for a, b, c, d in ((0, 1.12, 2.1, .22), (0, -1.12, 2.1, .22), (-.95, 0, .22, 2.4), (.95, 0, .22, 2.4)):
        g.rbox((c, .22, d), (a, 0, 1.25 + b), mat(BRASS, "metal"), .06)
    g.box((1.8, .08, 2.2), (0, .08, 1.25), mat(DWOOD, "wood"))
    g.tube([(0, .1, 1.6), (0, 1.0, .05)], .07, mat(BRASS, "metal"), seg=6)
    root = _root(x, y, z)
    for o in (put(g, "momphoto", (0, 0, 0)), W2._picture("momph", im, 1.72, 2.06, (0, -.03, 1.25), glow=.15)):
        o.parent = root
    root.scale = (p.get("scale", 1.0),) * 3
    return [root]


def ship_lamp(x, y, z, p, rng):
    """Old brass ship's lamp with a handle, 2.6 high; "lit", "power" of its light."""
    lit = p.get("lit", True)
    g, br = Geo(), mat(BRASS, "metal")
    g.zloft([(0, .95, .95), (.25, .95, .95), (.4, .7, .7)], br, e=2, seg=26)
    g.zloft([(.4, .62, .62), (1.1, .74, .74), (1.75, .55, .55)], mat((1.0, .66, .25), glow=7) if lit else mat((.25, .30, .30), "leather"), e=2, seg=24)
    g.zloft([(1.7, .72, .72), (1.95, .8, .8), (2.25, .35, .35), (2.5, .3, .3)], br, e=2, seg=24)
    for k in range(6):
        a = k * math.pi / 3
        g.tube([(.78 * math.cos(a), .78 * math.sin(a), .3), (.84 * math.cos(a), .84 * math.sin(a), 1.1), (.72 * math.cos(a), .72 * math.sin(a), 1.85)], .045, br, seg=6)
    g.torus(.62, .06, (0, 0, 2.45), br, r=UP, arc=(0, 180), seg=22)
    out = [put(g, "shiplamp", (x, y, z), 0, p.get("scale", 1.0))]
    if lit and p.get("power", 260):
        out.append(_light((x, y - .3, z + 1.6), p.get("power", 260), (1, .64, .28), .35))
    return out


def glass_crack(x, y, z, p, rng):
    """Glowing crack in the bubble: branching lines in the x-z plane from the centre, "r" long."""
    g, r, R = Geo(), random.Random(int(p.get("k", 1))), p.get("r", 5.0)
    m = mat((.75, .95, 1.0), glow=5)

    def branch(q, a, ln, w, depth):
        pts = [q]
        for _ in range(5):
            a += r.uniform(-.45, .45)
            q = (q[0] + ln / 5 * math.cos(a), 0, q[2] + ln / 5 * math.sin(a))
            pts.append(q)
            if depth and r.random() < .55:
                branch(q, a + r.choice((-1, 1)) * r.uniform(.5, 1.0), ln * .45, w * .55, depth - 1)
        g.tube(pts, list(np.linspace(w, .01, 6)), m, seg=5)
    for k in range(int(p.get("arms", 7))):
        branch((0, 0, 0), k * 2 * math.pi / int(p.get("arms", 7)) + r.uniform(-.3, .3), R * r.uniform(.7, 1), .02 * R, 2)
    return [W._ghost(put(g, "beam", (x, y, z)))]


def hull_ribs(x, y, z, p, rng):
    """Inside of a wooden ship as a ceiling: curved ribs and planks over a room "w" wide, "d" deep, from height "h" up by "rise"; hanging net, hammock hooks."""
    g, w, d, h, rise = Geo(), p.get("w", 22.0), p.get("d", 22.0), p.get("h", 8.6), p.get("rise", 5.0)
    f = lambda t: (-w / 2 * math.cos(t), h + rise * math.sin(t))
    n = 16
    for k in range(n):
        (x0, z0), (x1, z1) = f(math.pi * k / n), f(math.pi * (k + 1) / n)
        g.box((math.hypot(x1 - x0, z1 - z0) + .1, d, .3), ((x0 + x1) / 2, 0, (z0 + z1) / 2 + .2), mat(tuple(c * (.75 + .12 * (k % 3)) for c in (.34, .20, .10)), "wood"), r=(0, -math.atan2(z1 - z0, x1 - x0), 0))
    for k in range(6):
        yy = -d / 2 + 1.5 + k * (d - 3) / 5
        g.tube([(f(t)[0], yy, f(t)[1]) for t in np.linspace(0, math.pi, 15)], .38, mat((.22, .12, .06), "wood"), seg=8)
    g.tube([(0, -d / 2, h + rise - .3), (0, d / 2, h + rise - .3)], .45, mat((.22, .12, .06), "wood"), seg=8)
    return [put(g, "hullribs", (x, y, z))]


def sea_floor(x, y, z, p, rng):
    """Sand floor "r" wide with ripples, stones and shells (top = z)."""
    g, r, R = Geo(), random.Random(8), p.get("r", 120.0)
    c = p.get("color", (.30, .34, .30))
    g.cyl(R, .6, (0, 0, -.32), mat(c, "cloth"), seg=80)
    for k in range(int(p.get("count", 260))):
        a, q = r.uniform(0, 6.283), R * math.sqrt(r.random()) * .97
        px, py = q * math.cos(a), q * math.sin(a)
        if k % 4 == 0:
            g.ball(r.uniform(.5, 2.6), (px, py, .1), mat([(.14, .17, .18), (.20, .22, .22), (.10, .13, .15)][k % 3], "cloth"), scale=(1.2, 1, .6), r=(0, 0, a), seg=9)
        elif k % 4 == 1:
            g.ball(.35, (px, py, .05), mat([(.80, .55, .45), (.80, .75, .60)][k % 2]), scale=(1.2, 1, .5), seg=7)
        else:
            w = r.uniform(3, 9)
            g.ball(1.0, (px, py, -.12), mat(tuple(q_ * 1.12 for q_ in c), "cloth"), scale=(w, .6, .28), r=(0, 0, r.uniform(-.3, .3)), seg=12)
    return [put(g, "seafloor", (x, y, z))]


def kelp(x, y, z, p, rng):
    """Forest of tall kelp, "count" plants in an area "w" x "d", up to "h" high."""
    g, r = Geo(), random.Random(int(x * 3 + y))
    m = [mat((.05, .24, .13), "cloth"), mat((.09, .30, .10), "cloth"), mat((.04, .18, .15), "cloth")]
    for k in range(int(p.get("count", 8))):
        px, py, h, ph = r.uniform(-.5, .5) * p.get("w", 10), r.uniform(-.5, .5) * p.get("d", 6), p.get("h", 16) * r.uniform(.6, 1), r.uniform(0, 6)
        pts = [(px + .7 * math.sin(t * 5 + ph) * t, py + .4 * math.cos(t * 4 + ph) * t, h * t) for t in np.linspace(0, 1, 12)]
        g.tube(pts, list(np.linspace(.2, .05, 12)), m[k % 3], seg=6)
        for i in range(1, 12):
            for s in (-1, 1):
                q = pts[i]
                g.ball(1.0, (q[0] + s * .8, q[1], q[2] + .25), m[(k + i) % 3], scale=(.95, .08, .24), r=(0, -s * .5, r.uniform(-.5, .5)), seg=8)
    return [put(g, "kelp", (x, y, z))]


def silt(x, y, z, p, rng):
    """Floating particles in the water, box "w" x "d" x "h"."""
    g, r = Geo(), random.Random(6)
    m = mat((.55, .80, .90), glow=.6)
    for _ in range(int(p.get("count", 160))):
        g.ball(r.uniform(.03, .10), (r.uniform(-.5, .5) * p.get("w", 40), r.uniform(-.5, .5) * p.get("d", 40), r.random() * p.get("h", 20)), m, seg=5)
    return [W._ghost(put(g, "bubble", (x, y, z)))]


def dive_helmet(g, hz):
    """Brass diving helmet around a head (accessory "dive_helmet" in figure.py): open round window in front, two side windows, bolts, valve."""
    br, dk = mat((.72, .42, .12), "metal"), mat((.42, .22, .06), "metal")
    R, n, rows = 1.12, 44, 26
    v, f = [], []
    for i in range(rows + 1):
        p_ = -.36 * math.pi + (.5 + .36) * math.pi * i / rows
        v += [(R * math.cos(p_) * math.cos(2 * math.pi * j / n), R * math.cos(p_) * math.sin(2 * math.pi * j / n), R * math.sin(p_)) for j in range(n)]
    for i in range(rows):
        for j in range(n):
            q = (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
            c = np.mean([v[k] for k in q], axis=0)
            if not (c[1] < 0 and math.hypot(c[0], c[2] + .02) < .74):
                f.append(q)
    g.add(v, f, br, at=(0, 0, hz + .05))
    g.torus(.76, .13, (0, -.86, hz + .03), dk, r=(1.5708, 0, 0), seg=36)
    for k in range(10):
        a = k * 2 * math.pi / 10
        g.ball(.075, (.76 * math.cos(a), -1.0, hz + .03 + .76 * math.sin(a)), mat(GOLD, "metal"), seg=8)
    for s in (-1, 1):
        g.torus(.34, .09, (s * 1.08, 0, hz + .05), dk, r=(0, 1.5708, 0), seg=22)
        g.cyl(.32, .08, (s * 1.08, 0, hz + .05), mat((.10, .25, .32), "leather"), r=(0, 1.5708, 0), seg=20)
    g.cyl(.22, .4, (0, .75, hz + .98), dk, r=(-.6, 0, 0), seg=14)
    g.torus(.98, .15, (0, 0, hz - .82), dk, seg=36)
    g.zloft([(hz - 1.12, 1.12, .92), (hz - .95, 1.05, .90), (hz - .80, .92, .88)], br, e=2.4, seg=36)
    for k in range(8):
        a = k * math.pi / 4 + .39
        g.ball(.09, (1.05 * math.cos(a), .88 * math.sin(a), hz - .98), mat(GOLD, "metal"), seg=8)


def _h_ship_lamp(g):
    br = mat(BRASS, "metal")
    g.torus(.5, .06, (0, -.1, -.2), br, r=UP, arc=(0, 180), seg=18)
    for a, b, r in ((-.45, -.25, .5), (-1.75, -1.6, .62)):
        g.zloft([(a - .15, r, r), (b, r, r)], br, at=(0, -.1, 0), e=2, seg=20)
    g.zloft([(-1.6, .45, .45), (-1.0, .52, .52), (-.5, .4, .4)], mat((1.0, .60, .20), glow=3), at=(0, -.1, 0), e=2, seg=18)


def _h_rope_end(g):
    m = mat((.62, .48, .28), "knit")
    g.tube([(-1.6, -.1, -1.6), (-1.0, -.1, -.5), (0, -.1, -.05), (.7, -.1, .15)], .2, m, seg=9)
    for k in range(8):
        a = k * .785
        g.tube([(.7, -.1, .15), (1.1, -.1 + .18 * math.cos(a), .2 + .18 * math.sin(a)), (1.5, -.1 + .4 * math.cos(a), .15 + .35 * math.sin(a))], [.09, .06, .02], m, seg=5)


P.HELD.update({"ship_lamp": W2._up(_h_ship_lamp), "rope_end": W2._up(_h_rope_end)})
PIECES.update({"hull_house": hull_house, "air_gauge": air_gauge, "gauge_needle": gauge_needle, "drowned_playground": drowned_playground, "sunken_school": sunken_school,
               "airlock": airlock, "wet_rope": wet_rope, "mom_photo": mom_photo, "ship_lamp": ship_lamp, "glass_crack": glass_crack, "hull_ribs": hull_ribs,
               "sea_floor": sea_floor, "kelp": kelp, "silt": silt})


def _skin_mat():
    """Skin of the air bubble: bright rim plus slow bright ripples, adds light only."""
    m = bpy.data.materials.get("airskin")
    if m:
        return m
    m = bpy.data.materials.new("airskin")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out, add, tr, em, lw, tc, vo, ramp, mul, ad2 = (N(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeAddShader", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeLayerWeight",
                                                       "ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath"))
    em.inputs["Color"].default_value = (.35, .80, 1.0, 1)
    lw.inputs["Blend"].default_value = .5
    mr = N("ShaderNodeMapRange")
    for q, vals in ((mr, (.55, 1.0, .015, .95)), (ramp, (0.0, .20, .045, 0.0))):
        for k, v in zip(("From Min", "From Max", "To Min", "To Max"), vals):
            q.inputs[k].default_value = v
    vo.feature = "DISTANCE_TO_EDGE"
    vo.inputs["Scale"].default_value = 11.0
    L(tc.outputs["Normal"], vo.inputs["Vector"])
    L(vo.outputs["Distance"], ramp.inputs["Value"])
    L(lw.outputs["Facing"], mr.inputs["Value"])
    ad2.operation = "ADD"
    L(mr.outputs["Result"], ad2.inputs[0])
    L(ramp.outputs["Result"], ad2.inputs[1])
    L(ad2.outputs[0], em.inputs["Strength"])
    L(em.outputs[0], add.inputs[0])
    L(tr.outputs[0], add.inputs[1])
    L(add.outputs[0], out.inputs["Surface"])
    return m


def air_dome(x, y, z, p, rng):
    """Dome of air over a town, radius "r" at the floor, "flat" (height / r); rim and ripples shine, foam where it meets the sea floor. Shrink it with "scale" keys."""
    r, fl = p.get("r", 50.0), p.get("flat", .62)
    n, rows, v, f = 96, 26, [], []
    for i in range(rows + 1):
        a = math.pi / 2 * i / rows
        v += [(r * math.cos(a) * math.cos(2 * math.pi * j / n), r * math.cos(a) * math.sin(2 * math.pi * j / n), r * fl * math.sin(a)) for j in range(n)]
    for i in range(rows):
        f += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    g = Geo()
    g.add(v, f, _skin_mat())
    dome = W._ghost(put(g, "bubble", (0, 0, 0)))
    q, rd = Geo(), random.Random(5)
    fm = mat((.55, .85, .95), glow=1.3)
    for k in range(int(p.get("foam", 260))):
        a = rd.uniform(0, 6.283)
        q.ball(rd.uniform(.12, .5) * r / 50, ((r + rd.uniform(-.6, .5)) * math.cos(a), (r + rd.uniform(-.6, .5)) * math.sin(a), rd.uniform(0, .5)), fm, seg=8)
    foam = put(q, "bubble", (0, 0, 0))
    root = _root(x, y, z)
    dome.parent = foam.parent = root
    root.scale = (p.get("scale", 1.0),) * 3
    return [root]


PIECES["air_dome"] = air_dome


# ================================================================ ep34: it rains everything you ever lost
THINGS = ["sock", "key", "teddy", "umbrella", "shoe", "sock", "ball", "book", "glove", "sock", "glasses", "suitcase", "clock", "hat", "duck", "key"]
CLOTHC = [(.72, .08, .07), (.09, .26, .62), (.85, .58, .06), (.10, .42, .22), (.55, .18, .55), (.85, .80, .72), (.88, .36, .10), (.10, .45, .52)]


def _merge(dst, src, at=(0, 0, 0), s=1.0, r=(0, 0, 0)):
    """Copy of a finished Geo into another one, scaled, turned and moved."""
    from geo import rot
    R = rot(*r)
    v, n = np.concatenate(src.v) * s @ R.T + np.asarray(at, float), np.concatenate(src.n) @ R.T
    ks = [dst._mat(m) for m in src.mats]
    dst.v.append(v)
    dst.n.append(n)
    dst.f.extend(tuple(i + dst.count for i in f) for f in src.f)
    dst.m.extend(ks[k] for k in src.m)
    dst.count += len(v)


_LOST = {}


def _lost(kind, k=0):
    """Geo of one lost thing, centre at 0, about 1.2 - 2.5 big (a piano 6)."""
    if (kind, k) in _LOST:
        return _LOST[kind, k]
    g, c = Geo(), CLOTHC[k % 8]
    m, wh, br, dk = mat(c, "cloth"), mat((.85, .82, .75), "cloth"), mat(GOLD, "metal"), mat((.05, .04, .04), "leather")
    if kind == "sock":
        for i in range(6):
            g.tube([(0, 0, 1.0 - i * .26), (0, 0, .74 - i * .26)], .24, m if i % 2 else wh, seg=12)
        g.tube([(0, 0, -.5), (0, -.08, -.72), (0, -.4, -.86), (0, -.75, -.86)], [.24, .26, .25, .2], m, seg=12)
        g.ball(.21, (0, -.78, -.86), wh, seg=10)
        g.torus(.24, .06, (0, 0, 1.0), wh, seg=14)
    elif kind == "key":
        g.torus(.42, .10, (0, 0, .75), br, r=UP, seg=22)
        g.cyl(.10, 1.5, (0, 0, -.35), br, seg=10)
        for zz, w in ((-.95, .42), (-.65, .3)):
            g.box((w, .12, .16), (w / 2, 0, zz), br)
    elif kind == "teddy":
        f = mat([(.50, .28, .12), (.62, .44, .24), (.36, .20, .10)][k % 3], "knit")
        f2 = mat((.78, .60, .40), "knit")
        g.ball(.62, (0, 0, -.35), f, scale=(1, .85, 1.1), seg=16)
        g.ball(.36, (0, -.36, -.35), f2, scale=(1, .6, 1.1), seg=12)
        g.ball(.55, (0, 0, .62), f, scale=(1.08, .95, .95), seg=16)
        g.ball(.22, (0, -.48, .5), f2, scale=(1.1, .8, .8), seg=12)
        g.ball(.08, (0, -.67, .57), dk, seg=8)
        for s in (-1, 1):
            g.ball(.2, (s * .45, 0, 1.02), f, scale=(1, .6, 1), seg=10)
            g.ball(.2, (s * .7, -.1, -.05), f, scale=(.8, .8, 1.7), r=(0, -s * .7, 0), seg=10)
            g.ball(.24, (s * .36, -.35, -.95), f, scale=(.9, 1.5, .9), seg=10)
        g.ball(.075, (-.2, -.50, .72), dk, seg=8)
        for a in (-1, 1):   # one eye is only a stitched cross
            g.tube([(.2 - .08, -.52, .72 - a * .08), (.2 + .08, -.52, .72 + a * .08)], .02, dk, seg=4)
        g.tube([(-.16, -.47, .18), (-.4, -.5, .28), (-.36, -.5, .06), (0, -.52, .16), (.36, -.5, .06), (.4, -.5, .28), (.16, -.47, .18)], .06, mat((.7, .05, .06), "cloth"), seg=6)
    elif kind == "umbrella":
        n = 10
        for j in range(n):
            a0, a1 = j * 2 * math.pi / n, (j + 1) * 2 * math.pi / n
            v, rows = [], 6
            for i in range(rows + 1):
                t = i / rows
                rr, zz = 1.9 * math.sin(t * 1.35), 1.0 + 1.0 * math.cos(t * 1.35)
                for q in np.linspace(a0, a1, 4):
                    v.append((rr * math.cos(q), rr * math.sin(q), zz - .10 * t * math.sin(math.pi * (q - a0) / (a1 - a0))))
            fc = [(i * 4 + q, i * 4 + q + 1, (i + 1) * 4 + q + 1, (i + 1) * 4 + q) for i in range(rows) for q in range(3)]
            g.add(v, fc + [f_[::-1] for f_ in fc][:0], m if j % 2 else wh)
        g.cyl(.05, 3.6, (0, 0, .4), mat(STEEL, "metal"), seg=8)
        g.tube([(0, 0, -1.3), (0, 0, -1.6), (.15, 0, -1.8), (.35, 0, -1.7), (.38, 0, -1.5)], .08, mat(DWOOD, "wood"), seg=8)
    elif kind == "shoe":
        g.zloft([(0, .34, .78), (.12, .34, .78)], wh, e=2.6, seg=22)
        g.zloft([(.12, .32, .74), (.35, .31, .70)], m, e=2.6, seg=22)
        g.zloft([(.3, .30, .42), (.8, .27, .34)], m, at=(0, .28, 0), e=2.6, seg=20)
        for i in range(3):
            g.box((.34, .06, .05), (0, -.12 - i * .16, .42 - i * .04), wh)
    elif kind == "ball":
        g.ball(.75, (0, 0, 0), wh, seg=20)
        for j in range(6):
            a = j * math.pi / 3
            g.ball(.76, (0, 0, 0), m if j % 2 else mat(CLOTHC[(k + 3) % 8], "cloth"), scale=(.42, 1.0, 1.005), r=(0, 0, a), seg=14)
    elif kind == "book":
        g.rbox((1.2, .3, 1.6), (0, 0, 0), m, .05)
        g.box((1.1, .22, 1.62), (.07, 0, 0), wh)
        g.box((.7, .02, .3), (0, -.16, .3), br)
    elif kind == "glove":
        g.rbox((.62, .28, .7), (0, 0, 0), m, .12)
        for i in range(4):
            g.tube([(-.23 + i * .155, 0, .3), (-.27 + i * .18, 0, .72 + .1 * (i in (1, 2)))], .085, m, seg=8)
        g.tube([(.3, 0, -.1), (.55, 0, .22)], .09, m, seg=8)
        g.torus(.28, .09, (0, 0, -.4), wh, sc=(1, .55), seg=16)
    elif kind == "glasses":
        for s in (-1, 1):
            g.torus(.34, .05, (s * .42, 0, 0), dk, r=UP, seg=20)
            g.tube([(s * .76, 0, .05), (s * .8, .8, .05), (s * .8, 1.0, -.12)], .04, dk, seg=6)
        g.tube([(-.1, 0, .08), (.1, 0, .08)], .04, dk, seg=6)
    elif kind == "suitcase":
        g.rbox((2.2, .7, 1.5), (0, 0, 0), mat([(.34, .17, .07), (.12, .24, .22), (.42, .09, .07)][k % 3], "leather"), .14)
        for s in (-1, 1):
            g.box((.16, .76, 1.54), (s * .65, 0, 0), dk)
            g.box((.2, .06, .2), (s * .65, -.38, .3), br)
        g.tube([(-.35, 0, .75), (-.3, 0, 1.0), (.3, 0, 1.0), (.35, 0, .75)], .07, dk, seg=8)
        g.box((.5, .02, .36), (.1, -.36, -.2), mat(c, "paper") if False else wh)
    elif kind == "clock":
        g.cyl(.7, .4, (0, 0, 0), m, r=UP, seg=28)
        g.cyl(.6, .05, (0, -.2, 0), mat((.9, .88, .8)), r=UP, seg=28)
        g.box((.06, .03, .42), (0, -.24, .18), dk)
        g.box((.3, .03, .06), (.13, -.24, 0), dk)
        for s in (-1, 1):
            g.ball(.24, (s * .4, 0, .72), br, scale=(1, 1, .8), seg=12)
            g.tube([(s * .35, 0, -.5), (s * .55, 0, -.85)], .06, br, seg=6)
    elif kind == "hat":
        g.cyl(.95, .08, (0, 0, -.3), m, seg=28)
        g.zloft([(-.3, .56, .56), (.45, .5, .5), (.6, .36, .36)], m, e=2, seg=24)
        g.torus(.56, .08, (0, 0, -.18), dk, seg=24)
    elif kind == "duck":
        y = mat((.95, .66, .04), "leather")
        g.ball(.6, (0, 0, -.2), y, scale=(1, 1.25, .8), seg=16)
        g.ball(.4, (0, -.4, .5), y, seg=14)
        g.ball(.18, (0, -.8, .45), mat((.9, .28, .03), "leather"), scale=(1.2, 1, .45), seg=10)
        for s in (-1, 1):
            g.ball(.06, (s * .17, -.73, .62), dk, seg=6)
    elif kind == "tooth":
        w = mat((.93, .90, .80), "leather")
        g.rbox((1.5, 1.2, 1.1), (0, 0, .3), w, .34, seg=5)
        for a in (-1, 1):
            g.ball(.34, (a * .36, -.12, .82), w, scale=(1, 1, .6), seg=14)
            g.zloft([(-1.25, .08, .08), (-.7, .24, .24), (0, .36, .42)], w, at=(a * .38, 0, 0), e=2.2, seg=16)
    elif kind == "bike":
        rd = mat(c, "metal")
        for s in (-1, 1):
            g.torus(1.0, .10, (s * 1.45, 0, 0), dk, r=UP, seg=30)
            for j in range(8):
                a = j * math.pi / 4
                g.tube([(s * 1.45, 0, 0), (s * 1.45 + math.cos(a), 0, math.sin(a))], .018, mat(STEEL, "metal"), seg=4)
        for a, b in (((-1.45, 0), (-.5, 1.3)), ((-.5, 1.3), (.9, 1.35)), ((.9, 1.35), (0, -.1)), ((0, -.1), (-.5, 1.3)), ((0, -.1), (-1.45, 0)), ((1.45, 0), (.8, 1.9))):
            g.tube([(a[0], 0, a[1]), (b[0], 0, b[1])], .08, rd, seg=8)
        g.rbox((.7, .3, .14), (-.62, 0, 1.6), dk, .06)
        g.tube([(.8, -.5, 2.0), (.8, .5, 2.0)], .06, dk, seg=6)
    elif kind == "piano":
        w = mat((.075, .03, .018), "wood")
        g.rbox((5.4, 1.7, 4.2), (0, .3, 0), w, .12)
        g.rbox((5.6, 2.0, .2), (0, .2, 2.15), w, .06)
        g.rbox((5.2, 1.2, .35), (0, -1.0, -.4), w, .08)
        g.box((4.7, .85, .1), (0, -1.1, -.18), mat((.90, .88, .80)))
        for j in range(24):
            g.box((.015, .86, .11), (-2.3 + j * .2, -1.1, -.175), dk)
            if j % 7 not in (2, 6):
                g.box((.11, .5, .12), (-2.2 + j * .2, -.92, -.10), dk)
        for s in (-1, 1):
            g.rbox((.35, .35, 1.7), (s * 2.4, -1.35, -1.3), w, .08)
            g.tube([(s * 1.3, -.6, 1.1), (s * 1.3, -1.1, 1.1)], .06, br, seg=6)
            g.cyl(.07, .4, (s * 1.3, -1.1, 1.35), wh, seg=8)
        g.rbox((2.4, .06, 1.2), (0, -.58, 1.0), mat((.14, .055, .03), "wood"), .04)
    _LOST[kind, k] = g
    return g


def lost_thing(x, y, z, p, rng):
    """One lost thing, centre at z: "kind" sock | key | teddy | umbrella | shoe | ball | book | glove | glasses | suitcase | clock | hat | duck | tooth | bike | piano, "k" 0-7 colour, "scale", "turn" [rx, ry, rz] degrees."""
    kd, k = p.get("kind", "sock"), int(p.get("k", 0))
    o = put(shared(("lost", kd, k), lambda: _lost(kd, k)), "lost", (x, y, z), 0, p.get("scale", 1.0))
    o.rotation_euler = [math.radians(a) for a in p.get("turn", (0, 0, 0))]
    return [o]


def lost_rain(x, y, z, p, rng):
    """Falling lost things in a box "w" x "d" x "h" (z = its floor), "count"; "clear": radius round the centre that stays empty.
    Needs "drift": {"axis": "z", "v": -9, "lo": z - h, "span": h}. "kinds" list."""
    w, d, h, r, g = p.get("w", 60.0), p.get("d", 60.0), p.get("h", 40.0), random.Random(int(p.get("seed", 1))), Geo()
    ks = p.get("kinds", THINGS)
    i = 0
    while i < int(p.get("count", 60)):
        a, b = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2)
        if math.hypot(a, b) < p.get("clear", 0):
            continue
        c, tr = r.uniform(0, h), [r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(0, 6.28)]
        src = _lost(ks[i % len(ks)], r.randrange(8))
        for q in (0, h):
            _merge(g, src, (a, b, c + q), p.get("scale", 1.0) * r.uniform(.85, 1.2), tr)
        i += 1
    return [put(g, "beam", (x, y, z))]


def lost_heap(x, y, z, p, rng):
    """Heap of lost things, radius "r", height "h", "count", "seed", "kinds"."""
    R, h, r, g = p.get("r", 3.0), p.get("h", 1.6), random.Random(int(p.get("seed", 1))), Geo()
    ks = [k for k in p.get("kinds", THINGS) if k != "umbrella"]
    g.ball(1.0, (0, 0, 0), mat((.22, .10, .06), "cloth"), scale=(R * .85, R * .85, h * .85), seg=20)
    for i in range(int(p.get("count", 40))):
        q, a = math.sqrt(r.random()), r.uniform(0, 6.283)
        _merge(g, _lost(ks[i % len(ks)], r.randrange(8)), (R * q * math.cos(a), R * q * math.sin(a), h * math.sqrt(max(0, 1 - q * q)) * .95 + .12), r.uniform(.7, 1.0), (r.uniform(-1.5, 1.5), r.uniform(-1.5, 1.5), r.uniform(0, 6.28)))
    return [put(g, "lostheap", (x, y, z))]


def storm_eye(x, y, z, p, rng):
    """Lid of swirling purple clouds, z = its underside, radius "r", with a hole "hole" wide full of warm light in the centre; "power". Turn it with "spin" axis z."""
    g, r, R, h0 = Geo(), random.Random(12), p.get("r", 190.0), p.get("hole", 9.0)
    ms = [mat(c, "cloth", glow=gl) for c, gl in (((.17, .055, .30), .30), ((.26, .085, .40), .34), ((.42, .14, .46), .40), ((.10, .035, .20), .25))]
    warm = mat((1.0, .55, .38), "cloth", glow=1.1)
    for k in range(int(p.get("count", 330))):
        t = k / p.get("count", 330)
        arm, q = k % 5, h0 * 1.35 + (R - h0) * t ** 1.5
        a = arm * 2 * math.pi / 5 + math.log(q / h0) * 2.1 + r.uniform(-.22, .22)
        s = 2.6 + q * .13 * r.uniform(.8, 1.3)
        g.ball(s, (q * math.cos(a), q * math.sin(a), s * .45 + r.uniform(-1, 1) * (1 + q * .02)), warm if q < h0 * 1.75 and k % 2 else ms[(arm + k // 7) % 4], scale=(1.5, .95, .5), r=(0, 0, a + 1.3), seg=12)
    g.cyl(R, .5, (0, 0, 16), ms[3], seg=60)
    out = [put(g, "cloud", (0, 0, 0))]
    d = Geo()
    d.cyl(h0 * 1.5, .3, (0, 0, 7), mat((1.0, .86, .62), glow=5), seg=40)
    out.append(put(d, "beam", (0, 0, 0)))
    root = _root(x, y, z)
    for o in out:
        o.parent = root
    if p.get("power", 0):
        out.append(_light((0, 0, -4), p["power"], (1, .78, .50), h0 * .8))
        out[-1].parent = root
    return [root]


def light_shaft(x, y, z, p, rng):
    """Shaft of warm light from z down "h", radius "r" at the top, "r2" below."""
    g, h = Geo(), p.get("h", 40.0)
    g.zloft([(-h, p.get("r2", 12.0), p.get("r2", 12.0)), (0, p.get("r", 8.0), p.get("r", 8.0))], W._light_mat("shaftlight", (1.0, .78, .48), p.get("strength", .5), .32), e=2, seg=40)
    return [W._ghost(put(g, "beam", (x, y, z)))]


DOORC = [(.60, .10, .08), (.08, .30, .42), (.78, .55, .10), (.14, .36, .18), (.70, .66, .56), (.44, .20, .42), (.36, .19, .09), (.80, .34, .12)]


def junk_house(x, y, z, p, rng):
    """House nailed together from lost things: walls of old doors, tin roof, umbrella awning, windows from everywhere. "k" = mix, "w" 13, "h" 9 (roof edge), "lit", "roof" pitch | flat."""
    k, w, h, lit = int(p.get("k", 0)), p.get("w", 13.0), p.get("h", 9.0), p.get("lit", True)

    def make():
        g, r = Geo(), random.Random(50 + k)
        d, dk, br = 9.0, mat((.13, .07, .04), "wood"), mat(GOLD, "metal")
        g.box((w - .4, d - .4, h), (0, 0, h / 2), mat((.28, .15, .08), "wood"))
        n = max(3, round(w / 2.6))
        for fy, L, ax in ((-d / 2, w, 0), (-w / 2, d, 1), (w / 2, d, 1)):   # doors as wall panels, two rows
            m_ = max(3, round(L / 2.6))
            for j in range(2 if h > 7 else 1):
                for i in range(m_):
                    c = DOORC[r.randrange(8)]
                    s, u = L / m_, -L / 2 + L * (i + .5) / m_
                    at, sz = ((u, fy, h / 4 + j * h / 2), (s - .1, .3, h / 2 - .1)) if ax == 0 else ((fy, u, h / 4 + j * h / 2), (.3, s - .1, h / 2 - .1))
                    g.rbox(sz, at, mat(c, "wood"), .05, seg=1)
                    sg = -1 if (ax == 0 or fy < 0) else 1
                    for zz in (-.24, .22):
                        q = (s - .8, .1, h * .17)
                        g.rbox(q if ax == 0 else (q[1], q[0], q[2]), (at[0] + (0 if ax == 0 else sg * .17), at[1] + (sg * .17 if ax == 0 else 0), at[2] + zz * h / 2), mat(tuple(a * .75 for a in c), "wood"), .04, seg=1)
                    g.ball(.13, (at[0] + (s * .32 if ax == 0 else sg * .3), at[1] + (sg * .3 if ax == 0 else s * .32), at[2] - .1), br, seg=8)
        fy = -d / 2 - .2
        g.rbox((3.0, .35, 6.0), (-w * .22, fy, 3.0), mat(DOORC[(k + 1) % 8], "wood"), .1)   # the door that is really used
        g.rbox((3.6, .3, .4), (-w * .22, fy, 6.2), dk, .06)
        g.ball(.17, (-w * .22 + 1.1, fy - .3, 2.9), br, seg=10)
        gl = mat((1.0, .72, .36), glow=2.2) if lit else mat((.10, .08, .14), "leather")
        g.rbox((3.0, .3, 2.6), (w * .24, fy, 4.2), mat((.8, .78, .7), "wood"), .08)
        g.box((2.5, .32, 2.1), (w * .24, fy - .03, 4.2), gl)
        g.box((.12, .4, 2.1), (w * .24, fy - .05, 4.2), dk)
        if h > 7:
            g.cyl(1.0, .3, (-w * .18, fy, h - 1.7), gl, r=UP, seg=26)
            g.torus(1.05, .16, (-w * .18, fy - .1, h - 1.7), br, r=UP, seg=26)
        for i in range(3):   # umbrellas as awning
            _merge(g, _lost("umbrella", (k + i * 3) % 8), (-w * .34 + i * w * .32, fy - 1.0, 5.3 + (i % 2) * .4), 1.15, (.35, 0, i * 1.1))
        tin = [mat(c, "metal") for c in ((.40, .16, .09), (.34, .36, .38), (.48, .24, .12), (.24, .34, .34))]
        if p.get("roof", "pitch") == "pitch":
            for s in (-1, 1):
                for i in range(5):
                    g.rbox((w / 5 + .5, 6.0, .16), (-w / 2 + w * (i + .5) / 5, s * 2.5, h + 1.55 + .04 * (i % 2)), tin[(i + k + (s > 0)) % 4], .04, r=(-s * .56, 0, r.uniform(-.04, .04)), seg=1)
            g.poly([(-4.4, 0), (4.4, 0), (0, 2.9)], .2, mat((.28, .15, .08), "wood"), at=(-w / 2, 0, h), r=(0, 0, 1.5708))
            g.poly([(-4.4, 0), (4.4, 0), (0, 2.9)], .2, mat((.28, .15, .08), "wood"), at=(w / 2 - .2, 0, h), r=(0, 0, 1.5708))
        else:
            g.rbox((w + .8, d + .8, .35), (0, 0, h + .15), tin[1], .06)
        g.cyl(.4, 3.4, (w * .3, 1.6, h + 2.4), tin[1], seg=14)
        g.zloft([(0, .75, .75), (.5, .1, .1)], tin[0], at=(w * .3, 1.6, h + 4.2), e=2, seg=14)
        for i in range(7):   # small things stuck to the wall
            _merge(g, _lost(["clock", "hat", "glove", "key", "shoe", "teddy", "sock"][(i + k) % 7], (i + k) % 8), (-w / 2 + .9 + i * (w - 1.8) / 6, fy - .35, h - .2 - (i % 2) * .8), .62, (0, r.uniform(-.4, .4), 0))
        return g
    out = [put(shared(("junkhouse", k, w, h, lit, p.get("roof", "pitch")), make), "junkhouse", (x, y, z))]
    if lit and p.get("power", 0):
        out.append(_light((x + 2, y - 8, z + 5), p["power"], (1, .68, .38), .5))
    return out


def welcome_arch(x, y, z, p, rng):
    """Wooden arch over the road, 20 wide, sign "text" hanging in the middle at z 12; suitcases at the posts."""
    g, w = Geo(), mat((.34, .19, .09), "wood")
    for s in (-1, 1):
        g.rbox((1.0, 1.0, 14.6), (s * 10, 0, 7.3), w, .12)
        g.tube([(s * 10, 0, 10.2), (s * 7.6, 0, 13.6)], .3, w, seg=8)
        for i in range(3):
            _merge(g, _lost("suitcase", i), (s * (12.0 + .2 * i), -.3 * i, .8 + i * 1.5), 1.2 - .1 * i, (0, 0, .3 * i))
        _merge(g, _lost("teddy", 1), (s * 12.0, 0, 5.2), 1.0)
    g.rbox((22.5, 1.0, 1.0), (0, 0, 14.0), w, .12)
    for i, zz in enumerate((9.9, 11.0, 12.1)):
        g.rbox((15.0 - (i % 2) * .5, .4, 1.06), (.1 * i, -.1, zz), mat([(.62, .44, .24), (.56, .38, .20), (.66, .48, .27)][i], "wood"), .06)
    for s in (-1, 1):
        g.tube([(s * 6, 0, 13.6), (s * 6, 0, 12.4)], .08, mat(IRON, "metal"), seg=6)
    for i in range(12):
        g.ball(.24, (-7.1 + i * 1.29, -.45, 12.95), mat([(1, .75, .35), (1, .35, .30), (.4, .8, 1)][i % 3], glow=4), seg=10)
    import sets
    return [put(g, "welcomearch", (x, y, z)), sets._text("wat", p.get("text", "WELCOME BACK"), (x, y - .33, z + 10.95), 1.9, (.10, .035, .02, 1), emit=0)]


def scrap_tower(x, y, z, p, rng):
    """Old wooden water tower: legs with braces, deck at z 24 (front edge y - 8.5, 19 wide) with a low railing at the sides, red tank behind, ladder in front at x -5, 37 high."""
    g, w, w2, ir = Geo(), mat((.30, .16, .08), "wood"), mat((.42, .25, .13), "wood"), mat((.20, .19, .19), "metal")
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.tube([(sx * 9.6, sy * 8.0, 0), (sx * 7.6, sy * 6.4, 23.6)], .55, w, seg=10)
    for zz in (0, 8, 16):
        a, b = 9.6 - zz / 23.6 * 2.0, 9.6 - (zz + 8) / 23.6 * 2.0
        for sy in (-1, 1):
            g.tube([(-a, sy * a * .83, zz + .3), (b, sy * b * .83, zz + 7.6)], .16, ir, seg=6)
            g.tube([(a, sy * a * .83, zz + .3), (-b, sy * b * .83, zz + 7.6)], .16, ir, seg=6)
            g.tube([(-b, sy * b * .83, zz + 7.7), (b, sy * b * .83, zz + 7.7)], .3, w, seg=8)
            g.tube([(sy * b, -b * .83, zz + 7.7), (sy * b, b * .83, zz + 7.7)], .3, w, seg=8)
    n = 14
    for i in range(n):
        g.rbox((19.0 / n - .06, 17, .4), (-9.5 + 19.0 * (i + .5) / n, 0, 23.8), mat(tuple(c * (.8 + .1 * (i * 5 % 4)) for c in (.42, .26, .14)), "wood"), .04, seg=1)
    for s in (-1, 1):
        for i in range(5):
            g.rbox((.24, .24, 2.6), (s * 9.2, -8 + i * 4, 25.2), w2, .05)
        g.rbox((.2, 16.4, .24), (s * 9.2, 0, 26.4), w2, .05)
    R = 5.6
    for i in range(30):   # tank: staves and hoops
        a = i * 2 * math.pi / 30
        g.rbox((1.2, .35, 9.4), (R * math.cos(a), 2.6 + R * math.sin(a), 28.8), mat(tuple(c * (.82 + .09 * (i * 7 % 4)) for c in (.50, .13, .08)), "wood"), .05, r=(0, 0, a + 1.5708), seg=1)
    for zz in (25, 28, 31, 33):
        g.torus(R + .22, .13, (0, 2.6, zz), ir, seg=48)
    g.zloft([(33.4, 6.4, 6.4), (33.7, 6.4, 6.4), (37, .5, .5), (37.4, .2, .2)], mat((.26, .28, .30), "metal"), at=(0, 2.6, 0), e=2, seg=30)
    for s in (-1, 1):
        g.tube([(-5 + s * .8, -9.6, 0), (-5 + s * .8, -8.9, 27)], .13, ir, seg=8)
    for i in range(30):
        g.tube([(-5.8, -9.6 + .7 * i / 30, .6 + i * .88), (-4.2, -9.6 + .7 * i / 30, .6 + i * .88)], .09, ir, seg=6)
    for i, (kd, a, b, c) in enumerate((("sock", 7.4, -7.2, 24.3), ("teddy", 8.0, -4.4, 25.0), ("suitcase", 7.7, -2.0, 24.8), ("shoe", -7.8, -6.6, 24.05), ("duck", -8.2, -4.0, 24.7), ("book", -7.4, -2.4, 24.2), ("hat", 6.6, -5.6, 24.4))):
        _merge(g, _lost(kd, i), (a, b, c), .9, (0, 0, i * .8))
    import sets
    return [put(g, "scraptower", (x, y, z)), sets._text("sct", p.get("text", "LOST & FOUND"), (x, y - 3.42, z + 30.0), 1.05, (.85, .80, .68, 1), emit=0)]


def climb_rope(x, y, z, p, rng):
    """Climbing rope, orange with blue flecks, hanging straight from z down "len"; ends in a loop."""
    L, g = p.get("len", 30.0), Geo()
    pts = [(.05 * math.sin(t * 9), .05 * math.cos(t * 7), -L * t) for t in np.linspace(0, 1, 26)]
    g.tube(pts, .15, mat((.90, .34, .04), "knit"), seg=9)
    b = mat((.08, .22, .55), "knit")
    for i in range(int(L * 1.1)):
        zz = -i / 1.1 - .3
        g.tube([(.16 * math.cos(q), .16 * math.sin(q), zz + q * .06) for q in np.linspace(i, i + 2.4, 6)], .035, b, seg=4)
    g.torus(.55, .15, (0, 0, -L - .5), mat((.90, .34, .04), "knit"), r=UP, seg=22)
    g.cyl(.24, .7, (0, 0, -L + .1), b, seg=12)
    return [put(g, "climbrope", (x, y, z))]


def _torch(g, at=(0, 0, 0), on=True):
    ye, dk = mat((.92, .62, .02), "leather"), mat((.05, .05, .06), "leather")
    x, y, z = at
    g.cyl(.34, 1.7, (x, y, z), ye, r=(1.57, 0, 0), seg=22)
    for k in range(4):
        g.torus(.35, .045, (x, y + .3 + k * .16, z), dk, r=(1.57, 0, 0), seg=20)
    g.cyl(.34, .5, (x, y - 1.05, z), ye, r=(1.57, 0, 0), r2=.55, seg=24)
    g.torus(.56, .09, (x, y - 1.3, z), dk, r=(1.57, 0, 0), seg=24)
    g.cyl(.48, .06, (x, y - 1.3, z), mat((1.0, .93, .72), glow=14) if on else mat((.6, .62, .6)), r=(1.57, 0, 0), seg=24)
    g.rbox((.2, .3, .12), (x, y - .4, z + .38), mat((.7, .05, .04)), .04)
    for a, b, w, h in ((-.10, 0, .07, .46), (.02, .2, .26, .07), (0, 0, .22, .07), (.02, -.2, .26, .07)):   # letter E on the side (+x)
        g.box((.02, w, h), (x + .345, y + .05 + a, z + b), dk)


def e_torch(x, y, z, p, rng):
    """Eli's chunky yellow flashlight with a black E on the right side, lying at z, lens to -y, 3 long; "on" with a beam "len", "power"."""
    g, on, s = Geo(), p.get("on", True), p.get("scale", 1.0)
    _torch(g, (0, 0, .5), on)
    out = [put(g, "etorch", (0, 0, 0))]
    if on:
        q, L = Geo(), p.get("len", 12.0)
        Xv, Zv = np.array([1., 0, 0]), np.array([0, 0, 1.])
        q.rings([((0, -1.35 - L * t, .5 + .08 * L * t), Xv, Zv, .5 + L * .22 * t, .5 + L * .16 * t) for t in np.linspace(0, 1, 6)], W._light_mat("torchbeam", (1.0, .86, .55), 1.1, .42), e=2, seg=30)
        out.append(W._ghost(put(q, "beam", (0, 0, 0))))
        if p.get("power", 160):
            out.append(_light((0, -3.0, 1.6), p.get("power", 160), (1, .86, .6), .3))
    root = _root(x, y, z)
    for o in out:
        o.parent = root
    root.scale = (s,) * 3
    return [root]


def _h_torch(g):
    _torch(g, (0, -.3, 0), True)


def lost_poster(x, y, z, p, rng):
    """Old folded MISSING poster, 3 x 4 ("scale"), centre at z: drawn portrait of "who", "name", "line"."""
    from PIL import Image, ImageDraw
    c, H = 600, 800
    im = Image.new("RGBA", (c, H), (222, 208, 170, 255))
    d, r = ImageDraw.Draw(im), random.Random(2)
    for _ in range(60):
        a, b, q = r.randrange(c), r.randrange(H), r.randrange(8, 60)
        d.ellipse((a - q, b - q, a + q, b + q), fill=(214 + r.randrange(-6, 9), 199 + r.randrange(-6, 9), 158 + r.randrange(-6, 9), 255))
    d.rectangle((14, 14, c - 15, H - 15), outline=(120, 96, 60, 255), width=5)
    d.rectangle((30, 30, c - 31, 158), fill=(168, 22, 22, 255))
    d.text((c / 2, 95), "MISSING", font=W2._font(124), fill=(255, 250, 240, 255), anchor="mm")
    po = portrait(_custom(p.get("who", "LittleMilo")), 420, 400, bg=(120, 160, 188), expr="smile")
    im.paste(po, (90, 186))
    d.rectangle((88, 184, 511, 587), outline=(90, 70, 46, 255), width=6)
    d.text((c / 2, 640), p.get("name", "MILO, AGE 5"), font=W2._font(70), fill=(40, 26, 18, 255), anchor="mm")
    d.text((c / 2, 716), p.get("line", "ONE RED SHOE"), font=W2._font(44), fill=(110, 40, 30, 255), anchor="mm")
    for b in (H // 3, 2 * H // 3):   # fold marks
        d.line((0, b, c, b + 3), fill=(176, 158, 118, 255), width=6)
        d.line((0, b + 6, c, b + 9), fill=(238, 228, 200, 255), width=4)
    d.line((c // 2, 0, c // 2 + 3, H), fill=(176, 158, 118, 255), width=5)
    root = _root(x, y, z)
    g = Geo()
    g.box((3.0, .03, 4.0), (0, .03, 0), mat((.70, .64, .50)))
    for o in (put(g, "lostposter", (0, 0, 0)), W2._picture("losttop", im, 3.0, 4.0, (0, -.01, 0), glow=.12)):
        o.parent = root
    root.scale = (p.get("scale", 1.0),) * 3
    return [root]


def big_wheel(x, y, z, p, rng):
    """Ferris wheel, wheel radius 15, hub at z 18, 12 gondolas, rows of bulbs. "part": "stand" | "wheel" (hub at z 0, turn it with "keys" tilt)."""
    g = Geo()
    if p.get("part", "stand") == "stand":
        m = mat((.62, .60, .66), "metal")
        for yy in (-2.2, 2.2):
            for s in (-1, 1):
                g.tube([(s * 9, yy, 0), (0, yy, 18)], .5, m, seg=10)
            g.tube([(-5, yy, 8), (5, yy, 8)], .3, m, seg=8)
        g.rbox((22, 9, 1.0), (0, 0, .5), mat((.36, .10, .14), "wood"), .1)
        g.cyl(1.2, 5.6, (0, 0, 18), mat(GOLD, "metal"), r=UP, seg=24)
        return [put(g, "wheelstand", (x, y, z))]
    m, bl = mat((.75, .72, .78), "metal"), [mat(c, glow=5) for c in ((1, .72, .30), (1, .30, .36), (.35, .80, 1))]
    for yy in (-1.5, 1.5):
        g.torus(15, .24, (0, yy, 0), m, r=UP, seg=72)
        g.torus(10, .16, (0, yy, 0), m, r=UP, seg=60)
        for k in range(12):
            a = k * math.pi / 6
            g.tube([(0, yy, 0), (15 * math.cos(a), yy, 15 * math.sin(a))], .16, m, seg=7)
            for j in range(1, 7):
                g.ball(.26, (j * 2.35 * math.cos(a), yy - .25, j * 2.35 * math.sin(a)), bl[(k + j) % 3], seg=8)
        for k in range(48):
            a = k * math.pi / 24
            g.ball(.27, (15 * math.cos(a), yy - .3, 15 * math.sin(a)), bl[k % 3], seg=8)
    for k in range(12):
        a = k * math.pi / 6
        q, c = (15 * math.cos(a), 0, 15 * math.sin(a)), mat(CLOTHC[k % 8], "metal")
        g.zloft([(-3.4, 1.0, .9), (-3.0, 1.5, 1.3), (-1.9, 1.6, 1.4)], c, at=q, e=3, seg=18)
        for s in (-1, 1):
            g.tube([(q[0] + s * 1.4, 0, q[2] - 1.9), (q[0] + s * 1.2, 0, q[2] - .2)], .09, m, seg=6)
        g.zloft([(-.3, 1.8, 1.6), (.4, .3, .3)], c, at=q, e=2.4, seg=18)
    return [put(g, "bigwheel", (x, y, z))]


def tin_roof(x, y, z, p, rng):
    """Flat roof terrace at z = 0: 24 x 18, boards and tin, low wall at the back made of old doors with a shelf of found things, "gap" none."""
    g, r = Geo(), random.Random(9)
    for i in range(16):
        g.rbox((1.44, 18, .3), (-11.25 + i * 1.5, 0, -.15), mat(tuple(c * (.8 + .1 * (i * 5 % 4)) for c in (.46, .30, .18)), "wood"), .03, seg=1)
    for i in range(9):
        c = DOORC[(i * 3) % 8]
        g.rbox((2.55, .3, 3.0), (-10.7 + i * 2.67, 8.8, 1.5), mat(c, "wood"), .06)
        g.rbox((1.7, .1, 1.9), (-10.7 + i * 2.67, 8.6, 1.5), mat(tuple(q * .75 for q in c), "wood"), .04)
        g.ball(.13, (-9.8 + i * 2.67, 8.5, 1.4), mat(GOLD, "metal"), seg=8)
    g.rbox((24, 1.3, .22), (0, 8.4, 3.15), mat((.34, .19, .09), "wood"), .05)
    ks = ["teddy", "clock", "book", "duck", "suitcase", "shoe", "hat", "ball", "book", "glove", "clock", "teddy", "hat"]
    for i, kd in enumerate(ks):
        _merge(g, _lost(kd, i), (-11 + i * 1.85, 8.4, 3.28 + {"teddy": 1.0, "clock": .85, "book": .8, "duck": .68, "suitcase": .78, "shoe": 0, "hat": .34, "ball": .75, "glove": .45}[kd] * .9), .9, (0, 0, r.uniform(-.4, .4)))
    for s in (-1, 1):
        g.rbox((.4, 18, .5), (s * 12, 0, .25), mat((.34, .36, .38), "metal"), .06)
    g.rbox((24.4, .4, .5), (0, -9, .25), mat((.34, .36, .38), "metal"), .06)
    g.box((24, 18, 9), (0, 0, -4.9), mat((.30, .17, .09), "wood"))
    return [put(g, "tinroof", (x, y, z))]


def catch_net(x, y, z, p, rng):
    """Big landing net leaning on something: pole 6.5 long, hoop, net bag."""
    g, m = Geo(), mat((.80, .76, .62), "knit")
    g.cyl(.11, 6.5, (0, 0, 3.25), mat((.62, .44, .24), "wood"), seg=10)
    g.torus(1.3, .09, (0, 0, 7.75), mat(STEEL, "metal"), r=UP, seg=30)
    for k in range(12):
        a = k * math.pi / 6
        g.tube([(1.3 * math.cos(a) * (1 - t * .7), 2.2 * t, 7.75 + 1.3 * math.sin(a) * (1 - t * .7) - .7 * t * t) for t in np.linspace(0, 1, 6)], .03, m, seg=4)
    for t in (.25, .5, .75, 1):
        g.torus(1.3 * (1 - t * .7), .03, (0, 2.2 * t, 7.75 - .7 * t * t), m, r=UP, seg=22)
    return [put(g, "catchnet", (x, y, z))]


def harness(g, chest):
    """Climbing harness (accessory "harness" in figure.py): belt, chest straps, carabiners, coil of rope."""
    m, st = mat((.72, .06, .05), "cloth"), mat(STEEL, "metal")
    g.torus(1.0, .13, (0, 0, 2.12), m, sc=(1.0, .72), seg=36)
    for s in (-1, 1):
        g.tube([chest(s * .55, 3.95, .12), chest(s * .34, 3.2, .13), chest(s * .12, 2.5, .13)], .085, m, seg=8)
        g.torus(.13, .035, (s * .62, -.72, 1.95), st, r=(1.57, 0, .3 * s), sc=(1, 1.7), seg=14)
    g.torus(.17, .05, chest(0, 2.5, .22), st, r=(1.57, 0, 0), seg=16)


def goggles(g, hz):
    """Pilot's goggles pushed up on the forehead (accessory "goggles" in figure.py)."""
    lt, br = mat((.13, .06, .03), "leather"), mat(BRASS, "metal")
    for s in (-1, 1):
        g.cyl(.25, .16, (s * .30, -.76, hz + .44), lt, r=(1.35, 0, 0), seg=22)
        g.torus(.24, .05, (s * .30, -.85, hz + .46), br, r=(1.35, 0, 0), seg=22)
        g.cyl(.20, .03, (s * .30, -.86, hz + .46), mat((.35, .60, .72), "glass"), r=(1.35, 0, 0), seg=20)
        g.tube([(s * .52, -.70, hz + .44), (s * .82, -.25, hz + .46), (s * .80, .35, hz + .42), (0, .84, hz + .38)], .07, lt, seg=6)
    g.tube([(-.08, -.80, hz + .44), (.08, -.80, hz + .44)], .05, br, seg=6)


def lost_box(x, y, z, p, rng):
    """The town seen from high above: a giant cardboard box round it, "w" x "d", walls "h" high, flaps folded out, label LOST & FOUND on the flap to the camera."""
    g, w, d, h = Geo(), p.get("w", 130.0), p.get("d", 130.0), p.get("h", 16.0)
    c1, c2 = mat((.46, .27, .12), "cloth"), mat((.54, .33, .16), "cloth")
    for s in (-1, 1):
        g.box((w, 1.6, h), (0, s * d / 2, h / 2), c1)
        g.box((1.6, d, h), (s * w / 2, 0, h / 2), c1)
        g.box((w - 2, 34, .8), (0, s * (d / 2 + 16.4), h - 2.6), c2, r=(-s * .16, 0, 0))
        g.box((34, d - 2, .8), (s * (w / 2 + 16.4), 0, h - 2.6), c2, r=(0, s * .16, 0))
        g.box((w - 2, 3.4, .1), (0, s * (d / 2 + 16.4), h - 2.1), mat((.62, .46, .26), "leather"), r=(-s * .16, 0, 0))
    out = [put(g, "lostbox", (x, y, z))]
    import sets
    t = sets._text("lbt", p.get("text", "LOST & FOUND"), (x, y - d / 2 - 17.5, z + h - .9), 13.0, (.10, .03, .02, 1), emit=0)
    t.rotation_euler = (-.0 + .16, 0, 0)
    return out + [t]


def _h_red_shoe(g):
    _merge(g, _lost("shoe", 0), (0, -.35, -.1), .62, (0, 0, 1.3))


P.HELD.update({"e_torch": _h_torch, "red_shoe": _h_red_shoe})
PIECES.update({"lost_thing": lost_thing, "lost_rain": lost_rain, "lost_heap": lost_heap, "storm_eye": storm_eye, "light_shaft": light_shaft, "junk_house": junk_house, "welcome_arch": welcome_arch,
               "scrap_tower": scrap_tower, "climb_rope": climb_rope, "e_torch": e_torch, "lost_poster": lost_poster, "big_wheel": big_wheel, "tin_roof": tin_roof, "lost_box": lost_box, "catch_net": catch_net})
