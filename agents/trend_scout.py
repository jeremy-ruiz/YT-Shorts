"""Trend scout: what works in Roblox-style story Shorts right now.

Usage: python -m agents.trend_scout [out.json]
Needs env YT_API_KEY (YouTube Data API v3 key, free: 10'000 units/day; one run uses ~600) and ANTHROPIC_API_KEY.
Writes data/trends/<date>.json and data/trends/latest.json.
"""
import datetime as dt
import json
import os
import sys

import requests

from agents import common

API = "https://www.googleapis.com/youtube/v3"


def _get(path, **params):
    params["key"] = os.environ["YT_API_KEY"]
    r = requests.get(f"{API}/{path}", params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def _seconds(iso):
    """PT1M5S -> 65"""
    import re
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def collect():
    cfg = common.CONFIG
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=cfg["trend_days"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = {}
    for q in cfg["trend_queries"]:  # search.list = 100 units each
        res = _get("search", part="id", q=q, type="video", videoDuration="short", order="viewCount",
                   publishedAfter=since, maxResults=50, regionCode=cfg["trend_region"],
                   relevanceLanguage=cfg["trend_language"])
        for item in res.get("items", []):
            ids.setdefault(item["id"]["videoId"], q)
    videos = []
    id_list = list(ids)
    for k in range(0, len(id_list), 50):  # videos.list = 1 unit per call
        res = _get("videos", part="snippet,statistics,contentDetails", id=",".join(id_list[k:k + 50]))
        videos += res.get("items", [])

    now = dt.datetime.now(dt.timezone.utc)
    rows = []
    for v in videos:
        secs = _seconds(v["contentDetails"].get("duration"))
        if not secs or secs > 180:
            continue
        sn, st = v["snippet"], v.get("statistics", {})
        published = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
        hours = max(1.0, (now - published).total_seconds() / 3600)
        views = int(st.get("viewCount", 0))
        rows.append({
            "title": sn["title"],
            "channel": sn["channelTitle"],
            "query": ids[v["id"]],
            "seconds": secs,
            "hours_online": round(hours),
            "views": views,
            "views_per_hour": round(views / hours),
            "likes": int(st.get("likeCount", 0)),
            "comments": int(st.get("commentCount", 0)),
            "tags": sn.get("tags", [])[:12],
            "description": sn.get("description", "")[:200],
            "url": f"https://youtube.com/shorts/{v['id']}",
        })
    rows.sort(key=lambda r: r["views_per_hour"], reverse=True)
    return rows[: cfg["trend_top"]]


def analyse(rows):
    data = json.dumps([{k: r[k] for k in r if k != "url"} for r in rows], ensure_ascii=False, indent=0)
    text, _ = common.ask(common.prompt("trend_scout"), [{
        "role": "user",
        "content": f"Top Roblox story Shorts of the last {common.CONFIG['trend_days']} days, "
                   f"sorted by views per hour:\n\n{data}\n\nOur past episode titles (do not repeat): "
                   f"{json.dumps(common.past_titles(), ensure_ascii=False)}",
    }], max_tokens=32000)
    return common.extract_json(text)


def main():
    rows = collect()
    print(f"[trend_scout] {len(rows)} videos", file=sys.stderr)
    report = analyse(rows) if rows else {"summary": "no data", "ideas": []}
    report["date"] = dt.date.today().isoformat()
    report["top_videos"] = rows[:15]
    out_dir = os.path.join(common.ROOT, "data", "trends")
    os.makedirs(out_dir, exist_ok=True)
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(out_dir, report["date"] + ".json")
    for path in (out, os.path.join(out_dir, "latest.json")):
        json.dump(report, open(path, "w"), ensure_ascii=False, indent=1)
    print(out)


if __name__ == "__main__":
    main()
