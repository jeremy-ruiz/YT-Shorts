"""Nightloop episode 1, "Floor -1": every shot is a scene plus upd(t), which sets camera, lights and doors at t seconds.

Usage: render.py timing.json out_dir first-last [percent] [samples]   (frames count from 1, 24 per second)
       render.py timing.json out_dir still:<shot>@<seconds>,... [percent] [samples]
timing.json: {"fps":24, "shots":[{"id":"s1","start":0.0,"end":2.4,"cues":{...}}]}
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit

lerp = lambda a, b, k: a + (b - a) * k  # noqa: E731
lerp3 = lambda a, b, k: tuple(lerp(x, y, k) for x, y in zip(a, b))  # noqa: E731


def ease(t, a, b):
    k = max(0.0, min(1.0, (t - a) / max(1e-6, b - a)))
    return k * k * (3 - 2 * k)


def flick(t, calm=0.05):
    """Old fluorescent tube: mostly steady, with short dips."""
    n = math.sin(t * 13.1) * math.sin(t * 7.7 + 1) * math.sin(t * 3.1 + 2)
    return 1 - calm * abs(math.sin(t * 41)) - (0.55 if n > 0.42 else 0)


class Cam:
    def __init__(s):
        c = bpy.data.cameras.new("c")
        s.o = bpy.data.objects.new("c", c)
        kit.col.objects.link(s.o)
        kit.sc.camera = s.o
        c.sensor_fit, c.clip_start, c.clip_end = "VERTICAL", 0.02, 900
        s.c = c

    def at(s, t, pos, tgt, fov, shake=1.0, focus=None, fstop=2.8):
        sway = [shake * f * (math.sin(t * a + p) + 0.6 * math.sin(t * b + q)) for f, a, b, p, q in
                ((.007, 1.9, 3.3, 0, 1), (.005, 1.3, 2.9, 2, 4), (.008, 2.3, 4.1, 1, 3))]
        s.o.location = [a + b for a, b in zip(pos, sway)]
        q = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y")
        roll = Euler((shake * .004 * math.sin(t * 2.1), shake * .004 * math.sin(t * 1.6 + 1),
                      shake * .006 * math.sin(t * 1.1 + 2))).to_quaternion()
        s.o.rotation_euler = (q @ roll).to_euler()
        s.c.angle_y = math.radians(fov)
        s.c.dof.use_dof = focus is not None
        if focus:
            s.c.dof.focus_distance, s.c.dof.aperture_fstop = focus, fstop


def doors(L, gap):
    L["doorL"].location.x, L["doorR"].location.x = -gap / 2, gap / 2


def light(L, k):
    L["lamp"].default_value, L["light"].energy = 9 * k, 20 * k


def floor_no(L, one):
    L["d0"].hide_render, L["d1"].hide_render = one, not one


def passengers(L, two):
    L["p1"].hide_render, L["p2"].hide_render = two, not two


def btn_down(L, k):
    p = next(n for n in L["btn"] if n.type == "BSDF_PRINCIPLED")
    p.inputs["Emission Strength"].default_value = 1.8 * k


def settle():
    """Let the quilt fall on the bed, then freeze it."""
    for f in range(1, 46):
        kit.sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in list(kit.col.objects):
        if any(m.type == "CLOTH" for m in o.modifiers):
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.clear()
            o.data = me
    for o in kit.col.objects:
        for m in [m for m in o.modifiers if m.type == "COLLISION"]:
            o.modifiers.remove(m)


def sea_life(B, t):
    B["water"].w.default_value = t * .22
    for k, (g, x, y) in enumerate(B["boats"]):
        a = k * 1.7
        g.location = (.05 * math.sin(t * .5 + a), -.06 * t * (.6 + .4 * math.sin(a)), .012 * math.sin(t * 1.7 + a))
        g.rotation_euler = (.0, 0, 0)
    for k, p in enumerate(B["pages"]):
        if not hasattr(sea_life, "base") or p.name not in sea_life.base:
            sea_life.base = getattr(sea_life, "base", {})
            sea_life.base[p.name] = (p.location.copy(), p.rotation_euler.copy())
        l, r = sea_life.base[p.name]
        p.location = l + Vector((.12 * math.sin(t * .6 + k), .05 * math.sin(t * .4 + k), -.05 * t))
        p.rotation_euler = (r.x + .35 * t * (.5 + .1 * k), r.y + .2 * t, r.z + .15 * t)


def lamp(B, k):
    B["shade"].default_value = 5 * k
    for l, e in zip(B["lampL"], (26, 16)):
        l.energy = e * k


def room(feet=False):
    sea_life.base = {}
    L, B = kit.lift(feet), kit.bedroom()
    settle()
    return L, B


# ---- shots -------------------------------------------------------------------------------------------------------
def s1(D, cue):  # the family photo: the girl in the yellow raincoat fades out of it
    L = kit.lift()
    kit.hallway()
    _, gone = kit.photo((0, 3.57, 1.604), .46, .74)
    c = Cam()
    f0 = cue.get("fade", D * .35)
    doors(L, 1.13), floor_no(L, False), passengers(L, False)

    def upd(t):
        light(L, 1)
        gone.default_value = ease(t, f0, f0 + 1.0)
        k = ease(t, -.6, D + .6)
        c.at(t, lerp3((.04, 1.25, 1.56), (.02, 1.75, 1.57), k), lerp3((.02, 3.6, 1.55), (.03, 3.6, 1.56), k), lerp(36, 31, k), .7)
    return upd


def s2(D, cue):  # her boots are still there; the doors close
    L = kit.lift()
    kit.hallway()
    pic, gone = kit.photo((0, 3.57, 1.604), .46, .74)
    gone.default_value = 1
    c = Cam()
    floor_no(L, False), passengers(L, False)
    off = cue.get("off", 2.6)
    shut = cue.get("shut", D - 2.4)

    def upd(t):
        dip = off - .12 < t < off + .1  # the picture is gone after the light dips
        light(L, .12 if dip else flick(t, .02))
        for o in pic:
            o.hide_render = t > off
        doors(L, 1.13 * (1 - ease(t, shut, shut + 1.9)))
        look = lerp3(lerp3((.0, 3.3, 1.25), (.0, 3.3, .62), ease(t, off + .4, off + 1.8)), (.06, 0, 1.38), ease(t, shut - 1.0, shut + .8))
        c.at(t, lerp3((.05, -.5, 1.5), (.08, -1.45, 1.5), ease(t, 0, shut + .8)), look, lerp(46, 77, ease(t, shut - 1.2, shut + .9)))
        a, b = cue.get("boots", (9e9, 9e9))
        if a <= t < b:  # close on the boots she left behind, drifting in
            k = (t - a) / (b - a)
            c.at(t, lerp3((.42, 2.10, .50), (.26, 2.42, .34), k), lerp3((.02, 3.3, .30), (0, 3.3, .20), k), 40, .7)
            c.c.dof.use_dof = True
            c.c.dof.focus_distance, c.c.dof.aperture_fstop = lerp(1.25, .92, k), 1.6
    return upd


def s3(D, cue):  # the button lights up by itself
    L = kit.lift()
    kit.sc.world = bpy.data.worlds.new("w")
    c = Cam()
    doors(L, 0), floor_no(L, False), passengers(L, False)
    on = cue.get("on", D * .6)

    def upd(t):
        light(L, .55 * flick(t, .05))
        blink = 1 if t > on + .28 or on < t < on + .1 else 0
        btn_down(L, blink)
        k = ease(t, -.3, D + .3)
        c.at(t, lerp3((.52, -.62, 1.44), (.585, -.50, 1.45), k), (.70, -.05, lerp(1.45, 1.475, k)), 46, .5, lerp(.6, .47, k), 5.6)
    return upd


def s4(D, cue):  # 0 becomes -1, the lift drops
    L = kit.lift()
    kit.sc.world = bpy.data.worlds.new("w")
    c = Cam()
    doors(L, 0), passengers(L, False), btn_down(L, 1)
    jump = cue.get("jump", D * .55)

    def upd(t):
        floor_no(L, t > jump)
        q = max(0, 1 - abs(t - jump - .1) / .5)
        light(L, flick(t, .05) * (1 - .8 * q))
        z = .05 * q * math.sin(t * 60)
        k = ease(t, 0, D)
        c.at(t, (.05, -1.2 + .12 * k, 1.52 + z), (0, 0, lerp(1.98, 2.08, k) + z), lerp(46, 40, k), .8 + 3 * q)
    return upd


def s5(D, cue):  # floor minus one: the doors open
    L, B = room()
    c = Cam()
    floor_no(L, True), passengers(L, False), btn_down(L, 0)
    op = cue.get("open", .7)

    def upd(t):
        sea_life(B, t), lamp(B, 1), light(L, .45 * flick(t, .04))
        doors(L, 1.14 * ease(t, op, op + 1.5))
        k = ease(t, op + .4, D + .8)
        c.at(t, lerp3((.02, -1.55, 1.45), (.04, -.95, 1.47), k), lerp3((.03, 0, 1.36), (.03, 1, 1.42), k), lerp(84, 78, k))
    return upd


def s6(D, cue):  # room, bed, and the pan to the ocean
    L, B = room()
    c = Cam()
    floor_no(L, True), passengers(L, False)
    pan = cue.get("pan", D * .55)

    def upd(t):
        sea_life(B, t + 3), lamp(B, 1), light(L, .4)
        doors(L, 1.14)
        k, p = ease(t, 0, pan + .6), ease(t, pan, pan + 2.0)
        a = lerp(0, math.radians(15), p)
        pos = lerp3(lerp3((.0, -.3, 1.45), (.10, .55, 1.5), k), (1.55, 1.9, 1.55), p)
        c.at(t, pos, (pos[0] + 5 * math.sin(a), pos[1] + 5 * math.cos(a), lerp(1.35, 2.25, p)), lerp(58, 72, p))
    return upd


def s7(D, cue):  # DON'T FOLLOW ME
    L, B = room()
    c = Cam()
    floor_no(L, True), doors(L, 1.14)

    def upd(t):
        sea_life(B, t + 7), lamp(B, 1), light(L, .3)
        k = ease(t, -.4, D + .5)
        c.at(t, lerp3((.16, .45, 1.45), (.17, 1.05, 1.75), k), lerp3((.15, 5, 1.72), (.17, 5, 2.15), k), lerp(68, 64, k), .8)
    return upd


def s8(D, cue):  # the lamp goes out
    L, B = room()
    c = Cam()
    floor_no(L, True), doors(L, 1.14)
    off = cue.get("off", D - 1.1)

    def upd(t):
        lit = 0 if t > off + .22 or off < t < off + .09 else 1
        sea_life(B, t + 9), lamp(B, lit), light(L, .3)
        k = ease(t, 0, off + .4)
        c.at(t, lerp3((-.35, 2.1, 1.35), (-.62, 3.0, 1.2), k), lerp3((-.55, 5, 1.2), (-.72, 4.8, .98), k), 46, .8)
    return upd


def s9(D, cue):  # wet footprints on the lift floor
    L, B = room(True)
    c = Cam()
    floor_no(L, True), passengers(L, False), doors(L, 1.14), lamp(B, 0)

    def upd(t):
        sea_life(B, t + 12), light(L, .85 * flick(t, .05))
        k = ease(t, .15, 1.5)
        c.at(t, lerp3((-.05, -1.5, 1.5), (-.12, -1.6, 1.72), k), lerp3((0, 2, 1.3), (0, .02, .35), k), 76, 1.3)
    return upd


def s10(D, cue):  # following them from the door to our own feet
    L, B = room(True)
    c = Cam()
    floor_no(L, True), passengers(L, False), doors(L, 1.14), lamp(B, 0)
    turn = cue.get("turn", D * .45)

    def upd(t):
        sea_life(B, t + 14), light(L, .85 * flick(t, .05))
        k = ease(t, turn - .3, D - .1)
        y = lerp(-.12, -1.0, k)
        c.at(t, (0, y - .34, lerp(.95, 1.05, k)), (0, y, 0), 60, .9)
    return upd


def s11(D, cue):  # the counter jumps to two; a small shadow slides over the panel
    L, B = room()
    c = Cam()
    floor_no(L, True), lamp(B, 0), btn_down(L, 0)
    two = cue.get("two", D * .5)
    sh = kit.lathe((0, 0, 0), [(0, -.5), (.13, -.45), (.10, -.05), (.05, .0), (.085, .08), (.075, .17), (0, .22)], kit.DARK, 24)
    sh.visible_camera = sh.visible_glossy = False

    def upd(t):
        sea_life(B, t + 18), doors(L, 1.14 * (1 - ease(t, -.6, 1.1)))
        q = max(0, 1 - abs(t - two) / .35)
        light(L, flick(t, .05) * (1 - .75 * q))
        passengers(L, t > two)
        k = ease(t, two - .1, D + .6)
        sh.location = (lerp(-.55, .52, k), -.52, 1.60)
        z = ease(t, 0, D)
        c.at(t, lerp3((.50, -.66, 1.56), (.60, -.46, 1.575), z), (.70, -.05, 1.575), 40, .8, lerp(.63, .43, z), 5.6)
    return upd


def s12(D, cue):  # the vote
    V = kit.votepanel()
    c = Cam()
    a, b = cue.get("a", .4), cue.get("b", D * .35)

    def upd(t):
        for g, on in (("btnA", a), ("btnB", b)):
            nodes, l = V[g]
            k = 0 if t < on or on + .1 < t < on + .2 else 1
            k *= .86 + .14 * math.sin((t - on) * 5.2 + (0 if g == "btnA" else math.pi))
            next(n for n in nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = .06 + 1.5 * k
            l.energy = .55 * k
        z = ease(t, 0, D)
        c.at(t, lerp3((.12, -1.68, -.19), (.03, -1.50, -.17), z), (0, 0, -.18), 53, .7)
    return upd


SHOTS = {f.__name__: f for f in (s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12)}


def setup(pct, spp):
    s, r = kit.sc, kit.sc.render
    r.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = spp, True
    s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = True, .03
    s.cycles.max_bounces, s.cycles.sample_clamp_indirect = 6, 4
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.cycles.seed = 3
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = 720, 1280, pct
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 95
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    s.view_settings.exposure = .35


def main():
    timing, out, what = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
    pct = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    spp = int(sys.argv[5]) if len(sys.argv) > 5 else 24
    os.makedirs(out, exist_ok=True)
    by, fps, jobs = {s["id"]: s for s in timing["shots"]}, timing["fps"], []
    if what.startswith("still:"):
        for x in what[6:].split(","):
            sid, t = x.split("@")
            jobs.append((sid, float(t), f"{sid}_{t}.jpg"))
    else:
        a, b = map(int, what.split("-"))
        for f in range(a, b + 1):
            t = (f - 1) / fps
            s = next((s for s in timing["shots"] if s["start"] - 1e-6 <= t < s["end"] - 1e-6), timing["shots"][-1])
            jobs.append((s["id"], t - s["start"], f"{f:05d}.jpg"))
    cur = None
    for sid, t, name in jobs:
        if sid != cur:
            kit.reset()
            s = by[sid]
            upd, cur = SHOTS[sid](s["end"] - s["start"], s.get("cues", {})), sid
            setup(pct, spp)
        upd(t)
        kit.sc.render.filepath = os.path.join(out, name)
        bpy.ops.render.render(write_still=True)
        print("done", name, flush=True)


main()
