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


class RetryLater(Exception):
    """The platform refused for now (daily limit); the TikTok queue retries later."""


class SkipPlatform(Exception):
    """The platform is not set up (no secrets) – skipped, not failed."""


def check(r):
    """raise_for_status, but keep the API's error text (Meta puts the real reason in the body)."""
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code} {r.url.split('?')[0]}: {r.text[:500]}")
    return r
