"""Render one episode to JPEG frames with Blender (bpy module, Cycles on CPU).

Usage: python render.py episodes/ep01.json build/ep01/timing.json build/ep01/frames [--stills=40,120] [--range=1-300]
Frames are written as <frames>/0001.jpg ...  Env BH_SAMPLES / BH_RES set quality (samples, % of 720x1280).

Shot fields (see README): set, camera, actors{name: {x, y, to, face, action, shadow}}, props{name: {x, y, z, face}}.
The character whose line is playing moves their mouth automatically.
"""
import math
import random
import os
import sys

import bpy  # noqa: I001  (must come before addon_utils)
import addon_utils

sys.path.insert(0, os.path.dirname(__file__))
import characters  # noqa: E402
import episode  # noqa: E402
import faces  # noqa: E402
import figure  # noqa: E402
import sets  # noqa: E402

FACING = {"front": 0, "left": -40, "right": 40, "full_left": -90, "full_right": 90, "away": 180,
          "back_left": -140, "back_right": 140}
PHONE_ACTIONS = {"phone", "text", "phone_shock", "show_phone"}


def key(obj, path, value, frame):
    if isinstance(value, (tuple, list)):
        getattr(obj, path)[:] = value
    else:
        setattr(obj, path, value)
    obj.keyframe_insert(data_path=path, frame=frame)


REST = {"lift": 0.0, "lean": (0, 0, 0), "head": (0, 0, 0), "legL": (0, 0.02, 0), "legR": (0, -0.02, 0), "kneeL": (0, 0, 0),
        "kneeR": (0, 0, 0), "armL": (0, 0.07, 0), "armR": (0, -0.07, 0), "elbowL": (-0.14, 0, 0), "elbowR": (-0.14, 0, 0)}
SEAT = 1.2   # default height of a seat (set "seat" on the actor for other furniture)


def both(p, part, x=0.0, out=0.0, turn=0.0):
    """Mirror a joint on both sides: x = forward/bend, out = away from the body, turn = inwards."""
    p[part + "L"], p[part + "R"] = (x, out, turn), (x, -out, -turn)


def pose(t, action, phase=0.0, speaking=False, gait=None, seat=SEAT, height=1.0):
    """Body pose at t seconds into the shot; gait = walking cycles covered so far (None = walking on the spot)."""
    acts, real = set(action.split("+")), t
    if "freeze" in acts:   # a statue: the pose stops in the middle of the movement, no breathing
        t, speaking = 0.4, False
    w = t * 2 * math.pi
    p = dict(REST)
    breath = math.sin(w * 0.28 + phase)
    p["head"] = (0.02 * breath, 0.02 * math.sin(w * 0.13 + phase), 0.07 * math.sin(w * 0.17 + phase))
    p["lean"] = (0.008 * breath, 0.012 * math.sin(w * 0.11 + phase), 0)
    p["armL"], p["armR"] = (0.03 * breath, 0.08 + 0.015 * breath, 0), (0.03 * breath, -0.08 - 0.015 * breath, 0)
    sitting = bool(acts & {"sit", "type"})
    if sitting:
        p["lift"] = seat / height + 0.36 - 2.0
        both(p, "leg", -1.5, 0.04)
        dangle = max(0.0, seat - 0.75) * 0.1
        p["kneeL"], p["kneeR"] = (1.42 + dangle * math.sin(w * 0.35 + phase), 0, 0), (1.36 - dangle * math.sin(w * 0.35 + phase), 0, 0)
        both(p, "arm", -0.42, 0.05)
        both(p, "elbow", -0.75, 0, 0.3)
    if acts & {"walk", "run"} and not sitting:
        run = "run" in acts
        g = (gait if gait is not None else t * (2.1 if run else 1.25)) * 2 * math.pi + phase
        amp = 0.85 if run else 0.5
        s = amp * math.sin(g)
        p["legL"], p["legR"] = (s, 0.02, 0), (-s, -0.02, 0)
        bend = 1.25 if run else 0.75
        p["kneeL"], p["kneeR"] = (0.1 + bend * max(0, -math.cos(g)), 0, 0), (0.1 + bend * max(0, math.cos(g)), 0, 0)
        p["armL"], p["armR"] = (-s * 0.85, 0.09, 0), (s * 0.85, -0.09, 0)
        e = -1.35 if run else -0.35
        p["elbowL"], p["elbowR"] = (e - 0.25 * max(0, s), 0, 0), (e - 0.25 * max(0, -s), 0, 0)
        p["lift"] = 1.9 * (math.cos(s) - 1) * 0.55 + (0.16 * abs(math.cos(g)) if run else 0)
        p["lean"] = (0.2 if run else 0.045, 0, 0.05 * math.sin(g))
        p["head"] = (-0.1 if run else 0, 0, -0.05 * math.sin(g))
    talkfree = acts <= {"idle", "talk", "sit", "sad", "nervous", "smirk", "look_up", "look_down"}
    if "phone" in acts or "text" in acts or "phone_shock" in acts:
        tap = 0.05 * math.sin(w * 3.1) if "text" in acts else 0.0
        p["armR"], p["elbowR"] = (-0.5, -0.02, -0.12), (-1.62, 0.18, 1.45)
        p["head"] = (0.27, 0, -0.10 + 0.02 * breath)
        if "text" in acts:
            p["armL"], p["elbowL"] = (-0.55 + tap, 0.0, 0.3), (-1.55 + tap, -0.42, -1.1)
        if "phone_shock" in acts:
            k = min(1.0, t / 0.2)
            p["head"] = (0.27 - 0.15 * k, 0, -0.08)
            p["lean"] = (-0.07 * k, 0, 0)
            p["armL"], p["elbowL"] = (-0.75 * k, 0.15, 0.2), (-2.1 * k, -0.2, 0)
    if "show_phone" in acts:
        p["armR"], p["elbowR"] = (-1.15, -0.05, 0.05), (-1.5, 0, -1.5)
    if "type" in acts:
        for s, q in (("L", 1), ("R", -1)):
            p["arm" + s] = (-0.55, 0.05 * q, 0.1 * q)
            p["elbow" + s] = (-1.0 + 0.05 * math.sin(w * 3 + q), 0, -1.5 * q)
        p["head"] = (0.16, 0, 0)
    if "point" in acts:
        p["armR"], p["elbowR"] = (-1.42, -0.05, 0), (-0.12, 0, 0)
    if "angry" in acts:
        p["armR"], p["elbowR"] = (-1.05 + 0.1 * math.sin(w * 1.5), -0.1, 0), (-0.6 - 0.2 * math.sin(w * 1.5), 0, 0)
        p["armL"], p["elbowL"] = (0.1, 0.28, 0), (-0.5, 0, 0)
        p["lean"], p["head"] = (0.09, 0, 0), (0.03, 0, 0.05 * math.sin(w * 1.1))
    if "cross" in acts:
        p["armL"], p["elbowL"] = (-0.62, 0.10, 0.1), (-1.25, -1.25, 0)
        p["armR"], p["elbowR"] = (-0.82, -0.10, -0.1), (-1.25, 1.25, 0)
    if "shrug" in acts:
        k = math.sin(min(t / 0.9, 1) * math.pi) ** 0.6 if t < 0.9 else 0.0
        both(p, "arm", -0.25 * k, 0.08 + 0.3 * k)
        p["elbowL"], p["elbowR"] = (-0.14 - 1.25 * k, 0.5 * k, -1.4 * k), (-0.14 - 1.25 * k, -0.5 * k, 1.4 * k)
        p["head"] = (0, 0.16 * k, 0)
    if "whisper" in acts:
        p["lean"], p["head"] = (0.1, -0.05, 0), (0.05, -0.08, 0.05)
        p["armR"], p["elbowR"] = (-1.2, -0.12, -0.12), (-2.0, 0.42, 0.2)
    if "lean" in acts:
        p["lean"] = (0.14, 0, 0)
    if "nervous" in acts:
        p["head"] = (0.06, 0, 0.24 * math.sin(w * 0.55 + phase))
        p["armL"], p["elbowL"] = (-0.55, 0.05, 0.2), (-1.35 + 0.05 * math.sin(w * 1.8), -0.75, 0)
        p["armR"], p["elbowR"] = (-0.55, -0.05, -0.2), (-1.35 - 0.05 * math.sin(w * 1.8), 0.75, 0)
    if "shock" in acts:
        k = min(1.0, t / 0.22)
        k = k * k * (3 - 2 * k)
        both(p, "arm", -0.55 * k, 0.45 * k)
        p["elbowL"], p["elbowR"] = (-2.0 * k, 0, -0.6 * k), (-2.0 * k, 0, 0.6 * k)
        p["head"], p["lean"] = (-0.14 * k, 0, 0.02 * math.sin(w * 6)), (-0.10 * k, 0, 0)
        if not sitting:
            p["lift"] = 0.22 * math.sin(min(t / 0.35, 1) * math.pi)
    if "sad" in acts:
        p["head"], p["lean"] = (0.3, 0.05, 0), (0.09, 0, 0)
    if "laugh" in acts:
        h = abs(math.sin(w * 1.9))
        p["head"], p["lean"] = (-0.2 + 0.08 * h, 0, 0), (-0.05 + 0.04 * h, 0, 0)
        p["armL"], p["elbowL"] = (-0.45, 0.02, 0.2), (-1.5, -0.85, 0)
        p["armR"], p["elbowR"] = (-0.45, -0.02, -0.2), (-1.4, 0.85, 0)
        if not sitting:
            p["lift"] = 0.03 * h
    if "smirk" in acts:
        p["head"] = (-0.04, 0.09, 0.08)
    if "think" in acts:
        p["armL"], p["elbowL"] = (-0.5, 0.02, 0.2), (-1.5, -0.9, 0)
        p["armR"], p["elbowR"] = (-0.85, -0.02, -0.2), (-2.05, 0.28, 0.3)
        p["head"] = (0.04, 0.1, 0.14)
    if "wave" in acts:
        p["armR"], p["elbowR"] = (-0.2, -1.0, 0), (-0.2, 0, 1.5, -1.85 - 0.32 * math.sin(w * 1.5))
    if "dance" in acts:   # bounces from foot to foot, arms up in turns
        g = w * 1.05 + phase
        s, c = math.sin(g), math.cos(g)
        p["lift"] = 0.10 * abs(s) - 0.06
        p["lean"] = (0.03, 0.07 * s, 0.12 * s)
        p["head"] = (0.05 * abs(c), -0.08 * s, 0.05 * s)
        p["armL"], p["elbowL"] = (-0.75 - 0.45 * s, 0.75, 0), (-1.45 + 0.25 * c, -0.25, -0.5)
        p["armR"], p["elbowR"] = (-0.75 + 0.45 * s, -0.75, 0), (-1.45 - 0.25 * c, 0.25, 0.5)
        p["legL"], p["kneeL"] = (-0.38 * max(0, s), 0.06, 0), (0.75 * max(0, s), 0, 0)
        p["legR"], p["kneeR"] = (-0.38 * max(0, -s), -0.06, 0), (0.75 * max(0, -s), 0, 0)
    if "clap" in acts:
        c = max(0.0, math.sin(w * 1.9 + phase))
        p["armL"], p["elbowL"] = (-0.72, 0.12 * c, 0.1), (-1.25, -0.62 + 0.45 * c, -1.2)
        p["armR"], p["elbowR"] = (-0.72, -0.12 * c, -0.1), (-1.25, 0.62 - 0.45 * c, 1.2)
        p["head"] = (0.04 * c, 0, 0.05 * math.sin(w * 0.4 + phase))
    if "eat" in acts:   # right hand to the mouth and back
        k = 0.5 + 0.5 * math.sin(w * 0.8 + phase)
        p["armR"], p["elbowR"] = (-0.75 - 0.35 * k, -0.04, -0.12), (-1.55 - 0.55 * k, 0.42 * k + 0.1, 0.3)
        p["head"] = (0.10 * k, 0, 0)
    if "hold" in acts:   # carries something in front of the belly with both hands (prop)
        p["armL"], p["elbowL"] = (-0.45, 0.04, 0.12), (-1.15, -0.12, -0.2)
        p["armR"], p["elbowR"] = (-0.45, -0.04, -0.12), (-1.15, 0.12, 0.2)
    if "reach" in acts:   # hand forward at chest height: door handle, button, shelf
        p["armR"], p["elbowR"] = (-1.05, 0, 0), (-0.45, 0, 0)
        p["lean"] = (0.06, 0, 0)
    if "show_wrist" in acts:   # left forearm raised in front of the chest, back of the wrist towards the viewer
        p["armL"], p["elbowL"] = (-0.85, 0.12, 0.1), (-1.35, -1.05, 0)
    if "show_wrist_r" in acts:   # the same with the right arm
        p["armR"], p["elbowR"] = (-0.85, -0.12, -0.1), (-1.35, 1.05, 0)
    if "sleeve" in acts:   # the right hand holds the left sleeve at the wrist
        p["armL"], p["elbowL"] = (-0.56, 0.04, 0.1), (-1.15, -0.95, 0)
        p["armR"], p["elbowR"] = (-0.80 + 0.04 * breath, -0.02, -0.15), (-1.22, 1.42, 0)
        p["head"] = (0.16, 0.05, 0.10)
    if "hold_up" in acts:   # shows something high in the right hand
        p["armR"], p["elbowR"] = (-2.35, -0.25, 0), (-0.45, 0, 0)
        p["head"] = (-0.12, 0, -0.12)
    if "kneel" in acts and not sitting:
        p["lift"] = -1.02
        p["legL"], p["kneeL"] = (-1.35, 0.06, 0), (1.45, 0, 0)
        p["legR"], p["kneeR"] = (0.18, -0.05, 0), (1.45, 0, 0)
    if "crouch" in acts and not sitting:
        p["lift"] = -0.78
        both(p, "leg", -1.15, 0.10)
        both(p, "knee", 1.75)
        p["lean"] = (0.30, 0, 0)
        p["head"] = (p["head"][0] - 0.25, p["head"][1], p["head"][2])
    if "float" in acts:   # no ground under the feet: arms out, legs paddle slowly
        s, c = math.sin(w * 0.42 + phase), math.cos(w * 0.42 + phase)
        p["armL"], p["elbowL"] = (-0.25 + 0.25 * s, 1.15 + 0.15 * c, 0), (-0.35 - 0.2 * c, 0, 0)
        if not acts & {"hold_up", "reach", "show_wrist_r"}:
            p["armR"], p["elbowR"] = (-0.25 - 0.25 * s, -1.15 - 0.15 * c, 0), (-0.35 + 0.2 * c, 0, 0)
        p["legL"], p["kneeL"] = (-0.30 + 0.35 * s, 0.10, 0), (0.55 + 0.3 * c, 0, 0)
        p["legR"], p["kneeR"] = (-0.30 - 0.35 * s, -0.10, 0), (0.55 - 0.3 * c, 0, 0)
        p["lean"] = (0.10 + 0.06 * c, 0.07 * s, 0.05 * s)
        p["lift"] = 0.10 * c
    if "look_down" in acts:
        p["head"] = (0.36, 0, 0)
    if "look_up" in acts:
        p["head"] = (-0.3, 0, 0)
    if speaking and talkfree:   # talks with the hands
        g1, g2 = math.sin(w * 0.55 + phase), math.sin(w * 0.83 + phase * 2)
        p["armR"], p["elbowR"] = (-0.32 - 0.12 * g1, -0.12, -0.05), (-1.15 - 0.3 * g2, -0.12, 0.8)
        if g1 > 0:
            p["armL"], p["elbowL"] = (-0.3 * g1, 0.12, 0), (-0.14 - 1.0 * g1, 0.1, -0.7 * g1)
        h = p["head"]
        p["head"] = (h[0] + 0.05 * math.sin(w * 0.9), h[1] + 0.04 * g2, h[2] + 0.06 * g1)
    if "push" in acts:   # leans into a bar at chest height with both hands (capstan wheel, heavy door)
        p["armL"], p["elbowL"] = (-1.25, 0.04, 0.06), (-0.30, 0, 0)
        p["armR"], p["elbowR"] = (-1.25, -0.04, -0.06), (-0.30, 0, 0)
        p["lean"], p["head"] = (0.24, 0, 0), (-0.16, 0, 0.04 * math.sin(w * 0.6 + phase))
    if "pull" in acts:   # tug of war: leans back, both fists on the rope in front of the belly, heels dug in
        k = 0.5 + 0.5 * math.sin(w * 0.55 + phase * 0.15)
        p["armL"], p["elbowL"] = (-1.02 + 0.12 * k, 0.02, 0.20), (-0.42 - 0.25 * k, -0.25, 0)
        p["armR"], p["elbowR"] = (-0.80 + 0.12 * k, -0.02, -0.20), (-0.62 - 0.25 * k, 0.25, 0)
        p["lean"], p["head"] = (-0.16 - 0.07 * k, 0, 0), (0.18, 0, 0)
        p["legL"], p["kneeL"] = (-0.42, 0.10, 0), (0.30, 0, 0)
        p["legR"], p["kneeR"] = (0.10, -0.10, 0), (0.28, 0, 0)
    if "climb" in acts:   # hangs on a rope in front of the body, hand over hand
        s = math.sin(w * 0.45 + phase)
        p["armL"], p["elbowL"] = (-2.45 + 0.28 * s, 0.05, 0.22), (-0.55 - 0.45 * s, -0.10, 0)
        p["armR"], p["elbowR"] = (-2.45 - 0.28 * s, -0.05, -0.22), (-0.55 + 0.45 * s, 0.10, 0)
        p["legL"], p["kneeL"] = (-0.75 + 0.22 * s, 0.10, 0), (1.15 - 0.25 * s, 0, 0)
        p["legR"], p["kneeR"] = (-0.75 - 0.22 * s, -0.10, 0), (1.15 + 0.25 * s, 0, 0)
        p["head"] = (0.10, 0, 0.12 * s)
    if "listen" in acts:   # ear against something, one hand flat next to the head
        p["lean"], p["head"] = (0.10, -0.14, 0), (0.02, -0.26, 0.05)
        p["armR"], p["elbowR"] = (-1.35, -0.10, 0.1), (-1.15, 0.0, 0)
    if "call" in acts:   # shouts far away: both hands cupped around the mouth (or a megaphone in the right one)
        k = math.sin(w * 0.7 + phase)
        p["armL"], p["elbowL"] = (-0.95, 0.30, 0.10), (-1.95, -0.42, 0)
        p["armR"], p["elbowR"] = (-0.95, -0.30, -0.10), (-1.95, 0.42, 0)
        p["lean"], p["head"] = (0.10 + 0.05 * k, 0, 0), (-0.16 + 0.04 * k, 0, 0)
    if "hug" in acts:   # arms around somebody standing right in front
        k = 0.05 * math.sin(w * 0.5 + phase)
        p["armL"], p["elbowL"] = (-1.05 + k, 0.30, 0.12), (-0.55, -0.95, 0)
        p["armR"], p["elbowR"] = (-1.05 + k, -0.30, -0.12), (-0.55, 0.95, 0)
        p["lean"], p["head"] = (0.12, 0, 0.03 * math.sin(w * 0.4)), (0.14, 0.12, 0.10)
    if "hush" in acts:   # right hand pressed over the mouth, left one holds the elbow
        p["armR"], p["elbowR"] = (-1.02, -0.02, -0.14), (-2.12, 0.40, 0.35)
        p["armL"], p["elbowL"] = (-0.50, 0.04, 0.2), (-1.35, -0.95, 0)
        p["head"] = (0.06, 0, 0.05 * math.sin(w * 0.3 + phase))
    if "hand_l" in acts:   # holds hands with somebody at his/her side: left or right arm a little out
        p["armL"], p["elbowL"] = (-0.06, 0.30, 0), (-0.10, 0, 0)
    if "hand_r" in acts:
        p["armR"], p["elbowR"] = (-0.06, -0.30, 0), (-0.10, 0, 0)
    if "grope" in acts:   # cannot see: both hands feel the air in front
        a, b = math.sin(w * 0.38 + phase), math.sin(w * 0.31 + phase + 1.3)
        p["armL"], p["elbowL"] = (-1.15 + 0.18 * a, 0.22 + 0.14 * b, 0), (-0.35, 0, 0)
        p["armR"], p["elbowR"] = (-1.30 - 0.18 * b, -0.20 - 0.14 * a, 0), (-0.30, 0, 0)
        p["head"] = (-0.10, 0.03 * a, 0.16 * b)
    if "tremble" in acts:   # tries to hold still and cannot
        for j, q in (("elbowL", 1), ("elbowR", 1.3)):
            e = p[j]
            p[j] = (e[0] + 0.045 * math.sin(real * 58 * q), e[1] + 0.03 * math.sin(real * 47 * q)) + tuple(e[2:])
        p["head"] = (p["head"][0], p["head"][1] + 0.012 * math.sin(real * 51), p["head"][2])
    return p


def mix_pose(a, b, k):
    return {j: (a[j] + (b[j] - a[j]) * k if j == "lift" else tuple(x + (y - x) * k for x, y in zip(tuple(a[j]) + (0,), tuple(b[j]) + (0,) * (4 - len(b[j]))))[:max(3, len(b[j]))]) for j in b}


def key_pose(parts, f, p):
    key(parts["body"], "location", (0, 0, p["lift"]), f)
    key(parts["body"], "rotation_euler", p["lean"], f)
    for j in ("head", "armL", "armR", "legL", "legR", "kneeL", "kneeR"):
        key(parts[j], "rotation_euler", p[j], f)
    for s in "LR":   # elbow = (bend, swing of the bent forearm, twist of the hand[, sideways bend])
        bend, swing, twist, side = (tuple(p["elbow" + s]) + (0,))[:4]
        key(parts["elbow" + s], "rotation_euler", (bend, side, -swing), f)
        key(parts["twist" + s], "rotation_euler", (0, 0, twist), f)


def mouth_state(t, expr, speaking, phase):
    """Mouth shape / blink at time t."""
    if speaking:
        v = math.sin(t * 27 + phase) + 0.6 * math.sin(t * 17.3 + 1.7)
        return "open" if v > 0.75 else "half" if v > -0.5 else "closed"
    if expr != "shock" and (t + phase) % 3.4 < 0.13:
        return "blink"
    return "closed"


def key_face(parts, f, expr, state):
    parts["face"]["face"] = figure.face_cell(parts["exprs"], expr, state)
    parts["face"].keyframe_insert('["face"]', frame=f)


def all_fcurves(action):
    """Blender 4.4+ layered actions keep fcurves in channelbags."""
    out = list(getattr(action, "fcurves", []) or [])
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out.extend(bag.fcurves)
    return out


def set_interp(obj, mode):
    ad = obj.animation_data
    if ad and ad.action:
        for fc in all_fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = mode


def setup_render(out, fps):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = int(os.environ.get("BH_SAMPLES", 16))
    s.cycles.use_denoising = True
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.05
    s.cycles.max_bounces = 3
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 1
    s.cycles.transparent_max_bounces = 14
    s.render.use_persistent_data = True
    s.render.resolution_x = 720
    s.render.resolution_y = 1280
    s.render.resolution_percentage = int(os.environ.get("BH_RES", 100))
    s.render.fps = fps
    # The pip "bpy" build has no FFmpeg output: render JPEG frames, assemble.py encodes them.
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 92
    s.render.filepath = os.path.join(out, "")
    view = os.environ.get("BH_VIEW", "standard")
    if view == "punchy":  # saturated, contrasty toy look (AgX Punchy) like the reference channels
        s.view_settings.view_transform = "AgX"
        s.view_settings.look = "AgX - Punchy"
        s.view_settings.exposure = float(os.environ.get("BH_EXPOSURE", 0.35))
    else:
        s.view_settings.view_transform = "Standard"
        s.view_settings.look = "None"
        s.view_settings.exposure = float(os.environ.get("BH_EXPOSURE", -0.1))


def head_pos(actors, who, ox, end=False):
    a = actors.get(who, {})
    x = a.get("to", a.get("x", 0)) if end else a.get("x", 0)
    return (x + ox, a.get("y", 0.0), a.get("to_z" if end and "to_z" in a else "z", 0.0) + 4.7 * characters.CHARACTERS.get(who, {}).get("height", 1.0)
            + (a.get("seat", SEAT) - 1.64 if {"sit", "type"} & set(a.get("action", "").split("+")) else 0))


def camera_path(spec, actors, ox, path=None):
    """Return [(t_fraction, cam_location, aim_point, lens)] for one shot."""
    # "extra": true = side figure that is in the picture but does not pull the camera towards it
    xs = [a.get("x", 0) for a in actors.values() if not a.get("extra")] or [0]
    cx = sum(xs) / len(xs) + ox
    dramatic = spec.endswith("!")
    spec = spec.rstrip("!")
    kind, _, arg = spec.partition(":")
    if kind in ("close", "medium", "low"):
        hx, hy, hz = head_pos(actors, arg, ox, end=True)
        if kind == "close":
            dist, h, lens = 7.5, hz + 0.3, 50
        elif kind == "medium":
            dist, h, lens = 10.5, hz - 0.2, 40
        else:
            dist, h, lens = 7.0, 1.4, 32
        aim = (hx, hy, hz - (0.2 if kind == "close" else 0.6))
        start, end = (hx, hy - dist - 0.8, h), (hx, hy - dist, h)
        if dramatic:
            return [(0, start, aim, lens), (0.6, end, aim, lens * 1.35), (1, end, aim, lens * 1.4)]
        return [(0, start, aim, lens), (1, end, aim, lens)]
    if kind == "path":  # own camera move: "path": [[time 0..1, [x, y, z], [aim x, y, z], lens], ...]
        return [(k[0], (k[1][0] + ox,) + tuple(k[1][1:]), (k[2][0] + ox,) + tuple(k[2][1:]), k[3] if len(k) > 3 else 32) for k in path]
    if kind == "orbit":  # slow cinematic arc around a character
        hx, hy, hz = head_pos(actors, arg, ox)
        pts = []
        for i, fr in enumerate((0, 0.5, 1)):
            ang = math.radians(-35 + 35 * i)
            pts.append((fr, (hx + 9.5 * math.sin(ang), hy - 9.5 * math.cos(ang), hz + 0.6), (hx, hy, hz - 0.5), 38))
        return pts
    if kind == "pullout":  # reveal: starts tight on a face, pulls far back and up to show where we really are
        hx, hy, hz = head_pos(actors, arg, ox)
        return [(0, (hx, hy - 6.5, hz + 0.3), (hx, hy, hz), 45), (0.3, (hx, hy - 18, hz + 6), (hx, hy + 2, hz - 1), 35),
                (1, (hx, hy - 150, hz + 115), (hx, hy + 50, 0), 22)]
    if kind == "far":  # the whole world from very far (where a pullout ends): for scale reveals
        return [(0, (cx, -150, 118), (cx, 50, 0), 22), (1, (cx, -158, 124), (cx, 50, 0), 22)]
    if kind == "establish":  # opening shot: the whole town from far away, slowly flying in toward the scene
        return [(0, (cx, -70, 58), (cx, 40, 0), 24), (0.55, (cx, -52, 36), (cx, 25, 1), 25),
                (1, (cx, -32, 15), (cx, 10, 7), 27)]
    if kind == "drone":  # establishing shot: flies in from high above the set
        return [(0, (cx, -34, 24), (cx, 6, 3), 26), (1, (cx, -21, 9), (cx, 2, 3.6), 28)]
    if kind == "dolly":  # sideways tracking shot along the scene; follows the walkers when someone walks ("to")
        walkers = [a for a in actors.values() if "to" in a and a["to"] != a.get("x", 0)]
        if walkers:
            x0 = sum(a.get("x", 0) for a in walkers) / len(walkers) + ox
            x1 = sum(a["to"] for a in walkers) / len(walkers) + ox
            return [(0, (x0 - 1.5, -13, 4.8), (x0 + 0.5, 0, 3.6), 32), (1, (x1 - 1.5, -13, 4.8), (x1 + 0.5, 0, 3.6), 32)]
        return [(0, (cx - 6, -13, 4.8), (cx - 3, 0, 3.6), 32), (1, (cx + 6, -13, 4.8), (cx + 3, 0, 3.6), 32)]
    if kind == "through":  # flies forward through a frame/mirror/portal in the wall at y=arg, then turns to look back
        wy = float(arg or 3)
        return [(0, (cx, wy - 9, 4.8), (cx, wy + 6, 4.2), 30), (0.35, (cx, wy - 0.2, 4.4), (cx, wy + 9, 4.2), 30),
                (0.55, (cx + 0.6, wy + 4.5, 4.8), (cx + 7, wy + 6, 4.2), 30), (0.75, (cx + 1.2, wy + 7.5, 5.0), (cx, wy - 3, 4.0), 28),
                (1, (cx + 1.0, wy + 8.5, 5.2), (cx, wy - 3, 4.2), 26)]
    if kind == "overlook":  # looking down over the whole town from a high point (tower, roof, hill), slow drift
        return [(0, (cx - 3, -22, 74), (cx, 40, 0), 22), (1, (cx + 3, -19, 70), (cx, 42, 0), 22)]
    if kind == "top":  # straight-down overhead view
        return [(0, (cx, -0.6, 22), (cx, 0, 0), 30), (1, (cx, -0.5, 19), (cx, 0, 0), 30)]
    if kind == "corner":  # fixed security-camera view from a high corner
        hx, hy, hz = head_pos(actors, arg, ox)
        cam = (hx - 5.0, hy - 8.0, hz + 3.2)
        aim = (hx, hy, hz - 1.0)
        return [(0, cam, aim, 26), (1, cam, aim, 26)]
    if kind == "ots":  # camera behind A's shoulder, looking at B
        a, b = arg.split(">")
        ax, ay, az = head_pos(actors, a, ox)
        bx, by, bz = head_pos(actors, b, ox)
        dx, dy = ax - bx, ay - by
        d = math.hypot(dx, dy) or 1.0
        ux, uy = dx / d, dy / d
        px, py = uy, -ux  # perpendicular; pick the side that is towards the camera (-Y)
        if py > 0:
            px, py = -px, -py
        cam0 = (ax + ux * 2.6 + px * 1.9, ay + uy * 2.6 + py * 1.9, az + 0.6)
        cam1 = (ax + ux * 2.2 + px * 1.8, ay + uy * 2.2 + py * 1.8, az + 0.6)
        aim = (bx, by, bz - 0.35)
        return [(0, cam0, aim, 35), (1, cam1, aim, 37)]
    if kind == "whip":
        a, b = arg.split(">")
        pa, pb = head_pos(actors, a, ox), head_pos(actors, b, ox)
        cam = ((pa[0] + pb[0]) / 2, min(pa[1], pb[1]) - 9.5, 4.9)
        return [(0, cam, pa, 45), (0.15, cam, pb, 45), (1, (cam[0], cam[1] + 0.6, cam[2]), pb, 45)]
    if kind == "ground":
        return [(0, (cx, -3.0, 10.5), (cx, 0.8, 0), 32), (1, (cx, -2.6, 9.6), (cx, 0.8, 0), 32)]
    if kind == "high":
        return [(0, (cx, -14, 13), (cx, 0, 2.5), 30), (1, (cx, -13, 12.5), (cx, 0, 2.5), 30)]
    if kind == "crane":
        return [(0, (cx, -14, 11), (cx, 16, 9), 28), (1, (cx, -17, 4.8), (cx, 0, 3.6), 30)]
    if kind == "tower":
        return [(0, (ox, -14, 6), (ox, 16, 11), 28), (1, (ox, -13, 7), (ox, 16, 11), 28)]
    if kind == "hall":  # long corridor view
        return [(0, (cx, -15, 5.4), (cx, 10, 3.8), 30), (1, (cx, -13.5, 5.2), (cx, 10, 3.8), 30)]
    if kind == "two":
        return [(0, (cx, -12.5, 4.7), (cx, 0, 4.3), 35), (1, (cx, -11.6, 4.7), (cx, 0, 4.3), 35)]
    return [(0, (cx, -17, 5.0), (cx, 0, 4.9), 30), (1, (cx, -15.5, 4.9), (cx, 0, 4.8), 30)]  # wide


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    stills, frange = None, None
    for a in sys.argv:
        if a.startswith("--range="):
            frange = [int(x) for x in a.split("=", 1)[1].split("-")]
        if a.startswith("--stills="):
            stills = [int(x) for x in a.split("=", 1)[1].split(",")]
    ep_path, timing_path, out = args
    ep = episode.load(ep_path)
    import json
    timing = json.load(open(timing_path))
    fps = timing["fps"]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)

    all_shots = [ep["lines"][s["line"]]["shots"][s["shot"]] for s in timing["shots"]]
    default_set = ep.get("set", "town")
    characters.register_custom(ep.get("custom_characters"))
    figure.EXTRA_ACC[:] = ep.get("all_acc") or []
    sets.register_custom(ep.get("custom_sets"))
    ep_time = ep.get("time", "day")
    used = {}
    for sh in all_shots:
        nm = sh.get("set", default_set)
        used.setdefault(nm, set()).add(sets.shot_time(nm, sh.get("time"), ep_time))
    sets.places.EMPTY = set(ep.get("empty_sets") or [])
    sets.build(used, ep_time, seed=ep.get("seed", ep.get("id", "")))
    sky = sets.setup_sky()
    sets.check_places(timing["shots"], all_shots, default_set, SEAT, fps)
    cast = sorted({n for s in all_shots for n in s["actors"]})
    looks = {n: {"neutral"} for n in cast}   # only draw the expressions this episode uses
    for ln in ep["lines"]:
        for sh in ln["shots"]:
            for n, a in sh["actors"].items():
                looks[n].add(faces.face_for(set(a.get("action", "idle").split("+")),
                                            a.get("emotion") or (ln.get("emotion") if ln.get("speaker") == n else None)))
    parts = {n: characters.build(n, sorted(looks[n])) for n in cast}
    figure_lights = sets.figure_lights([m for p in list(parts.values()) + [c[0] for c in sets.CROWD] for m in p["meshes"]] + sets.W5.LIT)
    hands = {}   # one object per (actor, thing): a dict comprehension would build a new, never hidden copy for every shot
    for sh in all_shots:
        for n, a in sh["actors"].items():
            if a.get("holds") and (n, a["holds"]) not in hands:
                hands[(n, a["holds"])] = sets.held(n, parts[n], a["holds"])
    prop_names = sorted({n for s in all_shots for n in s["props"]})
    props = {n: sets.build_prop(n.split("#")[0]) for n in prop_names}

    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", None)       # the rig: moves and looks at the target
    eye = bpy.data.objects.new("eye", cam_data)   # the camera in it: only rolls ("roll": [from, to] degrees on a shot)
    eye.parent = cam
    for o in (cam, eye):
        bpy.context.collection.objects.link(o)
    shaker = bpy.data.objects.new("cam_shake", None)  # "shake": the sky/ground trembles (camera jitter)
    bpy.context.collection.objects.link(shaker)
    cam.parent = shaker
    shake_rng = random.Random(7)
    bpy.context.scene.camera = eye
    target = bpy.data.objects.new("cam_target", None)
    bpy.context.collection.objects.link(target)
    tc = cam.constraints.new("TRACK_TO")
    tc.target = target
    tc.track_axis = "TRACK_NEGATIVE_Z"
    tc.up_axis = "UP_Y"

    total = 0
    prev_set, prev_actors = None, {}
    last_pose = {}
    for s, shot in zip(timing["shots"], all_shots):
        f0 = int(round(s["start"] * fps)) + 1
        f1 = int(round(s["end"] * fps)) + 1
        total = f1 - 1
        line = timing["lines"][s["line"]]
        ep_line = ep["lines"][s["line"]]
        set_name = shot.get("set", default_set)
        ox = sets.SET_OFFSET[set_name]
        actors = shot["actors"]
        if set_name in sets.OUTDOOR or f0 == 1:
            sets.key_look(sky, sets.shot_time(set_name, shot.get("time"), ep_time), f0)
        sets.key_figure_lights(figure_lights, set_name, sets.shot_time(set_name, shot.get("time"), ep_time), f0)
        for n in cast:
            p = parts[n]
            a = actors.get(n)
            if a is None:
                last_pose.pop(n, None)
                key(p["root"], "location", (0, 0, -200), f0)
                continue
            x0, x1, y = a.get("x", 0.0) + ox, a.get("to", a.get("x", 0.0)) + ox, a.get("y", 0.0)
            fc = a.get("face", "front")
            face = math.radians(FACING.get(fc, 0) if isinstance(fc, str) else fc)
            if set(a.get("action", "idle").split("+")) & {"walk", "run"} and x1 != x0:
                face = math.radians(90 if x1 > x0 else -90)
            shadow = a.get("shadow", n not in ep.get("no_shadow", []))
            for m in p["meshes"]:
                if m is not p["face"]:
                    key(m, "visible_shadow", shadow, f0)
            phase = (sum(map(ord, n)) % 100) / 10
            speech_end = int(round(line["speech_end"] * fps)) + 1
            action = a.get("action", "idle")
            acts = set(action.split("+"))
            says = line["speaker"] in (n, characters.CHARACTERS.get(n, {}).get("voice"))   # "voice": "Juno" = Juno in other clothes
            emo = a.get("emotion") or (ep_line.get("emotion") if says else None)
            expr = faces.face_for(acts, emo)
            z, dist, h = a.get("z", 0.0), abs(x1 - x0), p["height"]
            y1, z1 = a.get("to_y", y), a.get("to_z", z)   # to_z: floats up or down during the shot
            if acts & {"walk", "run"} and y1 != y:   # walking in depth: turn into the direction of travel
                face = math.atan2(x1 - x0, -(y1 - y))
                dist = math.hypot(x1 - x0, y1 - y)
            stride = (5.6 if "run" in acts else 3.6) * h
            # pose at the end of the previous shot (same place): the body moves over instead of snapping
            old = last_pose.get(n) if prev_set == set_name and not shot.get("cut") else None
            on = 1.0 if acts & PHONE_ACTIONS else 0.0
            for q in p["phone"]:
                key(q, "scale", (on, on, on), f0)
            for (who, what), ob in hands.items():
                if who == n:
                    key(ob, "scale", (1, 1, 1) if a.get("holds") == what else (0, 0, 0), f0)
            for f in range(f0, f1):
                t = (f - f0) / fps
                k = min(1.0, (f - f0) / max(1, f1 - f0))
                if dist and not acts & {"walk", "run"}:
                    k = k * k * (3 - 2 * k)
                key(p["root"], "location", (x0 + (x1 - x0) * k, y + (y1 - y) * k, z + (z1 - z) * ((f - f0) / max(1, f1 - f0))), f)  # z: on a roof, tower, stage
                key(p["root"], "rotation_euler", (0, 0, face), f)
                talking = says and f < speech_end
                ps = pose(t, action, phase, talking, gait=dist * k / stride if dist else None,
                          seat=a.get("seat", SEAT) , height=h)
                if old and t < 0.35:
                    m = t / 0.35
                    ps = mix_pose(old, ps, m * m * (3 - 2 * m))
                key_pose(p, f, ps)
                figure.turn_key(p, f, 1, fps, a.get("key", 0.0 if "freeze" in acts else 1.0))
                key_face(p, f, expr, "closed" if "freeze" in acts else mouth_state(t, expr, talking, phase))
            last_pose[n] = ps
        for n, root in props.items():
            pr = shot["props"].get(n)
            if pr is None:
                key(root, "location", (0, 0, -200), f0)
                continue
            key(root, "location", (pr.get("x", 0) + ox, pr.get("y", 0), pr.get("z", 0)), f0)
            key(root, "rotation_euler", (0, 0, math.radians(pr.get("face", 0))), f0)

        if shot.get("camera") == "path" and not shot.get("path"):
            raise SystemExit(f"line {s['line'] + 1}: camera 'path' needs a \"path\" list")
        own = (ep.get("custom_sets") or {}).get(shot.get("set", default_set), {}).get("establish")
        if shot.get("camera") == "establish" and own:   # the world is special: the set brings its own flight in from far away
            path = camera_path("path", actors, ox, own)
        else:
            path = camera_path(shot.get("camera", "wide"), actors, ox, shot.get("path"))
        half = sets.ROOM_HALF_WIDTH.get(shot.get("set", default_set))
        if half:
            path = [(fr, (min(max(loc[0], ox - half), ox + half),) + tuple(loc[1:]), aim, lens)
                    for fr, loc, aim, lens in path]
        ceil = sets.ROOM_CEIL.get(set_name)
        if ceil:  # drone/top/crane shots would leave the room through the ceiling or the front wall
            path = [(fr, (loc[0], max(loc[1], sets.ROOM_FRONT + 1.5), min(loc[2], ceil - 0.6)), aim, lens)
                    for fr, loc, aim, lens in path]
        amp = float(shot.get("shake", 0) or 0)
        key(shaker, "location", (0, 0, 0), f0)
        if amp:
            for f in range(f0 + 1, f1 - 1, 2):
                key(shaker, "location", tuple(shake_rng.uniform(-amp, amp) * 0.25 for _ in range(3)), f)
            key(shaker, "location", (0, 0, 0), f1 - 1)
        # smooth transitions (Jeremy 17.12.2026): a new shot in the SAME set does not hard-cut, the camera
        # glides from where the last shot ended to the new framing over ~0.45 s
        kind = shot.get("camera", "wide").rstrip("!").split(":")[0]
        glide = 0
        if prev_set == set_name and kind not in ("whip", "establish", "corner") and not shot.get("cut"):
            glide = min(int(0.45 * fps), max(0, (f1 - f0) // 3))
        def stands(d, end):
            return {q: (round(v.get("to" if end else "x", v.get("x", 0)), 1), round(v.get("to_y" if end else "y", v.get("y", 0)), 1))
                    for q, v in d.items()}
        before, now = stands(prev_actors, True), stands(actors, False)
        if any(before[q] != now[q] for q in before.keys() & now.keys()) or before.keys() - now.keys():
            glide = 0   # somebody stands elsewhere: a clean cut instead of a figure jumping during a camera move
        prev_set, prev_actors = set_name, actors
        r0, r1 = shot.get("roll", (0, 0))
        for f, deg in {f0: r0, f1 - 1: r1}.items():
            key(eye, "rotation_euler", (0, 0, math.radians(deg)), f)
        for frac, loc, aim, lens in path:
            f = f0 + int(round(frac * (f1 - 1 - f0)))
            if frac == 0 and glide:
                f = f0 + glide
            key(cam, "location", loc, f)
            key(target, "location", aim, f)
            cam_data.lens = lens
            cam_data.keyframe_insert("lens", frame=f)

    tl = timing["lines"]
    sets.W.tie_threads(parts, sets.PEOPLE, [(int(round(s["start"] * fps)) + 1, int(round(s["end"] * fps)) + 1, sets.SET_OFFSET[sh.get("set", default_set)],
                                             sh["actors"], s["line"]) for s, sh in zip(timing["shots"], all_shots)], fps, total)
    sets.W.animate_legs(fps, total, lambda i: tl[i]["start"], lambda i: tl[i].get("end", tl[i]["start"] + 2))
    sets.animate(lambda i: tl[i]["start"], lambda i: tl[i].get("end", tl[i]["start"] + 2), fps, total)
    sets.animate_loops(fps, total)
    sets.animate_crowd(fps, total, lambda i: tl[i]["start"], lambda i: tl[i].get("end", tl[i]["start"] + 2))
    sets.W4.animate(parts, [(int(round(s["start"] * fps)) + 1, int(round(s["end"] * fps)) + 1, sh["actors"]) for s, sh in zip(timing["shots"], all_shots)],
                    sets.CROWD, ep.get("custom_sets"), sets.SET_OFFSET, lambda i: tl[i]["start"], lambda i: tl[i].get("end", tl[i]["start"] + 2), fps, total)
    sets.W4.face_camera(cam)
    for o in sets.ANIM:
        for ob in o[1]:
            set_interp(ob, "CONSTANT")
    for n in cast:
        set_interp(parts[n]["root"], "CONSTANT")
        for m in parts[n]["meshes"]:
            set_interp(m, "CONSTANT")
    for ob in list(hands.values()) + [q for p in parts.values() for q in p["phone"]]:
        set_interp(ob, "CONSTANT")
    for root in props.values():
        set_interp(root, "CONSTANT")
    for d, _ in figure_lights:
        set_interp(d, "CONSTANT")
    for o in (cam, target, cam_data, eye):
        set_interp(o, "BEZIER")  # eased camera moves instead of robotic linear ones
    for o in (sky[2], sky[2].data, bpy.context.scene.world.node_tree):
        set_interp(o, "CONSTANT")

    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, total
    if frange:  # render only part of the episode (parallel jobs)
        sc.frame_start, sc.frame_end = max(1, frange[0]), min(total, frange[1])
    setup_render(out, fps)
    if stills:
        os.makedirs(out, exist_ok=True)
        for f in stills:
            sc.frame_set(f)
            sc.render.filepath = os.path.join(out, f"still_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        return
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
