"""YouTube Shorts via the Data API (reuses pipeline/upload.py). Free: ~6 uploads/day on the default quota."""
import os
import subprocess
import sys

from agents import common
from agents.publish.common import need


def publish(ep_path, video):
    need("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
    env = dict(os.environ, YT_PRIVACY=os.environ.get("YT_PUBLISH_PRIVACY", "public"))
    out = subprocess.run([sys.executable, os.path.join(common.PIPE, "upload.py"), ep_path, video],
                         env=env, capture_output=True, text=True, check=True).stdout
    return out.strip().splitlines()[-1].replace("uploaded: ", "")
