"""Show which TikTok account the stored token belongs to and the status of given publish ids."""
import sys

import requests

from agents.publish.tiktok import API, access_token

h = {"Authorization": f"Bearer {access_token()}", "Content-Type": "application/json; charset=UTF-8"}
u = requests.get(f"{API}/user/info/", headers=h, params={"fields": "open_id,display_name"}, timeout=30).json()
print("Account:", u.get("data", {}).get("user", {}).get("display_name"), u.get("error", {}).get("code"))
for pid in sys.argv[1:]:
    st = requests.post(f"{API}/post/publish/status/fetch/", headers=h, json={"publish_id": pid}, timeout=30).json()
    print(pid, st)
