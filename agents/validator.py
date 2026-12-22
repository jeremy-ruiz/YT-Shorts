"""Check an episode draft against the renderer's catalog and the series rules.

Usage: python -m agents.validator episodes/drafts/ep03.json
Returns (errors, warnings). Errors must be fixed before rendering; warnings are shown to Jeremy.
"""
import json
import re
import sys

from agents import common

WORDS_PER_SECOND = 3.0  # Chatterbox as rendered (ep09/ep10 17.12.: estimate 105 s -> real 95 s)


def camera_needs_path(shot):
    keys = shot.get("path")
    return shot.get("camera") == "path" and not (isinstance(keys, list) and len(keys) > 1
                                                 and all(len(k) >= 3 and len(k[1]) == 3 and len(k[2]) == 3 for k in keys))


def estimate_seconds(ep):
    total = 0.0
    for line in ep.get("lines", []):
        if line.get("speaker"):
            total += len(str(line.get("text", "")).split()) / WORDS_PER_SECOND + 0.12
        else:
            total += float(line.get("duration", 0.5))
    return total + float(ep.get("tail", 1.0))


def validate(ep, cat=None):
    cat = cat or common.catalog()
    cfg = common.CONFIG
    err, warn = [], []

    for key in ("id", "title", "description", "tags", "lines"):
        if key not in ep:
            err.append(f"missing top-level field '{key}'")
    if len(ep.get("title", "")) > 100:
        err.append("title is longer than 100 characters")
    custom = ep.get("custom_sets") or {}
    cat = dict(cat, sets=list(cat["sets"]) + list(custom))
    for name, spec in custom.items():
        if name in common.catalog()["sets"]:
            err.append(f"custom set '{name}' has the name of a catalog set; pick another name")
        if spec.get("kind", "room") not in ("room", "outdoor"):
            err.append(f"custom set '{name}': kind must be room or outdoor")
        pieces = spec.get("pieces", [])
        bad = sorted({p.get("type") for p in pieces if p.get("type") not in cat["piece_types"]})
        if bad:
            err.append(f"custom set '{name}': unknown piece types {bad} (allowed: {cat['piece_types']})")
        if len(pieces) < cfg.get("min_custom_pieces", 40):
            err.append(f"custom set '{name}' has only {len(pieces)} pieces; dress it with at least "
                       f"{cfg.get('min_custom_pieces', 40)} so it looks detailed and lived-in")
    if ep.get("set", "town") not in cat["sets"]:
        err.append(f"unknown episode set '{ep.get('set')}' (allowed: {cat['sets']})")
    if ep.get("time", "day") not in cat["times"]:
        err.append(f"unknown time '{ep.get('time')}'")
    if ep.get("music") and ep["music"] not in cat["music"]:
        err.append(f"unknown music '{ep['music']}' (allowed: {cat['music']})")

    speakers = set()
    lines = ep.get("lines", [])
    for line in lines:  # old-style lines carry camera/actors directly
        if "shots" not in line and ("camera" in line or "actors" in line):
            line["shots"] = [{k: line[k] for k in ("camera", "actors", "props", "sfx") if k in line}]
    for i, line in enumerate(lines):
        where = f"line {i + 1}"
        sp = line.get("speaker")
        if sp is None:
            if "duration" not in line:
                err.append(f"{where}: a silent beat needs 'duration'")
        else:
            if sp not in cat["speakers"]:
                err.append(f"{where}: speaker '{sp}' has no voice (voices: {cat['speakers']})")
            if not str(line.get("text", "")).strip():
                err.append(f"{where}: empty text")
            if sp != "Narrator":
                speakers.add(sp)
        if line.get("emotion") and line["emotion"] not in cat["emotions"]:
            err.append(f"{where}: unknown emotion '{line['emotion']}' (allowed: {cat['emotions']})")
        shots = line.get("shots") or []
        if not shots:
            err.append(f"{where}: needs at least one shot")
        for j, shot in enumerate(shots):
            w = f"{where} shot {j + 1}"
            actors = shot.get("actors", {})
            for name, a in actors.items():
                if name not in cat["characters"]:
                    err.append(f"{w}: unknown character '{name}'")
                for act in str(a.get("action", "idle")).split("+"):
                    if act not in cat["actions"]:
                        err.append(f"{w}: unknown action '{act}' for {name}")
                if a.get("face", "front") not in cat["faces"]:
                    err.append(f"{w}: unknown face '{a.get('face')}' for {name}")
            front = [(float(a.get("x", 0)), float(a.get("y", 0)), float(a.get("z", 0)), n) for n, a in actors.items()
                     if a.get("face", "front") in ("front", "back") and "walk" not in str(a.get("action"))]
            for i1, p in enumerate(front):
                for q in front[i1 + 1:]:
                    if abs(p[0] - q[0]) < 4.0 and abs(p[1] - q[1]) < 1.8 and abs(p[2] - q[2]) < 1:
                        err.append(f"{w}: {p[3]} and {q[3]} face the camera closer than 4 apart; their arms overlap "
                                   "(use x gaps of 4+, a y gap of 2+, or face them towards each other)")
            if camera_needs_path(shot):
                err.append(f"{w}: camera 'path' needs \"path\": [[time 0..1, [x, y, z], [aim x, y, z], lens], ...]")
            camera = str(shot.get("camera", "wide")).rstrip("!")
            kind, _, arg = camera.partition(":")
            if kind not in cat["cameras"]:
                err.append(f"{w}: unknown camera '{kind}'")
            elif kind in ("close", "medium", "low", "corner", "orbit") and arg not in actors:
                err.append(f"{w}: camera '{camera}' points at '{arg}', who is not in the shot")
            elif kind in ("ots", "whip"):
                pair = arg.split(">")
                if len(pair) != 2 or any(p not in actors for p in pair):
                    err.append(f"{w}: camera '{camera}' needs 'A>B' with both in the shot")
            if shot.get("time") and shot["time"] not in cat["times"]:
                err.append(f"{w}: unknown time '{shot['time']}' (allowed: {cat['times']})")
            if shot.get("grade") and shot["grade"] not in cat["grades"]:
                err.append(f"{w}: unknown grade '{shot['grade']}' (allowed: {cat['grades']})")
            if shot.get("set") and shot["set"] not in cat["sets"]:
                err.append(f"{w}: unknown set '{shot['set']}'")
            for cue in shot.get("sfx", []):
                if not isinstance(cue, list) or len(cue) not in (2, 3) or cue[0] not in cat["sfx"]:
                    err.append(f"{w}: bad sfx cue {cue} (allowed names: {cat['sfx']})")
            if shot.get("amb") and shot["amb"] not in cat["sfx"]:
                err.append(f"{w}: unknown ambience '{shot['amb']}'")
            for prop in shot.get("props", {}):
                if prop.split("#")[0] not in cat["props"]:
                    err.append(f"{w}: unknown prop '{prop}'")
            ov = shot.get("overlay")
            if ov:
                if ov.get("type") not in cat["overlays"]:
                    err.append(f"{w}: unknown overlay type '{ov.get('type')}'")
                elif ov["type"] == "notification" and not ov.get("text"):
                    err.append(f"{w}: notification overlay needs 'text'")
                elif ov["type"] == "chat" and not ov.get("messages"):
                    err.append(f"{w}: chat overlay needs 'messages'")

    if len(speakers) > cfg["max_main_characters"]:
        err.append(f"{len(speakers)} speaking characters {sorted(speakers)}; the rule is at most "
                   f"{cfg['max_main_characters']}")
    spoken = [ln for ln in lines if ln.get("speaker")]
    others = [ln for ln in spoken if ln.get("speaker") not in ("Milo", "Narrator")]
    if len(others) > 2:  # Jeremy 18.12.2026: "nur Milo erzählt, nur ganz selten sprechen andere"
        err.append(f"{len(others)} lines are spoken by others; Milo narrates the story, other characters get at "
                   f"most 2 short lines per episode (Milo retells the rest)")
    first = next((ln for ln in lines if ln.get("speaker")), None)
    if first and len(str(first.get("text", "")).split()) > 16:
        warn.append("the first spoken sentence is long; the hook should land in under 2 seconds")
    used_sets = {s.get("set", ep.get("set", "town")) for ln in lines for s in ln.get("shots") or []}
    if len(used_sets) < cfg.get("min_sets", 1):
        err.append(f"only {len(used_sets)} sets {sorted(used_sets)}; use at least {cfg['min_sets']} different "
                   "sets so the background changes during the episode")
    prev = common.previous_main_sets(ep.get("id"))
    if prev and ep.get("set") in prev:
        warn.append(f"main set '{ep.get('set')}' was also the main set of a recent episode; vary the look")
    beats = ep.get("beats") or []
    if len(beats) < 6:
        err.append("add a 'beats' list (at least 6): every visual event the narration claims, with the line where "
                   "it is said and how the set/shot shows it")
    for b in beats:
        if not isinstance(b.get("line"), int) or not 0 <= b["line"] < len(lines):
            err.append(f"beat {b}: 'line' must be a line index")
    n_lines = len(lines)
    # Jeremy 17.12. evening: every episode opens on the whole town from far away
    first = next((ln for ln in lines if ln.get("shots")), None)
    if first and first["shots"][0].get("camera", "").rstrip("!").split(":")[0] != "establish":
        err.append("the first shot must be camera 'establish' (the town from far away)")
    # Jeremy 17.12.: the twist at the end must be shocking, not "there's another one"
    tw = ep.get("twist") or {}
    if not tw:
        err.append("add a 'twist': {'believed': what the viewer thought, 'truth': what is really going on, "
                   "'reveal_line': index, 'clue_lines': [indexes in the first third], 'image': what we SEE at the reveal}")
    else:
        for k in ("believed", "truth", "image", "camera_idea"):
            if not str(tw.get(k, "")).strip():
                err.append(f"twist: '{k}' is missing")
        rl = tw.get("reveal_line")
        if not isinstance(rl, int) or not 0 <= rl < n_lines:
            err.append("twist: 'reveal_line' must be a line index")
        elif rl < n_lines * 0.8:
            err.append(f"twist: reveal_line {rl} comes too early (must be in the last 20 % of {n_lines} lines)")
        cl = [c for c in tw.get("clue_lines") or [] if isinstance(c, int)]
        if not any(0 < c <= n_lines / 3 for c in cl):
            err.append("twist: needs at least one clue line in the first third, so a rewatch reveals it")
        weak = re.compile(r"another one|one more|it moved|it's still|still out there|behind me\W*$", re.I)
        if weak.search(str(tw.get("truth", ""))):
            err.append("twist: 'truth' reads like a weak 'there's another one / it moved' ending; flip the story instead")
    for sname, sspec in (ep.get("custom_sets") or {}).items():
        for p in sspec.get("pieces", []):
            for k in p.get("keys", []) or []:
                if not isinstance(k.get("line"), int) or not 0 <= k["line"] < n_lines:
                    err.append(f"custom set '{sname}': key {k} needs a valid 'line'")
            sh = p.get("show")
            if sh and any(v is not None and not (isinstance(v, int) and 0 <= v < n_lines) for v in list(sh)[:2]):
                err.append(f"custom set '{sname}': show {sh} needs line indexes")
    secs = estimate_seconds(ep)
    lo, hi = cfg["target_seconds"]
    if secs < lo:  # Jeremy wants ~2 minutes; short episodes must get more story, not be accepted
        err.append(f"estimated length {secs:.0f} s is below {lo} s: add story lines")
    elif secs > hi:
        warn.append(f"estimated length {secs:.0f} s is above {hi} s")
    last = next((ln for ln in reversed(lines) if ln.get("speaker")), None)
    if last and not re.search(r"\?|!|\.\.\.|…", str(last.get("text", ""))):
        warn.append("the last spoken line does not read like a cliffhanger")
    return err, warn


if __name__ == "__main__":
    e, w = validate(json.load(open(sys.argv[1])))
    print("\n".join(["ERROR " + x for x in e] + ["WARN  " + x for x in w]) or "ok")
    sys.exit(1 if e else 0)
