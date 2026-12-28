"""TikTok via the Content Posting API (Direct Post, file upload).

Two modes (repository variable TIKTOK_MODE):
- inbox (default): the video lands as a draft in the TikTok inbox; you tap "Post" in the app and choose
  who sees it. Works before TikTok's app audit, with a public account. Scope video.upload.
- direct: posts straight away. Before the audit only SELF_ONLY on a private account; after the audit set
  TIKTOK_MODE=direct and TIKTOK_PRIVACY=PUBLIC_TO_EVERYONE. Scope video.publish.
Env: TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN (valid 365 days).
"""
import os
import subprocess
import time

import requests

from agents.publish.common import RetryLater, caption, load, need

API = "https://open.tiktokapis.com/v2"
MB = 1024 * 1024
# temporary refusals: at most 5 unposted inbox drafts per 24 h, daily caps, rate limit
LIMITS = {"spam_risk_too_many_pending_share", "spam_risk_too_many_posts", "reached_active_user_cap",
          "rate_limit_exceeded"}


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
        # TIKTOK_TOKEN_SECRET names the secret of the account in use, so two accounts never overwrite each other
        secret = os.environ.get("TIKTOK_TOKEN_SECRET") or "TIKTOK_REFRESH_TOKEN"
        if os.environ.get("GH_ADMIN_TOKEN"):
            subprocess.run(["gh", "secret", "set", secret, "--body", new],
                           env=dict(os.environ, GH_TOKEN=os.environ["GH_ADMIN_TOKEN"]), check=False)
        else:
            print("::warning::TikTok issued a new refresh token; update the " + secret + " secret")
    return tok["access_token"]


def publish(ep_path, video):
    need("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")
    token = access_token()
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"}
    size = os.path.getsize(video)
    # TikTok: one chunk up to 64 MB, else chunks of 5-64 MB; the last chunk takes the remainder
    chunk = size if size <= 64 * MB else 10 * MB
    count = size // chunk
    source = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": count}
    if os.environ.get("TIKTOK_MODE", "inbox") != "direct":
        r = requests.post(f"{API}/post/publish/inbox/video/init/", headers=h, json={"source_info": source},
                          timeout=30)
        publish_id = _upload(r, video, size, chunk, count)
        return _wait(h, publish_id, "Entwurf in deiner TikTok-Inbox – in der App öffnen und posten")
    info = requests.post(f"{API}/post/publish/creator_info/query/", headers=h, timeout=30).json()
    options = info.get("data", {}).get("privacy_level_options", [])
    privacy = os.environ.get("TIKTOK_PRIVACY", "SELF_ONLY")
    if options and privacy not in options:
        privacy = "SELF_ONLY" if "SELF_ONLY" in options else options[0]
    ep = load(ep_path)
    r = requests.post(f"{API}/post/publish/video/init/", headers=h, json={
        "post_info": {"title": caption(ep, 2200), "privacy_level": privacy, "disable_duet": False,
                      "disable_comment": False, "disable_stitch": False, "is_aigc": True},
        "source_info": source,
    }, timeout=30)
    publish_id = _upload(r, video, size, chunk, count)
    return _wait(h, publish_id, f"TikTok ({privacy})")


def _upload(r, video, size, chunk, count):
    body = r.json()
    code = body.get("error", {}).get("code", "ok")
    if code in LIMITS:
        raise RetryLater(f"TikTok-Limit ({code})")
    if code != "ok":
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
    return publish_id


def _wait(h, publish_id, label):
    for _ in range(30):
        st = requests.post(f"{API}/post/publish/status/fetch/", headers=h, json={"publish_id": publish_id},
                           timeout=30).json().get("data", {})
        if st.get("status") in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX"):
            return f"{label}, publish_id {publish_id}"
        if st.get("status") == "FAILED":
            raise RuntimeError(f"TikTok publishing failed: {st}")
        time.sleep(15)  # 6 requests/minute per token
    return f"{label} (wird noch verarbeitet), publish_id {publish_id}"
