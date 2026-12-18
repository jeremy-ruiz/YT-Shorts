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


def overlay_hold(spec):
    """Seconds an overlay must stay readable: 2.5 s plus 0.3 s per word."""
    if "hold" in spec:
        return float(spec["hold"])
    words = len(str(spec.get("text", "")).split()) + len(str(spec.get("sub", "")).split())
    for m in spec.get("messages", []):
        words += len(str(m[-1]).split())
    return 2.5 + 0.3 * words


def overlay_need(line):
    """Minimum length of a line in seconds so its overlays can be read (0 if none)."""
    need, shots = 0.0, line.get("shots", [])
    total_w = sum(s.get("weight", 1) for s in shots) or 1
    acc = 0.0
    for s in shots:
        w = s.get("weight", 1)
        spec = s.get("overlay")
        if spec and not spec.get("flow"):
            # "flow" overlays stay up over the following lines instead of pausing the story.
            # the overlay shot gets w/total_w of the line; scale so that share fits the hold
            need = max(need, (spec.get("at", 0.0) + overlay_hold(spec)) * total_w / w)
        acc += w
    return need


# How strongly a line is acted: (exaggeration, cfg_weight) for Chatterbox.
# Higher exaggeration = more emotion; lower cfg_weight = slower, more dramatic delivery.
EMOTIONS = {  # 17.12.2026 Jeremy: "more emphasis" (twice) -> acted strongly, a bit slower; hook gets extra in tts.py
    "calm": (0.75, 0.38), "whisper": (0.55, 0.38), "sad": (0.65, 0.33), "nervous": (0.9, 0.32),
    "excited": (1.15, 0.26), "angry": (1.25, 0.26), "shocked": (1.1, 0.28), "laugh": (1.15, 0.26),
    # storytelling narration: lively, rising/falling melody; creepy: slow, low, leaning in
    # 18.12.2026 Jeremy: plain telling lines were overdone -> story is natural, creepy/mysterious only a bit coloured
    "story": (0.55, 0.45), "creepy": (0.7, 0.3), "mysterious": (0.62, 0.36),
}


def emotion(line):
    """The line's emotion: set by hand with "emotion", otherwise guessed from ! ? and CAPS."""
    if line.get("emotion"):
        return line["emotion"]
    text = line.get("text", "")
    caps = any(emphasised(w) for w in text.split())
    if "!" in text and caps:
        return "angry"
    if "!" in text or caps:
        return "excited"
    if "?" in text:
        return "shocked" if len(text.split()) <= 4 else "nervous"
    return "story"
