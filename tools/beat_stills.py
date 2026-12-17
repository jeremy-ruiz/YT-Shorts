"""Render one low-res still per story beat, so a session can check that what the narration says is on screen.

Usage: python tools/beat_stills.py episodes/drafts/ep12.json out_dir [--res=40 --samples=8]
Needs bpy (pip install bpy==5.3.1 on Python 3.13). Every line gets a fake 2.4 s slot; for each beat in the
episode's "beats" list the still is taken at 80 % of that line (after "keys" moves have happened).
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
    frames = sorted({int((b["line"] + 0.8) * slot * fps) + 1 for b in beats})
    env = dict(os.environ, BH_RES=opts.get("res", "40"), BH_SAMPLES=opts.get("samples", "8"))
    subprocess.run([sys.executable, os.path.join(HERE, "..", "pipeline", "render.py"), ep_path, timing, out,
                    "--stills=" + ",".join(map(str, frames))], check=True, env=env)
    for b in beats:
        f = int((b["line"] + 0.8) * slot * fps) + 1
        print(f"line {b['line']:2d}  {os.path.join(out, f'still_{f:04d}.jpg')}  {b.get('event', '')}")


if __name__ == "__main__":
    main()
