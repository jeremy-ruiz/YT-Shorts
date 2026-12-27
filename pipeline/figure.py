"""Detailed Brickhollow figures: jointed limbs, hands, layered clothes, sculpted hair, drawn faces.

figure(name, spec) builds one person. Townspeople come out of the same builder (random_person), so a passer-by has
exactly the same quality as Milo. Front faces -Y, feet at z = 0, about 5.4 units tall.
"""
import math
import random

import bpy
import numpy as np

import faces
from geo import Geo, mat, resample, rot, rounded_box

HEAD = np.array([1.36, 1.26, 1.30])   # head size, centre at z = HZ above the head joint
HR, HZ = 0.42, 0.68
HIP, KNEE = 2.0, 0.98                 # hip height, thigh length
SHOULDER, ELBOW = (1.2, 3.62), 0.84   # shoulder x / z, upper arm length
TORSO = [(1.94, 0.80, 0.44), (2.02, 0.88, 0.49), (2.45, 0.87, 0.49), (3.0, 0.91, 0.50), (3.5, 0.95, 0.51),
         (3.74, 0.92, 0.48), (3.9, 0.76, 0.42), (3.98, 0.5, 0.34)]
WHITE, BLACK, GOLD, STEEL = (0.85, 0.85, 0.83), (0.02, 0.02, 0.025), (0.85, 0.55, 0.12), (0.62, 0.64, 0.68)


def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.parent = parent
    return o


def dark(c, k=0.6):
    return tuple(x * k for x in c[:3])


def light(c, k=0.35):
    return tuple(x + (1 - x) * k for x in c[:3])


# ---------------------------------------------------------------- head surface
def _sdf(p):
    q = np.abs(p) - (HEAD / 2 - HR)
    return np.linalg.norm(np.maximum(q, 0)) + min(q.max(), 0) - HR


def surf(d, off=0.0):
    """Point on the head (+ offset) in direction d from the head centre, and its outward normal (head-joint space)."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    lo, hi = 0.0, 2.0
    for _ in range(18):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if _sdf(d * m) < 0 else (lo, m)
    p = d * lo
    e = 1e-3
    n = np.array([_sdf(p + e * k) - _sdf(p - e * k) for k in np.eye(3)])
    n /= np.linalg.norm(n)
    return p + n * off + (0, 0, HZ), n


def direc(az, el):
    """az: 0 right, 90 back, -90 front, 180 left (degrees); el: 90 top."""
    a, e = math.radians(az), math.radians(el)
    return np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])


def lock(g, m, a, b, w=0.2, th=0.09, off=0.06, drop=0.0, flick=0.0, tip=0.12, side=0.0, n=9, puff=0.0):
    """One strand of hair on the head from direction a to b (az, el), then hanging down by `drop`."""
    d0, d1 = direc(*a), direc(*b)
    pts, nrm = [], []
    for i in range(n):
        t = i / (n - 1)
        d = d0 * (1 - t) + d1 * t
        p, nn = surf(d, off + puff * math.sin(math.pi * t))
        pts.append(p)
        nrm.append(nn)
    if drop:
        base, out = pts[-1], nrm[-1] * (1, 1, 0)
        out = out / (np.linalg.norm(out) + 1e-6)
        k = max(4, int(drop / 0.16))
        for i in range(1, k + 1):
            t = i / k
            pts.append(base + np.array([0, 0, -drop * t]) + out * (0.05 * math.sin(t * 3) + flick * t * t)
                       + np.array([side * t * t, 0, 0]))
            nrm.append(out)
    elif flick or side:
        for i in range(n):
            t = (i / (n - 1)) ** 3
            pts[i] = pts[i] + nrm[i] * flick * t + np.array([side * t, 0, 0])
    rings, k = [], len(pts)
    for i in range(k):
        t = i / (k - 1)
        tan = pts[min(i + 1, k - 1)] - pts[max(i - 1, 0)]
        tan = tan / (np.linalg.norm(tan) + 1e-9)
        a1 = np.cross(tan, nrm[i])
        a1 = a1 / (np.linalg.norm(a1) + 1e-9)
        s = min(1, 0.55 + t * 2.2) * (1 if t < 0.6 else 1 - (1 - tip) * ((t - 0.6) / 0.4) ** 1.6)
        rings.append((pts[i], a1, np.cross(a1, tan), w * s, th * (0.45 + 0.55 * s)))
    g.rings(rings, m, e=2.0, seg=10)


def spike(g, m, az, el, ln, w, lean=(0, 0, 0), tipmat=None):
    p, nn = surf(direc(az, el), 0.0)
    ax = nn + np.array(lean)
    ax /= np.linalg.norm(ax)
    a1 = np.cross(ax, (0, 1, 0.01))
    a1 /= np.linalg.norm(a1)
    a2 = np.cross(ax, a1)
    prof = [(-0.1, 1.05), (0.2, 0.92), (0.45, 0.70), (0.7, 0.42), (0.88, 0.19), (1.0, 0.03)]
    R = [(p + ax * ln * t + np.array([0, -0.12 * t * t * ln, 0]), a1, a2, w * s, w * s * 0.85) for t, s in prof]
    g.rings(R if tipmat is None else R[:3], m, seg=10)
    if tipmat is not None:
        g.rings(R[2:], tipmat, seg=10)


def cap(g, m, line, off=0.06, seg=48, rows=9):
    """Scalp: the hair-covered part of the head. line(az) = elevation of the hairline."""
    out, inn, quads = [], [], []
    for i in range(rows):
        for j in range(seg):
            az = j * 360 / seg
            az = az - 360 if az > 180 else az
            el = line(az) + (89.5 - line(az)) * (i / (rows - 1)) ** 0.8
            p, n = surf(direc(az, el), 0)
            out.append(p + n * off)
            inn.append(p - n * 0.01)
    for i in range(rows - 1):
        for j in range(seg):
            quads.append((i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j))
    g.solid(np.array(out), np.array(inn), quads, m)


def hairline(front=48, side=8, back=-34):
    """Elevation of the hairline: high over the forehead, down in front of the ears, low at the neck."""
    def f(az):
        d = abs(((az + 90 + 180) % 360) - 180)   # 0 = front, 180 = back
        return float(np.interp(d, [0, 38, 52, 74, 96, 125, 180], [front, front - 4, front - 14, side, side - 14, back + 8, back]))
    return f


def hair(g, style, col, rng, tips=None):
    m = mat(col, "hair")
    r = rng.uniform
    if style == "bald":
        return
    if style == "grandpa":  # bald on top, thick white sides and back
        for k in range(17):
            az = -28 + k * 236 / 16
            lock(g, m, (az, 34 + r(-4, 4)), (az + r(-6, 6), -22 + 6 * math.cos(k)), w=0.17, th=0.13, off=0.07, puff=0.05, flick=0.1)
        return
    if style in ("curly", "afro"):
        big = style == "afro"
        cap(g, m, hairline(46, 4, -28), 0.08)
        for k in range(110 if big else 84):   # golden-angle spread of curls
            el = 88 - 122 * (k / (110 if big else 84)) ** 0.8
            az = (k * 137.5) % 360 - 180
            if el < hairline(48, 8, -26)(az):
                continue
            p, n = surf(direc(az, el), 0.2 if big else 0.09)
            q = r(0.17, 0.24) * (1.15 if big else 0.9)
            g.ball(q, p, m, seg=8, scale=(1, 1, 0.92))
        return
    if style == "buzz":
        cap(g, m, hairline(52, 12, -24), 0.03)
        return
    if style == "spiky":
        cap(g, m, hairline(50, 12, -26), 0.07)
        tm = mat(tips, "hair") if tips else None
        for el, cnt, ln in ((84, 4, 0.66), (66, 10, 0.68), (46, 15, 0.52), (26, 15, 0.38), (6, 13, 0.26)):
            for k in range(cnt):
                az = k * 360 / cnt + el
                az = (az + 180) % 360 - 180
                if el - 8 < hairline(38, 12, -26)(az):
                    continue
                spike(g, m, az + r(-5, 5), el, ln * r(0.8, 1.2), 0.19, (r(-.2, .2), -0.3, 0.3), tm if el > 40 else None)
        return
    cap(g, m, hairline(46, 8, -34), 0.05)
    if style == "swoop":  # messy side part, long fringe swept over the forehead
        for k in range(17):
            az = -22 + k * 224 / 16
            lock(g, m, (60, 80), (az + r(-5, 5), -20 + r(-7, 5) + 14 * (k in (0, 1, 15, 16))), w=0.23, th=0.11, off=0.09, flick=0.13, puff=0.05)
        for k in range(9):
            az = -30 + k * 230 / 8
            lock(g, m, (40, 87), (az, 22 + r(-6, 6)), w=0.24, th=0.12, off=0.18, flick=0.12, puff=0.06)
        for k, (az, el) in enumerate(((-52, 20), (-66, 27), (-80, 31), (-95, 33), (-110, 32), (-124, 26), (-138, 17))):
            lock(g, m, (28, 62 + k), (az, el), w=0.2, th=0.12, off=0.13, puff=0.12, flick=0.05, side=-0.05)
        for az, el in ((70, 74), (130, 76), (100, 62)):
            spike(g, m, az, el, 0.3, 0.12, (0.2, 0.5, 0.1))
    elif style == "crop":
        for k in range(19):
            az = -36 + k * 252 / 18
            lock(g, m, (90, 84), (az, 6 + r(-4, 4) - 24 * max(0, math.sin(math.radians(az)))), w=0.2, th=0.08, off=0.07)
        for k in range(8):
            lock(g, m, (90, 80), (-46 - k * 12.5, 42 + r(-3, 3)), w=0.16, th=0.12, off=0.11, puff=0.1, flick=0.08)
    elif style == "sidepart":
        for k in range(17):
            az = -26 + k * 232 / 16
            lock(g, m, (30, 78), (az, 0 - 22 * max(0, math.sin(math.radians(az)))), w=0.21, th=0.08, off=0.07)
        for k in range(7):
            lock(g, m, (15, 58 + 3 * k), (-60 - k * 17, 44 - k * 2.5), w=0.2, th=0.13, off=0.13, puff=0.13)
    elif style in ("long", "bob", "ponytail", "bun", "braids"):
        if style in ("long", "bob"):
            drop = 1.15 if style == "long" else 0.2
            for k in range(23):
                az = -38 + k * 256 / 22
                front = min(k, 22 - k) < 3
                a0 = (-90 if front else 90, 82)
                lock(g, m, a0, (az, -8), w=0.21, th=0.11, off=0.1, drop=drop * (0.8 if front else 1) * r(0.92, 1.05) + 0.3,
                     flick=-0.12 if style == "bob" else 0.12, puff=0.04)
        else:
            for k in range(20):
                az = -40 + k * 260 / 19
                lock(g, m, (az, 34 if abs(az - 90) > 115 else 12), (90, 22), w=0.17, th=0.07, off=0.08, puff=0.05, tip=0.8)
        for k in range(8):  # fringe
            az = -48 - k * 12
            lock(g, m, (-90 + (k - 3.5) * 3, 80), (az, 33 - 9 * abs(k - 3.5) / 3.5), w=0.16, th=0.1, off=0.09, puff=0.07, flick=0.03)
        back, _ = surf(direc(90, 24), 0.1)
        band = mat(tips or (0.9, 0.12, 0.35), "cloth")
        if style == "ponytail":
            g.torus(0.17, 0.075, back + (0, 0.08, 0.02), band, r=(1.1, 0, 0), seg=14)
            for k in range(7):
                a = k * 0.9
                sx, sy = 0.13 * math.cos(a), 0.1 * math.sin(a)
                P = [back + np.array([sx * q, 0.1 + y + sy * q, z]) for y, z, q in
                     ((0, 0, .5), (.25, .08, 1), (.42, -.12, 1.5), (.48, -.45, 1.7), (.45, -.8, 1.4), (.5, -1.1, .7), (.58, -1.3, .1))]
                g.tube(P, [0.1, 0.15, 0.17, 0.17, 0.14, 0.09, 0.02], m, seg=9)
        elif style == "bun":
            top, _ = surf(direc(90, 62), 0.16)
            g.ball(0.36, top, m, scale=(1, 1, 0.85), seg=16)
            for k in range(6):
                g.torus(0.27, 0.09, top, m, r=(k * 0.52, 0.3 * k, 0), seg=16)
            g.torus(0.27, 0.06, top - (0, 0.08, 0.2), band, r=(-0.4, 0, 0), seg=16)
        else:
            for sx in (-1, 1):
                p, _ = surf(direc(90 - sx * 62, -12), 0.1)
                for k in range(8):
                    w = 0.17 * (1 - 0.05 * k)
                    for s in (-1, 1):
                        g.ball(w, p + (sx * 0.05 + s * 0.07, -0.05 * k, -0.17 * k), m, scale=(0.9, 0.9, 1.25), r=(0, s * 0.6, 0), seg=9)
                g.torus(0.1, 0.05, p + (sx * 0.05, -0.4, -1.4), band, seg=12)
                g.ball(0.12, p + (sx * 0.05, -0.42, -1.52), m, scale=(1, 1, 1.4), seg=9)


# ---------------------------------------------------------------- limbs and clothes
def limb(z0, z1, a, b, depth=1.0, bulge=0.0):
    """Profile of a rounded limb segment from z0 down to z1 (radii a -> b)."""
    out = []
    for t, s in ((0, 0.45), (0.03, 0.75), (0.08, 0.93), (0.15, 1), (0.4, 1), (0.7, 1), (0.88, 1), (0.95, 0.93), (0.985, 0.75), (1, 0.45)):
        q = (a + (b - a) * t + bulge * math.sin(math.pi * t)) * s
        out.append((z0 + (z1 - z0) * t, q, q * depth))
    return out


def folds(g, m, z, rx, ry, k=2, gap=0.09):
    """Soft cloth creases around a joint."""
    for i in range(k):
        g.zloft([(z - i * gap - 0.035, rx, ry), (z - i * gap, rx + 0.022, ry + 0.022), (z - i * gap + 0.035, rx, ry)], m, e=3.6, cap=False)


def cloth(c, spec):
    return mat(c, spec.get("fabric", "cloth"), spec.get("color2"))


def hand(g, m, sx):
    """Mitten-sized hand with four fingers and a thumb; palm faces the body, slightly curled."""
    g.rbox((0.30, 0.52, 0.42), (0, 0, -0.20), m, 0.12)
    for k, (y, ln) in enumerate(((-0.185, 0.27), (-0.062, 0.31), (0.062, 0.30), (0.185, 0.24))):
        P = [(0, y, -0.34), (-sx * 0.01, y, -0.40 - ln * 0.4), (-sx * 0.06, y, -0.40 - ln * 0.8), (-sx * 0.12, y, -0.40 - ln)]
        g.tube(P, [0.08, 0.078, 0.07, 0.045], m, seg=9)
    g.tube([(-sx * 0.02, -0.2, -0.12), (-sx * 0.07, -0.33, -0.26), (-sx * 0.1, -0.37, -0.4), (-sx * 0.1, -0.36, -0.5)],
           [0.1, 0.09, 0.08, 0.045], m, seg=9)


def shoe(g, spec):
    kind, c = spec.get("shoes", "sneaker"), spec.get("shoe_color", (0.8, 0.8, 0.78))
    acc = spec.get("shoe_accent", (0.75, 0.05, 0.06))
    sole, up = mat(WHITE if kind == "sneaker" else dark(c, 0.35)), mat(c, "leather")
    z = -(HIP - KNEE)
    if kind == "barefoot":   # bare feet: skin, an arch, five toes (ep20: Rook has never worn shoes since third grade)
        sk = mat(spec["skin"], "skin")
        X, Z = np.array([1., 0, 0]), np.array([0, 0, 1.])
        foot = [(-0.62, .08), (-0.56, .2), (-0.42, .28), (-0.2, .3), (0.1, .27), (0.3, .22), (0.38, .12)]
        g.rings([((0, y, z + 0.04 + h * 0.5), X, Z, w, h * 0.5 + 0.03) for (y, w), h in
                 zip(foot, (.06, .1, .14, .2, .26, .3, .24))], sk, e=2.6, seg=18)
        g.zloft([(z + 0.25, .22, .24, 0, .05), (z + 0.5, .2, .22, 0, .04)], sk)
        for k in range(5):
            g.ball(.065 - .008 * k, (-0.22 + k * .11, -0.66 + .02 * abs(k - 1), z + 0.07), sk, scale=(1, 1.2, .9), seg=8)
        return
    foot = [(-0.745, .02), (-0.72, .13), (-0.68, .25), (-0.5, .34), (-0.2, .35), (0.1, .32), (0.32, .29), (0.42, .16)]
    X, Z = np.array([1., 0, 0]), np.array([0, 0, 1.])
    g.rings([((0, y, z + 0.07), X, Z, w + 0.03, 0.07 if w > .1 else .03) for y, w in foot], sole, e=4, seg=20)
    g.rings([((0, y, z + 0.13 + h * 0.5), X, Z, w, h * 0.5 + 0.03) for (y, w), h in
             zip(foot, (.06, .12, .2, .26, .33, .42, .42, .3))], up, e=3, seg=20)
    if kind == "boot":
        tall = spec.get('bottom') in ('skirt', 'shorts')
        g.zloft([(z + 0.2, .28, .29), (z + 0.45, .29, .30), (z + 0.62, .31 if tall else .27, .32 if tall else .28)], up)
        if tall:
            g.torus(0.315, 0.04, (0, 0, z + 0.62), mat(dark(c), "leather"), sc=(1, 1.03))
    else:
        g.zloft([(z + 0.3, .29, .30, 0, .06), (z + 0.46, .27, .28, 0, .04)], up)
        for sx in (-1, 1):  # side stripe
            g.rbox((0.03, 0.3, 0.09), (sx * 0.335, -0.02, z + 0.28), mat(acc), 0.012, r=(0.5, 0, 0))
        g.rings([((0, y, z + 0.18), X, Z, w + 0.015, 0.09) for y, w in foot[:4]], sole, e=3, seg=18)  # toe cap
    if "double_knot" in spec.get("acc", ()):   # two fat red loops on every shoe
        red = mat((.80, .015, .035), glow=.35)
        for s in (-1, 1):
            g.torus(.15, .045, (s * .17, -.50, z + .50), red, r=(1.0, 0, s * .3), seg=16, sc=(1.15, .8))
            g.torus(.11, .04, (s * .13, -.56, z + .42), red, r=(1.0, 0, s * .5), seg=14, sc=(1.1, .8))
            g.tube([(0, -.50, z + .47), (s * .14, -.62, z + .38), (s * .20, -.66, z + .24)], .034, red, seg=6)
        g.ball(.09, (0, -.52, z + .48), red, seg=10)
    for k in range(4 if kind == "sneaker" else 3):  # laces
        y, zz = -0.42 + k * 0.1, z + 0.44 + k * 0.045
        g.tube([(-0.13, y, zz - 0.02), (0, y - 0.01, zz + 0.02), (0.13, y, zz - 0.02)], 0.022, mat(WHITE if kind == "sneaker" else dark(c, .5)), seg=6)


def build_leg(spec, sx):
    """(thigh, shin) meshes; the knee is the origin of the shin."""
    kind, c = spec.get("bottom", "jeans"), spec["pants"]
    cl = mat(c, "denim" if kind == "jeans" else "cloth")
    sk = mat(spec["skin"], "skin")
    up, lo = Geo(), Geo()
    short = kind in ("shorts", "skirt")
    if short:
        up.zloft(limb(0.12, -KNEE - 0.16, 0.36, 0.31), sk)
        if kind == "shorts":
            up.shell([(-0.72, .45, .46), (-0.3, .43, .45), (0.05, .42, .44)], cl, 0.02, e=3.6)
            up.torus(0.46, 0.025, (0, 0, -0.71), mat(dark(c), "cloth"), seg=24)
        lo.zloft(limb(0.16, -0.72, 0.31, 0.27), sk)
        sock = mat(spec.get("socks", WHITE), "knit")
        lo.zloft([(-0.75, .28, .28), (-0.42, .3, .3)], sock)
        lo.torus(0.3, 0.035, (0, 0, -0.42), sock)
    else:
        up.zloft(limb(0.16, -KNEE - 0.2, 0.425, 0.375, 1.02), cl)
        lo.zloft(limb(0.2, -0.80, 0.37, 0.40, 1.0), cl)
        folds(up, cl, -0.86, 0.38, 0.39)
        folds(lo, cl, -0.5, 0.385, 0.385, 2)
        if kind == "jeans":
            hem = mat(light(c, 0.25), "denim")
            lo.shell([(-0.84, .40, .40), (-0.68, .395, .395)], hem, 0.04)
            up.tube([(sx * 0.43, 0, -0.1), (sx * 0.42, 0, -0.5), (sx * 0.39, 0, -0.95)], 0.012, mat((0.75, 0.42, 0.12)), seg=5)
        else:
            lo.shell([(-0.82, .40, .40), (-0.77, .40, .40)], mat(dark(c, 0.8), "cloth"), 0.025)
    shoe(lo, spec)
    return up, lo


def build_arm(spec, sx):
    """(upper arm, forearm + hand); the elbow is the origin of the forearm."""
    top, c = spec.get("top", "tee"), spec["shirt"]
    sleeve_c = spec.get("sleeve", spec.get("jacket", c))
    kind = {"hoodie": "cloth", "sweater": "knit", "jacket": "leather"}.get(top, spec.get("fabric", "cloth"))
    cl, sk = mat(sleeve_c, kind, spec.get("color2")), mat(spec["skin"], "skin")
    up, lo = Geo(), Geo()
    if top in ("tee", "vest", "dress"):
        up.zloft(limb(0.2, -ELBOW - 0.14, 0.27, 0.235), sk)
        up.shell([(-0.5, .335, .345), (-0.2, .33, .34), (0.08, .31, .32), (0.2, .2, .22)], cl, 0.015, e=3.4)
        up.ball(0.315, (0, 0, 0.0), cl, scale=(1, 1.03, 0.92), seg=18)
        up.torus(0.342, 0.02, (0, 0, -0.49), mat(dark(sleeve_c, .75), "cloth"), seg=22)
        lo.zloft(limb(0.14, -0.72, 0.235, 0.2), sk)
    else:
        up.zloft([(0.30, .09, .10, -sx * .07), (0.285, .17, .19, -sx * .06), (0.23, .245, .27, -sx * .035), (0.13, .295, .32), (-0.05, .315, .33),
                  (-0.45, .30, .315), (-0.85, .29, .30), (-0.95, .25, .26), (-1.0, .13, .14)], cl, e=3.2)
        folds(up, cl, -0.66, 0.29, 0.303, 2, 0.1)
        lo.zloft(limb(0.16, -0.66, 0.285, 0.27), cl, e=3.4)
        folds(lo, cl, -0.42, 0.28, 0.28, 2, 0.1)
        if top in ("hoodie", "sweater", "varsity"):
            lo.shell([(-0.72, .235, .245), (-0.56, .27, .28)], mat(dark(sleeve_c, .72), "knit"), 0.03)
        elif top in ("blazer", "coat", "cardigan", "jacket", "shirt"):
            lo.shell([(-0.68, .275, .28), (-0.52, .28, .285)], mat(dark(sleeve_c, .8), kind), 0.03)
            if top == "blazer":
                lo.shell([(-0.74, .235, .24), (-0.66, .24, .245)], mat(WHITE, "cloth"), 0.02)
            for k in range(2):
                lo.ball(0.035, (sx * 0.3, 0.1, -0.56 - k * 0.09), mat(GOLD, "metal") if top == "blazer" else mat(dark(sleeve_c, .4)), seg=8)
    h = Geo()
    hand(h, sk, sx)
    lo.zloft([(-0.78, .15, .19), (-0.6, .18, .2)], sk)
    for v, n in zip(h.v, h.n):  # the hand hangs from the wrist
        v += (0, 0, -0.70)
    merge(lo, h)
    acc = spec.get("acc", ())
    if "floaties" in acc:   # orange swimming wings on both upper arms (ep30)
        fl = mat((.98, .38, .03), "leather")
        for q in (-.42, -.68):
            up.torus(.40, .17, (0, 0, q), fl, seg=26)
        up.rbox((.05, .3, .3), (sx * .58, 0, -.55), mat(WHITE), .02)
    if "watch" in acc and sx < 0:
        lo.torus(0.24, 0.045, (0, 0, -0.70), mat(BLACK, "leather"))
        lo.cyl(0.12, 0.05, (-0.26, 0, -0.70), mat(STEEL, "metal"), r=(0, math.pi / 2, 0))
    if "thread_arm" in acc and sx < 0:   # sleeve pushed up, dozens of red threads around the bare forearm (ep23)
        import worlds as W
        lo = Geo()
        lo.zloft(limb(.05, -0.78, 0.22, 0.185), sk)
        lo.zloft([(.16, .285, .27), (0, .31, .31), (-.10, .33, .33), (-.18, .30, .30)], cl, e=3.4)
        for k in range(3):
            lo.torus(.315 - .01 * k, .05, (0, 0, -.02 - k * .07), cl, seg=22)
        merge(lo, h)
        for k in range(11):
            lo.torus(.235 - k * .002, .028, (0, 0, -.24 - k * .052), W._thread_mat(), r=(.16 * math.sin(k * 2.1), .16 * math.cos(k * 1.7), 0), seg=20)
        for k, (a, zz) in enumerate(((-90, -.34), (-20, -.52), (180, -.44), (-120, -.66), (-55, -.72))):
            n = W.knot_geo(Geo(), (0, 0, 0), .62)
            R = rot(0, 0, math.radians(a + 90))
            for v, q in zip(n.v, n.n):
                v[:] = v @ R.T + np.array((0, 0, zz))
                q[:] = q @ R.T
            merge(lo, n)
    for name, side, L in (("cut_thread", -1, 1.6), ("torn_thread", 1, .75)):   # a thread that leads to nobody any more
        if name in acc and sx == side:
            import worlds as W
            merge(lo, W.knot_geo(Geo(), (0, 0, -.76), .82))
            lo.tube([(0, -.34, -.76), (.12 * sx, -.62, -1.2), (.02, -.6, -.9 - L * .7), (.16 * sx, -.66, -.9 - L)], .045, W._thread_mat(), seg=6)
            for k in range(4):
                lo.tube([(.16 * sx, -.66, -.9 - L), (.16 * sx + .1 * math.cos(k * 1.6), -.66 + .1 * math.sin(k * 1.6), -1.12 - L)], .014, W._thread_mat(), seg=4)
    if "wristbands" in acc:
        lo.zloft([(-0.76, .24, .26), (-0.6, .25, .27)], mat((0.8, 0.05, 0.06), "knit"))
    return up, lo


def merge(a, b):
    ix = [a._mat(m) for m in b.mats]
    a.v += b.v
    a.n += b.n
    a.f.extend(tuple(i + a.count for i in f) for f in b.f)
    a.m.extend(ix[k] for k in b.m)
    a.count += b.count


def tz(z):
    """Torso half width / depth at height z."""
    P = np.array(TORSO)
    return float(np.interp(z, P[:, 0], P[:, 1])), float(np.interp(z, P[:, 0], P[:, 2]))


def chest(x, z, off=0.02):
    """Point on the front of the torso."""
    w, d = tz(z)
    q = max(0.0, 1 - abs(x / w) ** 4.4) ** (1 / 4.4)
    return (x, -d * q - off, z)


def band(g, m, pts, w=0.1, th=0.03, ref=(1, 0, 0)):
    g.tube(pts, 1.0, m, flat=(w, th), ref=ref, seg=10)


def build_torso(spec):
    g = Geo()
    c, top = spec["shirt"], spec.get("top", "tee")
    fabric = {"hoodie": "cloth", "sweater": "knit"}.get(top, spec.get("fabric", "cloth"))
    cl, acc = mat(c, fabric, spec.get("color2")), spec.get("acc", ())
    sk = mat(spec["skin"], "skin")
    pants = mat(spec["pants"], "denim" if spec.get("bottom", "jeans") == "jeans" else "cloth")
    e = 4.4
    g.zloft(TORSO, cl, e=e, seg=40)
    g.cyl(0.29, 0.5, (0, 0.02, 4.02), sk, edge=0.02)
    # hips: waistband, belt, pockets
    g.zloft([(1.68, .5, .36), (1.74, .76, .42), (1.86, .87, .48), (2.06, .89, .50)], pants, e=e, seg=40)
    if spec.get("bottom") == "skirt":
        prof = [(1.3, 1.08, .72), (1.6, 1.0, .64), (2.06, .89, .505)]
        g.shell(prof, pants, 0.03, e=3.4)
        for k in range(26):  # pleats
            a = 2 * math.pi * k / 26
            q = lambda rx, ry: (math.copysign(abs(math.cos(a)) ** (2 / 3.4), math.cos(a)) * rx, math.copysign(abs(math.sin(a)) ** (2 / 3.4), math.sin(a)) * ry)
            g.tube([(*q(1.12, .76), 1.31), (*q(1.03, .67), 1.62), (*q(.92, .54), 2.0)], 0.022, mat(dark(spec["pants"], .75), "cloth"), seg=5)
    elif top not in ("hoodie", "sweater", "coat"):
        g.shell([(1.93, .885, .497), (2.03, .89, .50)], mat(spec.get("belt", dark(spec["pants"], .45)), "leather"), 0.025, e=e)
        g.rbox((0.22, 0.05, 0.15), (0, -0.535, 1.98), mat(STEEL, "metal"), 0.02)
    # tops
    if top in ("tee", "vest", "jacket", "varsity"):
        g.torus(0.43, 0.045, (0, 0, 3.965), mat(dark(c, .75), "knit"), sc=(1.05, 0.82))
    if top in ("tee", "vest"):
        g.shell([(2.0, .885, .495), (2.05, .885, .495)], mat(dark(c, .8), "cloth"), 0.03, e=e)
        if spec.get("print") == "star":
            v = [(0.3 * math.sin(math.pi * k / 5) * (1 if k % 2 == 0 else .42), -0.03, 0.3 * math.cos(math.pi * k / 5) * (1 if k % 2 == 0 else .42)) for k in range(10)]
            v += [(x, 0.03, z) for x, _, z in v]
            g.add(v, [tuple(range(9, -1, -1))] + [(k, (k + 1) % 10, (k + 1) % 10 + 10, k + 10) for k in range(10)], mat(spec.get("print_color", (0.9, 0.7, 0.1))), at=(0, -0.515, 3.15), flat=True)
        elif spec.get("print") == "band":
            g.shell([(2.95, .905, .50), (3.3, .935, .507)], mat(spec.get("print_color", WHITE), "cloth"), 0.015, e=e)
    if top == "sweater":
        rib = mat(dark(c, .78), "knit")
        g.shell([(1.9, .86, .48), (2.1, .885, .495)], rib, 0.045, e=e)
        g.torus(0.42, 0.075, (0, 0, 3.98), rib, sc=(1.05, 0.85))
        for z in (2.75, 3.25):
            g.shell([(z, .89, .5), (z + .12, .9, .5)], mat(spec.get("color2") or light(c), "knit"), 0.018, e=e)
    if top == "hoodie":
        rib, hood = mat(dark(c, .72), "knit"), mat(dark(c, .88), "cloth")
        g.shell([(1.86, .85, .475), (2.08, .885, .495)], rib, 0.045, e=e)
        # hood lying on the back: a thick horseshoe collar that falls into a pouch
        P = [(-0.30, -0.50, 3.70), (-0.46, -0.30, 3.93), (-0.62, 0.10, 4.02), (-0.46, 0.50, 4.0), (0, 0.64, 3.96),
             (0.46, 0.50, 4.0), (0.62, 0.10, 4.02), (0.46, -0.30, 3.93), (0.30, -0.50, 3.70)]
        g.tube(P, [0.09, .13, .17, .21, .24, .21, .17, .13, .09], hood, seg=12)
        g.ball(0.56, (0, 0.56, 3.66), hood, scale=(1.05, 0.5, 0.75), seg=18)
        for sx in (-1, 1):  # drawstrings with metal tips
            P = [chest(sx * 0.2, z, 0.05) for z in (3.74, 3.55, 3.3, 3.08)]
            g.tube(P, 0.026, mat(WHITE), seg=7)
            g.cyl(0.035, 0.12, np.array(P[-1]) - (0, 0, 0.05), mat(STEEL, "metal"), seg=8)
            g.torus(0.045, 0.015, chest(sx * 0.2, 3.74, 0.05), mat(STEEL, "metal"), r=(1.57, 0, 0), seg=12)
        # kangaroo pocket: raised panel with slanted openings
        pk = mat(dark(c, .9), "cloth")
        v = [chest(x, z, o) for o in (0.05, 0.0) for x, z in ((-.56, 2.16), (.56, 2.16), (.56, 2.42), (.36, 2.72), (-.36, 2.72), (-.56, 2.42))]
        g.add(v, [(0, 1, 2, 3, 4, 5)] + [((k + 1) % 6, k, k + 6, (k + 1) % 6 + 6) for k in range(6)], pk, flat=True)
        for sx in (-1, 1):
            g.tube([chest(sx * .56, 2.42, .055), chest(sx * .36, 2.72, .055)], 0.022, mat(dark(c, .5), "cloth"), seg=6)
    if top in ("jacket", "varsity", "cardigan", "coat", "blazer"):  # an open garment over the shirt
        jc = spec.get("jacket", dark(c, .5))
        kind = {"jacket": "leather", "cardigan": "knit", "varsity": "cloth"}.get(top, "cloth")
        jm, trim = mat(jc, kind), mat(spec.get("trim", dark(jc, .65)), kind if top != "varsity" else "knit")
        low = {"coat": 0.75, "blazer": 1.72, "cardigan": 1.72}.get(top, 1.9)
        gap = {"blazer": 20, "coat": 15}.get(top, 26)
        prof = [(low, .98, .62), (1.5, .97, .58), (2.0, .92, .52)] if low < 1.5 else [(low, 1.03, .66), (2.0, .925, .53)]
        prof += [p for p in TORSO if 2.4 < p[0] < 3.95] + [(3.96, .56, .38)]
        g.shell(prof, jm, 0.075, keep=lambda d, z: abs(d + 90) > gap * (1 - 0.35 * max(0, (3.2 - z)) if top == "blazer" else 1), e=e, seg=120)
        if top in ("jacket", "varsity"):
            g.shell([(1.88, .87, .485), (2.06, .9, .505)], trim, 0.1, keep=lambda d, z: abs(d + 90) > gap, e=e)
        R = resample(sorted(prof, key=lambda p: p[0]), 30)
        for sx in (-1, 1):  # front edge: zip or button border
            edge = []
            for p in R[:-3]:
                a = math.radians(-90 + sx * gap * (1 - 0.35 * max(0, 3.2 - p[0]) if top == "blazer" else 1))
                edge.append((abs(math.cos(a)) ** (2 / e) * sx * (p[1] + .08), -abs(math.sin(a)) ** (2 / e) * (p[2] + .08), p[0]))
            g.tube(edge, 0.032, mat(STEEL, "metal") if top == "jacket" else trim, seg=7)
            if top in ("cardigan", "coat", "varsity", "blazer"):
                idx = [6, 11, 16, 21] if top != "blazer" else [9, 14]
                for k in idx if sx > 0 or top == "coat" else []:
                    p = np.array(edge[k])
                    g.cyl(0.055, 0.04, p + (sx * 0.1, -0.02, 0), mat(GOLD, "metal") if top in ("blazer", "varsity") else mat(dark(jc, .35)), r=(1.57, 0, 0), seg=12)
            # lapels / collar
            if top in ("blazer", "coat", "jacket"):
                a, b, cc, d = (sx * .24, -.50, 3.86), (sx * .66, -.55, 3.66), (sx * .56, -.62, 3.30), (sx * (.34 if top != "jacket" else .47), -.63, 3.02)
                V = [np.array(q) for q in (a, b, cc, d)]
                v = [q + (0, -.05, 0) for q in V] + [q + (0, .05, 0) for q in V]
                f = [(0, 1, 2, 3), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)]
                g.add(v, f if sx > 0 else [q[::-1] for q in f], trim, flat=True)
        g.torus(0.47, 0.085, (0, 0.02, 3.97), trim, arc=(-52, 232), sc=(1.05, .86))
        for sx in (-1, 1):
            w = 0.36
            p = chest(sx * .58, 2.35, .11)
            g.rbox((w, 0.03, 0.09), p, trim, 0.012, r=(0, -sx * .1, 0))
        if top == "varsity":
            g.rbox((0.34, 0.04, 0.36), chest(.56, 3.2, .1), mat(WHITE, "cloth"), 0.015)
            for z in (0.12, -0.0, -0.12):
                g.rbox((0.2, 0.03, 0.05), np.array(chest(.56, 3.2 + z, .125)), mat(jc), 0.01)
        if top == "coat":
            g.shell([(2.0, .92, .52), (2.16, .92, .52)], mat(dark(jc, .4), "leather"), 0.1, e=e)
            g.rbox((0.28, 0.06, 0.22), (0, -0.65, 2.08), mat(STEEL, "metal"), 0.03)
    if top in ("shirt", "blazer", "cardigan", "coat") or "bowtie" in acc:  # shirt collar + button strip
        co = mat(spec.get("collar", light(c, .3) if top == "shirt" else WHITE), "cloth")
        g.torus(0.38, 0.07, (0, 0, 3.98), co, sc=(1.05, .86))
        for sx in (-1, 1):
            V = [(sx * .03, -.46, 3.98), (sx * .36, -.40, 4.02), (sx * .34, -.545, 3.76), (sx * .16, -.56, 3.68)]
            f = [(0, 1, 2, 3), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)]
            V = [np.array(q) for q in V]
            g.add([q + (0, -.03, 0) for q in V] + [q + (0, .05, 0) for q in V], f if sx > 0 else [q[::-1] for q in f], co, flat=True)
        for z in (2.3, 2.62, 2.94, 3.26, 3.56):
            g.cyl(0.035, 0.025, chest(0, z, .02), mat(light(c, .6)), r=(1.57, 0, 0), seg=10)
    if "tie" in acc:
        tie = mat(spec.get("tie", (0.55, 0.03, 0.05)), "stripes", light(spec.get("tie", (0.55, 0.03, 0.05)), .4), .5)
        g.rbox((.2, .11, .17), (0, -.565, 3.74), tie, .04)
        g.rings([((*chest(0, z, .05)[:2], z), np.array([1., 0, 0]), np.array([0, 1., 0]), w, .025) for z, w in ((3.68, .07), (3.2, .11), (2.72, .15), (2.5, .02))], tie, e=4)
    if "bowtie" in acc:
        bt = mat(spec.get("tie", (0.6, 0.03, 0.06)), "cloth")
        for sx in (-1, 1):
            g.rings([((sx * x, -.6, 3.76), np.array([0, 0, 1.]), np.array([0, 1., 0]), h, .05) for x, h in ((.03, .06), (.12, .12), (.27, .17), (.31, .13))][::sx], bt, e=3)
        g.ball(.075, (0, -.63, 3.76), bt)
    if "blanket" in acc:   # wool blanket round the shoulders, open in front
        bl = mat(spec.get("blanket", (.72, .03, .05)), "knit")
        g.shell([(1.35, 1.36, .92), (2.2, 1.40, .90), (3.1, 1.38, .84), (3.75, 1.16, .74), (4.05, .74, .60), (4.2, .60, .54)], bl, .09, keep=lambda d, z: abs(d + 90) > (34 if z < 3.2 else 24), e=2.6, seg=90)
        for zz, a, b in ((1.62, 1.46, 1.02), (1.95, 1.49, 1.0)):
            g.shell([(zz, a, b), (zz + .12, a, b)], mat((.92, .90, .84), "knit"), .03, keep=lambda d, z: abs(d + 90) > 34, e=2.6, seg=90)
    if "scarf" in acc:
        sc = mat(spec.get("scarf", GOLD), "knit")
        g.torus(.52, .16, (0, 0, 3.98), sc, sc=(1.05, .92))
        g.torus(.47, .13, (0, -.03, 4.14), sc, r=(.08, .05, 0), sc=(1.05, .92))
        g.rings([((.32 + dx, y, z), np.array([1., 0, 0]), np.array([0, 1., 0]), .17, .06) for dx, y, z in ((0, -.62, 3.95), (.02, -.68, 3.7), (.04, -.66, 3.3), (.05, -.62, 2.9))], sc, e=4)
        for k in range(5):
            g.tube([(.23 + k * .07, -.62, 2.92), (.23 + k * .072, -.62, 2.76)], .022, sc, seg=5)
    if "dusty" in acc:   # ep36
        import worlds6
        worlds6.dust_layer(g, shoulders=True)
    for a in ("jar_full", "jar_half", "jar_low", "jar_dark"):   # ep37
        if a in acc:
            import worlds6
            worlds6.chest_jar(g, worlds6.JARS[a])
    if "headphones" in acc:  # resting around the neck, cups on the collarbones
        g.torus(.56, .05, (0, .05, 4.03), mat(BLACK), arc=(-40, 220), sc=(1.05, .95), r=(-.06, 0, 0))
        for sx in (-1, 1):
            at = np.array((sx * .47, -.42, 3.92))
            for q, h, col in ((.21, .1, BLACK), (.17, .2, spec.get("phones", (.03, .3, .8)))):
                g.cyl(q, h, at, mat(col), r=(1.35, 0, -sx * .5), edge=.04)
    if "backpack" in acc:
        bc = spec.get("bag", (.05, .16, .5))
        bm, bd = mat(bc, "cloth"), mat(dark(bc, .6), "cloth")
        g.rbox((1.3, .52, 1.55), (0, .82, 2.92), bm, .2, top=(.92, .9))
        g.rbox((1.0, .2, .72), (0, 1.12, 2.62), bd, .09)
        g.tube([(-.42, 1.23, 2.86), (0, 1.25, 2.88), (.42, 1.23, 2.86)], .02, mat(STEEL, "metal"), seg=6)
        g.tube([(-.55, 1.0, 3.35), (-.4, 1.07, 3.52), (.4, 1.07, 3.52), (.55, 1.0, 3.35)], .022, mat(STEEL, "metal"), seg=6)
        g.torus(.14, .035, (0, .82, 3.72), bd, r=(1.57, 0, 0), arc=(0, 180))
        g.cyl(.13, .5, (.74, .85, 2.55), mat((.5, .75, .85)))
        g.cyl(.07, .12, (.74, .85, 2.86), mat(WHITE))
        for sx in (-1, 1):
            P = [(sx * .55, .6, 3.66), (sx * .55, .25, 3.92), (sx * .55, -.15, 3.93), chest(sx * .55, 3.72, .06), chest(sx * .58, 3.3, .06),
                 chest(sx * .62, 2.8, .06), (sx * .82, -.42, 2.5), (sx * .97, 0, 2.38), (sx * .78, .55, 2.35)]
            band(g, bd, P, .1, .035)
            g.rbox((.2, .05, .12), chest(sx * .59, 3.12, .1), mat(BLACK), .02)
    if "mailbag" in acc:   # canvas bag as big as its owner, on the back, with a strap across the chest
        import worlds
        worlds._bag_geo(g, (0, 1.05, 1.55), 1.05)
        band(g, mat((.02, .07, .28), "cloth"), [(-.60, .7, 3.7), (-.62, .2, 3.98), (-.55, -.25, 3.95), chest(-.35, 3.5, .1), chest(.1, 2.95, .1), chest(.55, 2.4, .1), (.97, -.1, 2.1), (.85, .6, 2.0)], .13, .035)
    if "chain" in acc:
        for k in range(15):
            a = math.pi * k / 14
            g.torus(.045, .014, chest(-.42 * math.cos(a), 3.78 - .62 * math.sin(a), .06), mat(STEEL, "metal"), r=(1.57, 0, k % 2 * .9), seg=8)
    if "necklace" in acc:
        for k in range(17):
            a = math.pi * k / 16
            g.ball(.05, chest(-.36 * math.cos(a), 3.86 - .3 * math.sin(a), .05), mat(WHITE), seg=8)
    if "pins" in acc:
        for x, z, col in ((-.62, 3.45, (.9, .1, .2)), (-.4, 3.22, (.1, .65, .9)), (-.66, 3.05, GOLD)):
            g.cyl(.1, .05, chest(x, z, .03), mat(col), r=(1.57, 0, 0), seg=16)
            g.cyl(.05, .02, chest(x, z, .065), mat(WHITE), r=(1.57, 0, 0), seg=12)
    if "badge" in acc:
        g.rbox((.24, .04, .28), chest(.5, 3.4, .1), mat(GOLD, "metal"), .02)
    if "apron" in acc:
        lo = [(1.3, 1.17, .82), (1.6, 1.08, .72), (2.06, .97, .57), (2.2, .93, .52)] if spec.get("bottom") == "skirt" else [(1.3, .96, .6), (2.0, .9, .505)]
        g.shell(lo + [(3.3, .94, .51)], mat(spec.get("apron", (.6, .1, .08)), "cloth"), .07, keep=lambda d, z: abs(d + 90) < (62 if z < 2.4 else 34), e=e, seg=90)
    if "backtape" in acc:   # strips of old tape where something was stuck on
        tp, ed = mat((.80, .74, .55), "cloth"), mat((.62, .55, .38), "cloth")
        for a, dx, dz in ((.62, 0, 0), (-.55, .03, .02), (.05, -.02, -.24)):
            g.rbox((1.12, .035, .26), (dx, .535, 2.78 + dz), tp, .012, r=(0, a, 0))
            for s in (-1, 1):
                g.box((.03, .04, .26), (dx + s * .55 * math.cos(a), .536, 2.78 + dz - s * .55 * math.sin(a)), ed, r=(0, a, 0))
    if "belt_bell" in acc:   # small brass bell on a strap at the belt (ep28)
        br = mat(GOLD, "metal")
        g.tube([(.52, -.60, 2.12), (.54, -.76, 1.98), (.52, -.72, 1.86)], .035, mat((.20, .08, .03), "leather"), seg=6)
        g.zloft([(0, .24, .24), (.05, .22, .22), (.22, .15, .15), (.33, .06, .06)], br, at=(.52, -.80, 1.50), e=2, seg=18)
        g.ball(.06, (.52, -.80, 1.48), mat(STEEL, "metal"), seg=8)
    if "harness" in acc:   # climbing harness (ep34)
        import worlds5
        worlds5.harness(g, chest)
    if "medal" in acc:   # gold medal on a ribbon
        for sx in (-1, 1):
            g.tube([chest(sx * .40, 3.75, .08), chest(sx * .2, 3.3, .1), chest(0, 2.98, .1)], 1, mat((.62, .03, .05), "cloth"), flat=(.09, .02), ref=(1, 0, 0), seg=8)
        g.cyl(.27, .07, chest(0, 2.78, .13), mat(GOLD, "metal"), r=(1.57, 0, 0), seg=26)
        g.torus(.2, .025, chest(0, 2.78, .18), mat((.95, .72, .25), "metal"), r=(1.57, 0, 0), seg=22)
    if "frost" in acc:   # snow on the shoulders
        for sx in (-1, 1):
            for k in range(5):
                g.ball(.19 - .02 * (k % 3), (sx * (.45 + .13 * k), .10 * math.sin(k * 2.1), 3.99 - .035 * k), mat((.86, .92, 1.0), "cloth"), scale=(1.1, 1.2, .45), seg=8)
    if "patches" in acc:   # an old hoodie: sewn-on patches and loose stitches
        for x, z, a, col in ((-.5, 2.75, .1, (.45, .30, .16)), (.45, 3.25, -.15, (.30, .36, .42)), (.35, 2.35, .2, (.52, .42, .22))):
            q = chest(x, z, .07)
            g.rbox((.42, .04, .38), q, mat(col, "plaid"), .015, r=(0, a, 0))
            for k in range(8):
                b = k * math.pi / 4
                g.box((.07, .05, .02), (q[0] + .24 * math.cos(b), q[1] - .01, q[2] + .22 * math.sin(b)), mat(WHITE), r=(0, -b, 0))
    if "sash" in acc:
        rd, go = mat((.6, .02, .04), "cloth"), mat(GOLD, "metal")
        P = [(-.72, .3, 3.98), (-.74, -.2, 3.98), chest(-.6, 3.72, .17), chest(-.25, 3.2, .19), chest(.15, 2.7, .17), chest(.55, 2.25, .14), (.98, -.2, 1.98)]
        g.tube(P, 1, rd, flat=(.2, .03), ref=(1, 0, 1), seg=10)
        for s in (-1, 1):
            g.tube([np.array(p) + np.array((s * .14, -.02, s * .14)) for p in P[2:6]], .022, go, seg=6)
        g.cyl(.17, .06, chest(.42, 2.42, .2), go, r=(1.57, 0, 0), seg=20)
    return g


def build_head(spec, rng):
    g = Geo()
    sk, acc, hc = mat(spec["skin"], "skin"), spec.get("acc", ()), spec["hair"]
    v, f = rounded_box(HEAD, HR, 9)
    g.add(v, f, sk, (0, 0, HZ))
    for sx in (-1, 1):  # ears with an inner shell
        g.ball(.17, (sx * .69, .06, HZ - .04), sk, scale=(.45, .8, 1.15), seg=14)
        g.ball(.1, (sx * .745, .03, HZ - .04), mat(dark(spec["skin"], .72), "skin"), scale=(.3, .7, 1.1), seg=10)
    if "mask" not in acc and "noface" not in acc:
        g.ball(.075, (0, -.645, HZ - .11), sk, scale=(1, .7, .8), seg=12)  # nose
    hat = next((a for a in ("cap", "captain", "beanie", "top_hat", "hood", "helmet", "nightcap") if a in acc), None)
    style = spec.get("hair_style", "crop")
    if hat in (None, "helmet"):
        hair(g, style, hc, rng, spec.get("hair_tips"))
    elif hat != "hood":  # hair that shows under a hat
        m = mat(hc, "hair")
        drop = 1.2 if style in ("long", "ponytail", "braids") else .35 if style == "bob" else 0
        for k in range(19):
            az = -34 + k * 248 / 18
            lock(g, m, (az, 25), (az, -12 if drop else -20 + 14 * (min(k, 18 - k) < 3)), w=.2, th=.09, off=.07, drop=drop * rng.uniform(.9, 1.05), flick=.06)
        if drop:
            for k in range(6):
                lock(g, m, (-52 - k * 15, 36), (-50 - k * 16, 28 - 6 * abs(k - 2.5) / 2.5), w=.15, th=.08, off=.06)
    if "curlers" in acc:
        for az, el in [(a, e) for e, n in ((40, 9), (62, 6), (84, 1)) for a in range(-90, 270, 360 // n)]:
            p, nn = surf(direc(az, el), .2)
            g.cyl(.17, .46, p, mat((.90, .32, .52)), r=(0, 1.57, math.radians(az + 90)), seg=12)
            for q in (-.2, .2):
                g.cyl(.185, .05, p + rot(0, 0, math.radians(az + 90)) @ np.array([q, 0, 0]), mat((.98, .62, .75)), r=(0, 1.57, math.radians(az + 90)), seg=12)
    hatc = spec.get("hat", (.25, .05, .5))
    if hat == "cap":
        hm, hd = mat(hatc, "cloth"), mat(dark(hatc, .65), "cloth")
        cap(g, hm, lambda az: 30, .115, rows=12)
        p, _ = surf(direc(0, 90), .15)
        g.ball(.07, p, hd)
        for az in range(0, 360, 60):
            g.tube([surf(direc(az, el), .12)[0] for el in range(34, 88, 9)], .014, hd, seg=5)
        X = np.array([1., 0, 0])
        g.rings([((0, y, z), X, np.array([0, .2, 1.]), w, .035) for y, z, w in ((-.5, 1.10, .60), (-.72, 1.09, .58), (-.95, 1.03, .5), (-1.12, .97, .34), (-1.18, .945, .12))], hd, e=3, seg=20)
        ring = [surf(direc(az, 31), .12)[0] for az in range(-180, 180, 12)]
        g.tube(ring, .035, hd, closed=True, seg=7)
    if "bakers_hat" in acc:
        wh = mat((.90, .90, .88), "cloth")
        g.zloft([(1.10, .76, .73), (1.14, .79, .76), (1.62, .76, .73), (1.66, .72, .69)], wh, e=2.4, seg=36)
        for k in range(9):
            a = k * 2 * math.pi / 9
            g.ball(.40, (.52 * math.cos(a), .50 * math.sin(a), 1.92), wh, scale=(1, 1, .92), seg=14)
        g.ball(.72, (0, 0, 2.05), wh, scale=(1, 1, .62), seg=20)
    if hat == "captain":   # white captain's cap: navy band, gold cord, black peak
        nv = mat(hatc, "cloth")
        g.zloft([(1.06, .86, .82), (1.40, .82, .78)], nv, e=2.6, seg=34)
        g.zloft([(1.38, .82, .78), (1.62, 1.04, .98), (1.86, 1.00, .94), (1.96, .7, .66)], mat((.84, .84, .80), "cloth"), e=2.4, seg=34)
        g.torus(.85, .045, (0, 0, 1.16), mat((.80, .52, .14), "metal"), sc=(1, .95), seg=34)
        g.rings([((0, y, z), np.array([1., 0, 0]), np.array([0, .3, 1.]), w, .04) for y, z, w in ((-.66, 1.12, .66), (-.92, 1.04, .60), (-1.12, .96, .36))], mat((.02, .02, .025), "leather"), e=3, seg=20)
        g.torus(.14, .05, (0, -.88, 1.42), mat((.80, .52, .14), "metal"), r=(1.5708, 0, 0), seg=16)
        g.cyl(.05, .34, (0, -.90, 1.42), mat((.80, .52, .14), "metal"), seg=8)
    if hat == "beanie":
        kn = mat(hatc, "knit")
        cap(g, kn, lambda az: 28, .15, rows=10)
        g.tube([surf(direc(az, 30), .17)[0] for az in range(-180, 180, 10)], 1, mat(dark(hatc, .8), "knit"), closed=True, flat=(.13, .06), ref=(0, 0, 1))
        p, _ = surf(direc(0, 90), .3)
        for k in range(14):
            g.ball(.12, p + np.array([math.cos(k * 2.4), math.sin(k * 2.4), math.sin(k * 1.7)]) * .1, mat(WHITE, "knit"), seg=7)
    if hat == "top_hat":
        hm = mat((.015, .015, .02), "cloth")
        g.zloft([(1.2, .92, .88), (1.26, .98, .94), (1.3, .92, .88)], hm, e=2.4, seg=36)
        g.zloft([(1.24, .68, .64), (1.7, .64, .6), (2.2, .7, .66), (2.26, .66, .62)], hm, e=2.4, seg=36)
        g.shell([(1.3, .675, .635), (1.48, .66, .62)], mat((.5, .02, .04), "cloth"), .02, e=2.4)
    if hat == "hood":
        hm = mat(spec.get("hood_color", spec.get("jacket", spec["shirt"])), "cloth")
        hl = hairline(44, -50, -75)
        cap(g, hm, lambda az: max(hl(az), -78), .14, rows=14)
        rim = [surf(direc(-90 + a, hl(-90 + a) + 1), .15)[0] for a in range(-70, 71, 7)]
        g.tube(rim, .06, mat(dark(spec.get("hood_color", spec.get("jacket", spec["shirt"])), .75), "cloth"), seg=8)
        if "hood_color" in spec:   # a headscarf: knot under the chin
            g.ball(.16, (0, -.55, .02), hm, seg=10)
            for sx in (-1, 1):
                g.poly([(-.1, 0), (.1, 0), (.17, -.5), (-.17, -.5)][::-1], .05, hm, at=(sx * .1, -.62, 0), r=(0, -sx * .45, 0))
    if hat == "nightcap":   # ep35
        import worlds6
        worlds6.nightcap(g, spec)
    if "dusty" in acc:   # ep36
        import worlds6
        worlds6.dust_layer(g)
    if hat == "helmet":
        cap(g, mat(hatc), lambda az: 34, .24, rows=10)
    front = lambda x, z, o=0.03: (x, surf((x, -math.sqrt(max(.02, .4 - x * x)), z - HZ), o)[0][1], z)
    if "glasses" in acc or "round_glasses" in acc:
        rd = "round_glasses" in acc
        fm = mat(spec.get("frame", (.04, .03, .03) if not rd else (.45, .28, .08)), "plastic" if not rd else "metal")
        for sx in (-1, 1):
            c = np.array((sx * .236, -.70, HZ + .035))
            if rd:
                g.torus(.205, .024, c, fm, r=(1.57, 0, 0), seg=28)
            else:
                P = [c + (.225 * math.copysign(abs(math.cos(a)) ** .5, math.cos(a)), 0, .185 * math.copysign(abs(math.sin(a)) ** .5, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 29)[:-1]]
                g.tube(P, .034, fm, closed=True, seg=8)
            g.tube([c + (sx * .22, 0, .05), (sx * .66, -.5, HZ + .07), (sx * .73, .02, HZ + .06)], .022, fm, seg=7)
        g.tube([(-.05, -.70, HZ + .05), (0, -.715, HZ + .075), (.05, -.70, HZ + .05)], .024, fm, seg=7)
    for kind in ("eclipse_glasses", "sunglasses"):   # ep31
        if kind in acc:
            import worlds4
            worlds4.eyewear(g, kind, HZ, spec)
    if "goggles" in acc:   # pilot's goggles on the forehead (ep34)
        import worlds5
        worlds5.goggles(g, HZ)
    if "dive_helmet" in acc:   # brass diving helmet (ep33)
        import worlds5
        worlds5.dive_helmet(g, HZ)
    if "monocle" in acc:
        g.torus(.2, .025, (.236, -.69, HZ + .035), mat(GOLD, "metal"), r=(1.57, 0, 0), seg=28)
        g.tube([(.42, -.68, HZ), (.5, -.66, HZ - .3), (.44, -.62, HZ - .62)], .012, mat(GOLD, "metal"), seg=6)
    fur = mat(spec.get("beard", hc), "hair")
    if "beard" in acc:
        for k in range(13):
            az = -90 + (k - 6) * 14
            lock(g, fur, (az, -12 if abs(k - 6) > 3 else -38), (az, -58), w=.15, th=.12, off=.07, drop=.28 - .025 * abs(k - 6), flick=-.02)
    if "mustache" in acc or "beard" in acc:
        for sx in (-1, 1):
            g.tube([(sx * .02, -.69, HZ - .19), (sx * .14, -.72, HZ - .2), (sx * .27, -.69, HZ - .25), (sx * .36, -.65, HZ - (.17 if "mustache" in acc else .31))],
                   [.06, .075, .055, .015], fur, seg=9)
    if "mask" in acc:
        out, inn, q = [], [], []
        for i in range(7):
            for j in range(25):
                p, n = surf((math.sin((j - 12) / 12 * 1.45), -math.cos((j - 12) / 12 * 1.45), -.08 - i * .13), 0)
                out.append(p + n * .05)
                inn.append(p)
        q = [(i * 25 + j, (i + 1) * 25 + j, (i + 1) * 25 + j + 1, i * 25 + j + 1) for i in range(6) for j in range(24)]
        g.solid(np.array(out), np.array(inn), q, mat((.03, .03, .035), "cloth"))
    if "earring" in acc:
        g.torus(.075, .02, (.76, .04, HZ - .27), mat(STEEL, "metal"), r=(0, 1.57, 0), seg=14)
    if "headband" in acc:
        g.tube([surf(direc(az, 36), .1)[0] for az in range(-180, 180, 10)], 1, mat((.8, .05, .06), "knit"), closed=True, flat=(.1, .04), ref=(0, 0, 1))
    if "bow" in acc:
        p, _ = surf(direc(35, 62), .22)
        bm = mat(spec.get("bow", (.9, .12, .35)), "cloth")
        for s in (-1, 1):
            g.rings([(p + (s * x, 0, z), np.array([0, 0, 1.]), np.array([0, 1., 0]), h, .09) for x, z, h in ((.03, 0, .07), (.16, .04, .16), (.33, .07, .22), (.4, .07, .17))][::s], bm, e=3)
        g.ball(.1, p, bm)
    if "frost" in acc:   # snow in the hair, icicles at the fringe
        for k in range(16):
            p, _ = surf(direc(k * 137.5 % 360, 48 + (k * 23) % 42), .20)
            g.ball(.17, p, mat((.86, .92, 1.0), "cloth"), scale=(1.2, 1.2, .5), seg=8)
    if "earmuffs" in acc:   # big round red earmuffs (ep29)
        g.tube([surf(direc(0 if a < 90 else 180, a if a < 90 else 180 - a), .19)[0] for a in range(5, 176, 10)], .055, mat(BLACK), seg=8)
        for sx in (-1, 1):
            g.cyl(.34, .20, (sx * .86, .03, HZ), mat(spec.get("muffs", (.80, .02, .03)), "knit"), r=(0, 1.57, 0), edge=.09, seg=24)
            g.ball(.30, (sx * .95, .03, HZ), mat(spec.get("muffs", (.80, .02, .03)), "knit"), scale=(.5, 1, 1), seg=14)
    if "headset" in acc:
        g.tube([surf(direc(0 if a < 90 else 180, a if a < 90 else 180 - a), .16)[0] for a in range(5, 176, 10)], .05, mat(BLACK), seg=8)
        for sx in (-1, 1):
            g.cyl(.22, .16, (sx * .8, .05, HZ), mat(spec.get("phones", (.8, .1, .1))), r=(0, 1.57, 0), edge=.05)
    return g


# ---------------------------------------------------------------- face
def face_material(look, exprs, cell):
    path, exprs = faces.atlas(look, exprs, cell)
    key = "face_" + path
    m = bpy.data.materials.get(key[:60])
    if m:
        return m, exprs
    m = bpy.data.materials.new(key[:60])
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .5
    uv = nt.nodes.new("ShaderNodeUVMap")
    at = nt.nodes.new("ShaderNodeAttribute")   # which cell to show: keyed per figure as object property "face"
    at.attribute_type, at.attribute_name = "OBJECT", "face"
    add = nt.nodes.new("ShaderNodeVectorMath")
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = (1 / len(exprs), 1 / len(faces.STATES), 1)
    nt.links.new(uv.outputs[0], add.inputs[0])
    nt.links.new(at.outputs["Vector"], add.inputs[1])
    nt.links.new(add.outputs[0], mul.inputs[0])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    nt.links.new(mul.outputs[0], tex.inputs[0])
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], b.inputs["Alpha"])
    return m, exprs


def face_mesh(name, material):
    """The front of the head itself, a hair's breadth in front of the skin: the drawing bends with the head."""
    n, size = 26, 1.24
    v, uv, f = [], [], []
    for i in range(n + 1):
        for j in range(n + 1):
            x, z = (j / n - .5) * size, (i / n - .5) * size
            q = np.array([x, 0, z])
            lo, hi = 0.0, 2.0
            for _ in range(16):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if _sdf(q - (0, m, 0)) < 0 else (lo, m)
            v.append((x, -lo - .006, z + HZ))
            uv.append((min(max(j / n, .004), .996), min(max(i / n, .004), .996)))
    for i in range(n):
        for j in range(n):
            q = (i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j)
            if all(v[k][1] < -.3 for k in q):
                f.append(q)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    lay = me.uv_layers.new()
    for p in me.polygons:
        p.use_smooth = True
        for li in p.loop_indices:
            lay.data[li].uv = uv[me.loops[li].vertex_index]
    me.materials.append(material)
    return me


def face_cell(exprs, expr, state):
    """Atlas offset for the object property "face"."""
    return (float(exprs.index(expr) if expr in exprs else 0), float(len(faces.STATES) - 1 - faces.STATES.index(state)), 0.0)


# ---------------------------------------------------------------- whole figure
_meshes = {}


def look_of(spec):
    look = {"skin": tuple(spec["skin"][:3]), "eyes": spec.get("eyes", (.16, .08, .03)), "brow": spec.get("brow", dark(spec["hair"], .8))}
    if spec.get("pupil"):
        look["pupil"] = tuple(spec["pupil"][:3])
    acc = spec.get("acc", ())
    for k in ("lashes", "old", "stubble"):
        if spec.get(k):
            look[k] = True
    look.update({k: True for k in ("freckles", "bandaid") if k in acc})
    if "mask" in acc:
        look["masked"] = True
    if "noface" in acc:
        look["blank"] = True
    return look


def back_key(g, at=(0, 0, 0), s=1.0, shaft=True):
    """Wind-up key like on a tin toy, shaft along y (towards -y), wings across x."""
    m, d = mat((.86, .55, .13), "metal"), mat((.55, .32, .07), "metal")
    x, y, z = at
    if shaft:
        g.cyl(.10 * s, .55 * s, (x, y + .22 * s, z), m, r=(1.5708, 0, 0), seg=14)
        g.cyl(.24 * s, .08 * s, (x, y + .02 * s, z), d, r=(1.5708, 0, 0), seg=20)
    g.ball(.17 * s, (x, y + .52 * s, z), m, seg=14)
    for sx in (-1, 1):
        g.torus(.36 * s, .11 * s, (x + sx * .47 * s, y + .52 * s, z), m, r=(1.5708, 0, 0), sc=(1.0, .82), seg=26)
        g.tube([(x, y + .52 * s, z), (x + sx * .18 * s, y + .52 * s, z)], .13 * s, m, seg=8)


EXTRA_ACC = []   # "all_acc" of the episode: something everybody in this town wears (ep25: a wind-up key)


def figure(name, spec, exprs=None, cell=faces.CELL, key=None):
    """Build a figure. Figures with the same key share their meshes. Returns the animatable parts."""
    if EXTRA_ACC and not spec.get("plain"):
        spec = dict(spec, acc=[a for a in spec.get("acc", []) if a != "backpack"] + [a for a in EXTRA_ACC if a not in spec.get("acc", [])])
    if key is None or key not in _meshes:
        rng = random.Random(repr(sorted((k, str(v)) for k, v in spec.items())))
        data = {"torso": build_torso(spec).mesh("torso"), "head": build_head(spec, rng).mesh("head")}
        for s, sx in (("L", -1), ("R", 1)):
            data["leg" + s], data["shin" + s] = (g.mesh("leg") for g in build_leg(spec, sx))
            data["arm" + s], data["fore" + s] = (g.mesh("arm") for g in build_arm(spec, sx))
        fm, ex = face_material(look_of(spec), exprs, cell)
        data["face"], data["exprs"] = face_mesh("face", fm), ex
        if key is not None:
            _meshes[key] = data
    data = data if key is None else _meshes[key]
    root = empty(f"{name}_root", (0, 0, 0))
    h = spec.get("height", 1.0)
    size = empty(f"{name}_size", (0, 0, 0), root)
    size.scale = (h * spec.get("width", 1.0), h * spec.get("width", 1.0), h)
    body = empty(f"{name}_body", (0, 0, 0), size)
    parts = {"root": root, "size": size, "body": body, "meshes": [], "exprs": data["exprs"], "height": h}

    def put(k, parent, at=(0, 0, 0)):
        o = bpy.data.objects.new(f"{name}_{k}", data[k])
        bpy.context.collection.objects.link(o)
        o.parent = parent
        o.location = at
        o.cycles.shadow_terminator_offset = 0.25            # no jagged shadow edge on round shapes
        o.cycles.shadow_terminator_geometry_offset = 0.15
        parts["meshes"].append(o)
        return o
    put("torso", body)
    parts["head"] = empty(f"{name}_head", (0, 0, 4.02), body)
    put("head", parts["head"])
    parts["face"] = put("face", parts["head"])
    parts["face"]["face"] = face_cell(data["exprs"], "neutral", "closed")
    parts["face"].visible_shadow = False
    for s, sx in (("L", -1), ("R", 1)):
        parts["leg" + s] = empty(f"{name}_hip{s}", (sx * .44, 0, HIP), body)
        put("leg" + s, parts["leg" + s])
        parts["knee" + s] = empty(f"{name}_knee{s}", (0, 0, -KNEE), parts["leg" + s])
        put("shin" + s, parts["knee" + s])
        parts["arm" + s] = empty(f"{name}_shoulder{s}", (sx * SHOULDER[0], 0, SHOULDER[1]), body)
        put("arm" + s, parts["arm" + s])
        parts["elbow" + s] = empty(f"{name}_elbow{s}", (0, 0, -ELBOW), parts["arm" + s])
        parts["twist" + s] = empty(f"{name}_twist{s}", (0, 0, 0), parts["elbow" + s])   # turns the hand, elbow only bends
        put("fore" + s, parts["twist" + s])
    if "base" in spec.get("acc", ()):   # stands on the round disc of a playing piece (ep36)
        def disc():
            import worlds6
            g = Geo()
            worlds6.piece_base(g)
            return g
        if "base" not in _meshes:
            _meshes["base"] = disc().mesh("base")
        o = bpy.data.objects.new(f"{name}_base", _meshes["base"])
        bpy.context.collection.objects.link(o)
        o.parent, size.location = size, (0, 0, .30 * h)
        parts["meshes"].append(o)
    if "backkey" in spec.get("acc", ()):   # turns while its owner runs (render.py, sets.py)
        def make():
            g = Geo()
            back_key(g)
            return g
        if "backkey" not in _meshes:
            _meshes["backkey"] = make().mesh("backkey")
        o = bpy.data.objects.new(f"{name}_key", _meshes["backkey"])
        bpy.context.collection.objects.link(o)
        o.parent, o.location = body, (0, .50 if spec.get("top") not in ("coat", "blazer", "cardigan", "jacket", "varsity") else .60, 2.75)
        parts["key"], parts["key_rate"], parts["key_angle"] = o, spec.get("key_rate", 1.0), 0.0
        parts["meshes"].append(o)
    return parts


def turn_key(parts, f, frames, fps, rate=1.0):
    """Wind-up key: turned on by `frames` at rate x 70 degrees per second."""
    k = parts.get("key")
    if k is None:
        return
    parts["key_angle"] += math.radians(70) * rate * parts["key_rate"] * frames / fps
    k.rotation_euler = (0, parts["key_angle"], 0)
    k.keyframe_insert("rotation_euler", frame=f)


def phone(name, parent):
    """Smartphone in the right hand, screen towards the holder's face."""
    g = Geo()
    g.rbox((.05, .46, .86), (0, 0, 0), mat((.03, .03, .04)), .024)
    g.rbox((.012, .41, .8), (-.026, 0, 0), mat((.45, .7, 1.0), glow=2.2), .005)
    g.rbox((.02, .16, .2), (.03, -.1, .28), mat((.01, .01, .015)), .008)
    for y in (-.13, -.07):
        g.cyl(.028, .02, (.04, y, .32), mat((.1, .12, .2), "metal"), r=(0, 1.57, 0), seg=10)
    return g.obj(f"{name}_phone", parent, (-.2, -.12, -1.12))


# ---------------------------------------------------------------- townspeople
SKINS = [(.86, .55, .38), (.78, .46, .30), (.56, .31, .18), (.30, .155, .085), (.90, .62, .47), (.42, .22, .12)]
HAIRS = [(.02, .014, .012), (.07, .03, .015), (.2, .085, .03), (.62, .4, .14), (.4, .09, .03), (.38, .38, .4)]
SHIRTS = [(.7, .06, .06), (.05, .2, .6), (.85, .5, .06), (.08, .38, .16), (.33, .1, .5), (.85, .28, .42), (.05, .05, .07),
          (.8, .8, .76), (.03, .4, .42), (.6, .2, .04), (.35, .5, .7), (.55, .42, .28)]
PANTS = [(.05, .1, .28), (.03, .03, .04), (.28, .19, .11), (.12, .15, .2), (.42, .36, .27), (.18, .28, .48)]
EYES = [(.16, .08, .03), (.08, .25, .55), (.1, .32, .12), (.25, .16, .05), (.2, .28, .32)]


def random_person(rng):
    """A complete townsperson: kid, teen, adult or pensioner with own hair, outfit and things they carry."""
    girl, age = rng.random() < .5, rng.choice(["kid", "teen", "teen", "adult", "adult", "adult", "old"])
    hc = rng.choice(HAIRS[:5]) if age != "old" else rng.choice([(.75, .75, .74), (.45, .45, .47)])
    style = rng.choice(["long", "bob", "ponytail", "bun", "braids", "curly", "afro"] if girl else
                       ["crop", "swoop", "sidepart", "spiky", "buzz", "curly", "crop"])
    if age == "old":
        style = rng.choice(["bun", "bob", "curly"]) if girl else rng.choice(["grandpa", "sidepart", "crop"])
    top = rng.choice({"kid": ["tee", "hoodie", "sweater"], "teen": ["hoodie", "tee", "varsity", "jacket", "sweater"],
                      "adult": ["shirt", "blazer", "coat", "sweater", "jacket", "cardigan"], "old": ["cardigan", "coat", "sweater"]}[age])
    c = rng.choice(SHIRTS)
    s = {"skin": rng.choice(SKINS), "hair": hc, "hair_style": style, "eyes": rng.choice(EYES), "top": top, "shirt": c,
         "pants": rng.choice(PANTS), "lashes": girl, "old": age == "old",
         "bottom": rng.choice(["skirt", "jeans", "pants"] if girl and age != "old" else ["jeans", "pants", "shorts"] if age in ("kid", "teen") else ["jeans", "pants"]),
         "shoes": "boot" if top == "coat" or rng.random() < .2 else "sneaker", "shoe_color": rng.choice([(.8, .8, .78), (.05, .05, .06), (.65, .06, .07), (.12, .22, .5), (.25, .12, .06)]),
         "shoe_accent": rng.choice(SHIRTS), "height": {"kid": .72, "teen": .93, "adult": 1.04, "old": .96}[age] * rng.uniform(.97, 1.04),
         "width": rng.uniform(.96, 1.08)}
    if top in ("jacket", "coat", "blazer", "cardigan", "varsity"):
        s["jacket"] = rng.choice(SHIRTS + PANTS)
        s["sleeve"] = (.8, .78, .7) if top == "varsity" else s["jacket"]
        if top == "varsity":
            s["trim"] = WHITE
        s["shirt"] = rng.choice([WHITE, (.35, .5, .7), (.6, .6, .62), c])
    if top in ("tee", "shirt") and rng.random() < .55:
        s["fabric"], s["color2"] = ("plaid" if top == "shirt" else "stripes"), rng.choice([WHITE, dark(c, .35)])
    elif top == "tee":
        s["print"], s["print_color"] = rng.choice(["star", "band"]), rng.choice(SHIRTS)
    acc = []
    if age in ("kid", "teen") and rng.random() < .45:
        acc.append("backpack")
        s["bag"] = rng.choice(SHIRTS)
    if rng.random() < .22:
        acc.append(rng.choice(["cap", "beanie"]))
        s["hat"] = rng.choice(SHIRTS)
    if rng.random() < .28:
        acc.append(rng.choice(["glasses", "round_glasses"]))
    if top == "blazer":
        acc.append("tie" if not girl else "necklace")
        s["tie"] = rng.choice(SHIRTS)
    if top == "coat" and rng.random() < .6:
        acc.append("scarf")
        s["scarf"] = rng.choice(SHIRTS)
    if not girl and age in ("adult", "old") and rng.random() < .45:
        acc.append(rng.choice(["beard", "mustache"]))
    elif not girl and age == "adult" and rng.random() < .5:
        s["stubble"] = True
    if age == "kid" and rng.random() < .4:
        acc.append("freckles")
    if girl and style in ("long", "bob") and rng.random() < .35 and "cap" not in acc and "beanie" not in acc:
        acc.append("bow")
    if rng.random() < .3:
        acc.append("watch")
    s["acc"] = acc
    return s
