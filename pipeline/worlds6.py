"""Models for whole story worlds, part 6: the town of beds and monsters (ep35), the board game town (ep36), the town of word jars (ep37).

Same conventions as worlds.py .. worlds5.py: figure scale, front towards -Y, PIECES maps a piece type to
fn(x, y, z, p, rng) -> objects; sets.py applies "rot".
"""
import math
import random

import bpy
import numpy as np

import figure
import props3d as P
import worlds as W
import worlds2 as W2
import worlds5 as W5
from geo import Geo, mat, rot
from props3d import BLACK, BRASS, DWOOD, STEEL, WHITE, WOOD, put, shared
from worlds2 import GOLD, PAPER, UP, _light
from worlds5 import _hang, _merge, _root

PIECES = {}


def _loop(o, path, keys, sec, phase=0.0, fps=24, index=-1):
    """Endless loop of a property: keys = [(share of the loop, value)]."""
    for q, v in keys:
        if index >= 0:
            getattr(o, path)[index] = v
        else:
            setattr(o, path, v)
        o.keyframe_insert(path, index=index, frame=1 + (q - phase) * sec * fps)
    from render import all_fcurves
    for fc in all_fcurves(o.animation_data.action):
        if not fc.modifiers:
            fc.modifiers.new("CYCLES")


def _mul(c, k):
    return tuple(min(1, v * k) for v in c)


# ================================================================ ep35: the town where every house is a bed
QUILTS = [((.55, .07, .08), (.80, .62, .30), (.10, .22, .42), (.82, .78, .68)), ((.06, .20, .46), (.80, .78, .70), (.62, .30, .06), (.20, .45, .55)),
          ((.10, .32, .16), (.78, .66, .26), (.60, .10, .12), (.82, .78, .66)), ((.36, .10, .42), (.82, .50, .55), (.14, .26, .50), (.80, .76, .70)),
          ((.70, .32, .05), (.12, .30, .38), (.82, .78, .64), (.45, .08, .10)), ((.08, .34, .38), (.82, .55, .16), (.80, .78, .72), (.30, .10, .30))]
TIMBER = [(.30, .13, .05), (.42, .22, .08), (.20, .085, .035), (.62, .56, .46), (.12, .20, .26), (.36, .08, .06)]


def _quilt(g, w, d, z, cols, drop=2.6, seed=0, nx=8, ny=6):
    """Patchwork cover: puffy squares on top, squares hanging over the front and the sides, a white turned-down edge at the back."""
    r = random.Random(seed)
    a, b = w / nx, d / ny
    for i in range(nx):
        for j in range(ny):
            g.rbox((a + .06, b + .06, .62), (-w / 2 + a * (i + .5), -d / 2 + b * (j + .5), z + .1 * math.sin(i * 1.7 + j)), mat(cols[(i + j * 3 + r.randrange(2)) % 4], "cloth"), .26, seg=2)
    for i in range(nx):   # front fall
        h = drop + .35 * math.sin(i * 2.1 + seed)
        for q in range(2):
            g.rbox((a + .05, .5, h / 2 + .06), (-w / 2 + a * (i + .5), -d / 2 - .12, z - h * (q + .5) / 2), mat(cols[(i + q * 2 + 1) % 4], "cloth"), .2, r=(-.04, 0, 0), seg=2)
    for s in (-1, 1):
        for j in range(ny):
            h = drop + .35 * math.sin(j * 1.9 + s)
            for q in range(2):
                g.rbox((.5, b + .05, h / 2 + .06), (s * (w / 2 + .12), -d / 2 + b * (j + .5), z - h * (q + .5) / 2), mat(cols[(j + q + 2) % 4], "cloth"), .2, seg=2)
    g.rbox((w + .5, 1.6, .8), (0, d / 2 - .4, z + .1), mat((.84, .82, .76), "cloth"), .3, seg=2)


def bed_house(x, y, z, p, rng):
    """House that is a giant bed, 17 x 14, legs 6.4 high with a black gap under it, mattress with door and windows, patchwork quilt as roof,
    pillows, carved headboard with a round window behind. "k" 0-5 colours, "lit", "steps" side of the stairs (-1/1/0), "power", "tall" headboard height."""
    k, lit, st = int(p.get("k", 0)), p.get("lit", True), p.get("steps", 1)

    def make():
        g, w, d, L = Geo(), 17.0, 13.0, 6.4
        tm, td, tl = mat(TIMBER[k % 6], "wood"), mat(_mul(TIMBER[k % 6], .55), "wood"), mat(_mul(TIMBER[k % 6], 1.5), "wood")
        tick, seam = mat((.80, .76, .66), "stripes", (.62, .60, .60), 2.4), mat((.50, .46, .42), "cloth")
        gl = mat((1.0, .70, .32), glow=2.0) if lit else mat((.05, .06, .10), "leather")
        for sx in (-1, 1):   # turned legs
            for sy in (-1, 1):
                X, Y = sx * (w / 2 - .3), sy * (d / 2 - .1)
                g.zloft([(0, .75, .75), (.5, .95, .95), (1.0, .6, .6), (2.2, .85, .85), (3.6, .62, .62), (4.6, .95, .95), (5.2, .9, .9)], tm, at=(X, Y, 0), e=2, seg=18)
                g.rbox((2.0, 2.0, 2.4), (X, Y, 6.2), tm, .2)
        for sy in (-1, 1):
            g.rbox((w, .8, 1.7), (0, sy * (d / 2 - .1), 6.5), tm, .15)
        for sx in (-1, 1):
            g.rbox((.8, d, 1.7), (sx * (w / 2 - .1), 0, 6.5), tm, .15)
        g.box((w - 1, d - 1, .3), (0, 0, 6.2), td)
        for q in range(9):   # slats under the bed
            g.box((w - 1.4, .5, .25), (0, -d / 2 + 1 + q * 1.35, 5.95), tl)
        g.rbox((w - .3, d - .3, 7.0), (0, 0, 10.6), tick, .9, seg=4)   # the mattress is the ground floor
        for zz in (7.5, 13.7):
            g.tube([(-w / 2 + .9, -d / 2 + .1, zz), (w / 2 - .9, -d / 2 + .1, zz)], .16, seam, seg=8)
        for q in range(-3, 4):
            if abs(q) > 0:
                g.ball(.17, (q * 2.35, -d / 2 + .1, 12.4), seam, seg=8)
        fy = -d / 2 + .1
        dx = -3.6 * (st or 1)   # door with frame, lamp and step
        g.rbox((3.6, .5, 5.5), (dx, fy, 9.9), tl, .15)
        g.rbox((2.9, .5, 4.9), (dx, fy - .12, 9.8), mat(QUILTS[k % 6][2], "wood"), .12)
        for a in (-.7, .7):
            for b in (-1.2, .9):
                g.rbox((1.0, .12, 1.6), (dx + a, fy - .40, 9.8 + b), mat(_mul(QUILTS[k % 6][2], .7), "wood"), .05)
        g.ball(.17, (dx + 1.1, fy - .5, 9.6), mat(GOLD, "metal"), seg=10)
        g.rbox((1.0, .1, .7), (dx, fy - .42, 11.6), gl, .04)
        for wx in ((3.4, 6.4) if (st or 1) > 0 else (-3.4, -6.4)):
            g.rbox((2.5, .4, 3.3), (wx, fy, 10.7), tl, .1)
            g.box((2.0, .42, 2.8), (wx, fy - .05, 10.7), gl)
            g.box((.14, .5, 2.8), (wx, fy - .08, 10.7), tl)
            g.box((2.0, .5, .14), (wx, fy - .08, 10.9), tl)
            g.rbox((2.7, .9, .3), (wx, fy - .3, 9.0), tl, .06)
            for q in range(4):   # flower box
                g.ball(.3, (wx - .9 + q * .6, fy - .6, 9.4), mat([(.75, .08, .12), (.85, .55, .08), (.55, .15, .5)][(q + k) % 3], "cloth"), seg=8)
        _quilt(g, w + .5, d + .5, 14.2, QUILTS[k % 6], 2.0, k)
        for q in (-1, 1):   # pillows lean on the headboard
            g.ball(1.0, (q * 4.1, d / 2 - 1.8, 15.9), mat((.84, .83, .80), "cloth"), scale=(3.8, 1.5, 2.1), r=(-.35, q * .08, 0), seg=24)
            g.tube([(q * 4.1 + 3.4 * math.cos(a), d / 2 - 1.8 - .5, 15.9 + 1.9 * math.sin(a)) for a in np.linspace(math.pi * 1.1, math.pi * 1.9, 9)], .13, mat(QUILTS[k % 6][0], "cloth"), seg=6)
        H = 25.0 + 2.2 * (k % 3)   # carved headboard as the gable
        n = 20
        top = [(math.cos(a) * w / 2 * 1.02, 19.0 + math.sin(a) * (H - 19.0)) for a in np.linspace(0, math.pi, n)] if k % 2 == 0 else \
              [(w / 2, 19.0), (w * .36, 20.6), (w * .30, 23.0), (w * .12, 23.6), (0, H), (-w * .12, 23.6), (-w * .30, 23.0), (-w * .36, 20.6), (-w / 2, 19.0)]
        g.poly([(-w / 2, 5.0), (w / 2, 5.0)] + top, 1.0, tm, at=(0, d / 2 - .3, 0))
        g.tube([(a, d / 2 - .4, b) for a, b in top], .42, tl, seg=10)
        g.cyl(1.9, .5, (0, d / 2 - .45, 20.2), tl, r=UP, seg=28)
        g.cyl(1.5, .56, (0, d / 2 - .5, 20.2), gl, r=UP, seg=28)
        for a in (0, 1.5708):
            g.box((3.0, .2, .16), (0, d / 2 - .85, 20.2), tl, r=(0, a, 0))
        for q in (-1, 1):   # carved hearts, ball posts
            g.ball(.42, (q * 4.6 - .3, d / 2 - .4, 20.4), tl, seg=12)
            g.ball(.42, (q * 4.6 + .3, d / 2 - .4, 20.4), tl, seg=12)
            g.poly([(-.62, .1), (0, -.8), (.62, .1)], .3, tl, at=(q * 4.6, d / 2 - .6, 20.25))
            g.zloft([(4.6, .85, .85), (19.6, .75, .75)], tm, at=(q * (w / 2 + .1), d / 2 + .2, 0), e=2, seg=16)
            g.ball(1.15, (q * (w / 2 + .1), d / 2 + .2, 20.5), mat(GOLD, "metal"), seg=20)
            g.zloft([(5.0, .7, .7), (14.0, .55, .55)], tm, at=(q * (w / 2 + .1), -d / 2, 0), e=2, seg=14)   # front posts carry lanterns
            g.ball(.75, (q * (w / 2 + .1), -d / 2, 14.6), mat(GOLD, "metal"), seg=16)
        g.rbox((1.5, 1.5, 4.4), (w * .28, 0, 16.4), mat((.36, .12, .08), "brick"), .06)
        g.rbox((1.9, 1.9, .4), (w * .28, 0, 18.7), tl, .06)
        if st:   # wooden stairs up to the door
            for q in range(9):
                g.rbox((3.4, .9, .28), (dx, fy - 1.0 - q * .82, 6.9 - q * .76), tl, .06)
            for s in (-1, 1):
                g.tube([(dx + s * 1.8, fy - .6, 6.7), (dx + s * 1.8, fy - 8.2, -.1)], .2, tm, seg=8)
                g.tube([(dx + s * 1.8, fy - .6, 9.2), (dx + s * 1.8, fy - 8.2, 2.5)], .11, tm, seg=7)
                for q in range(4):
                    g.tube([(dx + s * 1.8, fy - 1.2 - q * 2.2, 6.2 - q * 1.96), (dx + s * 1.8, fy - 1.2 - q * 2.2, 8.7 - q * 1.96)], .09, tm, seg=6)
            g.rbox((4.2, 1.6, .3), (dx, fy - .7, 7.0), tl, .06)
        g.box((w - 2, .2, 5.6), (0, d / 2 - 1.4, 3.0), mat((.004, .004, .008), "leather"))   # darkness under the bed
        return g
    out = [put(shared(("bedhouse", k, lit, st), make), "bedhouse", (x, y, z), 0, p.get("scale", 1.0))]
    if lit and p.get("power", 0):
        out.append(_light((x, y - 11, z + 11), p["power"], (1, .68, .36), .6))
    return out


def monster_eyes(x, y, z, p, rng):
    """Pair of big glowing eyes in the dark, facing -y. "scale", "color", "look" [dx, dz] of the pupils, "blink" seconds (0 = never), "sad" 0..1 lids, "glow"."""
    c, s, root = tuple(p.get("color", (1.0, .72, .12))), p.get("scale", 1.0), _root(x, y, z)
    lx, lz = p.get("look", (0, 0))
    g = Geo()
    for q in (-1, 1):
        g.ball(.62, (q * .95, 0, 0), mat(c, glow=p.get("glow", 3.0)), scale=(1, .55, 1.08), seg=22)
        g.ball(.25, (q * .95 + lx * .25, -.30, lz * .25), mat((.01, .008, .01)), scale=(1, .4, 1.25), seg=14)
        g.ball(.09, (q * .95 + lx * .25 + .12, -.40, lz * .25 + .16), mat((1, 1, .95), glow=4), seg=8)
        if p.get("sad", 0):
            g.rbox((1.5, .8, .5), (q * .95, -.10, .62), mat(tuple(p.get("fur", (.02, .025, .05))), "cloth"), .18, r=(0, q * .34, 0))
    o = _hang(put(g, "eyes", (0, 0, 0)), root)
    o.visible_shadow = False
    b = p.get("blink", 4.0)
    if b:
        e = .10 / b
        _loop(o, "scale", [(0, 1), (.6 - 2 * e, 1), (.6 - e, .05), (.6, 1), (1, 1)], b, rng.random(), index=2)
    root.scale = (s,) * 3
    return [root]


FURS = [(.030, .075, .23), (.30, .06, .10), (.05, .22, .13), (.34, .19, .05), (.17, .06, .28), (.22, .22, .24), (.42, .25, .28), (.05, .22, .26)]


def _fur(g, c, surfpt, n, ln, r, seed=0, droop=.8):
    """Shaggy tufts: surfpt(rng) -> (point, normal)."""
    ms = [mat(_mul(c, q), "cloth") for q in (.72, 1.0, 1.35)]
    for i in range(n):
        q, nn, *along = surfpt(r)   # along = direction the hair lies in (limbs)
        q, nn = np.asarray(q, float), np.asarray(nn, float)
        d = nn * .55 + np.array([r.uniform(-.2, .2), r.uniform(-.2, .2), -droop])
        if along:
            d = nn * .22 + along[0] + np.array([r.uniform(-.2, .2) for _ in range(3)])
        d /= np.linalg.norm(d)
        l_ = ln * r.uniform(.75, 1.3)
        g.tube([q - nn * .12, q + nn * .18 + d * l_ * .5, q + nn * .10 + d * l_], [ln * .30, ln * .22, .015], ms[i % 3], seg=5)


def _limb_ik(a, b, l1, l2, bend):
    """Elbow of a two-part limb from a to b, pushed towards `bend`."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = min(np.linalg.norm(d), (l1 + l2) * .999)
    u = d / (np.linalg.norm(d) + 1e-9)
    h = math.sqrt(max(0, l1 ** 2 - ((l1 ** 2 - l2 ** 2 + L ** 2) / (2 * L)) ** 2))
    v = np.asarray(bend, float) - u * np.dot(bend, u)
    v /= np.linalg.norm(v) + 1e-9
    return a + u * (l1 ** 2 - l2 ** 2 + L ** 2) / (2 * L) + v * h


def _paw(g, at, fwd, up, c, s=1.0, grip=.35, sx=1):
    """Big soft hand with four fat fingers; fwd = direction of the fingers, up = back of the hand."""
    at, f, u = np.asarray(at, float), np.asarray(fwd, float), np.asarray(up, float)
    f /= np.linalg.norm(f)
    u = u - f * np.dot(u, f)
    u /= np.linalg.norm(u)
    w = np.cross(f, u)
    fur, pad = mat(_mul(c, 1.1), "cloth"), mat(_mul(c, .45), "leather")
    g.rings([(at + f * a * s, w, u, b * s, h * s) for a, b, h in ((-.55, .42, .36), (-.2, .62, .46), (.25, .72, .46), (.55, .62, .36), (.68, .35, .2))], fur, e=2.4, seg=16)
    for k in range(4):
        o = (k - 1.5) * .36 * s
        q0 = at + w * o + f * .48 * s
        q1 = q0 + f * .52 * s - u * grip * .25 * s + w * o * .12
        q2 = q1 + f * .30 * s - u * grip * .9 * s
        g.tube([q0, q1, q2], [.23 * s, .22 * s, .17 * s], fur, seg=10)
        g.ball(.13 * s, q2 + f * .06 * s, mat((.72, .66, .52), "plastic"), scale=(1, 1, 1), seg=8)
    t = at - w * sx * .55 * s + f * .05 * s
    g.tube([t, t - w * sx * .30 * s + f * .35 * s, t - w * sx * .15 * s + f * .72 * s - u * grip * .5 * s], [.24 * s, .22 * s, .15 * s], fur, seg=10)
    g.ball(.4 * s, at + f * .15 * s - u * .30 * s, pad, scale=(1.1, 1.1, .5), seg=10)


def _red_cap(g, at, s=1.0, r=(0, 0, 0)):
    """Faded red baseball cap with a small white star."""
    q, c, d = Geo(), mat((.46, .055, .045), "cloth"), mat((.28, .03, .03), "cloth")
    q.zloft([(0, .80, .84), (.25, .82, .86), (.55, .70, .74), (.78, .42, .45), (.86, .08, .08)], c, e=2.1, seg=26)
    q.rings([((0, y, z), np.array([1., 0, 0]), np.array([0, .15, 1.]), w, .05) for y, z, w in ((-.62, .06, .66), (-.95, .03, .64), (-1.28, -.05, .50), (-1.42, -.10, .22))], d, e=3, seg=18)
    q.torus(.815, .045, (0, 0, .04), d, sc=(1, 1.05), seg=26)
    q.ball(.08, (0, 0, .88), d, seg=8)
    q.poly([((.27 if k % 2 == 0 else .11) * math.sin(k * math.pi / 5), (.27 if k % 2 == 0 else .11) * math.cos(k * math.pi / 5)) for k in range(10)][::-1], .06, mat((.80, .76, .68), "cloth"), at=(0, -.86, .36), r=(-.25, 0, 0))
    _merge(g, q, at, s, r)


def _keepsake(kind, k=0):
    """Small thing of a child, centre at 0."""
    if kind in ("shoe", "teddy", "book", "hat"):
        return W5._lost(kind, k)
    g = Geo()
    c = [(.62, .10, .12), (.80, .55, .10), (.10, .32, .55), (.20, .45, .20)][k % 4]
    if kind == "mitten":
        kn, kd = mat(c, "knit"), mat((.84, .82, .76), "knit")
        g.zloft([(-.75, .34, .24), (-.35, .36, .25)], kd, e=2.4, seg=18)
        g.zloft([(-.38, .36, .25), (0, .46, .28), (.4, .46, .27), (.72, .30, .18), (.80, .08, .06)], kn, e=2.2, seg=20)
        g.tube([(.34, 0, -.1), (.66, -.02, .12), (.72, -.02, .40)], [.17, .18, .12], kn, seg=10)
        g.poly([(-.22, 0), (0, -.24), (.22, 0), (0, .24)], .06, kd, at=(0, -.30, .2))
    elif kind == "lamp":
        g.zloft([(-.5, .4, .4), (-.35, .42, .42)], mat(BRASS, "metal"), e=2, seg=16)
        g.ball(.42, (0, 0, 0), mat((1, .75, .35), glow=2), seg=14)
    return g


KEEP = ["shoe", "mitten", "teddy", "shoe", "book", "shoe", "hat", "mitten"]


def _monster(c, pose, hands, hold, cap, look, k, eyes=True, fur=1.0):
    """One shaggy monster, 9.4 high, feet at 0, front to -y. Poses: stand, kneel (bent forward, one knee up), up (looks up, arms up)."""
    r, g, b = random.Random(77 + k), Geo(), Geo()
    fm, dk, belly = mat(c, "cloth"), mat(_mul(c, .5), "cloth"), mat(tuple(.55 * v + .22 for v in c), "cloth")
    wide = [1.0, 1.15, .86, 1.05, .95, 1.2, .9, 1.1][k % 8]
    prof = [(.5, 1.5), (1.4, 2.3), (2.8, 2.65), (4.4, 2.45), (5.6, 2.1), (6.6, 2.0), (7.6, 1.95), (8.4, 1.6), (9.0, 1.0), (9.3, .3)]
    zs, rs = [a for a, _ in prof], [q * wide for _, q in prof]
    b.zloft([(a, q, q * .86) for a, q in zip(zs, rs)], fm, e=2.1, seg=30)
    b.ball(1.0, (0, -1.35 * wide, 3.0), belly, scale=(1.6 * wide, 1.05, 2.0), seg=22)
    b.ball(1.0, (0, -1.30, 6.6), belly, scale=(1.35, .75, .95), seg=20)   # muzzle

    def pt(rr):
        while True:
            zz, az = rr.uniform(.9, 9.2), rr.uniform(0, 2 * math.pi)
            R = np.interp(zz, zs, rs)
            nx, ny = math.cos(az), math.sin(az)
            if ny < -.72 and (1.3 < zz < 4.6 or 5.9 < zz < 8.4):   # belly and face stay smooth
                continue
            nz = -(np.interp(zz + .2, zs, rs) - np.interp(zz - .2, zs, rs)) / .4
            n = np.array([nx, ny, nz])
            return (nx * R, ny * R * .86, zz), n / np.linalg.norm(n)
    _fur(b, c, pt, int(640 * fur), 1.05, r)
    lx, lz = look
    if eyes:
        for q in (-1, 1):
            e = np.array([q * .78, -1.62, 7.75])
            b.ball(.60, e, mat((.88, .84, .70), glow=.35), scale=(1, .62, 1.06), seg=22)
            b.ball(.44, e + (lx * .12, -.16, lz * .12), mat((1.0, .62, .10), glow=1.5), scale=(1, .55, 1.05), seg=18)
            b.ball(.22, e + (lx * .20, -.36, lz * .20), mat((.01, .008, .01)), scale=(1, .4, 1.1), seg=12)
            b.ball(.09, e + (lx * .20 + .11, -.45, lz * .20 + .14), mat((1, 1, .96), glow=3), seg=8)
            b.rbox((1.35, .7, .34), e + (0, -.12, .58), dk, .14, r=(0, q * .32, 0))   # sad brows
    b.ball(.26, (0, -2.05, 6.95), mat((.03, .02, .03), "leather"), scale=(1.3, .7, .9), seg=12)
    b.tube([(-.55, -1.95, 6.22), (-.25, -2.04, 6.32), (0, -2.05, 6.36), (.25, -2.04, 6.32), (.55, -1.95, 6.22)], .055, mat((.04, .02, .03), "leather"), seg=6)
    for q in (-1, 1):
        b.poly([(-.12, 0), (0, -.30), (.12, 0)], .10, mat((.85, .82, .70)), at=(q * .42, -2.02, 6.24))
        b.tube([(q * 1.15, -.1, 8.5), (q * 1.75, -.15, 9.2), (q * 1.75, -.35, 9.9)], [.36, .26, .06], mat((.70, .60, .42), "plastic"), seg=12)   # small horns
        b.ball(.5, (q * 1.85 * wide, .1, 7.9), fm, scale=(.8, .4, 1.0), r=(0, q * .5, 0), seg=12)   # ears
    if cap:   # hangs on a string round the neck
        b.tube([(-1.75, -1.05, 6.0), (-1.0, -2.0, 5.2), (-.35, -2.45, 4.55), (.35, -2.45, 4.55), (1.0, -2.0, 5.2), (1.75, -1.05, 6.0)], .07, mat((.55, .42, .22), "knit"), seg=6)
        _red_cap(b, (0, -2.75, 3.75), .98, (.45, 0, 0))
    at, tilt = {"stand": ((0, 0, 0), 0), "kneel": ((0, .4, -1.15), .40), "up": ((0, 0, 0), -.50)}[pose]
    if pose == "up":   # only the head bends back: squash the whole body a little towards the camera above
        at = (0, 1.2, 0)
    _merge(g, b, at, 1.0, (tilt, 0, 0))
    R = rot(tilt, 0, 0)
    for q, tgt in zip((-1, 1), hands):
        sh = R @ np.array([q * 1.9 * wide, -.35, 5.7]) + at
        el = _limb_ik(sh, tgt, 3.0, 2.9, (q * 1.2, .8, -.5))
        tgt = el + (np.asarray(tgt, float) - el) / np.linalg.norm(np.asarray(tgt, float) - el) * min(2.9, np.linalg.norm(np.asarray(tgt, float) - el))
        g.tube([sh, (sh + el) / 2, el, (el + tgt) / 2, tgt], [.80, .66, .58, .52, .46], fm, seg=14)

        def pa(rr, sh=sh, el=el, tgt=tgt):
            t = rr.uniform(0, 1.8)
            a, d = (sh + (el - sh) * t, el - sh) if t < 1 else (el + (tgt - el) * (t - 1), tgt - el)
            d = d / np.linalg.norm(d)
            v = np.cross(d, (rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1)))
            v /= np.linalg.norm(v)
            return a + v * (.70 - .14 * t), v, d
        _fur(g, c, pa, int(90 * fur), .75, r)
        f = tgt - el
        _paw(g, tgt, f, (0, -.2, 1) if abs(f[2]) < np.linalg.norm(f) * .85 else (0, -1, 0) if f[2] < 0 else (0, 1, 0), c, 1.0, .5, q)
        if hold and q == 1:
            _merge(g, _keepsake(hold, 0 if hold == "mitten" else k), tuple(tgt + f / np.linalg.norm(f) * 1.2 + np.array([0, -.35, .15])), 1.0, (0, 0, .3 * (k % 3)))
    if pose == "kneel":
        for q, (kn, ft) in ((-1, ((-1.5, -1.9, 2.0), (-1.5, -2.0, .4))), (1, ((1.5, -1.2, .75), (1.6, 1.6, .5)))):
            hp = np.array([q * 1.2, .3, 1.8])
            g.tube([hp, kn, ft], [1.1, .95, .6], fm, seg=14)
            g.ball(1.0, np.array(ft) + (0, -.5 if q < 0 else .4, -.02), dk, scale=(.85, 1.15, .42), seg=14)
    else:
        for q in (-1, 1):
            g.tube([(q * 1.15, .1, 1.6), (q * 1.2, 0, .5)], [1.0, .85], fm, seg=14)
            g.ball(1.0, (q * 1.25, -.55, .42), dk, scale=(.95, 1.4, .46), seg=16)
            for t in (-1, 0, 1):
                g.ball(.17, (q * 1.25 + t * .45, -1.85 + .1 * abs(t), .30), mat((.72, .66, .52), "plastic"), seg=8)
    return g


HANDS = {"stand": ((-3.1, -.7, 1.6), (3.1, -.7, 1.6)), "kneel": ((-.75, -4.6, .9), (.75, -4.6, .9)), "up": ((-2.2, -2.6, 9.0), (2.2, -2.8, 9.4))}


def monster(x, y, z, p, rng):
    """Shaggy monster, 9.4 high, front to -y. "c" 0-7 fur (0 = Milo's: dark blue), "pose" stand | kneel | up, "hands" [[x, y, z] left, right] (picture
    left/right, from "at"), "hold" shoe | mitten | teddy | book | hat, "cap": true = Dad's red cap on a string, "look" [dx, dz], "scale", "sway" seconds of its breath, "walk": true = waddles."""
    c, pose = int(p.get("c", 0)), p.get("pose", "stand")
    hands = [tuple(q) for q in p.get("hands", HANDS[pose])]
    k, look = int(p.get("k", c)), tuple(p.get("look", (0, 0)))
    key = ("monster", c, k, pose, tuple(hands), p.get("hold"), bool(p.get("cap")), look)
    me = shared(key, lambda: _monster(FURS[c % 8], pose, hands, p.get("hold"), p.get("cap"), look, k, fur=p.get("fur", 1.0)))
    root, s = _root(x, y, z), p.get("scale", 1.0)
    o = _hang(put(me, "monster", (0, 0, 0)), root)
    W5.LIT.append(o)
    sec, ph = p.get("sway", 3.4), rng.random()
    if p.get("walk"):   # heavy steps from one foot to the other
        a = math.radians(5)
        _loop(o, "rotation_euler", [(i / 8, a * math.sin(i * math.pi / 4)) for i in range(9)], 1.15, 0, index=1)
        _loop(o, "location", [(i / 8, .38 * abs(math.sin(i * math.pi / 4))) for i in range(9)], 1.15, 0, index=2)
    elif sec:
        _loop(o, "scale", [(0, 1), (.45, 1.022), (1, 1)], sec, ph, index=2)
        _loop(o, "scale", [(0, 1), (.45, 1.012), (1, 1)], sec, ph, index=0)
    root.scale = (s,) * 3
    return [root]


def furry_hand(x, y, z, p, rng):
    """One huge arm that comes out of the dark from +y; the palm lies flat at "at" (fingers to -y). "c", "from" [x, y, z] of the shoulder relative to at, "grip" 0..1.4, "scale", "up" back of the hand, "fwd" fingers."""
    c, g, r = FURS[int(p.get("c", 0)) % 8], Geo(), random.Random(5)
    a = np.array(p.get("from", (.8, 5.0, .6)), float)
    f = np.array(p.get("fwd", (0, -1, -.05)), float)
    f /= np.linalg.norm(f)
    b = -f * .55
    m = (a + b) / 2 + np.array(p.get("elbow", (.3, 0, .5)), float)
    g.tube([a, (a + m) / 2 + (0, 0, .1), m, (m + b) / 2, b], [.95, .85, .74, .62, .48], mat(c, "cloth"), seg=16)

    def pa(rr):
        t = rr.uniform(0, 1.93)
        q, d = (a + (m - a) * t, m - a) if t < 1 else (m + (b - m) * (t - 1), b - m)
        d = d / np.linalg.norm(d)
        v = np.cross(d, (rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1)))
        v /= np.linalg.norm(v)
        return q + v * (.86 - .22 * t), v, d
    _fur(g, c, pa, 260, .85, r)
    _paw(g, (0, 0, 0), f, p.get("up", (0, 0, 1)), c, 1.0, p.get("grip", .25), p.get("side", 1))
    o = put(g, "furhand", (x, y, z), 0, p.get("scale", 1.0))
    W5.LIT.append(o)
    return [o]


def _laced_shoe(g, at=(0, 0, 0), s=1.0, rz=0.0, knot=2, c=(.68, .04, .05)):
    """A child's red sneaker, 3 long, toe to -y, sole at 0. knot 0 = laces hang loose, 1 = one loop pair, 2 = the double knot."""
    q, X, Z = Geo(), np.array([1., 0, 0]), np.array([0, 0, 1.])
    up, wh, lace = mat(c, "leather"), mat((.86, .85, .80), "plastic"), mat((.90, .89, .84), "knit")
    foot = [(-1.62, .10, .20), (-1.5, .42, .42), (-1.2, .62, .62), (-.7, .70, .78), (-.1, .64, .98), (.5, .60, 1.30), (1.0, .56, 1.46), (1.3, .34, 1.40)]
    q.rings([((0, y, .16), X, Z, w + .07, .17) for y, w, h in foot], wh, e=3.4, seg=26)
    q.rings([((0, y, .26 + h / 2), X, Z, w, h / 2) for y, w, h in foot[1:]], up, e=2.8, seg=26)
    q.rings([((0, y, .36), X, Z, w + .03, .24) for y, w, h in [(-1.6, .2, 0)] + foot[1:3]], wh, e=2.8, seg=22)
    q.zloft([(1.2, .52, .60, 0, .72), (1.75, .50, .56, 0, .76)], up, e=2.6, seg=24)
    q.zloft([(1.70, .42, .48, 0, .76), (1.77, .42, .48, 0, .76)], mat((.05, .03, .03), "cloth"), e=2.6, seg=24)
    q.torus(.53, .09, (0, .76, 1.76), wh, sc=(1, 1.12), seg=26)
    q.rings([((0, y, z), X, np.array([0, -.6, .8]), .27, .06) for y, z in ((-.62, .98), (-.1, 1.30), (.25, 1.66), (.22, 1.98))], up, e=3, seg=14)   # tongue
    for sx in (-1, 1):
        q.tube([(sx * .66, .9, .75), (sx * .70, .3, .60), (sx * .70, -.3, .72)], .07, wh, seg=6)
    for k in range(4):
        y, z = -.72 + k * .27, 1.03 + k * .15
        q.tube([(-.38, y + .04, z - .10), (0, y - .02, z + .05), (.38, y + .04, z - .10)], .065, lace, seg=7)
        for sx in (-1, 1):
            q.torus(.09, .025, (sx * .40, y + .05, z - .10), mat(STEEL, "metal"), r=(.5, 0, 0), seg=10)
    kn = np.array([0, -.02, 1.62])
    if knot:
        for sx in (-1, 1):
            q.tube([kn, kn + (sx * .45, -.18, .26), kn + (sx * .88, -.30, .12), kn + (sx * .80, -.34, -.18), kn + (sx * .38, -.22, -.12), kn], .075, lace, seg=8)
            q.tube([kn, kn + (sx * .28, -.45, -.12), kn + (sx * .46, -.72, -.52), kn + (sx * .52, -.80, -.85)], .06, lace, seg=7)
        q.ball(.17, kn + (0, -.07, .02), lace, scale=(1.2, 1, .9), seg=12)
        if knot > 1:   # the second knot on top of the first
            q.torus(.15, .075, kn + (0, -.17, .10), lace, r=(1.2, 0, 0), seg=14)
            for sx in (-1, 1):
                q.tube([kn + (sx * .05, -.20, .12), kn + (sx * .38, -.36, .34), kn + (sx * .55, -.44, .14), kn + (sx * .28, -.34, .02), kn + (0, -.20, .10)], .068, lace, seg=8)
            q.ball(.13, kn + (0, -.24, .12), lace, seg=10)
    else:
        for sx in (-1, 1):
            q.tube([(sx * .3, .1, 1.45), (sx * .7, -.2, 1.0), (sx * .85, -.5, .3), (sx * 1.1, -.9, .06), (sx * 1.3, -1.3, .05)], .06, lace, seg=7)
    _merge(g, q, at, s, (0, 0, rz))


def red_shoes(x, y, z, p, rng):
    """Milo's red sneakers side by side, toes to -y. "knot" 0 loose | 1 | 2 double knot, "one": true = a single shoe, "scale" (1 = 3 long; .45 fits a figure)."""
    kn, one = int(p.get("knot", 2)), p.get("one", False)

    def make():
        g = Geo()
        if one:
            _laced_shoe(g, knot=kn)
        else:
            _laced_shoe(g, (-.95, 0, 0), rz=.10, knot=kn)
            _laced_shoe(g, (.95, .1, 0), rz=-.08, knot=kn)
        return g
    return [put(shared(("redshoes", kn, one), make), "redshoes", (x, y, z), 0, p.get("scale", .45))]


def dad_photo(x, y, z, p, rng):
    """Framed photo on the wall, 3 x 3.6: "who" (portrait) with a red cap, a black ribbon over the corner. "at" = centre."""
    from PIL import ImageDraw
    im = W5.portrait(W5._custom(p.get("who", "Mom")), 360, 432, bg=(150, 172, 150))
    d = ImageDraw.Draw(im)
    if p.get("cap", True):
        d.pieslice((66, 22, 294, 230), 180, 360, fill=(176, 58, 50, 255))
        d.rounded_rectangle((60, 118, 330, 142), 11, fill=(134, 38, 36, 255))
        d.polygon([(180 + (17 if k % 2 == 0 else 7) * math.sin(k * math.pi / 5), 82 - (17 if k % 2 == 0 else 7) * math.cos(k * math.pi / 5)) for k in range(10)], fill=(232, 226, 210, 255))
    g, w = Geo(), mat((.40, .20, .07), "wood")
    for a, b, c, e in ((0, 1.72, 3.3, .36), (0, -1.72, 3.3, .36), (-1.48, 0, .36, 3.7), (1.48, 0, .36, 3.7)):
        g.rbox((c, .30 if c > 1 else .26, e), (a, -.1, b), w, .08)
    if p.get("ribbon", True):
        bk = mat((.012, .012, .016), "cloth")
        g.box((1.75, .05, .34), (1.05, -.28, 1.28), bk, r=(0, .785, 0))
        for s in (-1, 1):
            g.ball(.22, (1.05 + s * .22, -.33, 1.28 - s * .22), bk, scale=(1.3, .4, .8), r=(0, .785, 0), seg=10)
    root = _root(x, y, z)
    for o in (put(g, "dadframe", (0, 0, 0)), W2._picture("dadph", im, 2.75, 3.3, (0, -.12, 0), glow=.14)):
        o.parent = root
    root.scale = (p.get("scale", 1.0),) * 3
    return [root]


def big_bed(x, y, z, p, rng):
    """Milo's old bed: head at +y, 5.4 wide, 9 long, 2.7 high with a black gap under it (eyes fit in), patchwork quilt. "k" quilt, "empty": quilt thrown back."""
    k = int(p.get("k", 1))
    g, w = Geo(), mat(TIMBER[1], "wood")
    wd = mat(_mul(TIMBER[1], .6), "wood")
    for sx in (-1, 1):
        for sy, h in ((-1, 4.0), (1, 7.0)):
            g.zloft([(0, .30, .30), (.3, .36, .36), (1.4, .24, .24), (2.3, .34, .34), (h, .28, .28)], w, at=(sx * 2.8, sy * 4.4, 0), e=2, seg=14)
            g.ball(.42, (sx * 2.8, sy * 4.4, h + .3), mat(GOLD, "metal"), seg=14)
    for sy, h in ((-1, 3.6), (1, 6.6)):
        g.rbox((5.4, .3, h - 2.4), (0, sy * 4.4, 2.4 + (h - 2.4) / 2), w, .1)
        for q in range(5):
            g.rbox((.55, .12, h - 3.0), (-2 + q, sy * 4.4 - .2, 2.4 + (h - 2.4) / 2), wd, .05)
    for sx in (-1, 1):
        g.rbox((.3, 8.8, .8), (sx * 2.7, 0, 2.6), w, .08)
    g.rbox((5.2, 8.6, 1.1), (0, 0, 3.1), mat((.80, .78, .72), "stripes", (.55, .58, .66), .8), .3)
    g.box((5.0, .1, 2.3), (0, 3.9, 1.15), mat((.003, .003, .006), "leather"))
    g.ball(1.0, (0, 3.2, 4.0), mat((.84, .83, .80), "cloth"), scale=(2.0, 1.0, .48), r=(.12, 0, 0), seg=22)
    cols, r = QUILTS[k % 6], random.Random(k)
    bump = p.get("bump", True)
    for i in range(6):
        for j in range(8):
            X, Y = -2.35 + i * .94, -3.95 + j * .86
            up = .55 * math.exp(-(X / 1.3) ** 2) * min(1, max(0, (Y + 3.9) / 1.6)) if bump else 0
            g.rbox((.99, .92, .46), (X, Y, 3.86 + up), mat(cols[(i + j * 3 + r.randrange(2)) % 4], "cloth"), .2, r=(0, .5 * up * np.sign(X), 0), seg=2)
    for s in (-1, 1):
        for j in range(8):
            for q in range(2):
                g.rbox((.32, .90, .62), (s * 2.88, -3.95 + j * .86, 3.55 - q * .58), mat(cols[(j + q + 1) % 4], "cloth"), .14, seg=2)
    g.rbox((5.6, .9, .36), (0, 2.72, 4.05 + (.5 if bump else 0)), mat((.84, .82, .76), "cloth"), .16)
    return [put(g, "bigbed", (x, y, z))]


def sleeper(x, y, z, p, rng):
    """Head on the pillow (and an arm that hangs out of bed): "who", "face" (sleep, nervous, ...), "arm" [[x, y, z] shoulder, elbow, hand] from "at", "sleeve" colour. Head towards +y, face up and a bit to the camera ("pitch")."""
    q = W5.baby(x, y, z, {"who": p.get("who", "Milo"), "body": False, "face": p.get("face", "sleep"), "state": p.get("state", "closed"), "scale": 1.0, "head": .97, "lie": p.get("pitch", 58),
                          "look": p.get("look", 0), "side": p.get("side", 0)}, rng)
    if p.get("arm"):
        g, a = Geo(), [np.array(v, float) for v in p["arm"]]
        c = p.get("sleeve", (.42, .60, .80))
        g.tube([a[0], (a[0] + a[1]) / 2, a[1], a[1] + (a[2] - a[1]) * .72], [.36, .34, .31, .30], mat(c, "stripes", (.82, .82, .80), .55), seg=14)
        sk = mat(W5._custom(p.get("who", "Milo"))["skin"], "skin")
        f = (a[2] - a[1]) / np.linalg.norm(a[2] - a[1])
        g.tube([a[1] + (a[2] - a[1]) * .68, a[2]], [.24, .24], sk, seg=12)
        g.ball(.30, a[2], sk, scale=(1, .8, 1), seg=14)
        for k in range(4):
            o = np.array([(k - 1.5) * .15, 0, 0])
            g.tube([a[2] + o + f * .1, a[2] + o + f * .42, a[2] + o * 1.05 + f * .60 + (0, .08, 0)], [.085, .085, .07], sk, seg=8)
        q.append(put(g, "sleeparm", (x, y, z)))
        W5.LIT.append(q[-1])
    return q


def drop_pit(x, y, z, p, rng):
    """The Drop: square hole "s" wide (centre at "at") in a wide ground, "h" deep, walls of old bed boards, slats and headboards, black at the bottom. Use with "ground": false."""
    s, h, g, r = p.get("s", 40.0), p.get("h", 46.0), Geo(), random.Random(8)
    gr = mat(tuple(p.get("color", (.075, .10, .11))), "cloth")
    R = 190
    for a, b, c, d in ((0, s / 2 + R / 2, 2 * R + s, R), (0, -s / 2 - R / 2, 2 * R + s, R), (s / 2 + R / 2, 0, R, s), (-s / 2 - R / 2, 0, R, s)):
        g.box((c, d, 1.2), (a, b, -.6), gr)
    wd = [mat(_mul(c, .7), "wood") for c in TIMBER]
    for side in range(4):
        q, a = Geo(), side * math.pi / 2
        u = -s / 2
        while u < s / 2:
            w = r.uniform(1.6, 3.4)
            zz = -.1
            while zz > -h:
                l_ = r.uniform(8, 17)
                q.rbox((min(w, s / 2 - u + .2) - .1, .5 + r.uniform(0, .5), l_), (u + w / 2, 0, zz - l_ / 2), wd[r.randrange(6)], .08, seg=1)
                zz -= l_ + .1
            u += w
        for k in range(6):   # whole old headboards nailed to the wall
            ww, X, Z = r.uniform(5, 8), r.uniform(-s / 2 + 5, s / 2 - 5), -3 - k * 6.2
            m = wd[r.randrange(6)]
            q.poly([(-ww / 2, -2.2), (ww / 2, -2.2)] + [(math.cos(t) * ww / 2, 1 + math.sin(t) * 1.8) for t in np.linspace(0, math.pi, 12)], .5, m, at=(X, -1.0, Z), r=(0, r.uniform(-.25, .25), 0))
            for t in (-1, 1):
                q.ball(.45, (X + t * ww / 2, -.9, Z + 1.4), mat(GOLD, "metal"), seg=10)
        _merge(g, q, (0, 0, 0), 1.0, (0, 0, 0))
        g.v[-1] = g.v[-1] + np.array([0, s / 2, 0])
        rz = rot(0, 0, a)
        g.v[-1], g.n[-1] = g.v[-1] @ rz.T, g.n[-1] @ rz.T
    g.box((s + 2, s + 2, 1), (0, 0, -h - .5), mat((.012, .012, .02), "cloth"))
    for a in range(4):   # stone rim
        n = int(s / 2.4)
        for k in range(n):
            t = -s / 2 + (k + .5) * s / n
            c = rot(0, 0, a * math.pi / 2) @ np.array([t, s / 2 + .7, .16])
            g.rbox((s / n - .12, 1.7, .5), c, mat(_mul((.26, .27, .30), r.uniform(.75, 1.15)), "plastic"), .12, r=(0, 0, a * math.pi / 2), seg=1)
    return [put(g, "droppit", (x, y, z))]


def plank(x, y, z, p, rng):
    """Old plank "l" long towards +y over a hole, start at "at"; ropes on short posts at its foot."""
    l_, g, m = p.get("l", 12.0), Geo(), mat((.30, .17, .08), "wood")
    for k in range(4):
        g.rbox((1.25, l_ - (k % 3) * .5, .32), (-1.95 + k * 1.3, l_ / 2, .30 + .03 * (k % 2)), mat(_mul((.32, .19, .09), .85 + .12 * (k % 3)), "wood"), .06)
    for k in range(5):
        g.rbox((5.4, .5, .22), (0, 1 + k * (l_ - 2) / 4, .08), m, .05)
    for s in (-1, 1):
        g.zloft([(0, .28, .28), (3.4, .22, .22)], m, at=(s * 3.1, .4, 0), e=2, seg=10)
        g.ball(.32, (s * 3.1, .4, 3.5), m, seg=10)
    return [put(g, "plank", (x, y, z))]


def monster_pack(x, y, z, p, rng):
    """Crowd of monsters at the bottom of a hole that look up and hold up a child's thing: "s" width of the field, "count", "scale"; "clear" [x, y, r] stays free."""
    s, n, out = p.get("s", 34.0), int(p.get("count", 60)), []
    r = random.Random(int(p.get("seed", 3)))
    m = int(math.ceil(math.sqrt(n)))
    for i in range(n):
        a, b = -s / 2 + s * ((i % m) + .5) / m + r.uniform(-.8, .8), -s / 2 + s * ((i // m) + .5) / m + r.uniform(-.8, .8)
        k = r.randrange(1, 8)
        hold = KEEP[(i * 5 + k) % 8]
        q = {"c": k, "k": k, "pose": "up", "hold": KEEP[k], "scale": p.get("scale", 1.0) * r.uniform(.72, 1.05), "sway": r.uniform(2.6, 4.2), "fur": .7}
        o = monster(x + a, y + b, z, q, r)
        o[0].rotation_euler = (0, 0, math.atan2(a * .5, -b * .5 + 6) + r.uniform(-.5, .5))
        out += o
    return out


def eye_field(x, y, z, p, rng):
    """Hundreds of glowing pairs of eyes far down, looking straight up: "s" width, "count", "glow"."""
    g, r, s = Geo(), random.Random(int(p.get("seed", 9))), p.get("s", 38.0)
    cols = [(1.0, .72, .12), (1.0, .55, .10), (.55, 1.0, .35), (.45, .85, 1.0), (1.0, .85, .45)]
    n = int(p.get("count", 160))
    m = int(math.ceil(math.sqrt(n)))
    for i in range(n):
        a, b, t, q = -s / 2 + s * ((i % m) + .5) / m + r.uniform(-.7, .7), -s / 2 + s * ((i // m) + .5) / m + r.uniform(-.7, .7), r.uniform(-.6, .6), r.uniform(.7, 1.15)
        c = mat(cols[r.randrange(5)], glow=p.get("glow", 3.0))
        for e in (-1, 1):
            at = (a + e * .62 * q * math.cos(t), b + e * .62 * q * math.sin(t), r.uniform(-1, 1))
            g.ball(.42 * q, at, c, scale=(1, 1, .6), seg=12)
            g.ball(.17 * q, (at[0], at[1], at[2] + .22 * q), mat((.01, .008, .01)), scale=(1, 1, .5), seg=8)
    return [put(g, "eyefield", (x, y, z))]


def big_drum(x, y, z, p, rng):
    """Marching drum: standing on a small cart ("cart": true) or worn in front of the belly (z = belly height, r 1)."""
    r, g = p.get("r", 1.7), Geo()
    c, wh = mat(tuple(p.get("color", (.60, .06, .07))), "leather"), mat((.86, .82, .70), "leather")
    h = r * 1.15
    zz = (r + 1.0) if p.get("cart") else 0
    face = UP if p.get("cart") else (0, 0, 0)
    g.cyl(r, h, (0, 0, zz), c, r=face, seg=34)
    for s in (-1, 1):
        o = (0, s * h / 2, zz) if p.get("cart") else (0, 0, zz + s * h / 2)
        g.cyl(r * .95, .08, o, wh, r=face, seg=34)
        g.torus(r, .10 * r, o, mat(GOLD, "metal"), r=face, seg=34)
    for k in range(12):
        a, b = 2 * math.pi * k / 12, 2 * math.pi * (k + .5) / 12
        q = [(r * 1.03 * math.cos(a), -h / 2, r * 1.03 * math.sin(a)), (r * 1.03 * math.cos(b), h / 2, r * 1.03 * math.sin(b))]
        g.tube([(u, v, w + zz) if p.get("cart") else (u, w, v) for u, v, w in q], .035 * r, wh, seg=5)
    if p.get("cart"):
        g.rbox((r * 2.2, h + .8, .3), (0, 0, .95), mat(WOOD, "wood"), .06)
        for s in (-1, 1):
            g.torus(.7, .13, (s * r * .9, -h / 2 - .5, .7), mat(DWOOD, "wood"), r=UP, seg=20)
            for a in range(4):
                g.box((1.3, .1, .1), (s * r * .9, -h / 2 - .5, .7), mat(DWOOD, "wood"), r=(0, a * .785, 0))
    return [put(g, "bigdrum", (x, y, z), 0, 1.0)]


def nightcap(g, spec):
    """Long striped sleeping cap with a bobble (head-joint space)."""
    c = spec.get("nightcap", spec.get("shirt", (.2, .3, .6)))
    m = mat(c, "stripes", (.84, .82, .76), .5)
    g.zloft([(1.02, .80, .76), (1.30, .78, .74)], mat((.86, .84, .78), "knit"), e=2.8, seg=32)
    g.tube([(0, 0, 1.18), (0, .02, 1.65), (.18, .06, 2.05), (.62, .12, 2.18), (1.02, .16, 1.85), (1.18, .18, 1.35)], [.76, .66, .48, .34, .22, .12], m, seg=22)
    g.ball(.20, (1.20, .18, 1.20), mat((.86, .84, .78), "knit"), seg=12)


def _h_mitten(g):
    _merge(g, _keepsake("mitten", 0), (0, -.35, .1), .85)


P.HELD.update({"old_mitten": W2._up(_h_mitten)})
PIECES.update({"bed_house": bed_house, "monster_eyes": monster_eyes, "monster": monster, "furry_hand": furry_hand, "red_shoes": red_shoes, "dad_photo": dad_photo, "big_bed": big_bed,
               "sleeper": sleeper, "drop_pit": drop_pit, "plank": plank, "monster_pack": monster_pack, "eye_field": eye_field, "big_drum": big_drum})


# ================================================================ ep36: the town that is a board game
BOARD = 154.0          # side of the board; "at" is the middle of the START corner, the board runs to -x and +y
SQ = [(.85, .62, .06), (.80, .24, .05), (.06, .36, .62), (.52, .08, .36), (.10, .50, .24), (.72, .08, .08), (.10, .52, .56), (.86, .42, .52)]


def flat_text(text, at, size, col, rz=0.0, name="flattext"):
    """Printed letters that lie on the ground."""
    c = bpy.data.curves.new(name, "FONT")
    c.body, c.size, c.align_x, c.align_y, c.extrude = text, size, "CENTER", "CENTER", .02
    o = bpy.data.objects.new(name, c)
    o.data.materials.append(mat(col))
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = at, (0, 0, rz)
    return o


def _squares():
    """Centres and sizes of the 28 squares: [(x, y, w, d, side, number)], START corner first, then along the front to -x."""
    out, S = [], BOARD - 26
    for side in range(4):
        for k in range(7):
            u, w = (0, 26) if k == 0 else (13 + 17 * (k - .5), 17)
            x, y = [(-u, 0), (-S, u), (-S + u, S), (0, S - u)][side]
            out.append((x, y, w if side % 2 == 0 or k == 0 else 26, 26 if side % 2 == 0 or k == 0 else w, side, side * 7 + k))
    return out


def _board_geo():
    g, r, H = Geo(), random.Random(4), BOARD / 2
    cx, cy = 13 - H, H - 13
    edge = [(.60, .44, .26), (.52, .37, .21), (.64, .48, .29), (.50, .35, .20), (.62, .46, .28)]
    for k, c in enumerate(edge):   # layers of cardboard
        g.box((BOARD + 3 - .2 * (k % 2), BOARD + 3 - .2 * (k % 2), .9), (cx, cy, -5.05 + k * .9), mat(c, "cloth"))
    g.rbox((BOARD + 3.4, BOARD + 3.4, .55), (cx, cy, -.33), mat((.84, .80, .68), "plastic"), .15, seg=2)
    ink = mat((.05, .05, .07), "plastic")
    g.box((BOARD, BOARD, .1), (cx, cy, -.045), ink)
    for x, y, w, d, side, n in _squares():
        corner = n % 7 == 0
        c = (.80, .78, .68) if corner else SQ[(n * 3 + n // 7) % 8]
        g.box((w - .5, d - .5, .1), (x, y, -.03), mat(c, "plastic"))
        if not corner:   # lighter field with a coloured band towards the middle
            q = _mul(tuple(.45 * v + .50 for v in c), 1.0)
            ox, oy = [(0, -3), (-3, 0), (0, 3), (3, 0)][side]
            g.box((w - 1.6 - (0 if side % 2 == 0 else 6), d - 1.6 - (6 if side % 2 == 0 else 0), .1), (x + ox, y + oy, -.01), mat(q, "plastic"))
    inn = BOARD - 52
    g.box((inn, inn, .1), (cx, cy, -.02), mat((.075, .33, .15), "cloth"))
    for k in range(4):   # printed double frame in the middle
        a = k * math.pi / 2
        for o, t in ((inn / 2 - 2, .7), (inn / 2 - 4, .3)):
            p_ = rot(0, 0, a) @ np.array([0, o, .05])
            g.box((2 * o, t, .06), (cx + p_[0], cy + p_[1], .05), mat((.84, .66, .22), "plastic"), r=(0, 0, a))
    prev = None
    for k in range(34):   # spiral path of round stones to the finish
        t = k / 33
        a, R = .8 + t * 11.5, 42 * (1 - t) + 5
        at = np.array([cx + R * math.cos(a), cy + R * math.sin(a), .08])
        g.cyl(2.5, .16, at, mat(SQ[k % 8], "plastic"), seg=24)
        g.torus(2.5, .18, at + (0, 0, .05), mat((.84, .80, .68), "plastic"), seg=24)
        prev = at
    # START: big arrow
    m = mat((.62, .09, .07), "plastic")
    g.add([(-8.6, -7, .06), (-8.6, -3, .06), (8.5, -3, .06), (8.5, -7, .06), (-11.6, -5, .06), (-8.2, -9.4, .06), (-8.2, -.6, .06)], [(0, 3, 2, 1), (4, 5, 6)], m)
    return g


def game_board(x, y, z, p, rng):
    """The whole board, 154 x 154, START corner at "at" (26 x 26), side squares 17 wide along the front to -x: thick cardboard edge, felt middle, spiral path."""
    s, root = p.get("scale", 1.0), _root(x, y, z)
    _hang(put(shared("gameboard", _board_geo), "gameboard", (0, 0, 0)), root)
    t = [flat_text("START", (0, 2.0, .07), 7.2, (.62, .09, .07))]
    cx, cy = 13 - BOARD / 2, BOARD / 2 - 13
    if p.get("labels", True):
        t += [flat_text(w, (a, b, .06), q, (.05, .05, .07), r_) for w, a, b, q, r_ in (
            ("BEACH", -21.5, -8.6, 3.3, 0), ("JAIL", -38.5, -8.6, 4.0, 0), ("LUCK", -55.5, -8.6, 4.0, 0), ("SCHOOL", -72.5, -8.6, 3.0, 0), ("BAKERY", -89.5, -8.6, 3.0, 0), ("PAY 5", -106.5, -8.6, 3.6, 0),
            ("REST", -128, 0, 7, 0), ("LUCK", -119, 60, 4, -1.5708), ("GO BACK", 0, 128, 5, 0), ("FREE", -128, 128, 7, 0))]
        t += [flat_text("BRICKHOLLOW", (cx, cy + 40, .08), 9.5, (.84, .66, .22))]
    for o in t:
        o.parent = root
    root.scale = (s,) * 3
    return [root]


TOY = [(.72, .07, .06), (.06, .30, .66), (.86, .56, .05), (.08, .46, .20), (.50, .12, .46), (.86, .84, .78), (.08, .48, .52), (.84, .34, .06)]


def _toy_house(k, lit):
    g, c = Geo(), TOY[k % 8]
    w, d, h = [(9, 8, 7.0), (8, 8, 11.0), (12, 8, 6.4), (8.5, 9, 8.4)][k % 4]
    m, rf, tr = mat(c, "plastic"), mat(_mul(TOY[(k + 3) % 8], .85), "plastic"), mat((.88, .86, .80), "plastic")
    gl = mat((1, .80, .45), glow=1.6) if lit else mat((.30, .50, .68), "leather")
    g.rbox((w, d, h), (0, 0, h / 2), m, .55, seg=3)
    g.rings([((0, y_, h - .3), np.array([1., 0, 0]), np.array([0, 0, 1.]), w / 2 + .7, .3) for y_ in (-d / 2 - .6, d / 2 + .6)], rf, e=6, seg=20)
    v = [(-w / 2 - .7, -d / 2 - .6, h), (w / 2 + .7, -d / 2 - .6, h), (0, -d / 2 - .6, h + w * .42), (-w / 2 - .7, d / 2 + .6, h), (w / 2 + .7, d / 2 + .6, h), (0, d / 2 + .6, h + w * .42)]
    g.add(v, [(0, 1, 2), (3, 5, 4), (1, 4, 5, 2), (0, 2, 5, 3), (0, 3, 4, 1)], rf, flat=True)
    g.tube([v[2], v[5]], .35, rf, seg=10)
    for a in (v[0], v[1]):
        g.tube([a, v[2]], .28, tr, seg=8)
    fy = -d / 2 - .05
    g.rbox((2.5, .3, 4.6), (-w * .22, fy, 2.3), tr, .12)
    g.rbox((1.9, .36, 4.0), (-w * .22, fy - .05, 2.05), mat(_mul(TOY[(k + 5) % 8], .9), "plastic"), .12)
    g.ball(.2, (-w * .22 + .6, fy - .35, 2.0), mat(GOLD, "metal"), seg=10)
    rows = 1 if h < 9 else 2
    for j in range(rows):
        for sx in ((.26,) if j == 0 else (-.24, .24)):
            zz = 3.6 + j * 4.4
            g.rbox((2.5, .3, 2.5), (w * sx, fy, zz), tr, .12)
            g.rbox((1.9, .36, 1.9), (w * sx, fy - .05, zz), gl, .1)
            g.box((.16, .42, 1.9), (w * sx, fy - .08, zz), tr)
            g.box((1.9, .42, .16), (w * sx, fy - .08, zz), tr)
    g.cyl(.75, .3, (0, fy - .5, h + w * .15), tr, r=UP, seg=22)
    g.cyl(.55, .34, (0, fy - .55, h + w * .15), gl, r=UP, seg=22)
    g.rbox((1.2, 1.2, 2.6), (w * .28, .6, h + w * .3), m, .25)
    for sx in (-1, 1):   # side windows
        g.rbox((.3, 2.3, 2.3), (sx * w / 2, 0, 3.8), tr, .12)
        g.rbox((.36, 1.7, 1.7), (sx * (w / 2 + .04), 0, 3.8), gl, .1)
    g.rbox((w + 2.6, d + 2.6, .3), (0, 0, .15), mat(_mul(c, .55), "plastic"), .12)
    return g


def toy_house(x, y, z, p, rng):
    """Shiny plastic house of a board game, "k" 0-31 (colour, 4 shapes), "lit"."""
    k, lit = int(p.get("k", 0)), p.get("lit", False)
    return [put(shared(("toyhouse", k, lit), lambda: _toy_house(k, lit)), "toyhouse", (x, y, z), 0, p.get("scale", 1.0))]


def toy_tree(x, y, z, p, rng):
    """Plastic tree on a round foot, "k" 0 cone, 1 ball, 2 palm."""
    k = int(p.get("k", 0))

    def make():
        g, tr = Geo(), mat((.34, .17, .06), "plastic")
        g.cyl(1.3, .3, (0, 0, .15), mat((.10, .30, .10), "plastic"), seg=22)
        if k == 2:
            pts = [(0, 0, .2), (.35, 0, 2.6), (.5, 0, 5), (.2, 0, 7.4)]
            g.tube(pts, [.55, .45, .40, .34], tr, seg=12)
            for i in range(9):
                g.torus(.47 - .02 * i, .07, (.28 + .05 * min(i, 5) - .04 * max(0, i - 5), 0, .9 + i * .75), mat((.26, .12, .04), "plastic"), seg=14)
            for i in range(9):
                a = i * 2 * math.pi / 9
                c, s = math.cos(a), math.sin(a)
                q = [np.array([.2 + c * t * 3.6, s * t * 3.6, 7.5 + 1.1 * math.sin(t * 2.4) - 2.3 * t * t]) for t in np.linspace(0, 1, 7)]
                g.rings([(v, np.array([-s, c, 0]), np.array([0, 0, 1.]), w, .07) for v, w in zip(q, (.18, .5, .62, .60, .48, .3, .06))], mat((.07, .42 + .05 * (i % 2), .12), "plastic"), e=2.4, seg=10)
            for i in range(3):
                g.ball(.36, (.2 + .4 * math.cos(i * 2.1), .4 * math.sin(i * 2.1), 7.1), mat((.28, .13, .05), "plastic"), seg=12)
        else:
            g.cyl(.35, 2.4, (0, 0, 1.2), tr, seg=12)
            if k == 0:
                for i in range(4):
                    g.zloft([(1.7 + i * 1.6, 2.2 - i * .42, 2.2 - i * .42), (4.0 + i * 1.6, .15, .15)], mat((.05, .34 + .04 * (i % 2), .13), "plastic"), e=2, seg=26)
            else:
                g.ball(2.0, (0, 0, 3.8), mat((.12, .46, .12), "plastic"), seg=22)
                g.ball(1.3, (1.1, -.5, 4.7), mat((.15, .52, .14), "plastic"), seg=18)
        return g
    return [put(shared(("toytree", k), make), "toytree", (x, y, z), 0, p.get("scale", 1.0))]


PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (-1, 1), (1, -1), (1, 1)], 5: [(-1, -1), (-1, 1), (1, -1), (1, 1), (0, 0)],
        6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}


def giant_die(x, y, z, p, rng):
    """White die, "s" big, centre at "at"; "top" and "front" = number on the upper side and on the side to the camera."""
    s, a, b = p.get("s", 8.0), int(p.get("top", 5)), int(p.get("front", 3))

    def make():
        g, bk = Geo(), mat((.02, .02, .025), "plastic")
        g.rbox((s, s, s), (0, 0, 0), mat((.88, .86, .80), "plastic"), s * .17, seg=6)
        side = next(n for n in range(1, 7) if n not in (a, 7 - a, b, 7 - b))
        for n, ax, u, v in ((a, (0, 0, 1), (1, 0, 0), (0, 1, 0)), (7 - a, (0, 0, -1), (1, 0, 0), (0, 1, 0)), (b, (0, -1, 0), (1, 0, 0), (0, 0, 1)), (7 - b, (0, 1, 0), (1, 0, 0), (0, 0, 1)),
                            (side, (1, 0, 0), (0, 1, 0), (0, 0, 1)), (7 - side, (-1, 0, 0), (0, 1, 0), (0, 0, 1))):
            ax, u, v = (np.array(q, float) for q in (ax, u, v))
            for i, j in PIPS[n]:
                g.ball(s * .085, ax * s * .5 + (u * i + v * j) * s * .25, bk, scale=tuple(1 - .75 * abs(ax)), seg=16)
        return g
    return [put(shared(("die", s, a, b), make), "die", (x, y, z))]


def card_deck(x, y, z, p, rng):
    """Stack of big cards on the board, "text" on the top one, 16 x 11."""
    g, c = Geo(), tuple(p.get("color", (.80, .30, .05)))
    for k in range(10):
        g.rbox((16, 11, .28), (rng.uniform(-.25, .25), rng.uniform(-.25, .25), .15 + k * .3), mat((.86, .84, .76), "plastic"), .1, r=(0, 0, rng.uniform(-.03, .03)), seg=1)
    g.rbox((15, 10, .1), (0, 0, 3.05), mat(c, "plastic"), .04, seg=1)
    g.torus(3.6, .28, (0, 0, 3.1), mat((.86, .84, .76), "plastic"), seg=30)
    return [put(g, "deck", (x, y, z)), flat_text(p.get("text", "?"), (x, y, z + 3.14), p.get("size", 6.0), (.86, .84, .76), math.radians(p.get("rot", 0)) * 0)]


def jail_cage(x, y, z, p, rng):
    """Toy jail, 11 wide, 8 deep, 8.6 high: striped base, round bars, roof with a blue lamp, sign. One person fits in at its middle."""
    g, br, bl = Geo(), mat((.42, .44, .48), "metal"), mat((.05, .06, .08), "plastic")
    g.rbox((11.6, 8.6, .4), (0, 0, .2), mat((.80, .30, .05), "plastic"), .12)
    for k in range(12):
        for sy in (-1, 1):
            if not (sy < 0 and k in ()):
                g.cyl(.17, 7.2, (-5.1 + k * .927, sy * 3.7, 3.9), br, seg=12)
    for k in range(1, 8):
        for sx in (-1, 1):
            g.cyl(.17, 7.2, (sx * 5.1, -3.7 + k * .925, 3.9), br, seg=12)
    for zz in (1.0, 6.6):
        for sy in (-1, 1):
            g.rbox((10.6, .5, .35), (0, sy * 3.7, zz), bl, .08)
        for sx in (-1, 1):
            g.rbox((.5, 7.8, .35), (sx * 5.1, 0, zz), bl, .08)
    g.rbox((12, 9, .8), (0, 0, 7.9), mat((.80, .30, .05), "plastic"), .25)
    g.rbox((5.4, .5, 1.9), (0, -4.2, 9.1), mat((.05, .06, .08), "plastic"), .15)
    g.cyl(.9, .5, (3.9, 0, 8.5), bl, seg=20)
    g.ball(.8, (3.9, 0, 9.0), mat((.12, .35, 1.0), glow=3), scale=(1, 1, 1.1), seg=18)
    g.torus(.55, .13, (4.0, -4.05, 3.4), mat(GOLD, "metal"), r=UP, seg=18)
    g.rbox((1.2, .5, 1.2), (4.0, -4.05, 2.7), mat(GOLD, "metal"), .12)
    g.rbox((4.4, 1.6, .3), (-2.6, 2.6, 1.7), mat((.45, .28, .14), "wood"), .08)
    import sets
    return [put(g, "jailcage", (x, y, z)), sets._text("jailt", "JAIL", (x, y - 4.5, z + 9.1), 1.5, (.95, .9, .8, 1), emit=.8)]


def beach_square(x, y, z, p, rng):
    """Little toy beach, 15 x 17: sand with waves, water with foam, shells, sand castle."""
    g, sand = Geo(), mat((.82, .62, .32), "cloth")
    g.rbox((15, 17, .5), (0, 0, .2), sand, .2)
    for k in range(20):
        g.ball(rng.uniform(.7, 1.5), (rng.uniform(-6.4, 6.4), rng.uniform(-7, 2), .38), sand, scale=(1.4, 1, .16), seg=12)
    g.rbox((14.6, 6.2, .5), (0, 5.2, .32), mat((.04, .36, .58), "leather"), .2)
    for q in range(3):
        g.tube([(-7.2 + i * .72, 2.3 + q * 1.9 + .28 * math.sin(i * 1.3 + q), .56) for i in range(21)], .17 - .03 * q, mat((.88, .92, .92), "plastic"), seg=7)
    for k in range(4):   # sand castle
        a = k * math.pi / 2 + .78
        g.zloft([(0, .55, .55), (1.3, .45, .45)], sand, at=(-4.6 + 1.0 * math.cos(a), -4.6 + 1.0 * math.sin(a), .4), e=2, seg=14)
        g.zloft([(0, .55, .55), (.8, .03, .03)], mat((.72, .08, .07), "plastic"), at=(-4.6 + 1.0 * math.cos(a), -4.6 + 1.0 * math.sin(a), 1.7), e=2, seg=14)
    g.rbox((1.5, 1.5, 1.0), (-4.6, -4.6, .9), sand, .08)
    for k in range(7):
        g.ball(.24, (rng.uniform(-6, 6), rng.uniform(-7, 1), .55), mat([(.86, .6, .5), (.85, .82, .74), (.8, .4, .3)][k % 3], "plastic"), scale=(1, 1.2, .5), seg=9)
    return [put(g, "beachsq", (x, y, z))]


DUST = (.40, .385, .36)


def dust_fall(x, y, z, p, rng):
    """Grey flakes in a column "w" x "d", "h" high (z = floor). Needs "drift": {"axis": "z", "v": -2, "lo": z - h, "span": h}. "size" of the flakes, "color"."""
    g, w, d, h, s = Geo(), p.get("w", 20.0), p.get("d", 20.0), p.get("h", 26.0), p.get("size", .16)
    r, ms = random.Random(int(p.get("seed", 2))), [mat(_mul(tuple(p.get("color", (.60, .58, .55))), q), "cloth", glow=p.get("glow", .25)) for q in (.8, 1, 1.25)]
    for i in range(int(p.get("count", 260))):
        a, b, c, q = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), r.uniform(0, h), s * r.uniform(.5, 1.4)
        for e in (0, h):
            g.ball(q, (a, b, c + e), ms[i % 3], scale=(1.5, .8, .35), r=(r.uniform(-1, 1), r.uniform(-1, 1), 0), seg=5)
    o = put(g, "beam", (x, y, z))
    o.visible_shadow = False
    return [o]


def dust_cover(x, y, z, p, rng):
    """Thick grey dust on the START square: soft heaps "w" x "d", a buried bench, a mailbox and a small tent under it ("things": false = only dust)."""
    g, w, d, r = Geo(), p.get("w", 25.0), p.get("d", 25.0), random.Random(6)
    m = [mat(_mul(DUST, q), "cloth") for q in (.92, 1, 1.08)]
    for i in range(int(p.get("count", 150))):
        a, b = r.uniform(-w / 2 + 1.2, w / 2 - 1.2), r.uniform(-d / 2 + 1.2, d / 2 - 1.2)
        if abs(a) < 11 and -.6 < b < 5.4 and i % 8 or abs(a + 2) < 9 and abs(b + 5) < 1.5 and i % 3:   # the word and the arrow still show through
            continue
        e = min(1, (max(abs(a) / (w / 2), abs(b) / (d / 2))))
        g.ball(r.uniform(1.2, 2.3), (a, b, -.05), m[i % 3], scale=(1.25, 1.1, .20 + .20 * e ** 3), seg=12)
    for s in (-1, 1):   # drifts at the border
        for k in range(12):
            g.ball(r.uniform(1.2, 1.9), (-w / 2 + 1.5 + k * (w - 3) / 11, s * (d / 2 - 1.2), 0), m[k % 3], scale=(1.2, .8, .55), seg=12)
            g.ball(r.uniform(1.2, 1.9), (s * (w / 2 - 1.2), -d / 2 + 1.5 + k * (d - 3) / 11, 0), m[k % 3], scale=(.8, 1.2, .55), seg=12)
    if p.get("things", True):
        wd = mat((.40, .24, .12), "wood")
        for q in range(3):   # bench
            g.rbox((5.4, .55, .2), (-6.5, 5.6 + q * .62, 1.7), wd, .06)
            g.ball(.5, (-8.4 + q * 1.9, 6.2, 1.86), m[q], scale=(2.2, 1.7, .42), seg=12)
        for s in (-1, 1):
            g.rbox((.3, 1.8, 1.7), (-6.5 + s * 2.3, 6.2, .85), mat(BLACK, "metal"), .06)
            g.rbox((.24, .24, 1.8), (-6.5 + s * 2.3, 7.2, 2.6), mat(BLACK, "metal"), .05)
        for q in range(2):
            g.rbox((5.4, .2, .55), (-6.5, 7.1, 2.5 + q * .8), wd, .06)
        g.cyl(.18, 3.2, (6.4, 4.4, 1.6), wd, seg=10)   # mailbox
        g.rbox((1.5, 2.2, 1.3), (6.4, 4.4, 3.7), mat((.10, .24, .52), "metal"), .4)
        g.box((.1, .5, .9), (7.2, 4.6, 4.2), mat((.7, .06, .05), "plastic"))
        g.ball(.9, (6.4, 4.4, 4.4), m[1], scale=(.95, 1.35, .34), seg=14)
        for s in (-1, 1):   # tent
            g.add([(4.4, 8.6, 0), (4.4, 12.2, 0), (4.4 + 2.4, 12.2, 3.8), (4.4 + 2.4, 8.6, 3.8)] if s < 0 else [(9.2, 8.6, 0), (6.8, 8.6, 3.8), (6.8, 12.2, 3.8), (9.2, 12.2, 0)], [(0, 1, 2, 3)], mat((.62, .30, .10), "cloth"), flat=True)
        g.add([(4.4, 12.1, 0), (9.2, 12.1, 0), (6.8, 12.1, 3.8)], [(0, 1, 2)], mat((.40, .18, .06), "cloth"), flat=True)
        g.tube([(6.8, 8.5, 3.85), (6.8, 12.3, 3.85)], .55, m[2], seg=10)
        for q in range(10):   # tally marks scratched into a board: the days
            g.box((2.6, .2, 2.2), (0, 10.4, 1.7), wd) if q == 0 else g.box((.08, .1, .7), (-1.05 + (q - 1) * .26, 10.26, 2.1), mat((.84, .80, .7), "plastic"), r=(0, .1, 0))
    return [put(g, "dustcover", (x, y, z), 0, p.get("scale", 1.0))]


def table_plain(x, y, z, p, rng):
    """Endless polished table top far below the board: long planks, scratches, a ring of an old cup. "at" z = its surface; "r" half width, "d" [y0, y1]."""
    g, r, R = Geo(), random.Random(12), p.get("r", 195.0)
    y0, y1 = p.get("d", [-125, 170])
    for k in range(18):
        w = 2 * R / 18
        g.box((w - .7, y1 - y0, 4), (-R + w * (k + .5), (y0 + y1) / 2, -2 - .02 * (k % 2)), mat(_mul((.24, .10, .04), r.uniform(.8, 1.2)), "wood", scale=30))
    g.box((2 * R, y1 - y0, 3), (0, (y0 + y1) / 2, -3.5), mat((.03, .012, .006), "wood"))
    for a, b, q in ((-60, -46, 15), (74, -84, 13)):
        g.torus(q, .5, (a, b, .02), mat((.13, .055, .02), "leather"), seg=60, sc=(1, 1))
    for k in range(26):
        a, b, t, l_ = r.uniform(-150, 120), r.uniform(-105, 0), r.uniform(0, 3), r.uniform(6, 26)
        g.box((l_, .16, .05), (a, b, .02), mat((.34, .17, .08), "wood"), r=(0, 0, t))
    for k in range(40):   # crumbs and dust
        g.ball(r.uniform(.3, 1.3), (r.uniform(-130, 100), r.uniform(-105, -16), .2), mat([(.55, .36, .16), DUST, (.66, .46, .22)][k % 3], "cloth"), scale=(1, 1.3, .7), seg=8)
    return [put(g, "tableplain", (x, y, z))]


def big_mug(x, y, z, p, rng):
    """Coffee mug as tall as a tower ("s" 34 high) with a painted heart and GRANDPA; its bottom at z."""
    s, g = p.get("s", 34.0), Geo()
    c, wh = mat((.62, .08, .06), "plastic"), mat((.86, .83, .76), "plastic")
    g.zloft([(0, .36 * s, .36 * s), (.04 * s, .40 * s, .40 * s), (.95 * s, .41 * s, .41 * s), (s, .405 * s, .405 * s)], c, e=2, seg=60)
    g.torus(.39 * s, .025 * s, (0, 0, s), wh, seg=60)
    g.cyl(.375 * s, .01 * s, (0, 0, s + .004 * s), mat((.05, .02, .008), "leather"), seg=50)
    g.tube([(.38 * s, 0, .80 * s), (.60 * s, 0, .84 * s), (.70 * s, 0, .62 * s), (.64 * s, 0, .34 * s), (.38 * s, 0, .24 * s)], .055 * s, c, seg=18)
    g.torus(.405 * s, .012 * s, (0, 0, .12 * s), wh, seg=60)
    g.torus(.415 * s, .012 * s, (0, 0, .88 * s), wh, seg=60)
    out = [put(g, "bigmug", (x, y, z))]
    import sets
    t = sets._text("mugt", p.get("text", "GRANDPA"), (0, 0, 0), .13 * s, (.86, .83, .76, 1), emit=.1)
    rz = math.radians(p.get("face", 180))
    t.location = (x + math.sin(rz) * .43 * s, y - math.cos(rz) * .43 * s, z + .5 * s)
    t.rotation_euler.z += rz
    return out + [t]


def big_glasses(x, y, z, p, rng):
    """Reading glasses lying on the table like a bridge, lenses "r" big."""
    r, g = p.get("r", 13.0), Geo()
    m = mat((.42, .26, .08), "metal")
    for s in (-1, 1):
        g.torus(r, .09 * r, (s * r * 1.25, 0, r * .98), m, r=(1.35, 0, 0), seg=44)
        g.cyl(r * .96, .3, (s * r * 1.25, 0, r * .98), mat((.75, .85, .92), "glass"), r=(1.35, 0, 0), seg=40)
        g.tube([(s * r * 2.25, 0, r * 1.2), (s * r * 2.35, r * 1.6, r * .7), (s * r * 2.2, r * 3.1, r * .12), (s * r * 1.9, r * 3.7, r * .10)], .07 * r, m, seg=10)
    g.tube([(-r * .28, 0, r * 1.1), (0, .1 * r, r * 1.32), (r * .28, 0, r * 1.1)], .08 * r, m, seg=10)
    return [put(g, "bigglasses", (x, y, z))]


def table_town(x, y, z, p, rng):
    """The board on the table as a tiny lit town: "at" = middle of its START square, "scale" .045 = 7 wide. "dusty" START, "dice"."""
    s, root = p.get("scale", .045), _root(x, y, z)
    game = game_board(0, 0, 0, {"labels": True}, rng)[0]
    game.parent = root
    r = random.Random(36)
    n = 0
    for hx, hy, k, rz in TOWN_PLAN:
        o = put(shared(("toyhouse", k, True), lambda: _toy_house(k, True)), "toyhouse", (hx, hy, 0), math.radians(rz))
        o.parent = root
    for k in range(60):
        hx, hy = r.uniform(-112, -16), r.uniform(16, 112)
        if all(math.hypot(hx - a, hy - b) > 9 for a, b, _, _ in TOWN_PLAN):
            toy_tree(hx, hy, 0, {"k": k % 2}, r)[0].parent = root
    for a, b, c, q in ((-9, 40, 7, 6), (-26, 46, 2, 1)) if p.get("dice", True) else ():
        o = giant_die(0, 0, 0, {"s": 8, "top": 5 if q == 6 else 2, "front": 3}, r)[0]
        o.parent, o.location, o.rotation_euler = root, (a - 30, b, 4), (0, 0, c)
    for a, b, t in ((-96, 60, "LUCK"), (-40, 84, "FATE")):
        for o in card_deck(a, b, 0, {"text": t, "size": 4}, r):
            o.parent = root
    if p.get("dusty", True):
        dust_cover(0, 0, 0, {}, r)[0].parent = root
    root.scale, root.rotation_euler = (s,) * 3, (0, 0, math.radians(p.get("turn", 0)))
    return [root]


TOWN_PLAN = [(-22 - 16 * i, 30, i % 16, 0) for i in range(6)] + [(-26 - 18 * i, 104, (i + 5) % 16, 180) for i in range(5)] + [(-104, 40 + 17 * i, (i + 9) % 16, 90) for i in range(4)] + \
            [(-24, 48 + 17 * i, (i + 3) % 16, -90) for i in range(4)] + [(-52, 58, 1, 0), (-78, 66, 5, 0), (-64, 84, 7, 0), (-88, 88, 2, 0)]


def dust_puff(x, y, z, p, rng):
    """Golden cloud of blown dust, about "r" big; let it grow with "scale" keys."""
    g, R, r = Geo(), p.get("r", 1.0), random.Random(3)
    ms = [mat(c, glow=p.get("glow", 1.0)) for c in ((.95, .74, .40), (.80, .66, .46), (1.0, .86, .58))]
    for k in range(int(p.get("count", 420))):
        d = np.array([r.gauss(0, 1), r.gauss(0, 1), abs(r.gauss(0, .8))])
        d = d / np.linalg.norm(d) * R * r.random() ** .6
        g.ball(R * r.uniform(.008, .024), d + np.array([-.5 * R * r.random(), 0, 0]), ms[k % 3], seg=5)
    o = put(g, "beam", (x, y, z))
    o.visible_shadow = False
    return [o]


def round_table(x, y, z, p, rng):
    """Heavy round table "r" with a turned foot and a lace cloth edge, top at 2.7."""
    r, g = p.get("r", 5.2), Geo()
    w, d = mat((.26, .11, .045), "wood"), mat((.16, .065, .025), "wood")
    g.cyl(r, .32, (0, 0, 2.54), w, seg=60)
    g.torus(r, .13, (0, 0, 2.54), d, seg=60)
    g.zloft([(0, .5, .5), (.4, .9, .9), (.9, .5, .5), (1.6, .75, .75), (2.4, 1.1, 1.1)], d, e=2, seg=24)
    for k in range(4):
        a = k * math.pi / 2 + .78
        g.tube([(0, 0, .75), (1.3 * math.cos(a), 1.3 * math.sin(a), .6), (2.2 * math.cos(a), 2.2 * math.sin(a), .15)], [.34, .28, .22], d, seg=10)
    return [put(g, "roundtable", (x, y, z))]


def wait_chair(x, y, z, p, rng):
    """Wooden chair with armrests, front to -y, seat at 1.75 with a small red cushion ("cushion"); "dusty" = grey layer and a cobweb."""
    g, w = Geo(), mat((.30, .14, .055), "wood")
    for sx in (-1, 1):
        g.zloft([(0, .14, .14), (1.6, .18, .18)], w, at=(sx * 1.2, -1.1, 0), e=2, seg=12)
        g.tube([(sx * 1.2, 1.1, 0), (sx * 1.2, 1.15, 1.7), (sx * 1.15, 1.45, 5.0)], .17, w, seg=12)
        g.ball(.24, (sx * 1.15, 1.45, 5.1), w, seg=12)
        g.tube([(sx * 1.2, -1.1, 1.6), (sx * 1.25, -1.1, 2.8), (sx * 1.25, 1.2, 2.9)], .13, w, seg=10)
    g.rbox((2.9, 2.7, .25), (0, 0, 1.55), w, .1)
    for k in range(5):
        g.tube([(-.8 + k * .4, 1.2, 1.7), (-.8 + k * .4, 1.42, 4.4)], .08, w, seg=8)
    g.rbox((2.6, .25, .8), (0, 1.44, 4.6), w, .1, r=(-.1, 0, 0))
    if p.get("cushion", True):
        g.ball(1.0, (0, -.1, 1.85), mat((.62, .05, .05), "cloth"), scale=(1.15, 1.1, .28), seg=24)
        g.ball(.10, (0, -.1, 2.12), mat(GOLD, "metal"), seg=8)
    if p.get("dusty"):
        dm = mat(DUST, "cloth")
        for a, b, c, e in ((.2, -.3, 2.08, .55), (-.5, .2, 2.06, .4), (.5, .4, 2.05, .45), (-.1, 1.42, 5.02, .5), (.6, 1.42, 5.0, .4), (-1.25, 0, 3.02, .4), (1.25, -.2, 3.02, .4)):
            g.ball(e, (a, b, c), dm, scale=(1.3, .9 if c < 3 else .35, .18), seg=10)
    return [put(g, "waitchair", (x, y, z))]


def old_calendar(x, y, z, p, rng):
    """Tear-off calendar that stopped: "text" month, yellowed, corner curled; "at" = centre."""
    g = Geo()
    g.rbox((2.1, .16, 3.0), (0, 0, 0), mat((.72, .62, .40), "cloth"), .04)
    g.rbox((2.1, .2, .7), (0, -.02, 1.2), mat((.50, .07, .05), "cloth"), .04)
    ink = mat((.10, .07, .05), "plastic")
    for i in range(7):
        for j in range(4):
            g.box((.13, .04, .13), (-.78 + i * .26, -.10, .45 - j * .42), ink)
    g.torus(.22, .035, (.0, -.13, -.39 + .42), mat((.7, .05, .04), "plastic"), r=UP, seg=18)
    g.poly([(.55, -1.5), (1.06, -1.5), (1.06, -.95)], .02, mat((.86, .80, .62), "cloth"), at=(0, -.16, 0), r=(-.12, 0, 0))
    import sets
    return [put(g, "oldcal", (x, y, z)), sets._text("calt", p.get("text", "MAY"), (x, y - .15, z + 1.2), .42, (.9, .85, .7, 1), emit=.1)]


def grandpa_photo(x, y, z, p, rng):
    """Wide photo on the wall, 4.6 x 3.6: two people "who" [a, b] behind a game board with coloured squares."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (640, 480), (176, 150, 112))
    d = ImageDraw.Draw(im)
    for k in range(9):
        d.rectangle((k * 80 - 8, 0, k * 80 + 6, 480), fill=(160, 132, 96))
    a, b = (W5.portrait(W5._custom(w), 300, 360, bg=(176, 150, 112), expr="laugh") for w in p.get("who", ["Bix", "Milo"]))
    mask = lambda q: Image.new("L", q.size, 255)
    a, b = a.resize((330, 396)), b.resize((250, 300))
    im.paste(a.convert("RGB").crop((20, 40, 310, 396)), (20, 40), mask(a).crop((20, 40, 310, 396)))
    im.paste(b.convert("RGB").crop((10, 20, 240, 300)), (365, 130), mask(b).crop((10, 20, 240, 300)))
    d.rounded_rectangle((425, 326, 575, 358), 14, fill=(178, 34, 38))
    d.rounded_rectangle((538, 348, 568, 404), 8, fill=(162, 28, 34))
    d.polygon([(60, 400), (580, 400), (640, 480), (0, 480)], fill=(226, 214, 184))
    for k in range(12):
        c = tuple(int(255 * v ** .45) for v in SQ[k % 8])
        d.polygon([(70 + k * 42, 404), (108 + k * 42, 404), (112 + k * 44 + (k - 6) * 4, 430), (68 + k * 44 + (k - 6) * 4, 430)], fill=c)
    d.rectangle((300, 372, 336, 408), fill=(240, 236, 224), outline=(60, 50, 40), width=3)
    d.ellipse((313, 385, 323, 395), fill=(30, 25, 25))
    im = Image.blend(im, im.convert("L").convert("RGB"), .22)
    g, w = Geo(), mat((.46, .28, .08), "wood")
    for q, c, e, f in ((0, 1.7, 4.9, .36), (0, -1.7, 4.9, .36), (-2.28, 0, .36, 3.7), (2.28, 0, .36, 3.7)):
        g.rbox((e, .30 if e > 1 else .26, f), (q, -.1, c), w, .08)
    root = _root(x, y, z)
    for o in (put(g, "gpframe", (0, 0, 0)), W2._picture("gpphoto", im, 4.35, 3.26, (0, -.12, 0), glow=.12)):
        o.parent = root
    root.scale = (p.get("scale", 1.0),) * 3
    return [root]


def piece_base(g):
    """Round coloured disc under the feet of a playing piece."""
    g.cyl(1.55, .30, (0, 0, -.15), mat((.86, .84, .76), "plastic"), seg=34, edge=.07)
    g.torus(1.5, .07, (0, 0, -.02), mat(GOLD, "metal"), seg=34)


PIECES.update({"game_board": game_board, "toy_house": toy_house, "toy_tree": toy_tree, "giant_die": giant_die, "card_deck": card_deck, "jail_cage": jail_cage, "beach_square": beach_square,
               "dust_fall": dust_fall, "dust_cover": dust_cover, "table_plain": table_plain, "big_mug": big_mug, "big_glasses": big_glasses, "table_town": table_town, "dust_puff": dust_puff,
               "round_table": round_table, "wait_chair": wait_chair, "old_calendar": old_calendar, "grandpa_photo": grandpa_photo})


def dust_layer(g, shoulders=False):
    """Grey dust on a head (head-joint space) or on the shoulders (figure space). Accessory "dusty"."""
    import figure
    r, m = random.Random(8), [mat(_mul(DUST, q), "cloth") for q in (1.3, 1.45, 1.6)]
    if shoulders:
        for i in range(26):
            q = r.choice((-1, 1))
            g.ball(r.uniform(.07, .15), (q * r.uniform(.62, 1.22), r.uniform(-.28, .28), 3.93 - .02 * i % .06), m[i % 3], scale=(1.4, 1.3, .5), seg=8)
        return
    for i in range(70):
        p, n = figure.surf(figure.direc(r.uniform(0, 360), r.uniform(30, 90)), .24)
        g.ball(r.uniform(.09, .2), p, m[i % 3], scale=(1.3, 1.3, .6), seg=8)


def _h_die(g):
    s, bk = .62, mat((.02, .02, .025), "plastic")
    g.rbox((s, s, s), (0, -.3, .1), mat((.88, .86, .80), "plastic"), s * .17, r=(.3, 0, .5), seg=5)
    R = rot(.3, 0, .5)
    for i, j in PIPS[5]:
        g.ball(s * .085, R @ np.array([i * s * .25, -s / 2, j * s * .25]) + (0, -.3, .1), bk, seg=8)
    for i, j in PIPS[2]:
        g.ball(s * .085, R @ np.array([i * s * .25, j * s * .25, s / 2]) + (0, -.3, .1), bk, seg=8)


def armchair(x, y, z, p, rng):
    """Old wing chair with buttons, 4.4 wide, front to -y, seat at 1.75; "color"."""
    g, c = Geo(), tuple(p.get("color", (.20, .09, .05)))
    m, d, w = mat(c, "cloth"), mat(_mul(c, .6), "cloth"), mat((.14, .06, .025), "wood")
    g.rbox((3.4, 3.2, .9), (0, 0, 1.0), m, .3)
    g.rbox((2.9, 2.9, .5), (0, -.2, 1.55), mat(_mul(c, 1.3), "cloth"), .22)
    g.rbox((3.5, .9, 5.0), (0, 1.5, 3.4), m, .42, r=(-.10, 0, 0))
    for s in (-1, 1):
        g.rbox((.8, 3.0, 1.0), (s * 1.85, -.05, 2.2), m, .36)
        g.cyl(.50, .3, (s * 1.85, -1.55, 2.35), d, r=UP, seg=20)
        g.rbox((.55, 1.5, 2.6), (s * 1.75, .95, 4.4), m, .26, r=(0, 0, -s * .25))
        for q in (-1.2, 1.3):
            g.zloft([(0, .14, .14), (.6, .22, .22)], w, at=(s * 1.4, q, 0), e=2, seg=10)
    for k in range(9):
        g.ball(.10, (-.9 + (k % 3) * .9, 1.02 - .10 * (k // 3), 3.0 + (k // 3) * .85), d, seg=8)
    return [put(g, "armchair", (x, y, z))]


def human_arm(x, y, z, p, rng):
    """A person's forearm and hand that comes into a close-up. "at" = finger tips pinch here; "from" = elbow relative to it, "skin", "sleeve", "old", "open" 0..1, "scale"."""
    g = Geo()
    sk = mat(tuple(p.get("skin", (.84, .52, .35))), "skin")
    sl = mat(tuple(p.get("sleeve", (.32, .13, .07))), "knit")
    a = np.array(p.get("from", (-3, 3, 2.2)), float)
    d = -a / np.linalg.norm(a)
    s = np.cross(d, (0, 0, 1.0))
    s /= np.linalg.norm(s)
    u = np.cross(s, d)
    w = -d * 1.0 + u * .25     # wrist
    k, op = d * .36 + u * .30 + w, p.get("open", 0.0)
    g.tube([a, w - d * .28], [.50, .40], sl, seg=18)
    g.torus(.40, .08, w - d * .30, sl, r=tuple(np.array([math.atan2(-d[1], math.hypot(d[0], d[2])) * 0 + math.pi / 2, 0, math.atan2(d[1], d[0]) + math.pi / 2])), seg=18)
    g.tube([w - d * .3, w, w + d * .18], [.25, .23, .30], sk, seg=14)
    g.tube([w + d * .06, w + d * .34 + u * .02, w + d * .58], [.30, .37, .28], sk, seg=16)
    for i in range(4):
        q = (i - 1.5) * .175
        b = w + d * .58 + s * q + u * .06
        t = np.array([0, 0, 0.]) + s * q * (.35 + op) + d * op * .5 + u * .04
        m = (b + t) / 2 + u * (.20 - .10 * op) + d * .06
        g.tube([b, m, t], [.105, .10, .075], sk, seg=10)
        g.ball(.078, t, sk, seg=8)
        if p.get("old"):
            g.ball(.11, m, sk, seg=8)
            g.ball(.035, w + d * (.30 + .05 * i) + s * q + u * .345, mat((.55, .32, .20), "skin"), scale=(1, 1, .3), seg=6)
    b, t = w + d * .24 - s * .30 - u * .06, -u * .10 - s * (.10 + .5 * op)
    g.tube([b, (b + t) / 2 - s * .10 - u * .06, t], [.13, .115, .08], sk, seg=10)
    g.ball(.085, t, sk, seg=8)
    return [put(g, "humanarm", (x, y, z), 0, p.get("scale", 1.0))]


P.HELD.update({"die": W2._up(_h_die)})
PIECES.update({"armchair": armchair, "human_arm": human_arm})


# ================================================================ ep37: the town of jars, where every word glows
WORDGOLD = (1.0, .60, .13)
WORDS = ["HI", "YES", "LOOK", "WAIT", "LAUGH", "HOME", "STAR", "THANKS", "RAIN", "FUNNY", "SOUP", "WHY", "MOON", "DOG", "SORRY", "PLEASE", "TREE", "SING", "WARM", "FRIEND", "AGAIN", "STAY"]
_CURVES = {}


def _word_obj(text, size, strength=5.0, name="word"):
    """Golden 3D letters; the same word shares one curve."""
    key = (text, strength)
    c = _CURVES.get(key)
    try:
        c and c.name
    except ReferenceError:
        c = None
    if c is None:
        c = bpy.data.curves.new("word", "FONT")
        c.body, c.size, c.align_x, c.align_y, c.extrude, c.bevel_depth, c.bevel_resolution = text, 1.0, "CENTER", "CENTER", .07, .022, 1
        c.materials.append(mat(WORDGOLD, glow=strength))
        _CURVES[key] = c
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    o.rotation_euler, o.scale = (math.pi / 2, 0, 0), (size,) * 3
    return o


def glow_word(x, y, z, p, rng):
    """One glowing golden word that flies: "text", "size", "strength", "halo" 0..1, "sparks" (little lights trailing towards -x, 0 = none), "power" (real light)."""
    s, t = p.get("size", 1.2), str(p.get("text", "HI"))
    root = _root(x, y, z)
    o = _word_obj(t, s, p.get("strength", 5.0))
    o.parent = root
    w = max(1.0, len(t) * .36) * s
    g = Geo()
    if p.get("halo", 1):
        g.ball(1.0, (0, 1.25 * s, .0), W._light_mat("wordhalo", (1.0, .55, .14), .9, .30), scale=(w * 1.25, 1.15 * s, s * 1.15), seg=36)
        W._ghost(_hang(put(g, "beam", (0, 0, 0)), root))
    if p.get("sparks", 0):
        q, r = Geo(), random.Random(3)
        d = np.array(p.get("dir", (-1, 0, 0)), float)
        for k in range(int(p["sparks"])):
            u = r.random() ** 1.6
            q.ball(s * r.uniform(.03, .075) * (1.2 - u), d * (w * .6 + u * 9 * s) + np.array([r.gauss(0, .22), r.gauss(0, .22), r.gauss(0, .26)]) * s, mat(WORDGOLD, glow=6), seg=5)
        W._ghost(_hang(put(q, "beam", (0, 0, 0)), root))
    if p.get("power"):
        l = bpy.data.lights.new("wordlight", "POINT")
        l.energy, l.color, l.shadow_soft_size = p["power"], (1, .68, .30), .5
        lo = bpy.data.objects.new("wordlight", l)
        bpy.context.collection.objects.link(lo)
        lo.parent, lo.location = root, (0, -.7, 0)
    return [root]


def word_swarm(x, y, z, p, rng):
    """Many glowing words in a box "w" x "d" x "h"; content twice as high as "h" for "drift": {"axis": "z", "v": 1, "lo": z - h, "span": h}. "count", "size", "strength", "seed"."""
    r, root, h = random.Random(int(p.get("seed", 1))), _root(x, y, z), p.get("h", 20.0)
    w, d, twice = p.get("w", 40.0), p.get("d", 20.0), 2 if p.get("drift") else 1
    for k in range(int(p.get("count", 40))):
        a = (r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), r.uniform(0, h))
        t, s, rz, rx = r.choice(p.get("words", WORDS)), p.get("size", 1.0) * r.uniform(.6, 1.3), r.uniform(-.5, .5), r.uniform(-.25, .25)
        for q in range(twice):
            o = _word_obj(t, s, p.get("strength", 4.0))
            o.parent, o.location, o.rotation_euler = root, (a[0], a[1], a[2] + q * h), (math.pi / 2, rx, rz)
    g = Geo()
    for k in range(int(p.get("count", 40)) * 2):
        a = (r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), r.uniform(0, h))
        for q in range(twice):
            g.ball(p.get("size", 1.0) * r.uniform(.03, .08), (a[0], a[1], a[2] + q * h), mat(WORDGOLD, glow=5), seg=5)
    W._ghost(_hang(put(g, "beam", (0, 0, 0)), root))
    return [root]


def _jar_glass(rim=.45, a=.07):
    return W._light_mat(f"jarglass{rim}{a}", (.55, .78, .92), .55, a, rim)


def _lid(g, r, h, z, c, n=40):
    """Metal screw lid with a ribbed edge."""
    m, d = mat(c, "metal"), mat(_mul(c, .55), "metal")
    g.zloft([(0, r, r), (h * .8, r, r), (h, r * .94, r * .94), (h * 1.03, r * .8, r * .8), (h * .96, r * .78, r * .78)], m, at=(0, 0, z), e=2, seg=max(20, n))
    for k in range(n):
        a = k * 2 * math.pi / n
        g.rbox((r * .05, r * .09, h * .66), (r * 1.0 * math.cos(a), r * 1.0 * math.sin(a), z + h * .38), d, .01, r=(0, 0, a + math.pi / 2), seg=1)
    g.torus(r * 1.01, h * .05, (0, 0, z + h * .06), d, seg=n)


LIDS = [(.62, .42, .16), (.55, .10, .07), (.16, .34, .30), (.50, .50, .52), (.20, .24, .46), (.58, .30, .08)]


def _jar_house_geo(k, lit, r, h):
    g, rr = Geo(), random.Random(k * 7 + 3)
    lid = LIDS[k % 6]
    st, wd = mat((.17, .17, .19), "cloth"), mat([(.32, .12, .05), (.10, .20, .24), (.36, .22, .08), (.22, .08, .14)][k % 4], "wood")
    g.cyl(r + .5, .5, (0, 0, .25), st, seg=44, edge=.12)                                  # stone foot
    g.cyl(r - .25, .2, (0, 0, .62), mat((.26, .15, .07), "wood"), seg=40)                   # floor
    wall = [(.34, .13, .10), (.12, .20, .28), (.30, .24, .10), (.16, .24, .14), (.27, .14, .25)][k % 5]
    wm = mat(tuple(min(1, 1.5 * v) for v in wall) if lit else _mul(wall, .75), "stripes", _mul(wall, .55), .7, glow=.35 if lit else 0)
    g.shell([(.7, r * .80, r * .80), (h * .80, r * .80, r * .80)], wm, .08, keep=lambda d, z: d > -20 or d < -160, e=2, seg=60)   # papered back wall behind the glass
    g.cyl(r * .80, .16, (0, 0, h * .46), mat((.22, .12, .055), "wood"), seg=40)               # upper floor
    lamp = mat((1, .70, .32), glow=7 if lit else .55)
    for zz in (h * .33, h * .70):
        g.zloft([(0, .62, .62), (.65, .30, .30)], lamp, at=(rr.uniform(-1.4, 1.4), -.2, zz), e=2, seg=16)
    g.rbox((2.6, 1.2, .5), (-r * .30, -.5, h * .46 + .42), mat([(.5, .1, .1), (.1, .3, .4), (.7, .6, .4)][k % 3], "cloth"), .15)   # bed upstairs
    g.rbox((1.0, .7, .3), (-r * .52, -.5, h * .46 + .75), mat((.8, .78, .7), "cloth"), .12)
    g.rbox((1.7, .5, 2.6), (r * .42, .4, h * .46 + 1.4), wd, .06)                            # shelf upstairs
    for q in range(6):
        g.rbox((.2, .3, .7), (r * .42 - .6 + q * .24, .1, h * .46 + 1.5), mat(TOY[(q + k) % 8], "cloth"), .02)
    g.rbox((1.9, 1.1, .18), (r * .36, -.7, 2.2), wd, .05)                                    # table downstairs
    g.cyl(.12, 1.5, (r * .36, -.7, 1.45), wd, seg=10)
    dm = mat([(.42, .16, .05), (.07, .25, .30), (.46, .30, .08), (.30, .06, .08)][(k + 1) % 4], "wood")
    fy = -r - .12
    g.rbox((3.9, .55, 6.9), (0, fy + .25, 3.75), mat((.30, .27, .22), "cloth"), .14)          # door frame
    g.rbox((3.1, .5, 6.2), (0, fy + .02, 3.65), dm, .1)
    for q in range(3):
        g.box((.05, .54, 5.9), (-.78 + q * .78, fy + .015, 3.65), mat(_mul((.2, .1, .05), .5)))
    for zz in (1.6, 5.7):
        g.rbox((3.0, .58, .22), (0, fy, zz), mat(BLACK, "metal"), .03)
    g.ball(.17, (1.15, fy - .34, 3.5), mat(GOLD, "metal"), seg=12)
    g.rbox((4.2, 1.9, .5), (0, fy - .8, .28), st, .1)
    g.rbox((3.0, 1.1, .1), (0, fy - .85, .58), mat((.30, .10, .07), "knit"), .03)
    g.rbox((.3, .5, .9), (2.45, fy - .05, 5.3), mat(BLACK, "metal"), .06)                     # wall lamp
    g.ball(.26, (2.45, fy - .4, 5.2), mat((1, .72, .36), glow=6 if lit else 1.6), scale=(1, 1, 1.3), seg=12)
    g.rings([((0, -r * .985 * math.cos(q) - .10, h * .69), np.array([math.cos(0), 0, 0]), np.array([0, 0, 1.]), 0.01, .01) for q in (0, .01)], st, e=2, seg=6)
    lab = mat((.72, .62, .42), "cloth")   # paper label like on a jam jar, bent round the glass
    pts = [(1.02 * r * math.sin(q), -1.02 * r * math.cos(q), h * .70) for q in np.linspace(-.52, .52, 15)]
    g.tube(pts, 1.0, lab, flat=(.95, .04), ref=(0, 0, 1), seg=10)
    g.tube([(1.03 * a, 1.03 * b, c) for a, b, c in pts], 1.0, mat((.45, .12, .08), "cloth"), flat=(.12, .03), ref=(0, 0, 1), seg=6)
    _lid(g, r * .90, h * .15, h, lid)
    g.cyl(.55, 1.8, (r * .42, .8, h * 1.15 + .8), mat((.20, .19, .20), "metal"), seg=16)       # stove pipe
    g.cyl(.75, .2, (r * .42, .8, h * 1.15 + 1.9), mat((.20, .19, .20), "metal"), seg=16)
    return g


def _jar_body(r, h):
    g = Geo()
    g.zloft([(.5, r * .97, r * .97), (.9, r, r), (h * .82, r, r), (h * .93, r * .93, r * .93), (h * .97, r * .84, r * .84), (h * 1.0, r * .84, r * .84)], _jar_glass(), e=2, seg=56)
    return g


def _jar_shine(r, h):
    g, w = Geo(), W._light_mat("jarshine", (.85, .95, 1.0), .9, .42)
    for az, a, b, t in ((-2.35, .16, .78, .34), (-2.18, .22, .70, .12), (-.72, .30, .74, .16)):
        g.tube([(1.005 * r * math.cos(az), 1.005 * r * math.sin(az), h * q) for q in np.linspace(a, b, 8)], 1.0, w, flat=(t, .02), ref=(-math.sin(az), math.cos(az), 0), seg=6)
    return g


def jar_house(x, y, z, p, rng):
    """House in a preserving jar: glass round a papered room on two floors, wooden door, paper label, screw lid as the roof (top at 1.15 h). "k" 0-29, "lit", "r" 5.4, "h" 12, "name" on the label."""
    k, lit, r, h = int(p.get("k", 0)), bool(p.get("lit", False)), p.get("r", 5.4), p.get("h", 12.0)
    root = _root(x, y, z)
    _hang(put(shared(("jarhouse", k, lit, r, h), lambda: _jar_house_geo(k, lit, r, h)), "jarhouse", (0, 0, 0)), root)
    W._ghost(_hang(put(shared(("jarbody", r, h), lambda: _jar_body(r, h)), "beam", (0, 0, 0)), root))
    W._ghost(_hang(put(shared(("jarshine", r, h), lambda: _jar_shine(r, h)), "beam", (0, 0, 0)), root))
    if p.get("name"):
        import sets
        t = sets._text("jarname", p["name"], (0, -1.05 * r - .02, h * .70 - .33), .95, (.14, .07, .04, 1), emit=.02)
        t.parent = root
    return [root]


def jar_light(x, y, z, p, rng):
    """What fills a jar house when everybody talks: golden light and words turning inside the glass. Same "r"/"h" as the house, "power"."""
    r, h, root = p.get("r", 5.4), p.get("h", 12.0), _root(x, y, z)
    g = Geo()
    g.zloft([(.9, r * .7, r * .7), (h * .5, r * .93, r * .93), (h * .92, r * .75, r * .75)], W._light_mat("jarfull", (1.0, .55, .15), 1.5, .50), e=2, seg=30)
    W._ghost(_hang(put(g, "beam", (0, 0, 0)), root))
    q = random.Random(int(p.get("seed", 1)))
    for k in range(int(p.get("count", 7))):
        a = -math.pi / 2 + q.uniform(-1.1, 1.1)
        o = _word_obj(q.choice(WORDS), q.uniform(.7, 1.1), 5)
        o.parent, o.location, o.rotation_euler = root, (r * .86 * math.cos(a), r * .86 * math.sin(a), q.uniform(1.5, h * .88)), (math.pi / 2, q.uniform(-.2, .2), a + math.pi / 2)
    if p.get("power"):
        l = bpy.data.lights.new("jarlight", "POINT")
        l.energy, l.color, l.shadow_soft_size = p["power"], (1, .66, .28), 1.5
        lo = bpy.data.objects.new("jarlight", l)
        bpy.context.collection.objects.link(lo)
        lo.parent, lo.location = root, (0, -r - 3.5, h * .55)
    return [root]


def terraces(x, y, z, p, rng):
    """Town terraces, front edge at "at": "n" steps, each "d" deep and "s" high, "w" wide: rubble wall, plank walk, railing with lanterns, ladders between them."""
    n, w, d, s = int(p.get("n", 4)), p.get("w", 150.0), p.get("d", 22.0), p.get("s", 8.0)
    g, r = Geo(), random.Random(5)
    ms = [mat(_mul((.16, .17, .20), q), "cloth") for q in (.75, .9, 1.05, 1.2)]
    wd, dk, bk = mat((.24, .13, .06), "wood"), mat((.13, .07, .035), "wood"), mat(BLACK, "metal")
    for i in range(n):
        y0, zt = i * d, i * s
        g.box((w, d * (n - i) + 2, s), (0, y0 + (d * (n - i) + 2) / 2 + .5, zt - s / 2 - .15), ms[1])
        a = -w / 2
        while a < w / 2:   # rubble front
            b = r.uniform(1.8, 3.6)
            for j in range(4):
                g.rbox((b - .12, .7, s / 4 - .1), (a + b / 2 + (j % 2) * .8, y0 + .35 + r.uniform(-.1, .1), zt - s + (j + .5) * s / 4 - .1), r.choice(ms), .18, seg=1)
            a += b
        for q in range(int(w / 1.3)):   # plank walk
            g.box((1.22, 5.2, .22), (-w / 2 + .65 + q * 1.3, y0 + 2.6, zt - .06 + .015 * (q % 3)), wd if q % 4 else dk)
        g.box((w, .5, .5), (0, y0 + .1, zt), dk)
        gap = p.get("gap", 7.0) if i == 0 else 0
        for q in range(int(w / 6) + 1):
            px = -w / 2 + q * 6
            if abs(px) < gap:
                continue
            g.rbox((.35, .35, 2.7), (px, y0 + .3, zt + 1.3), dk, .06)
            if q % 3 == 1:
                g.rbox((.5, .5, .8), (px, y0 + .3, zt + 3.0), mat((1, .62, .25), glow=2.2), .08)
                g.rbox((.7, .7, .16), (px, y0 + .3, zt + 3.5), bk, .04)
        for side in (-1, 1):
            for zz in (1.2, 2.3):
                g.box((w / 2 - gap, .16, .2), (side * (w / 2 + gap) / 2, y0 + .3, zt + zz), wd)
        if i:
            for lx in p.get("ladders", (-28, 14, 42)):
                for q in (-.7, .7):
                    g.rbox((.2, .2, s + 2.6), (lx + q + (i % 2) * 7, y0 - .5, zt - s / 2 + 1.0), wd, .04, r=(-.08, 0, 0))
                for q in range(9):
                    g.rbox((1.5, .16, .16), (lx + (i % 2) * 7, y0 - .5 - (q - 4) * .075, zt - s + .7 + q * .95), wd, .04)
    return [put(g, "terraces", (x, y, z))]


def small_jar(g, at, s=1.0, fill=None, lid=(.42, .40, .38), tilt=(0, 0, 0), n=14, letters=False):
    """Preserving jar as big as a hand, 1 high at s = 1, on its bottom at "at"; fill None = black and empty."""
    q = Geo()
    if fill is None:
        q.zloft([(0, .30, .30), (.06, .36, .36), (.66, .36, .36), (.76, .28, .28), (.82, .28, .28)], mat((.045, .055, .065), "plastic"), e=2, seg=n)
        q.tube([(-.25, -.27, .14), (-.25, -.27, .62)], .025, mat((.35, .42, .48), "plastic"), seg=4)
    else:
        q.zloft([(0, .30, .30), (.06, .36, .36), (.66, .36, .36), (.76, .28, .28), (.82, .28, .28)], _jar_glass(.5, .16), e=2, seg=n)
        top = .08 + .62 * fill
        q.zloft([(.05, .24, .24), (.10, .31, .31), (top - .05, .31, .31), (top, .22, .22)], mat((1.0, .58, .12), glow=3.2), e=2, seg=n)
        r = random.Random(4)
        for k in range(int(10 * fill) + 2):
            a = r.uniform(-2.7, -.45)
            q.ball(.04, (.35 * math.cos(a), .35 * math.sin(a), r.uniform(.12, top)), mat((1, .86, .50), glow=9), seg=6)
    m = mat(lid, "metal")
    q.zloft([(.80, .33, .33), (.97, .33, .33), (1.0, .28, .28)], m, e=2, seg=n)
    if n > 10:
        for k in range(14):
            a = k * 2 * math.pi / 14
            q.box((.02, .03, .13), (.335 * math.cos(a), .335 * math.sin(a), .885), mat(_mul(lid, .5), "metal"), r=(0, 0, a + math.pi / 2))
    _merge(g, q, at, s, tilt)


def chest_jar(g, fill):
    """The word jar on a strap on the chest (figure space). Accessories jar_full, jar_half, jar_low, jar_dark."""
    st = mat((.26, .12, .05), "leather")
    for q in (-1, 1):
        g.tube([(q * .50, -.02, 4.06), (q * .52, -.42, 3.86), (q * .42, -.70, 3.4), (q * .22, -.88, 3.18)], .055, st, seg=6)
    g.tube([(.50, -.02, 4.06), (.36, .42, 4.08), (-.36, .42, 4.08), (-.50, -.02, 4.06)], .055, st, seg=6)
    small_jar(g, (0, -.95, 2.42), .92, fill, n=22)
    g.torus(.34, .035, (0, -.95, 3.14), st, seg=20)


JARS = {"jar_full": 1.0, "jar_half": .45, "jar_low": .12, "jar_dark": None}


def jar_hill(x, y, z, p, rng):
    """Hill "r" wide and "h" high made of dead, dark jars, thousands of them, with crooked name tags; surface height = hill_z(). "clear" half width of a path up the front."""
    R, h, r = p.get("r", 34.0), p.get("h", 20.0), random.Random(11)
    g, base = Geo(), mat((.03, .035, .045), "plastic")
    g.zloft([(0, R * 1.02, R * .82)] + [(h * (1 - q * q) - .5, R * q, R * q * .8) for q in (.9, .8, .7, .6, .5, .4, .3, .2, .1, .02)], base, e=2, seg=40)
    kinds = []
    for q in range(5):
        j = Geo()
        small_jar(j, (0, 0, -.4), 1.0, None, [(.30, .28, .26), (.34, .16, .10), (.20, .24, .26), (.36, .30, .14), (.16, .15, .15)][q], n=9)
        kinds.append(j)
    n = int(p.get("count", 1500))
    for i in range(n):
        u, a = math.sqrt((i + .5) / n), i * 2.39996
        if math.sin(a) > .45 and u > .5:   # nobody sees the back
            continue
        px, py = R * u * math.cos(a), R * .8 * u * math.sin(a)
        _merge(g, kinds[i % 5], (px, py, hill_z(px, py, R, h) + r.uniform(-.1, .25)), r.uniform(1.0, 1.9), (r.uniform(-1.3, 1.3), r.uniform(-1.3, 1.3), r.uniform(0, 6)))
    tag, ink = mat((.62, .52, .34), "cloth"), mat((.10, .06, .04), "plastic")
    for i in range(26):
        a, u = r.uniform(-2.9, -.25), r.uniform(.25, .98)
        px, py = R * u * math.cos(a), R * .8 * u * math.sin(a)
        c, t = np.array([px, py, hill_z(px, py, R, h) + 1.5]), (r.uniform(-.3, .1), r.uniform(-.4, .4), r.uniform(-.4, .4))
        g.rbox((1.9, .08, .95), c, tag, .05, r=t, seg=1)
        for k in range(3):
            g.box((1.3 - .4 * (k == 2), .1, .07), c + (0, -.03, .22 - k * .22), ink, r=t)
        g.tube([c + (0, .05, -.4), c + (0, .1, -1.6)], .05, mat((.30, .22, .12), "wood"), seg=5)
    return [put(g, "jarhill", (x, y, z))]


def hill_z(px, py, R=34.0, h=20.0):
    q = min(1.0, math.hypot(px / R, py / (R * .8)))
    return h * (1 - q * q)


def jar_room(x, y, z, p, rng):
    """Bedroom inside a jar: round plank floor "r" (11), glass all round the back with the night behind it, glass ribs, the ribbed lid as the ceiling at "h" (12.5). Outdoor set, "ground": false."""
    R, h, g = p.get("r", 11.0), p.get("h", 12.5), Geo()
    n = int(2 * R / 1.1)
    for k in range(n):
        xx = -R + (k + .5) * 2 * R / n
        d = math.sqrt(max(.2, R * R - xx * xx))
        g.box((2 * R / n - .05, 2 * d, .4), (xx, 0, -.2 - .01 * (k % 2)), mat(_mul((.30, .16, .07), (.85, 1, 1.12)[k % 3]), "wood"))
    g.torus(R + .1, .35, (0, 0, .1), mat((.22, .30, .34), "plastic"), seg=70)
    keep = lambda d, q: d > -38 or d < -142
    g.shell([(0, R + .1, R + .1), (1.6, R + .12, R + .12)], mat((.34, .20, .11), "wood"), .12, keep=keep, e=2, seg=80)      # low panelling
    g.shell([(1.6, R + .22, R + .22), (1.85, R + .22, R + .22)], mat((.46, .30, .15), "wood"), .24, keep=keep, e=2, seg=80)
    lid, ld = mat((.60, .40, .15), "metal"), mat((.30, .19, .07), "metal")
    g.cyl(R + .6, .5, (0, 0, h + .5), lid, seg=70)
    for q in range(3):
        g.torus(R * (.92 - .25 * q), .22, (0, 0, h + .2), ld, seg=60)
    for q in range(3):   # the thread of the neck
        g.torus(R + .15, .20, (0, 0, h - 1.7 + q * .62), mat((.40, .56, .64), "plastic"), seg=70, arc=(-38, 218))
    out = [put(g, "jarroom", (x, y, z))]
    q = Geo()
    q.shell([(1.8, R + .1, R + .1), (h, R + .1, R + .1)], W._light_mat("roomglass", (.40, .62, .82), .35, .10, .30), .05, keep=keep, e=2, seg=80)
    out.append(W._ghost(put(q, "beam", (x, y, z))))
    s, w = Geo(), W._light_mat("roomshine", (.70, .85, 1.0), .6, .15)
    for a0, a1, b0, b1, t in ((.62, .62, 3, 10, .32), (.72, .72, 4, 9, .10), (2.35, 2.35, 3.4, 10.4, .22), (1.86, 1.86, 5, 10, .10)):
        s.tube([(R * math.cos(a0), R * math.sin(a0), q_) for q_ in np.linspace(b0, b1, 6)], 1.0, w, flat=(t, .02), ref=(-math.sin(a0), math.cos(a0), 0), seg=6)
    out.append(W._ghost(put(s, "beam", (x, y, z))))
    return out


def school_stage(x, y, z, p, rng):
    """School stage 24 wide: planks 2 high, swagged red curtain with gold fringe, three choir steps, footlights. The steps stand at y 2.6 / 4.4 / 6.2, tops at z 2.7 / 3.6 / 4.5."""
    g, w, r = Geo(), p.get("w", 24.0), random.Random(3)
    wd, dk = mat((.32, .17, .075), "wood"), mat((.16, .08, .035), "wood")
    red, rd, go = mat((.46, .03, .04), "cloth"), mat((.28, .015, .025), "cloth"), mat((.80, .52, .12), "knit")
    g.box((w, 14, 1.9), (0, 5, .95), dk)
    for k in range(int(w / 1.2)):
        g.box((1.14, 14.4, .16), (-w / 2 + .6 + k * 1.2, 4.9, 1.95 + .01 * (k % 2)), wd)
    for k in range(int(w / 1.6)):
        g.rbox((1.45, .2, 1.5), (-w / 2 + .8 + k * 1.6, -2.1, .9), wd, .05)
    for i, zt in enumerate((2.7, 3.6, 4.5)):
        g.rbox((13.6 - i * .6, 1.9, zt - 2), (0, 2.7 + i * 1.85, (zt + 2) / 2), dk, .05)
        g.rbox((13.7 - i * .6, 1.95, .14), (0, 2.7 + i * 1.85, zt - .02), wd, .04)
    for k in range(int(w / .62)):   # back curtain in folds
        g.cyl(.40, 14.5, (-w / 2 + .3 + k * .62, 10.6 + .12 * (k % 2), 9.4), red if k % 2 else rd, seg=10)
    for s in (-1, 1):   # gathered side curtains
        for k in range(6):
            g.tube([(s * (w / 2 - .4 - k * .62), -1.0 + .1 * (k % 2), 16.4), (s * (w / 2 - .35 - k * .50), -1.05, 9.5), (s * (w / 2 - .1 - k * .22), -1.15, 6.4), (s * (w / 2 - .3 - k * .40), -1.05, 2.1)], [.36, .36, .26, .40], red if k % 2 else rd, seg=10)
        g.torus(.95, .16, (s * (w / 2 - .7), -1.15, 6.4), go, sc=(1, .6), seg=20)
    g.box((w + 1, 1.2, .5), (0, -1.0, 16.7), dk)
    for k in range(8):   # swags
        a, b = -w / 2 + k * w / 8, -w / 2 + (k + 1) * w / 8
        for q in range(4):
            g.tube([(a + (b - a) * t, -1.5 - .05 * q, 16.4 - .3 * q - (1.0 + .28 * q) * math.sin(math.pi * t)) for t in np.linspace(0, 1, 9)], .24, red if q % 2 else rd, seg=8)
        g.tube([(a + (b - a) * t, -1.72, 15.2 - 1.98 * math.sin(math.pi * t) + .1) for t in np.linspace(0, 1, 9)], .12, go, seg=7)
    for k in range(9):
        g.zloft([(0, .34, .20), (.35, .28, .16)], mat(BLACK, "metal"), at=(-w / 2 + 1.5 + k * (w - 3) / 8, -1.8, 2.05), e=2, seg=12)
        g.ball(.2, (-w / 2 + 1.5 + k * (w - 3) / 8, -1.62, 2.3), mat((1, .78, .45), glow=5), seg=10)
    return [put(g, "schoolstage", (x, y, z))]


def hush_sign(x, y, z, p, rng):
    """Round school sign: a mouth, crossed out, and "SAVE YOUR WORDS" below ("text")."""
    import sets
    g = Geo()
    g.cyl(1.9, .2, (0, 0, 0), mat((.86, .82, .70), "plastic"), r=UP, seg=44)
    g.torus(1.8, .20, (0, -.12, 0), mat((.62, .04, .04), "plastic"), r=UP, seg=44)
    lip = mat((.66, .12, .12), "plastic")
    g.tube([(-1.0, -.16, 0), (-.5, -.2, .30), (-.15, -.2, .36), (0, -.2, .27), (.15, -.2, .36), (.5, -.2, .30), (1.0, -.16, 0)], [.08, .20, .22, .18, .22, .20, .08], lip, seg=10)
    g.tube([(-1.0, -.16, 0), (-.5, -.2, -.32), (0, -.2, -.44), (.5, -.2, -.32), (1.0, -.16, 0)], [.08, .22, .27, .22, .08], lip, seg=10)
    g.tube([(-1.25, -.34, 1.25), (1.25, -.34, -1.25)], .17, mat((.62, .04, .04), "plastic"), seg=10)
    g.rbox((7.4, .2, 1.3), (0, 0, -2.8), mat((.12, .20, .16), "wood"), .08)
    return [put(g, "hushsign", (x, y, z)), sets._text("husht", p.get("text", "SAVE YOUR WORDS"), (x, y - .14, z - 3.05), .72, (.9, .87, .75, 1), emit=.25)]


def paint_word(x, y, z, p, rng):
    """Big wet red letters painted across a door ("text", "size"), drips running down; "at" = middle of the word on the surface."""
    s, t = p.get("size", 1.7), p.get("text", "THIEF")
    root, r, g, m = _root(x, y, z), random.Random(4), Geo(), mat((.60, .012, .015), "plastic")
    c = bpy.data.curves.new("paintword", "FONT")
    c.body, c.size, c.align_x, c.align_y, c.extrude, c.offset, c.bevel_depth = t, s, "CENTER", "CENTER", .02, .035, .02
    c.materials.append(m)
    o = bpy.data.objects.new("paintword", c)
    bpy.context.collection.objects.link(o)
    o.parent, o.rotation_euler = root, (math.pi / 2, .04, 0)
    w = len(t) * .56 * s
    for k in range(13):
        a, l_ = -w / 2 + (k + .5) * w / 13 + r.uniform(-.1, .1), r.uniform(.5, 2.4)
        b = r.uniform(-.34, .1) * s
        g.tube([(a, -.02, b), (a, -.02, b - l_ * .7), (a + .01, -.03, b - l_)], [.055, .05, .075], m, seg=7)
        g.ball(.085, (a + .01, -.03, b - l_), m, scale=(1, .5, 1.3), seg=8)
    for k in range(20):
        g.ball(r.uniform(.03, .10), (r.uniform(-w * .62, w * .62), -.01, r.uniform(-1.1, 1.1) * s * .8), m, scale=(1, .25, 1), seg=7)
    _hang(put(g, "paintdrips", (0, 0, 0)), root)
    return [root]


def mailbox(x, y, z, p, rng):
    """American mailbox on a post, 4.4 high, front to -y, red flag; "color"."""
    g, c = Geo(), tuple(p.get("color", (.10, .24, .52)))
    g.rbox((.34, .34, 3.2), (0, 0, 1.6), mat((.30, .17, .08), "wood"), .05)
    g.rbox((1.3, 2.0, 1.3), (0, 0, 3.75), mat(c, "metal"), .42, seg=4)
    g.rbox((1.0, .1, 1.0), (0, -1.0, 3.72), mat(_mul(c, .6), "metal"), .2)
    g.ball(.09, (0, -1.09, 4.0), mat(GOLD, "metal"), seg=8)
    g.box((.08, .16, .9), (.70, .1, 4.0), mat((.7, .05, .04), "plastic"))
    g.box((.08, .5, .3), (.70, -.08, 4.35), mat((.7, .05, .04), "plastic"))
    return [put(g, "mailbox", (x, y, z))]


def cat(x, y, z, p, rng):
    """Sitting cat, 1.7 high, front to -y, "color"; ears, whiskers, curled tail, big eyes."""
    c = tuple(p.get("color", (.10, .09, .10)))
    g, m, w, pk = Geo(), mat(c, "cloth"), mat((.82, .80, .74), "cloth"), mat((.75, .35, .35), "skin")
    g.zloft([(0, .52, .58, 0, .10), (.35, .56, .60, 0, .10), (.8, .42, .44, 0, .02), (1.15, .27, .28, 0, -.08)], m, e=2.1, seg=22)
    g.ball(.24, (0, -.36, .72), w, scale=(.9, .55, 1.5), seg=14)
    for q in (-1, 1):
        g.tube([(q * .20, -.32, .75), (q * .19, -.48, .12)], [.13, .11], m, seg=10)
        g.ball(.13, (q * .19, -.56, .08), w, scale=(1, 1.4, .7), seg=10)
        g.poly([(-.15, 0), (.15, 0), (.02 * q, .34)], .09, m, at=(q * .25, -.12, 1.78), r=(0, q * .25, 0))
        g.poly([(-.08, .02), (.08, .02), (.01 * q, .22)], .03, pk, at=(q * .25, -.18, 1.79), r=(0, q * .25, 0))
        g.ball(.105, (q * .17, -.50, 1.56), mat((.55, .85, .20), glow=.8), scale=(1, .5, 1.1), seg=12)
        g.ball(.05, (q * .17, -.555, 1.56), mat((.01, .01, .01)), scale=(.6, .5, 1.6), seg=8)
        for k in range(3):
            g.tube([(q * .12, -.52, 1.36 + .03 * k), (q * .55, -.50, 1.28 + .09 * k)], .009, w, seg=4)
    g.ball(.44, (0, -.12, 1.52), m, scale=(1.05, .92, .88), seg=20)
    g.ball(.16, (0, -.47, 1.38), w, scale=(1.1, .6, .75), seg=12)
    g.ball(.045, (0, -.565, 1.44), pk, scale=(1.2, .7, .8), seg=8)
    g.tube([(.1, .60, .15), (.62, .55, .13), (.82, .05, .13), (.62, -.38, .13), (.30, -.62, .12)], [.13, .13, .12, .10, .07], m, seg=10)
    return [put(g, "cat", (x, y, z), 0, p.get("scale", 1.0))]


def _book(g, op=False):
    red, go, pg = mat((.48, .035, .04), "leather"), mat((.86, .56, .12), "metal"), mat((.80, .74, .58), "cloth")
    star = [((.34 if k % 2 == 0 else .15) * math.sin(k * math.pi / 5), (.34 if k % 2 == 0 else .15) * math.cos(k * math.pi / 5)) for k in range(10)][::-1]
    if not op:
        g.rbox((1.35, .50, 1.75), (0, 0, 0), pg, .03)
        for q in (-1, 1):
            g.rbox((1.5, .10, 1.95), (0, q * .29, 0), red, .04)
        g.rbox((.14, .66, 1.95), (-.72, 0, 0), red, .06)
        g.poly(star, .05, go, at=(.03, -.35, .1))
        for a, b in ((-.6, -.83), (.62, -.83), (-.6, .83), (.62, .83)):
            g.rbox((.24, .14, .24), (a, -.29, b), go, .03)
        return
    for q in (-1, 1):   # open on a lap: covers and page blocks
        g.rbox((1.45, .10, 1.95), (q * .74, .20, 0), red, .04, r=(0, 0, q * .22))
        g.rbox((1.32, .22, 1.75), (q * .68, .06, 0), pg, .05, r=(0, 0, q * .22))
        for k in range(6):
            g.box((.95, .02, .05), (q * .70, -.075 + .155 * (abs(q * .70) - .68), .6 - k * .22), mat((.16, .12, .10), "plastic"), r=(0, 0, q * .22))
    g.poly(star, .05, go, at=(.75, .28, .1), r=(0, 0, .22))


def storybook(x, y, z, p, rng):
    """Grandpa's thick red storybook with the gold star, lying ("open" = open with the pages up)."""
    g, q = Geo(), Geo()
    _book(q, p.get("open", False))
    _merge(g, q, (0, 0, .35), 1.0, (-math.pi / 2, 0, 0))
    return [put(g, "storybook", (x, y, z), 0, p.get("scale", 1.0))]


def word_jar(x, y, z, p, rng):
    """One word jar, 1 high ("scale"), "fill" 0..1 or null = dark."""
    g = Geo()
    small_jar(g, (0, 0, 0), 1.0, p.get("fill", 1.0), n=26)
    return [put(g, "wordjar", (x, y, z), 0, p.get("scale", 1.0))]


def _h_wordjar(g):
    small_jar(g, (0, -.30, -.30), 1.0, .9, n=22)


P.HELD.update({"word_jar": _h_wordjar, "storybook": W2._up(lambda g: _book(g)), "storybook_open": W2._up(lambda g: _book(g, True))})
PIECES.update({"glow_word": glow_word, "word_swarm": word_swarm, "jar_house": jar_house, "jar_light": jar_light, "terraces": terraces, "jar_hill": jar_hill, "jar_room": jar_room, "school_stage": school_stage,
               "hush_sign": hush_sign, "paint_word": paint_word, "mailbox": mailbox, "cat": cat, "storybook": storybook, "word_jar": word_jar})
