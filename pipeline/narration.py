"""Milo's narration: whole passages in one take, like a person telling a story, then cut into the script's lines.

Jeremy 22.12.2026: "klingt zu viel nach KI, die Betonung ist manchmal sehr künstlich" -> chose the Qwen3-TTS voice
"Aiden" out of five auditions. Speaking every sentence on its own restarts the melody each time, so consecutive lines
of a narrator (voices.json "narration") are spoken together, about 60 words per take. Whisper then finds the word
times; the take is cut in the pauses between the lines and the natural pause after each line is kept (lines/NNN.json).
The per-line "emotion" does not steer this voice, on purpose: it tells the whole passage in one mood.
"""
import difflib
import os
import re
import subprocess
import tempfile

import numpy as np
import soundfile as sf

import episode
import voicecheck

WORDS_PER_TAKE = 60
MIN_BLOCK, MIN_LINE = 0.9, 0.6   # share of the script words Whisper must hear, per take / per line
SPEED = (2.1, 3.8)               # plausible words per second
PITCH, PITCH_TOL = 136.0, 3.5    # Hz of the chosen audition; a take further away (semitones) sounds like someone else
MIN_GAP, MAX_GAP = 0.2, 0.8       # shortest and longest pause between two lines, seconds
BLOCK_GAP = 0.4                  # pause where two takes meet


def blocks(ep, narrators):
    """Lists of consecutive line indexes that are spoken in one take."""
    runs, cur = [], []
    for i, l in enumerate(ep["lines"]):
        ok = l.get("speaker") in narrators
        if cur and (not ok or l["speaker"] != ep["lines"][cur[-1]]["speaker"] or l.get("pause_before")
                    or l.get("interrupt")):
            runs.append(cur)
            cur = []
        if ok:
            cur.append(i)
    runs += [cur] if cur else []
    out = []
    for run in runs:
        n = [len(ep["lines"][i]["text"].split()) for i in run]
        k = max(1, round(sum(n) / WORDS_PER_TAKE))
        parts, acc = [[] for _ in range(k)], 0
        for i, w in zip(run, n):
            parts[min(k - 1, int((acc + w / 2) * k / sum(n)))].append(i)
            acc += w
        out += [p for p in parts if p]
    return out


class Qwen:
    def __init__(self):
        import torch
        from huggingface_hub import snapshot_download
        from qwen_tts import Qwen3TTSModel
        self.torch = torch
        # the folder, not the name: with a name transformers asks Hugging Face again, which fails offline
        folder = snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice")
        self.m = Qwen3TTSModel.from_pretrained(folder, device_map="cpu", dtype=torch.float32)

    def say(self, text, voice, attempt):
        self.torch.manual_seed(33 + 11 * attempt)
        # about 12 audio tokens a second; the limit stops a take that never ends
        w, sr = self.m.generate_custom_voice(text=text, speaker=voice["speaker"], language="English",
                                             instruct=voice["style"],
                                             max_new_tokens=int(12.5 * (len(text.split()) / 1.8 + 6)))
        return np.asarray(w[0], dtype=np.float32).reshape(-1), sr


def hear(audio, sr):
    """[(word, start, end)] in the spelling voicecheck compares with."""
    x = np.linspace(0, len(audio), int(len(audio) * 16000 / sr), endpoint=False)
    a16 = np.interp(x, np.arange(len(audio)), audio).astype(np.float32)
    segs, _ = voicecheck._whisper().transcribe(a16, language="en", beam_size=5, word_timestamps=True,
                                               condition_on_previous_text=False)
    out = []
    for s in segs:
        for w in s.words:
            out += [(t, float(w.start), float(w.end)) for t in voicecheck.words(w.word)]
    return out


def pitch(audio, sr):
    """Median pitch in Hz (autocorrelation of the loud 40 ms frames)."""
    n, f0 = int(0.04 * sr), []
    lo, hi = int(sr / 350), int(sr / 65)
    top = np.percentile(np.abs(audio), 95)
    for a in range(0, len(audio) - n - hi, n):
        x = audio[a:a + n + hi]
        if np.abs(x).max() < 0.4 * top:
            continue
        x = x - x.mean()
        c = np.array([np.dot(x[:n], x[k:k + n]) for k in range(lo, hi)])
        e = np.dot(x[:n], x[:n]) + 1e-9
        if c.max() / e > 0.6:
            first = np.where(c > 0.9 * c.max())[0][0]  # the shortest strong period, not a multiple of it
            f0.append(sr / (lo + first))
    return float(np.median(f0)) if f0 else 0.0


def quietest(audio, sr, a, b):
    """Middle of the quietest 40 ms between a and b (seconds)."""
    w = int(0.04 * sr)
    s, e = max(0, int(a * sr)), min(len(audio), int(b * sr))
    if e - s <= w:
        return (s + e) // 2
    en = np.convolve(audio[s:e] ** 2, np.ones(w), "valid")
    return s + int(np.argmin(en)) + w // 2


def cut(audio, sr, texts):
    """(line pieces with (start, end) samples, details). Pieces is None if the take does not fit the script."""
    heard = hear(audio, sr)
    want, owner = [], []
    for k, t in enumerate(texts):
        ws = voicecheck.words(episode.spoken(t))
        want += ws
        owner += [k] * len(ws)
    sm = difflib.SequenceMatcher(None, want, [h[0] for h in heard], autojunk=False)
    at = {}
    for a, b, n in sm.get_matching_blocks():
        at.update({a + j: heard[b + j] for j in range(n)})
    problems, share = [], len(at) / max(1, len(want))
    if share < MIN_BLOCK:
        problems.append(f"only {share:.2f} of the words heard")
    if len(heard) - len(at) > 3 + 0.1 * len(want):
        problems.append("extra words")
    for k, t in enumerate(texts):
        ids = [i for i, o in enumerate(owner) if o == k]
        if ids and sum(i in at for i in ids) / len(ids) < MIN_LINE:
            problems.append(f"line not heard: {t!r}")
        got = {want[i] for i in ids if i in at}
        for w in t.split():
            if episode.emphasised(w) and voicecheck.words(w) and voicecheck.words(w)[0] not in got:
                problems.append(f"key word missing: {w}")
    info = {"heard": " ".join(h[0] for h in heard), "share": share, "problems": problems}
    if not at or any("line not heard" in p for p in problems):
        return None, info
    edges = [0]
    for k in range(1, len(texts)):
        left = max((i for i in at if owner[i] < k), default=None)
        right = min((i for i in at if owner[i] >= k), default=None)
        if left is None or right is None:
            return None, info
        a, b = at[left][2], at[right][1]
        edges.append(quietest(audio, sr, min(a, b) - 0.12, max(a, b) + 0.12))
    last = at[max(at)][2]
    edges.append(min(len(audio), int((last + 0.6) * sr)))  # drop anything babbled after the last word
    if any(b - a < 0.15 * sr for a, b in zip(edges, edges[1:])):
        problems.append("cut points overlap")
        return None, info
    secs = (last - at[min(at)][1]) or 1
    info["wps"], info["pitch"] = len(want) / secs, pitch(audio, sr)
    if not SPEED[0] <= info["wps"] <= SPEED[1]:
        problems.append(f"speed {info['wps']:.2f} words/s")
    if info["pitch"] and abs(12 * np.log2(info["pitch"] / PITCH)) > PITCH_TOL:
        problems.append(f"pitch {info['pitch']:.0f} Hz")
    return list(zip(edges, edges[1:])), info


def trim(audio, sr):
    """(audio without silent ends, seconds of silence before, after)"""
    n = max(1, int(0.01 * sr))
    env = np.sqrt(np.convolve(audio ** 2, np.ones(n) / n, "same"))
    idx = np.where(env > 0.03 * np.percentile(env, 95))[0]
    if not len(idx):
        return audio, 0.0, 0.0
    a, b = max(0, idx[0] - int(0.03 * sr)), min(len(audio), idx[-1] + int(0.06 * sr))
    out = audio[a:b].copy()
    f = min(len(out) // 4, int(0.012 * sr))
    if f > 1:
        out[:f] *= np.linspace(0, 1, f)
        out[-f:] *= np.linspace(1, 0, f)
    return out, a / sr, (len(audio) - b) / sr


def faster(audio, sr, tempo):
    """Same voice and pitch, tempo times as fast (Rubber Band, which keeps speech natural up to about 1.3)."""
    if abs(tempo - 1) < 0.01:
        return audio
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.wav"), os.path.join(d, "b.wav")
        sf.write(a, audio, sr, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", a, "-af",
                        f"rubberband=tempo={tempo}:formant=preserved:pitchq=quality", "-c:a", "pcm_f32le", b], check=True)
        return sf.read(b, dtype="float32")[0]


def speak(engine, voice, texts, tries=5):
    """[(audio, natural pause after the line)], sample rate, problems of the take that was kept."""
    text = " ".join(re.sub(r"\s+", " ", episode.spoken(t)).strip() for t in texts)
    best = None
    for attempt in range(tries):
        audio, sr = engine.say(text, voice, attempt)
        pieces, d = cut(audio, sr, texts)
        print(f"  take {attempt + 1}: {'ok' if not d['problems'] else 'BAD'} share {d['share']:.2f} "
              f"{d.get('wps', 0):.2f} words/s {d.get('pitch', 0):.0f} Hz {d['problems']} heard: {d['heard']}", flush=True)
        # an odd pitch or tempo is a blemish, missing words are a fault
        hard = [p for p in d["problems"] if not p.startswith(("speed", "pitch"))]
        score = d["share"] - 0.3 * len(hard) - 0.05 * len(d["problems"])
        if pieces and (best is None or score > best[0]):
            best = (score, audio, sr, pieces, hard)
        if not d["problems"]:
            break
    if best is None:
        return None, None, ["no usable take"]
    _, audio, sr, pieces, hard = best
    loud = audio[np.abs(audio) > 0.02 * np.abs(audio).max()]
    audio = audio * (0.12 / (float(np.sqrt(np.mean(loud ** 2))) or 1.0))  # one level for the take, whispers stay soft
    peak = np.abs(audio).max()
    audio = audio * min(1.0, 0.95 / peak)
    cuts = [trim(audio[a:b], sr) for a, b in pieces]
    out, tempo = [], voice.get("tempo", 1.0)
    for k, (a, _, after) in enumerate(cuts):
        gap = min(MAX_GAP, max(MIN_GAP, after + cuts[k + 1][1])) if k + 1 < len(cuts) else BLOCK_GAP
        # the pauses shrink a little more than the words, that is what makes a storyteller sound brisk
        out.append((np.clip(faster(a, sr, tempo), -1, 1), round(float(gap / tempo ** 1.8), 3)))
    return out, sr, hard
