"""Render one episode to JPEG frames with Blender (bpy module, Cycles on CPU).

Usage: python render.py episodes/ep01.json build/ep01/timing.json build/ep01/frames [--preview] [--stills=40,120]\nFrames are written as <frames>/0001.jpg ...
"""
import json
import math
import os
import sys

import bpy  # noqa: I001  (must come before addon_utils)
import addon_utils

sys.path.insert(0, os.path.dirname(__file__))
import characters  # noqa: E402
import sets  # noqa: E402

FACING = {"front": 0, "left": -40, "right": 40, "full_left": -90, "full_right": 90, "away": 180}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)


def key(obj, path, value, frame, index=-1):
    setattr_path(obj, path, value)
    obj.keyframe_insert(data_path=path, frame=frame, index=index)


def setattr_path(obj, path, value):
    if isinstance(value, (tuple, list)):
        getattr(obj, path)[:] = value
    else:
        setattr(obj, path, value)


def pose(parts, f, t, action, rng_phase):
    """Set the body pose for frame f, t = seconds since shot start."""
    w = t * 2 * math.pi
    bob = 0.03 * math.sin(w * 0.8 + rng_phase)
    armL = armR = (0, 0, 0)
    legL = legR = (0, 0, 0)
    head = (0, 0, 0.05 * math.sin(w * 0.3 + rng_phase))
    mouth = 1.0
    if action in ("idle", "talk"):
        armL = (0, 0.05 + 0.03 * math.sin(w * 0.8), 0)
        armR = (0, -0.05 - 0.03 * math.sin(w * 0.8), 0)
    if action == "talk":
        mouth = 1.0 + 2.2 * abs(math.sin(w * 2.3 + rng_phase)) * (0.6 + 0.4 * math.sin(w * 0.7))
        armR = (-0.5 - 0.25 * math.sin(w * 0.9), -0.15, 0)
        head = (0.05 * math.sin(w * 1.1), 0, 0.1 * math.sin(w * 0.5))
    elif action == "walk":
        s = 0.55 * math.sin(w * 1.6)
        legL, legR, armL, armR = (s, 0, 0), (-s, 0, 0), (-s, 0, 0), (s, 0, 0)
        bob = 0.08 * abs(math.sin(w * 1.6))
    elif action == "run":
        s = 0.9 * math.sin(w * 2.6)
        legL, legR, armL, armR = (s, 0, 0), (-s, 0, 0), (-s, 0, 0), (s, 0, 0)
        bob = 0.2 * abs(math.sin(w * 2.6))
    elif action == "shock":
        k = min(1.0, t / 0.25)
        armL = (0, 2.2 * k, 0)  # +Y rotation swings the left arm outwards/up
        armR = (0, -2.2 * k, 0)
        bob = 0.35 * math.sin(min(t / 0.4, 1) * math.pi)
        head = (-0.25 * k, 0, 0)
        mouth = 3.0
    elif action == "wave":
        armR = (0, -2.6, 0.4 * math.sin(w * 2.0))
        mouth = 1.8
    elif action == "point":
        armR = (-1.57, 0, 0)
    elif action == "sad":
        head = (0.35, 0, 0)
        armL, armR = (0, 0.02, 0), (0, -0.02, 0)
        bob = -0.05
        mouth = 0.6
    elif action == "laugh":
        bob = 0.08 * abs(math.sin(w * 3))
        head = (-0.3 + 0.08 * math.sin(w * 3), 0, 0)
        mouth = 3.0
    elif action == "think":
        armR = (-2.2, 0, -0.4)
        head = (0, 0.15, 0.2)
    key(parts["body"], "location", (0, 0, bob), f)
    key(parts["armL"], "rotation_euler", armL, f)
    key(parts["armR"], "rotation_euler", armR, f)
    key(parts["legL"], "rotation_euler", legL, f)
    key(parts["legR"], "rotation_euler", legR, f)
    key(parts["head"], "rotation_euler", head, f)
    key(parts["mouth"], "scale", (1, 1, mouth), f)


def set_interp(obj, mode):
    ad = obj.animation_data
    if ad and ad.action:
        for fc in getattr(ad.action, "fcurves", []):
            for kp in fc.keyframe_points:
                kp.interpolation = mode


def all_fcurves(action):
    """Blender 4.4+ layered actions keep fcurves in channelbags."""
    if hasattr(action, "fcurves") and len(action.fcurves):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out.extend(bag.fcurves)
    return out


def set_interp_all(obj, mode):
    ad = obj.animation_data
    if ad and ad.action:
        for fc in all_fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = mode


def setup_render(out, fps, preview):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = int(os.environ.get("BH_SAMPLES", 8 if preview else 16))
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 1
    s.cycles.transparent_max_bounces = 2
    s.render.use_persistent_data = True
    s.render.resolution_x = 720
    s.render.resolution_y = 1280
    s.render.resolution_percentage = int(os.environ.get("BH_RES", 50 if preview else 100))
    s.render.fps = fps
    # The pip "bpy" build has no FFmpeg output: render JPEG frames, assemble.py encodes them.
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 92
    s.render.filepath = os.path.join(out, "")
    s.view_settings.view_transform = "Standard"
    s.view_settings.exposure = -0.35
    s.view_settings.look = "None"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    preview = "--preview" in sys.argv
    stills = None
    for a in sys.argv:
        if a.startswith("--stills="):
            stills = [int(x) for x in a.split("=", 1)[1].split(",")]
    ep_path, timing_path, out = args
    ep = json.load(open(ep_path))
    timing = json.load(open(timing_path))
    fps = timing["fps"]

    reset()
    sets.build(ep.get("set", "town"), ep.get("time", "day"))
    cast = sorted({n for line in ep["lines"] for n in line.get("actors", {})})
    parts = {n: characters.build(n) for n in cast}
    for n in cast:
        if n in ep.get("no_shadow", []):
            for m in parts[n]["meshes"]:
                m.visible_shadow = False

    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    target = bpy.data.objects.new("cam_target", None)
    bpy.context.collection.objects.link(target)
    tc = cam.constraints.new("TRACK_TO")
    tc.target = target
    tc.track_axis = "TRACK_NEGATIVE_Z"
    tc.up_axis = "UP_Y"

    total = 0
    for i, (line, shot) in enumerate(zip(ep["lines"], timing["shots"])):
        f0 = int(round(shot["start"] * fps)) + 1
        f1 = int(round(shot["end"] * fps)) + 1
        total = f1 - 1
        actors = line.get("actors", {})
        for n in cast:
            p = parts[n]
            a = actors.get(n)
            if a is None:
                key(p["root"], "location", (0, 0, -200), f0)
                pose(p, f0, 0, "idle", 0)
                continue
            x0 = a.get("x", 0.0)
            x1 = a.get("to", x0)
            y = a.get("y", 0.0)
            face = math.radians(FACING.get(a.get("face", "front"), 0) if isinstance(a.get("face", "front"), str)
                                else a["face"])
            if a.get("action") in ("walk", "run") and x1 != x0:
                face = math.radians(90 if x1 > x0 else -90)
            phase = (hash(n) % 100) / 10
            for f in range(f0, f1):
                t = (f - f0) / fps
                k = min(1.0, (f - f0) / max(1, (f1 - f0) * 0.85))
                key(p["root"], "location", (x0 + (x1 - x0) * k, y, 0), f)
                key(p["root"], "rotation_euler", (0, 0, face), f)
                pose(p, f, t, a.get("action", "idle"), phase)

        xs = [a.get("x", 0) for a in actors.values()] or [0]
        cx = sum(xs) / len(xs)
        camspec = line.get("camera", "wide")
        if camspec.startswith("close:"):
            who = camspec.split(":", 1)[1]
            cx = actors.get(who, {}).get("to", actors.get(who, {}).get("x", cx))
            start, end, aim, lens = (cx, -8.5, 4.9), (cx, -7.6, 4.9), (cx, 0, 4.45), 50
        elif camspec.startswith("two"):
            start, end, aim, lens = (cx, -12.5, 4.6), (cx, -11.8, 4.6), (cx, 0, 3.4), 35
        elif camspec == "high":
            start, end, aim, lens = (cx, -14, 13), (cx, -13, 12.5), (cx, 0, 2.5), 30
        elif camspec == "tower":
            start, end, aim, lens = (0, -14, 6), (0, -13, 7), (0, 16, 11), 28
        else:  # wide
            start, end, aim, lens = (cx, -19, 5.2), (cx, -17.5, 5.0), (cx, 0, 3.6), 30
        for f, loc in ((f0, start), (f1 - 1, end)):
            key(cam, "location", loc, f)
            key(target, "location", aim, f)
            cam_data.lens = lens
            cam_data.keyframe_insert("lens", frame=f)

    for n in cast:
        set_interp_all(parts[n]["root"], "CONSTANT")
    for o in (cam, target):
        set_interp_all(o, "LINEAR")
    set_interp_all(cam_data, "CONSTANT")

    s = bpy.context.scene
    s.frame_start, s.frame_end = 1, total
    setup_render(out, fps, preview)
    if stills:
        os.makedirs(out, exist_ok=True)
        for f in stills:
            s.frame_set(f)
            s.render.filepath = os.path.join(out, f"still_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        return
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
