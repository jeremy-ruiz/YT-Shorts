"""Background music by mood: real tracks from music/library.json, downloaded once and cached.

pick(ep) returns (wav_path or None, credit line or None). None means: fall back to synthesized music.
"""
import hashlib
import json
import os
import subprocess
import urllib.parse
import urllib.request

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..")
LIB = json.load(open(os.path.join(ROOT, "music", "library.json")))
CACHE = os.path.join(ROOT, "music", "cache")


def _download(title):
    os.makedirs(CACHE, exist_ok=True)
    mp3 = os.path.join(CACHE, title + ".mp3")
    if not os.path.exists(mp3):
        url = LIB["_base"] + urllib.parse.quote(title) + ".mp3"
        req = urllib.request.Request(url, headers={"User-Agent": "brickhollow-shorts"})
        with urllib.request.urlopen(req, timeout=60) as r, open(mp3 + ".part", "wb") as f:
            f.write(r.read())
        os.replace(mp3 + ".part", mp3)
    wav = mp3[:-4] + ".48k.wav"
    if not os.path.exists(wav):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mp3, "-ac", "1", "-ar", "48000", wav], check=True)
    return wav


def _local(path):
    """A track stored in the repo (music/local/...), converted once to 48 kHz mono."""
    src = os.path.join(ROOT, path)
    os.makedirs(CACHE, exist_ok=True)
    wav = os.path.join(CACHE, os.path.basename(path).rsplit(".", 1)[0] + ".48k.wav")
    if not os.path.exists(wav):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-ac", "1", "-ar", "48000", wav], check=True)
    return wav


def pick(ep):
    mood = ep.get("music")
    if not mood:
        return None, None
    mood = LIB["aliases"].get(mood, mood)
    # "local": mood -> {"file": "music/local/x.mp3", "credit": "..."}; a set "default" replaces every mood
    local = LIB.get("local", {})
    entry = local.get(mood) or local.get("default")
    if entry and os.path.exists(os.path.join(ROOT, entry["file"])):
        return _local(entry["file"]), entry.get("credit")
    titles = LIB["moods"].get(mood, [])
    if not titles:
        return None, None
    # the episode can name a track; otherwise a stable choice per episode id
    if ep.get("music_track") in titles:
        titles = [ep["music_track"]] + [t for t in titles if t != ep["music_track"]]
    else:
        k = int(hashlib.md5(ep.get("id", "").encode()).hexdigest(), 16) % len(titles)
        titles = titles[k:] + titles[:k]
    for title in titles:
        try:
            wav = _download(title)
            credit = (f'Music: "{title}" by Kevin MacLeod (incompetech.com), '
                      "licensed under Creative Commons: By Attribution 4.0 (creativecommons.org/licenses/by/4.0/)")
            return wav, credit
        except Exception as e:  # try the next track, then fall back to synthesized music
            print("music download failed:", title, e)
    return None, None
