"""Show which account each stored token belongs to. Reads only, posts nothing.

Usage: python -m tools.account_check [expected text, e.g. nightloop]
With an expected text it fails when a connected account's name does not contain it, so a token of the wrong
channel is caught before anything is posted. Platforms without secrets are skipped.
"""
import os
import sys

import requests

from agents.publish.common import SkipPlatform, need

GRAPH = f"https://graph.facebook.com/{os.environ.get('META_API_VERSION', 'v25.0')}"


def youtube():
    need("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
    tok = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30).json()
    if "access_token" not in tok:
        raise RuntimeError(f"token refresh failed: {tok.get('error')} {tok.get('error_description', '')}")
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                     headers={"Authorization": f"Bearer {tok['access_token']}"}, timeout=30).json()
    if "error" in r:
        raise RuntimeError(f"{r['error'].get('message')} (scope youtube.readonly missing?)")
    if not r.get("items"):
        raise RuntimeError("this Google account has no YouTube channel")
    s = r["items"][0]["snippet"]
    return f"{s['title']} ({s.get('customUrl', '')})"


def meta(id_name, field):
    need("META_PAGE_TOKEN", id_name)
    r = requests.get(f"{GRAPH}/{os.environ[id_name]}", params={
        "fields": field, "access_token": os.environ["META_PAGE_TOKEN"]}, timeout=30).json()
    if "error" in r:
        raise RuntimeError(r["error"].get("message"))
    return r[field]


def tiktok():
    need("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")
    from agents.publish.tiktok import API, access_token
    r = requests.get(f"{API}/user/info/", params={"fields": "open_id,display_name"},
                     headers={"Authorization": f"Bearer {access_token()}"}, timeout=30).json()
    if r.get("error", {}).get("code", "ok") != "ok":
        raise RuntimeError(r["error"])
    return r["data"]["user"]["display_name"]


CHECKS = {"youtube": youtube, "instagram": lambda: meta("IG_USER_ID", "username"),
          "facebook": lambda: meta("FB_PAGE_ID", "name"), "tiktok": tiktok}


def main():
    want = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    bad = False
    for name in (os.environ.get("PLATFORMS") or ",".join(CHECKS)).split(","):
        try:
            who = CHECKS[name]()
            ok = want in who.lower()
            print(f"- {'✅' if ok else '❌ falsches Konto:'} **{name}**: {who}")
        except SkipPlatform as e:
            ok = True
            print(f"- ⏭️ **{name}**: nicht eingerichtet ({e})")
        except Exception as e:  # noqa: BLE001 - report every platform, then fail
            ok = False
            print(f"- ❌ **{name}**: {str(e)[:300]}")
        bad |= not ok
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
