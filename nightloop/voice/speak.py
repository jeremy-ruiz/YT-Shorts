"""Theo's voice: the whole script in one take, several seeds. Usage: speak.py ryan|teen|report out_dir [episode.json]"""
import glob
import json
import os
import sys

import numpy as np
import soundfile as sf

MOOD = ("Quiet, tense and believable, almost whispering into a phone, like someone recording himself alone in an "
        "elevator. Natural pauses, growing fear towards the end, never theatrical, no announcer voice.")
job, out = sys.argv[1:3]
ep = json.load(open(sys.argv[3] if len(sys.argv) > 3 else "nightloop/nl01.json"))
text = " ".join(ep["lines"])
os.makedirs(out, exist_ok=True)

if job == "report":
    from faster_whisper import WhisperModel
    w = WhisperModel("small.en", device="cpu", compute_type="int8")
    for p in sorted(glob.glob(os.path.join(out, "*.wav"))):
        segs, _ = w.transcribe(p, word_timestamps=True, condition_on_previous_text=False)
        words = [[x.word.strip(), round(x.start, 3), round(x.end, 3)] for s in segs for x in s.words]
        json.dump(words, open(p[:-4] + ".json", "w"))
        print(os.path.basename(p), round(sf.info(p).duration, 1), " ".join(x[0] for x in words), flush=True)
    sys.exit()

import torch  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402

kind = "CustomVoice" if job == "ryan" else "VoiceDesign"
m = Qwen3TTSModel.from_pretrained(f"Qwen/Qwen3-TTS-12Hz-1.7B-{kind}", device_map="cpu", dtype=torch.float32)
for seed in map(int, os.environ.get("SEEDS", "7 21 35").split()):
    torch.manual_seed(seed)
    if job == "ryan":
        w, sr = m.generate_custom_voice(text=text, speaker="Ryan", language="English", instruct=MOOD)
    else:
        w, sr = m.generate_voice_design(text=text, language="English", instruct=(
            "American boy, 16 years old, soft slightly husky young voice, close to the microphone. " + MOOD))
    a = np.asarray(w[0], np.float32).reshape(-1)
    sf.write(os.path.join(out, f"{job}_{seed}.wav"), a / np.abs(a).max() * 0.85, sr)
    print(job, seed, len(a) / sr, flush=True)
