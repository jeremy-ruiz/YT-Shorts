"""The picture as failing eyes: a soft black edge that closes in ("dark": [from, to] 0..1 on a shot, 1 = only a small
spot in the middle is left). "dark_at": [x, y] = centre of what is still seen, as shares of the picture."""
import numpy as np


def used(ep):
    return any(sh.get("dark") for ln in ep["lines"] for sh in ln.get("shots") or [])


def mask(level, w, h, at=(.5, .42)):
    """Brightness factor 0..1 per pixel."""
    x = (np.arange(w) + .5) / w - at[0]
    y = (np.arange(h) + .5) / h - at[1]
    d = np.hypot(x[None, :] * 2, y[:, None] * 2)
    r = 1.5 - 1.38 * level
    k = np.clip((d - r + .10) / .62, 0, 1)
    out = 1 - k * k * (3 - 2 * k)
    return out if level > .001 else np.ones_like(out)


def level(shot, frac):
    a, b = (list(shot["dark"]) * 2)[:2] if isinstance(shot.get("dark"), list) else (shot.get("dark") or 0,) * 2
    return a + (b - a) * frac


def write_video(ep, timing, path, w=180, h=320):
    """Raw 8-bit grey frames, one per video frame; assemble.py scales them up and multiplies them in."""
    fps, n = timing["fps"], int(round(timing["duration"] * timing["fps"]))
    cache, last = {}, 0
    with open(path, "wb") as f:
        for i in range(n):
            t = i / fps
            while last + 1 < len(timing["shots"]) and timing["shots"][last + 1]["start"] <= t + 1e-6:
                last += 1
            s = timing["shots"][last]
            shot = ep["lines"][s["line"]]["shots"][s["shot"]]
            lv = round(level(shot, min(1, max(0, (t - s["start"]) / max(.01, s["end"] - s["start"])))), 3)
            at = tuple(shot.get("dark_at", (.5, .42)))
            if (lv, at) not in cache:
                cache = {(lv, at): (mask(lv, w, h, at) * 255).astype(np.uint8).tobytes()}
            f.write(cache[(lv, at)])
    return w, h
