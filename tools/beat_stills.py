"""Render one low-res still per story beat, so a session can check that what the narration says is on screen.

Usage: python tools/beat_stills.py episodes/drafts/ep12.json out_dir [--all] [--res=45 --samples=8]
Needs bpy (pip install bpy==5.3.1 on Python 3.13). Every line gets a fake 2.4 s slot; for each beat in the
episode's "beats" list (or, with --all, for every shot) the still is taken at 80 % of that line (after "keys" moves have happened).
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ep_path, out = sys.argv[1], sys.argv[2]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[3:] if a.startswith("--") and "=" in a)
    ep = json.load(open(ep_path))
    slot, fps = 2.4, 24
    shots, lines, t = [], [], 0.0
    for i, ln in enumerate(ep["lines"]):
        n = len(ln.get("shots") or [1])
        for k in range(n):
            shots.append({"start": t + slot * k / n, "end": t + slot * (k + 1) / n, "line": i, "shot": k})
        lines.append({"speaker": ln.get("speaker"), "start": t, "end": t + slot, "speech_end": t + slot * 0.9})
        t += slot
    os.makedirs(out, exist_ok=True)
    timing = os.path.join(out, "timing.json")
    json.dump({"fps": fps, "duration": t, "shots": shots, "lines": lines}, open(timing, "w"))
    beats = ep.get("beats") or [{"line": i} for i in range(0, len(ep["lines"]), 4)]
    if "--all" in sys.argv:   # every single shot, not only the beats
        todo = [(s, f"shot {s['shot'] + 1}") for s in shots]
    else:
        todo = [({"line": b["line"], "start": b["line"] * slot, "end": (b["line"] + 1) * slot}, b.get("event", "")) for b in beats]
    todo = [(int((s["start"] + (s["end"] - s["start"]) * 0.8) * fps) + 1, s["line"], what) for s, what in todo]
    frames = sorted({f for f, _, _ in todo})
    env = dict(os.environ, BH_RES=opts.get("res", "45"), BH_SAMPLES=opts.get("samples", "8"))
    n = min(len(frames), max(1, (os.cpu_count() or 2) - 1))
    jobs = [subprocess.Popen([sys.executable, os.path.join(HERE, "..", "pipeline", "render.py"), ep_path, timing, out,
                              "--stills=" + ",".join(map(str, frames[k::n]))], env=env, stdout=subprocess.PIPE, text=True) for k in range(n)]
    warnings = set()
    for j in jobs:
        warnings |= {ln for ln in j.communicate()[0].splitlines() if ln.startswith("WARN")}
    if any(j.returncode for j in jobs):
        sys.exit("render failed (see the error above)")
    for f, line, what in todo:
        print(f"line index {line:2d}  {os.path.join(out, f'still_{f:04d}.jpg')}  {what}")
    sys.path.insert(0, os.path.join(HERE, "..", "pipeline"))
    import darkness
    if darkness.used(ep):   # the black edge is added by assemble.py: show it here as well
        import numpy as np
        from PIL import Image
        for f in frames:
            s = next(q for q in reversed(shots) if q["start"] * fps + 1 <= f)
            shot = ep["lines"][s["line"]]["shots"][s["shot"]]
            if shot.get("dark"):
                p = os.path.join(out, f"still_{f:04d}.jpg")
                a = np.asarray(Image.open(p).convert("RGB"))
                k = darkness.mask(darkness.level(shot, .8), a.shape[1], a.shape[0], tuple(shot.get("dark_at", (.5, .42))))
                Image.fromarray((a * k[..., None]).astype(np.uint8)).save(p, quality=90)
    from PIL import Image   # contact sheets: 12 stills each, in story order
    for k in range(0, len(frames), 12):
        ims = [Image.open(os.path.join(out, f"still_{f:04d}.jpg")) for f in frames[k:k + 12]]
        w, h = ims[0].size
        sheet = Image.new("RGB", (w * 6, h * ((len(ims) + 5) // 6)))
        for i, im in enumerate(ims):
            sheet.paste(im, (w * (i % 6), h * (i // 6)))
        sheet.save(os.path.join(out, f"sheet_{k // 12 + 1}.jpg"), quality=88)
        print("contact sheet", os.path.join(out, f"sheet_{k // 12 + 1}.jpg"))
    # the renderer found somebody floating, standing in furniture or hidden behind something: fix every one
    print("\n".join(sorted(warnings)) or "no placement warnings")


if __name__ == "__main__":
    main()
