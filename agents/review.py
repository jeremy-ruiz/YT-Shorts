"""Turn an episode draft into a short, readable script for Jeremy's approval (Markdown, for a GitHub issue).

Usage: python -m agents.review episodes/drafts/ep03.json > body.md
"""
import json
import sys

from agents import validator

HELP = """
---
**So gibst du frei** (Kommentar unter diesem Issue, auch aus der GitHub-App am Handy):
- `/ok` – Skript passt, Video wird gerendert (dauert ca. 1–2 Stunden). Danach kommt das Video hier als Kommentar.
- `/nochmal <was anders sein soll>` – das Skript wird mit deinem Wunsch neu geschrieben.
- `/stop` – diese Folge verwerfen.
"""


def script_md(ep):
    out = [f"## {ep.get('title', '')}", "",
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


if __name__ == "__main__":
    ep = json.load(open(sys.argv[1]))
    trends = sys.argv[2] if len(sys.argv) > 2 else None
    body = script_md(ep)
    if trends:
        t = json.load(open(trends))
        body += f"\n\n<details><summary>Trend-Analyse von heute</summary>\n\n{t.get('summary', '')}\n\n" + \
                "\n".join(f"- [{v['title']}]({v['url']}) – {v['views_per_hour']:,} Aufrufe/Std."
                          for v in t.get("top_videos", [])[:8]) + "\n</details>"
    print(f"<!-- episode:{ep['id']} -->\n" + body + "\n" + HELP)
