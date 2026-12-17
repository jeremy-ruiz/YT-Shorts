"""Drawn cartoon faces for the blocky characters (one transparent texture per expression).

Each expression exists closed and open (talking). render.py shows one face plane at a time.
"""
import math
import os
import tempfile

from PIL import Image, ImageDraw

S = 512  # texture size; the face plane covers the front of the head
INK = (25, 20, 22, 255)
MOUTH = (150, 30, 40, 255)
TONGUE = (235, 95, 105, 255)
WHITE = (255, 255, 255, 255)
SWEAT = (120, 190, 255, 230)

EXPRESSIONS = ["neutral", "smile", "smirk", "shock", "sad", "angry", "nervous", "laugh"]

# which expression an action shows (first match wins)
ACTION_FACE = [("phone_shock", "shock"), ("shock", "shock"), ("laugh", "laugh"), ("angry", "angry"),
               ("sad", "sad"), ("look_down", "sad"), ("nervous", "nervous"), ("smirk", "smirk"),
               ("wave", "smile"), ("shrug", "neutral"), ("cross", "neutral"), ("whisper", "smirk")]
EMOTION_FACE = {"excited": "smile", "angry": "angry", "sad": "sad", "shocked": "shock", "nervous": "nervous",
                "laugh": "laugh", "whisper": "smirk", "calm": "neutral"}


def face_for(acts, emotion=None):
    for act, face in ACTION_FACE:
        if act in acts:
            return face
    return EMOTION_FACE.get(emotion or "", "neutral")


def _eyes(d, kind):
    for sx in (-1, 1):
        cx, cy = S / 2 + sx * 95, 215
        if kind == "happy":  # ^ ^
            d.arc((cx - 42, cy - 20, cx + 42, cy + 50), 200, 340, fill=INK, width=20)
        elif kind == "wide":
            d.ellipse((cx - 36, cy - 52, cx + 36, cy + 52), fill=WHITE, outline=INK, width=12)
            d.ellipse((cx - 17, cy - 22, cx + 17, cy + 22), fill=INK)
        elif kind == "squint":
            d.rounded_rectangle((cx - 34, cy - 6, cx + 34, cy + 14), 8, fill=INK)
        else:
            d.ellipse((cx - 22, cy - 38, cx + 22, cy + 38), fill=INK)
            d.ellipse((cx - 10, cy - 28, cx + 2, cy - 14), fill=WHITE)


def _brows(d, kind):
    for sx in (-1, 1):
        cx, cy = S / 2 + sx * 95, 140
        if kind == "angry":  # inner ends down
            p = [(cx + sx * 55, cy - 18), (cx - sx * 40, cy + 22)]
        elif kind in ("sad", "worried"):  # inner ends up
            p = [(cx + sx * 50, cy + 14), (cx - sx * 40, cy - 22)]
        elif kind == "raised":
            p = [(cx - 45, cy - 30), (cx + 45, cy - 30)]
        elif kind == "smirk":
            p = [(cx - 45, cy - (24 if sx > 0 else 2)), (cx + 45, cy - (14 if sx > 0 else 2))]
        else:
            p = [(cx - 45, cy - 6), (cx + 45, cy - 6)]
        d.line(p, fill=INK, width=16)
        for x, y in p:
            d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=INK)


def _mouth(d, kind, open_):
    cx, cy = S / 2, 375
    if kind == "o":
        r = 46 if open_ else 38
        d.ellipse((cx - r * 0.85, cy - r, cx + r * 0.85, cy + r), fill=MOUTH, outline=INK, width=10)
        return
    if open_ or kind == "laugh":
        if kind in ("smile", "laugh"):
            h = 95 if kind == "laugh" else 70
            d.chord((cx - 85, cy - h, cx + 85, cy + h), 0, 180, fill=MOUTH, outline=INK, width=10)
            d.chord((cx - 45, cy + h * 0.35, cx + 45, cy + h * 0.95), 180, 360, fill=TONGUE)
        elif kind == "frown":
            d.chord((cx - 60, cy - 10, cx + 60, cy + 90), 180, 360, fill=MOUTH, outline=INK, width=10)
        else:
            d.ellipse((cx - 50, cy - 28, cx + 50, cy + 40), fill=MOUTH, outline=INK, width=10)
        return
    if kind == "smile":
        d.arc((cx - 80, cy - 80, cx + 80, cy + 30), 25, 155, fill=INK, width=16)
    elif kind == "smirk":
        d.arc((cx - 40, cy - 70, cx + 100, cy + 25), 20, 120, fill=INK, width=16)
    elif kind == "frown":
        d.arc((cx - 65, cy, cx + 65, cy + 90), 205, 335, fill=INK, width=16)
    elif kind == "wavy":
        pts = [(cx - 70 + i * 7, cy + 12 * math.sin(i * 0.6)) for i in range(21)]
        d.line(pts, fill=INK, width=14, joint="curve")
    else:
        d.line([(cx - 45, cy), (cx + 45, cy)], fill=INK, width=16)


SPEC = {  # eyes, brows, mouth
    "neutral": ("dot", "flat", "line"),
    "smile": ("dot", "flat", "smile"),
    "smirk": ("dot", "smirk", "smirk"),
    "shock": ("wide", "raised", "o"),
    "sad": ("dot", "sad", "frown"),
    "angry": ("squint", "angry", "frown"),
    "nervous": ("dot", "worried", "wavy"),
    "laugh": ("happy", "raised", "laugh"),
}


def draw(expr, open_, path):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    eyes, brows, mouth = SPEC[expr]
    if expr in ("smile", "laugh", "nervous", "shock", "neutral"):  # soft rosy cheeks
        blush = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        bd = ImageDraw.Draw(blush)
        a = 120 if expr in ("laugh", "nervous") else 70
        for sx in (-1, 1):
            cx = S / 2 + sx * 150
            bd.ellipse((cx - 50, 268, cx + 50, 312), fill=(255, 120, 130, a))
        from PIL import ImageFilter
        img = Image.alpha_composite(img, blush.filter(ImageFilter.GaussianBlur(9)))
        d = ImageDraw.Draw(img)
    _brows(d, brows)
    _eyes(d, eyes)
    _mouth(d, mouth, open_)
    if expr == "nervous":  # sweat drop
        d.polygon([(445, 95), (425, 160), (465, 160)], fill=SWEAT)
        d.ellipse((423, 140, 467, 184), fill=SWEAT)
    if expr == "angry":
        d.line([(430, 60), (470, 100)], fill=(220, 40, 40, 255), width=10)
        d.line([(470, 60), (430, 100)], fill=(220, 40, 40, 255), width=10)
    img.save(path)
    return path


_cache = {}


def textures():
    """{(expr, open): png path}, drawn once per process."""
    if not _cache:
        out = tempfile.mkdtemp(prefix="faces_")
        for e in EXPRESSIONS:
            for o in (False, True):
                _cache[(e, o)] = draw(e, o, os.path.join(out, f"{e}_{int(o)}.png"))
    return _cache


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/faces"
    os.makedirs(out, exist_ok=True)
    sheet = Image.new("RGBA", (S * 8, S * 2), (255, 205, 160, 255))
    for i, e in enumerate(EXPRESSIONS):
        for j, o in enumerate((False, True)):
            p = draw(e, o, os.path.join(out, f"{e}_{int(o)}.png"))
            im = Image.open(p)
            sheet.alpha_composite(im, (i * S, j * S))
    sheet.convert("RGB").resize((S * 4, S)).save(os.path.join(out, "sheet.jpg"))
