"""Listen to a generated line with Whisper and compare it with the script.

TTS sometimes mumbles, skips or repeats words, or adds noise. check() catches that:
- the words heard must match the script (word similarity >= MIN_MATCH)
- the speed must be plausible (seconds per word between MIN_SPW and MAX_SPW)

Usage (report for a voice build dir): python voicecheck.py episodes/ep01.json build/ep01
"""
import difflib
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import episode  # noqa: E402

MIN_MATCH = 0.75
MIN_SPW, MAX_SPW = 0.12, 0.85
_model = None


def _whisper():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(os.environ.get("WHISPER_MODEL", "small.en"), device="cpu", compute_type="int8")
    return _model


NUM = {"twelve": "12", "o'clock": "oclock", "oclock": "oclock"}


def words(text):
    text = text.lower().replace("…", " ").replace("o'clock", "oclock")
    out = []
    for w in re.findall(r"[a-z0-9']+", text):
        w = w.strip("'")
        out.append(NUM.get(w, w))
    return [w for w in out if w]


def transcribe(audio, sr):
    if sr != 16000:
        x = np.linspace(0, len(audio), int(len(audio) * 16000 / sr), endpoint=False)
        audio = np.interp(x, np.arange(len(audio)), audio)
    segs, _ = _whisper().transcribe(audio.astype(np.float32), language="en", beam_size=5,
                                    condition_on_previous_text=False, vad_filter=False)
    return " ".join(s.text for s in segs).strip()


def check(audio, sr, text):
    """Return (ok, details dict)."""
    want = words(episode.spoken(text))
    heard_text = transcribe(audio, sr)
    heard = words(heard_text)
    match = difflib.SequenceMatcher(None, want, heard).ratio() if want else 1.0
    # speed: speech length without leading/trailing silence
    a = np.abs(audio)
    loud = np.where(a > 0.02 * (a.max() or 1))[0]
    speech = (loud[-1] - loud[0]) / sr if len(loud) else 0.0
    spw = speech / max(len(want), 1)
    problems = []
    # stressed words (CAPS in the script) carry the joke or the twist: they must be heard exactly
    key = [words(w)[0] for w in text.split() if episode.emphasised(w) and words(w)]
    missing = [w for w in key if w not in heard]
    if missing:
        problems.append(f"key word missing: {', '.join(missing)}")
    if match < MIN_MATCH:
        problems.append(f"words differ ({match:.2f})")
    if len(want) >= 3 and not (MIN_SPW <= spw <= MAX_SPW):
        problems.append(f"speed {spw:.2f}s/word")
    # short lines: TTS models sometimes keep babbling after one or two words
    if speech > 0.9 + 0.6 * len(want):
        problems.append(f"too long ({speech:.1f}s for {len(want)} words)")
    return not problems, {"text": text, "heard": heard_text, "match": round(match, 2),
                          "sec_per_word": round(spw, 2), "problems": problems}


def main():
    import soundfile as sf
    ep_path, build = sys.argv[1:3]
    ep = episode.load(ep_path)
    timing = json.load(open(os.path.join(build, "timing.json")))
    full, full_sr = sf.read(os.path.join(build, "voice.wav"), dtype="float32")
    report, bad = [], 0
    for i, line in enumerate(ep["lines"]):
        if not line.get("speaker"):
            continue
        path = os.path.join(build, "lines", f"{i:03d}.wav")
        if os.path.exists(path):
            audio, sr = sf.read(path, dtype="float32")
        else:  # older builds have no per-line files: cut the line out of the mixed voice track
            t = timing["lines"][i]
            sr = full_sr
            audio = full[int(t["start"] * sr):int(t["speech_end"] * sr)]
        ok, d = check(audio, sr, line["text"])
        d.update(line=i, speaker=line["speaker"], start=round(timing["lines"][i]["start"], 2), ok=ok)
        report.append(d)
        bad += not ok
        print(("OK  " if ok else "BAD ") + f"{d['start']:6.2f}s {line['speaker']}: {line['text']!r} -> heard {d['heard']!r} {d['problems']}")
    json.dump(report, open(os.path.join(build, "voicecheck.json"), "w"), indent=1)
    print(f"{bad} of {len(report)} lines failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
