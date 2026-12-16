"""Facebook Page Reels via the Reels Publishing API (always public on a Page).

Env: META_PAGE_TOKEN, FB_PAGE_ID. Limit: 30 API Reels per 24 h. Specs: 9:16, 3-90 s.
"""
import os
import time

import requests

from agents.publish.common import caption, load, need

V = os.environ.get("META_API_VERSION", "v25.0")
GRAPH = f"https://graph.facebook.com/{V}"


def publish(ep_path, video):
    need("META_PAGE_TOKEN", "FB_PAGE_ID")
    token, page = os.environ["META_PAGE_TOKEN"], os.environ["FB_PAGE_ID"]
    ep = load(ep_path)
    r = requests.post(f"{GRAPH}/{page}/video_reels", data={"upload_phase": "start", "access_token": token},
                      timeout=60)
    r.raise_for_status()
    video_id = r.json()["video_id"]
    size = os.path.getsize(video)
    with open(video, "rb") as f:
        r = requests.post(f"https://rupload.facebook.com/video-upload/{V}/{video_id}", data=f, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)}, timeout=600)
    r.raise_for_status()
    r = requests.post(f"{GRAPH}/{page}/video_reels", data={
        "upload_phase": "finish", "video_id": video_id, "video_state": "PUBLISHED",
        "description": caption(ep, 5000), "access_token": token}, timeout=60)
    r.raise_for_status()
    for _ in range(18):
        st = requests.get(f"{GRAPH}/{video_id}", params={"fields": "status,permalink_url",
                                                         "access_token": token}, timeout=30).json()
        status = st.get("status", {}).get("video_status")
        if status == "ready" or st.get("status", {}).get("publishing_phase", {}).get("status") == "complete":
            break
        if status == "error":
            raise RuntimeError(f"Facebook processing failed: {st}")
        time.sleep(10)
    url = st.get("permalink_url", "")
    return ("https://www.facebook.com" + url) if url.startswith("/") else (url or f"facebook reel {video_id}")
