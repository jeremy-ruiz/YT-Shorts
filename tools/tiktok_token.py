"""Run ONCE on your computer or in a GitHub Codespace (Code -> Codespaces): get the TikTok refresh token (valid 365 days) for GitHub Secrets.

Needs the TikTok app's Client Key + Secret, and the redirect URI
https://jeremy-ruiz.github.io/YT-Shorts/tiktok-callback.html registered in the app (Login Kit, Web).
"""
import getpass
import secrets
import urllib.parse
import webbrowser

import requests

REDIRECT = "https://jeremy-ruiz.github.io/YT-Shorts/tiktok-callback.html"
key = input("Client Key: ").strip()
secret = getpass.getpass("Client Secret (hidden): ").strip()
state = secrets.token_urlsafe(8)
url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
    "client_key": key, "scope": "user.info.basic,video.upload,video.publish", "response_type": "code",
    "redirect_uri": REDIRECT, "state": state})
print("Opening TikTok login …\n", url)
webbrowser.open(url)
code = input("\nPaste the code shown on the page after login: ").strip()
tok = requests.post("https://open.tiktokapis.com/v2/oauth/token/", data={
    "client_key": key, "client_secret": secret, "code": urllib.parse.unquote(code),
    "grant_type": "authorization_code", "redirect_uri": REDIRECT}, timeout=30).json()
if "refresh_token" not in tok:
    raise SystemExit(f"Failed: {tok}")
print("\nAdd these as repository secrets:\n")
print("TIKTOK_CLIENT_KEY     =", key)
print("TIKTOK_CLIENT_SECRET  = (the secret you just typed)")
print("TIKTOK_REFRESH_TOKEN  =", tok["refresh_token"])
