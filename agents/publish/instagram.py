"""Instagram Reels via the Instagram Graph API (Facebook Login, professional account linked to a Facebook Page).

Uses a resumable upload, so the video does not need to be on a public web server.
Env: META_PAGE_TOKEN (Page access token, does not expire), IG_USER_ID.
Limit: 100 API posts per 24 h.
"""
import os
import time

import requests

from agents.publish.common import caption, load, need

V = os.environ.get("META_API_VERSION", "v25.0")
GRAPH = f"https://graph.facebook.com/{V}"


def publish(ep_path, video):
    need("META_PAGE_TOKEN", "IG_USER_ID")
    token, ig = os.environ["META_PAGE_TOKEN"], os.environ["IG_USER_ID"]
    ep = load(ep_path)
    r = requests.post(f"{GRAPH}/{ig}/media", data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption(ep),
        "share_to_feed": "true", "access_token": token}, timeout=60)
    r.raise_for_status()
    container = r.json()["id"]
    size = os.path.getsize(video)
    with open(video, "rb") as f:
        r = requests.post(f"https://rupload.facebook.com/ig-api-upload/{V}/{container}", data=f, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)}, timeout=600)
    r.raise_for_status()
    for _ in range(30):  # processing usually takes under a minute
        st = requests.get(f"{GRAPH}/{container}", params={"fields": "status_code,status",
                                                          "access_token": token}, timeout=30).json()
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing failed: {st}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram processing took too long")
    r = requests.post(f"{GRAPH}/{ig}/media_publish", data={"creation_id": container, "access_token": token},
                      timeout=60)
    r.raise_for_status()
    media = r.json()["id"]
    link = requests.get(f"{GRAPH}/{media}", params={"fields": "permalink", "access_token": token},
                        timeout=30).json()
    return link.get("permalink", f"instagram media {media}")
