"""Turn an episode draft into a short, readable script for Jeremy's approval (Markdown, for a GitHub issue).

Usage: python -m agents.review --batch ep05 ep06 ep07 [--trends data/trends/latest.json] > body.md
"""
import argparse
import json
import os

from agents import common, validator

HELP = """
---
🎬 Die Videos werden nacheinander gerendert (je ca. 30 Min.) und erscheinen hier als Kommentare.
Wenn alle fertig sind, antwortest du (auch aus der GitHub-App am Handy):
- `/ok 1`, `/ok 2` oder `/ok 3` – diese Folge sofort auf allen Plattformen posten, die anderen kommen ins Archiv
- `/nochmal 2 <was anders sein soll>` – Folge 2 neu schreiben und neu rendern
- `/stop` – keine posten, alle fertigen kommen ins Archiv
"""


def script_md(ep, heading="##"):
    out = [f"{heading} {ep.get('title', '')}", "",
           f"*Thumbnail-Text:* **{ep.get('thumbnail_text', '')}**  ·  *Musik:* {ep.get('music', '-')}  ·  "
           f"*Länge ca.* {validator.estimate_seconds(ep):.0f} s", ""]
    for line in ep.get("lines", []):
        texts = []
        for shot in line.get("shots", []):
            ov = shot.get("overlay")
            if ov and ov.get("type") == "notification":
                texts.append(f"📱 *{ov.get('app', '')}:* „{ov.get('text', '')}“")
            elif ov and ov.get("type") == "chat":
                texts += [f"💬 *{m[0]}:* „{m[-1]}“" for m in ov.get("messages", [])]
        if line.get("speaker"):
            emo = f" _({line['emotion']})_" if line.get("emotion") else ""
            out.append(f"**{line['speaker']}**{emo}: {line.get('text', '')}")
        else:
            out.append(f"_(Pause {line.get('duration', 0)} s)_")
        out += [f"> {t}" for t in texts]
    out += ["", f"*Beschreibung:* {ep.get('description', '')}"]
    if ep.get("sound_notes"):
        out.append(f"*Sound:* {ep['sound_notes']}")
    if ep.get("review_warnings"):
        out += ["", "⚠️ Hinweise der automatischen Prüfung:"] + [f"- {w}" for w in ep["review_warnings"]]
    return "\n".join(out)


def load(ep_id):
    for d in ("episodes", "episodes/drafts"):
        path = os.path.join(common.ROOT, d, ep_id + ".json")
        if os.path.exists(path):
            return json.load(open(path))
    raise FileNotFoundError(ep_id)


def batch_md(ids, trends=None):
    out = [f"<!-- batch:{','.join(ids)} -->",
           f"Heute stehen **{len(ids)} Folgen** zur Auswahl. Skripte zum Aufklappen:", ""]
    for n, ep_id in enumerate(ids, 1):
        ep = load(ep_id)
        out += [f"<details><summary><b>Option {n}</b> ({ep_id}): {ep.get('title', '')}</summary>", "",
                script_md(ep, "####"), "", "</details>", ""]
    if trends:
        t = json.load(open(trends))
        out += ["<details><summary>Trend-Analyse von heute</summary>", "", t.get("summary", ""), ""]
        out += [f"- [{v['title']}]({v['url']}) – {v['views_per_hour']:,} Aufrufe/Std."
                for v in t.get("top_videos", [])[:8]]
        out += ["</details>"]
    return "\n".join(out) + "\n" + HELP


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--batch", action="store_true")
    ap.add_argument("--trends")
    a = ap.parse_args()
    print(batch_md(a.ids, a.trends))
