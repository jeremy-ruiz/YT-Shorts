"""Upload a finished Short to YouTube with the Data API (free, 100 uploads/day per project).

Usage: python upload.py episodes/ep01.json build/ep01/final.mp4
Needs env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (see get_token.py).
Videos go up as PRIVATE by default so they can be reviewed in YouTube Studio first.
Set YT_PRIVACY=public to publish straight away.
"""
import json
import os
import sys

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# CHANNEL_FILE picks another channel (nightloop/channel.json); default is Brickhollow
CHANNEL = json.load(open(os.path.join(os.path.dirname(__file__), "..", os.environ.get("CHANNEL_FILE") or "channel.json")))


def main():
    ep_path, video = sys.argv[1:3]
    ep = json.load(open(ep_path))
    creds = Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    yt = build("youtube", "v3", credentials=creds)
    # music credit (CC BY) written by assemble.py next to the video
    credits_path = os.path.join(os.path.dirname(video), "credits.txt")
    credits = open(credits_path).read().strip() if os.path.exists(credits_path) else ""
    body = {
        "snippet": {
            "title": ep["title"][:100],
            "description": "\n\n".join(x for x in (ep.get("description", ""), CHANNEL.get("description_footer", ""), credits) if x),
            "tags": ep.get("tags", []) + CHANNEL.get("tags", []),
            "categoryId": CHANNEL.get("category_id", "1"),  # 1 = Film & Animation
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": os.environ.get("YT_PRIVACY", "private"),
            "selfDeclaredMadeForKids": CHANNEL["made_for_kids"],
        },
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(video, mimetype="video/mp4", resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    print("uploaded: https://youtube.com/shorts/" + resp["id"])


if __name__ == "__main__":
    main()
