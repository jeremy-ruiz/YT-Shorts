"""Run ONCE on your own computer to get the YouTube refresh token for GitHub Secrets.

1. Google Cloud Console: create a project, enable "YouTube Data API v3",
   create an OAuth client of type "Desktop app", download it as client_secret.json next to this file.
2. pip install google-auth-oauthlib
3. python get_token.py  -> a browser opens, sign in with the channel's Google account.
4. Copy the three printed values into GitHub: Settings > Secrets and variables > Actions.
"""
import json

from google_auth_oauthlib.flow import InstalledAppFlow

flow = InstalledAppFlow.from_client_secrets_file(
    "client_secret.json", scopes=["https://www.googleapis.com/auth/youtube.upload"])
creds = flow.run_local_server(port=0)
info = json.load(open("client_secret.json"))["installed"]
print("YT_CLIENT_ID     =", info["client_id"])
print("YT_CLIENT_SECRET =", info["client_secret"])
print("YT_REFRESH_TOKEN =", creds.refresh_token)
