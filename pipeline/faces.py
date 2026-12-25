"""Drawn faces for the figures: one atlas per look (expressions x mouth states), projected onto the head.

Columns = EXPRESSIONS, rows = STATES (mouth closed / half / open, blink). render.py picks a cell per frame.
"""
import hashlib
import math
import os
import tempfile

from PIL import Image, ImageDraw, ImageFilter

CELL = 512   # final size of one face
SS = 2       # drawn larger, then reduced: smooth outlines
S = CELL * SS
INK = (38, 26, 28, 255)
MOUTH = (122, 28, 40, 255)
TONGUE = (232, 98, 108, 255)
WHITE = (255, 255, 255, 255)

EXPRESSIONS = ["neutral", "smile", "smirk", "shock", "sad", "angry", "nervous", "laugh", "look_left", "look_right", "tear", "past", "sleep",
               "drip", "wash", "half", "blank"]
STATES = ["closed", "half", "open", "blink"]

# which expression an action shows (first match wins)
ACTION_FACE = [("phone_shock", "shock"), ("shock", "shock"), ("laugh", "laugh"), ("angry", "angry"),
               ("sad", "sad"), ("nervous", "nervous"), ("smirk", "smirk"), ("wave", "smile"), ("whisper", "nervous")]
EMOTION_FACE = {"excited": "smile", "angry": "angry", "sad": "sad", "shocked": "shock", "nervous": "nervous",
                "laugh": "laugh", "whisper": "nervous", "creepy": "nervous", "mysterious": "neutral",
                "calm": "neutral", "story": "neutral", "smile": "smile", "smirk": "smirk", "neutral": "neutral",
                "look_left": "look_left", "look_right": "look_right", "tear": "tear", "shock": "shock", "sleep": "sleep", "past": "past"}


def face_for(acts, emotion=None):
    if emotion in ("look_left", "look_right", "tear", "past", "sleep", "drip", "wash", "half", "blank"):   # the eyes tell the story, whatever the body does
        return emotion
    for act, face in ACTION_FACE:
        if act in acts:
            return face
    return EMOTION_FACE.get(emotion or "", "neutral")


# eyes: (openness, iris scale, gaze x, gaze y) · brows: (inner dy, outer dy, height) in 1/1000 of the face
SPEC = {
    "neutral": ((1.0, 1.0, 0, 0), (0, 4, 0), "line"),
    "smile": ((0.95, 1.05, 0, 0), (-4, 6, -10), "smile"),
    "smirk": ((0.72, 1.0, 14, 2), (4, -8, 6), "smirk"),
    "shock": ((1.3, 0.62, 0, 0), (-14, 4, -48), "o"),
    "sad": ((0.8, 1.05, 0, 14), (-30, 16, -4), "frown"),
    "angry": ((0.72, 0.9, 0, 0), (34, -16, 22), "grit"),
    "nervous": ((1.1, 0.8, -12, 0), (-24, 12, -18), "wavy"),
    "laugh": ((0, 1, 0, 0), (-6, 6, -28), "laugh"),
    # only the eyes move (left/right as seen on screen when the figure faces the camera)
    "look_left": ((1.08, 0.8, -38, 0), (-10, 4, -14), "line"),
    "look_right": ((1.08, 0.8, 38, 0), (-10, 4, -14), "line"),
    "past": ((1.0, 1.0, -26, -14), (-8, 6, -14), "smile"),   # a warm smile that just misses you
    "sleep": ((1.0, 1.0, 0, 0), (0, 4, 0), "line"),   # eyes stay shut
    "tear": ((1.12, 0.78, 0, 0), (-26, 12, -20), "smile"),   # a frozen smile while a tear runs down
    # ep27 painted faces in the rain: first streak, running all over, one half gone, nothing left
    "drip": ((1.2, 0.7, 0, 0), (-24, 12, -30), "wavy"),
    "wash": ((1.2, 0.7, 0, 0), (-24, 12, -30), "o"),
    "half": ((1.2, 0.68, 0, 0), (-24, 12, -30), "wavy"),
    "blank": ((1.0, 1.0, 0, 0), (0, 4, 0), "line"),
}


def _u(v):
    return v * S / 1000


def _rgb(c, k=1.0):
    """linear colour (Blender) -> sRGB 0..255"""
    out = []
    for x in c[:3]:
        x = max(0.0, min(1.0, x * k))
        out.append(int(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055)))
    return tuple(out)


def _line(d, pts, w, col):
    pts = [(_u(x), _u(y)) for x, y in pts]
    d.line(pts, fill=col, width=int(_u(w)), joint="curve")
    r = _u(w) / 2 - 1
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)


def _curve(x0, y0, x1, y1, bend, n=14):
    return [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n + bend * math.sin(math.pi * i / n)) for i in range(n + 1)]


def _eyes(img, look, expr, blink):
    (op, iris, gx, gy), _, _ = SPEC[expr]
    lashes, skin = look.get("lashes"), _rgb(look["skin"], 0.8) + (255,)
    for sx in (-1, 1):
        cx, cy = 500 + sx * 172, 470
        d = ImageDraw.Draw(img)
        if blink or op == 0:  # closed: a soft arc (down when blinking, up when laughing)
            _line(d, _curve(cx - 72, cy + 12, cx + 72, cy + 12, -44 if op == 0 else 26), 20, INK)
            if lashes:
                _line(d, [(cx + sx * 70, cy + 12), (cx + sx * 98, cy - 4)], 13, INK)
            continue
        w, h = 74, 100 * min(op, 1.22)
        top = cy - h if op >= 1 else cy - 100 * op
        box = [_u(v) for v in (cx - w, cy - h, cx + w, cy + h)]
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).ellipse(box, fill=255)
        eye = Image.new("RGBA", img.size, WHITE)
        e = ImageDraw.Draw(eye)
        e.ellipse([_u(v) for v in (cx - w * 1.3, cy - h * 1.9, cx + w * 1.3, cy - h * 0.55)], fill=(214, 218, 232, 255))
        col, r = _rgb(look["eyes"]), 58 * iris
        ix, iy = cx + gx - sx * 8, cy + 8 + gy
        for rr, c in ((r, tuple(int(v * 0.45) for v in col)), (r * 0.86, col)):
            e.ellipse([_u(v) for v in (ix - rr, iy - rr * 1.14, ix + rr, iy + rr * 1.14)], fill=c + (255,))
        e.ellipse([_u(v) for v in (ix - r * 0.62, iy + r * 0.2, ix + r * 0.62, iy + r * 1.0)],
                  fill=tuple(min(255, int(v * 1.25 + 25)) for v in col) + (255,))
        e.ellipse([_u(v) for v in (ix - r * 0.5, iy - r * 0.58, ix + r * 0.5, iy + r * 0.58)], fill=(_rgb(look["pupil"]) + (255,)) if look.get("pupil") else (16, 12, 16, 255))   # a pale pupil = blind
        e.ellipse([_u(v) for v in (ix - r * 0.6, iy - r * 0.85, ix - r * 0.02, iy - r * 0.25)], fill=WHITE)
        e.ellipse([_u(v) for v in (ix + r * 0.25, iy + r * 0.35, ix + r * 0.5, iy + r * 0.6)], fill=(255, 255, 255, 230))
        img.paste(eye, (0, 0), mask)
        d = ImageDraw.Draw(img)
        # upper lid line (thick, follows the eye), thin lower line
        up = [(cx + (w + 4) * math.cos(t), cy - (h + 2) * math.sin(t)) for t in [math.radians(a) for a in range(8, 173, 6)]]
        _line(d, up, 17, INK)
        lo = [(cx + w * math.cos(t), cy + h * math.sin(t)) for t in [math.radians(a) for a in range(35, 146, 8)]]
        _line(d, lo, 6, skin)
        if lashes:
            for a, ln in ((24, 36), (42, 30)):
                t = math.radians(a)
                x, y = cx + sx * w * math.cos(t), cy - h * math.sin(t)
                _line(d, [(x, y), (x + sx * ln * 0.9, y - ln * 0.6)], 12, INK)


def _brows(d, look, expr):
    _, (inner, outer, dy), _ = SPEC[expr]
    col = tuple(int(v * 0.72) for v in _rgb(look["brow"])) + (255,)
    w = look.get("brow_w", 24)
    for sx in (-1, 1):
        cy = 322 + dy - (18 if expr == "smirk" and sx > 0 else 0)
        _line(d, _curve(500 + sx * 92, cy + inner, 500 + sx * 254, cy + outer, -16), w, col)


def _mouth(img, look, expr, state):
    kind = SPEC[expr][2]
    d = ImageDraw.Draw(img)
    cx, cy = 500, 735
    lip = tuple(int(v) for v in _rgb(look["skin"], 0.55)) + (255,)
    if state in ("half", "open") or kind in ("o", "laugh"):
        w, h = {"half": (62, 34), "open": (78, 66)}.get(state, (58, 60))
        if kind == "o":
            w, h = {"half": (50, 56), "open": (62, 84)}.get(state, (42, 48))
        if kind == "laugh":
            w, h = {"open": (138, 124)}.get(state, (128, 96))
        if kind == "smile":
            w, h = w * 1.35, h * 1.15
        mask = Image.new("L", img.size, 0)
        m = ImageDraw.Draw(mask)
        if kind in ("smile", "laugh"):
            box = (cx - w, cy - 26 - h, cx + w, cy - 26 + h)
            m.chord([_u(v) for v in box], 0, 180, fill=255)
        else:
            m.rounded_rectangle([_u(v) for v in (cx - w, cy - h, cx + w, cy + h)], _u(min(w, h) * 0.95), fill=255)
        top = cy - 26 if kind in ("smile", "laugh") else cy - h
        bottom = cy - 26 + h if kind in ("smile", "laugh") else cy + h
        fill = Image.new("RGBA", img.size, MOUTH)
        f = ImageDraw.Draw(fill)
        f.ellipse([_u(v) for v in (cx - w * 0.62, bottom - (bottom - top) * 0.42, cx + w * 0.62, bottom + 40)], fill=TONGUE)
        if kind != "o":
            f.rounded_rectangle([_u(v) for v in (cx - w * 0.82, top - 20, cx + w * 0.82, top + (bottom - top) * 0.26)],
                                _u(10), fill=WHITE)
        edge = mask.filter(ImageFilter.MaxFilter(int(_u(9)) | 1))
        img.paste(Image.new("RGBA", img.size, INK), (0, 0), edge)
        img.paste(fill, (0, 0), mask)
        return
    if kind == "smile":
        _line(d, _curve(cx - 96, cy - 22, cx + 96, cy - 22, 52), 17, INK)
        for sx in (-1, 1):
            _line(d, _curve(cx + sx * 96, cy - 38, cx + sx * 106, cy - 8, 0), 11, lip)
    elif kind == "smirk":
        _line(d, _curve(cx - 62, cy + 6, cx + 98, cy - 30, 30), 17, INK)
        _line(d, [(cx + 94, cy - 46), (cx + 110, cy - 20)], 11, lip)
    elif kind == "frown":
        _line(d, _curve(cx - 76, cy + 18, cx + 76, cy + 18, -42), 17, INK)
    elif kind == "wavy":
        _line(d, [(cx - 80 + i * 5, cy + 13 * math.sin(i * 0.62)) for i in range(33)], 15, INK)
    elif kind == "grit":  # clenched teeth
        box = [_u(v) for v in (cx - 88, cy - 30, cx + 88, cy + 30)]
        d.rounded_rectangle(box, _u(24), fill=WHITE, outline=INK, width=int(_u(13)))
        _line(d, [(cx - 78, cy), (cx + 78, cy)], 6, INK)
        for x in (-44, 0, 44):
            _line(d, [(cx + x, cy - 24), (cx + x, cy + 24)], 6, INK)
    else:
        _line(d, _curve(cx - 58, cy, cx + 58, cy, 10), 17, INK)
    _line(d, _curve(cx - 26, cy + 44, cx + 26, cy + 44, 8), 9, lip[:3] + (110,))


def _run(img, amount, where=lambda u: 1.0):
    """The paint runs: columns of the drawing are pulled down by different lengths. where(x 0..1) = how much of it."""
    import numpy as np
    a = np.asarray(img).astype(np.float32)
    n = a.shape[0]
    x = np.arange(n) / n
    ln = (0.5 + 0.5 * np.sin(x * 61 + 1.3)) * (0.5 + 0.5 * np.sin(x * 23 + .4)) ** .5 * amount * n
    ln *= np.array([where(u) for u in x])
    out, rgb, al = a.copy(), a[..., :3], a[..., 3:4] / 255
    acc_rgb, acc_a = rgb * al, al.copy()
    step = max(1, n // 256)
    for k in range(step, int(ln.max()) + step, step):   # smear downwards, thinner towards the end
        on = np.clip((ln - k) / (0.35 * ln + 1e-3), 0, 1)[None, :, None] * .85
        sh = np.zeros_like(al)
        sh[k:] = al[:-k]
        sr = np.zeros_like(rgb)
        sr[k:] = rgb[:-k]
        w = sh * on * (1 - acc_a)
        acc_rgb += sr * w
        acc_a += w
    out[..., :3] = np.where(acc_a > 1e-3, acc_rgb / np.maximum(acc_a, 1e-3), rgb)
    out[..., 3:4] = acc_a * 255
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")


def _half(img):
    """Everything on the right side of a dripping edge is gone."""
    import numpy as np
    a = np.asarray(img).copy()
    n = a.shape[0]
    y, x = np.arange(n)[:, None] / n, np.arange(n)[None, :] / n
    edge = .50 + .035 * np.sin(y * 17) + .02 * np.sin(y * 41 + 1)
    a[..., 3] = (a[..., 3] * np.clip((edge - x) / .012 + .5, 0, 1)).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def draw(look, expr, state):
    if look.get("blank") or expr == "blank":   # a head without a face
        return Image.new("RGBA", (S, S), _rgb(look["skin"]) + (0,))
    if expr in ("drip", "wash", "half"):
        img = _draw(look, expr, state)
        if expr == "drip":
            return _run(img, .30, lambda u: 1.0 if .60 < u < .86 else 0.0)
        if expr == "wash":
            return _run(img, .55)
        return _half(_run(img, .42, lambda u: 1.0 if u > .36 else .1))
    return _draw(look, expr, state)


def _draw(look, expr, state):
    base = _rgb(look["skin"])
    img = Image.new("RGBA", (S, S), base + (0,))
    # cheeks, nose shadow, wrinkles: soft layer under the ink
    soft = Image.new("RGBA", (S, S), base + (0,))
    d = ImageDraw.Draw(soft)
    a = 130 if expr in ("laugh", "nervous", "smile") else 85
    blush = tuple(int(b * 0.55 + c * 0.45) for b, c in zip(base, (255, 90, 90)))
    for sx in (-1, 1):
        d.ellipse([_u(v) for v in (500 + sx * 300 - 78, 590, 500 + sx * 300 + 78, 672)], fill=blush + (a,))
    soft = soft.filter(ImageFilter.GaussianBlur(_u(22)))
    img = Image.alpha_composite(img, soft)
    d = ImageDraw.Draw(img)
    shade = _rgb(look["skin"], 0.55) + (255,)
    _line(d, _curve(474, 612, 526, 612, 17), 13, shade)
    if look.get("old"):
        for sx in (-1, 1):
            _line(d, _curve(500 + sx * 120, 598, 500 + sx * 214, 604, 20), 8, shade)
            _line(d, _curve(500 + sx * 152, 640, 500 + sx * 172, 730, 0), 9, shade)
        for y in (214, 252):
            _line(d, _curve(380, y, 620, y, -12), 8, shade)
    if look.get("freckles"):
        for sx in (-1, 1):
            for x, y in ((196, 618), (236, 600), (276, 622), (216, 648), (258, 652), (300, 596)):
                d.ellipse([_u(v) for v in (500 + sx * x - 9, y - 9, 500 + sx * x + 9, y + 9)], fill=shade)
    if look.get("stubble"):
        st = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(st).rounded_rectangle([_u(v) for v in (150, 660, 850, 1040)], _u(120), fill=_rgb(look["brow"]) + (70,))
        img = Image.alpha_composite(img, st.filter(ImageFilter.GaussianBlur(_u(30))))
    if look.get("bandaid"):  # printed on the skin, so it can never float
        st = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        b = ImageDraw.Draw(st)
        b.rounded_rectangle([_u(v) for v in (690, 628, 860, 688)], _u(28), fill=(233, 186, 140, 255), outline=(176, 128, 92, 255), width=int(_u(6)))
        b.rounded_rectangle([_u(v) for v in (742, 634, 808, 682)], _u(6), fill=(250, 220, 184, 255))
        for x in (712, 728, 822, 838):
            for y in (648, 668):
                b.ellipse([_u(v) for v in (x - 4, y - 4, x + 4, y + 4)], fill=(176, 128, 92, 255))
        img = Image.alpha_composite(img, st.rotate(18, center=(_u(775), _u(658)), resample=Image.BICUBIC))
    _brows(ImageDraw.Draw(img), look, expr)
    _eyes(img, look, expr, state == "blink" or expr == "sleep")
    if not look.get("masked"):
        _mouth(img, look, expr, "closed" if state == "blink" else state)
    if expr == "tear" and state != "blink":
        d = ImageDraw.Draw(img)
        d.line([(_u(660), _u(575)), (_u(668), _u(690))], fill=(170, 215, 255, 200), width=int(_u(16)))
        d.polygon([(_u(668), _u(670)), (_u(640), _u(735)), (_u(696), _u(735))], fill=(140, 200, 255, 245))
        d.ellipse([_u(v) for v in (638, 706, 698, 766)], fill=(140, 200, 255, 245))
        d.ellipse([_u(v) for v in (650, 722, 664, 740)], fill=(255, 255, 255, 240))
    if expr == "nervous":  # sweat drop at the temple
        d = ImageDraw.Draw(img)
        d.polygon([(_u(905), _u(250)), (_u(878), _u(322)), (_u(932), _u(322))], fill=(130, 200, 255, 235))
        d.ellipse([_u(v) for v in (876, 296, 934, 354)], fill=(130, 200, 255, 235))
        d.ellipse([_u(v) for v in (888, 312, 902, 330)], fill=(255, 255, 255, 235))
    return img


_atlases = {}


def atlas(look, exprs=None, cell=CELL):
    """PNG with one column per expression and one row per state; returns (path, expressions)."""
    global S
    exprs = list(exprs or EXPRESSIONS)
    S = cell * SS
    key = (repr(sorted(look.items(), key=lambda kv: kv[0])), tuple(exprs), cell)
    if key not in _atlases:   # kept on disk between runs (drawing one cast takes ~20 s); the file name covers this code too
        code = open(os.path.abspath(__file__), "rb").read()
        tag = hashlib.sha1(repr(key).encode() + code).hexdigest()[:16]
        out = os.path.join(tempfile.gettempdir(), f"brickhollow_face_{tag}.png")
        if not os.path.exists(out):
            sheet = Image.new("RGBA", (cell * len(exprs), cell * len(STATES)))
            for i, e in enumerate(exprs):
                for j, st in enumerate(STATES):
                    sheet.paste(draw(look, e, st).resize((cell, cell), Image.LANCZOS), (i * cell, j * cell))
            tmp = f"{out}.{os.getpid()}.png"
            sheet.save(tmp, compress_level=1)
            os.replace(tmp, out)
        _atlases[key] = out
    return _atlases[key], exprs


if __name__ == "__main__":
    import shutil
    import sys
    look = {"skin": (0.86, 0.52, 0.33), "eyes": (0.12, 0.3, 0.1), "brow": (0.16, 0.07, 0.03), "bandaid": True}
    p, _ = atlas(look, cell=256)
    im = Image.open(p)
    bg = Image.new("RGBA", im.size, _rgb(look["skin"]) + (255,))
    bg.alpha_composite(im)
    bg.convert("RGB").save(sys.argv[1] if len(sys.argv) > 1 else "/tmp/faces.jpg")
