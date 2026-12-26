"""Models for whole story worlds: houses that walk, a town tied together by red threads, a harbor under a big light.

Same conventions as props3d.py (figure scale, front towards -Y, one object per rigid part). PIECES maps a piece type to
fn(x, y, z, p, rng) -> list of objects; sets.py looks new types up here. Moving things (walking houses, red threads,
falling drops) are animated by animate_legs / tie_threads / loops at the end of the file.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import props3d as P
from geo import Geo, mat
from props3d import BLACK, BRASS, DWOOD, STEEL, WHITE, WOOD, dark, light, put, shared

RED = (.62, .02, .03)


# ---------------------------------------------------------------- houses on legs
LEG = 6.4          # length of thigh and shin
LEGHOUSES = []     # (parts, spec, set x offset)
HOUSE_W = 14.0


def _cottage(k):
    """Small family house as a mesh, front wall at y = -7 so that it turns around its middle."""
    def make():
        rng = random.Random(f"cottage{k}")
        wall = [(.82, .60, .26), (.30, .50, .66), (.72, .36, .32), (.40, .56, .38), (.80, .76, .66), (.52, .38, .60), (.78, .46, .20)][k % 7]
        roof = [(.24, .055, .04), (.07, .11, .17), (.12, .075, .05)][k % 3]
        o, _ = P.house(0, 0, rng, detail=False, lit=True, width=HOUSE_W, wall=wall, roof=roof)
        me = o.data
        bpy.data.objects.remove(o)
        g = Geo()
        # flower pots and a swinging lantern on the front, floor beams underneath
        for sx in (-5.6, 5.6):
            g.cyl(.35, .6, (sx, -.8, 1.35), mat((.45, .16, .08)), r2=.45, seg=12)
            for j in range(7):
                g.ball(.2, (sx + .3 * math.cos(j), -.8 + .3 * math.sin(j), 1.85 + .12 * (j % 3)), mat([(.8, .1, .15), (.9, .6, .1), (.08, .28, .06)][j % 3]), seg=7)
        for yy in (1.5, 7, 12.5):
            g.rbox((HOUSE_W + 1.6, .9, .8), (0, yy, -.35), mat(DWOOD, "wood"), .12)
        extra = put(g, "extra", (0, 0, 0))
        body = bpy.data.objects.new("cot", me)
        bpy.context.collection.objects.link(body)
        with bpy.context.temp_override(active_object=body, selected_editable_objects=[body, extra], object=body):
            bpy.ops.object.join()
        out = body.data
        bpy.data.objects.remove(body)
        return out
    key = ("cottage", k % 7)
    if key not in P._shared:
        P._shared[key] = make()
    return P._shared[key]


def _leg_parts():
    def thigh():
        g, w = Geo(), mat((.34, .19, .09), "wood")
        g.zloft([(-LEG, .5, .5), (-LEG * .6, .62, .62), (-1, .72, .72), (0, .6, .6)], w, e=2.4, seg=14)
        g.ball(.85, (0, 0, 0), mat(DWOOD, "wood"), seg=14)
        for q in (-1.6, -LEG + 1.1):
            g.torus(.7, .1, (0, 0, q), mat((.12, .12, .13), "metal"), seg=16)
        return g

    def shin():
        g, w = Geo(), mat((.40, .23, .11), "wood")
        g.ball(.8, (0, 0, 0), mat(DWOOD, "wood"), seg=14)
        g.cyl(.3, 1.9, (0, 0, 0), mat((.12, .12, .13), "metal"), r=(0, 1.57, 0), seg=12)
        g.zloft([(-LEG + .3, .38, .38), (-LEG * .5, .5, .5), (0, .6, .6)], w, e=2.4, seg=14)
        return g

    def foot():   # broad wooden foot with three toes
        g, w = Geo(), mat((.34, .19, .09), "wood")
        g.ball(.55, (0, 0, .55), mat(DWOOD, "wood"), seg=12)
        g.rbox((1.7, 1.8, .55), (0, 0, .28), w, .2)
        for k in (-1, 0, 1):
            g.rbox((.55, 1.5, .5), (k * .6, -1.3, .25), w, .2, r=(0, 0, k * -.22))
        return g
    return [shared(("leg", n), f) for n, f in (("thigh", thigh), ("shin", shin), ("foot", foot))]


def leg_house(x, y, z, p, rng, name="leghouse"):
    """House on four jointed legs. up 0 = sits on the ground with folded legs, 1 = stands (floor 9.5 high)."""
    root = bpy.data.objects.new(f"{name}_root", None)
    bpy.context.collection.objects.link(root)
    k = int(p.get("style", rng.randrange(7)))
    body = put(_cottage(k), f"{name}_body", (0, 0, 0))
    body.parent = root
    legs, objs = [], [body]
    for i, (sx, sy) in enumerate(((-1, -1), (1, 1), (1, -1), (-1, 1))):
        q = [put(me, f"{name}_l{i}{n}", (0, 0, 0)) for n, me in enumerate(_leg_parts())]
        for o in q:
            o.parent = root
            o.rotation_mode = "QUATERNION"
        legs.append((sx, sy, q))
        objs += q
    if p.get("sign"):   # shop board under the eaves, moves with the house
        g = Geo()
        g.rbox((7.4, .3, 1.7), (0, 0, 0), mat((.30, .13, .05), "wood"), .08)
        g.rbox((7.0, .34, 1.35), (0, 0, 0), mat((.90, .84, .68)), .05)
        o = put(g, f"{name}_sign", (0, -1.75, 9.6))
        t = P.text(p["sign"], (0, -1.97, 9.6), 1.15, (.45, .05, .03), .3)
        o2 = put(o.data, f"{name}_sign2", (0, 14.4, 8.6))   # and one on the back
        t2 = P.text(p["sign"], (0, 14.65, 8.6), 1.15, (.45, .05, .03), .3, rot=math.pi)
        for q in (o, t, o2, t2):
            q.parent = body
        objs += [o, t, o2, t2]
    root.location = (x, y, z)
    root.rotation_euler.z = math.radians(p.get("rot", 0))
    s = p.get("scale", 1.0)
    root.scale = (s, s, s)
    q = {"root": root, "body": body, "legs": legs, "objs": objs, "moving": [body] + [o for _, _, l in legs for o in l]}
    _pose_legs(q, p.get("up", 1.0), None)
    return q


def _pose_legs(q, up, phase, stance=.62, stride=9.0):
    """phase = gait cycles walked so far (None = stands)."""
    bz = 9.5 * up + (.35 * abs(math.sin(phase * 2 * math.pi)) if phase is not None else 0)
    q["body"].location = (0, -7.0, bz + .75 * (1 - up) * 0)
    if phase is not None:
        q["body"].rotation_euler = (0, .035 * math.sin(phase * 2 * math.pi), 0)
    else:
        q["body"].rotation_euler = (0, 0, 0)
    for i, (sx, sy, (th, sh, ft)) in enumerate(q["legs"]):
        H = Vector((sx * (HOUSE_W / 2 + .7), sy * 5.2, bz + .9))
        fx, fy, fz = sx * (HOUSE_W / 2 + 1.7 + 1.6 * (1 - up)), sy * 5.6, 0.0
        if phase is not None:
            c = (phase + (0 if i < 2 else .5)) % 1
            if c < stance:
                fy += stride * (c / stance - .5)
            else:
                m = (c - stance) / (1 - stance)
                fy += stride * (.5 - m)
                fz = 2.6 * math.sin(m * math.pi)
        A = Vector((fx, fy, fz + .55))
        d = A - H
        dist = min(d.length, 2 * LEG - .05)
        u = d.normalized()
        out = Vector((sx * .75, sy * .55, 1.0 if up < .5 else .35))
        perp = (out - u * out.dot(u)).normalized()
        K = H + u * dist / 2 + perp * math.sqrt(max(0, LEG ** 2 - dist ** 2 / 4))
        for o, a, b in ((th, H, K), (sh, K, A)):
            o.location = a
            r = (b - a).to_track_quat("-Z", "Y")
            if o.rotation_quaternion.dot(r) < 0:
                r.negate()
            o.rotation_quaternion = r
        ft.location = (fx, fy, fz)


def animate_legs(fps, last_frame, line_start, line_end):
    """acts: [{"line", "t", "to": [x, y], "rot", "up", "dur"}]; walks with real steps, turns into its direction."""
    import render
    for q, p, ox in LEGHOUSES:
        x, y, z = (list(p.get("at", [0, 0])) + [0, 0, 0])[:3]
        now = {"x": ox + x, "y": y, "rot": p.get("rot", 0), "up": p.get("up", 1.0)}
        segs = []
        for a in sorted(p.get("acts", []), key=lambda a: (a["line"], a.get("t", 0))):
            t0 = line_start(a["line"]) + a.get("t", 0) * (line_end(a["line"]) - line_start(a["line"]))
            goal = dict(now, **{k: a[k] for k in ("rot", "up") if k in a})
            if "from" in a:
                now = dict(now, x=ox + a["from"][0], y=a["from"][1])
            if "to" in a:
                goal.update(x=ox + a["to"][0], y=a["to"][1])
                if "rot" not in a:
                    goal["rot"] = math.degrees(math.atan2(goal["x"] - now["x"], -(goal["y"] - now["y"])))
                    if a.get("cut", True):
                        now = dict(now, rot=goal["rot"])
            segs.append((t0, max(a.get("dur", 1.5), .05), now, goal))
            now = goal
        root, s = q["root"], p.get("scale", 1.0)
        rest = segs[0][2] if segs else now
        frames = {1}
        for t0, dur, *_ in segs:
            a, b = int(t0 * fps) + 1, int((t0 + dur) * fps) + 2
            frames |= {max(1, a - 1)} | set(range(max(1, a), min(b, last_frame) + 1, 2)) | {min(b, last_frame + 1)}
        for f in sorted(frames):
            t, st, ph = (f - 1) / fps, rest, None
            for t0, dur, a, b in segs:
                if t >= t0 - 1e-6:
                    m = min(1.0, (t - t0) / dur)
                    dist = math.hypot(b["x"] - a["x"], b["y"] - a["y"])
                    k = m if dist else m * m * (3 - 2 * m)
                    st = {n: a[n] + (b[n] - a[n]) * k for n in a}
                    ph = dist * m / (9.0 / .62 * s) + p.get("phase", 0) if dist and m < 1 else None
            _pose_legs(q, st["up"], ph)
            root.location = (st["x"], st["y"], z)
            root.rotation_euler = (0, 0, math.radians(st["rot"]))
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_euler", frame=f)
            for o in q["moving"]:
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("rotation_euler" if o is q["body"] else "rotation_quaternion", frame=f)
        for o in [root] + q["moving"]:
            render.set_interp(o, "LINEAR")
        if p.get("show"):
            import sets
            a, b = (list(p["show"]) + [None, None])[:2]
            sets._show_keys(q["objs"], [(int(line_start(a or 0) * fps) + 1, int(line_end(b) * fps) + 1 if b is not None else 10 ** 9)], last_frame)
            for o in q["objs"]:
                _constant_hide(o)


def _constant_hide(o):
    import render
    for fc in render.all_fcurves(o.animation_data.action):
        if fc.data_path == "hide_render":
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"


# ---------------------------------------------------------------- the house with the red door
MAW = dict(w=22.0, d=30.0, h=16.6, dw=6.4, dh=7.6, ex=5.6, ez=12.6, ew=4.6, eh=5.2)   # door and eye openings


def maw_house(x, y, z, p, rng, name="maw"):
    """Milo's house: wide red door with a long hallway behind it, two upstairs windows, white gingerbread trim.
    By day a cosy house; from the right spot it is a face with an open mouth."""
    m, g = MAW, Geo()
    w, d, h, dw, dh = m["w"], m["d"], m["h"], m["dw"], m["dh"]
    wall, wm = (.80, .70, .52), mat((.80, .70, .52))
    trim, base = mat(WHITE), 0.35
    top = base + h
    g.rbox((w + .5, .6, base + .1), (0, .1, base / 2), mat((.34, .33, .33), "brick"), .05)
    holes = [(-dw / 2, dw / 2, base, base + dh)] + [(s * m["ex"] - m["ew"] / 2, s * m["ex"] + m["ew"] / 2, m["ez"] - m["eh"] / 2, m["ez"] + m["eh"] / 2) for s in (-1, 1)]
    xs = sorted({-w / 2, w / 2} | {v for q in holes for v in q[:2]})
    zs = sorted({base, top} | {v for q in holes for v in q[2:]})
    for a, b in zip(xs, xs[1:]):
        for c, e in zip(zs, zs[1:]):
            mx, mz = (a + b) / 2, (c + e) / 2
            if any(q[0] < mx < q[1] and q[2] < mz < q[3] for q in holes):
                continue
            g.box((b - a, .4, e - c), (mx, .2, mz), wm)
            n = max(1, round((e - c) / .55))
            for k in range(n):
                g.box((b - a, .1, (e - c) / n + .05), (mx, -.03, c + (k + .5) * (e - c) / n), wm, r=(-.13, 0, 0))
    for sx in (-1, 1):
        g.box((.4, d, h), (sx * (w / 2 - .2), d / 2, base + h / 2), wm)
        g.box((.7, .4, h), (sx * (w / 2 - .25), -.12, base + h / 2), trim)
    g.box((w, .4, h), (0, d - .2, base + h / 2), wm)
    rise, over, rc = 8.2, 1.4, (.20, .05, .045)
    slope = rise / (w / 2)   # gable to the front: ridge along y
    for s in (-1, 1):
        ln = math.hypot(w / 2 + over, rise + over * slope)
        ang = math.atan2(rise, w / 2)
        n = int(ln / .9)
        for k in range(n):
            t = (k + .5) / n
            g.box((ln / n + .25, d + 3.0, .18), (s * (w / 2 + over) * (1 - t), d / 2, top - over * slope + (rise + over * slope) * t + .1), mat(rc, "shingle"), r=(0, s * ang, 0))
        g.box((ln, .3, .8), (s * (w / 2 + over) / 2, -1.5 - .02 * s, top - over * slope + (rise + over * slope) / 2 - .25), trim, r=(0, s * ang, 0))
        for k in range(9):   # scalloped barge boards
            t = (k + .5) / 9
            g.cyl(.34, .26, (s * (w / 2 + over) * (1 - t), -1.52 - .03 * s, top - over * slope + (rise + over * slope) * t - .72), trim, r=(1.57, 0, 0), seg=12)
    g.poly([(-w / 2, top), (w / 2, top), (0, top + rise)], .4, wm, at=(0, 0, 0))
    g.cyl(1.15, .3, (0, -.1, top + 3.1), trim, r=(1.57, 0, 0), seg=24)
    g.cyl(.9, .34, (0, -.12, top + 3.1), mat((.10, .16, .24), "leather"), r=(1.57, 0, 0), seg=24)
    g.box((w + .4, .35, .5), (0, -.15, top), trim)
    # eyes: deep window niches with a warm back wall, round tops
    for s in (-1, 1):
        ex, ez, ew, eh = s * m["ex"], m["ez"], m["ew"], m["eh"]
        warm = mat((1.0, .66, .26), glow=p.get("eyes", 1.6))
        g.box((ew, .1, eh), (ex, 3.4, ez), warm)
        for q in (-1, 1):
            g.box((.1, 3.4, eh), (ex + q * ew / 2, 1.8, ez), mat((.72, .52, .30)))
            g.box((.45, .5, eh + .2), (ex + q * (ew / 2 + .2), -.2, ez), trim)
            # corner fillers give the opening a round top
            pts = [(q * ew / 2, eh / 2), (q * ew / 2, eh / 2 - 1.9)] + [(q * (ew / 2) * math.sin(a), eh / 2 - 1.9 + 1.9 * math.cos(a)) for a in np.linspace(1.45, .05, 7)] + [(0, eh / 2)]
            g.poly(pts if q < 0 else pts[::-1], .4, wm, at=(ex, -.05, ez))
        g.torus(1, .2, (ex, -.2, ez + eh / 2 - 1.9), trim, r=(1.57, 0, 0), arc=(0, 180), sc=(ew / 2 + .12, 1.98), seg=30)
        for zz in (ez - eh / 2, ez + eh / 2):
            g.box((ew, 3.4, .1), (ex, 1.8, zz), mat((.72, .52, .30)))
        g.rbox((ew + 1.3, 1.0, .35), (ex, -.4, ez - eh / 2 - .15), trim, .08)
    # doorway: casing, red double door is a separate piece (maw_door), gingerbread points above, pickets below
    for s in (-1, 1):
        g.box((.55, .6, dh + .3), (s * (dw / 2 + .25), -.2, base + dh / 2), trim)
        g.cyl(.22, .7, (s * (dw / 2 + 1.7), -.6, base + 5.6), mat((1, .7, .35), glow=6), r2=.3, seg=8)
        g.cyl(.42, .2, (s * (dw / 2 + 1.7), -.6, base + 6.05), mat(BLACK), r2=.1, seg=8)
        g.box((.14, .6, .14), (s * (dw / 2 + 1.7), -.3, base + 6.2), mat(BLACK))
    g.box((dw + 1.7, .7, .6), (0, -.25, base + dh + .3), trim)
    for k in range(7):   # small scallops of the trim (the real teeth are the piece maw_teeth)
        g.cyl(.40, .22, (-dw / 2 + .46 + k * (dw - .92) / 6, -.15, base + dh), trim, r=(1.57, 0, 0), seg=14)
    # hallway inside
    pink, L = mat((.62, .30, .30)), 26.0
    for s in (-1, 1):
        g.box((.25, L, dh + .4), (s * (dw / 2 + .55), .4 + L / 2, base + dh / 2), pink)
        g.box((.1, L, 2.4), (s * (dw / 2 + .40), .4 + L / 2, base + 1.2), mat((.46, .19, .19), "wood"))
        g.box((.16, L, .16), (s * (dw / 2 + .36), .4 + L / 2, base + 2.45), trim)
        for k in range(15):   # white banister posts along both walls
            yy = 2.2 + k * 1.6
            g.zloft([(0, .15, .15), (.5, .09, .09), (1.2, .16, .16), (1.9, .08, .08), (2.7, .12, .12)], trim, at=(s * (dw / 2 - .1), yy, base), e=2, seg=10)
        g.rbox((.32, L - 3, .22), (s * (dw / 2 - .1), 13.4, base + 2.8), trim, .08)
        for k, col in enumerate(((.5, .3, .1), (.2, .3, .4), (.45, .12, .1), (.25, .38, .2))):   # family pictures
            yy, zz = 5.5 + k * 5.2, base + 4.9
            g.rbox((.14, 1.9, 2.3), (s * (dw / 2 + .37), yy, zz), mat((.35, .2, .07), "wood"), .04)
            g.box((.05, 1.5, 1.9), (s * (dw / 2 + .28), yy, zz), mat(light(col, .3)))
            g.ball(.42, (s * (dw / 2 + .27), yy, zz + .2), mat((.75, .48, .34)), scale=(.1, 1, 1.2), seg=12)
            g.ball(.62, (s * (dw / 2 + .27), yy, zz - .7), mat(col), scale=(.1, 1, .7), seg=12)
    g.box((dw + 1.3, L, .3), (0, .4 + L / 2, base + dh + .5), mat((.55, .24, .24)))
    g.box((dw + 1.3, L, .3), (0, .4 + L / 2, base - .12), mat((.30, .15, .08), "wood"))
    for k in range(3):
        yy = 4.5 + k * 8
        g.cyl(.05, .6, (0, yy, base + dh), mat(BLACK), seg=8)
        g.ball(.42, (0, yy, base + dh - .5), mat((1, .72, .42), glow=5), seg=14)
    ye = .4 + L   # end wall with the kitchen doorway
    for s in (-1, 1):
        g.box((2.1, .3, dh + .4), (s * (dw / 2 - .35), ye, base + dh / 2), pink)
        g.box((.3, .4, 6.4), (s * 2.0, ye - .15, base + 3.2), trim)
    g.box((3.56, .28, 1.6), (0, ye, base + dh - .4), pink)
    g.box((4.5, .46, .35), (0, ye - .15, base + 6.55), trim)
    # the carpet: down the hallway, over the step and out on the path, a little uneven
    cm, ce = mat((.60, .035, .05), "knit"), mat((.42, .02, .035), "knit")
    row = [(26.0, base + .1), (18, base + .12), (10, base + .1), (3, base + .14), (0, base + .16), (-1.2, base + .02), (-2.4, .16), (-5, .1), (-8, .12), (-9.6, .1)]
    for q, mt, up in ((1.95, ce, 0), (1.7, cm, .035)):
        rings = [((0, yy, zz + up), np.array([1., 0, 0]), np.array([0, 0, 1.]), q * (1 if yy > -8.5 else .72), .09) for yy, zz in row]
        g.rings(rings[::-1], mt, e=5, seg=20)
    return [put(g, name, (x, y, z))]


def maw_door(x, y, z, p, rng):
    """One leaf of the red double door, hinged at its outer edge ("side": -1 left, 1 right)."""
    s, g = p.get("side", -1), Geo()
    w, h = MAW["dw"] / 2, MAW["dh"]
    red, dr = mat((.55, .02, .03)), mat((.38, .015, .02))
    g.box((w - .04, .22, h - .05), (-s * w / 2, 0, h / 2), red)
    for zz, hh in ((1.5, 2.2), (4.9, 3.6)):
        g.rbox((w * .7, .32, hh), (-s * w / 2, 0, zz), dr, .06)
        g.rbox((w * .54, .38, hh - .5), (-s * w / 2, 0, zz), red, .06)
    for q in (-1, 1):
        g.ball(.17, (-s * (w - .35), q * .28, 3.0), mat(BRASS, "metal"), seg=12)
    return [put(g, "mawdoor", (x, y, z))]


def maw_teeth(x, y, z, p, rng):
    """White points for the doorway of the maw_house; "row": "top" hangs from z, "bottom" stands on z."""
    g, m, dw = Geo(), mat((.86, .85, .78)), MAW["dw"]
    if p.get("row", "top") == "top":
        for k in range(7):
            L = 1.7 if k in (1, 5) else 1.1
            g.zloft([(-L, .03, .03), (-L * .5, .27, .14), (0, .44, .2)], m, at=(-dw / 2 + .46 + k * (dw - .92) / 6, 0, 0), e=2.4, seg=12)
    else:
        for s in (-1, 1):
            for k in range(2):
                g.zloft([(0, .36, .2), (.6, .3, .16), (1.25 - .25 * k, .04, .04)], m, at=(s * (dw / 2 - .42 - k * .74), 0, 0), e=2.4, seg=12)
    return [put(g, "mawteeth", (x, y, z))]


def pupil(x, y, z, p, rng):
    g, r = Geo(), p.get("r", 1.15)
    g.ball(r, (0, 0, 0), mat((.012, .01, .012), "leather"), scale=(.72, .25, 1.25), seg=24)
    g.ball(r * .26, (-.28 * r, -.24 * r, .5 * r), mat((1, .95, .85), glow=5), scale=(1, .5, 1), seg=12)
    return [put(g, "pupil", (x, y, z))]


def eyelid(x, y, z, p, rng):
    g, w, h = Geo(), MAW["ew"], MAW["eh"]
    for k in range(9):
        g.box((w + .1, .16, h / 9 + .08), (0, 0, -h / 2 + (k + .5) * h / 9), mat((.80, .70, .52)), r=(-.13, 0, 0))
    g.tube([(-w / 2, -.12, -h / 2 + .3), (0, -.16, -h / 2 + .02), (w / 2, -.12, -h / 2 + .3)], .13, mat((.25, .14, .07)), seg=8)
    return [put(g, "eyelid", (x, y, z))]


def kitchen_door(x, y, z, p, rng):
    """Old cream door with warm light under it; "open" shows a dark red opening instead."""
    g = Geo()
    if p.get("open"):
        g.box((3.8, .1, 6.2), (0, .1, 3.25), mat((.006, .002, .004), "cloth"))   # so dark behind the door that only the lure shows
        g.tube([(.3, -.3, 6.3), (.5, -.4, 5.7), (.25, -.5, 4.9)], [.14, .1, .07], mat((.40, .08, .18), "leather"), seg=8)
        g.ball(.38, (.25, -.5, 4.55), mat((1, .66, .24), glow=3.0), seg=16)
    else:
        c = mat((.78, .72, .58))
        g.box((3.8, .25, 6.2), (0, 0, 3.25), c)
        for sx in (-1, 1):
            for zz, hh in ((1.5, 1.8), (4.4, 2.8)):
                g.rbox((1.35, .32, hh), (sx * .88, 0, zz), mat((.66, .60, .46)), .06)
        g.ball(.16, (1.5, -.3, 3.0), mat(BRASS, "metal"), seg=12)
        g.box((3.8, .3, .16), (0, .05, .08), mat((1, .72, .32), glow=14))
        g.rbox((2.0, .1, .7), (0, -.2, 5.3), mat((.35, .2, .07), "wood"), .04)
    o = [put(g, "kdoor", (x, y, z))]
    if not p.get("open"):
        o.append(P.text("KITCHEN", (x, y - .27, z + 5.3), .42, (.95, .9, .75), .5))
    return o


def throat(x, y, z, p, rng):
    """Ribbed red tunnel along +y that dips into the dark; flat enough at the bottom to stand on."""
    g, L, R = Geo(), p.get("length", 40.0), p.get("r", 6.2)
    n = 44
    X, Z = np.array([1., 0, 0]), np.array([0, 0, 1.])
    pts = []
    for k in range(n * 2):
        t = k / (n * 2 - 1)
        yy = L * t
        dip = -9 * max(0, t - .45) ** 2 * 3
        q = R * (1 - .5 * t ** 2) * (1 + .055 * math.sin(k * math.pi / 2 + .4))
        pts.append((yy, dip, q))
    seg = 40
    a = np.arange(seg) * 2 * math.pi / seg
    v = np.concatenate([np.stack([np.cos(a) * q, np.full(seg, yy), np.maximum(np.sin(a) * q * .95 + 4.4, .02 + .25 * np.cos(a * 9) ** 2 * (yy > 9)) + dz], 1) for yy, dz, q in pts])
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(pts) - 1) for j in range(seg)]
    m = P.mat((.30, .05, .13), "leather")
    g.add(v, [q[::-1] for q in f], m)
    g.ball(R * .55, (0, L + 1, 1.0), mat((.004, .001, .001)), seg=16)
    o = put(g, "throat", (x, y, z))
    return [o]


def lure_lamp(x, y, z, p, rng):
    """The "kitchen light": a glowing bulb on a curved stalk that grows out of the ceiling; z = ceiling."""
    g, m = Geo(), mat((.40, .08, .18), "leather")
    pts = [(0, 1.8, .3), (.1, 1.2, -.9), (.35, .5, -1.7), (.2, -.2, -2.1), (0, -.5, -2.8)]
    g.tube(pts, [.5, .3, .2, .14, .1], m, seg=10)
    g.ball(.62, (0, -.5, -3.3), mat((1, .66, .24), glow=2.6), seg=18)
    for k in range(5):
        an = k * 1.2566
        g.tube([(0, -.5, -2.7), (.42 * math.cos(an), -.5 + .42 * math.sin(an), -2.85), (.58 * math.cos(an), -.5 + .58 * math.sin(an), -3.3)], [.1, .08, .02], m, seg=6)
    return [put(g, "lure", (x, y, z))]


def mail_bag(x, y, z, p, rng):
    g = Geo()
    _bag_geo(g, (0, 0, 0))
    r = random.Random(4)
    for k in range(9):   # letters spilled around it
        g.rbox((.95, .62, .04), (r.uniform(-3.0, 3.0), r.uniform(-2.0, -.2), .05 + .01 * k), mat((.85, .83, .76)), .01, r=(0, 0, r.uniform(0, 3)))
    return [put(g, "mailbag", (x, y, z), math.radians(p.get("tilt", 0)))]


def _bag_geo(g, at, s=1.0):
    b, d = mat((.03, .13, .50), "cloth"), mat((.02, .07, .28), "cloth")
    x, y, z = at
    g.zloft([(0, 1.05 * s, .55 * s), (.3 * s, 1.2 * s, .68 * s), (1.6 * s, 1.1 * s, .6 * s), (2.2 * s, .95 * s, .45 * s)], b, at=at, e=3.4, seg=28)
    g.torus(1, .09 * s, (x, y, z + 2.2 * s), d, sc=(.96 * s, .47 * s), seg=28)
    g.rbox((1.5 * s, .08, .95 * s), (x, y - .64 * s, z + 1.0 * s), d, .03)
    g.rbox((.8 * s, .05, .5 * s), (x, y - .7 * s, z + 1.1 * s), mat((.85, .83, .76)), .01)
    r = random.Random(2)
    for k in range(7):
        g.rbox((.8 * s, .04, .6 * s), (x + r.uniform(-.45, .45) * s, y + r.uniform(-.2, .2) * s, z + 2.35 * s), mat((.88, .86, .78)), .01, r=(0, r.uniform(-.4, .4), r.uniform(-.2, .2)))


def cap_item(x, y, z, p, rng):
    g, c = Geo(), p.get("color", (.05, .50, .10))[:3]
    cm = mat(c, "cloth")
    g.zloft([(0, .72, .72), (.3, .72, .72), (.6, .55, .55), (.74, .2, .2)], cm, e=2, seg=26)
    g.ball(.09, (0, 0, .76), mat(dark(c), "cloth"), seg=8)
    g.rings([((0, yy, .06), np.array([1., 0, 0]), np.array([0, 0, 1.]), w, .05) for yy, w in ((-.4, .66), (-.8, .6), (-1.2, .45), (-1.35, .15))], mat(dark(c, .7), "cloth"), e=3, seg=18)
    return [put(g, "capitem", (x, y, z), 0, p.get("scale", 1.0))]


def rope_ladder(x, y, z, p, rng):
    """Hangs down from z over the length h."""
    g, h, rp = Geo(), p.get("h", 9.0), mat((.62, .48, .28), "knit")
    for s in (-1, 1):
        g.tube([(s * .8, .06 * math.sin(k), -h * k / 10) for k in range(11)], .07, rp, seg=6)
    for k in range(int(h / 1.1)):
        g.rbox((1.9, .3, .14), (0, 0, -.7 - k * 1.1), mat((.42, .25, .12), "wood"), .04)
    return [put(g, "rladder", (x, y, z))]


def bell_frame(x, y, z, p, rng):
    """Oak frame for the ten o'clock bell (the bell itself is church_bell, so that it can swing)."""
    g, w = Geo(), mat((.26, .14, .07), "wood")
    for s in (-1, 1):
        g.rbox((.8, .8, 12.5), (s * 3.6, 0, 6.2), w, .1)
        g.rbox((.5, .5, 4.4), (s * 2.7, 0, 10.6), w, .06, r=(0, s * -.75, 0))
        g.rbox((1.8, 1.8, .7), (s * 3.6, 0, .35), mat((.4, .39, .38), "brick"), .06)
    g.rbox((9.2, .9, .9), (0, 0, 12.4), w, .1)
    for s in (-1, 1):
        g.box((10.4, 2.2, .2), (0, s * .95, 13.6), mat((.12, .075, .05), "shingle"), r=(s * -.55, 0, 0))
    return [put(g, "bellframe", (x, y, z))]


# ---------------------------------------------------------------- water, boats, piers
def water(x, y, z, p, rng):
    """Sheet of water with gentle waves ("size" [w, d])."""
    w, d = p.get("size", [120, 80])[:2]
    col = p.get("color", (.02, .16, .24))[:3]
    key = f"water_{col}"
    m = bpy.data.materials.get(key)
    if not m:
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = tuple(col) + (1,)
        b.inputs["Roughness"].default_value = .12
        tc, n, bp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = .55, 3
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .5, .5
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    g = Geo()
    g.box((w, d, .05), (0, 0, 0), m)
    return [put(g, "water", (x, y, z or .08))]


def pier(x, y, z, p, rng):
    """Wooden pier along y ("length", "w"), deck at height h, posts with rope."""
    L, w, h = p.get("length", 30.0), p.get("w", 5.0), p.get("h", 1.2)
    g, wd = Geo(), mat((.36, .24, .14), "wood")
    n = int(L / .75)
    r = random.Random(1)
    for k in range(n):
        g.rbox((w + r.uniform(-.15, .15), .66, .2), (r.uniform(-.05, .05), -L / 2 + (k + .5) * L / n, h - .1), mat(tuple(c * r.uniform(.8, 1.15) for c in (.36, .24, .14)), "wood"), .03)
    for s in (-1, 1):
        g.box((.3, L, .3), (s * w * .36, 0, h - .35), wd)
        tops = []
        for k in range(int(L / 6) + 1):
            yy = -L / 2 + .5 + k * (L - 1) / int(L / 6)
            g.cyl(.3, h + 3.2 + 2, (s * (w / 2 + .15), yy, (h + 3.2 - 2) / 2), mat((.24, .15, .09), "wood"), r2=.26, seg=12)
            tops.append((s * (w / 2 + .15), yy, h + 2.8))
        for a, b in zip(tops, tops[1:]):
            c = tuple((u + v) / 2 for u, v in zip(a, b))
            g.tube([a, (c[0], c[1], c[2] - .7), b], .07, mat((.62, .48, .28), "knit"), seg=6)
    return [put(g, "pier", (x, y, z))]


def boat(x, y, z, p, rng):
    """Wooden fishing boat, 13 long, bow to +x; "kind": "row" (6 long, open) or "fishing" (cabin, mast)."""
    row = p.get("kind", "fishing") == "row"
    c = tuple(p.get("color", (.10, .30, .45))[:3])

    def make():
        g, X, Z = Geo(), np.array([0, 1., 0]), np.array([0, 0, 1.])
        hull = [(-6.0, 1.7, .5), (-5.6, 2.1, 0), (-3, 2.5, -.2), (0, 2.6, -.25), (3, 2.2, -.05), (5.2, 1.1, .45), (6.6, .12, 1.0)]
        for lo, hi, mt, k in ((-1.0, 1.2, mat(c, "wood"), 1.0), (1.2, 1.55, mat(WHITE), 1.04)):
            v, f, seg = [], [], 14
            for hx, hw, hz in hull:
                for j in range(seg):
                    a = math.pi * j / (seg - 1)
                    yy = -math.cos(a) * hw * k
                    zz = (hi if j in (0, seg - 1) else hz + (hi - hz) * (1 - math.sin(a) ** .6)) if lo < 0 else (hi if j in (0, seg - 1) else lo)
                    v.append((hx * (1.01 if lo > 0 else 1), yy, zz + .12 * max(0, hx) ** 1.2 / 2))
            for i in range(len(hull) - 1):
                f += [(i * seg + j, i * seg + j + 1, (i + 1) * seg + j + 1, (i + 1) * seg + j) for j in range(seg - 1)]
            if lo < 0:
                f.append(tuple(range(seg - 1, -1, -1)))
                g.add(v, f, mt)
            else:   # gunwale as tubes
                for s in (-1, 1):
                    g.tube([(hx, s * hw, 1.3 + .12 * max(0, hx) ** 1.2 / 2) for hx, hw, _ in hull], .16, mt, seg=8)
        g.rings([((hx, 0, .55 + .05 * max(0, hx)), X, Z, max(.05, hw - .15), .06) for hx, hw, _ in hull], mat((.42, .27, .15), "wood"), e=8, seg=14)
        for bx in (-3.4, 2.4):
            g.rbox((.8, 3.6, .16), (bx, 0, 1.1), mat((.5, .33, .18), "wood"), .04)
        if not row:
            g.rbox((3.2, 2.9, 3.4), (-2.0, 0, 2.3), mat(WHITE, "wood"), .1)
            g.rbox((3.9, 3.5, .3), (-2.0, 0, 4.15), mat((.55, .08, .06)), .1)
            for s in (-1, 1):
                g.cyl(.5, .1, (-2.0, s * 1.47, 2.8), mat((.10, .16, .24), "leather"), r=(1.57, 0, 0), seg=16)
                g.torus(.52, .07, (-2.0, s * 1.5, 2.8), mat(BRASS, "metal"), r=(1.57, 0, 0), seg=16)
            g.box((.06, 2.0, 1.2), (-.38, 0, 3.0), mat((.10, .16, .24), "leather"))
            g.cyl(.14, 8.0, (1.4, 0, 4.4), mat(WOOD, "wood"), r2=.09, seg=10)
            g.tube([(1.4, 0, 8.2), (6.4, 0, 2.2)], .03, mat((.62, .48, .28)), seg=5)
            g.tube([(1.4, 0, 8.2), (-3.8, 0, 4.3)], .03, mat((.62, .48, .28)), seg=5)
            r = random.Random(3)
            for k in range(14):   # net and floats
                g.ball(.2, (3.0 + r.uniform(-.9, .9), r.uniform(-1.1, 1.1), 1.0 + r.uniform(0, .4)), mat([(.8, .3, .05), (.55, .42, .25), (.55, .42, .25)][k % 3]), seg=8)
            g.torus(.55, .16, (-.35, -1.5, 1.95), mat((.8, .1, .06)), r=(1.57, 0, 0), seg=18)
        return g
    o = put(shared(("boat", row, c), make), "boat", (x, y, z), 0, p.get("scale", .55 if row else 1.0))
    o.rotation_euler = (math.radians(p.get("heel", 0)), 0, 0)
    return [o]


def reeds(x, y, z, p, rng):
    g = Geo()
    for k in range(int(p.get("count", 26))):
        a, b, h = rng.uniform(-2, 2), rng.uniform(-1, 1), rng.uniform(2.2, 4.8)
        q = rng.uniform(-.5, .5)
        g.tube([(a, b, -.2), (a + q * .4, b, h * .6), (a + q, b, h)], [.07, .05, .01], mat((.16, .34, .08)), seg=5)
        if k % 3 == 0:
            g.cyl(.13, .9, (a + q * .9, b, h * .93), mat((.25, .12, .05), "cloth"), seg=8)
    return [put(g, "reeds", (x, y, z))]


# ---------------------------------------------------------------- red threads
THREADS = []   # (object, spec, set x offset, set name)


def _thread_mat(col=None):
    return mat(tuple(col), "knit") if col else mat((.85, .02, .04), glow=1.1)   # "color": a dead thread does not glow


def knot_geo(g, at=(0, 0, 0), s=1.0):
    """The weird double knot: two fat loops, a wrapped wrist band and two loose ends."""
    m = mat((.80, .015, .035), glow=.35)
    x, y, z = at
    for k in range(3):
        g.torus(.30 * s, .055 * s, (x, y, z + (k - 1) * .1 * s), m, seg=20)
    for sx in (-1, 1):
        g.torus(.2 * s, .06 * s, (x + sx * .22 * s, y - .42 * s, z + .1 * s), m, r=(1.57, 0, sx * .3), seg=16, sc=(1.15, .8))
        g.tube([(x, y - .42 * s, z), (x + sx * .12 * s, y - .47 * s, z - .2 * s), (x + sx * .2 * s, y - .44 * s, z - .42 * s)], .045 * s, m, seg=6)
    g.ball(.13 * s, (x, y - .44 * s, z + .04 * s), m, seg=10)
    return g


def thread(x, y, z, p, rng):
    """Static red thread from "at" to "to" with a little sag."""
    q = p.get("to", [x + 5, y, z])
    g = Geo()
    a, b = np.array((0., 0, 0)), np.array((q[0] - p.get("at", [0])[0], q[1] - y, (q[2] if len(q) > 2 else z) - z), float)
    n = 9
    pts = [a + (b - a) * k / n - np.array((0, 0, p.get("sag", .4) * 4 * (k / n) * (1 - k / n))) for k in range(n + 1)]
    g.tube(pts, p.get("r", .06), _thread_mat(p.get("color")), seg=6)
    o = put(g, "thread", (x, y, z))
    o.visible_shadow = False
    return [o]


def tie_threads(cast, people, shots, fps, last_frame):
    """Taut threads between moving hands. spec "a"/"b": [x, y, z] or a person's "id" / an actor's name, with ".L"/".R"
    for the wrist. shots = [(f0, f1, set x offset, actors in the shot, line index)] decides when the thread is visible."""
    import sets
    who = dict(people)
    who.update(cast)
    for k, (p, ox) in enumerate(THREADS):
        ends, need = [], set()
        for e in ("a", "b"):
            v = p[e]
            t = bpy.data.objects.new(f"thr{k}{e}", None)
            bpy.context.collection.objects.link(t)
            if isinstance(v, str):
                n, _, side = v.partition(".")
                if n not in who:
                    raise SystemExit(f"red_thread: nobody is called '{n}'")
                belt = side == "B"   # ".B" = tied to the belt instead of a wrist
                t.parent = who[n]["body"] if belt else who[n]["twist" + (side or "L")]
                t.location = (0, -.60, 1.95) if belt else (0, 0, -.76)
                if n in cast:
                    need.add(n)
                if p.get("knot", True) and not belt:
                    g = Geo()
                    knot_geo(g, (0, 0, -.76), p.get("knot_size", .82))
                    kn = g.obj(f"thr{k}{e}_knot", who[n]["twist" + (side or "L")])
                    ends.append((t, kn))
                    continue
            else:
                t.location = (ox + v[0], v[1], v[2])
            ends.append((t, None))
        g = Geo()
        r = p.get("r", .05)
        g.tube([(0, 0, 0), (0, .5, 0), (0, 1, 0)], r, mat(tuple(p["color"]), "knit") if p.get("color") else _thread_mat(), seg=6)
        o = g.obj(f"thr{k}")
        o.visible_shadow = False
        c = o.constraints.new("COPY_LOCATION")
        c.target = ends[0][0]
        c = o.constraints.new("STRETCH_TO")
        c.target, c.rest_length, c.volume = ends[1][0], 1.0, "NO_VOLUME"
        a, b = (list(p.get("show") or [None, None]) + [None, None])[:2]
        spans = [(f0, f1) for f0, f1, sx, names, ln in shots if sx == ox and need <= set(names)
                 and (a is None or ln >= a) and (b is None or ln <= b)]
        if p.get("until") is not None and spans:   # snaps in the middle of its last line
            f0, f1 = spans[-1]
            first = min(q[0] for q in shots if q[4] == b and q[2] == ox)
            cut = int(first + p["until"] * (f1 - first))
            spans = [(u, min(v, cut)) for u, v in spans if u < cut]
        if p.get("grow"):   # [line, factor]: gets thicker while the camera flies away, so that it stays visible
            ln, fac = p["grow"]
            fs = [q[0] for q in shots if q[4] == ln] + [q[1] for q in shots if q[4] == ln]
            if fs:
                a0, a1 = min(fs), max(fs)
                for f, v in ((a0 + .2 * (a1 - a0), 1), (a0 + .75 * (a1 - a0), fac), (a1 - 1, fac), (a1, 1)):
                    o.scale = (v, 1, v)
                    o.keyframe_insert("scale", frame=f)
        for q in [o] + [kn for _, kn in ends if kn]:
            q.hide_render = True
            q.keyframe_insert("hide_render", frame=0)
            for f0, f1 in spans:
                q.hide_render = False
                q.keyframe_insert("hide_render", frame=f0)
                q.hide_render = True
                q.keyframe_insert("hide_render", frame=f1)
            _constant_hide(q)


# ---------------------------------------------------------------- the cliff town (ep23) and the crooked harbor houses (ep24)
PASTEL = [(.90, .55, .50), (.55, .74, .82), (.93, .78, .48), (.62, .78, .60), (.80, .66, .84), (.92, .88, .78), (.88, .62, .34), (.52, .66, .78)]
TIMBER = [(.16, .22, .26), (.30, .16, .12), (.14, .24, .20), (.34, .26, .16), (.22, .18, .28), (.26, .28, .30)]


def tall_house(x, y, z, p, rng):
    """Narrow town house, front wall at y. "style": pastel (gable, flower boxes) or harbor (crooked timber, portholes,
    seaweed); "k" = design number, "lit"."""
    st, lit = p.get("style", "pastel"), bool(p.get("lit", False))
    k = int(p.get("k", rng.randrange(12))) % 12

    def make():
        r, g = random.Random(f"{st}{k}"), Geo()
        w, d, fl = r.choice((8.0, 9.0, 10.0)), 9.0, r.choice((2, 3, 3, 4))
        fh, base = 6.6, .5
        h = fh * fl + .6
        harbor = st == "harbor"
        col = (TIMBER if harbor else PASTEL)[k % (6 if harbor else 8)]
        wm, tr = mat(col, "wood" if harbor else "cloth"), mat((.42, .32, .20) if harbor else WHITE, "wood" if harbor else "plastic")
        g.rbox((w + .4, d + .4, base + .3), (0, d / 2, base / 2), mat((.36, .35, .34), "brick"), .06)
        g.box((w, d, h), (0, d / 2, base + h / 2), wm)
        for q in range(1, fl):
            g.box((w + .5, .35, .3), (0, -.08, base + q * fh), tr)
        for sx in (-1, 1):
            g.box((.5, .3, h), (sx * (w / 2 - .22), -.1, base + h / 2), tr)
            if harbor:
                for q in range(fl):
                    g.box((.28, .16, 4.4), (sx * (w / 2 - 1.5), -.1, base + q * fh + 3.6), tr, r=(0, sx * (.5 if q % 2 else -.5), 0))
        top, rise, ov = base + h, w * r.uniform(.62, .85), .9
        sl = rise / (w / 2)
        roof = mat(r.choice([(.30, .07, .05), (.10, .13, .20), (.20, .10, .06), (.08, .20, .19)] if not harbor else [(.06, .07, .08), (.10, .07, .05), (.05, .10, .10)]), "shingle")
        ang, ln = math.atan(sl), math.hypot(w / 2 + ov, rise + ov * sl)
        n = int(ln / .9)
        for s in (-1, 1):
            for j in range(n):
                t = (j + .5) / n
                g.box((ln / n + .25, d + 1.8, .18), (s * (w / 2 + ov) * (1 - t), d / 2, top - ov * sl + (rise + ov * sl) * t + .1), roof, r=(0, s * ang, 0))
            g.box((ln, .26, .5), (s * (w / 2 + ov) / 2, -.92 - .02 * s, top - ov * sl + (rise + ov * sl) / 2 - .1), tr, r=(0, s * ang, 0))
        g.poly([(-w / 2, top), (w / 2, top), (0, top + rise)], .3, wm, at=(0, .02, 0))
        g.poly([(-w / 2, top), (w / 2, top), (0, top + rise)][::1], .3, wm, at=(0, d - .3, 0))
        # door
        dx = r.choice((-1, 1)) * w * .22
        dc = r.choice(P.DOORS)
        P.door(g, dx, -.02, base, dc, frame=(.42, .32, .20) if harbor else WHITE, w=2.7, h=5.4, lit=lit)
        g.rbox((3.6, 1.2, base), (dx, -.7, base / 2), mat((.42, .41, .40)), .06)
        glass = mat((1.0, .62, .25), glow=2.6) if lit else mat((.05, .07, .10) if harbor else (.12, .22, .32), "leather")

        def win(wx, wz, big=1.0):
            if harbor:
                g.cyl(1.05 * big, .14, (wx, -.06, wz), glass, r=(1.57, 0, 0), seg=22)
                g.torus(1.1 * big, .17, (wx, -.16, wz), mat((.50, .33, .12), "metal"), r=(1.57, 0, 0), seg=26)
                g.box((.09, .1, 2.1 * big), (wx, -.17, wz), tr)
                g.box((2.1 * big, .1, .09), (wx, -.17, wz), tr)
            else:
                P.window(g, wx, -.04, wz, 1.9, 3.0, lit=lit, shutters=r.choice((None, P.DOORS[k % 5])), box=r.choice((None, (.85, .10, .15), (.90, .60, .08), (.60, .20, .65))))
        win(-dx * 1.05, base + 3.6)
        for q in range(1, fl):
            for sx in (-1, 1):
                win(sx * w * .24, base + q * fh + 3.7)
        if harbor:
            win(0, top + rise * .32, .75)
        else:
            g.cyl(.75, .16, (0, -.04, top + rise * .36), glass, r=(1.57, 0, 0), seg=20)
            g.torus(.8, .14, (0, -.1, top + rise * .36), tr, r=(1.57, 0, 0), seg=24)
        cx = r.choice((-1, 1)) * w * .27
        g.box((1.4, 1.4, rise + 1.5), (cx, d * .6, top + rise / 2 + .4), mat(P.BRICKS[k % 3], "brick"))
        g.rbox((1.8, 1.8, .3), (cx, d * .6, top + rise + 1.2), mat((.3, .3, .3)), .05)
        g.cyl(.3, .8, (cx, d * .6, top + rise + 1.7), mat((.45, .16, .08)), seg=12)
        if harbor:   # seaweed and barnacles that nobody wonders about
            for j in range(26):
                a, zz = r.uniform(-w / 2, w / 2), r.choice((base + .2, base + fh, base + 2 * fh, top - .2))
                L = r.uniform(.5, 1.7)
                if zz < top:
                    g.tube([(a, -.24, zz), (a + r.uniform(-.2, .2), -.3, zz - L * .5), (a + r.uniform(-.3, .3), -.26, zz - L)] if zz > 2 else [(a, -.24, zz), (a + .1, -.3, zz + L * .5), (a - .1, -.26, zz + L)], [.09, .07, .02], mat((.06, .22, .10), "leather"), seg=5)
            for j in range(18):
                g.ball(r.uniform(.1, .2), (r.uniform(-w / 2, w / 2), -.18, r.uniform(.4, 3.0)), mat((.62, .60, .54), "cloth"), seg=6)
            lean = r.choice((-1, 1)) * r.uniform(.025, .06)
            for v in g.v:
                v[:, 0] += v[:, 2] * lean + .25 * np.sin(v[:, 2] * .35 + k)
        return g
    return [put(shared(("tall", st, k, lit), make), "tallhouse", (x, y, z))]


def cliff(x, y, z, p, rng):
    """Flat-topped rock in a sea of clouds: cobbled top at z = 0 with a grassy rim, "r" = [rx, ry], depth h."""
    import sets
    rx, ry = p.get("r", [80, 70])
    H, g, seg = p.get("h", 60.0), Geo(), 72
    r = random.Random(7)
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    rock, grass = mat((.36, .31, .27), "cloth"), mat((.13, .33, .10), "cloth")
    prof = [(0, 1.0), (-1.2, 1.015), (-4, .97), (-9, 1.0), (-15, .90), (-22, .93), (-32, .80), (-44, .82), (-H, .70)]
    v, f = [], []
    for i, (zz, q) in enumerate(prof):
        for j in range(seg):
            a = 2 * math.pi * j / seg
            w = 1 + (.03 * math.sin(3 * a + ph[0]) + .025 * math.sin(7 * a + ph[1]) + (.035 * math.sin(17 * a + ph[2] + i) if i > 1 else 0))
            v.append((rx * q * w * math.cos(a), ry * q * w * math.sin(a), zz + (r.uniform(-1.4, 1.4) if i > 1 else 0)))
    for i in range(len(prof) - 1):
        f += [(i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg) for j in range(seg)]
    g.add(v[seg:], [tuple(k - seg for k in q) for q in f[seg:]], rock, flat=True)
    g.add(v[:2 * seg], f[:seg], grass)
    g.add(v[:seg], [tuple(range(seg))], grass)
    o = put(g, "cliff", (x, y, z - .02))
    t = Geo()
    t.zloft([(-.3, rx * .93, ry * .93), (.02, rx * .93, ry * .93)], mat((.5, .5, .5)), e=2, seg=72)
    top = put(t, "clifftop", (x, y, z))
    top.data.materials[0] = sets.pattern_material(tuple(p.get("color", (.56, .50, .44))) + (1,), "stone", .55)
    return [o, top]


def cloud_sea(x, y, z, p, rng):
    """Sheet of soft clouds, z = its top; leaves a hole of radius r around the cliff."""
    g, r = Geo(), random.Random(11)
    m, m2 = mat((.93, .95, 1.0), "cloth", glow=p.get("glow", 0)), mat((.84, .88, .96), "cloth", glow=p.get("glow", 0) * .7)   # "glow": moonlit clouds
    g.box((900, 700, 1), (0, 120, -14), m2)
    for k in range(int(p.get("count", 170))):
        a, q = r.uniform(0, 6.28), r.uniform(p.get("r", 70), 300) if k > 50 else r.uniform(p.get("r", 70), 110)
        s = r.uniform(11, 24)
        g.ball(s, (q * math.cos(a) * 1.15, 40 + q * math.sin(a), -s * .55 + r.uniform(-4, 1)), m if k % 3 else m2, scale=(1.5, 1.2, .55), seg=14)
    return [put(g, "cloudsea", (x, y, z))]


TOWER = dict(w=14.0, floor=48.0, room=11.5)


def bell_tower(x, y, z, p, rng):
    """Slim stone tower: door at the bottom, barred window, and at z = 48 an open room with a big bronze bell."""
    w, F, R = TOWER["w"], TOWER["floor"], TOWER["room"]
    g, st, tr = Geo(), mat((.52, .47, .40), "brick", scale=2.2), mat((.70, .66, .58))
    for sx in (-1, 1):
        g.box((.8, w - 1.62, F), (sx * (w / 2 - .42), 0, F / 2), st)
    g.box((w, .8, F), (0, w / 2 - .4, F / 2), st)
    # front wall with a barred window niche (z 9.5-15) above the door
    g.box((w, .8, 9.5), (0, -w / 2 + .4, 4.75), st)
    for sx in (-1, 1):
        g.box((w / 2 - 2.2, .8, 5.6), (sx * (w / 4 + 1.1), -w / 2 + .4, 12.3), st)
    g.box((w, .8, F - 15.1), (0, -w / 2 + .4, (F + 15.1) / 2), st)
    g.box((4.4, .2, 5.6), (0, -w / 2 + 4.2, 12.3), mat((.16, .12, .09)))
    g.box((4.4, 3.6, .3), (0, -w / 2 + 2.4, 9.4), mat((.3, .2, .12), "wood"))
    for k in range(5):
        g.cyl(.12, 5.6, (-1.76 + k * .88, -w / 2 + .1, 12.3), mat((.05, .05, .06), "metal"), seg=8)
    g.box((4.6, .16, .2), (0, -w / 2 + .1, 12.3), mat((.05, .05, .06), "metal"))
    g.rbox((5.4, .7, .5), (0, -w / 2 - .1, 9.3), tr, .08)
    g.rbox((5.4, .7, .6), (0, -w / 2 - .1, 15.4), tr, .08)
    for zz in (.6, 20, 34, F - .5):
        g.rbox((w + 1.0, w + 1.0, .9), (0, 0, zz), tr, .15) if zz != .6 else [g.rbox((w / 2 - 1.6, 1.0, 1.2), (s * (w / 4 + 1.2), -w / 2, .6), tr, .12) for s in (-1, 1)]
    for zz in (24.5, 38.5):
        for sx in (-1, 1):
            g.box((1.1, .1, 3.4), (sx * 2.6, -w / 2 - .02, zz), mat((.07, .06, .06)))
            g.torus(.62, .16, (sx * 2.6, -w / 2 - .08, zz + 1.7), tr, r=(1.57, 0, 0), arc=(0, 180), seg=18)
    # big iron-bound door
    g.poly([(-1.9, 0), (1.9, 0), (1.9, 5.2), (1.3, 6.4), (0, 7.0), (-1.3, 6.4), (-1.9, 5.2)], .3, mat((.20, .09, .04), "wood"), at=(0, -w / 2 - .12, 0))
    g.torus(2.05, .28, (0, -w / 2 - .12, 5.1), tr, r=(1.57, 0, 0), arc=(0, 180), seg=28)
    for s in (-1, 1):
        g.rbox((.55, .6, 5.1), (s * 2.05, -w / 2 - .12, 2.55), tr, .08)
    for zz in (1.4, 4.2):
        g.box((3.6, .12, .35), (0, -w / 2 - .18, zz), mat((.05, .05, .06), "metal"))
    g.torus(.3, .07, (1.2, -w / 2 - .3, 2.9), mat((.05, .05, .06), "metal"), r=(1.57, 0, 0), seg=16)
    # the room: floor, corner pillars, arches, parapet, pyramid roof
    g.box((w - .2, w - .2, .3), (0, 0, F - .13), mat((.40, .26, .14), "wood"))
    for k in range(17):
        g.box((.78, w - .4, .04), (-w / 2 + .6 + k * .8, 0, F + .03), mat(tuple(c * (.85 + .1 * (k % 4)) for c in (.42, .27, .15)), "wood"))
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.rbox((1.5, 1.5, R), (sx * (w / 2 - .75), sy * (w / 2 - .75), F + R / 2), st, .08)
            g.rbox((1.9, 1.9, .5), (sx * (w / 2 - .75), sy * (w / 2 - .75), F + 7.4), tr, .08)
    for a in range(4):
        an = a * math.pi / 2
        c, s = math.cos(an), math.sin(an)
        q = lambda px, py: (px * c - py * s, px * s + py * c)
        g.torus(5.45, .4, (*q(0, -w / 2 + .75), F + 7.6), tr, r=(1.57, 0, an), arc=(0, 180), sc=(1, .72), seg=40)
        for sg in (-1, 1):   # spandrels
            for j in range(6):
                t = j / 6
                px = 5.5 * (1 - t * .62) + .3
                zz = F + 7.6 + 3.9 * math.sqrt(max(0, 1 - ((px - .5) / 5.5) ** 2))
                g.box((.75, .9 - .03 * j, max(.1, F + R + .3 - zz)), (*q(sg * px, -w / 2 + .75), (F + R + .3 + zz) / 2), st, r=(0, 0, an))
        if a:   # low parapet, open towards the front
            g.rbox((w - 2.6, .5, 1.5), (*q(0, -w / 2 + .6), F + .75), st, .08, r=(0, 0, an))
            g.rbox((w - 2.4, .8, .25), (*q(0, -w / 2 + .6), F + 1.6), tr, .06, r=(0, 0, an))
    g.rbox((w + 1.2, w + 1.2, .8), (0, 0, F + R + .5), tr, .15)
    g.zloft([(F + R + .9, w / 2 + .9, w / 2 + .9), (F + R + 5, w / 2 - 2.2, w / 2 - 2.2), (F + R + 11, 1.6, 1.6), (F + R + 15, .15, .15)], mat((.16, .30, .32), "shingle"), e=9, seg=32)
    g.ball(.55, (0, 0, F + R + 15.2), mat(BRASS, "metal"))
    g.rbox((w - 2, .7, .7), (0, 1.6, F + R - .4), mat(DWOOD, "wood"), .08)
    o = put(g, "belltower", (x, y, z))
    b = P.church_bell(x, y + 1.6, z + F + R - .8, .95)
    return [o, b]


def window_wall(x, y, z, p, rng):
    """House wall with a real window you can look (and reach) into: "w", "h", window centre "cx", width "ww", sill height
    "sill", height "wh"; a small warm room behind it, "col" = wall colour, "room" = room colour, "style" pastel/harbor."""
    w, h = p.get("w", 26.0), p.get("h", 14.0)
    cx, ww, sl, wh = p.get("cx", 0.0), p.get("ww", 5.0), p.get("sill", 2.0), p.get("wh", 4.6)
    harbor = p.get("style") == "harbor"
    g, wm = Geo(), mat(tuple(p.get("col", (.55, .66, .78))), "wood" if harbor else "cloth")
    tr = mat((.42, .32, .20) if harbor else WHITE, "wood" if harbor else "plastic")
    for a, b, c, d in ((-w / 2, cx - ww / 2, 0, h), (cx + ww / 2, w / 2, 0, h), (cx - ww / 2, cx + ww / 2, 0, sl), (cx - ww / 2, cx + ww / 2, sl + wh, h)):
        g.box((b - a, .5, d - c), ((a + b) / 2, .25, (c + d) / 2), wm)
    for sx in (-1, 1):
        g.rbox((.45, .7, wh + .8), (cx + sx * (ww / 2 + .1), .1, sl + wh / 2), tr, .06)
        for q in range(3):   # shutters folded open
            g.box((1.5, .1, .1), (cx + sx * (ww / 2 + 1.25), -.12, sl + .5 + q * (wh - 1) / 2), tr)
        g.rbox((1.7, .14, wh), (cx + sx * (ww / 2 + 1.25), -.04, sl + wh / 2), mat(tuple(p.get("shutter", (.12, .32, .22))), "wood"), .04)
    g.rbox((ww + 1.4, 1.1, .3), (cx, -.15, sl - .12), tr, .06)
    g.rbox((ww + 1.2, .8, .5), (cx, .05, sl + wh + .25), tr, .06)
    if not harbor:
        for q in range(int(w / 1.6)):   # stucco band and little bricks at the foot
            g.rbox((1.5, .2, .55), (-w / 2 + .8 + q * 1.6, -.06, .3), mat(P.BRICKS[q % 3], "brick"), .05)
    rm = mat(tuple(p.get("room", (.62, .40, .26))), "cloth")
    g.box((ww + 5, .2, h), (cx, 7.5, h / 2), rm)
    for sx in (-1, 1):
        g.box((.2, 7.5, h), (cx + sx * (ww / 2 + 2.4), 4, h / 2), rm)
    g.box((ww + 5, 7.5, .2), (cx, 4, -.05), mat(WOOD, "wood"))
    g.box((ww + 5, 7.5, .2), (cx, 4, h - .2), rm)
    return [put(g, "wwall", (x, y, z))]   # sets.py turns it ("rot")


def roof_walk(x, y, z, p, rng):
    """Top of a town roof to climb on: tiled slope falling towards the camera, stone ridge and a flat lead walk behind it."""
    g, w, r = Geo(), p.get("w", 60.0), random.Random(3)
    col = p.get("color", (.34, .10, .07))
    n, m = 14, int(w / 1.5)
    for j in range(n):
        yy, zz = -2.6 - j * .95, -.1 - j * .72
        for k in range(m):
            c = tuple(v * r.uniform(.75, 1.15) for v in col)
            c = tuple(round(v * 12) / 12 if v > .1 else round(v, 2) for v in c)
            g.rbox((1.44, 1.35, .16), (-w / 2 + (k + .5 + .5 * (j % 2)) * 1.5, yy, zz), mat(c, "shingle"), .05, r=(.64, 0, 0))
    g.box((w, 11.5, .2), (0, -8.2, -5.3), mat(dark(col, .4)), r=(.64, 0, 0))
    lead = mat((.30, .33, .37), "leather")
    g.box((w, 9.0, .5), (0, 2.2, -.27), lead)
    for k in range(int(w / 3)):
        g.cyl(.12, 9.0, (-w / 2 + 1.5 + k * 3, 2.2, .0), lead, r=(1.57, 0, 0), seg=8)
    for k in range(int(w / 2)):
        g.rbox((1.92, .9, .5), (-w / 2 + 1 + k * 2, -2.1, .05), mat((.50, .47, .43), "brick"), .1)
    return [put(g, "roofwalk", (x, y, z))]


def chimney(x, y, z, p, rng):
    g, h, w = Geo(), p.get("h", 5.0), p.get("w", 2.6)
    g.box((w, w * .8, h), (0, 0, h / 2), mat(P.BRICKS[int(p.get("k", 0)) % 3], "brick"))
    g.rbox((w + .5, w * .8 + .5, .4), (0, 0, h), mat((.46, .43, .40)), .06)
    for sx in (-1, 1):
        g.zloft([(h + .1, .42, .42), (h + 1.1, .34, .34), (h + 1.2, .42, .42), (h + 1.35, .42, .42)], mat((.52, .20, .10)), at=(sx * w * .22, 0, 0), e=2, seg=16)
    return [put(g, "chimney", (x, y, z))]


def stone_wall(x, y, z, p, rng):
    """Old masonry wall "w" x "h" facing the camera, a few stones stick out."""
    w, h = p.get("w", 26.0), p.get("h", 18.0)
    g, m = Geo(), mat(tuple(p.get("color", (.40, .37, .33))), "brick", scale=1.5)
    g.box((w, .3, h), (0, .15, h / 2), m)
    r = random.Random(5)
    for k in range(int(w * h / 14)):
        c = .30 + .1 * r.random()
        g.rbox((r.uniform(1.2, 2.0), .16, .72), (r.uniform(-w / 2 + 1, w / 2 - 1), -.02 - .004 * (k % 9), r.uniform(.5, h - .5)), mat((round(c, 2), round(c * .94, 2), round(c * .85, 2)), "cloth"), .07)
    return [put(g, "swall", (x, y, z))]


def fountain(x, y, z, p, rng):
    g, st = Geo(), mat((.62, .59, .54), "cloth")
    for q, zz, hh in ((5.0, .25, .5), (4.3, .75, .5)):
        g.cyl(q, hh, (0, 0, zz), st, seg=40)
    g.torus(3.6, .42, (0, 0, 1.5), st, seg=44)
    g.cyl(3.6, .2, (0, 0, 1.25), mat((.10, .42, .55), "leather"), seg=40)
    g.zloft([(1, .8, .8), (2, .45, .45), (4.2, .38, .38), (4.6, 1.7, 1.7), (4.9, 1.9, 1.9)], st, e=2, seg=28)
    g.zloft([(4.8, .4, .4), (5.8, .3, .3), (6.3, .7, .7), (6.6, .1, .1)], st, e=2, seg=20)
    wm = mat((.75, .92, 1.0), glow=.5)
    for k in range(10):
        a = k * math.pi / 5
        g.tube([(1.8 * math.cos(a), 1.8 * math.sin(a), 4.85), (2.3 * math.cos(a), 2.3 * math.sin(a), 4.2), (2.6 * math.cos(a), 2.6 * math.sin(a), 1.4)], [.05, .08, .1], wm, seg=6)
    return [put(g, "fountain", (x, y, z))]


def dog(x, y, z, p, rng):
    """The baker's very fat little dog. "pose": stand | sleep | up (on its hind legs)."""
    g, fur, d = Geo(), mat((.80, .60, .36), "cloth"), mat((.42, .25, .12), "cloth")
    ps = p.get("pose", "stand")
    W = mat((.92, .88, .80), "cloth")
    zz = .75 if ps == "sleep" else 1.15
    g.ball(1.0, (0, .3, zz), fur, scale=(1.0, 1.35, .92), seg=22)
    g.ball(.86, (0, .1, zz - .22), W, scale=(.9, 1.2, .8), seg=20)
    hy, hz = -1.35, zz + (.0 if ps == "sleep" else .62)
    g.ball(.66, (0, hy, hz), fur, scale=(1.05, .95, .95), seg=20)
    g.ball(.34, (0, hy - .55, hz - .16), W, scale=(1.1, .9, .8), seg=14)
    g.ball(.12, (0, hy - .85, hz - .02), mat(BLACK), seg=10)
    for sx in (-1, 1):
        if ps == "sleep":
            g.tube([(sx * .14, hy - .60, hz + .16), (sx * .25, hy - .62, hz + .11), (sx * .36, hy - .52, hz + .16)], .03, mat(BLACK), seg=6)
        else:
            g.ball(.1, (sx * .25, hy - .56, hz + .18), mat(BLACK), seg=10)
            g.ball(.035, (sx * .25 - .03, hy - .65, hz + .22), mat(WHITE, glow=1), seg=6)
        g.ball(.32, (sx * .6, hy + .08, hz + .12), d, scale=(.4, .8, 1.25), seg=12)
        for sy in (-.55, 1.1):
            g.cyl(.24, .6 if ps != "sleep" else .3, (sx * .55, sy, .3 if ps != "sleep" else .15), fur, seg=12)
            g.ball(.27, (sx * .55, sy - .12, .14), W, scale=(1, 1.3, .6), seg=10)
    if ps != "sleep":
        g.ball(.13, (0, hy - .72, hz - .36), mat((.85, .25, .30)), scale=(1, .5, 1.3), seg=10)
    g.torus(.56, .1, (0, hy + .5, zz + .3), mat((.75, .03, .05), "leather"), r=(1.1, 0, 0), seg=22)
    g.ball(.13, (0, hy + .1, zz - .12), mat(BRASS, "metal"), seg=10)
    g.tube([(0, 1.6, zz + .2), (.1, 1.95, zz + .6), (.05, 1.75, zz + .95)], [.16, .13, .05], fur, seg=8)
    if ps == "up":   # tip the whole dog up on its hind legs
        import geo
        R = geo.rot(-1.05, 0, 0)
        for v, n in zip(g.v, g.n):
            v[:] = (v - (0, 1.2, .2)) @ R.T + (0, .5, .35)
            n[:] = n @ R.T
    return [put(g, "dog", (x, y, z), 0, p.get("scale", 1.0))]


def broken_end(x, y, z, p, rng):
    """Loose end of a snapped thread hanging down ("h"), frayed at the tip."""
    g, h = Geo(), p.get("h", 2.4)
    g.tube([(0, 0, 0), (.15, 0, -h * .3), (-.12, 0, -h * .65), (.08, 0, -h)], p.get("r", .07), _thread_mat(), seg=6)
    for k in range(5):
        g.tube([(.08, 0, -h), (.08 + .14 * math.cos(k * 1.3), .1 * math.sin(k * 1.3), -h - .3)], [.03, .008], _thread_mat(), seg=4)
    return [put(g, "bend", (x, y, z), math.radians(p.get("spin", 0)))]


def attic(x, y, z, p, rng):
    """Attic room open to the front: floor, sloped roof, back wall with a big round window without glass."""
    g, pl, wl = Geo(), mat((.46, .30, .17), "wood"), mat((.50, .62, .74), "cloth")
    for k in range(22):
        g.box((.94, 24, .3), (-10.5 + k, -4, -.15), mat(tuple(c * (.85 + .08 * (k % 4)) for c in (.46, .30, .17)), "wood"))
    seg, R, cz = 40, 2.9, 5.0   # wall with a round hole: quads from the circle to the outline
    a = [2 * math.pi * j / seg for j in range(seg)]
    outline = []
    for t in a:
        dx, dz = math.cos(t), math.sin(t)
        q = min((10.4 / abs(dx)) if abs(dx) > 1e-6 else 99, ((15.5 - cz) / dz if dz > 0 else (cz / -dz if dz < 0 else 99)))
        outline.append((dx * q, cz + dz * q))
    v = [(R * math.cos(t), 0, cz + R * math.sin(t)) for t in a] + [(px, 0, pz) for px, pz in outline]
    g.add(v, [(j, (j + 1) % seg, seg + (j + 1) % seg, seg + j) for j in range(seg)], wl, at=(0, 8, 0), flat=True)
    g.add([(px, .4, pz) for px, _, pz in v], [(seg + j, seg + (j + 1) % seg, (j + 1) % seg, j) for j in range(seg)], wl, at=(0, 8, 0), flat=True)
    g.torus(R, .32, (0, 8.1, cz), mat(WHITE), r=(1.57, 0, 0), seg=48)
    g.rbox((5.6, 1.3, .25), (0, 7.7, cz - R - .1), mat(WHITE), .06)
    for sx in (-1, 1):   # window wings folded back against the wall
        g.torus(1, .12, (sx * 4.5, 7.8, cz), mat(WHITE), r=(1.57, 0, 0), sc=(1.4, 2.6), seg=30)
        g.box((.1, .1, 5.0), (sx * 4.5, 7.8, cz), mat(WHITE))
        g.box((2.7, .1, .1), (sx * 4.5, 7.8, cz), mat(WHITE))
        g.box((.3, 24, 5.0), (sx * 10.5, -4, 2.5), wl)
        ln = math.hypot(10.6, 9.5)
        g.box((ln, 24, .3), (sx * 5.3, -4, 9.7), mat((.62, .46, .30), "wood"), r=(0, sx * math.atan2(9.5, 10.6), 0))
        for k in range(6):
            g.box((ln, .4, .5), (sx * 5.2, -14 + k * 4, 9.4), pl, r=(0, sx * math.atan2(9.5, 10.6), 0))
    g.box((1.0, 24, 1.0), (0, -4, 14.2), pl)
    return [put(g, "attic", (x, y, z))]


def wall_stairs(x, y, z, p, rng):
    """Worn stone flight along the back wall from (-w/2, 0) up to a landing of height h at the right end."""
    g, h, w = Geo(), p.get("h", 9.0), p.get("w", 13.0)
    st = mat((.44, .41, .37), "brick", scale=1.6)
    n = 16
    for k in range(n):
        g.rbox((w / n + .06, 4.4, h * (k + 1) / n), (-w / 2 + (k + .5) * w / n, 0, h * (k + 1) / n / 2), st, .06)
        g.rbox((w / n + .18, 4.6, .16), (-w / 2 + (k + .5) * w / n - .05, -.05, h * (k + 1) / n), mat((.55, .52, .47)), .05)
    g.rbox((7.4, 4.4, h), (w / 2 + 3.7, 0, h / 2), st, .06)
    g.rbox((7.5, 4.6, .16), (w / 2 + 3.7, -.05, h), mat((.55, .52, .47)), .05)
    rope = mat((.62, .48, .28), "knit")
    pts = []
    for k in range(0, n + 1, 4):   # iron posts with a rope as the outer rail
        px, pz = -w / 2 + .3 + k * (w - .3) / n, h * min(n, k + 1) / n
        g.cyl(.09, 2.6, (px, -2.0, pz + 1.3), mat((.06, .06, .07), "metal"), seg=8)
        pts.append((px, -2.0, pz + 2.5))
    pts.append((w / 2 + 7.2, -2.0, h + 2.5))
    g.cyl(.09, 2.6, (w / 2 + 7.2, -2.0, h + 1.3), mat((.06, .06, .07), "metal"), seg=8)
    g.tube(pts, .08, rope, seg=6)
    return [put(g, "wstairs", (x, y, z))]


# ---------------------------------------------------------------- the town in the dark (ep24): harbor, searchlight, diving bell, sea floor, ship
def _light_mat(name, col, strength, alpha, rim=0.0):
    """See-through glow: a light beam or the skin of a bubble (rim > 0: only the edge shines)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, mix, tr, em = (nt.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeEmission"))
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = tuple(col) + (1,), strength
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = .5
    mr = nt.nodes.new("ShaderNodeMapRange")
    a, b = (alpha, min(1, alpha + rim)) if rim else (alpha, 0.0)   # beam: soft edge, bubble: bright edge
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = (.35, 1.0) if rim else (0.0, .9)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = a, b
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    fac = mr.outputs["Result"]
    if not rim:   # light has no wall: bright core, fading out to the sides
        pw = nt.nodes.new("ShaderNodeMath")
        pw.operation = "MULTIPLY"
        nt.links.new(fac, pw.inputs[0])
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation, inv.inputs[0].default_value = "SUBTRACT", 1.0
        nt.links.new(lw.outputs["Facing"], inv.inputs[1])
        nt.links.new(inv.outputs[0], pw.inputs[1])
        fac = pw.outputs[0]
    if not rim:   # light only adds, it never hides what is behind it
        add = nt.nodes.new("ShaderNodeAddShader")
        st = nt.nodes.new("ShaderNodeMath")
        st.operation, st.inputs[1].default_value = "MULTIPLY", strength
        nt.links.new(fac, st.inputs[0])
        nt.links.new(st.outputs[0], em.inputs["Strength"])
        nt.links.new(tr.outputs[0], add.inputs[0])
        nt.links.new(em.outputs[0], add.inputs[1])
        nt.links.new(add.outputs[0], out.inputs[0])
        return m
    nt.links.new(fac, mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def _ghost(o):
    """Light and air throw no shadow."""
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


def beam(x, y, z, p, rng):
    """Searchlight cone that ends in a bright circle at "at": "r" = circle, "h" = height, "dx"/"dy" = where it comes from,
    "power" of the real light in it (0 = none). Move it with keys."""
    r, h, dx, dy = p.get("r", 7.0), p.get("h", 90.0), p.get("dx", 0.0), p.get("dy", 0.0)
    g, m = Geo(), _light_mat(f"beam{p.get('alpha', .2)}", (.86, .94, 1.0), 1.0, p.get("alpha", .20))
    X, Y = np.array([1., 0, 0]), np.array([0, 1., 0])
    if p.get("apex"):   # "at" is the lamp itself: turn the cone with rot keys
        off = np.array((-dx, -dy, -h))
    else:
        off = np.zeros(3)
    r1 = p.get("r1", r * .12)
    g.rings([(tuple(np.array((dx * t, dy * t, h * t)) + off), X, Y, r + (r1 - r) * t, r + (r1 - r) * t) for t in (0, .25, .5, .75, 1)], m, e=2, seg=40, cap=False)
    o = [_ghost(put(g, "beam", (x, y, z)))]
    if p.get("disc", True):
        d = Geo()
        d.cyl(r * .98, .02, (0, 0, .07), _light_mat("beamdisc", (.90, .96, 1.0), 1.0, .16), seg=48)
        o.append(_ghost(put(d, "beamdisc", (x, y, z))))
    if p.get("power", 60000):
        ld = bpy.data.lights.new("beamspot", "SPOT")
        ld.energy, ld.color, ld.shadow_soft_size = p.get("power", 60000), (.88, .95, 1.0), .4
        lh = min(h, 46.0)
        ld.spot_size, ld.spot_blend = 2 * math.atan(r / lh) * 1.04, .12
        lo = bpy.data.objects.new("beamspot", ld)
        bpy.context.collection.objects.link(lo)
        q = lh / h
        lo.location = (x + dx * q, y + dy * q, z + lh)
        lo.rotation_mode = "QUATERNION"
        lo.rotation_quaternion = Vector((-dx * q, -dy * q, -lh)).to_track_quat("-Z", "Y")
        rq = lo.rotation_quaternion.to_euler()
        lo.rotation_mode = "XYZ"
        lo.rotation_euler = rq
        o.append(lo)
    return o


BRONZE = (.60, .36, .12)


def _bellwall(g, prof, m, gap=None, ztop=0.0, seg=48):
    """Lathed shell; quads inside the door gap (half angle in rad around -y, below ztop) are left out."""
    v, f = [], []
    for zz, r in prof:
        for j in range(seg):
            a = 2 * math.pi * (j + .5) / seg - math.pi / 2
            v.append((r * math.cos(a), r * math.sin(a), zz))
    for i in range(len(prof) - 1):
        for j in range(seg):
            a = (2 * math.pi * (j + 1) / seg + math.pi) % (2 * math.pi) - math.pi
            if gap and abs(a) < gap and prof[i + 1][0] <= ztop + .01:
                continue
            f.append((i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j))
    g.add(v, f, m)


def diving_bell(x, y, z, p, rng):
    """Riveted brass diving bell on a chain, r 4.4, open doorway to the front with a warm cabin inside (bench, red blanket, mug,
    lamp). The door is the piece bell_door at the same "at"."""
    def make():
        g, br, dk = Geo(), mat(BRONZE, "metal"), mat((.26, .14, .05), "metal")
        pr = [(.3, 4.3), (1.2, 4.45), (3.6, 4.45), (6.9, 4.25), (8.6, 3.6), (9.9, 2.4), (10.6, 1.0), (10.7, .05)]
        _bellwall(g, pr, br, gap=.44, ztop=6.9)
        _bellwall(g, [(zz, max(.04, r - .28)) for zz, r in pr], mat((.62, .36, .18), "cloth"), gap=.44, ztop=6.9)
        g.cyl(4.4, .3, (0, 0, .3), dk, seg=48)
        g.cyl(4.1, .06, (0, 0, .49), mat((.34, .20, .10), "wood"), seg=48)
        for zz, r in ((.35, 4.5), (3.6, 4.52), (6.95, 4.34), (8.6, 3.68)):
            for a0, a1 in (((-60, 240) if zz < 6.5 else (0, 360)),):
                g.torus(r, .16, (0, 0, zz), dk, arc=(a0, a1), seg=54)
            n = 34
            for j in range(n):
                a = 2 * math.pi * j / n
                if zz < 6.5 and abs((a + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi) < .5:
                    continue
                g.ball(.13, ((r + .06) * math.cos(a), (r + .06) * math.sin(a), zz + .32), br, seg=8)
        for s in (-1, 1):   # door frame
            a = -math.pi / 2 + s * .47
            g.rbox((.42, .55, 6.7), (4.42 * math.cos(a), 4.42 * math.sin(a), 3.6), dk, .08, r=(0, 0, a + math.pi / 2))
        g.rbox((4.6, .7, .5), (0, -4.15, 6.95), dk, .1)
        for a in (.35, math.pi - .35):   # side portholes
            c, s = math.cos(a), math.sin(a)
            g.cyl(1.0, .3, (4.42 * c, 4.42 * s, 4.9), mat((1, .74, .36), glow=2.4), r=(1.57, 0, a + math.pi / 2), seg=26)
            g.torus(1.05, .2, (4.5 * c, 4.5 * s, 4.9), dk, r=(1.57, 0, a + math.pi / 2), seg=30)
        g.torus(.8, .22, (0, 0, 11.3), dk, r=(1.57, 0, 0), seg=24)
        for k in range(46):   # chain into the dark
            g.torus(.42, .12, (0, 0, 12.2 + k * .95), dk, r=(1.57, 0, 1.57 * (k % 2)), seg=12, sc=(.72, 1.45))
        # cabin: bench, folded blanket, mug, lamp, gauge
        w = mat((.44, .26, .12), "wood")
        g.rbox((5.4, 1.5, .3), (0, 2.6, 2.0), w, .08)
        for s in (-1, 1):
            g.rbox((.3, 1.2, 1.5), (s * 2.0, 2.6, 1.2), w, .05)
        for k in range(3):
            g.rbox((2.1, 1.3, .26), (-.9, 2.5, 2.3 + k * .25), mat((.72, .03, .05), "knit"), .1)
        _mug(g, (1.2, 2.3, 2.17), 1.3)
        g.ball(.5, (0, 0, 9.0), mat((1, .78, .42), glow=9), seg=14)
        g.cyl(.62, .2, (0, 0, 9.5), dk, seg=16)
        g.cyl(.5, .2, (2.2, 3.3, 5.2), mat(WHITE), r=(1.57, 0, -.55), seg=20)
        g.torus(.52, .09, (2.2, 3.2, 5.2), mat(BRASS, "metal"), r=(1.57, 0, -.55), seg=22)
        return g
    o = [put(shared("divbell", make), "divbell", (x, y, z))]
    ld = bpy.data.lights.new("dbl", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = p.get("power", 420), (1, .74, .42), .5
    lo = bpy.data.objects.new("dbl", ld)
    bpy.context.collection.objects.link(lo)
    lo.location = (x, y - .2, z + 7.6)
    return o + [lo]


def _mug(g, at, s=1.0, hx=1):
    w, rd = mat((.92, .92, .90)), mat((.75, .03, .04))
    x, y, z = at
    g.shell([(0, .27 * s, .27 * s), (.62 * s, .29 * s, .29 * s)], w, .03, at=at, e=2, seg=24)
    g.cyl(.27 * s, .04, (x, y, z + .02), w, seg=20)
    g.torus(.30 * s, .03 * s, (x, y, z + .62 * s), rd, seg=24)
    g.torus(.19 * s, .05 * s, (x + hx * .36 * s, y, z + .32 * s), w, r=(1.57, 0, 0), seg=16)
    g.cyl(.26 * s, .02, (x, y, z + .5 * s), mat((.20, .08, .03)), seg=20)
    for k in range(3):   # a marshmallow or three
        g.rbox((.12 * s, .12 * s, .1 * s), (x + .11 * s * math.cos(k * 2.1), y + .11 * s * math.sin(k * 2.1), z + .53 * s), mat((.95, .88, .88)), .03)


def bell_door(x, y, z, p, rng):
    """Curved brass door of the diving bell with porthole and wheel. "at" = the bell's hinge: bell x - 1.95, y - 3.95."""
    g, br, dk = Geo(), mat(BRONZE, "metal"), mat((.26, .14, .05), "metal")
    g.rbox((3.9, .34, 6.2), (1.95, -.25, 3.75), br, .1)
    for sx, sz, w, h in ((1.95, .95, 3.7, .3), (1.95, 6.6, 3.7, .3), (.25, 3.75, .3, 6.0), (3.65, 3.75, .3, 6.0)):
        g.rbox((w, .2, h), (sx, -.48, sz), dk, .05)
    g.cyl(.95, .44, (1.95, -.25, 5.0), mat((1, .74, .36), glow=2.2), r=(1.57, 0, 0), seg=28)
    g.torus(1.0, .18, (1.95, -.46, 5.0), dk, r=(1.57, 0, 0), seg=30)
    g.torus(.62, .1, (1.95, -.80, 2.5), mat((.55, .05, .04), "metal"), r=(1.57, 0, 0), seg=26)
    for k in range(3):
        a = k * math.pi / 3
        g.tube([(1.95 - .6 * math.cos(a), -.80, 2.5 - .6 * math.sin(a)), (1.95 + .6 * math.cos(a), -.80, 2.5 + .6 * math.sin(a))], .06, mat((.55, .05, .04), "metal"), seg=6)
    g.cyl(.14, .5, (1.95, -.6, 2.5), dk, r=(1.57, 0, 0), seg=10)
    for zz in (1.5, 3.75, 6.0):
        g.cyl(.22, .7, (0, -.2, zz), dk, seg=12)
        for xx in (.9, 1.9, 2.9):
            g.ball(.1, (xx, -.45, zz + (.3 if zz < 3 else -.3)), br, seg=8) if abs(zz - 3.75) > 1 else None
    return [put(g, "belldoor", (x, y, z))]


def bell_cabin(x, y, z, p, rng):
    """Inside of the diving bell, open to the camera: riveted brass wall panels, bench, big round window (centre z 6.2, r 2.0,
    y 5) you can look out of."""
    g, br, dk = Geo(), mat((.64, .40, .16), "metal"), mat((.26, .14, .05), "metal")
    R, cz, H, hw, seg = 2.0, 6.2, 11.0, 3.4, 40
    a = [2 * math.pi * j / seg + math.pi / 4 for j in range(seg)]
    out = []
    for t in a:
        dx, dz = math.cos(t), math.sin(t)
        q = min(hw / abs(dx) if abs(dx) > 1e-6 else 99, ((H - cz) / dz) if dz > 1e-6 else (cz / -dz if dz < -1e-6 else 99))
        out.append((dx * q, 0, cz + dz * q))
    v = [(R * math.cos(t), 0, cz + R * math.sin(t)) for t in a] + out
    g.add(v, [(j, (j + 1) % seg, seg + (j + 1) % seg, seg + j) for j in range(seg)], br, at=(0, 5, 0), flat=True)
    g.torus(R + .1, .32, (0, 4.9, cz), dk, r=(1.57, 0, 0), seg=44)
    for k in range(16):
        g.ball(.13, ((R + .12) * math.cos(k * .3927), 4.55, cz + (R + .12) * math.sin(k * .3927)), br, seg=8)
    for s in (-1, 1):
        for k, (px, py, an) in enumerate(((4.55, 3.55, 52), (5.85, .2, 82), (5.9, -4.2, 98))):
            ln = 4.3 if k == 0 else 4.6
            g.box((ln, .2, H), (s * px, py, H / 2), br, r=(0, 0, -s * math.radians(an)))
            g.rbox((.35, .35, H), (s * (px + (1.25 if k == 0 else .05 if k == 1 else -.3)), py - (1.65 if k == 0 else 2.2), H / 2), dk, .08)
        for zz in (.6, 3.4, 8.6):
            g.rbox((4.3, .3, .4), (s * 4.5, 3.45, zz), dk, .08, r=(0, 0, -s * math.radians(52)))
            for j in range(6):
                q = -1.7 + j * .68
                g.ball(.12, (s * (4.42 + q * math.cos(math.radians(52))), 3.3 - q * math.sin(math.radians(52)), zz), br, seg=8)
    for zz in (.6, 9.4):
        g.rbox((6.8, .3, .4), (0, 4.85, zz), dk, .08)
    g.cyl(7.5, .3, (0, 0, -.16), mat((.34, .20, .10), "wood"), seg=40)
    for k in range(15):
        g.box((.05, 13, .02), (-7 + k, 0, .01), mat((.12, .07, .04)))
    g.cyl(7.6, .3, (0, 0, H), br, seg=40)
    w = mat((.44, .26, .12), "wood")
    g.rbox((7.4, 1.9, .3), (0, 3.2, 1.5), w, .08)
    for s in (-1, 0, 1):
        g.rbox((.4, 1.5, 1.4), (s * 3.0, 3.3, .7), w, .06)
    # gauge, valves, pipes, lamp
    g.cyl(.8, .25, (-4.0, 3.6, 6.6), mat(WHITE), r=(1.57, 0, .9), seg=26)
    g.torus(.84, .13, (-3.95, 3.5, 6.6), mat(BRASS, "metal"), r=(1.57, 0, .9), seg=28)
    g.tube([(-3.85, 3.42, 6.55), (-3.55, 3.05, 7.05)], .05, mat((.75, .03, .04)), seg=6)
    g.tube([(4.1, 3.2, .3), (4.1, 3.2, 5.0), (3.9, 3.4, 7.2), (3.9, 3.5, 10.8)], .16, mat((.50, .16, .08), "metal"), seg=10)
    g.torus(.6, .1, (4.0, 2.8, 4.6), mat((.70, .05, .04), "metal"), r=(1.57, 0, -.9), seg=24)
    g.cyl(.55, .5, (0, .6, 10.5), dk, seg=16)
    g.ball(.5, (0, .6, 10.0), mat((1, .78, .42), glow=8), seg=14)
    return [put(g, "cabin", (x, y, z))]


def lantern(x, y, z, p, rng):
    """Small brass storm lantern, "lit"."""
    lit = p.get("lit", True)
    o = put(shared(("lantern", lit), lambda: _lantern(Geo(), lit)), "lantern", (x, y, z), 0, p.get("scale", 1.0))
    if lit and p.get("power", 0):
        ld = bpy.data.lights.new("lanl", "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = p["power"], (1, .66, .28), .3
        lo = bpy.data.objects.new("lanl", ld)
        bpy.context.collection.objects.link(lo)
        lo.location = (x, y, z + 1.9)
        return [o, lo]
    return [o]


def _lantern(g, lit=True, at=(0, 0, 0)):
    x, y, z = at
    b = mat(BRASS, "metal")
    g.cyl(.42, .2, (x, y, z + .1), b, seg=18)
    g.cyl(.30, .75, (x, y, z + .57), mat((1, .62, .20), glow=7) if lit else mat((.10, .10, .11), "leather"), seg=18)
    for k in range(4):
        c, s = math.cos(k * 1.571 + .78) * .38, math.sin(k * 1.571 + .78) * .38
        g.cyl(.035, .8, (x + c, y + s, z + .57), b, seg=6)
    g.cyl(.40, .12, (x, y, z + 1.0), b, seg=18)
    g.cyl(.26, .28, (x, y, z + 1.18), b, r2=.12, seg=16)
    g.torus(.34, .035, (x, y, z + 1.36), b, r=(1.57, 0, 0), arc=(0, 180), seg=18)
    return g


def street_lantern(x, y, z, p, rng):
    """Iron harbor lantern on a crooked post, "lit"."""
    lit = p.get("lit", True)

    def make():
        g, ir = Geo(), mat((.06, .07, .07), "metal")
        g.zloft([(0, .55, .55), (.5, .5, .5), (.7, .24, .24), (6.8, .17, .17)], ir, e=2, seg=14)
        g.tube([(0, 0, 6.7), (0, -.1, 7.8), (.0, -.8, 8.5), (0, -1.5, 8.2)], .13, ir, seg=8)
        g.torus(.35, .06, (0, -.5, 7.6), ir, r=(0, 1.57, 0), seg=16)
        _lantern(g, lit, (0, -1.5, 6.6))
        return g
    o = [put(shared(("stlan", lit), make), "stlan", (x, y, z), 0)]
    if lit:
        ld = bpy.data.lights.new("stl", "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = p.get("power", 420), (1, .68, .32), .4
        lo = bpy.data.objects.new("stl", ld)
        bpy.context.collection.objects.link(lo)
        lo.location = (x, y - 2.2, z + 6.6)
        o.append(lo)
    return o


def street_clock(x, y, z, p, rng):
    """Post clock, "hour"."""
    g, ir, hr = Geo(), mat((.05, .10, .09), "metal"), p.get("hour", 12.0)
    g.zloft([(0, .8, .8), (.8, .7, .7), (1.1, .34, .34), (8.0, .24, .24)], ir, e=2, seg=18)
    g.cyl(1.75, .8, (0, 0, 9.8), ir, r=(1.57, 0, 0), seg=40)
    g.cyl(1.52, .1, (0, -.42, 9.8), mat((1, .92, .74), glow=.9), r=(1.57, 0, 0), seg=40)
    for k in range(12):
        a = k * math.pi / 6
        g.box((.12, .05, .36 if k % 3 == 0 else .2), (1.25 * math.sin(a), -.49, 9.8 + 1.25 * math.cos(a)), mat(BLACK), r=(0, a, 0))
    for ln, w, a in ((.8, .16, hr % 12 * math.pi / 6), (1.15, .1, hr % 1 * 2 * math.pi)):
        g.box((w, .05, ln), (ln / 2 * math.sin(a), -.53 - w * .2, 9.8 + ln / 2 * math.cos(a)), mat(BLACK), r=(0, a, 0))
    g.zloft([(11.4, .7, .5), (11.7, .3, .3), (12.3, .05, .05)], ir, e=2, seg=14)
    return [put(g, "stclock", (x, y, z))]


def siren(x, y, z, p, rng):
    """Turning head of the town siren with two horns; put it on a post (a cylinder) and turn it with rot keys."""
    g, rd = Geo(), mat((.70, .06, .04), "metal")
    g.cyl(.55, .9, (0, 0, .45), rd, seg=20)
    X, Z = np.array([1., 0, 0]), np.array([0, 0, 1.])
    for s in (-1, 1):
        g.rings([((0, s * yy, .5), X, Z, r, r) for yy, r in ((.3, .3), (.8, .34), (1.4, .55), (1.8, .95), (1.86, .96), (1.7, .8), (1.3, .4))], rd, e=2, seg=24)
        g.ball(.28, (0, s * 1.3, .5), mat((.12, .02, .02)), seg=12)
    g.ball(.3, (0, 0, 1.1), mat((1, .25, .06), glow=6), seg=14)
    return [put(g, "siren", (x, y, z))]



def drops(x, y, z, p, rng):
    """Water dripping for ever from height z down to "to_z" ("count" places within "w" x "d")."""
    out, z1 = [], p.get("to_z", 0.0)
    g = Geo()
    m = mat((.55, .80, .95), glow=.7)
    s = p.get("size", 1.0)
    g.zloft([(-.16 * s, .02, .02), (-.1 * s, .075 * s, .075 * s), (0, .085 * s, .085 * s), (.16 * s, .045 * s, .045 * s), (.42 * s, .008, .008)], m, e=2, seg=10)
    me = g.mesh("drop")
    for k in range(int(p.get("count", 8))):
        o = bpy.data.objects.new("drop", me)
        bpy.context.collection.objects.link(o)
        n = int(p.get("count", 8))
        o.location = (x + (0 if n == 1 else rng.uniform(-.5, .5) * p.get("w", 0)), y + (0 if n == 1 else rng.uniform(-.5, .5) * p.get("d", 0)), z)
        per, ph = rng.uniform(20, 32), rng.uniform(0, 30)
        o.keyframe_insert("location", frame=1 - ph)
        o.location.z = z1
        o.keyframe_insert("location", frame=1 - ph + per)
        from render import all_fcurves
        for fc in all_fcurves(o.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
            fc.modifiers.new("CYCLES")
        out.append(o)
    return out


def tin_bucket(x, y, z, p, rng):
    """Tin bucket full to the brim."""
    def make():
        g, t = Geo(), mat((.62, .65, .68), "metal")
        g.shell([(0, .55, .55), (1.25, .78, .78)], t, .05, e=2, seg=28)
        g.cyl(.54, .06, (0, 0, .04), t, seg=24)
        for zz, r in ((.12, .585), (.75, .70), (1.25, .80)):
            g.torus(r, .035, (0, 0, zz), t, seg=28)
        g.cyl(.74, .02, (0, 0, 1.12), mat((.10, .30, .42), "leather"), seg=28)
        g.torus(.80, .03, (0, 0, 1.2), mat((.3, .3, .32), "metal"), r=(.5, 0, 0), arc=(0, 180), seg=20)
        return g
    return [put(shared("tinbucket", make), "tinbucket", (x, y, z), 0, p.get("scale", 1.0))]


def barrel(x, y, z, p, rng):
    def make():
        g, w = Geo(), mat((.38, .22, .10), "wood")
        g.zloft([(0, 1.0, 1.0), (.8, 1.2, 1.2), (1.6, 1.26, 1.26), (2.4, 1.2, 1.2), (3.2, 1.0, 1.0)], w, e=2, seg=28)
        for zz, r in ((.35, 1.12), (1.0, 1.24), (2.2, 1.24), (2.85, 1.12)):
            g.torus(r, .06, (0, 0, zz), mat((.12, .12, .13), "metal"), seg=30)
        g.cyl(.9, .05, (0, 0, 3.2), mat((.28, .16, .07), "wood"), seg=24)
        return g
    return [put(shared("barrel", make), "barrel", (x, y, z), 0, p.get("scale", 1.0))]


def fish_net(x, y, z, p, rng):
    """Fishing net hanging from z, "w" x "h", with cork floats."""
    g, w, h = Geo(), p.get("w", 6.0), p.get("h", 5.0)
    m = mat((.42, .36, .22), "knit")
    f = lambda u, v: (u * w - w / 2, -.25 * math.sin(u * 9 + v * 3) - .1, -h * v - .9 * math.sin(math.pi * u) * v)
    n, k = int(w / .55), int(h / .55)
    for i in range(n + 1):
        g.tube([f(i / n, j / 8) for j in range(9)], .028, m, seg=4)
    for j in range(k + 1):
        g.tube([f(i / 14, j / k) for i in range(15)], .028, m, seg=4)
    for i in range(0, n + 1, 2):
        a = f(i / n, 0)
        g.cyl(.2, .4, a, mat((.80, .30, .08)), r=(0, 1.57, 0), seg=12)
    return [put(g, "net", (x, y, z))]


def chest(x, y, z, p, rng):
    """Open sea chest."""
    g, w, ir = Geo(), mat((.34, .17, .07), "wood"), mat((.10, .10, .11), "metal")
    g.shell([(0, 2.0, 1.1), (1.9, 2.0, 1.1)], w, .18, e=12, seg=60)
    g.box((3.9, 2.1, .1), (0, 0, .1), w)
    g.rbox((4.1, .35, 2.1), (0, 1.45, 2.75), w, .12, r=(-.35, 0, 0))
    for sx in (-1.4, 1.4):
        g.box((.25, .06, 1.9), (sx, -1.13, .95), ir)
        g.box((.25, .06, 2.0), (sx, 1.22, 2.75), ir, r=(-.35, 0, 0))
    for k in range(4):
        g.rbox((1.5, 1.2, .16), (-.7 + .45 * k, -.1 + .1 * (k % 2), 1.3 + .1 * k), mat([(.7, .65, .5), (.15, .22, .4), (.5, .12, .1), (.6, .6, .55)][k], "cloth"), .05, r=(0, .1 * (k % 2), .3 * k))
    return [put(g, "chest", (x, y, z))]


def _mini_harbor(g, at, w, h, old=True):
    """Little painted view of the harbor with blue water, on a panel facing -y."""
    x, y, z = at
    P_ = lambda c: mat(tuple(v * (.85 if old else 1) for v in c), "cloth")
    g.box((w, .04, h), (x, y, z), P_((.42, .70, .92)))
    g.box((w, .05, h * .34), (x, y - .005, z - h * .33), P_((.06, .32, .62)))
    g.cyl(h * .09, .05, (x + w * .30, y - .01, z + h * .32), mat((1, .85, .3), glow=.6), r=(1.57, 0, 0), seg=18)
    for k in range(6):
        c = [(.75, .25, .18), (.90, .75, .45), (.35, .55, .50), (.80, .50, .30), (.55, .35, .45), (.88, .85, .75)][k]
        hw, hh, cx = w * .135, h * (.22 + .05 * (k % 3)), x - w * .40 + k * w * .16
        g.box((hw, .03, hh), (cx, y - .035, z - h * .16 + hh / 2), P_(c))
        g.poly([(-hw * .6, 0), (hw * .6, 0), (0, hw * .7)], .03, P_((.22, .10, .08)), at=(cx, y - .04, z - h * .16 + hh))
        g.box((hw * .25, .02, hh * .25), (cx, y - .055, z - h * .16 + hh * .55), P_((.12, .16, .22)))
    for k, q in enumerate((-.22, .18)):
        g.poly([(-w * .10, 0), (w * .10, 0), (w * .07, -h * .06), (-w * .07, -h * .06)][::-1], .03, P_((.80, .12, .08) if k else (.92, .90, .85)), at=(x + q * w, y - .06, z - h * .30 - .04 * k * h))
        g.poly([(0, 0), (w * .07, 0), (0, h * .16)], .02, P_((.95, .95, .9)), at=(x + q * w, y - .07, z - h * .29 - .04 * k * h))


def _h_photo(g):
    g.rbox((2.5, .14, 1.9), (-.7, -.18, .1), mat((.42, .24, .08), "wood"), .05)
    _mini_harbor(g, (-.7, -.28, .1), 2.1, 1.5)


def _h_mug(g):
    _mug(g, (.42, -.12, -.25), 1.15, hx=-1)


def _h_lantern(g):
    _lantern(g, True, (0, -.05, -1.55))


def _h_roller(g):
    g.cyl(.07, 1.3, (0, -.1, .3), mat((.75, .15, .08)), seg=8)
    g.tube([(0, -.1, .9), (.0, -.1, 1.2), (.45, -.1, 1.3)], .04, mat(STEEL, "metal"), seg=6)
    g.cyl(.26, 1.2, (0, -.1, 1.45), mat((.015, .015, .02), "leather"), r=(0, 1.57, 0), seg=16)


def _h_tin_bucket(g):
    t = mat((.62, .65, .68), "metal")
    g.shell([(-1.0, .55, .55), (.15, .74, .74)], t, .05, at=(-.62, -.45, 0), e=2, seg=28)
    g.cyl(.55, .05, (-.62, -.45, -.97), t, seg=24)
    g.torus(.76, .035, (-.62, -.45, .15), t, seg=28)
    g.cyl(.70, .02, (-.62, -.45, .02), mat((.10, .30, .42), "leather"), seg=28)


def _h_pencil(g):
    g.cyl(.05, .8, (0, -.1, .2), mat((.95, .65, .05)), seg=8)
    g.cyl(.05, .16, (0, -.1, .68), mat((.85, .65, .45)), r2=.005, seg=8)


def photo_frame(x, y, z, p, rng):
    """Old carved picture frame with nothing in it, "w" x "h" inside, to look through."""
    g, w, h = Geo(), p.get("w", 9.0), p.get("h", 15.0)
    m, go = mat((.34, .18, .06), "wood"), mat((.72, .50, .16), "metal")
    for s in (-1, 1):
        g.rbox((1.1, .6, h + 2.2), (s * (w / 2 + .55), 0, 0), m, .15)
        g.rbox((w + 2.2, .62, 1.1), (0, 0, s * (h / 2 + .55)), m, .15)
        g.rbox((.16, .66, h + .1), (s * (w / 2 + .08), 0, 0), go, .05)
        g.rbox((w + .1, .66, .16), (0, 0, s * (h / 2 + .08)), go, .05)
        for q in (-1, 1):
            g.ball(.62, (s * (w / 2 + .55), -.2, q * (h / 2 + .55)), go, scale=(1, .5, 1), seg=16)
    return [put(g, "pframe", (x, y, z))]


def gull(x, y, z, p, rng):
    g, w = Geo(), mat((.95, .95, .93), "cloth")
    g.ball(.5, (0, 0, 0), w, scale=(1.7, .8, .75), seg=14)
    g.ball(.32, (.85, 0, .22), w, seg=12)
    g.cyl(.1, .4, (1.25, 0, .18), mat((.95, .6, .05)), r=(0, 1.57, 0), r2=.02, seg=8)
    for s in (-1, 1):
        g.poly([(-.35, 0), (.4, 0), (.15, 1.3), (-.35, 1.9)], .07, w, at=(0, s * .3, .15), r=(s * -1.05, 0, 0))
        g.poly([(-.38, 0), (.05, 0), (-.5, .7)], .06, mat((.15, .15, .17)), at=(-.0, s * 1.95, .98), r=(s * -1.35, 0, 0))
    return [put(g, "gull", (x, y, z), math.radians(p.get("spin", 0)), p.get("scale", 1.0))]


def anchor(x, y, z, p, rng):
    g, m = Geo(), mat((.20, .13, .10), "metal")
    g.cyl(.22, 5.0, (0, 0, 2.8), m, seg=12)
    g.rbox((2.4, .35, .35), (0, 0, 4.7), m, .1)
    g.torus(.45, .13, (0, 0, 5.6), m, r=(1.57, 0, 0), seg=18)
    g.torus(1.9, .24, (0, 0, 2.2), m, r=(1.57, 0, 0), arc=(200, 340), seg=26)
    for s in (-1, 1):
        g.poly([(-.5, 0), (.5, 0), (0, 1.0)], .3, m, at=(s * 1.85, .15, 1.4), r=(0, s * .5, 0))
    return [put(g, "anchor", (x, y, z), 0, p.get("scale", 1.0))]


def starfish(x, y, z, p, rng):
    g, m = Geo(), mat(tuple(p.get("color", (.85, .25, .08))), "cloth")
    for k in range(5):
        a = k * 2 * math.pi / 5
        g.tube([(0, 0, .12), (.5 * math.cos(a), .5 * math.sin(a), .12), (.95 * math.cos(a), .95 * math.sin(a), .06)], [.24, .17, .05], m, seg=8)
    return [put(g, "starfish", (x, y, z), rng.uniform(0, 6), p.get("scale", 1.0))]


def big_fish(x, y, z, p, rng):
    """Friendly striped fish, nose to +x."""
    g, o_, w = Geo(), mat(tuple(p.get("color", (.98, .38, .03))), "leather"), mat(WHITE, "leather")
    X, Z = np.array([0, 1., 0]), np.array([0, 0, 1.])
    g.rings([((xx, 0, 0), X, Z, a, b) for xx, a, b in ((-1.5, .08, .22), (-1.0, .22, .5), (-.3, .42, .85), (.4, .46, .92), (1.0, .36, .66), (1.4, .16, .3), (1.5, .02, .05))], o_, e=2, seg=26)
    for xx, a, b in ((.72, .43, .84), (-.55, .37, .75)):
        g.rings([((xx - .16, 0, 0), X, Z, a, b), ((xx - .12, 0, 0), X, Z, a + .02, b + .03), ((xx + .12, 0, 0), X, Z, a + .02, b + .02), ((xx + .16, 0, 0), X, Z, a, b)], w, e=2, seg=26)
    for pts, at in (([(0, 0), (-1.0, .95), (-.75, 0), (-1.0, -.95)], (-1.35, 0, 0)), ([(-.8, 0), (.6, 0), (-.5, .75)], (0, 0, .82)), ([(-.4, 0), (.3, 0), (-.5, -.6)], (0, 0, -.82))):
        g.poly(pts, .08, o_, at=at)
    for s in (-1, 1):
        g.ball(.21, (1.02, s * .31, .2), w, seg=12)
        g.ball(.12, (1.1, s * .44, .2), mat(BLACK), seg=10)
        g.poly([(0, 0), (-.7, .3), (-.6, -.35)], .05, o_, at=(.35, s * .45, -.1), r=(0, 0, -s * .5))
    return [put(g, "bfish", (x, y, z), math.radians(p.get("spin", 0)), p.get("scale", 1.0))]


def whale(x, y, z, p, rng):
    """Whale, 40 long, head to +x."""
    g, m, b = Geo(), mat((.10, .17, .27), "leather"), mat((.55, .62, .68), "leather")
    X, Z = np.array([0, 1., 0]), np.array([0, 0, 1.])
    g.rings([((xx, 0, zz), X, Z, a, c) for xx, zz, a, c in ((-19, 1.6, .5, .4), (-15, 1.1, 1.3, 1.2), (-9, .5, 2.8, 2.7), (-2, 0, 4.4, 4.3), (6, 0, 5.0, 4.8), (12, -.2, 4.5, 4.1), (16, -.6, 3.2, 2.8), (18.6, -1.0, 1.4, 1.1), (19.2, -1.1, .2, .2))], m, e=2.2, seg=36)
    g.rings([((xx, 0, zz), X, Z, a, c) for xx, zz, a, c in ((-4, -1.3, 2.0, 2.4), (2, -1.2, 4.0, 3.8), (8, -1.2, 4.4, 3.95), (13, -1.4, 3.7, 3.2), (17, -1.6, 2.2, 1.8), (18.6, -1.7, .4, .3))], b, e=2.2, seg=32)
    for s in (-1, 1):
        g.poly([(0, 0), (-4.4, 5.6), (-6.2, 5.2), (-3.0, 0)], .5, m, at=(-17, 0, 1.6), r=(math.radians(-90 * s), 0, 0))
        g.poly([(2.0, 0), (-1.6, 0), (-6.0, 6.4), (-4.2, 6.6)], .5, m, at=(7, s * 4.2, -2.0), r=(math.radians(-118 * s), 0, 0))
        g.ball(.42, (14.3, s * 3.75, -.2), mat(WHITE), seg=12)
        g.ball(.28, (14.5, s * 3.98, -.2), mat(BLACK), seg=10)
        for k in range(5):
            g.tube([(17.6 - k * .4, s * (1.4 + k * .45), -2.2 - k * .16), (8 - k, s * (2.6 + k * .4), -3.6 + k * .22), (1 - k, s * (2.0 + k * .4), -3.6 + k * .3)], .07, m, seg=5)
    return [put(g, "whale", (x, y, z), math.radians(p.get("spin", 0)), p.get("scale", 1.0))]


def bubble(x, y, z, p, rng):
    """Huge dome of air, "r"; only the edge shines."""
    r = p.get("r", 80.0)
    g = Geo()
    g.ball(r, (0, 0, 0), _light_mat("bubbleskin", (.45, .85, 1.0), 1.1, .05, rim=.75), scale=(1, 1, p.get("flat", .72)), seg=64)
    return [_ghost(put(g, "bubble", (x, y, z)))]


def searchlight(x, y, z, p, rng):
    """Ship's searchlight, 6 high; the drum looks to -y and down by "dip" degrees."""
    g, m, gr = Geo(), mat((.82, .80, .76), "metal"), mat((.18, .19, .20), "metal")
    g.cyl(1.7, .6, (0, 0, .3), gr, seg=28)
    g.cyl(.5, 1.8, (0, 0, 1.4), gr, seg=16)
    for s in (-1, 1):
        g.rbox((.35, .9, 3.4), (s * 2.35, 0, 3.6), gr, .1)
    g.rbox((5.0, .9, .4), (0, 0, 2.1), gr, .1)
    import geo
    d = Geo()
    X, Z = np.array([1., 0, 0]), np.array([0, 0, 1.])
    d.rings([((0, yy, 0), X, Z, r, r) for yy, r in ((1.9, .6), (1.7, 1.4), (.9, 2.0), (-1.6, 2.1), (-1.7, 2.2), (-1.95, 2.2), (-1.95, 1.95), (-1.6, 1.9))], m, e=2, seg=36)
    d.cyl(1.9, .1, (0, -1.6, 0), mat((.92, .97, 1.0), glow=14), r=(1.57, 0, 0), seg=36)
    for k in range(5):
        d.box((.08, .1, 3.9 * math.cos((k - 2) * .42)), ((k - 2) * .78, -1.9, 0), gr)
    for k in range(6):
        d.torus(2.04, .06, (0, -1.2 + k * .4, 0), gr, r=(1.57, 0, 0), seg=30)
    R = geo.rot(math.radians(p.get("dip", 25)), 0, 0)
    for v, n in zip(d.v, d.n):
        v[:] = v @ R.T + (0, 0, 4.7)
        n[:] = n @ R.T
    a, b = put(g, "slbase", (x, y, z)), put(d, "sldrum", (x, y, z))
    return [a, b]


def lifebelt(x, y, z, p, rng):
    g = Geo()
    for k in range(8):
        g.torus(.95, .27, (0, 0, 0), mat((.85, .06, .04) if k % 2 else WHITE), r=(1.57, 0, 0), arc=(k * 45, k * 45 + 45), seg=8)
    return [put(g, "lifebelt", (x, y, z))]


def crane(x, y, z, p, rng):
    """Red deck crane, arm to -x ("reach"), hook wire down to "hook" z."""
    g, rd, st = Geo(), mat((.75, .07, .05), "metal"), mat((.2, .2, .22), "metal")
    L, H = p.get("reach", 10.0), p.get("h", 17.0)
    g.cyl(1.4, 1.4, (0, 0, .7), st, seg=24)
    g.zloft([(1.4, .9, .9), (H - 3, .6, .6)], rd, e=6, seg=20)
    for s in (-1, 1):
        g.tube([(0, s * .5, H - 5), (-L, s * .35, H)], .2, rd, seg=8)
    for k in range(8):
        t = k / 8
        g.tube([(-L * t, .5, H - 5 + 5 * t), (-L * (t + .125), -.4, H - 5 + 5 * (t + .125))], .1, rd, seg=6)
    g.tube([(0, 0, H - 3), (-L * .95, 0, H)], .07, st, seg=6)
    g.cyl(.6, .5, (-L, 0, H), st, r=(1.57, 0, 0), seg=18)
    return [put(g, "crane", (x, y, z))]


def ship_deck(x, y, z, p, rng):
    """Deck of the rescue ship: planks, red and white bulwark with rail at the sides and the bow side, wheelhouse at the back left
    (front wall y 8, x -11..3)."""
    g, rd, w = Geo(), mat((.70, .05, .04), "metal"), mat((.88, .88, .86), "metal")
    for k in range(27):
        g.box((.96, 30, .3), (-13 + k, 0, -.15), mat(tuple(c * (.86 + .07 * (k % 4)) for c in (.52, .34, .18)), "wood"))
    for s in (-1, 1):
        g.box((.5, 30, 1.6), (s * 13.6, 0, .6), w)
        g.box((.6, 30.1, 6), (s * 13.7, 0, -3.2), rd)
        for k in range(9):
            g.cyl(.1, 1.8, (s * 13.6, -14 + k * 3.5, 2.2), w, seg=8)
        for zz in (2.2, 3.1):
            g.tube([(s * 13.6, -15, zz), (s * 13.6, 15, zz)], .1, w if zz < 3 else rd, seg=8)
    g.box((27, .5, 1.6), (0, 15, .6), w)
    for k in range(9):
        g.cyl(.1, 1.8, (-13.5 + k * 3.4, 15, 2.2), w, seg=8)
    for zz in (2.2, 3.1):
        g.tube([(-13.6, 15, zz), (13.6, 15, zz)], .1, w if zz < 3 else rd, seg=8)
    # wheelhouse
    g.box((14, 6, 10.5), (-4, 11, 5.25), w)
    g.box((14.1, 6.1, 1.2), (-4, 11, .6), rd)
    g.rbox((15.4, 7.6, .5), (-4, 11, 10.7), rd, .1)
    for k in range(4):
        g.rbox((2.7, .16, 2.0), (-9.2 + k * 3.45, 7.94, 8.6), mat((1, .82, .50), glow=1.6), .08)
        g.rbox((3.0, .12, 2.3), (-9.2 + k * 3.45, 7.98, 8.6), mat((.2, .2, .22), "metal"), .08)
    g.rbox((3.2, .2, 6.6), (-9.0, 7.95, 3.5), mat((.42, .22, .10), "wood"), .08)
    g.torus(.55, .1, (-9.0, 7.8, 4.9), mat(BRASS, "metal"), r=(1.57, 0, 0), seg=20)
    g.cyl(.5, .1, (-9.0, 7.85, 4.9), mat((1, .82, .50), glow=1.6), r=(1.57, 0, 0), seg=20)
    g.cyl(.22, 9, (-4, 11, 15), w, seg=10)
    g.rbox((5, .2, .2), (-4, 11, 17.5), w, .05)
    g.ball(.35, (-4, 11, 19.6), mat((1, .1, .05), glow=8), seg=12)
    g.zloft([(10.9, 1.6, 1.6), (14.5, 1.4, 1.4)], rd, at=(-8.6, 12, 0), e=2, seg=24)
    g.zloft([(12.4, 1.58, 1.58), (13.3, 1.54, 1.54)], w, at=(-8.6, 12, 0), e=2, seg=24)
    return [put(g, "shipdeck", (x, y, z))]


def ship_far(x, y, z, p, rng):
    """The whole rescue ship from below or far away, 60 long along x; z = water line."""
    g, rd, w = Geo(), mat((.70, .05, .04), "metal"), mat((.88, .88, .86), "metal")
    X, Z = np.array([0, 1., 0]), np.array([0, 0, 1.])
    g.rings([((xx, 0, zz), X, Z, a, c) for xx, zz, a, c in ((-30, 1, 5, 4), (-22, 0, 7.5, 5.5), (10, 0, 7.5, 5.5), (24, .8, 4, 5), (32, 2.2, .4, 3.6))], rd, e=3, seg=28)
    return [put(g, "shipfar", (x, y, z))]


def newspaper(x, y, z, p, rng):
    """Yellowed front page, 4.4 x 6 : the Mayor's portrait above a sinking island."""
    g, pa, k_ = Geo(), mat((.80, .68, .42), "cloth"), mat((.06, .05, .05), "cloth")
    g.box((4.4, .05, 6.0), (0, 0, 0), pa)
    for s in (-1, 1):
        g.ball(.13, (s * 2.0, -.08, 2.8), mat((.8, .05, .05)), seg=10)
    g.box((4.0, .03, .06), (0, -.04, 2.05), k_)
    # portrait
    g.box((2.0, .04, 2.2), (0, -.04, .45), mat((.55, .46, .30), "cloth"))
    sk = mat((.78, .60, .42), "cloth")
    g.rbox((.92, .1, .86), (0, -.1, .42), sk, .12)
    g.rbox((1.5, .1, .5), (0, -.09, -.36), k_, .1)
    g.box((1.25, .1, .09), (0, -.13, .84), k_)
    g.box((.86, .1, .56), (0, -.12, 1.14), k_)
    g.box((.86, .11, .1), (0, -.13, .95), mat((.6, .05, .05)))
    for s in (-1, 1):
        g.ball(.055, (s * .2, -.17, .52), k_, seg=8)
        g.tube([(s * .03, -.17, .24), (s * .2, -.18, .27), (s * .34, -.17, .34)], [.06, .06, .02], k_, seg=6)
        for j in range(8):
            g.box((.75, .02, .05), (s * 1.62, -.04, 1.4 - j * .24), mat((.35, .30, .22), "cloth"))
    g.torus(.13, .025, (.2, -.18, .52), mat(BRASS, "metal"), r=(1.57, 0, 0), seg=16)
    # the island goes down
    g.box((4.0, .04, 1.55), (0, -.04, -1.75), mat((.50, .58, .55), "cloth"))
    g.poly([(-1.0, -.55), (1.1, -.55), (.9, .1), (.2, .55), (-.6, .25)], .05, mat((.25, .22, .15), "cloth"), at=(0, -.085, -1.75), r=(0, .28, 0))
    for j in range(3):
        g.box((.3, .05, .35), (-.4 + j * .42, -.10, -1.35 - j * .12), mat((.7, .6, .4), "cloth"), r=(0, .28, 0))
        g.poly([(-.2, 0), (.2, 0), (0, .2)], .05, k_, at=(-.36 + j * .42, -.10, -1.18 - j * .12), r=(0, .28, 0))
    for j in range(3):
        g.tube([(-2.0 + q * .25, -.12 - .02 * j, -2.05 - j * .18 + .07 * math.sin(q * 1.6 + j)) for q in range(17)], .05, mat((.10, .22, .30), "cloth"), seg=5)
    o = [put(g, "newspaper", (x, y, z))]
    for t, zz, s in (("DAILY HARBOR", 2.4, .46), ("ISLAND SUNK!", 1.76, .40)):
        o.append(P.text(t, (x, y - .07, z + zz), s, (.05, .04, .04), 0))
    return o


def sea_map(x, y, z, p, rng):
    """Chart on the wall, 5 x 4: islands, course lines, one island crossed out in red."""
    g = Geo()
    g.rbox((5.5, .12, 4.5), (0, .02, 0), mat((.30, .17, .07), "wood"), .05)
    g.box((5.0, .06, 4.0), (0, -.06, 0), mat((.40, .62, .70), "cloth"))
    r = random.Random(4)
    for cx, cz, q in ((-1.7, 1.1, .5), (1.6, 1.2, .62), (-1.9, -1.2, .42), (1.9, -1.1, .4), (0, -.1, .72)):
        g.poly([(q * (1 + .25 * math.sin(3 * a + cx)) * math.cos(a), q * .8 * (1 + .2 * math.sin(2 * a)) * math.sin(a)) for a in [k * math.pi / 9 for k in range(18)]], .05, mat((.82, .74, .48), "cloth"), at=(cx, -.15, cz))
    for k in range(5):
        g.box((5.0, .02, .025), (0, -.1, -1.6 + k * .8), mat((.25, .42, .5)))
        g.box((.025, .02, 4.0), (-2 + k * 1.0, -.1, 0), mat((.25, .42, .5)))
    for s in (-1, 1):
        g.box((2.1, .05, .17), (0, -.20 - .01 * s, -.1), mat((.85, .03, .03)), r=(0, s * .75, 0))
    g.torus(1.15, .05, (0, -.18, -.1), mat((.85, .03, .03)), r=(1.57, 0, 0), seg=36)
    return [put(g, "seamap", (x, y, z))]


def timber_wall(x, y, z, p, rng):
    """Harbor house wall with one round window: "w", "h", "sign" = name plate under it, "lit"."""
    g, w, h = Geo(), p.get("w", 16.0), p.get("h", 13.0)
    c = p.get("color", (.16, .24, .26))
    for k in range(int(h / .8)):
        g.rbox((w, .5, .78), (0, .25 + .02 * (k % 3), .4 + k * .8), mat(tuple(v * (.85 + .08 * (k % 4)) for v in c), "wood"), .05)
    tr = mat((.42, .32, .20), "wood")
    for s in (-1, 1):
        g.rbox((.6, .7, h), (s * w / 2, .1, h / 2), tr, .08)
    lit = p.get("lit", True)
    g.cyl(1.7, .2, (0, -.05, 5.0), mat((1.0, .62, .25), glow=1.6) if lit else mat((.05, .07, .10), "leather"), r=(1.57, 0, 0), seg=34)
    g.torus(1.78, .24, (0, -.16, 5.0), mat((.50, .33, .12), "metal"), r=(1.57, 0, 0), seg=38)
    for a in (0, 1.57):
        g.box((.12, .12, 3.4), (0, -.2, 5.0), tr, r=(0, a, 0))
    for k in range(10):
        g.ball(.1, (1.78 * math.cos(k * .628), -.38, 5.0 + 1.78 * math.sin(k * .628)), mat(BRASS, "metal"), seg=8)
    o = []
    if p.get("sign"):
        g.rbox((2.9, .16, .95), (0, -.12, 2.35), mat((.42, .26, .12), "wood"), .06)
        o.append(P.text(str(p["sign"]), (x, y - .22, z + 2.35), .72, (.95, .9, .75), 0))
    for k in range(9):
        xx = -w / 2 + .8 + k * (w - 1.6) / 8
        g.tube([(xx, -.1, 0), (xx + .15, -.2, .8), (xx - .1, -.15, 1.5 + .3 * (k % 3))], [.1, .08, .02], mat((.06, .22, .10), "leather"), seg=5)
    return [put(g, "twall", (x, y, z))] + o


def paint_patch(x, y, z, p, rng):
    """A fresh stroke of black paint that covers a round window bit by bit: "k" 0-2 = left, right, middle."""
    k, r = int(p.get("k", 0)), 1.72
    a, b = ((-r, -.45), (.35, r), (-.62, .5))[k]
    n = 14
    top = [(a + (b - a) * i / n, math.sqrt(max(0, r * r - (a + (b - a) * i / n) ** 2))) for i in range(n + 1)]
    g = Geo()
    g.poly([(u, -v) for u, v in top] + [(u, v) for u, v in reversed(top)], .06, mat((.012, .012, .015), "leather"), at=(0, -.32 - .015 * k, 0))
    for q in range(3):
        u = a + (b - a) * (q + .6) / 3.4
        g.tube([(u, -.36, -math.sqrt(max(.1, r * r - u * u)) + .3), (u, -.40, -r - .5 - .35 * ((q + k) % 3))], [.07, .05], mat((.012, .012, .015), "leather"), seg=6)
    return [put(g, "paint", (x, y, z))]


PIECES = {
    "maw_house": maw_house, "maw_door": maw_door, "maw_teeth": maw_teeth, "pupil": pupil, "eyelid": eyelid, "kitchen_door": kitchen_door, "throat": throat,
    "lure_lamp": lure_lamp, "mail_bag": mail_bag, "cap_item": cap_item, "rope_ladder": rope_ladder, "bell_frame": bell_frame,
    "water": water, "pier": pier, "boat": boat, "reeds": reeds, "thread": thread,
    "tall_house": tall_house, "cliff": cliff, "cloud_sea": cloud_sea, "bell_tower": bell_tower, "fountain": fountain, "stone_wall": stone_wall, "window_wall": window_wall, "roof_walk": roof_walk, "chimney": chimney, "dog": dog,
    "broken_end": broken_end, "beam": beam, "diving_bell": diving_bell, "bell_door": bell_door, "bell_cabin": bell_cabin,
    "lantern": lantern, "street_lantern": street_lantern, "street_clock": street_clock, "siren": siren, "drops": drops, "tin_bucket": tin_bucket,
    "barrel": barrel, "fish_net": fish_net, "chest": chest, "photo_frame": photo_frame, "gull": gull, "anchor": anchor, "starfish": starfish,
    "big_fish": big_fish, "whale": whale, "bubble": bubble, "searchlight": searchlight, "lifebelt": lifebelt, "crane": crane,
    "ship_deck": ship_deck, "ship_far": ship_far, "newspaper": newspaper, "sea_map": sea_map, "timber_wall": timber_wall, "paint_patch": paint_patch,
    "attic": attic, "wall_stairs": wall_stairs,
}


# ---------------------------------------------------------------- things in the hand (figure field "holds")
def _h_letter(g):
    g.rbox((1.1, .05, .75), (0, -.1, .1), mat((.88, .86, .78)), .01)
    g.poly([(-.53, .37), (.53, .37), (0, .02)][::-1], .03, mat((.76, .73, .64)), at=(0, -.15, .1))
    g.ball(.09, (0, -.17, .13), mat((.7, .03, .04)), scale=(1, .4, 1), seg=10)


def _h_rod(g):
    g.tube([(0, .3, -.7), (0, -.6, .9), (0, -2.6, 3.6), (0, -4.0, 4.6)], [.09, .06, .035, .015], mat((.35, .2, .09), "wood"), seg=7)
    g.cyl(.18, .16, (.14, -.35, .5), mat(STEEL, "metal"), r=(0, 1.57, 0), seg=12)
    g.tube([(0, -4.0, 4.6), (0, -4.6, 1.0), (0, -4.8, -2.0)], .012, mat((.85, .85, .85)), seg=4)


def _h_chalk(g):
    g.cyl(.13, 1.1, (0, -.1, .25), mat((.95, .95, .92), glow=.2), seg=12)


def _h_scissors(g):
    m = mat((.75, .77, .8), "metal")
    for s in (-1, 1):
        g.poly([(-.09, 0), (.09, 0), (.13, .9), (0, 1.75)][::1], .06, m, at=(0, -.1 - .05 * s, .25), r=(0, s * .24, 0))
        g.torus(.27, .07, (s * .28, -.1, -.28), mat((.12, .12, .14)), r=(1.57, 0, 0), seg=18)
        g.tube([(s * .16, -.1, -.05), (-s * .02, -.1, .3)], .07, m, seg=6)
    g.cyl(.09, .2, (0, -.1, .3), m, r=(1.57, 0, 0), seg=10)


def _h_cut_thread(g):
    m = _thread_mat()
    g.tube([(.10 * math.sin(k * .55), -.12, -.1 + k * .11) for k in range(8)], .035, m, seg=6)
    g.tube([(.16 * math.sin(k * .5), -.12 - .008 * k, -.1 - k * .13) for k in range(17)], .035, m, seg=6)


def _h_tower_key(g):
    m = mat((.16, .15, .15), "metal")
    g.cyl(.08, 1.4, (0, -.1, .7), m, seg=10)
    g.torus(.3, .08, (0, -.1, -.2), m, r=(1.57, 0, 0), seg=20)
    for k in range(2):
        g.box((.4, .1, .16), (.22, -.1, 1.1 + k * .24), m)


def _h_broom(g):
    g.cyl(.07, 5.2, (0, -.1, -.2), mat(WOOD, "wood"), seg=8)
    g.zloft([(-3.9, .75, .28), (-3.2, .5, .22), (-2.7, .14, .12)], mat((.72, .55, .22), "knit"), at=(0, -.1, 0), e=3, seg=16)
    g.torus(.42, .05, (0, -.1, -3.1), mat((.6, .05, .05)), sc=(1, .5), seg=14)


P.HELD.update({"letter": _h_letter, "rod": _h_rod, "chalk": _h_chalk, "scissors": _h_scissors, "cut_thread": _h_cut_thread,
               "tower_key": _h_tower_key, "broom": _h_broom, "photo": _h_photo, "mug": _h_mug, "lantern": _h_lantern,
               "roller": _h_roller, "pencil": _h_pencil, "tin_bucket": _h_tin_bucket})
