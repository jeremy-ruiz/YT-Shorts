"""Milo audition: the same passage of ep18 read by different free voices, in ONE take instead of line by line.

Jeremy 22.12.2026: "klingt mir zu viel nach KI, die Betonung ist manchmal sehr künstlich". So far every sentence was
synthesized on its own with its own emotion setting (the melody restarts each time), from a reference that is itself
a synthetic voice (Kokoro). Here the voices read the whole passage in one go, like a person telling a story.

Usage: python tools/voice_natural.py now|chatterbox|qwen_custom|qwen_design|voxcpm out_dir
       python tools/voice_natural.py report dir      (Whisper: heard text, match with the script, speed)
"""
import glob
import json
import os
import sys
import time

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pipeline"))
import episode  # noqa: E402

# line indexes of episodes/ep18.json: the opening, then the turn in the middle
IDS = [0, 1, 2, 3, 4, 5, 18, 19, 20, 21, 23]
SEEDS = (11, 22, 33)
STYLE = ("Tells a creepy story to a friend, casually and quietly confident, like a popular YouTube storyteller. "
         "Natural conversational rhythm, small pauses, understated emotion, never theatrical, no announcer voice.")
DESIGN = {
    "teen": "American male, 19 years old, relaxed slightly raspy tenor voice, close to the microphone. " + STYLE,
    "erzaehler": "American male, late twenties, warm low-mid voice with a little breath, close to the microphone. "
                 + STYLE,
}


def lines():
    ep = episode.load(os.path.join(HERE, "..", "episodes", "ep18.json"))
    return [ep["lines"][i] for i in IDS]


def passage():
    return " ".join(episode.spoken(l["text"]) for l in lines())


def save(out, name, audio, sr, t0):
    audio = np.asarray(audio, dtype=np.float32).reshape(-1)
    audio = audio / (float(np.max(np.abs(audio))) or 1.0) * 0.85
    sf.write(os.path.join(out, name + ".wav"), audio, sr)
    took = time.time() - t0
    print(f"ok {name}: {len(audio) / sr:.1f}s audio in {took:.0f}s ({took * sr / len(audio):.1f}x)", flush=True)


def now(out):  # what the pipeline does today: one take per line
    import tts
    eng, voice, parts, t0 = tts.Chatterbox(), tts.VOICES["chatterbox"]["Milo"], [], time.time()
    for i, l in enumerate(lines()):
        l["_index"] = i + 1
        if episode.emotion(l) in ("shocked", "angry", "excited", "laugh", "nervous"):
            l["_boost"] = 0.15
        parts += [tts.synth(eng, {"Milo": voice}, l), np.zeros(int(tts.GAP * tts.SR), np.float32)]
    save(out, "jetzt", np.concatenate(parts), tts.SR, t0)


def chatterbox(out):  # same model, its own built-in voice, neutral settings, whole paragraphs
    import torch
    from chatterbox.tts import ChatterboxTTS
    m = ChatterboxTTS.from_pretrained(device="cpu")
    ls = [episode.spoken(l["text"]) for l in lines()]
    for s in SEEDS:
        t0, parts = time.time(), []
        for a, b in ((0, 3), (3, 6), (6, 11)):
            torch.manual_seed(s)
            parts += [m.generate(" ".join(ls[a:b]), exaggeration=0.45, cfg_weight=0.5).squeeze(0).numpy(),
                      np.zeros(int(0.35 * m.sr), np.float32)]
        save(out, f"chatterbox_eigene_{s}", np.concatenate(parts), m.sr, t0)


def qwen(kind):
    import torch
    from qwen_tts import Qwen3TTSModel
    return Qwen3TTSModel.from_pretrained(f"Qwen/Qwen3-TTS-12Hz-1.7B-{kind}", device_map="cpu", dtype=torch.float32)


def qwen_custom(out):
    import torch
    m = qwen("CustomVoice")
    for sp in ("Aiden", "Ryan"):
        for s in SEEDS:
            torch.manual_seed(s)
            t0 = time.time()
            w, sr = m.generate_custom_voice(text=passage(), speaker=sp, language="English", instruct=STYLE)
            save(out, f"qwen_{sp.lower()}_{s}", w[0], sr, t0)


def qwen_design(out):
    import torch
    m = qwen("VoiceDesign")
    for name, d in DESIGN.items():
        for s in SEEDS:
            torch.manual_seed(s)
            t0 = time.time()
            w, sr = m.generate_voice_design(text=passage(), language="English", instruct=d)
            save(out, f"qwen_design_{name}_{s}", w[0], sr, t0)


def voxcpm(out):
    import torch
    from voxcpm import VoxCPM
    m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False, device="cpu")
    for name, d in DESIGN.items():
        for s in SEEDS:
            torch.manual_seed(s)
            t0 = time.time()
            save(out, f"voxcpm_{name}_{s}", m.generate(text=f"({d}){passage()}", cfg_value=2.0,
                                                        inference_timesteps=10), m.tts_model.sample_rate, t0)


def report(d):
    import difflib
    import re
    from faster_whisper import WhisperModel
    w = WhisperModel("small.en", device="cpu", compute_type="int8")
    norm = lambda t: re.sub(r"[^a-z' ]", " ", t.lower().replace("’", "'").replace("-", " ")).split()  # noqa: E731
    want, res = norm(passage()), {}
    for p in sorted(glob.glob(os.path.join(d, "*.wav"))):
        segs, _ = w.transcribe(p, word_timestamps=True, condition_on_previous_text=False)
        words = [x for s in segs for x in s.words]
        heard = " ".join(x.word.strip() for x in words)
        gaps = [round(b.start - a.end, 2) for a, b in zip(words, words[1:])]
        dur = sf.info(p).duration
        res[os.path.basename(p)[:-4]] = r = {
            "match": round(difflib.SequenceMatcher(None, want, norm(heard), autojunk=False).ratio(), 3),
            "seconds": round(dur, 1), "wps": round(len(want) / dur, 2), "max_gap": max(gaps, default=0), "heard": heard}
        print(os.path.basename(p), r, flush=True)
    json.dump(res, open(os.path.join(d, "report.json"), "w"), indent=1)


if __name__ == "__main__":
    job, folder = sys.argv[1:3]
    os.makedirs(folder, exist_ok=True)
    globals()[job](folder)
