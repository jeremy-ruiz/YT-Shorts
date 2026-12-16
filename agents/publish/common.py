"""Shared bits for the platform publishers."""
import json
import os

from agents import common


def caption(ep, limit=2200):
    tags = " ".join(common.CONFIG["hashtags"])
    text = f"{ep.get('title', '')}\n\n{ep.get('description', '')}\n\n{tags}"
    return text[:limit]


def load(ep_path):
    return json.load(open(ep_path))


def need(*names):
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        raise SkipPlatform("missing secrets: " + ", ".join(missing))


class SkipPlatform(Exception):
    """The platform is not set up (no secrets) – skipped, not failed."""
