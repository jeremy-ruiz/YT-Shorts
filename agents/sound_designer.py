"""Sound designer: music style, music stop, sound effects and voice emotion for a draft.

Usage:
  python -m agents.sound_designer DRAFT                  plan with the Claude API and apply (edits DRAFT in place)
  python -m agents.sound_designer --brief DRAFT          print the full job for a Claude session
  python -m agents.sound_designer --apply PLAN.json DRAFT   apply a plan written by a Claude session
Only the first mode needs ANTHROPIC_API_KEY.
"""
import json
import os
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
                shots[j]["sfx"] = [c for c in s["sfx"] if isinstance(c, list) and len(c) in (2, 3) and c[0] in cat["sfx"]]
            if s.get("music_stop") and not stop_set:
                for ln in ep["lines"]:  # only one music stop per episode
                    for sh in ln.get("shots", []):
                        sh.pop("music", None)
                shots[j]["music"] = "stop"
                stop_set = True
    ep["sound_notes"] = plan.get("notes", "")
    return ep


def user_message(ep, cat):
    brief = {k: v for k, v in ep.items() if k not in ("review_warnings",)}
    return (f"Catalog:\n```json\n{json.dumps({k: cat[k] for k in ('music', 'sfx', 'emotions')})}\n```\n\n"
            f"Episode:\n```json\n{json.dumps(brief, ensure_ascii=False)}\n```")


def main():
    args = sys.argv[1:]
    path = args[-1]
    ep = json.load(open(path))
    cat = common.catalog()
    if args[0] == "--brief":
        print(common.brief(common.prompt("sound_designer"), user_message(ep, cat)
                           + f"\n\nWrite the plan JSON to a file, then run "
                             f"`python -m agents.sound_designer --apply <file> {os.path.relpath(path, common.ROOT)}`."))
        return
    if args[0] == "--apply":
        plan = common.extract_json(open(args[1]).read())
    else:
        text, _ = common.ask(common.prompt("sound_designer"), [{"role": "user", "content": user_message(ep, cat)}],
                             max_tokens=32000)
        plan = common.extract_json(text)
    ep = apply(ep, plan, cat)
    errors, warnings = validator.validate(ep, cat)
    if errors:
        raise RuntimeError("sound pass broke the episode:\n" + "\n".join(errors))
    ep["review_warnings"] = warnings
    json.dump(ep, open(path, "w"), ensure_ascii=False, indent=1)
    print(path)


if __name__ == "__main__":
    main()
