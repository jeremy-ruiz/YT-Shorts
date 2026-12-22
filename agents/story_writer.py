"""Story writer: a new episode in two separate steps (Jeremy, 22.12.2026: the story must not depend on the building kit).

Step 1, the story. The writer sees the story rules, the trend report and past titles, but nothing about what exists:
  python -m agents.story_writer --story-brief [--idea 2] [--id ..] [--feedback ..]  -> print the job for a Claude session
  python -m agents.story_writer --story-save story.json [--id ..]   -> check it, save episodes/stories/epXX.json

Step 2, the staging. Only now the kit is compared with what the story needs; missing things are built:
  python -m agents.story_writer --brief --id epXX [--feedback ..]   -> print the job (story + catalog of what exists)
  python -m agents.story_writer --save draft.json --id epXX         -> check it against story and renderer, save the draft

  python -m agents.story_writer [--id ..] [--idea ..] [--feedback ..]   -> both steps with the API (needs ANTHROPIC_API_KEY)
Without --id the next free id is used. The save commands exit 1 and print the errors if something is wrong.
"""
import argparse
import json
import os
import sys

from agents import common, validator

EXAMPLE = os.environ.get("BH_EXAMPLE_EPISODE", "ep01")  # the newest episode Jeremy approved
STORIES = os.path.join(common.ROOT, "episodes", "stories")
DRAFTS = os.path.join(common.ROOT, "episodes", "drafts")


def system_prompt(step):
    return "\n\n".join([
        common.prompt({"story": "story", "stage": "story_writer"}[step])
        .replace("{WORDS}", "%d–%d" % validator.word_range()),
        "# Director brief\n" + common.read("prompts", "director.md"),
        "# Dialogue rules\n" + common.read("prompts", "dialogue.md"),
    ])


def load(folder, ep_id):
    path = os.path.join(folder, ep_id + ".json")
    return json.load(open(path)) if os.path.exists(path) else None


def dump(folder, ep_id, data):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, ep_id + ".json")
    json.dump(data, open(path, "w"), ensure_ascii=False, indent=1)
    return path


# ---------------------------------------------------------------- step 1: the story, without any catalog
def story_job(cat, ep_id, idea=None, feedback=None):
    trends = load(os.path.join(common.ROOT, "data", "trends"), "latest") or {}
    trends.pop("top_videos", None)
    example = [ln["text"] for ln in json.loads(common.read("episodes", EXAMPLE + ".json"))["lines"] if ln.get("speaker")]
    out = (f"## Voices\nCan speak: {cat['speakers']}. Emotions for the voice: {cat['emotions']}\n\n"
           "## Spoken text of an approved episode (for rhythm and tone only, not for places or plot)\n" + "\n".join(example)
           + f"\n\n## Trend report\n```json\n{json.dumps(trends, ensure_ascii=False, indent=0)}\n```\n\n"
           f"## Past titles (do not repeat these stories)\n{json.dumps(common.past_titles(), ensure_ascii=False)}\n\n"
           f"# YOUR JOB\n\nWrite the story of episode `{ep_id}`.")
    out += (f" Use idea #{idea} from the trend report." if idea else
            " Pick the strongest idea from the trend report, or a better original one that uses its patterns.")
    previous = load(STORIES, ep_id) or load(DRAFTS, ep_id)
    if feedback and previous:
        spoken = {"title": previous.get("title"), "lines": [ln.get("text") for ln in previous["lines"] if ln.get("speaker")],
                  "twist": previous.get("twist"), "needs": previous.get("needs")}
        out += (f"\n\nThis is a rewrite. Jeremy's feedback: {feedback}\n\nPrevious story:\n```json\n"
                f"{json.dumps(spoken, ensure_ascii=False)}\n```")
    return out


# ---------------------------------------------------------------- step 2: compare with the kit, build, stage
def stage_job(cat, ep_id, story, feedback=None):
    out = (f"## The story (fixed)\n```json\n{json.dumps(story, ensure_ascii=False, indent=0)}\n```\n\n"
           "## What already exists (use what truly fits the story, build the rest)\n"
           f"```json\n{json.dumps(cat, indent=0)}\n```\n\n"
           f"## Example of the JSON format ({EXAMPLE}; format only)\n```json\n{common.read('episodes', EXAMPLE + '.json')}\n```\n\n"
           f"# YOUR JOB\n\nStage the story as episode `{ep_id}`. Start with `kit_check`: one entry for each of these needs: "
           f"{json.dumps(validator.story_needs(story), ensure_ascii=False)}.")
    previous = load(DRAFTS, ep_id)
    if feedback and previous:
        out += (f"\n\nThis is a rewrite. Jeremy's feedback: {feedback}\n\nPrevious draft:\n```json\n"
                f"{json.dumps(previous, ensure_ascii=False)}\n```")
    return out


def check_draft(ep, cat, story):
    errors, warnings = validator.validate(ep, cat)
    return errors + validator.check_against_story(ep, story), warnings


def loop(step, job, check):
    """Ask Claude, check the reply, send the errors back, at most three times."""
    messages = [{"role": "user", "content": job}]
    for attempt in range(3):
        text, content = common.ask(system_prompt(step), messages)
        try:
            data = common.extract_json(text)
        except ValueError as e:
            errors, warnings = [f"reply was not valid JSON: {e}"], []
        else:
            errors, warnings = check(data)
            if not errors:
                return data, warnings
        print(f"[story_writer] {step} attempt {attempt + 1}: {len(errors)} errors", file=sys.stderr)
        messages += [{"role": "assistant", "content": content},
                     {"role": "user", "content": "Fix these problems and reply with the whole corrected JSON:\n- " + "\n- ".join(errors)}]
    raise RuntimeError(f"story writer could not produce a valid {step}:\n" + "\n".join(errors))


def write(ep_id, idea=None, feedback=None):
    cat = common.catalog()
    story, _ = loop("story", story_job(cat, ep_id, idea, feedback), lambda st: (validator.validate_story(st, cat), []))
    dump(STORIES, ep_id, story)
    # an API call cannot model new pieces in Python; it builds with custom sets, custom characters and existing piece types
    return loop("stage", stage_job(cat, ep_id, story, feedback), lambda ep: check_draft(ep.update(id=ep_id) or ep, cat, story))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id")
    ap.add_argument("--idea", type=int)
    ap.add_argument("--feedback")
    ap.add_argument("--story-brief", action="store_true")
    ap.add_argument("--story-save")
    ap.add_argument("--brief", action="store_true")
    ap.add_argument("--save")
    a = ap.parse_args()
    ep_id = a.id or common.next_episode_id()
    cat = common.catalog()

    def refuse(what, errors, again):
        print(f"{what} - fix these and run {again} again:\n- " + "\n- ".join(errors))
        sys.exit(1)
    if a.story_brief:
        print(common.brief(system_prompt("story"), story_job(cat, ep_id, a.idea, a.feedback)
                           + "\n\nWrite the JSON to a file, then save it with "
                             f"`python -m agents.story_writer --story-save <file> --id {ep_id}`."))
        return
    if a.story_save:
        story = common.extract_json(open(a.story_save).read())
        errors = validator.validate_story(story, cat)
        if errors:
            refuse("STORY NOT SAVED", errors, "--story-save")
        print(dump(STORIES, ep_id, story))
        return
    if a.brief or a.save:
        story = load(STORIES, ep_id)
        if not story:
            sys.exit(f"There is no story for {ep_id} yet. The story comes first, without the kit: --story-brief, then --story-save.")
    if a.brief:
        print(common.brief(system_prompt("stage"), stage_job(cat, ep_id, story, a.feedback)
                           + "\n\nWrite the JSON to a file, then check it with "
                             f"`python -m agents.story_writer --save <file> --id {ep_id}`."))
        return
    if a.save:
        ep = common.extract_json(open(a.save).read())
        ep["id"] = ep_id
        errors, warnings = check_draft(ep, cat, story)
        if errors:
            refuse("NOT SAVED", errors, "--save")
    else:
        ep, warnings = write(ep_id, a.idea, a.feedback)
    ep["review_warnings"] = warnings
    print(dump(DRAFTS, ep_id, ep))


if __name__ == "__main__":
    main()
