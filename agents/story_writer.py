"""Story writer: a new episode draft from the trend report and the series rules.

Usage:
  python -m agents.story_writer                      -> next free id, writes episodes/drafts/epXX.json
  python -m agents.story_writer --id ep05 --feedback "make the twist darker"   -> rewrite an existing draft
  python -m agents.story_writer --idea 2             -> use idea #2 of the trend report (default: let Claude pick)
Prints the draft path. Needs ANTHROPIC_API_KEY.
"""
import argparse
import json
import os
import sys

from agents import common, validator

EXAMPLE = os.environ.get("BH_EXAMPLE_EPISODE", "ep01")  # the newest episode Jeremy approved


def system_prompt():
    return "\n\n".join([
        common.prompt("story_writer"),
        "# Director brief\n" + common.read("prompts", "director.md"),
        "# Dialogue rules\n" + common.read("prompts", "dialogue.md"),
    ])


def context(cat):
    trends_path = os.path.join(common.ROOT, "data", "trends", "latest.json")
    trends = json.load(open(trends_path)) if os.path.exists(trends_path) else {}
    trends.pop("top_videos", None)
    example = common.read("episodes", EXAMPLE + ".json")
    return (
        f"## Catalog (only these are possible)\n```json\n{json.dumps(cat, indent=0)}\n```\n\n"
        f"## Example episode Jeremy approved ({EXAMPLE})\n```json\n{example}\n```\n\n"
        f"## Trend report\n```json\n{json.dumps(trends, ensure_ascii=False, indent=0)}\n```\n\n"
        f"## Past titles (do not repeat these stories)\n{json.dumps(common.past_titles(), ensure_ascii=False)}"
    )


def write(ep_id, idea=None, feedback=None, previous=None):
    cat = common.catalog()
    ask = f"Write episode `{ep_id}`."
    if idea:
        ask += f" Use idea #{idea} from the trend report."
    else:
        ask += " Pick the strongest idea from the trend report, or a better original one that uses its patterns."
    if previous:
        ask += (f"\n\nThis is a rewrite. Jeremy's feedback: {feedback}\n\nPrevious draft:\n```json\n"
                f"{json.dumps(previous, ensure_ascii=False)}\n```")
    messages = [{"role": "user", "content": [
        {"type": "text", "text": context(cat), "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": ask},
    ]}]
    for attempt in range(3):
        text, content = common.ask(system_prompt(), messages)
        try:
            ep = common.extract_json(text)
        except ValueError as e:
            errors, warnings = [f"reply was not valid JSON: {e}"], []
        else:
            ep["id"] = ep_id
            errors, warnings = validator.validate(ep, cat)
            if not errors:
                return ep, warnings
        print(f"[story_writer] attempt {attempt + 1}: {len(errors)} errors", file=sys.stderr)
        messages += [{"role": "assistant", "content": content},
                     {"role": "user", "content": "The pipeline cannot render this yet. Fix these problems and "
                                                 "reply with the whole corrected JSON:\n- " + "\n- ".join(errors)}]
    raise RuntimeError("story writer could not produce a valid episode:\n" + "\n".join(errors))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id")
    ap.add_argument("--idea", type=int)
    ap.add_argument("--feedback")
    a = ap.parse_args()
    ep_id = a.id or common.next_episode_id()
    path = os.path.join(common.ROOT, "episodes", "drafts", ep_id + ".json")
    previous = json.load(open(path)) if a.feedback and os.path.exists(path) else None
    ep, warnings = write(ep_id, a.idea, a.feedback, previous)
    ep["review_warnings"] = warnings
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(ep, open(path, "w"), ensure_ascii=False, indent=1)
    print(path)


if __name__ == "__main__":
    main()
