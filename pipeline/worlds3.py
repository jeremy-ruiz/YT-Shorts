"""Models for whole story worlds, part 3: the sun on a rope (ep28), the fog that calls names (ep29), the box town (ep30).

Same conventions as worlds.py / worlds2.py: figure scale, front towards -Y, PIECES maps a piece type to
fn(x, y, z, p, rng) -> objects; sets.py applies "rot". Endless motion comes from "spin" / "drift" on the piece.
"""
import math
import random

import bpy
import numpy as np

import props3d as P
import worlds as W
import worlds2 as W2
from geo import Geo, mat
from props3d import BLACK, BRASS, DWOOD, STEEL, WHITE, WOOD, dark, light, put, shared
from worlds2 import GOLD, IRON, PAPER, UP, _light

ROPE, ICE, SNOW = (.60, .43, .22), (.52, .74, .92), (.84, .90, .98)


def _bar(g, a, b, w, m, d=None):
    """Square beam from point a to point b."""
    a, b = np.array(a, float), np.array(b, float)
    v = b - a
    ln = float(np.linalg.norm(v))
    g.rbox((w, d or w, ln), tuple((a + b) / 2), m, min(w, d or w) * .12, r=(0, math.acos(v[2] / ln), math.atan2(v[1], v[0])), seg=1)


def _icicle(g, x, y, z, ln, r=.16):
    g.cyl(r, ln, (x, y, z - ln / 2), mat(ICE, "leather"), r2=r, seg=6, edge=.01) if ln < .3 else g.zloft(
        [(-ln, .01, .01), (-ln * .5, r * .5, r * .5), (0, r, r)], mat(ICE, "leather"), at=(x, y, z), e=2, seg=7)


def _twist(g, pts, r, m, m2):
    """Thick laid rope: core and two strands winding around it."""
    Q = np.array(pts, float)
    seg = np.linalg.norm(np.diff(Q, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    n = max(8, int(s[-1] / (r * 1.6)))
    t = np.linspace(0, s[-1], n)
    C = np.stack([np.interp(t, s, Q[:, k]) for k in range(3)], 1)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    ref = np.where(np.abs(T[:, 2:3]) < .8, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]]))
    A = np.cross(T, ref)
    A /= np.linalg.norm(A, axis=1)[:, None] + 1e-9
    B = np.cross(T, A)
    g.tube(C, r * .72, m, seg=8)
    for k in range(2):
        a = t / (r * 1.5) * .9 + k * math.pi
        g.tube(C + r * .42 * (np.cos(a)[:, None] * A + np.sin(a)[:, None] * B), r * .62, m2 if k else m, seg=6)


# ================================================================ ep28: the sun on a rope
def earth_slab(x, y, z, p, rng):
    """Floating disc of earth: "r", thickness "th"; grass and cobbles on top (z = 0), layers of soil, roots, ice below."""
    import sets
    R, th = p.get("r", 80.0), p.get("th", 30.0)
    turf = SNOW if p.get("snow") else (.12, .36, .08)
    r, seg, g = random.Random(5), 96, Geo()
    ph = [r.uniform(0, 6.28) for _ in range(4)]

    def ring(q, zz, rough):
        return [((R * q * (1 + .012 * math.sin(5 * a + ph[0]) + .008 * math.sin(11 * a + ph[1])) + r.uniform(-rough, rough)) * math.cos(a),
                 (R * q * (1 + .012 * math.sin(5 * a + ph[0]) + .008 * math.sin(11 * a + ph[1])) + r.uniform(-rough, rough)) * math.sin(a),
                 zz + r.uniform(-rough, rough) * .6) for a in (2 * math.pi * k / seg for k in range(seg))]
    layers = [(turf, 0, -1.5, 0), ((.30, .16, .07), -1.5, -7, .7), ((.42, .24, .11), -7, -12, .9), ((.33, .25, .20), -12, -18, 1.1),
              ((.24, .22, .23), -18, -24, 1.0), ((.36, .45, .55), -24, -th + 1.2, .7), (SNOW, -th + 1.2, -th, 0)]
    prev = ring(1.0, 0, 0)
    for c, z0, z1, rough in layers:
        q = 1.0 if z1 in (-1.5, -th) else 1.0 - .035 * math.sin(math.pi * -z1 / th) - r.uniform(0, .012)
        nxt = ring(q, z1, rough)
        g.add(prev + nxt, [(k, k + seg, (k + 1) % seg + seg, (k + 1) % seg) for k in range(seg)], mat(c, "cloth"), flat=rough > 0)
        prev = nxt
    top = ring(1.0, 0, 0)
    g.add(top, [tuple(range(seg))], mat(turf, "cloth"))
    g.add(prev, [tuple(range(seg - 1, -1, -1))], mat(SNOW, "cloth"))
    for k in range(170):   # stones stuck in the soil, mostly on the side we see
        a = -math.pi / 2 + r.gauss(0, .75)
        zz, s = r.uniform(-24, -3), r.uniform(.5, 2.0)
        g.ball(s, (R * .985 * math.cos(a), R * .985 * math.sin(a), zz), mat(r.choice([(.34, .32, .31), (.45, .40, .34), (.26, .25, .27)]), "cloth"), scale=(1.2, 1, .8), r=(0, 0, a), seg=8)
    for k in range(70):   # roots hanging out of the turf
        a = -math.pi / 2 + r.gauss(0, .7)
        c, s = math.cos(a), math.sin(a)
        L, pts, dx = r.uniform(3, 11), [], 0
        for j in range(7):
            dx += r.uniform(-.012, .012)
            q = R * (1.0 + .012 * math.sin(j * 1.3))
            pts.append((q * math.cos(a + dx), q * math.sin(a + dx), -1.0 - L * j / 6))
        g.tube(pts, [.34 * (1 - j / 7.5) for j in range(7)], mat((.36, .22, .11), "wood"), seg=6)
    for k in range(120):   # icicles along the lower rim point away from the ice town
        a = -math.pi / 2 + r.gauss(0, .8)
        _icicle(g, R * 1.0 * math.cos(a), R * 1.0 * math.sin(a), -th + 6, r.uniform(1, 4.5), r.uniform(.2, .45))
    o = put(g, "slab", (x, y, z))
    t = Geo()
    t.zloft([(-.3, R * .80, R * .80), (.03, R * .80, R * .80)], mat((.5, .5, .5)), e=2, seg=80)
    c = put(t, "slabtop", (x, y + R * .06, z))
    c.data.materials[0] = sets.pattern_material(tuple(p.get("color", (.80, .87, .97) if p.get("snow") else (.60, .52, .42))) + (1,), "snow" if p.get("snow") else "stone", 1.0 if p.get("snow") else .55)
    return [o, c]


def sun_tower(x, y, z, p, rng):
    """Open wooden wheel tower, legs at x +-6.5 / y -6..6, 22 high, with the long arm over the edge (tip pulley at y - 34, z 34)."""
    ice = bool(p.get("ice"))

    def make():
        g, r = Geo(), random.Random(2)
        wd = mat((.34, .20, .10) if not ice else (.20, .23, .28), "wood")
        w2 = mat((.46, .29, .14) if not ice else (.27, .31, .37), "wood")
        ir = mat(IRON, "metal")
        L = [(sx * 6.5, sy * 6.0) for sx in (-1, 1) for sy in (-1, 1)]
        for a, b in L:
            _bar(g, (a * 1.06, b * 1.06, 0), (a * .86, b * .86, 22), 1.0, wd)
            g.rbox((1.8, 1.8, .8), (a * 1.06, b * 1.06, .4), mat((.42, .40, .38), "brick"), .1)
        for q in (11.5, 21.6):
            s = 1.06 - .2 * q / 22
            for u, v in ((0, 1), (2, 3), (0, 2), (1, 3)):
                _bar(g, (L[u][0] * s, L[u][1] * s, q), (L[v][0] * s, L[v][1] * s, q), .7, w2)
        for u, v in ((0, 1), (2, 3), (1, 3)):   # crosses on three sides, the front stays open
            _bar(g, (L[u][0] * .95, L[u][1] * .95, 12), (L[v][0] * .87, L[v][1] * .87, 21), .4, w2)
            _bar(g, (L[v][0] * .95, L[v][1] * .95, 12), (L[u][0] * .87, L[u][1] * .87, 21), .4, w2)
        for sx in (-1, 1):   # knee braces
            _bar(g, (sx * 6.4, -6.1, 7.6), (sx * 3.4, -5.7, 11.3), .5, w2)
        # roof
        n = 11
        for j in range(n):
            t = j / n
            for sx in (-1, 1):
                g.box(((8.4 * (1 - t) + .4) * 2, .9, .22), (0, sx * (8.4 * (1 - t)), 22.4 + t * 6.2), mat((.42, .10, .06) if not ice else SNOW, "shingle"), r=(-sx * .62, 0, 0))
                g.box((.9, (8.4 * (1 - t) + .4) * 2, .22), (sx * (8.4 * (1 - t)), 0, 22.4 + t * 6.2), mat((.36, .085, .05) if not ice else SNOW, "shingle"), r=(0, sx * .62, 0))
        g.ball(.55, (0, 0, 29.2), mat(GOLD, "metal"), seg=12)
        # the arm
        for sx in (-1, 1):
            _bar(g, (sx * 1.5, 7, 19.4), (sx * 1.0, -34.6, 34.2), .8, wd)
            _bar(g, (sx * 5.6, -5.3, 14), (sx * 1.3, -17, 27.4), .6, w2)
        for k in range(9):
            t = (k + .5) / 9
            yy, zz, hw = 7 - 41.6 * t, 19.4 + 14.8 * t, 1.5 - .5 * t
            _bar(g, (-hw, yy, zz), (hw, yy, zz), .4, w2)
        for yy, zz, q in ((0, 20.6, 1.1), (-34, 33.2, 1.5)):   # pulleys
            g.torus(q, .3, (0, yy, zz), mat(BRASS, "metal"), r=(0, 1.5708, 0), seg=26)
            g.cyl(q * .9, .3, (0, yy, zz), wd, r=(0, 1.5708, 0), seg=22)
            g.cyl(.22, 2.6, (0, yy, zz), ir, r=(0, 1.5708, 0), seg=12)
        # tools, a bucket of grease and a coil of spare rope at the feet
        for k in range(5):
            g.torus(1.0, .17, (8.6, -4.4, .2 + k * .3), mat(ROPE, "knit"), seg=22)
        if ice:
            for k in range(60):
                t = r.random()
                _icicle(g, r.choice((-1, 1)) * (1.5 - .5 * t), 7 - 41.6 * t, 19.0 + 14.8 * t, r.uniform(.8, 3.2), .16)
            for k in range(70):
                sx, u = r.choice((-1, 1)), r.uniform(-8.6, 8.6)
                _icicle(g, *((u, sx * 8.6) if k % 2 else (sx * 8.6, u)), 22.3, r.uniform(.8, 3.4), .2)
            for k in range(14):
                t = (k + .5) / 14
                g.rbox((3.4 - t, 2.4, .4), (0, 7 - 41.6 * t, 20.1 + 14.8 * t), mat(SNOW, "cloth"), .18, r=(-.34, 0, 0))
        return g
    return [put(shared(("suntower", ice), make), "suntower", (x, y, z))]


def capstan(x, y, z, p, rng):
    """The big wheel lying on its side: drum with rope, eight spokes at chest height (length 5.6). Turns with "spin" axis z."""
    ice = bool(p.get("ice"))

    def make():
        g = Geo()
        wd, w2 = mat((.40, .23, .10) if not ice else (.24, .27, .33), "wood"), mat((.55, .35, .16) if not ice else (.32, .37, .44), "wood")
        g.cyl(2.3, .5, (0, 0, .28), mat((.40, .38, .36), "brick"), seg=30)
        g.zloft([(.5, 1.5, 1.5), (.8, 1.25, 1.25), (2.3, 1.15, 1.15), (2.5, 1.6, 1.6), (3.9, 1.6, 1.6), (4.1, 1.25, 1.25), (4.5, 1.3, 1.3), (4.7, .9, .9)], wd, e=2, seg=30)
        for k in range(5):
            g.torus(1.27, .17, (0, 0, .95 + k * .3), mat(ROPE if not ice else (.56, .60, .62), "knit"), seg=26)
        for k in range(8):
            a = k * math.pi / 4
            c, s = math.cos(a), math.sin(a)
            g.cyl(.22, 5.0, (c * 3.9, s * 3.9, 3.2), w2, r=(0, 1.5708, a), r2=.17, seg=12)
            g.torus(.24, .06, (c * 6.1, s * 6.1, 3.2), mat(BRASS, "metal"), r=(0, 1.5708, a), seg=14)
            g.rbox((.3, .5, 1.5), (c * 1.62, s * 1.62, 3.2), mat(IRON, "metal"), .05, r=(0, 0, a))
        g.ball(.4, (0, 0, 4.8), mat(BRASS, "metal"), seg=14)
        if ice:
            r = random.Random(4)
            g.ball(1.5, (0, 0, 4.6), mat(SNOW, "cloth"), scale=(1, 1, .35), seg=14)
            for k in range(40):
                a, q = int(r.uniform(0, 8)) * math.pi / 4, r.uniform(1.8, 6)
                _icicle(g, math.cos(a) * q, math.sin(a) * q, 3.05, r.uniform(.5, 1.7), .12)
        return g
    return [put(shared(("capstan", ice), make), "capstan", (x, y, z))]


def _sun_mat():
    m = bpy.data.materials.get("sunskin")
    if m:
        return m
    m = bpy.data.materials.new("sunskin")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, em, tc, n, rp = (nt.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = .32, 5
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[0].color = .36, (1.0, .30, .02, 1)
    rp.color_ramp.elements[1].position, rp.color_ramp.elements[1].color = .62, (1.0, .80, .26, 1)
    em.inputs["Strength"].default_value = 1.7
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"
    return m


def sun_ball(x, y, z, p, rng):
    """The sun: glowing ball in a harness of rope with an iron ring on top; "r", "power" of its light."""
    R = p.get("r", 5.0)
    b = Geo()
    b.ball(R, (0, 0, 0), _sun_mat(), seg=40)
    o = put(b, "beam", (x, y, z))
    W._ghost(o)
    g = Geo()
    for a in (0, math.pi / 2):
        g.torus(R * 1.06, .22, (0, 0, 0), mat(ROPE, "knit"), r=(1.5708, 0, a), seg=44)
    g.torus(R * 1.07, .24, (0, 0, 0), mat(ROPE, "knit"), seg=44)
    g.torus(.9, .22, (0, 0, R * 1.2), mat(IRON, "metal"), r=UP, seg=22)
    out = [o, put(g, "beam", (x, y, z))]
    out[1].visible_shadow = False
    h = Geo()
    for q, al in ((1.35, .20), (1.8, .10)):
        h.ball(R * q, (0, 0, 0), W._light_mat(f"halo{q}", (1.0, .62, .20), 1.0, al), seg=30)
    out.append(W._ghost(put(h, "beam", (x, y, z))))
    if p.get("power", 26000):
        out.append(_light((x, y, z), p.get("power", 26000), (1.0, .70, .36), R))
    return out


def sun_rope(x, y, z, p, rng):
    """Thick laid rope through "pts" (relative), radius "r"; "torn": 0..1 = there it hangs on one last strand."""
    pts, r, g = [np.array(q, float) for q in p.get("pts", [[0, 0, 0], [0, 0, 10]])], p.get("r", .3), Geo()
    m, m2 = mat(p.get("color", ROPE), "knit"), mat(dark(p.get("color", ROPE), .72), "knit")
    if p.get("torn") is None:
        _twist(g, pts, r, m, m2)
        return [put(g, "beam", (x, y, z))]
    a, b = pts[0], pts[-1]
    v, t, gap = b - a, p["torn"], p.get("gap", 2.2)
    ln = float(np.linalg.norm(v))
    u = v / ln
    c0, c1 = a + v * t - u * gap / 2, a + v * t + u * gap / 2
    _twist(g, [a, c0], r, m, m2)
    _twist(g, [c1, b], r, m, m2)
    rr = random.Random(3)
    side = np.cross(u, (0, 1, 0))
    side /= np.linalg.norm(side) + 1e-9
    up = np.cross(side, u)
    for c, s in ((c0, 1), (c1, -1)):   # burst fibres curl away
        for k in range(34):
            q = rr.uniform(0, 6.28)
            d = side * math.cos(q) + up * math.sin(q)
            L = rr.uniform(.5, 1.5) * r * 3.0
            g.tube([c + d * r * .5, c + d * r * 1.0 + u * s * L * .45, c + d * r * rr.uniform(1.4, 2.6) + u * s * L * .7], [r * .13, r * .10, r * .03], m if k % 2 else m2, seg=5)
    _twist(g, [c0 - u * .3, (c0 + c1) / 2 + up * r * .3, c1 + u * .3], r * .20, m, m2)
    return [put(g, "beam", (x, y, z))]


def rope_knots(x, y, z, p, rng):
    """Knots and rags on a running rope, "h" long, every 5 units; needs "drift" along z."""
    g, h = Geo(), p.get("h", 60.0)
    for k in range(int(h / 5) * 2):
        zz = k * 5.0
        g.torus(.36, .2, (0, 0, zz), mat(ROPE, "knit"), seg=16)
        g.torus(.34, .17, (0, 0, zz + .25), mat(dark(ROPE, .7), "knit"), r=(.5, .3, 0), seg=16)
        if k % 2:
            g.poly([(0, 0), (1.3, -.25), (1.0, -.5), (1.4, -.8), (0, -.5)][::-1], .04, mat((.70, .08, .05), "cloth"), at=(.3, 0, zz))
    return [put(g, "beam", (x, y, z))]


def under_town(x, y, z, p, rng):
    """The second town on the underside (z = height of its ground), upside down, dark: houses, wheel tower, snow."""
    out = []
    r = random.Random(8)
    before = set(bpy.data.objects)
    for k in range(int(p.get("count", 26))):
        row = k // 7
        hx = -54 + (k % 7) * 18 + r.uniform(-2, 2)
        if abs(hx) < 11 and row < 2:
            continue
        W.tall_house(hx, 2 + row * 19 + r.uniform(-1, 1), 0, {"type": "tall_house", "style": "harbor" if k % 3 else "pastel", "k": k, "lit": False}, r)
        P.heap(hx + 6, 0 + row * 19, r, 1.2)
    sun_tower(0, 4 - 40, 0, {"ice": True}, r)
    capstan(0, 4 - 40, 0, {"ice": True}, r)
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:   # half a turn around the y axis: the same front, but hanging
        o.location = (x - o.location.x, y + o.location.y, z - o.location.z)
        o.rotation_mode = "XYZ"
        o.rotation_euler = (o.rotation_euler.x, math.pi, -o.rotation_euler.z)
        out.append(o)
    return out


def earth_wall(x, y, z, p, rng):
    """Cut through the ground: soil layers, stones, roots, bones, old pipes, icicles towards the bottom. "w" x "h", foot at z."""
    w, h = p.get("w", 60.0), p.get("h", 100.0)
    g, r = Geo(), random.Random(12)
    nx, nz = int(w / 2.2), int(h / 2.2)
    cols = [(.40, .50, .60), (.24, .23, .26), (.30, .24, .20), (.42, .25, .12), (.34, .18, .08), (.25, .13, .06)]
    V = [[((i / nx - .5) * w, r.uniform(-.8, .8) + 1.2 * math.sin(i * .5 + j * .13), j / nz * h + r.uniform(-.4, .4)) for i in range(nx + 1)] for j in range(nz + 1)]
    for q in range(len(cols)):
        v, f = [], []
        for j in range(nz):
            for i in range(nx):
                if min(len(cols) - 1, max(0, int((j / nz + .02 * math.sin(i * .6)) * len(cols)))) == q:
                    b = len(v)
                    v += [V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]]
                    f += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
        if f:
            g.add(v, f, mat(cols[q], "cloth"), flat=True)
    for k in range(230):
        s = r.uniform(.3, 1.6)
        g.ball(s, (r.uniform(-w / 2, w / 2), -.3, r.uniform(0, h)), mat(r.choice([(.36, .34, .33), (.48, .43, .37), (.26, .25, .28)]), "cloth"), scale=(1.2, .8, .85), r=(0, r.uniform(0, 3), 0), seg=8)
    for k in range(46):   # roots, thick at the top
        x0, z0, L = r.uniform(-w / 2, w / 2), r.uniform(h * .45, h), r.uniform(6, 22)
        pts, xx = [], x0
        for j in range(9):
            xx += r.uniform(-1.1, 1.1)
            pts.append((xx, -1.0 - .5 * math.sin(j), z0 - L * j / 8))
        g.tube(pts, [.42 * (1 - j / 9.5) for j in range(9)], mat((.40, .25, .13), "wood"), seg=7)
    for zz, c in ((h * .72, (.42, .20, .09)), (h * .5, (.25, .34, .30))):   # old water pipes
        g.cyl(.8, w, (0, -1.0, zz), mat(c, "metal"), r=(0, 1.5708, 0), seg=18)
        for k in range(int(w / 9)):
            g.cyl(1.05, .7, (-w / 2 + 4 + k * 9, -1.0, zz), mat(dark(c, .7), "metal"), r=(0, 1.5708, 0), seg=18)
    bone = mat((.80, .76, .64))
    for bx, bz in ((-7.5, h * .60), (8, h * .42)):   # a fossil fish
        g.tube([(bx + q * .8, -1.5, bz + .25 * math.sin(q * .7)) for q in range(9)], .16, bone, seg=7)
        for q in range(1, 8):
            for s in (-1, 1):
                g.tube([(bx + q * .8, -1.5, bz), (bx + q * .8 - .5, -1.6, bz + s * (1.6 - .16 * q))], .08, bone, seg=5)
        g.ball(.8, (bx - .7, -1.4, bz), bone, scale=(1.1, .5, .9), seg=12)
        g.ball(.2, (bx - .9, -1.85, bz + .2), mat(BLACK), seg=8)
    for k in range(90):
        _icicle(g, r.uniform(-w / 2, w / 2), -1.3, r.uniform(2, h * .33), r.uniform(1.0, 4.5), r.uniform(.15, .4))
    return [put(g, "earthwall", (x, y, z))]


def iron_bar(x, y, z, p, rng):
    """Rusty iron bar, "len" long, lying along x at z (turn it with rot)."""
    g, L = Geo(), p.get("len", 5.6)
    g.cyl(.17, L, (0, 0, 0), mat((.26, .12, .07), "metal"), r=(0, 1.5708, 0), seg=10)
    for s in (-1, 1):
        g.cyl(.24, .35, (s * L / 2, 0, 0), mat((.16, .09, .06), "metal"), r=(0, 1.5708, 0), seg=10)
    return [put(g, "ironbar", (x, y, z))]


def odd_lamp(x, y, z, p, rng):
    """One of Pip's lamps, standing at z: "k" 0 shade, 1 lava, 2 moon, 3 mushroom, 4 jar of stars, 5 desk lamp; "power" = real light."""
    k, g = int(p.get("k", 0)) % 6, Geo()
    c = p.get("color", [(.90, .55, .20), (.85, .15, .35), (.95, .85, .55), (.85, .20, .12), (.95, .75, .25), (.15, .50, .65)][k])
    gl, br = mat(light(c, .10), glow=1.0), mat(BRASS, "metal")
    if k == 0:
        g.cyl(.5, .14, (0, 0, .07), br, seg=20)
        g.ball(.36, (0, 0, .5), mat(dark(c, .7)), scale=(1, 1, 1.2), seg=16)
        g.cyl(.07, .7, (0, 0, 1.1), br, seg=8)
        g.zloft([(1.2, .88, .88), (2.2, .5, .5)], gl, e=2, seg=26)
        g.torus(.88, .04, (0, 0, 1.2), mat(WHITE), seg=26)
    elif k == 1:
        g.zloft([(0, .5, .5), (.6, .26, .26)], mat(STEEL, "metal"), e=2, seg=20)
        g.zloft([(.6, .28, .28), (1.1, .42, .42), (2.1, .2, .2)], mat(c, glow=.8), e=2, seg=20)
        for q in range(4):
            g.ball(.15 - .02 * q, (.1 * (-1) ** q, -.27 + .03 * q, .95 + q * .28), mat((1, .75, .2), glow=3), seg=10)
        g.zloft([(2.1, .22, .22), (2.45, .12, .12)], mat(STEEL, "metal"), e=2, seg=18)
    elif k == 2:
        g.cyl(.45, .16, (0, 0, .08), mat(WOOD, "wood"), seg=20)
        g.torus(.62, .24, (0, 0, .98), gl, r=(1.5708, .6, 0), arc=(40, 320), seg=26)
        g.ball(.1, (.35, 0, 1.25), mat((1, .95, .7), glow=5), seg=8)
    elif k == 3:
        g.zloft([(0, .30, .30), (.5, .2, .2), (1.0, .24, .24)], mat((.9, .88, .8)), e=2, seg=18)
        g.zloft([(.9, .82, .82), (1.15, .74, .74), (1.5, .35, .35), (1.56, .05, .05)], gl, e=2, seg=24)
        for q in range(7):
            g.ball(.11, (.6 * math.cos(q * .9), .6 * math.sin(q * .9), 1.25), mat(WHITE, glow=.8), seg=8)
    elif k == 4:
        g.zloft([(0, .45, .45), (.1, .5, .5), (1.2, .5, .5), (1.35, .36, .36)], mat((.7, .85, .9), "glass"), e=2.4, seg=22)
        g.cyl(.4, .2, (0, 0, 1.45), mat((.45, .28, .12), "wood"), seg=20)
        for q in range(14):
            g.ball(.075, (.3 * math.cos(q * 2.4), .3 * math.sin(q * 2.4), .15 + q * .075), mat((1, .85, .35), glow=8), seg=7)
    else:
        g.cyl(.5, .14, (0, 0, .07), mat(c, "metal"), seg=20)
        g.tube([(0, 0, .1), (-.35, 0, 1.0), (.1, 0, 1.75)], .06, mat(STEEL, "metal"), seg=8)
        g.zloft([(-.45, .46, .46), (.2, .16, .16)], mat(c, "metal"), at=(.3, 0, 1.75), r=(0, -.6, 0), e=2, seg=20)
        g.ball(.26, (.42, 0, 1.55), mat((1, .9, .6), glow=6), seg=12)
    out = [put(g, "oddlamp", (x, y, z), 0, p.get("scale", 1.0))]
    if p.get("power"):
        out.append(_light((x, y - .7, z + 1.8), p["power"], light(c, .3)))
    return out


def deck_chair(x, y, z, p, rng):
    """Striped beach lounger, 6.6 long: feet towards -y, seat 1.2 high, back raised towards +y."""
    g, wd = Geo(), mat((.62, .42, .22), "wood")
    c = p.get("color", (.80, .08, .06))
    cl = mat(c, "cloth")
    for s in (-1, 1):
        g.rbox((.2, 4.2, .2), (s * 1.25, -1.2, 1.0), wd, .04)
        for yy in (-3.0, .6):
            g.rbox((.2, .2, 1.0), (s * 1.25, yy, .5), wd, .04)
        _bar(g, (s * 1.25, .7, 1.0), (s * 1.25, 2.6, 2.9), .2, wd)
    for k in range(9):
        g.rbox((2.3, .44, .1), (0, -3.05 + k * .45, 1.13), cl if k % 2 else mat(WHITE, "cloth"), .03)
    for k in range(6):
        t = (k + .5) / 6
        g.rbox((2.3, .44, .1), (0, .72 + 1.85 * t, 1.1 + 1.85 * t), cl if k % 2 else mat(WHITE, "cloth"), .03, r=(.785, 0, 0))
    g.rbox((1.7, .9, .35), (0, 2.25, 2.9), mat(WHITE, "cloth"), .16, r=(.785, 0, 0))
    return [put(g, "deckchair", (x, y, z))]


def parasol(x, y, z, p, rng):
    g, c = Geo(), p.get("color", (.90, .55, .05))
    g.cyl(.9, .4, (0, 0, .2), mat((.5, .48, .45), "brick"), seg=20)
    g.cyl(.12, 8.6, (0, 0, 4.4), mat(WHITE), seg=10)
    n = 8
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        m = mat(c if k % 2 else WHITE, "cloth")
        for z0, r0, z1, r1 in ((8.7, .02, 8.2, 2.0), (8.2, 2.0, 7.2, 3.8)):
            v = [(r0 * math.cos(a0), r0 * math.sin(a0), z0), (r1 * math.cos(a0), r1 * math.sin(a0), z1), (r1 * math.cos(a1), r1 * math.sin(a1), z1), (r0 * math.cos(a1), r0 * math.sin(a1), z0)]
            g.add(v, [(0, 1, 2, 3)], m, flat=True)
        am = (a0 + a1) / 2
        g.box((.05, 2.9, .5), (3.55 * math.cos(am), 3.55 * math.sin(am), 7.0), m, r=(0, 0, am))
    g.ball(.2, (0, 0, 8.8), mat(GOLD, "metal"), seg=10)
    return [put(g, "parasol", (x, y, z))]


def soccer_ball(x, y, z, p, rng):
    g = Geo()
    g.ball(.62, (0, 0, .62), mat(WHITE, "leather"), seg=22)
    f = (1 + 5 ** .5) / 2
    for v in [(0, a, b * f) for a in (-1, 1) for b in (-1, 1)] + [(a, b * f, 0) for a in (-1, 1) for b in (-1, 1)] + [(b * f, 0, a) for a in (-1, 1) for b in (-1, 1)]:
        d = np.array(v) / np.linalg.norm(v)
        g.ball(.19, tuple(d * .53 + np.array((0, 0, .62))), mat(BLACK, "leather"), seg=8)
    return [put(g, "ball", (x, y, z))]


def star_field(x, y, z, p, rng):
    """Stars all around (and below) at distance "r": for places that float in space."""
    g, r, R = Geo(), random.Random(p.get("seed", 1)), p.get("r", 190.0)
    for k in range(int(p.get("count", 170))):
        a, e = r.uniform(0, math.pi), math.asin(r.uniform(-1, 1))
        s = r.choice((.22, .3, .3, .5))
        g.ball(s, (R * math.cos(a) * math.cos(e), R * math.sin(a) * math.cos(e), R * math.sin(e)), mat(r.choice([(1, 1, .92), (.75, .85, 1), (1, .85, .6)]), glow=3.5), seg=5)
    return [W._ghost(put(g, "beam", (x, y, z)))]


def ice_block(x, y, z, p, rng):
    """Heap of blue ice slabs, "size"."""
    g, r, s = Geo(), random.Random(repr((round(y, 1), p.get("size", 1)))), p.get("size", 1.0)
    for k in range(5):
        g.rbox((r.uniform(.8, 1.8) * s, r.uniform(.8, 1.6) * s, r.uniform(.5, 1.4) * s), (r.uniform(-1, 1) * s, r.uniform(-.7, .7) * s, .4 * s + .2 * k * s),
               mat(light(ICE, .1 * k), "leather"), .08 * s, r=(r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(0, 3)))
    g.ball(1.0 * s, (0, 0, 1.45 * s), mat(SNOW, "cloth"), scale=(1.2, 1, .4), seg=12)
    return [put(g, "iceblock", (x, y, z))]


def text_board(x, y, z, p, rng):
    """Painted wooden board on a wall or beam, centre z: "text" (\\n = new line), "w", "h", "size", "color" = letters."""
    import sets
    w, h, g = p.get("w", 5.0), p.get("h", 2.4), Geo()
    lines = str(p.get("text", "")).split("\n")
    n = max(2, round(h / .8))
    for k in range(n):
        g.rbox((w, .22, h / n - .04), (0, 0, -h / 2 + (k + .5) * h / n), mat(tuple(c * (.9 + .15 * (k % 2)) for c in p.get("board", (.52, .33, .16))), "wood"), .04)
    for sx in (-1, 1):
        g.box((.25, .1, h + .1), (sx * (w / 2 - .4), .14, 0), mat(DWOOD, "wood"))
        for sz in (-1, 1):
            g.ball(.08, (sx * (w / 2 - .35), -.12, sz * (h / 2 - .3)), mat(IRON, "metal"), seg=8)
    out = [put(g, "board", (x, y, z))]
    s = p.get("size", .8)
    for i, t in enumerate(lines):
        out.append(sets._text("boardtext", t, (x, y - .16, z + ((len(lines) - 1) / 2 - i) * s * 1.15), s, tuple(p.get("color", (.95, .90, .75))) + (1,), emit=p.get("strength", .25)))
    return out


PIECES = {"earth_slab": earth_slab, "sun_tower": sun_tower, "capstan": capstan, "sun_ball": sun_ball, "sun_rope": sun_rope, "rope_knots": rope_knots,
          "under_town": under_town, "earth_wall": earth_wall, "iron_bar": iron_bar, "odd_lamp": odd_lamp, "deck_chair": deck_chair, "parasol": parasol,
          "soccer_ball": soccer_ball, "star_field": star_field, "ice_block": ice_block, "text_board": text_board}


def _h_ice_cream(g):
    g.zloft([(-1.0, .03, .03), (-.2, .30, .30)], mat((.72, .45, .18), "knit"), at=(0, -.1, .1), e=2, seg=14)
    for k, c in enumerate(((.90, .55, .62), (.93, .88, .72), (.42, .22, .12))):
        g.ball(.33 - .03 * k, (0, -.1, .12 + k * .36), mat(c, "cloth"), seg=14)
    g.ball(.09, (0, -.1, 1.22), mat((.75, .02, .04)), seg=8)


def _h_cupcake(g, lit=True):
    g.zloft([(-.5, .30, .30), (0, .42, .42)], mat((.75, .20, .35), "stripes"), at=(0, -.15, 0), e=2, seg=18)
    for k in range(3):
        g.torus(.30 - .10 * k, .15, (0, -.15, .08 + k * .16), mat((.95, .85, .80) if lit else (.72, .84, .95)), seg=18)
    g.cyl(.05, .6, (0, -.15, .75), mat((.2, .5, .85)), seg=8)
    if lit:
        g.zloft([(1.05, .05, .05), (1.16, .08, .08), (1.4, .01, .01)], mat((1, .6, .15), glow=8), at=(0, -.15, 0), e=2, seg=10)
    else:
        _icicle(g, .05, -.42, .1, .5, .07)


P.HELD.update({"ice_cream": _h_ice_cream, "cupcake": _h_cupcake, "cupcake_frozen": lambda g: _h_cupcake(g, False), "lantern_up": W2._up(W._h_lantern)})


# ================================================================ ep29: the fog that calls names
def _fog_mat(name, col, strength, alpha, top, half, scale=.07):
    """Fog sheet: thick at the foot, thinning out towards height `top`, cloudy edges."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = lambda t: nt.nodes.new(t)
    out, mx, tr, em, tc, sep, no, rp, mr, mu, ma = (N(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeTexCoord",
        "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath"))
    em.inputs[0].default_value, em.inputs[1].default_value = tuple(col) + (1,), strength
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 4
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
    for k, v in (("From Min", .32), ("From Max", .66), ("To Min", .35), ("To Max", 1.0)):
        rp.inputs[k].default_value = v
    nt.links.new(no.outputs["Fac"], rp.inputs["Value"])
    for k, v in (("From Min", 0.0), ("From Max", top), ("To Min", 1.0), ("To Max", 0.0)):
        mr.inputs[k].default_value = v
    mr.interpolation_type = "SMOOTHSTEP"
    nt.links.new(sep.outputs[2], mr.inputs["Value"])
    mu.operation = ma.operation = "MULTIPLY"
    nt.links.new(rp.outputs[0], mu.inputs[0])
    nt.links.new(mr.outputs[0], mu.inputs[1])
    nt.links.new(mu.outputs[0], ma.inputs[0])
    ma.inputs[1].default_value = alpha
    ab, ed, mm = N("ShaderNodeMath"), N("ShaderNodeMapRange"), N("ShaderNodeMath")   # soft left and right edges
    ab.operation, mm.operation, ed.interpolation_type = "ABSOLUTE", "MULTIPLY", "SMOOTHSTEP"
    for k, v in (("From Min", half * .55), ("From Max", half), ("To Min", 1.0), ("To Max", 0.0)):
        ed.inputs[k].default_value = v
    nt.links.new(sep.outputs[0], ab.inputs[0])
    nt.links.new(ab.outputs[0], ed.inputs["Value"])
    nt.links.new(ma.outputs[0], mm.inputs[0])
    nt.links.new(ed.outputs[0], mm.inputs[1])
    nt.links.new(mm.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    return m


FOG = (.60, .70, .80)


def fog_sheet(x, y, z, p, rng):
    """Upright veil of fog facing the camera: "w", "h" (fades out at the top), "alpha", "strength"; z = its foot."""
    w, h, al, st = p.get("w", 160.0), p.get("h", 22.0), p.get("alpha", .6), p.get("strength", .8)
    g, c = Geo(), tuple(p.get("color", FOG))
    g.add([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)], _fog_mat(f"fog{al}{h}{w}{st}{c}", c, st, al, h, w / 2))
    return [W._ghost(put(g, "beam", (x + 0, y, z)))]


def fog_puffs(x, y, z, p, rng):
    """Low rolling fog: soft flat clouds on an area "w" x "d", "count", "s" = size, "alpha"."""
    g, r = Geo(), random.Random(p.get("seed", 2))
    m = W._light_mat(f"puff{p.get('alpha', .5)}{p.get('strength', .5)}", tuple(p.get("color", FOG)), p.get("strength", .5), p.get("alpha", .5))
    w, d, s = p.get("w", 60.0), p.get("d", 20.0), p.get("s", 5.0)
    for k in range(int(p.get("count", 14))):
        q = s * r.uniform(.7, 1.3)
        g.ball(q, (r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), q * r.uniform(-.05, .22)), m, scale=(r.uniform(1.3, 2.2), 1.1, .5), seg=20)
    return [W._ghost(put(g, "beam", (x, y, z)))]


def lighthouse(x, y, z, p, rng):
    """Red and white lighthouse on a stone foot, "h" to the gallery, door towards -y, lantern room with a big lamp ("on")."""
    h, on = p.get("h", 40.0), p.get("on", True)
    c = tuple(p.get("color", (.72, .05, .05)))

    def make():
        g = Geo()
        r0, r1 = 5.6, 3.5
        g.cyl(7.2, 2.0, (0, 0, 1.0), mat((.38, .37, .36), "brick"), seg=36, edge=.2)
        n = 5
        for k in range(n):
            a, b = 2 + (h - 2) * k / n, 2 + (h - 2) * (k + 1) / n
            ra, rb = r0 + (r1 - r0) * k / n, r0 + (r1 - r0) * (k + 1) / n
            g.zloft([(a, ra, ra), (b, rb, rb)], mat(c if k % 2 else (.86, .85, .80), "cloth"), e=2, seg=40)
            g.torus(rb + .03, .12, (0, 0, b), mat((.70, .69, .65)), seg=40)
        P.door(g, 0, -r0 - .25, 2.0, (.12, .22, .34), frame=WHITE, w=3.0, h=5.8, lit=True)
        g.rbox((4.6, 2.2, 1.0), (0, -7.4, .5), mat((.42, .41, .40), "brick"), .08)
        g.rbox((4.2, 1.6, 2.0), (0, -6.6, 1.0), mat((.42, .41, .40), "brick"), .08)
        for k in range(3):   # round windows up the shaft
            zz = 12 + k * (h - 14) / 3
            rr = r0 + (r1 - r0) * (zz - 2) / (h - 2)
            g.cyl(.85, .5, (0, -rr + .05, zz), mat((1, .75, .38), glow=2.4), r=UP, seg=22)
            g.torus(.9, .17, (0, -rr - .2, zz), mat(BRASS, "metal"), r=UP, seg=24)
        ir = mat((.07, .08, .09), "metal")
        g.cyl(5.0, .5, (0, 0, h + .2), ir, seg=40)   # gallery
        for k in range(20):
            a = 2 * math.pi * k / 20
            g.cyl(.07, 2.2, (4.75 * math.cos(a), 4.75 * math.sin(a), h + 1.5), ir, seg=6)
        for q in (1.5, 2.6):
            g.torus(4.75, .08, (0, 0, h + q), ir, seg=44)
        g.cyl(3.1, 1.4, (0, 0, h + 1.1), mat((.86, .85, .80)), seg=32)
        for k in range(10):
            a = 2 * math.pi * k / 10
            g.cyl(.12, 4.4, (3.0 * math.cos(a), 3.0 * math.sin(a), h + 3.9), ir, seg=8)
        g.torus(3.0, .1, (0, 0, h + 3.9), ir, seg=36)
        g.zloft([(h + 1.8, .9, .9), (h + 2.6, 1.5, 1.5), (h + 4.6, 1.5, 1.5), (h + 5.4, .9, .9)], mat((1, .86, .52), glow=6) if on else mat((.45, .50, .52), "leather"), e=2, seg=24)
        g.zloft([(h + 6.0, 3.7, 3.7), (h + 6.4, 3.5, 3.5), (h + 8.6, .8, .8), (h + 9.0, .3, .3)], mat(c, "metal"), e=2, seg=36)
        g.ball(.5, (0, 0, h + 9.3), mat(BRASS, "metal"), seg=12)
        g.cyl(.06, 2.6, (0, 0, h + 10.6), ir, seg=6)
        return g
    o = [put(shared(("lighthouse", h, on, c), make), "lighthouse", (x, y, z))]
    if on:
        o.append(_light((x, y - 5.0, z + h + 4), p.get("power", 6000), (1, .82, .5), 1.0))
    return o


def light_beams(x, y, z, p, rng):
    """The two turning beams of a lighthouse lamp at z, "len" long; use "spin" axis z."""
    g, L = Geo(), p.get("len", 120.0)
    m = W._light_mat(f"lbeam{p.get('alpha', .22)}", (1.0, .90, .66), 1.0, p.get("alpha", .22))
    Y, Z = np.array([0, 1., 0]), np.array([0, 0, 1.])
    for s in (-1, 1):
        g.rings([((s * (1.5 + L * t), 0, 0), Y * s, Z, 1.0 + L * .085 * t, 1.0 + L * .085 * t) for t in (0, .2, .45, .7, 1)], m, e=2, seg=30, cap=False)
    return [W._ghost(put(g, "beam", (x, y, z)))]


def round_wall(x, y, z, p, rng):
    """Inside of a lighthouse: curved white masonry (radius "r", "h" high) open towards the camera, planks, a small window."""
    R, h, g, r = p.get("r", 9.0), p.get("h", 22.0), Geo(), random.Random(4)
    n = 26
    a0, a1 = math.radians(-22), math.radians(202)
    rows = int(h / 1.25)
    ms = [mat(tuple(c * q for c in p.get("color", (.66, .66, .62))), "cloth") for q in (.86, .95, 1.0, 1.06)]
    for j in range(rows):
        for i in range(n):
            a = a0 + (a1 - a0) * (i + .5 + .5 * (j % 2)) / n
            if a > a1:
                continue
            w = R * (a1 - a0) / n
            g.rbox((w - .06, .8, 1.2), ((R + .4) * math.cos(a), (R + .4) * math.sin(a), (j + .5) * 1.25), r.choice(ms), .1, r=(0, 0, a - math.pi / 2), seg=1)
    g.rings([((0, 0, q), np.array([1., 0, 0]), np.array([0, 1., 0]), R + .9, R + .9) for q in (0, h)], mat((.40, .39, .37), "cloth"), e=2, seg=60, cap=False)
    for k in range(int(2 * R / .9)):
        xx = -R + .45 + k * .9
        d = math.sqrt(max(.1, R * R - xx * xx))
        g.rbox((.86, d + 9, .3), (xx, (d - 9) / 2, -.15), mat(tuple(c * r.uniform(.8, 1.15) for c in (.36, .23, .13)), "wood"), .03, seg=1)
    if p.get("window", True):
        a = math.radians(p.get("wa", 138))
        c, s = math.cos(a), math.sin(a)
        g.cyl(1.35, .5, ((R - .1) * c, (R - .1) * s, 8.4), mat((.35, .45, .60), glow=.8), r=(1.5708, 0, a - math.pi / 2), seg=26)
        g.torus(1.4, .25, ((R - .3) * c, (R - .3) * s, 8.4), mat(BRASS, "metal"), r=(1.5708, 0, a - math.pi / 2), seg=28)
        for q in (0, 1.5708):
            g.box((.12, .12, 2.6), ((R - .35) * c, (R - .35) * s, 8.4), mat(BRASS, "metal"), r=(0, q, a - math.pi / 2))
    return [put(g, "roundwall", (x, y, z))]


def lock_door(x, y, z, p, rng):
    """Heavy plank door with iron bands and a big lock, 4 x 7, frame included; "open": degrees."""
    out, fr = [], Geo()
    st = mat((.44, .42, .40), "brick")
    for s in (-1, 1):
        fr.rbox((.8, 1.2, 7.6), (s * 2.5, 0, 3.8), st, .1)
    fr.rbox((5.8, 1.2, .9), (0, 0, 7.6), st, .1)
    fr.rbox((5.2, 1.6, .3), (0, -.1, .12), st, .06)
    if not p.get("open"):
        fr.box((4.4, .1, 7.2), (0, .5, 3.6), mat((.02, .02, .025)))
    out.append(put(fr, "doorframe", (x, y, z)))
    g = Geo()
    for k in range(5):
        g.rbox((.82, .4, 7.0), (.42 + k * .83, 0, 3.7), mat(tuple(c * (.85 + .12 * (k % 3)) for c in (.33, .19, .09)), "wood"), .05)
    ir = mat(IRON, "metal")
    for q in (1.4, 3.7, 6.0):
        g.rbox((4.1, .12, .42), (2.05, -.24, q), ir, .03)
        for k in range(6):
            g.ball(.1, (.3 + k * .7, -.3, q), mat(STEEL, "metal"), seg=8)
    g.rbox((.95, .2, 1.3), (3.5, -.3, 3.5), mat((.30, .20, .08), "metal"), .06)
    g.cyl(.14, .08, (3.5, -.42, 3.62), mat(BLACK), r=UP, seg=12)
    g.box((.12, .08, .34), (3.5, -.42, 3.42), mat(BLACK))
    g.torus(.34, .07, (3.0, -.45, 4.5), ir, r=UP, seg=18)
    o = put(g, "lockdoor", (x - 2.1, y, z), -math.radians(p.get("open", 0)))
    out.append(o)
    return out


def big_key(x, y, z, p, rng):
    """Old iron key, about 1.6 x "scale" long, bit down, centre at z, seen from the front."""
    g = Geo()
    _key_geo(g, (0, 0, 0), mat(tuple(p.get("color", (.16, .15, .15))), "metal"))
    return [put(g, "bigkey", (x, y, z), 0, p.get("scale", 1.0))]


def _key_geo(g, at, m, s=1.0):
    x, y, z = at
    g.torus(.30 * s, .085 * s, (x, y, z + .62 * s), m, r=UP, seg=24)
    g.torus(.13 * s, .05 * s, (x, y, z + .62 * s), m, r=UP, seg=16)
    g.cyl(.15 * s, .16 * s, (x, y, z + .27 * s), m, seg=14)
    g.cyl(.085 * s, 1.15 * s, (x, y, z - .30 * s), m, seg=12)
    for q, w in ((-.55, .34), (-.78, .42)):
        g.rbox((w * s, .11 * s, .17 * s), (x + (.08 + w / 2) * s, y, z + q * s), m, .02 * s)


def lamp_room(x, y, z, p, rng):
    """Glass room on top of the lighthouse: round deck r = 8, iron posts, panes, a man-high lens lamp in the middle at y + 3."""
    g, ir, br = Geo(), mat((.10, .13, .14), "metal"), mat(BRASS, "metal")
    r = random.Random(3)
    for k in range(20):
        xx = -8.1 + k * .85
        d = math.sqrt(max(.2, 72 - xx * xx))
        g.rbox((.8, 2 * d, .3), (xx, 0, -.15), mat(tuple(c * r.uniform(.8, 1.15) for c in (.40, .26, .15)), "wood"), .03, seg=1)
    A = [math.radians(-14 + k * 26) for k in range(9)]
    for a in A:
        g.cyl(.17, 9.4, (8.3 * math.cos(a), 8.3 * math.sin(a), 4.7), ir, seg=10)
    for zz, q in ((.6, .24), (2.3, .16), (9.3, .3)):
        g.torus(8.3, q, (0, 0, zz), ir, seg=60, arc=(-14, 194))
    for a, b in zip(A, A[1:]):   # wooden parapet and thin glazing bars
        m = (a + b) / 2
        g.rbox((3.8, .25, 2.2), (8.2 * math.cos(m), 8.2 * math.sin(m), 1.1), mat((.72, .72, .68), "wood"), .05, r=(0, 0, m - math.pi / 2))
        g.cyl(.05, 7, (8.25 * math.cos(m), 8.25 * math.sin(m), 5.8), ir, seg=6)
    for k in range(16):   # roof ribs
        a = 2 * math.pi * k / 16
        g.tube([(8.6 * math.cos(a), 8.6 * math.sin(a), 9.4), (4 * math.cos(a), 4 * math.sin(a), 11.6), (.4 * math.cos(a), .4 * math.sin(a), 12.4)], .13, ir, seg=7)
    g.zloft([(9.5, 8.7, 8.7), (11.8, 4.1, 4.1), (12.6, .3, .3)], mat((.42, .07, .06), "metal"), e=2, seg=44, cap=False)
    # the lens: brass cage with glass rings
    y0 = 3.2
    g.cyl(1.7, .5, (0, y0, .25), br, seg=30)
    g.cyl(1.0, 1.8, (0, y0, 1.3), mat((.14, .24, .26), "metal"), seg=26)
    g.cyl(1.8, .3, (0, y0, 2.3), br, seg=30)
    lit = p.get("on", True)
    gl = mat((1.0, .80, .42), glow=2.2) if lit else mat((.42, .62, .66), "leather")
    for k in range(9):
        q = 1.55 - .055 * (k - 4) ** 2
        g.torus(q, .20, (0, y0, 2.75 + k * .42), gl, seg=32)
    g.cyl(.55, 3.4, (0, y0, 4.4), mat((1, .92, .7), glow=7) if lit else mat((.80, .82, .80)), seg=16)
    for k in range(6):
        a = 2 * math.pi * k / 6
        g.cyl(.08, 4.0, (1.78 * math.cos(a), y0 + 1.78 * math.sin(a), 4.4), br, seg=8)
    g.zloft([(6.4, 1.85, 1.85), (6.7, 1.7, 1.7), (7.3, .5, .5)], br, at=(0, y0, 0), e=2, seg=30)
    out = [put(g, "lamproom", (x, y, z))]
    if lit:
        out.append(_light((x, y + y0 - 2.4, z + 5.6), p.get("power", 700), (1, .82, .5), .6))
    return out


def ferry_wreck(x, y, z, p, rng):
    """Bow of the lost ferry, sticking out of the water at an angle, rust and portholes, name on the side; z = water line."""
    import sets
    g, w, rs, bl = Geo(), mat((.74, .75, .72), "cloth"), mat((.34, .14, .06), "cloth"), mat((.05, .16, .34), "cloth")
    prof = [(-6, 5.6, 8.6), (2, 5.4, 8.2), (8, 4.9, 7.2), (13, 3.9, 5.6), (17, 2.6, 3.8), (20, 1.2, 1.9), (21.5, .15, .5)]   # height, half width, depth of the keel
    n = 14
    DECK = 2.6
    def ring(q, o=0.0):
        a, b = (np.interp(q, [v[0] for v in prof], [v[k] for v in prof]) for k in (1, 2))
        return [(DECK - (DECK + b + o) * math.sin(math.pi * k / n) ** .75, -(a + o) * math.cos(math.pi * k / n), q) for k in range(n + 1)]
    def band(qs, m, o=0.0):
        v = [c for q in qs for c in ring(q, o)]
        f = [(i * (n + 1) + k, i * (n + 1) + k + 1, (i + 1) * (n + 1) + k + 1, (i + 1) * (n + 1) + k) for i in range(len(qs) - 1) for k in range(n)]
        g.add(v, f, m)
    band([q for q, *_ in prof], w)
    band((-6, -2, 1.2), rs, .06)
    band((8.6, 9.4, 10.0), bl, .06)
    for (q0, a0, _), (q1, a1, _) in zip(prof, prof[1:]):   # planked deck
        v = [(DECK, -a0, q0), (DECK, a0, q0), (DECK, a1, q1), (DECK, -a1, q1)]
        g.add(v, [(0, 1, 2, 3)], mat((.36, .22, .12), "wood"))
    for s in (-1, 1):   # bulwark and railing along the deck
        g.tube([(DECK + .15, s * a, q) for q, a, _ in prof], .22, w, seg=8)
        g.tube([(DECK + 1.5, s * a, q) for q, a, _ in prof[:-1]], .09, w, seg=6)
        for q, a, _ in prof[:-1]:
            g.cyl(.08, 1.4, (DECK + .8, s * a, q), w, r=(0, 1.5708, 0), seg=6)
    g.cyl(.8, 2.2, (DECK + 1.1, 0, 12), mat((.10, .10, .11), "metal"), r=(0, 1.5708, 0), seg=16)   # winch
    side = lambda q: math.atan2(np.interp(q, [v[0] for v in prof], [v[1] for v in prof]) * .75, DECK + 2.4)
    r = random.Random(4)
    pts = lambda q, k: ring(q, .05)[k]
    for k in range(24):
        i, q = r.randint(1, 5), r.choice((r.uniform(2, 4.8), r.uniform(10.5, 16)))
        g.tube([pts(q, i), pts(q - r.uniform(.6, 2.6), i)], .13, rs, seg=5)
    for q in (3.2, 11.6, 13.6):
        c = pts(q, 2)
        a = side(q)
        g.cyl(.55, .3, c, mat((.03, .05, .07), "leather"), r=(1.5708, 0, -a * .5), seg=18)
        g.torus(.58, .11, c, mat(BRASS, "metal"), r=(1.5708, 0, -a * .5), seg=18)
    o = put(g, "wreck", (x, y, z))
    for k, c in enumerate("MARIGOLD"):   # painted on the curved side, letter by letter
        t = sets._text("wreckname", c, (0, 0, 0), 1.15, (.05, .10, .28, 1), emit=.1)
        t.parent = o
        cx = -5.0 + k * .98
        c1 = ring(6.2, .3)
        yy = float(np.interp(-cx, [-v[0] for v in c1[:n // 2 + 1]], [v[1] for v in c1[:n // 2 + 1]]))
        x2 = cx + .4
        y2 = float(np.interp(-x2, [-v[0] for v in c1[:n // 2 + 1]], [v[1] for v in c1[:n // 2 + 1]]))
        t.location, t.rotation_euler = (cx, yy - .06, 6.2), (1.5708, 0, math.atan2(y2 - yy, .4))
    o.rotation_euler = (-.10, .42, p.get("yaw", 0))
    return [o]


def _list_image(names, scale=1):
    from PIL import Image, ImageDraw
    W_, H_ = 700, 940
    im = Image.new("RGB", (W_, H_), (226, 206, 158))
    d, r = ImageDraw.Draw(im), random.Random(2)
    for k in range(26):
        cx, cy, s = r.uniform(0, W_), r.uniform(0, H_), r.uniform(20, 120)
        d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=tuple(int(c * r.uniform(.94, 1.03)) for c in (222, 200, 150)))
    ink = (48, 34, 30)
    d.rectangle((24, 24, W_ - 25, H_ - 25), outline=ink, width=5)
    d.text((W_ / 2, 92), "FERRY MARIGOLD", font=W2._font(68), fill=ink, anchor="mm")
    d.text((W_ / 2, 152), "PASSENGERS: 40", font=W2._font(38), fill=ink, anchor="mm")
    d.line((60, 190, W_ - 60, 190), fill=ink, width=4)
    n = len(names)
    st = (H_ - 250) / n
    for k, t in enumerate(names):
        yy = 225 + (k + .5) * st
        hi = t in ("BENNY", "CAPTAIN MOSS", "JUNO", "MILO")
        d.text((84, yy), f"{40 - n + k + 1}", font=W2._font(34), fill=(120, 96, 70), anchor="lm")
        d.text((165, yy), t, font=W2._font(62 if hi else 46), fill=(150, 20, 20) if hi else ink, anchor="lm")
        d.line((60, yy + st / 2, W_ - 60, yy + st / 2), fill=(170, 146, 104), width=2)
    return im


def list_paper(x, y, z, p, rng):
    """The passenger list as a sheet facing the camera, "w" wide, centre z; "names" (top to bottom)."""
    w = p.get("w", 3.0)
    im = _list_image(p.get("names", ["ODETTE", "BENNY", "CAPTAIN MOSS", "ANNA", "JUNO", "MILO"]))
    g = Geo()
    g.rbox((w, .04, w * 940 / 700), (0, .04, 0), mat(PAPER, "cloth"), .01)
    return [put(g, "listback", (x, y, z)), W2._picture("list" + str(p.get("w", 3.0)), im, w, w * 940 / 700, (x, y, z), glow=.12)]


def missing_wall(x, y, z, p, rng):
    """Board wall full of MISSING posters with faces, "cols" x "rows", each poster 3 x 4; "named": {"row,col": [name, who, found]},
    all others carry a red FOUND stamp. z = foot."""
    from PIL import Image, ImageDraw
    import characters
    import faces
    nc, nr, c = int(p.get("cols", 8)), int(p.get("rows", 4)), 260
    pw, ph = 3.1, 4.15
    big = Image.new("RGBA", (nc * c, int(nr * c * ph / pw)), (0, 0, 0, 0))
    r, names = random.Random(9), list(P.NAMES)
    old, faces.S = faces.S, 2 * c
    ch = c * ph / pw
    for j in range(nr):
        for i in range(nc):
            nm = (p.get("named") or {}).get(f"{j},{i}")
            spec = characters.CHARACTERS[nm[1]] if nm else figure_random(j * 17 + i * 5 + 3)
            found = nm[2] if nm else True
            look = figure_look(spec)
            f = faces.draw(look, "smile", "closed").resize((int(c * .56),) * 2, Image.LANCZOS)
            po = Image.new("RGBA", (int(c * .94), int(ch * .94)), (0, 0, 0, 0))
            d = ImageDraw.Draw(po)
            W_, H_ = po.size
            old_p = nm and nm[1].startswith("Milo")
            d.rectangle((0, 0, W_ - 1, H_ - 1), fill=(226, 214, 180, 255) if old_p else (244, 242, 232, 255), outline=(150, 146, 136, 255), width=3)
            d.rectangle((8, 8, W_ - 9, 58), fill=(172, 26, 26, 255))
            d.text((W_ / 2, 33), "MISSING", font=W2._font(42), fill=(255, 255, 255, 255), anchor="mm")
            d.rectangle((24, 70, W_ - 25, H_ - 74), fill=(150, 176, 196, 255))
            hc, sk = faces._rgb(spec["hair"]), faces._rgb(spec["skin"])
            cx, cy, q = W_ / 2, 70 + (H_ - 144) * .50, c * .31
            top = faces._rgb(spec["shirt"])
            d.rounded_rectangle((cx - q * 1.2, cy + q * 1.02, cx + q * 1.2, H_ - 74), 16, fill=top + (255,))
            lng = spec.get("hair_style") in ("long", "braids", "bob", "ponytail")
            d.rounded_rectangle((cx - q * 1.16, cy - q * 1.25, cx + q * 1.16, cy + q * (1.25 if lng else -.1)), int(q * .5), fill=hc + (255,))
            d.rounded_rectangle((cx - q, cy - q * .82, cx + q, cy + q), int(q * .38), fill=sk + (255,))
            po.alpha_composite(f, (int(cx - f.width / 2), int(cy - f.height / 2 + q * .08)))
            d.rounded_rectangle((cx - q * 1.08, cy - q * 1.2, cx + q * 1.08, cy - q * .62), int(q * .3), fill=hc + (255,))
            d.text((W_ / 2, H_ - 38), (nm[0] if nm else names[(j * 7 + i * 3) % len(names)]).upper(), font=W2._font(46), fill=(30, 30, 34, 255), anchor="mm")
            if old_p:   # a year of rain: pale and streaky
                a = Image.new("RGBA", po.size, (226, 214, 180, 96))
                da = ImageDraw.Draw(a)
                for k in range(16):
                    u = r.uniform(26, W_ - 26)
                    da.line((u, r.uniform(66, 120), u + r.uniform(-5, 5), r.uniform(150, H_ - 60)), fill=(236, 226, 196, 190), width=int(r.uniform(3, 10)))
                po.alpha_composite(a)
            if found:
                s = Image.new("RGBA", (int(W_ * .92), 84), (0, 0, 0, 0))
                ds = ImageDraw.Draw(s)
                ds.rounded_rectangle((3, 3, s.width - 4, 80), 12, outline=(196, 16, 22, 255), width=8, fill=(255, 246, 240, 215))
                ds.text((s.width / 2, 42), "FOUND", font=W2._font(66), fill=(196, 16, 22, 255), anchor="mm")
                s = s.rotate(r.uniform(10, 20), expand=True, resample=Image.BICUBIC)
                po.alpha_composite(s, (max(0, int(W_ / 2 - s.width / 2)), int(H_ * .60 - s.height / 2)))
            po = po.rotate(r.uniform(-2.2, 2.2), expand=False, resample=Image.BICUBIC)
            big.alpha_composite(po, (int(i * c + c * .03), int(j * ch + ch * .03)))
    faces.S = old
    g = Geo()
    w, h = nc * pw + 1.0, nr * ph + 1.0
    for k in range(int(w / 1.1)):
        g.rbox((1.06, .3, h), (-w / 2 + .55 + k * w / int(w / 1.1), .3, h / 2 + 1.0), mat(tuple(q * (.85 + .1 * (k % 3)) for q in (.42, .27, .15)), "wood"), .03, seg=1)
    for s in (-1, 1):
        g.rbox((.7, .7, h + 2.4), (s * (w / 2 + .2), .3, h / 2 + .8), mat(DWOOD, "wood"), .08)
    g.rbox((w + 2.4, 1.8, .3), (0, 0, h + 2.0), mat((.30, .08, .06), "wood"), .06)
    return [put(g, "misswall", (x, y, z)), W2._picture("missing", big, nc * pw, nr * ph, (x, y - .02 + .1, z + 1.5 + nr * ph / 2), alpha=True, glow=.10)]


def figure_random(k):
    import figure
    return figure.random_person(random.Random(k))


def figure_look(spec):
    import figure
    return figure.look_of(spec)


def _muffs(g, at, s=1.0, r=(0, 0, 0)):
    x, y, z = at
    m = mat((.80, .02, .03), "knit")
    g.torus(.82 * s, .06 * s, (x, y, z), mat(BLACK), r=r, arc=(0, 180), seg=22)
    for k in (-1, 1):
        g.ball(.34 * s, (x + k * .82 * s, y, z), m, scale=(.6, 1, 1), seg=14)


def earmuffs(x, y, z, p, rng):
    """Red earmuffs lying on the ground at z ("count" > 1: a heap in a basket)."""
    g, n = Geo(), int(p.get("count", 1))
    if n > 1:
        g.zloft([(0, 1.1, .85), (1.3, 1.5, 1.15)], mat((.52, .34, .15), "knit"), e=3, seg=28)
        g.torus(1.5, .12, (0, 0, 1.3), mat((.38, .24, .10), "wood"), sc=(1, .77), seg=28)
        for k in range(n):
            _muffs(g, (.45 * math.cos(k * 2.3), .3 * math.sin(k * 2.3), 1.35 + .09 * k), .85, (1.2 + .3 * math.sin(k), .3 * math.cos(k), k * 1.1))
    else:
        _muffs(g, (0, 0, .3), 1.0, (.25, 0, .3))
    return [put(g, "muffs", (x, y, z), 0, p.get("scale", 1.0))]


def sea_cap(x, y, z, p, rng):
    """Captain's cap lying at z."""
    g, nv = Geo(), mat((.02, .04, .12), "cloth")
    g.zloft([(0, .72, .68), (.3, .72, .68)], nv, e=2.2, seg=30)
    g.zloft([(.3, .72, .68), (.5, .95, .90), (.72, .92, .87), (.8, .6, .56)], mat((.84, .84, .80), "cloth"), e=2.2, seg=30)
    g.torus(.73, .05, (0, 0, .22), mat(GOLD, "metal"), sc=(1, .945), seg=30)
    g.rings([((0, yy, zz), np.array([1., 0, 0]), np.array([0, .3, 1.]), w, .04) for yy, zz, w in ((-.55, .08, .6), (-.8, .03, .55), (-1.0, -.02, .3))], mat(BLACK, "leather"), e=3, seg=18)
    g.torus(.13, .045, (0, -.74, .42), mat(GOLD, "metal"), r=UP, seg=14)
    g.cyl(.05, .3, (0, -.76, .40), mat(GOLD, "metal"), seg=8)
    return [put(g, "seacap", (x, y, z), 0, p.get("scale", 1.0))]


PIECES.update({"fog_sheet": fog_sheet, "fog_puffs": fog_puffs, "lighthouse": lighthouse, "light_beams": light_beams, "round_wall": round_wall, "lock_door": lock_door, "big_key": big_key,
               "lamp_room": lamp_room, "ferry_wreck": ferry_wreck, "list_paper": list_paper, "missing_wall": missing_wall, "earmuffs": earmuffs, "sea_cap": sea_cap})


def _h_iron_key(g):
    _key_geo(g, (0, -.12, -.35), mat((.30, .29, .28), "metal"), 1.25)


def _h_megaphone(g):   # for the action "call": the forearm points up, the horn away from the face
    rd = mat((.75, .05, .05))
    g.zloft([(-1.35, .60, .60), (-.35, .24, .24), (.25, .15, .15)], mat((.88, .87, .82)), at=(-.12, -.42, 0), e=2, seg=24, cap=False)
    g.torus(.60, .07, (-.12, -.42, -1.35), rd, seg=26)
    g.torus(.25, .05, (-.12, -.42, -.35), rd, seg=20)
    g.cyl(.09, .6, (-.06, -.05, -.1), rd, r=(1.5708, 0, 0), seg=10)


LIST_DX = 1.0


def _h_list(g):   # sheet next to the raised hand, so the face stays free
    n = len(g.v)
    g.rbox((1.7, .04, 2.25), (0, -.18, .75), mat((.80, .70, .46), "cloth"), .01)
    ink = mat((.16, .10, .08))
    g.box((1.2, .02, .14), (0, -.21, 1.65), ink)
    for k in range(9):
        g.box((1.0 - .25 * (k % 3), .02, .06), (-.12 * (k % 3), -.21, 1.38 - k * .18), ink if k % 4 != 2 else mat((.6, .05, .05)))
    for v in g.v[n:]:
        v += (LIST_DX, 0, .2)


P.HELD.update({"iron_key": _h_iron_key, "iron_key_up": W2._up(_h_iron_key), "megaphone": _h_megaphone, "passenger_list": W2._up(_h_list)})


# ================================================================ ep30: one box saves your life
CARD, TAPE = (.50, .31, .15), (.70, .54, .30)


def _crooked(d, xy, text, size, fill, r, w=None):
    """Old Milo's handwriting: every letter a bit off. Centre at xy, at most w wide."""
    from PIL import Image, ImageDraw
    f = W2._font(size)
    adv = [f.getlength(c) + size * .05 for c in text]
    if w and sum(adv) > w:
        return _crooked(d, xy, text, int(size * w / sum(adv) * .97), fill, r)
    x = xy[0] - sum(adv) / 2
    for c, a in zip(text, adv):
        q = int(size * 1.7)
        im = Image.new("RGBA", (q, q), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((q / 2, q / 2), c, font=W2._font(int(size * r.uniform(.88, 1.12))), fill=fill, anchor="mm")
        im = im.rotate(r.uniform(-13, 13), resample=Image.BICUBIC)
        d._image.paste(im, (int(x + a / 2 - q / 2), int(xy[1] - q / 2 + r.uniform(-.09, .09) * size)), im)
        x += a


def _label(lines, seed=1, w=520, h=300):
    """White parcel label with one or two lines in crooked letters."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (w, h), (240, 236, 222))
    d = ImageDraw.Draw(im)
    d._image = im
    r = random.Random(seed)
    d.rectangle((8, 8, w - 9, h - 9), outline=(170, 44, 36), width=8)
    d.rectangle((w - 96, 24, w - 26, 104), fill=(60, 110, 150), outline=(30, 60, 90), width=4)
    lines = lines.split("\n")
    for k, t in enumerate(lines):
        _crooked(d, (w / 2 - (30 if k == 0 and len(lines) > 1 else 0), h * (.5 if len(lines) == 1 else (.36 if k == 0 else .74))), t, 130 if k == 0 else 84, (26, 26, 44, 255), r, w - (150 if len(lines) > 1 and k == 0 else 80))
    return im


def _carton(g, s, open_=False, tape=True):
    """Cardboard box, s = (w, d, h), standing at z = 0."""
    w, d, h = s
    c, e, tp = mat(CARD, "cloth"), mat(dark(CARD, .8), "cloth"), mat(TAPE)
    t = .045 * min(w, d, h) + .02
    if not open_:
        g.rbox((w, d, h), (0, 0, h / 2), c, .04 * min(s))
        g.box((w * .995, .02, .012), (0, 0, h + .004), e)
        if tape:
            g.box((w + .02, d * .14, .014), (0, 0, h + .01), tp)
            for q in (-1, 1):
                g.box((.014, d * .14, h * .3), (q * (w / 2 + .008), 0, h * .86), tp)
        return
    for q in (-1, 1):
        g.rbox((w, t, h), (0, q * (d - t) / 2, h / 2), c, t * .3)
        g.rbox((t, d, h), (q * (w - t) / 2, 0, h / 2), c, t * .3)
        a = .95
        g.rbox((w * .98, d * .48, t * .7), (0, q * (d / 2 + d * .24 * math.cos(a)), h + d * .24 * math.sin(a)), c, t * .2, r=(q * a, 0, 0))
        g.rbox((w * .48, d * .96, t * .7), (q * (w / 2 + w * .24 * math.cos(.35)), 0, h - w * .24 * math.sin(.35)), e, t * .2, r=(0, q * .35, 0))
    g.box((w - t, d - t, t), (0, 0, t / 2 + .01), e)


def parcel(x, y, z, p, rng):
    """Cardboard box with a crooked name on it: "size" [w, d, h], "label" (use \\n for a second line), "open"."""
    s, g = tuple(p.get("size", [1.7, 1.3, 1.2])), Geo()
    _carton(g, s, p.get("open", False))
    o = put(g, "parcel", (x, y, z))
    if p.get("label"):
        lw = min(s[0] * .66, s[2] * .95)
        lb = W2._picture("lb" + str(abs(hash((p["label"], s))) % 99999), _label(p["label"], len(p["label"])), lw, lw * 300 / 520, (0, -s[1] / 2 - .012, s[2] * .52), glow=.08)
        lb.parent = o
    return [o]


def _path(pts, n=8):
    """Smooth curve through the points."""
    P_ = [np.array(q, float) for q in pts]
    P_ = [2 * P_[0] - P_[1]] + P_ + [2 * P_[-1] - P_[-2]]
    out = []
    for a, b, c, d in zip(P_, P_[1:], P_[2:], P_[3:]):
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P_[-2]]


def glass_tube(x, y, z, p, rng):
    """Pneumatic mail tube: glass with brass rings along "pts" (relative), "r"; "posts": z of the ground for the brass posts (or null)."""
    r, g, gl = p.get("r", 1.35), Geo(), Geo()
    q = _path(p["pts"])
    br = mat((.62, .36, .10), "metal")
    gl.tube(q, r, W._light_mat("mailglass", (.50, .82, 1.0), .75, .05, rim=.5), seg=20)
    d, last = 0.0, -9
    for a, b in zip(q, q[1:]):
        L = np.linalg.norm(b - a)
        d += L
        if d - last > p.get("ring", 5.0):
            last, u = d, (b - a) / L
            yaw, el = math.atan2(u[1], u[0]), math.asin(max(-1, min(1, u[2])))
            g.torus(r + .06, .15, tuple(a), br, r=(0, math.pi / 2 - el, yaw), seg=26)
            gz = p.get("posts")
            if gz is not None and abs(u[2]) < .7:
                g.cyl(.17, max(.2, a[2] - r - gz), (a[0], a[1], (a[2] - r + gz) / 2), br, seg=10)
                g.cyl(.45, .3, (a[0], a[1], gz + .15), br, seg=14)
    for s in (1, -1):   # rails left and right
        side = []
        for i, a in enumerate(q):
            u = q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]
            n = np.array([-u[1], u[0], 0.0])
            n /= max(1e-6, np.linalg.norm(n))
            side.append(tuple(a + n * r * s))
        g.tube(side, .07, br, seg=6)
    return [put(g, "tubebrass", (x, y, z)), W._ghost(put(gl, "beam", (x, y, z)))]


def tube_flap(x, y, z, p, rng):
    """Mouth of a mail tube coming out of a wall or a ceiling, opening down at z: brass bell, flap, "up" = tube length above."""
    g, gl, br, u = Geo(), Geo(), mat((.62, .36, .10), "metal"), p.get("up", 4.0)
    g.zloft([(0, 1.55, 1.55), (.25, 1.5, 1.5), (.9, 1.1, 1.1)], br, e=2, seg=30, cap=False)
    g.torus(1.55, .13, (0, 0, 0), br, seg=30)
    g.torus(1.12, .12, (0, 0, .95), br, seg=30)
    gl.cyl(1.05, u, (0, 0, .9 + u / 2), W._light_mat("mailglass", (.50, .82, 1.0), .75, .05, rim=.5), seg=22)
    g.torus(1.12, .14, (0, 0, .9 + u), br, seg=30)
    g.cyl(1.4, .1, (0, 1.75, -1.2), br, r=(1.15, 0, 0), seg=26)   # the flap hangs open
    g.ball(.22, (0, -1.6, .5), mat((.85, .10, .06), glow=1.5), seg=12)
    return [put(g, "flap", (x, y, z)), W._ghost(put(gl, "beam", (x, y, z)))]


def post_hill(x, y, z, p, rng):
    """Dusty round hill, "r" [rx, ry] at the foot, "h" high, flat on top (r * .42), with a winding path."""
    rx, ry = p.get("r", [40, 30])
    h, g, r = p.get("h", 18.0), Geo(), random.Random(5)
    c = tuple(p.get("color", (.46, .34, .18)))
    n, m, v, f = 64, 12, [], []
    for i in range(m + 1):
        t = i / m
        q, zz = 1 - .58 * t, h * (3 * t * t - 2 * t ** 3)
        for j in range(n):
            a = 2 * math.pi * j / n
            w = 1 + (.04 * math.sin(3 * a + i) + .03 * math.sin(8 * a + 2 * i)) * (1 - t)
            v.append((rx * q * w * math.cos(a), ry * q * w * math.sin(a), zz))
    for i in range(m):
        f += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    f.append(tuple(m * n + j for j in range(n)))
    g.add(v, f, mat(c, "cloth"))
    for k in range(40):
        a, t = r.uniform(3.3, 6.1), r.uniform(.05, .85)
        q = 1 - .58 * t
        g.ball(r.uniform(.3, 1.0), (rx * q * math.cos(a), ry * q * math.sin(a), h * (3 * t * t - 2 * t ** 3)), mat(dark(c, r.uniform(.6, .9)), "cloth"), scale=(1.2, 1, .6), seg=8)
    return [put(g, "hill", (x, y, z))]


def _brass_door(g, w, h, m):
    g.rbox((w, .4, h), (0, 0, h / 2), m, .06)
    ir = mat((.10, .09, .09), "metal")
    for q in (.16, .5, .84):
        g.rbox((w * .98, .1, .4), (0, -.24, h * q), ir, .03)
        for k in range(7):
            g.ball(.09, (-w * .43 + k * w * .143, -.30, h * q), mat(BRASS, "metal"), seg=8)
    for a in (-1, 1):
        for q in (.33, .67):
            g.rbox((w * .36, .08, h * .24), (a * w * .24, -.22, h * q), mat((.24, .12, .05), "wood"), .05)


def post_office(x, y, z, p, rng):
    """Old brick post office, 26 wide, door (4 x 7.4) in the middle at y. "crack": the door stands ajar and gold light comes out; "lit"."""
    lit, crack = p.get("lit", False), p.get("crack", False)
    g, bk, st = Geo(), mat((.40, .15, .09), "brick"), mat((.62, .56, .46), "brick")
    g.rbox((28, 17, .8), (0, 8, .4), st, .08)
    for s in (-1, 1):
        g.box((11, 1, 15), (s * 7.5, .5, 8.2), bk)
        g.box((.8, 14, 15), (s * 12.6, 8, 8.2), bk)
        g.rbox((1.5, 1.5, 15.2), (s * 12.6, .2, 8.2), st, .1)
        g.rbox((1.0, .8, 8.6), (s * 2.55, -.1, 5.0), st, .08)
        for zz, hh in ((6.2, 5.0), (12.6, 3.2)):
            g.rbox((3.6, .5, hh + .7), (s * 7.4, -.1, zz), st, .06)
            g.box((2.9, .4, hh), (s * 7.4, -.25, zz), mat((1, .72, .34), glow=1.6) if lit else mat((.05, .07, .10), "leather"))
            for q in (-.5, .5):
                g.box((.14, .1, hh), (s * 7.4 + q * 1.0, -.5, zz), mat(DWOOD, "wood"))
            for q in range(1, 4):
                g.box((2.9, .1, .14), (s * 7.4, -.5, zz - hh / 2 + q * hh / 4), mat(DWOOD, "wood"))
            g.rbox((4.2, .9, .35), (s * 7.4, -.3, zz - hh / 2 - .45), st, .05)
    g.box((4.2, 1, 6.4), (0, .5, 12.5), bk)
    g.rbox((6.4, 1.2, 1.0), (0, -.1, 9.0), st, .1)
    g.box((26, 14, .5), (0, 8, 15.9), mat((.12, .11, .11)))
    g.rbox((27.6, 1.8, 1.0), (0, 0, 16.0), st, .12)
    g.poly([(-14, 0), (14, 0), (0, 6.4)], 1.0, bk, at=(0, .4, 16.5))
    for s in (-1, 1):
        L, a = math.hypot(14, 6.4), math.atan2(6.4, 14)
        g.rbox((L + .8, 16, .5), (s * 7, 7.6, 19.95), mat((.16, .20, .19), "metal"), .08, r=(0, s * a, 0))
    g.cyl(1.7, .4, (0, -.25, 19), mat((.80, .76, .62)), r=UP, seg=30)
    g.torus(1.75, .2, (0, -.4, 19), mat(BRASS, "metal"), r=UP, seg=30)
    for q in range(3):
        g.rbox((7.6 - q * .9, 3.6 - q * 1.1, .4), (0, -1.7 + q * .5, .2 + q * .3), st, .06)
    if not crack:
        _brass_door(g, 4.1, 7.4, mat((.30, .16, .07), "wood"))
    g.box((4.3, .2, 7.8), (0, 4.6 if crack else 1.2, 4.7), mat((1, .74, .30), glow=5.0) if crack else mat((.02, .02, .02)))
    out = [put(g, "postoffice", (x, y, z))]
    d = Geo()
    if crack:
        _brass_door(d, 4.1, 7.4, mat((.30, .16, .07), "wood"))
        for v in d.v:
            v[:, 0] += 2.05
        o = put(d, "podoor", (x - 2.05, y, z + .85), math.radians(p.get("open", 26)))
        out += [o, _light((x + .8, y + 1.6, z + 4.5), 900, (1, .72, .3), .5)]
    k = Geo()   # lock plate
    k.rbox((1.0, .14, 1.5), (0, 0, 0), mat((.78, .48, .13), "metal"), .08)
    k.cyl(.17, .06, (0, -.09, .22), mat(BLACK), r=UP, seg=14)
    k.box((.14, .06, .42), (0, -.09, -.06), mat(BLACK))
    k.torus(.36, .08, (0, -.2, 1.35), mat((.62, .36, .10), "metal"), r=UP, seg=20)
    if not crack:
        out.append(put(k, "polock", (x + 1.35, y - .36, z + 4.35)))
    import sets
    t = sets._text("posign", "POST OFFICE", (x, y - .75, z + 14.5), 1.5, (.95, .74, .30, 1), emit=.5)
    out.append(t)
    return out


def dam(x, y, z, p, rng):
    """Huge concrete dam, "w" wide, "h" high, faces the camera. "drip": 0..1 wet line in the middle; "broken": a gap torn into it."""
    w, h, br = p.get("w", 200.0), p.get("h", 60.0), p.get("broken", False)
    g, r = Geo(), random.Random(3)
    c = tuple(p.get("color", (.42, .42, .40)))
    n = 36
    bw = w / n
    arch = lambda xx: -10 * (1 - (2 * xx / w) ** 2)
    for i in range(n):
        xx = -w / 2 + (i + .5) * bw
        top, u = h, abs(xx - 6)
        if br and u < 34:
            top = max(2.0, h * (.12 + (u / 34) ** 1.6 * .8) + r.uniform(-3, 3))
        col = mat(dark(c, r.uniform(.88, 1.06)), "brick")
        yy = arch(xx)
        f = h / 6
        lv = 0.0
        while lv < top - .1:
            q = min(f, top - lv)
            th = 13 - 8 * lv / h
            g.rbox((bw + .02, th, q - .10), (xx, yy + 6.5 - (th - 5) / 2, lv + q / 2), col, .06, seg=1)
            lv += f
        if not (br and u < 34):
            g.rbox((bw + .1, 7.4, 1.1), (xx, yy + 3.2, h + .5), mat(dark(c, 1.12), "brick"), .06, seg=1)
            for q in (-.3, .3):
                g.cyl(.11, 2.6, (xx + q * bw, yy - .2, h + 2.2), mat((.18, .18, .17), "metal"), seg=6)
            g.box((bw, .14, .14), (xx, yy - .2, h + 3.4), mat((.18, .18, .17), "metal"))
        if i % 6 == 3 and not (br and u < 34):
            th = 13
            g.rbox((2.6, 5, h - 2), (xx, yy - 2.4, h / 2 - 1), mat(dark(c, .8), "brick"), .1, seg=1)
    if br:
        for k in range(22):
            s = r.uniform(2, 7)
            g.rbox((s, s * .8, s * .7), (6 + r.uniform(-30, 30), -14 - r.uniform(0, 12), r.uniform(-1, 1.5)), mat(dark(c, r.uniform(.6, .9)), "brick"), .3, r=(r.uniform(-.6, .6), r.uniform(-.6, .6), r.uniform(0, 3)), seg=1)
    for s in (-1, 1):   # rock at both ends
        for k in range(16):
            q = r.uniform(7, 16)
            g.ball(q, (s * (w / 2 + r.uniform(-2, 16)), r.uniform(-12, 14), r.uniform(0, h * .9)), mat(dark((.36, .27, .17), r.uniform(.75, 1.05)), "cloth"), scale=(1, 1, 1.15), seg=9)
    out = [put(g, "dam", (x, y, z))]
    if p.get("drip") and not br:
        d = Geo()
        q = [(.8 * math.sin(k * 1.3) * .5, 0, h * .72 - k * h * .72 / 14) for k in range(15)]
        wet = mat((.06, .09, .11), "leather")
        pts = [(a + 1.0, 0, b) for a, _, b in q]
        for a, b in zip(pts, pts[1:]):   # stay just in front of the leaning face
            lvl = int(b[2] / (h / 6)) if b[2] > 0 else 0
            th = 13 - 8 * (lvl * h / 6) / h
            yy = arch(0) + 9 - th
            d.box((2.6 + 2.6 * (1 - b[2] / h), .1, a[2] - b[2] + .1), ((a[0] + b[0]) / 2, yy - .06, (a[2] + b[2]) / 2), wet)
            d.box((.4, .1, a[2] - b[2] + .1), ((a[0] + b[0]) / 2 + .3, yy - .12, (a[2] + b[2]) / 2), mat((.55, .75, .90), glow=.5))
        out.append(put(d, "damwet", (x, y, z)))
    return out


def shelf_wall(x, y, z, p, rng):
    """Shelves as high as a tower, full of labelled boxes: "w" wide, "h" high, 8 per bay; faces the camera (turn it with rot)."""
    from PIL import Image, ImageDraw
    w, h, out = p.get("w", 48.0), p.get("h", 60.0), []
    B, lv = 8.0, 4.4
    rows = int(h / lv)
    wd, wd2 = mat((.20, .11, .05), "wood"), mat((.28, .16, .08), "wood")
    var = []
    for k in range(3):
        g, r = Geo(), random.Random(20 + k)
        im = Image.new("RGBA", (640, int(640 * rows * lv / B)), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d._image = im
        sc = 640 / B
        for j in range(rows):
            g.rbox((B, 3.6, .28), (0, 1.8, j * lv + .14), wd2, .04, seg=1)
            xx = -B / 2 + .3
            while xx < B / 2 - 1.2:
                bw = min(r.uniform(1.2, 2.3), B / 2 - .3 - xx)
                bh = r.uniform(1.4, lv - .9)
                g.box((bw - .1, 2.4, bh), (xx + bw / 2, 1.6, j * lv + .28 + bh / 2), mat(tuple(c * r.choice((.72, .85, 1.0, 1.1)) for c in CARD), "cloth"))
                g.box((bw - .08, .5, .03), (xx + bw / 2, 1.6, j * lv + .3 + bh), mat(TAPE))
                lw, lh = min(bw * .72, 1.3), min(.72, bh * .5)
                cx, cz = (xx + bw / 2 + B / 2) * sc, im.height - (j * lv + .28 + bh * .52) * sc
                d.rectangle((cx - lw * sc / 2, cz - lh * sc / 2, cx + lw * sc / 2, cz + lh * sc / 2), fill=(236, 230, 212, 255), outline=(160, 44, 36, 255), width=2)
                _crooked(d, (cx, cz), r.choice(P.NAMES).upper(), 30, (26, 26, 44, 255), r, lw * sc * .84)
                xx += bw
        for s in (-1, 1):
            g.rbox((.4, 3.8, h), (s * B / 2, 1.85, h / 2), wd, .05, seg=1)
        g.box((B, .1, h), (0, 3.7, h / 2), mat((.07, .045, .03)))
        var.append((g.mesh(f"shelfbay{k}"), W2._picture(f"shelflab{k}", im, B, rows * lv, (0, -900, 0), alpha=True)))
    n = int(round(w / B))
    root = bpy.data.objects.new("shelfroot", None)
    bpy.context.collection.objects.link(root)
    root.location = (x, y, z)
    for i in range(n):
        me, lb = var[(i * 2 + int(p.get("seed", 0))) % 3]
        for q, zz, yy in ((me, 0, 0), (lb.data, rows * lv / 2, .37)):
            o = bpy.data.objects.new("shelf", q)
            bpy.context.collection.objects.link(o)
            o.parent, o.location = root, (-w / 2 + B / 2 + i * B, yy, zz)
    return [root]


def round_window(x, y, z, p, rng):
    """End wall "w" x "h" with a huge round window (centre height "cz", radius "r"), brass frame and thin bars. z = floor."""
    w, h, r, cz, g = p.get("w", 16.0), p.get("h", 60.0), p.get("r", 7.0), p.get("cz", 9.0), Geo()
    n, v, f = 72, [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        t = min((w / 2) / max(1e-6, abs(c)), ((h - cz) if s > 0 else cz) / max(1e-6, abs(s)))
        v += [(r * c, 0, cz + r * s), (t * c, 0, cz + t * s), (r * c, 1.4, cz + r * s)]
    for i in range(n):
        j = (i + 1) % n
        f += [(3 * i, 3 * i + 1, 3 * j + 1, 3 * j), (3 * i + 2, 3 * i, 3 * j, 3 * j + 2)]
    g.add(v, f, mat((.30, .13, .09), "brick"))
    for sx in (-1, 1):   # fill the corners
        g.box((w / 2, .4, 2), (sx * w / 4, .5, h - 1), mat((.30, .13, .09), "brick"))
    br = mat((.62, .36, .10), "metal")
    g.torus(r, .42, (0, -.1, cz), br, r=UP, seg=72)
    g.torus(r * .52, .14, (0, .3, cz), br, r=UP, seg=56)
    for k in range(8):
        a = math.pi * k / 4 + (0 if p.get("bars", True) else 99)
        if p.get("bars", True):
            g.cyl(.12, r * .48, (r * .76 * math.cos(a), .3, cz + r * .76 * math.sin(a)), br, r=(0, math.pi / 2 - a, 0), seg=8)
    for k in range(24):
        a = 2 * math.pi * k / 24
        g.ball(.16, (r * math.cos(a), -.5, cz + r * math.sin(a)), mat(GOLD, "metal"), seg=8)
    return [put(g, "roundwin", (x, y, z))]


def packing_desk(x, y, z, p, rng):
    """Long old desk of the packer (9 x 3.6, top at 2.9) with lamp, tape, scissors, labels, ink; "power" of the lamp."""
    g, r = Geo(), random.Random(8)
    wd, br = mat((.26, .14, .06), "wood"), mat((.62, .36, .10), "metal")
    g.rbox((9, 3.6, .3), (0, 0, 2.75), wd, .08)
    for s in (-1, 1):
        g.rbox((2.0, 3.2, 2.6), (s * 3.3, 0, 1.3), mat((.22, .12, .055), "wood"), .08)
        for k in range(3):
            g.rbox((1.7, .1, .7), (s * 3.3, -1.63, .5 + k * .82), mat((.32, .18, .08), "wood"), .04)
            g.ball(.1, (s * 3.3, -1.72, .5 + k * .82), br, seg=10)
    lx = p.get("lamp", 3.4)
    g.cyl(.5, .14, (lx, .7, 2.97), br, seg=20)
    g.tube([(lx, .7, 3.0), (lx, .9, 4.6), (lx - .5, .8, 5.7), (lx - 1.3, .5, 5.9)], .09, br, seg=8)
    g.zloft([(-.75, .95, .95), (.0, .42, .42), (.2, .15, .15)], mat((.05, .28, .16), "metal"), at=(lx - 1.4, .4, 5.9), e=2, seg=24, cap=False)
    g.ball(.33, (lx - 1.4, .4, 5.4), mat((1, .82, .45), glow=9), seg=14)
    for k in range(3):   # rolls of tape
        g.torus(.34, .13, (-3.6 + k * .3, .9 - .5 * k, 3.05), mat(TAPE), sc=(1, 1), seg=20)
    for k in range(5):
        g.rbox((1.0, .62, .03), (2.0 + .03 * k, -.9, 2.93 + .032 * k), mat((.90, .88, .80)), .01, r=(0, 0, .1 * k))
    g.cyl(.28, .8, (3.9, -.6, 3.3), mat((.10, .22, .35), "metal"), seg=16)
    for k in range(4):
        g.cyl(.05, 1.0, (3.9 + .1 * math.cos(k * 1.6), -.6 + .1 * math.sin(k * 1.6), 3.9), mat([(.7, .1, .05), (.05, .05, .06), (.1, .4, .15), (.75, .5, .1)][k]), r=(.15 * math.cos(k), .15 * math.sin(k * 2), 0), seg=8)
    out = [put(g, "packdesk", (x, y, z))]
    out.append(_light((x + lx - 1.4, y - .1, z + 5.0), p.get("power", 420), (1, .74, .40), .35))
    return out


def photo_board(x, y, z, p, rng):
    """Cork board with photos of townspeople, a green check on each: "cols", "rows", "named": {"row,col": [name, who, ok]}; z = lower edge."""
    from PIL import Image, ImageDraw
    import characters
    import faces
    nc, nr, c = int(p.get("cols", 6)), int(p.get("rows", 4)), 300
    pw, ph = p.get("pw", 1.7), p.get("pw", 1.7) * 1.2
    ch = int(c * 1.2)
    big, r = Image.new("RGBA", (nc * c, nr * ch), (0, 0, 0, 0)), random.Random(12)
    old, faces.S = faces.S, 2 * c
    names = list(P.NAMES)
    for j in range(nr):
        for i in range(nc):
            nm = (p.get("named") or {}).get(f"{j},{i}")
            spec = characters.CHARACTERS[nm[1]] if nm else figure_random(j * 13 + i * 7 + 60)
            f = faces.draw(figure_look(spec), "smile", "closed").resize((int(c * .60),) * 2, Image.LANCZOS)
            po = Image.new("RGBA", (int(c * .90), int(ch * .92)), (244, 241, 230, 255))
            d = ImageDraw.Draw(po)
            d._image = po
            W_, H_ = po.size
            d.rectangle((14, 14, W_ - 15, H_ - 66), fill=[(120, 170, 200, 255), (214, 180, 110, 255), (150, 190, 140, 255)][(i + j) % 3])
            hc, sk, top = (faces._rgb(spec[k]) for k in ("hair", "skin", "shirt"))
            cx, cy, q = W_ / 2, 14 + (H_ - 80) * .50, c * .30
            d.rectangle((cx - q * 1.15, cy + q * .98, cx + q * 1.15, H_ - 66), fill=top + (255,))
            lng = spec.get("hair_style") in ("long", "braids", "bob", "ponytail")
            d.rounded_rectangle((cx - q * 1.16, cy - q * 1.22, cx + q * 1.16, cy + q * (1.2 if lng else -.1)), int(q * .5), fill=hc + (255,))
            d.rounded_rectangle((cx - q, cy - q * .82, cx + q, cy + q), int(q * .38), fill=sk + (255,))
            po.alpha_composite(f, (int(cx - f.width / 2), int(cy - f.height / 2 + q * .08)))
            d.rounded_rectangle((cx - q * 1.08, cy - q * 1.18, cx + q * 1.08, cy - q * .62), int(q * .3), fill=hc + (255,))
            _crooked(d, (W_ / 2, H_ - 34), (nm[0] if nm else names[(j * 5 + i * 3) % len(names)]).upper(), 44, (26, 26, 44, 255), r, W_ * .8)
            if not nm or nm[2]:
                d.line(((W_ * .56, H_ * .60), (W_ * .70, H_ * .74), (W_ * .95, H_ * .40)), fill=(20, 160, 50, 255), width=24, joint="curve")
            else:
                for k in range(3):
                    d.ellipse((20 - k, 20 - k, W_ - 20 + k, H_ - 72 + k), outline=(200, 24, 24, 255), width=5)
            po = po.rotate(r.uniform(-4, 4), expand=False, resample=Image.BICUBIC)
            big.alpha_composite(po, (int(i * c + c * .05), int(j * ch + ch * .04)))
    faces.S = old
    g = Geo()
    w, h = nc * pw + .7, nr * ph + .7
    g.rbox((w, .2, h), (0, .15, h / 2), mat((.42, .27, .14), "cloth"), .04)
    for s in (-1, 1):
        g.rbox((.3, .36, h + .3), (s * w / 2, .1, h / 2), mat(DWOOD, "wood"), .05)
        g.rbox((w + .3, .36, .3), (0, .1, h / 2 + s * h / 2), mat(DWOOD, "wood"), .05)
    rn = random.Random(4)
    for j in range(nr):
        for i in range(nc):
            g.ball(.1, (-nc * pw / 2 + (i + .5) * pw, -.05, .35 + (j + .94) * ph), mat(rn.choice([(.8, .1, .08), (.1, .3, .7), (.9, .65, .1)])), seg=8)
    return [put(g, "corkboard", (x, y, z)), W2._picture("photos", big, nc * pw, nr * ph, (x, y, z + h / 2), alpha=True, glow=.12)]


def _cross(g, at, s):
    m = mat((.78, .03, .03), "leather")
    for a in (.75, -.75):
        g.rbox((s * 2.2, .1, .26), at, m, .05, r=(0, a, 0))


def crossed_shelf(x, y, z, p, rng):
    """Wall shelf with what did not save Juno: life vest, ladder, whistle, each with a red X; 9 wide, board at z."""
    g, wd = Geo(), mat((.28, .16, .08), "wood")
    g.rbox((9.4, 1.8, .3), (0, 0, -.15), wd, .05)
    for s in (-1, 0, 1):
        g.rbox((.25, 1.5, 1.0), (s * 4, 0, -.7), wd, .05)
    og, rd = mat((.95, .36, .04), "cloth"), mat((.75, .75, .72))
    g.rbox((2.0, .6, 2.4), (-3, .1, 1.25), og, .25)   # life vest
    g.rbox((.5, .7, 1.3), (-3, .06, 1.95), mat(BLACK), .1)
    for q in (.6, 1.25):
        g.rbox((2.06, .64, .16), (-3, .1, q), rd, .03)
    for s in (-.36, .36):   # ladder
        g.rbox((.16, .16, 4.4), (s + .1, .3, 2.2), mat(WOOD, "wood"), .04, r=(-.10, 0, 0))
    for k in range(6):
        g.cyl(.06, .8, (.1, .52 - k * .07, .4 + k * .72), mat(WOOD, "wood"), r=(0, 1.5708, 0), seg=8)
    g.cyl(.48, .5, (3.0, 0, .75), mat(STEEL, "metal"), r=UP, seg=22)   # whistle
    g.rbox((1.0, .5, .34), (3.6, 0, 1.06), mat(STEEL, "metal"), .06)
    g.torus(.2, .05, (2.4, 0, 1.2), mat(STEEL, "metal"), r=UP, seg=14)
    g.tube([(2.3, 0, 1.3), (2.0, -.3, .8), (2.3, -.5, .1), (3.3, -.6, .05), (4.1, -.5, .05)], .05, mat((.7, .05, .05), "knit"), seg=7)
    for xx, q, s in ((-3, 1.3, 1.1), (.1, 2.2, 1.1), (3.1, .95, .9)):
        _cross(g, (xx, -.62, q), s)
    return [put(g, "crossed", (x, y, z))]


def bus_front(x, y, z, p, rng):
    """Yellow town bus seen from the front, 7 wide, 9 high, 18 long towards +y; "lit" head lamps."""
    g, yl, bk = Geo(), mat((.88, .50, .03), "leather"), mat((.03, .03, .035), "leather")
    g.rbox((7.4, 18, 6.8), (0, 9, 4.6), yl, .7)
    g.rbox((6.6, .3, 2.9), (0, -.04, 5.9), mat((.10, .16, .20), "leather"), .25)
    g.box((.12, .3, 2.9), (0, -.1, 5.9), bk)
    g.rbox((4.4, .3, .9), (0, -.06, 7.7), bk, .1)
    g.rbox((7.7, .6, .6), (0, -.1, 1.5), mat(STEEL, "metal"), .15)
    g.rbox((3.4, .2, 1.3), (0, -.08, 3.0), bk, .1)
    for k in range(4):
        g.box((3.2, .1, .08), (0, -.2, 2.55 + k * .3), mat(STEEL, "metal"))
    for s in (-1, 1):
        g.cyl(.55, .3, (s * 2.6, -.1, 3.0), mat((1, .9, .6), glow=3.0) if p.get("lit") else mat((.80, .80, .74)), r=UP, seg=22)
        g.torus(.58, .1, (s * 2.6, -.22, 3.0), mat(STEEL, "metal"), r=UP, seg=22)
        for yy in (3.5, 14.5):
            g.cyl(1.25, .8, (s * 3.4, yy, 1.25), bk, r=(0, 1.5708, 0), seg=26)
            g.cyl(.6, .84, (s * 3.42, yy, 1.25), mat(STEEL, "metal"), r=(0, 1.5708, 0), seg=18)
        g.tube([(s * 3.6, 0, 6.4), (s * 4.4, -.5, 6.6), (s * 4.4, -.5, 5.6)], .08, bk, seg=7)
        g.rbox((.5, .2, 1.1), (s * 4.4, -.5, 5.3), bk, .06)
        for k in range(4):
            g.rbox((.1, 2.9, 2.4), (s * 3.7, 3.2 + k * 3.7, 5.9), mat((.10, .16, .20), "leather"), .1)
    out = [put(g, "bus", (x, y, z))]
    import sets
    out.append(sets._text("bussign", "TOWN LOOP", (x, y - .25, z + 7.7), .62, (1, .72, .25, 1), emit=1.2))
    return out


def roll_gate(x, y, z, p, rng):
    """Steel roll gate panel, "w" x "h", z = lower edge; moves up with "keys"."""
    w, h, g = p.get("w", 12.0), p.get("h", 10.0), Geo()
    for k in range(int(h / .5)):
        g.rbox((w, .22, .47), (0, 0, .25 + k * .5), mat((.34, .36, .37) if k % 2 else (.40, .42, .43), "metal"), .08, seg=1)
    g.rbox((w, .35, .3), (0, 0, .12), mat((.75, .50, .04), "metal"), .05)
    return [put(g, "rollgate", (x, y, z))]


def _oar(g, L=5.6):
    g.cyl(.085, L * .72, (0, 0, L * .36), mat((.60, .36, .16), "wood"), seg=10)
    g.rbox((.62, .12, L * .3), (0, 0, L * .84), mat((.60, .36, .16), "wood"), .05)
    g.rbox((.63, .13, L * .1), (0, 0, L * .93), mat((.75, .07, .05)), .05)
    g.cyl(.07, .5, (0, 0, .1), mat(BLACK), seg=8, r=(0, 1.5708, 0))


def _h_oar(g):
    n = len(g.v)
    _oar(g, 6.6)
    for v in g.v[n:]:
        v += (0, -.12, -2.4)


def rubber_boat(x, y, z, p, rng):
    """Red rubber boat with rope and a wooden seat, 6 x 4; sit on it at z 1.0."""
    g, rd = Geo(), mat((.72, .04, .03), "leather")
    q = [(3.0 * math.cos(a) * (1 if abs(math.cos(a)) < .7 else 1.02), 1.9 * math.sin(a), .75 + (.35 if math.cos(a) > .6 else 0) * (math.cos(a) - .6) * 2) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    g.tube(q, .72, rd, closed=True, seg=16)
    g.tube([(a * 1.24, b * 1.36, c + .18) for a, b, c in q], .06, mat((.88, .86, .78), "knit"), closed=True, seg=6)
    g.rbox((5.0, 2.8, .2), (0, 0, .3), mat((.40, .05, .04), "leather"), .08)
    g.rbox((.9, 3.2, .16), (-.3, 0, 1.0), mat(WOOD, "wood"), .05)
    for s in (-1, 1):
        g.rbox((1.2, .06, .5), (1.2, s * 2.62, .85), mat(WHITE), .03)
        g.torus(.24, .07, (-.6, s * 2.3, 1.45), mat(BLACK), seg=14)
    return [put(g, "rubberboat", (x, y, z), 0, p.get("scale", 1.0))]


def birthday_cake(x, y, z, p, rng):
    """Two-tier birthday cake with burning candles on a stand, standing at z ("candles")."""
    g = Geo()
    g.cyl(1.35, .12, (0, 0, .1), mat(WHITE), seg=32)
    g.cyl(1.15, .75, (0, 0, .53), mat((.90, .62, .40), "cloth"), seg=32, edge=.1)
    g.cyl(1.18, .2, (0, 0, .85), mat((.95, .45, .10)), seg=32, edge=.08)
    g.cyl(.72, .6, (0, 0, 1.22), mat((.94, .90, .80), "cloth"), seg=28, edge=.08)
    g.cyl(.75, .16, (0, 0, 1.5), mat((.10, .35, .65)), seg=28, edge=.06)
    for k in range(10):
        a = 2 * math.pi * k / 10
        g.ball(.13, (1.0 * math.cos(a), 1.0 * math.sin(a), 1.0), mat(WHITE), seg=9)
        g.ball(.12, (1.17 * math.cos(a), 1.17 * math.sin(a), .72 - .1 * (k % 2)), mat((.95, .45, .10)), scale=(1, 1, 1.6), seg=8)
    n = int(p.get("candles", 7))
    for k in range(n):
        a = 2 * math.pi * k / n
        xx, yy = .5 * math.cos(a), .5 * math.sin(a)
        g.cyl(.05, .5, (xx, yy, 1.82), mat([(.9, .2, .2), (.2, .5, .9), (.95, .8, .2)][k % 3]), seg=8)
        g.ball(.08, (xx, yy, 2.17), mat((1, .75, .25), glow=9), scale=(.8, .8, 1.6), seg=8)
    return [put(g, "bdcake", (x, y, z)), _light((x, y - .6, z + 2.8), 60, (1, .75, .4), .3)]


def drowned_tower(x, y, z, p, rng):
    """Only the tip of the town clock tower above the water at z, leaning a little."""
    o = put(shared(("tower", 6.4, False, 1.2), lambda: P._tower_body(6.4, False, 1.2)), "drowntower", (x, y, z - p.get("under", 26.0)))
    o.rotation_euler = (.05, .10, 0)
    return [o]


PIECES.update({"parcel": parcel, "glass_tube": glass_tube, "tube_flap": tube_flap, "post_hill": post_hill, "post_office": post_office, "dam": dam, "shelf_wall": shelf_wall, "round_window": round_window,
               "packing_desk": packing_desk, "photo_board": photo_board, "crossed_shelf": crossed_shelf, "bus_front": bus_front, "roll_gate": roll_gate, "rubber_boat": rubber_boat,
               "birthday_cake": birthday_cake, "drowned_tower": drowned_tower})


def _h_brass_key(g):
    _key_geo(g, (0, -.12, -.35), mat((.80, .50, .12), "metal"), 1.25)


def _h_trombone(g):   # for the action "eat"/"call" pose the slide points away from the face; held sideways in front
    br = mat((.82, .54, .14), "metal")
    g.tube([(-.1, -.45, .7), (-.1, -.45, -3.0), (-.1, -.80, -3.25), (-.1, -1.15, -3.0), (-.1, -1.15, .9), (-.1, -.80, 1.3)], .075, br, seg=10)
    g.zloft([(-2.0, .85, .85), (-1.75, .50, .50), (-1.2, .26, .26), (-.2, .13, .13), (.9, .08, .08)], br, at=(-.1, -1.3, 0), e=2, seg=26, cap=False)
    g.torus(.85, .05, (-.1, -1.3, -2.0), br, seg=28)
    g.zloft([(.7, .07, .07), (.9, .15, .15)], mat(STEEL, "metal"), at=(-.1, -.45, 0), e=2, seg=12)
    g.cyl(.05, .7, (-.1, -.8, 0), br, r=UP, seg=8)


def _h_pot_umbrella(g):
    W2._umbrella_geo(g, (.95, .66, .04), at=(0, -.1, -1.0), s=1.0)
    g.zloft([(0, .62, .62), (1.25, .9, .9), (1.3, 1.02, 1.02), (1.6, 1.02, 1.02), (1.62, .85, .85)], mat((.62, .24, .10), "cloth"), at=(.2, -.1, 4.55), r=(0, .14, 0), e=2, seg=28)
    for k in range(9):
        a = k * 2.4
        g.tube([(.35, -.1, 6.1), (.35 + .6 * math.cos(a), -.1 + .6 * math.sin(a), 7.2 + .2 * (k % 3)), (.35 + 1.2 * math.cos(a), -.1 + 1.2 * math.sin(a), 6.9 + .3 * (k % 3))], .1, mat((.10, .38, .08), "cloth"), seg=6, flat=(1.6, .5))
    g.ball(.3, (.35, -.1, 7.5), mat((.85, .15, .25)), scale=(1, 1, .8), seg=12)
    g.cyl(.04, 1.4, (.35, -.1, 6.7), mat((.10, .38, .08)), seg=6)


def _h_yellow_umbrella(g):
    W2._umbrella_geo(g, (.95, .66, .04), at=(0, -.1, -1.0), s=.9)


P.HELD.update({"oar": _h_oar, "brass_key": _h_brass_key, "brass_key_up": W2._up(_h_brass_key), "trombone": _h_trombone, "pot_umbrella": W2._up(_h_pot_umbrella), "yellow_umbrella": W2._up(_h_yellow_umbrella),
               "marker": lambda g: g.cyl(.09, 1.1, (0, -.15, .1), mat((.04, .04, .05)), r=(.5, 0, 0), seg=10)})
