"""Models for whole story worlds, part 4: the town of numbers (ep31).

Same conventions as worlds.py .. worlds3.py: figure scale, front towards -Y, PIECES maps a piece type to
fn(x, y, z, p, rng) -> objects; sets.py applies "rot".

Numbers over heads (they follow their owner and always face the camera):
  actor in a shot      "num": "1"  or  [["1", 0], ["0", 0.5]]  = changes at that share of the shot
  piece "person"       "num": "9000", "nums": [[line, share, "1" | null], ...]
  crowd of a set       "crowd_nums": [[first line, last line, "rand" | "1"], ...]
  piece "number"       "num"/"nums" as above, stands alone in the air at "at"; "scale"
Gold = many, orange = ten or fewer, red = one, pale red = zero.
"""
import math
import random

import bpy
import numpy as np

import props3d as P
import worlds2 as W2
from geo import Geo, mat
from props3d import BLACK, BRASS, DWOOD, STEEL, WHITE, WOOD, put, shared
from worlds2 import IRON, PAPER, UP, _light

# ================================================================ the numbers
_A = lambda cx, cz, rx, rz, a0, a1, n=14: [(cx + rx * math.cos(math.radians(a)), cz + rz * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]
STROKES = {   # centre lines in a box 0.62 wide, 1 high
    "0": [_A(0, .5, .29, .48, 0, 360, 28)],
    "1": [[(-.17, .78), (.04, .97), (.04, .08)], [(-.16, .02), (.24, .02)]],
    "2": [_A(0, .70, .28, .28, 165, -35) + [(-.27, .03), (.30, .03)]],
    "3": [_A(-.02, .74, .25, .24, 150, -80) + _A(-.02, .27, .29, .26, 80, -150)],
    "4": [[(.14, .02), (.14, .97), (-.29, .30), (.31, .30)]],
    "5": [[(.25, .97), (-.20, .97), (-.24, .55)] + _A(-.01, .32, .29, .31, 125, -150)],
    "6": [[(.16, .97), (-.12, .72)] + _A(0, .31, .28, .30, 160, 520, 26)],
    "7": [[(-.27, .97), (.28, .97), (-.08, .02)]],
    "8": [_A(0, .74, .23, .23, 0, 360, 22), _A(0, .27, .29, .26, 0, 360, 24)],
    "9": [_A(0, .69, .28, .29, 0, 360, 24), [(.28, .69), (.24, .35), (-.08, .02)]],
}
LOOK = {"many": ((1.0, .62, .07), 2.6), "few": ((1.0, .30, .03), 3.0), "one": ((1.0, .035, .03), 4.2), "zero": ((.62, .10, .10), 1.4)}
NUMS = []       # (object) that must turn to the camera
STANDING = []   # (holder, piece, set x offset) of the piece "number"


def kind_of(text):
    n = int(text)
    return "zero" if n == 0 else "one" if n == 1 else "few" if n <= 10 else "many"


def _corners(pts, limit=50):
    """Split a line at every corner sharper than `limit` degrees."""
    out, cur = [], [pts[0]]
    for k in range(1, len(pts)):
        cur.append(pts[k])
        if k + 1 < len(pts):
            a = math.atan2(pts[k][2] - pts[k - 1][2], pts[k][0] - pts[k - 1][0])
            b = math.atan2(pts[k + 1][2] - pts[k][2], pts[k + 1][0] - pts[k][0])
            if abs(math.degrees(math.remainder(b - a, 2 * math.pi))) > limit:
                out.append(cur)
                cur = [pts[k]]
    return out + [cur]


def _digits(text):
    def make():
        g, (col, glow) = Geo(), LOOK[kind_of(text)]
        m, back = mat(col, glow=glow), mat((.07, .012, .012), "leather")
        for q in (m,):
            q.cycles.emission_sampling = "NONE"   # they glow, but nobody has to compute a hundred lamps
        step, w = .86, (len(text) - 1) * .86
        for k, c in enumerate(text):
            for st in STROKES[c]:
                closed = len(st) > 20 and c in "08"
                pts = [(x - w / 2 + k * step, 0, z) for x, z in (st[:-1] if closed else st)]
                for part in [pts] if closed else _corners(pts):   # a tube folds up in a sharp corner, so every straight arm is its own
                    g.tube(part, .115, m, closed=closed, seg=10)
                    g.tube([(x, .10, z) for x, _, z in part], .20, back, closed=closed, seg=8)
                    if not closed:
                        for x, _, z in (part[0], part[-1]):
                            g.ball(.115, (x, 0, z), m)
                            g.ball(.20, (x, .10, z), back)
        return g
    return shared(("headnum", text), make)


def number(text, parent=None, at=(0, 0, 0), scale=1.0):
    o = put(_digits(text), "hn", at, 0, scale)
    o.parent = parent
    o.visible_shadow = False
    NUMS.append(o)
    return o


def face_camera(cam):
    for o in NUMS:
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = cam, "TRACK_NEGATIVE_Y", "UP_Z"


def _const(o, path):
    from render import all_fcurves
    for fc in all_fcurves(o.animation_data.action):
        if fc.data_path == path:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def play(parent, z, spans, scale=1.0, fps=24):
    """spans = [(f0, f1, text, pop)]: the number shows text from frame f0 until f1; pop = jumps in."""
    objs = {}
    for f0, f1, text, pop in spans:
        if text is None or f1 <= f0:
            continue
        if text not in objs:
            objs[text] = number(text, parent, (0, 0, z), scale)
            objs[text].hide_render = True
            objs[text].keyframe_insert("hide_render", frame=0)
        o = objs[text]
        for f, hid in ((f0, False), (f1, True)):
            o.hide_render = hid
            o.keyframe_insert("hide_render", frame=f)
        if pop:
            for df, s in ((0, 1.9), (.10, .85), (.20, 1.12), (.30, 1.0)):
                o.scale = (scale * s,) * 3
                o.keyframe_insert("scale", frame=f0 + df * fps)
    for o in objs.values():
        _const(o, "hide_render")


def head_z(parts, spec_acc=()):
    return 5.55 * parts["height"] + .55


def _cues(cues, f0, f1, dur):
    out = []
    for k, (text, share) in enumerate(cues):
        a = f0 + int(share * dur)
        b = f0 + int(cues[k + 1][1] * dur) if k + 1 < len(cues) else f1
        out.append((a, min(b, f1), text, k > 0))
    return out


def animate(cast, shots, crowd, set_specs, offsets, line_start, line_end, fps, last):
    """shots = [(f0, f1, actors)]. Called once by render.py when figures and camera exist."""
    fr = lambda sec: int(round(sec * fps)) + 1
    per = {}
    for f0, f1, actors in shots:
        for n, a in actors.items():
            if a.get("num") is not None:
                cues = a["num"] if isinstance(a["num"], list) else [[str(a["num"]), 0]]
                per.setdefault(n, []).extend((x, y, t, pop, a.get("num_z", 0), a.get("num_scale", 1.0)) for x, y, t, pop in _cues(cues, f0, f1, f1 - f0))
    for n, sp in per.items():
        for dz, sc in sorted({s[4:] for s in sp}):
            play(cast[n]["root"], head_z(cast[n]) + dz, [s[:4] for s in sp if s[4:] == (dz, sc)], 1.05 * sc, fps)

    def lines_to_spans(p):
        cues = ([[0, 0, str(p["num"])]] if p.get("num") is not None else []) + (p.get("nums") or [])
        sh = (list(p.get("show") or [None, None]) + [None, None])[:2]
        lo = fr(line_start(sh[0])) if sh[0] is not None else 1
        hi = fr(line_end(sh[1])) if sh[1] is not None else last + 5
        at = [fr(line_start(c[0]) + c[1] * (line_end(c[0]) - line_start(c[0]))) for c in cues]
        return [(max(lo, at[k]), min(hi, at[k + 1] if k + 1 < len(cues) else last + 5), c[2], k > 0) for k, c in enumerate(cues)]
    by_ox = {offsets[n]: s for n, s in (set_specs or {}).items() if s.get("crowd_nums")}
    for i, (parts, sp) in enumerate(crowd):
        if sp["do"] == "act":
            spans = lines_to_spans(sp["p"])
            if spans:
                play(parts["root"], head_z(parts) + sp["p"].get("num_z", 0), spans, sp["p"].get("num_scale", 1.05), fps)
        elif sp["ox"] in by_ox:
            rng, spans = random.Random(f"num{i}"), []
            for a, b, t in by_ox[sp["ox"]]["crowd_nums"]:
                text = str(rng.choice([rng.randint(12, 99), rng.randint(100, 999), rng.randint(1000, 9999)])) if t == "rand" else t
                spans.append((fr(line_start(a)), fr(line_end(b)), text, False))
            play(parts["root"], head_z(parts), spans, by_ox[sp["ox"]].get("num_scale", 1.05), fps)
    for holder, p, ox in STANDING:
        play(holder, 0, lines_to_spans(p), p.get("scale", 1.0), fps)


def number_piece(x, y, z, p, rng):
    h = bpy.data.objects.new("numhold", None)
    bpy.context.collection.objects.link(h)
    h.location = (x, y, z)
    STANDING.append((h, p, 0))
    return [h]


# ================================================================ things of ep31
def eclipse(x, y, z, p, rng):
    """Total eclipse in the sky: black moon, burning ring, soft corona rays; "r"; faces -Y (turn with rot 180 for the other side)."""
    R, g, out = p.get("r", 12.0), Geo(), []
    g.cyl(R, .4, (0, -.6, 0), mat((.002, .002, .004), "cloth"), r=UP, seg=72)
    out.append(put(g, "eclmoon", (x, y, z)))
    ring = Geo()
    m = mat((1.0, .74, .34), glow=9.0)
    ring.torus(R * 1.02, R * .045, (0, 0, 0), m, r=UP, seg=96)
    ring.ball(R * .13, (R * .73, -.3, R * .73), mat((1, .93, .78), glow=16.0), seg=16)   # diamond ring
    out.append(put(ring, "eclring", (x, y, z)))
    out[-1].visible_shadow = False
    # corona: one disc whose glow fades outwards, with uneven rays
    key = "ep31_corona"
    cm = bpy.data.materials.get(key)
    if not cm:
        cm = bpy.data.materials.new(key)
        cm.use_nodes = True
        nt = cm.node_tree
        nt.nodes.clear()
        N, L = nt.nodes.new, nt.links.new
        tc, sep = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ")
        L(tc.outputs["Object"], sep.inputs[0])

        def mth(op, a, b=0.0):
            q = N("ShaderNodeMath")
            q.operation = op
            for s, v in zip(q.inputs, (a, b)):
                if hasattr(v, "is_output"):
                    L(v, s)
                else:
                    s.default_value = v
            return q.outputs[0]
        X, Z = sep.outputs["X"], sep.outputs["Z"]
        rad = mth("SQRT", mth("ADD", mth("MULTIPLY", X, X), mth("MULTIPLY", Z, Z)))
        ang = mth("ARCTAN2", Z, X)
        rays = mth("ADD", mth("MULTIPLY", mth("SINE", mth("MULTIPLY", ang, 7.0)), .13), mth("MULTIPLY", mth("SINE", mth("MULTIPLY", ang, 17.0)), .07))
        fall = mth("SUBTRACT", 1.0, mth("DIVIDE", mth("SUBTRACT", rad, 1.0), mth("ADD", 1.15, rays)))   # 1 at the rim, 0 far out
        fall = mth("POWER", mth("MAXIMUM", fall, 0.0), 2.6)
        em, tr, mix, o = N("ShaderNodeEmission"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeOutputMaterial")
        em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, .66, .36, 1), 2.6
        L(fall, mix.inputs[0]), L(tr.outputs[0], mix.inputs[1]), L(em.outputs[0], mix.inputs[2]), L(mix.outputs[0], o.inputs["Surface"])
        cm.cycles.emission_sampling = "NONE"
    me = bpy.data.meshes.new("corona")
    me.from_pydata([(-2.7, 0, -2.7), (2.7, 0, -2.7), (2.7, 0, 2.7), (-2.7, 0, 2.7)], [], [(0, 1, 2, 3)])
    me.materials.append(cm)
    out.append(put(me, "corona", (x, y + .8, z), 0, R))
    out[-1].visible_shadow = False
    return out


def town_bus(x, y, z, p, rng):
    """Yellow town bus from the side, 21 long in x, driver on the right; "lit" windows, "luggage" on the roof. Door open at x + 6.6."""
    lit = p.get("lit", False)

    def make():
        g, yl, bk, st = Geo(), mat((.90, .50, .03), "leather"), mat((.03, .03, .035), "leather"), mat(STEEL, "metal")
        gl = mat((1.0, .80, .46), glow=1.3) if lit else mat((.16, .27, .34), "glass" if False else "leather")
        g.rbox((21, 6.6, 6.6), (0, 3.3, 4.6), yl, .75)
        g.rbox((3.0, 5.8, 3.0), (11.2, 3.3, 2.9), yl, .55)
        g.rbox((.3, 5.4, 2.3), (10.5, 3.3, 6.2), mat((.16, .27, .34), "leather"), .15)
        for zz in (2.6, 4.35):
            g.rbox((20.2, .14, .22), (-.1, -.05, zz), bk, .05)
        g.rbox((20.4, .12, .5), (-.1, -.03, 7.55), mat(WHITE), .05)
        for k in range(6):
            xx = -8.6 + k * 2.45
            g.rbox((2.05, .16, 1.9), (xx, -.03, 5.75), bk, .16)
            g.rbox((1.8, .2, 1.65), (xx, -.05, 5.75), gl, .12)
            g.box((1.8, .24, .07), (xx, -.06, 5.95), bk)
        g.rbox((2.7, .5, 5.4), (6.6, .1, 4.15), bk, .1)                      # open door: dark inside, steps, leaves folded out
        for k in range(3):
            g.rbox((2.3, .7, .16), (6.6, .1 + k * .3, 1.55 + k * .55), st, .04)
        for s in (-1, 1):
            g.rbox((.14, 1.2, 5.1), (6.6 + s * 1.4, -.65, 4.15), yl, .05)
            g.rbox((.16, .85, 3.0), (6.6 + s * 1.4, -.65, 4.7), mat((.16, .27, .34), "leather"), .05)
        g.rbox((1.4, .2, 1.8), (9.1, -.05, 5.8), bk, .14)
        g.rbox((1.2, .24, 1.6), (9.1, -.07, 5.8), gl, .12)
        for xx in (-6.6, 9.9):
            for yy in (.2, 6.4):
                g.cyl(1.35, .9, (xx, yy, 1.35), bk, r=UP, seg=30, edge=.2)
                g.cyl(.72, .95, (xx, yy - .02, 1.35), st, r=UP, seg=22)
                g.cyl(.22, 1.05, (xx, yy - .03, 1.35), mat((.6, .05, .04)), r=UP, seg=14)
            g.torus(1.62, .14, (xx, -.02, 1.35), bk, r=UP, arc=(0, 180), seg=22)
        for yy in (1.2, 5.4):
            g.cyl(.45, .3, (12.7, yy, 3.0), mat((1, .92, .66), glow=2.0) if lit else mat((.85, .84, .76)), r=(0, 1.57, 0), seg=20)
        g.rbox((.5, 6.6, .55), (12.8, 3.3, 1.55), st, .12)
        g.tube([(10.6, -.1, 6.4), (11.4, -.9, 6.6), (11.4, -.9, 5.9)], .07, bk, seg=7)
        g.rbox((.2, .5, 1.0), (11.4, -.9, 5.6), bk, .06)
        g.rbox((19, 5.2, .14), (0, 3.3, 8.0), st, .04)
        for s in (.9, 5.7):
            g.tube([(-9, s, 8.5), (9, s, 8.5)], .06, st, seg=6)
            for k in range(7):
                g.tube([(-9 + k * 3, s, 8.0), (-9 + k * 3, s, 8.5)], .05, st, seg=5)
        cols = [(.45, .16, .06), (.06, .22, .42), (.62, .08, .08), (.10, .34, .20), (.70, .46, .14), (.30, .12, .36)]
        xx = -8
        for k in range(6 if p.get("luggage", True) else 0):
            w, h = 2.0 + (k * 37 % 10) / 10, 1.1 + (k * 53 % 10) / 14
            g.rbox((w, 2.2, h), (xx + w / 2, 2.2 + (k % 2) * 1.6, 8.1 + h / 2), mat(cols[k], "leather"), .16)
            for q in (.25, .75):
                g.rbox((.14, 2.26, h + .04), (xx + w * q, 2.2 + (k % 2) * 1.6, 8.1 + h / 2), mat((.75, .58, .28), "leather"), .03)
            xx += w + .35
        return g
    out = [put(shared(("townbus", lit, p.get("luggage", True)), make), "townbus", (x, y, z))]
    import sets
    out.append(sets._text("bustext", p.get("text", "BRICKHOLLOW TOWN BUS"), (x - 1.5, y - .13, z + 3.15), .82, (.03, .03, .035, 1), emit=0))
    return out


def clothes_wagon(x, y, z, p, rng):
    """Red pull wagon with a whole wardrobe: heaps of clothes, shoes, a lamp, hangers and a mirror."""
    g, rd, bk = Geo(), mat((.70, .03, .03)), mat(BLACK)
    g.rbox((5.0, 2.8, .9), (0, 0, 1.45), rd, .12)
    for xx in (-1.7, 1.7):
        for yy in (-1.35, 1.35):
            g.cyl(.62, .3, (xx, yy, .62), bk, r=UP, seg=22)
            g.cyl(.3, .34, (xx, yy, .62), mat(WHITE), r=UP, seg=14)
    g.tube([(-2.5, 0, 1.2), (-4.2, 0, 2.6)], .08, bk, seg=8)
    g.tube([(-4.2, -.45, 2.6), (-4.2, .45, 2.6)], .1, bk, seg=8)
    cols = [(.05, .36, .12), (.75, .10, .08), (.08, .20, .55), (.85, .62, .10), (.45, .12, .50), (.82, .80, .74), (.03, .03, .04), (.90, .40, .10)]
    for k in range(26):
        lay = k // 7
        a, w = k * 2.399, 1.7 - lay * .32
        g.ball(.72, (w * math.cos(a), .8 * w * .62 * math.sin(a), 2.15 + lay * .72), mat(cols[k % 8], "knit" if k % 3 else "cloth"), scale=(1.3, .95, .55), r=(0, .25 * math.sin(k), a), seg=12)
    for k in range(5):   # sleeves and trouser legs hanging over the side
        xx = -1.9 + k * .95
        g.tube([(xx, -1.0, 2.3), (xx + .1, -1.55, 2.0), (xx + .15, -1.62, 1.1 - .12 * (k % 3))], [.26, .24, .2], mat(cols[(k * 3 + 1) % 8], "cloth"), seg=10)
    g.cyl(.10, 2.6, (1.6, .5, 4.6), mat(BRASS, "metal"), seg=10)
    g.zloft([(0, .95, .95), (1.0, .5, .5)], mat((.92, .82, .55), "cloth"), at=(1.6, .5, 5.7), e=2, seg=22)
    for s in (-1, 1):
        g.rbox((.75, .34, .34), (-1.2 + s * .45, -.7, 4.55 + .1 * s), mat((.8, .8, .78)), .12, r=(0, .15 * s, .3))
    return [put(g, "clotheswagon", (x, y, z))]


LOAF, CRUST = (.62, .33, .10), (.42, .19, .05)


def _loaf(g, at, k):
    x, y, z = at
    m, c = mat(LOAF if k % 3 else (.72, .47, .20), "knit"), mat(CRUST, "leather")
    if k % 4 == 0:     # baguettes in a basket
        for q in range(3):
            g.rings([((x - .9 + t * 1.8, y + (q - 1) * .32, z + .22 + .10 * (q == 1)), np.array([0, 1., 0]), np.array([0, 0, 1.]), r, r) for t, r in ((0, .05), (.12, .2), (.5, .24), (.88, .2), (1, .05))], m, seg=10)
    elif k % 4 == 1:   # round loaf with a cross
        g.ball(.72, (x, y, z + .32), m, scale=(1, .9, .62), seg=16)
        for r in (0, 1.57):
            g.rbox((1.0, .09, .08), (x, y, z + .75), c, .03, r=(0, 0, r + .4))
    elif k % 4 == 2:   # tin loaf
        g.rbox((1.5, .9, .75), (x, y, z + .38), m, .25)
        for q in range(3):
            g.rbox((.09, .7, .06), (x - .4 + q * .4, y, z + .76), c, .02, r=(0, 0, .3))
    else:              # rolls
        for q in range(5):
            g.ball(.32, (x - .64 + (q % 3) * .62, y - .25 + (q // 3) * .5, z + .22), m, scale=(1, 1, .75), seg=10)


def bread_shelf(x, y, z, p, rng):
    """Bakery wall shelf full of bread, back at y: "w", "h"."""
    w, h, g, wd = p.get("w", 8.0), p.get("h", 8.0), Geo(), mat(WOOD, "wood")
    g.rbox((w, .2, h), (0, -.1, h / 2), mat(DWOOD, "wood"), .05)
    for s in (-1, 1):
        g.rbox((.3, 1.7, h), (s * (w / 2 - .15), -.9, h / 2), wd, .06)
    n, k = int(h // 1.9), int(rng.random() * 4)
    for i in range(n + 1):
        zz = .3 + i * (h - .5) / n
        g.rbox((w, 1.7, .2), (0, -.9, zz), wd, .04)
        g.rbox((w - .5, .1, .3), (0, -1.75, zz + .15), wd, .03)
        if i < n:
            m = int((w - .8) // 2.0)
            for j in range(m):
                _loaf(g, (-(m - 1) + j * 2.0, -.95, zz + .1), k)
                k += 1 if j % 2 else 2
    return [put(g, "breadshelf", (x, y, z))]


def cake_counter(x, y, z, p, rng):
    """Bakery counter "w" wide, 3.3 high, 2.4 deep (front at y - 1.2): glass front with cakes, donuts, till on the right."""
    w, g = p.get("w", 11.0), Geo()
    wd, top = mat((.50, .62, .58)), mat((.62, .40, .20), "wood")
    g.rbox((w, 2.3, 1.1), (0, 0, .55), wd, .08)
    g.rbox((w + .3, 2.6, .25), (0, 0, 3.3), top, .08)
    g.rbox((w - .3, .15, 2.1), (0, 1.0, 2.1), mat((.86, .82, .72)), .03)
    for s in (-1, 1):
        g.rbox((.25, 2.2, 2.2), (s * (w / 2 - .13), 0, 2.15), wd, .05)
    g.box((w - .5, 1.6, .07), (0, .1, 2.2), mat(STEEL, "metal"))
    cols = [(.80, .22, .34), (.30, .13, .05), (.90, .80, .55), (.45, .62, .30), (.88, .52, .12)]
    n = int((w - 1) // 1.25)
    for i in range(n):
        xx = -(n - 1) * 1.25 / 2 + i * 1.25
        g.cyl(.48, .5, (xx, -.2, 1.42), mat(cols[i % 5], "knit"), seg=22, edge=.1)
        g.cyl(.5, .1, (xx, -.2, 1.70), mat((.94, .90, .82)), seg=22)
        g.ball(.1, (xx, -.2, 1.80), mat((.75, .02, .04)), seg=8)
        g.torus(.3, .17, (xx, -.2, 2.42), mat(cols[(i + 2) % 5]), seg=18)
        g.rbox((.5, .04, .26), (xx, -.98, 1.28), mat(WHITE), .02)
    gl = shared(("counterglass", round(w, 1)), lambda: _glass_panel(w - .4, 2.1))
    till = Geo()
    till.rbox((1.5, 1.2, .7), (0, 0, .35), mat((.45, .08, .07)), .12)
    till.rbox((1.2, .5, .8), (0, .2, 1.0), mat((.45, .08, .07)), .1, r=(-.3, 0, 0))
    till.rbox((.9, .1, .35), (0, -.12, 1.15), mat((.3, .9, .5), glow=.8), .03, r=(-.3, 0, 0))
    for i in range(9):
        till.cyl(.08, .08, (-.3 + (i % 3) * .3, -.45 + (i // 3) * .2, .74), mat(WHITE), seg=10)
    return [put(g, "cakecounter", (x, y, z)), put(gl, "counterglass", (x, y - 1.05, z + 2.15)), put(till, "till", (x + w / 2 - 1.3, y, z + 3.42))]


def _glass_panel(w, h):
    g = Geo()
    g.box((w, .04, h), (0, 0, 0), mat((.80, .92, .95), "glass"))
    return g


def eye_chart(x, y, z, p, rng):
    """Eye test chart on a wall, centre z: letters get smaller."""
    import sets
    g = Geo()
    g.rbox((3.0, .15, 4.4), (0, 0, 0), mat(WHITE), .05)
    g.rbox((3.2, .12, .25), (0, 0, 2.2), mat((.05, .05, .06)), .04)
    out, zz = [put(g, "eyechart", (x, y, z))], 1.25
    for row, s in (("E", 1.15), ("F P", .80), ("T O Z", .56), ("L P E D", .42), ("P E C F D", .32)):
        out.append(sets._text("ect", row, (x, y - .1, z + zz), s, (.02, .02, .03, 1), emit=0))
        zz -= s * .55 + .42
    return out


def hospital_bed(x, y, z, p, rng):
    """Hospital bed, head end on the left (-x), 9 long, mattress top at z 2.5; raised head part, white rails, blue blanket."""
    g, wh, st = Geo(), mat((.88, .90, .92)), mat(STEEL, "metal")
    g.rbox((9.0, 4.2, .35), (0, 0, 1.55), wh, .1)
    g.rbox((6.6, 3.9, .75), (1.15, 0, 2.1), mat((.90, .92, .94), "cloth"), .25)
    g.rbox((3.6, 3.9, .7), (-3.1, 0, 3.0), mat((.90, .92, .94), "cloth"), .25, r=(0, .72, 0))
    g.rbox((2.4, 3.0, .7), (-3.9, 0, 4.05), mat((.97, .97, .98), "cloth"), .32, r=(0, .72, 0))
    g.rbox((5.4, 4.15, .5), (1.85, 0, 2.42), mat((.26, .52, .74), "knit"), .22)
    g.rbox((1.0, 4.2, .52), (-.6, 0, 2.46), mat((.95, .95, .96), "cloth"), .2)
    for s, hh in ((-1, 5.2), (1, 3.6)):
        g.rbox((.28, 4.4, hh - 1.2), (s * 4.7, 0, 1.2 + (hh - 1.2) / 2), wh, .12)
        for yy in (-1.9, 1.9):
            g.cyl(.09, 1.3, (s * 4.3, yy, .85), st, seg=8)
            g.cyl(.26, .2, (s * 4.3, yy, .26), mat(BLACK), r=UP, seg=14)
    for zz in (2.9, 3.4):
        g.tube([(-.6, 2.15, zz), (3.4, 2.15, zz)], .06, st, seg=7)
    return [put(g, "hospbed", (x, y, z))]


def monitor_cart(x, y, z, p, rng):
    """Heart monitor on a wheeled stand and a drip bag."""
    g, st = Geo(), mat(STEEL, "metal")
    g.cyl(.08, 5.0, (0, 0, 2.6), st, seg=8)
    for a in range(5):
        g.tube([(0, 0, .3), (.9 * math.cos(a * 1.257), .9 * math.sin(a * 1.257), .15)], .07, st, seg=6)
    g.rbox((2.2, .7, 1.6), (0, -.1, 5.0), mat((.82, .85, .86)), .14)
    g.rbox((1.8, .1, 1.2), (0, -.46, 5.05), mat((.01, .05, .04), glow=.3), .05)
    pts = [(-.8, 0), (-.4, 0), (-.28, .12), (-.18, 0), (-.08, -.1), (.02, .45), (.12, -.2), (.2, 0), (.45, 0), (.55, .1), (.65, 0), (.8, 0)]
    g.tube([(a, -.53, 5.05 + b) for a, b in pts], .03, mat((.1, 1.0, .35), glow=3.0), seg=5)
    g.tube([(1.6, 0, .2), (1.6, 0, 7.2), (2.2, 0, 7.2)], .06, st, seg=7)
    g.rbox((.7, .25, 1.2), (2.1, 0, 6.4), mat((.80, .90, .94), "leather"), .12)
    return [put(g, "monitorcart", (x, y, z))]


def motes(x, y, z, p, rng):
    """Dust that floats in the dark: tiny faint points, "w", "d", "h", "count"."""
    g, m = Geo(), mat((.55, .30, .28), glow=.5)
    m.cycles.emission_sampling = "NONE"
    for _ in range(p.get("count", 20)):
        g.ball(rng.uniform(.012, .035), (rng.uniform(-.5, .5) * p.get("w", 12), rng.uniform(-.5, .5) * p.get("d", 8), rng.uniform(0, 1) * p.get("h", 10)), m, seg=5)
    return [put(g, "motes", (x, y, z))]


def telescope(x, y, z, p, rng):
    """Brass telescope on a tripod, looks up towards -y."""
    g, br = Geo(), mat(BRASS, "metal")
    for a in (.5, 2.6, 4.7):
        g.tube([(0, 0, 3.2), (1.3 * math.cos(a), 1.3 * math.sin(a), 0)], .09, mat(WOOD, "wood"), seg=7)
    for t, r in ((-.9, .22), (.3, .30), (1.6, .38)):
        c, s = math.cos(.7), math.sin(.7)
        g.cyl(r, 1.3, (0, -t * c, 3.6 + t * s), br, r=(math.pi / 2 - .7, 0, 0), seg=20)
    return [put(g, "telescope", (x, y, z))]


PIECES = {"number": number_piece, "eclipse": eclipse, "town_bus": town_bus, "clothes_wagon": clothes_wagon, "bread_shelf": bread_shelf, "cake_counter": cake_counter,
          "eye_chart": eye_chart, "hospital_bed": hospital_bed, "monitor_cart": monitor_cart, "motes": motes, "telescope": telescope}


# ---------------------------------------------------------------- held things and what people wear on the eyes
def _h_crushed(g):
    """Cardboard eclipse glasses somebody sat on."""
    c = mat((.80, .16, .10), "leather")
    for s in (-1, 1):
        g.rbox((.55, .06, .40), (s * .30, -.15, -.05 + .10 * s), c, .04, r=(.3 * s, .5 * s, .35 * s))
        g.rbox((.36, .09, .24), (s * .30, -.16, -.05 + .10 * s), mat((.02, .02, .03)), .03, r=(.3 * s, .5 * s, .35 * s))
        g.rbox((.75, .05, .12), (s * .75, .10, .16 * s), c, .03, r=(.2, -.7 * s, .6))


def _h_clipboard(g):
    g.rbox((1.1, .08, 1.5), (0, -.2, -.1), mat(WOOD, "wood"), .05)
    g.rbox((.95, .04, 1.25), (0, -.26, -.15), mat(PAPER), .02)
    g.rbox((.45, .1, .15), (0, -.27, .58), mat(STEEL, "metal"), .04)
    for k in range(5):
        g.box((.7, .01, .04), (0, -.29, .3 - k * .2), mat((.2, .2, .25)))


def _h_pan(g):
    """Frying pan with a pancake."""
    g.cyl(.80, .14, (0, -.95, -.05), mat((.04, .04, .05), "metal"), seg=28, edge=.05)
    g.torus(.80, .05, (0, -.95, .03), mat((.04, .04, .05), "metal"), seg=28)
    g.tube([(0, -.2, 0), (0, .35, .03)], .09, mat(BLACK), seg=8)
    g.cyl(.62, .12, (0, -.95, .08), mat((.80, .50, .17), "knit"), seg=26, edge=.05)


def _h_letters(g):
    for k in range(4):
        g.rbox((1.0, .05, .66), (.04 * k, -.2 - .06 * k, .05 * k), mat([PAPER, (.80, .70, .52), WHITE, (.70, .80, .88)][k]), .02, r=(0, .1 * k - .15, 0))


P.HELD.update({"crushed_glasses": _h_crushed, "crushed_glasses_up": W2._up(_h_crushed), "clipboard": W2._up(_h_clipboard), "pan": _h_pan, "letters": W2._up(_h_letters)})


def eyewear(g, kind, HZ, spec):
    """acc "eclipse_glasses" (cardboard, black foil) and "sunglasses" on a head."""
    card = kind == "eclipse_glasses"
    fm = mat(spec.get("card", (.82, .14, .10)) if card else (.02, .02, .025), "leather" if card else "plastic")
    lm = mat((.012, .012, .02), "leather" if card else "plastic")
    for s in (-1, 1):
        g.rbox((.50, .07, .40) if card else (.46, .07, .36), (s * .245, -.74, HZ + .035), fm, .05 if card else .12, r=(0, 0, s * .16))
        g.rbox((.35, .10, .25), (s * .245, -.755, HZ + .035), lm, .05 if card else .1, r=(0, 0, s * .16))
        g.tube([(s * .47, -.68, HZ + .06), (s * .68, -.45, HZ + .08), (s * .76, .02, HZ + .06)], .03, fm, seg=6)
    g.rbox((.14, .07, .16), (0, -.755, HZ + .06), fm, .03)
