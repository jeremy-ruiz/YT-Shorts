"""Generate voice samples so we can pick the most natural free voice.

Usage: python tools/voice_samples.py pocket|chatterbox out_dir
"""
import os
import subprocess
import sys

import soundfile as sf

LINE = "In Brickhollow, your shadow leaves you if you tell a lie. Rook! Did you take my bike?"  # same line for every voice
POCKET_VOICES = ["alba", "jean", "anna", "vera", "fantine", "charles", "paul", "eponine", "azelma",
                 "george", "mary", "jane", "michael", "eve", "bill_boerst", "peter_yearsley",
                 "stuart_bell", "caro_davy", "marius", "javert", "cosette"]


def to_mp3(wav, mp3):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-b:a", "128k", mp3], check=True)
    os.remove(wav)


def pocket(out):
    from pocket_tts import TTSModel
    model = TTSModel.load_model()
    for v in POCKET_VOICES:
        try:
            state = model.get_state_for_audio_prompt(v)
            audio = model.generate_audio(state, LINE)
            wav = os.path.join(out, f"pocket_{v}.wav")
            sf.write(wav, audio.numpy(), model.sample_rate)
            to_mp3(wav, wav[:-4] + ".mp3")
            print("ok", v)
        except Exception as e:  # keep going, one bad voice should not stop the gallery
            print("fail", v, e)


def chatterbox(out):
    from chatterbox.tts import ChatterboxTTS
    model = ChatterboxTTS.from_pretrained(device="cpu")
    for ex in (0.5, 0.8):
        wav = model.generate(LINE, exaggeration=ex, cfg_weight=0.5)
        path = os.path.join(out, f"chatterbox_default_ex{ex}.wav")
        sf.write(path, wav.squeeze(0).numpy(), model.sr)
        to_mp3(path, path[:-4] + ".mp3")
        print("ok chatterbox", ex)


if __name__ == "__main__":
    engine, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    {"pocket": pocket, "chatterbox": chatterbox}[engine](out)
