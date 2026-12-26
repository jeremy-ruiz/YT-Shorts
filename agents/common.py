"""Shared helpers for the Brickhollow agents: paths, Claude calls, the render catalog.

Every agent is one specialised step of the pipeline with its own prompt in prompts/agents/:

    trend_scout     -> data/trends/<date>.json      what is working in Roblox-style story Shorts right now
    story_writer    -> episodes/stories/epXX.json   step 1: the story, written without knowing what exists
                    -> episodes/drafts/epXX.json    step 2: script + shots; missing things are built for the story
    sound_designer  -> same draft, with music, sound effects and voice emotion
    validator       -> checks a draft against what the renderer can actually do
    publish/*       -> one uploader per platform (YouTube, Instagram, Facebook, TikTok)

The catalog (characters, voices, cameras, actions, sets, sounds) is read from the pipeline code itself. It is only
used in step 2, to see what can be reused; the story in step 1 never sees it.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PIPE = os.path.join(ROOT, "pipeline")
PROMPTS = os.path.join(ROOT, "prompts")
CONFIG = json.load(open(os.path.join(os.path.dirname(__file__), "config.json")))

MODEL = os.environ.get("CLAUDE_MODEL") or CONFIG["claude_model"]
EFFORT = os.environ.get("CLAUDE_EFFORT") or CONFIG["claude_effort"]


def read(*parts):
    return open(os.path.join(ROOT, *parts), encoding="utf-8").read()


def prompt(name):
    return read("prompts", "agents", name + ".md")


# ---------------------------------------------------------------- Claude

def ask(system, messages, max_tokens=64000):
    """One Claude turn. Returns (text, assistant_content) so callers can continue the conversation."""
    import anthropic

    client = anthropic.Anthropic()
    kwargs = dict(
        model=MODEL,
        max_tokens=max_tokens,
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=messages,
        thinking={"type": "adaptive"},
        output_config={"effort": EFFORT},
    )
    if MODEL in ("claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-2"):
        # on a safety decline the API re-runs the request on a fallback model inside the same call
        kwargs.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        stream = client.beta.messages.stream(**kwargs)
    else:
        stream = client.messages.stream(**kwargs)
    with stream as s:
        msg = s.get_final_message()
    if msg.stop_reason == "refusal":
        raise RuntimeError(f"Claude declined the request: {msg.stop_details}")
    if msg.stop_reason == "max_tokens":
        raise RuntimeError("Claude's answer was cut off (max_tokens)")
    u = msg.usage
    print(f"[claude] {MODEL} in={u.input_tokens} cache_read={u.cache_read_input_tokens} out={u.output_tokens}",
          file=sys.stderr)
    text = "".join(b.text for b in msg.content if b.type == "text")
    return text, msg.content


def brief(system, user):
    """The whole job for one agent as one text, for a Claude session that does the work itself."""
    return f"# ROLE AND RULES\n\n{system}\n\n# TASK INPUT\n\n{user}\n"


def extract_json(text):
    """The first complete JSON object in a reply (inside ```json fences or bare)."""
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if m:
        return json.loads(m.group(1))
    start = text.find("{")
    if start < 0:
        raise ValueError("no JSON object in the reply")
    obj, _ = json.JSONDecoder().raw_decode(text[start:])
    return obj


# ---------------------------------------------------------------- catalog of what the renderer supports

def catalog():
    render = read("pipeline", "render.py")
    sets_src = read("pipeline", "sets.py")
    sfx_src = read("pipeline", "sfx.py")
    chars_src = read("pipeline", "characters.py")
    voices = json.load(open(os.path.join(PIPE, "voices.json")))
    engine = voices.get("engine", "chatterbox")

    pose = render[render.index("def pose("):render.index("def all_fcurves(")]
    actions = set(re.findall(r'"(\w+)" in acts', pose))
    for group in re.findall(r"acts & \{([^}]*)\}", pose):
        actions |= set(re.findall(r'"(\w+)"', group))
    actions |= {"idle", "talk"}

    cam = render[render.index("def camera_path("):render.index("def main(")]
    cameras = set(re.findall(r'kind == "(\w+)"', cam))
    for group in re.findall(r"kind in \(([^)]*)\)", cam):
        cameras |= set(re.findall(r'"(\w+)"', group))
    cameras.add("wide")

    offsets = re.search(r"SET_OFFSET = \{([^}]*)\}", sets_src).group(1)
    sets = re.findall(r'"(\w+)"\s*:', offsets)
    effects = re.findall(r'"(\w+)"\s*:\s*_\w+', re.search(r"EFFECTS = \{([^}]*)\}", sfx_src, re.S).group(1))
    music = re.findall(r'style == "(\w+)"', sfx_src)
    try:
        effects += [l.split("\t")[0] for l in read("sfx", "import.tsv").splitlines() if l.strip()]
    except Exception:
        pass
    chars = re.findall(r'^    "(\w+)": \{', chars_src[chars_src.index("CHARACTERS"):], re.M)
    chars += re.findall(r'^CHARACTERS\["(\w+)"\] =', chars_src, re.M)
    props = re.findall(r'name == "(\w+)"', sets_src[sets_src.index("def build_prop("):])

    sys.path.insert(0, PIPE)
    import episode  # noqa: E402
    return {
        "speakers": sorted(voices.get(engine, {}).keys()),
        "characters": chars,
        "extras": [c for c in chars if c.startswith("Student") or c == "Stranger"],
        "cameras": sorted(cameras),
        "actions": sorted(actions),
        "faces": ["front", "left", "right", "full_left", "full_right", "away"],
        "sets": sets,
        "times": ["day", "sunset", "dusk", "night", "abyss", "void", "fog", "eclipse", "lostrain", "deepsea", "underwater"],
        "floor_patterns": ["tiles", "planks", "checker", "stone"],
        "set_moods": {"rooftop": "night", "neon_street": "night", "forest": "night", "beach": "sunset",
                      "snow_town": "night", "town/park": "episode time; a shot may set 'time'"},
        "piece_types": re.findall(r'"(\w+)"', re.search(r"PIECE_TYPES = \[([^\]]*)\]", sets_src, re.S).group(1)),
        "grades": ["camcorder", "flashback", "noir", "dream", "cold", "warm"],
        "sfx": effects,
        "music": music,
        "props": props,
        "overlays": ["notification", "chat"],
        "emotions": sorted(episode.EMOTIONS),
    }


def previous_main_sets(ep_id=None, n=3):
    """Main sets of the n newest other episodes, so a new one can look different."""
    found = []
    for d in ("episodes", os.path.join("episodes", "drafts")):
        p = os.path.join(ROOT, d)
        for f in os.listdir(p) if os.path.isdir(p) else []:
            m = re.fullmatch(r"ep(\d+)\.json", f)
            if m and f[:-5] != ep_id:
                try:
                    found.append((int(m.group(1)), json.load(open(os.path.join(p, f))).get("set")))
                except ValueError:
                    pass
    return {s for _, s in sorted(found)[-n:]}


def past_titles():
    out = []
    for d in ("episodes", os.path.join("episodes", "drafts"), os.path.join("episodes", "stories")):
        p = os.path.join(ROOT, d)
        for f in sorted(os.listdir(p)) if os.path.isdir(p) else []:
            if f.endswith(".json") and not f.startswith("archive"):
                try:
                    out.append(json.load(open(os.path.join(p, f))).get("title", ""))
                except ValueError:
                    pass
    return list(dict.fromkeys(t for t in out if t))


def next_episode_id():
    nums = []
    for d in ("episodes", os.path.join("episodes", "drafts"), os.path.join("episodes", "stories")):
        p = os.path.join(ROOT, d)
        for f in os.listdir(p) if os.path.isdir(p) else []:
            m = re.fullmatch(r"ep(\d+)\.json", f)
            if m:
                nums.append(int(m.group(1)))
    return f"ep{max(nums, default=0) + 1:02d}"
