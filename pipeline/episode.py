"""Episode file helpers shared by tts.py, render.py and assemble.py.

An episode is a list of voice lines. Each line has one or more shots that split the line's duration.
A line with "speaker": null is a silent beat with a fixed "duration" (seconds).
Old-style lines with "camera"/"actors" directly on the line are treated as a single shot.

Line text marks emphasis with CAPS (e.g. "the second you LIE"): captions highlight those words,
the voice reads them in normal case.
"""
import json
import re

SHOT_KEYS = ("camera", "actors", "props", "sfx", "grade")


def load(path):
    ep = json.load(open(path))
    for line in ep["lines"]:
        if "shots" not in line:
            line["shots"] = [{k: line[k] for k in SHOT_KEYS if k in line}]
        for shot in line["shots"]:
            shot.setdefault("weight", 1.0)
            shot.setdefault("actors", {})
            shot.setdefault("props", {})
            shot.setdefault("sfx", [])
    return ep


def spoken(text):
    """Text as the voice should read it: CAPS emphasis back to normal case."""
    def fix(m):
        w = m.group(0)
        return w if w in ("I", "OK") or len(w) == 1 else w.lower()
    return re.sub(r"\b[A-Z][A-Z']+\b", fix, text).replace("…", "...")


def emphasised(word):
    core = re.sub(r"[^A-Za-z']", "", word)
    return len(core) > 1 and core.isupper()


def shot_times(timing):
    """Flatten timing.json into a list of (start, end, line_index, shot_index)."""
    return [(s["start"], s["end"], s["line"], s["shot"]) for s in timing["shots"]]
