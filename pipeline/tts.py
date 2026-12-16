"""Generate the voice track for an episode with Kokoro (free, Apache-2.0, runs on CPU).

Usage: python tts.py episodes/ep01.json build/ep01
Writes build/ep01/voice.wav and build/ep01/timing.json (one shot per line).
"""
import json
import os
import sys

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

MODEL_DIR = os.environ.get("KOKORO_DIR", os.path.join(os.path.dirname(__file__), "..", "models"))
FPS = 24
GAP = 0.25  # silence after each line, seconds

VOICES = {  # speaker -> (kokoro voice, speed)
    "Narrator": ("am_michael", 1.05),
    "Milo": ("am_puck", 1.1),
    "Juno": ("af_nova", 1.1),
    "Bix": ("bm_george", 0.95),
    "Rook": ("am_liam", 1.1),
    "Mayor": ("am_onyx", 0.95),
}


def main():
    ep_path, out_dir = sys.argv[1:3]
    os.makedirs(out_dir, exist_ok=True)
    ep = json.load(open(ep_path))
    k = Kokoro(os.path.join(MODEL_DIR, "kokoro-v1.0.onnx"), os.path.join(MODEL_DIR, "voices-v1.0.bin"))
    chunks, shots, t = [], [], 0.0
    sr = 24000
    for line in ep["lines"]:
        voice, speed = VOICES.get(line["speaker"], VOICES["Narrator"])
        audio, sr = k.create(line["text"], voice=voice, speed=speed, lang="en-us")
        audio = np.concatenate([audio, np.zeros(int(GAP * sr), dtype=audio.dtype)])
        dur = len(audio) / sr
        # snap shot length to whole frames so audio and video stay in sync
        frames = int(round(dur * FPS))
        pad = int(frames / FPS * sr) - len(audio)
        if pad > 0:
            audio = np.concatenate([audio, np.zeros(pad, dtype=audio.dtype)])
        else:
            audio = audio[: len(audio) + pad]
        chunks.append(audio)
        shots.append({"start": t, "end": t + frames / FPS, "speaker": line["speaker"], "text": line["text"]})
        t += frames / FPS
    sf.write(os.path.join(out_dir, "voice.wav"), np.concatenate(chunks), sr)
    json.dump({"fps": FPS, "duration": t, "shots": shots}, open(os.path.join(out_dir, "timing.json"), "w"), indent=1)
    print(f"voice: {t:.1f}s, {len(shots)} shots")


if __name__ == "__main__":
    main()
