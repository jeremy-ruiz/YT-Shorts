"""Sound designer: music style, music stop, sound effects and voice emotion for a draft.

Usage: python -m agents.sound_designer episodes/drafts/ep03.json   (edits the file in place)
Needs ANTHROPIC_API_KEY.
"""
import json
import sys

from agents import common, validator


def apply(ep, plan, cat):
    if plan.get("music") in cat["music"]:
        ep["music"] = plan["music"]
    stop_set = False
    for entry in plan.get("lines", []):
        i = int(entry.get("line", 0)) - 1
        if not 0 <= i < len(ep["lines"]):
            continue
        line = ep["lines"][i]
        if line.get("speaker") and entry.get("emotion") in cat["emotions"]:
            line["emotion"] = entry["emotion"]
        for s in entry.get("shots", []):
            j = int(s.get("shot", 0)) - 1
            shots = line.get("shots", [])
            if not 0 <= j < len(shots):
                continue
            if "sfx" in s:
                shots[j]["sfx"] = [c for c in s["sfx"] if isinstance(c, list) and len(c) == 2 and c[0] in cat["sfx"]]
            if s.get("music_stop") and not stop_set:
                for ln in ep["lines"]:  # only one music stop per episode
                    for sh in ln.get("shots", []):
                        sh.pop("music", None)
                shots[j]["music"] = "stop"
                stop_set = True
    ep["sound_notes"] = plan.get("notes", "")
    return ep


def main():
    path = sys.argv[1]
    ep = json.load(open(path))
    cat = common.catalog()
    brief = {k: v for k, v in ep.items() if k not in ("review_warnings",)}
    text, _ = common.ask(common.prompt("sound_designer"), [{
        "role": "user",
        "content": f"Catalog:\n```json\n{json.dumps({k: cat[k] for k in ('music', 'sfx', 'emotions')})}\n```\n\n"
                   f"Episode:\n```json\n{json.dumps(brief, ensure_ascii=False)}\n```",
    }], max_tokens=32000)
    ep = apply(ep, common.extract_json(text), cat)
    errors, warnings = validator.validate(ep, cat)
    if errors:
        raise RuntimeError("sound pass broke the episode:\n" + "\n".join(errors))
    ep["review_warnings"] = warnings
    json.dump(ep, open(path, "w"), ensure_ascii=False, indent=1)
    print(path)


if __name__ == "__main__":
    main()
