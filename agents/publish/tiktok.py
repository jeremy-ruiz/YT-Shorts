"""TikTok via the Content Posting API (Direct Post, file upload).

Until TikTok has audited the app, posts can only be private (SELF_ONLY) and the TikTok account must be
set to private. After the audit set the repository variable TIKTOK_PRIVACY=PUBLIC_TO_EVERYONE.
Env: TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN (valid 365 days).
"""
import os
import subprocess
import time

import requests

from agents.publish.common import caption, load, need

API = "https://open.tiktokapis.com/v2"
MB = 1024 * 1024


def access_token():
    r = requests.post(f"{API}/oauth/token/", data={
        "client_key": os.environ["TIKTOK_CLIENT_KEY"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
        "grant_type": "refresh_token", "refresh_token": os.environ["TIKTOK_REFRESH_TOKEN"]}, timeout=30)
    r.raise_for_status()
    tok = r.json()
    if "access_token" not in tok:
        raise RuntimeError(f"TikTok token refresh failed: {tok}")
    new = tok.get("refresh_token")
    if new and new != os.environ["TIKTOK_REFRESH_TOKEN"]:
        # keep the rotated refresh token, if a token that may write secrets is available
        if os.environ.get("GH_ADMIN_TOKEN"):
            subprocess.run(["gh", "secret", "set", "TIKTOK_REFRESH_TOKEN", "--body", new],
                           env=dict(os.environ, GH_TOKEN=os.environ["GH_ADMIN_TOKEN"]), check=False)
        else:
            print("::warning::TikTok issued a new refresh token; update the TIKTOK_REFRESH_TOKEN secret")
    return tok["access_token"]


def publish(ep_path, video):
    need("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")
    token = access_token()
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"}
    info = requests.post(f"{API}/post/publish/creator_info/query/", headers=h, timeout=30).json()
    options = info.get("data", {}).get("privacy_level_options", [])
    privacy = os.environ.get("TIKTOK_PRIVACY", "SELF_ONLY")
    if options and privacy not in options:
        privacy = "SELF_ONLY" if "SELF_ONLY" in options else options[0]
    size = os.path.getsize(video)
    # TikTok: one chunk up to 64 MB, else chunks of 5-64 MB; the last chunk takes the remainder
    chunk = size if size <= 64 * MB else 10 * MB
    count = size // chunk
    ep = load(ep_path)
    r = requests.post(f"{API}/post/publish/video/init/", headers=h, json={
        "post_info": {"title": caption(ep, 2200), "privacy_level": privacy, "disable_duet": False,
                      "disable_comment": False, "disable_stitch": False, "is_aigc": True},
        "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": count},
    }, timeout=30)
    body = r.json()
    if body.get("error", {}).get("code", "ok") != "ok":
        raise RuntimeError(f"TikTok init failed: {body['error']}")
    publish_id, upload_url = body["data"]["publish_id"], body["data"]["upload_url"]
    with open(video, "rb") as f:
        for i in range(count):
            start = i * chunk
            end = size - 1 if i == count - 1 else start + chunk - 1
            data = f.read(end - start + 1)
            r = requests.put(upload_url, data=data, headers={
                "Content-Type": "video/mp4", "Content-Length": str(len(data)),
                "Content-Range": f"bytes {start}-{end}/{size}"}, timeout=600)
            r.raise_for_status()
    for _ in range(30):
        st = requests.post(f"{API}/post/publish/status/fetch/", headers=h, json={"publish_id": publish_id},
                           timeout=30).json().get("data", {})
        if st.get("status") == "PUBLISH_COMPLETE":
            return f"TikTok ({privacy}), publish_id {publish_id}"
        if st.get("status") == "FAILED":
            raise RuntimeError(f"TikTok publishing failed: {st}")
        time.sleep(10)
    return f"TikTok processing ({privacy}), publish_id {publish_id}"
