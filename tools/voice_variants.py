"""Same opening passage in several voice variants, one MP3 to compare (Jeremy 18.12.2026: voice not right yet).

Usage: python tools/voice_variants.py out_dir
Writes out_dir/varianten.mp3 (variants in order, 1..N beeps before each) and one file per variant.
"""
import os
import subprocess
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pipeline"))
import episode  # noqa: E402
import tts  # noqa: E402

SR = tts.SR
PASSAGE = [
    ("This morning, my reflection smiled at me. Three seconds BEFORE I did.", "shocked"),
    ("In this town, reflections are always three seconds late. Everybody knows it.", "story"),
    ("Also, every sign in Brickhollow is written backwards. Nobody ever fixed them.", "mysterious"),
    ("But this morning, it was already there. Already smiling. I wasn't smiling.", "creepy"),
]
MILO = os.path.join(HERE, "..", "voices", "refs", "milo.wav")


def beeps(n):
    t = np.arange(int(0.12 * SR)) / SR
    b = (0.25 * np.sin(2 * np.pi * 880 * t) * np.hanning(len(t))).astype(np.float32)
    gap = np.zeros(int(0.12 * SR), np.float32)
    return np.concatenate([np.concatenate([b, gap]) for _ in range(n)] + [np.zeros(int(0.5 * SR), np.float32)])


def chatter(model, text, ref, ex, cfg, seed):
    import torch
    torch.manual_seed(seed)
    wav = model.generate(text, audio_prompt_path=ref, exaggeration=ex, cfg_weight=cfg)
    return tts.resample(wav.squeeze(0).numpy(), model.sr)


def main(out):
    os.makedirs(out, exist_ok=True)
    from chatterbox.tts import ChatterboxTTS
    cb = ChatterboxTTS.from_pretrained(device="cpu")
    cur = tts.Chatterbox.__new__(tts.Chatterbox)
    cur.m = cb
    voice = tts.VOICES["chatterbox"]["Milo"]

    def current(text, emo, i):
        import torch
        torch.manual_seed(1234 + 97 * i)
        return cur.say(text, voice, {"text": text, "emotion": emo, "_boost": 0.15, "_index": i + 1})

    def production(text, emo, i):  # exactly what the pipeline does now (tts.main + episode.spoken)
        import torch
        torch.manual_seed(1234 + 97 * i)
        line = {"text": text, "emotion": emo, "_index": i + 1, "speaker": "Milo"}
        if emo in ("shocked", "angry", "excited", "laugh", "nervous"):
            line["_boost"] = 0.15
        return cur.say(episode.spoken(text), voice, line)

    if os.environ.get("MODE") == "neu":
        global PASSAGE
        PASSAGE = [
            ("This morning, my reflection smiled at me. Three seconds BEFORE I did.", "shocked"),
            ("Also, every sign in Brickhollow is written backwards. Grandpa says the sign guy messed up.", "story"),
            ("Nobody ever fixed them. You just learn to read them.", "mysterious"),
            ("So after school, she came over to see it herself.", "story"),
            ("It was never MY reflection that was late. I'm the reflection.", "shocked"),
        ]
        variants_neu = [("neu", production)]

    variants = [
        ("1_jetzt", current),                                                                     # as rendered now
        ("2_ruhiger_natuerlich", lambda t, e, i: chatter(cb, t, MILO, 0.5, 0.5, 1234 + 97 * i)),  # calmer, natural pace
        ("3_schneller_erzaehler", lambda t, e, i: chatter(cb, t, MILO, 0.65, 0.62, 1234 + 97 * i)),  # brisk storytime
        ("4_andere_stimme", lambda t, e, i: chatter(cb, t, None, 0.6, 0.5, 1234 + 97 * i)),       # Chatterbox's own voice
        # CAPS words ("BEFORE") can be read oddly; the text without caps, stress left to the sentence itself
        ("5_ohne_grossbuchstaben", lambda t, e, i: current(" ".join(w.lower() if w.isupper() and len(w) > 1 else w
                                                                    for w in t.split()), e, i)),
        ("6_ruhig_ohne_grossbuchstaben", lambda t, e, i: chatter(cb, " ".join(w.lower() if w.isupper() and len(w) > 1
                                                                              else w for w in t.split()),
                                                               MILO, 0.5, 0.5, 1234 + 97 * i)),
    ]
    if os.environ.get("MODE") == "neu":
        variants = variants_neu
    gap = np.zeros(int(0.25 * SR), np.float32)
    allv = []
    for k, (name, fn) in enumerate(variants):
        parts = []
        for i, (text, emo) in enumerate(PASSAGE):
            parts += [fn(text, emo, i), gap]
        a = np.concatenate(parts)
        a = a / (np.max(np.abs(a)) or 1) * 0.85
        sf.write(os.path.join(out, name + ".wav"), a, SR)
        allv += [beeps(k + 1), a, np.zeros(int(1.0 * SR), np.float32)]
        print("ok", name)
    sf.write(os.path.join(out, "varianten.wav"), np.concatenate(allv), SR)
    for f in os.listdir(out):
        if f.endswith(".wav"):
            p = os.path.join(out, f)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", p, "-b:a", "128k", p[:-4] + ".mp3"], check=True)
            os.remove(p)


if __name__ == "__main__":
    main(sys.argv[1])
