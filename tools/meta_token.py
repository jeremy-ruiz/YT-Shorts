"""Run ONCE on your computer: get the never-expiring Facebook Page token + IDs for Instagram and Facebook.

1. In the Graph API Explorer (developers.facebook.com/tools/explorer) pick your app, click
   "Generate Access Token" and allow: pages_show_list, pages_read_engagement, pages_manage_posts,
   instagram_basic, instagram_content_publish, business_management.
2. python tools/meta_token.py   -> paste App ID, App Secret and that token.
3. Copy the printed values into GitHub: Settings > Secrets and variables > Actions > New repository secret.
"""
import getpass

import requests

G = "https://graph.facebook.com/v25.0"
app_id = input("App ID: ").strip()
secret = getpass.getpass("App Secret (hidden): ").strip()
short = getpass.getpass("Token from the Graph API Explorer (hidden): ").strip()

long_user = requests.get(f"{G}/oauth/access_token", params={
    "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": secret,
    "fb_exchange_token": short}, timeout=30).json()
if "access_token" not in long_user:
    raise SystemExit(f"Exchange failed: {long_user}")
pages = requests.get(f"{G}/me/accounts", params={"access_token": long_user["access_token"]}, timeout=30).json()
for i, p in enumerate(pages.get("data", [])):
    print(f"[{i}] {p['name']}")
page = pages["data"][int(input("Which page? ") or 0)]
ig = requests.get(f"{G}/{page['id']}", params={"fields": "instagram_business_account",
                                                 "access_token": page["access_token"]}, timeout=30).json()
print("\nAdd these as repository secrets:\n")
print("META_PAGE_TOKEN =", page["access_token"])
print("FB_PAGE_ID      =", page["id"])
print("IG_USER_ID      =", ig.get("instagram_business_account", {}).get("id",
      "(not found: switch Instagram to a professional account and link it to this page)"))
