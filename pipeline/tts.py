"""Generate the voice track for an episode.

Usage: python tts.py episodes/ep01.json build/ep01 [--shard=k/n --part=narration|others]
Milo's narration ("narration" in voices.json, Qwen3-TTS) is spoken in whole passages, see narration.py;
the other characters line by line with the engine below. The two need different packages, hence --part.
With --shard only every n-th passage or line is synthesized into build/ep01/lines/ (for parallel jobs);
without it, existing line files are reused and the rest is synthesized, then the timeline is built.
Writes build/ep01/voice.wav and build/ep01/timing.json (line and shot times).

Engine: env TTS_ENGINE (then also for the narration), else "engine" in voices.json (chatterbox): chatterbox, kokoro or pocket.
pocket and chatterbox download their models from Hugging Face on first use.
Voices per character are set in voices.json next to this file.
"""
import json
import os
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(__file__))
import episode  # noqa: E402
import narration  # noqa: E402

HERE = os.path.dirname(__file__)
FPS = 24
GAP = 0.12  # default silence between lines, seconds
SR = 24000
VOICES = json.load(open(os.path.join(HERE, "voices.json")))


def resample(audio, sr):
    if sr == SR:
        return audio.astype(np.float32)
    x = np.linspace(0, len(audio), int(len(audio) * SR / sr), endpoint=False)
    return np.interp(x, np.arange(len(audio)), audio).astype(np.float32)


class Kokoro:
    def __init__(self):
        from kokoro_onnx import Kokoro as K
        d = os.environ.get("KOKORO_DIR", os.path.join(HERE, "..", "models"))
        self.k = K(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"))

    def say(self, text, voice, line=None, attempt=0):
        audio, sr = self.k.create(text, voice=voice["voice"], speed=voice.get("speed", 1.0), lang="en-us")
        return resample(audio, sr)


class Pocket:
    def __init__(self):
        from pocket_tts import TTSModel
        self.m = TTSModel.load_model()
        self.states = {}

    def say(self, text, voice, line=None, attempt=0):
        v = voice["voice"]
        if v not in self.states:
            self.states[v] = self.m.get_state_for_audio_prompt(v)
        return resample(self.m.generate_audio(self.states[v], text).numpy(), self.m.sample_rate)


class Chatterbox:
    def __init__(self):
        from chatterbox.tts import ChatterboxTTS
        self.m = ChatterboxTTS.from_pretrained(device="cpu")

    def seed(self, n):
        import torch
        torch.manual_seed(1234 + 97 * n)

    def say(self, text, voice, line=None, attempt=0):
        # reference recording of the character (cloned timbre); the acting comes from the line's emotion
        ref = voice.get("voice")
        if ref and not os.path.isabs(ref):
            ref = os.path.join(HERE, "..", ref)
        ex, cfg = episode.EMOTIONS[episode.emotion(line or {})]
        boost = (line or {}).get("_boost", 0.0)
        ex = min(1.6, ex * voice.get("intensity", 1.0) + boost)
        cfg = max(0.18, cfg - boost * 0.3)  # slower, more drawn-out delivery on the hook
        if len(text.split()) <= 3 and not boost:  # very short lines + strong emotion make Chatterbox babble
            ex, cfg = min(ex, 0.9), max(cfg, 0.4)
        # Jeremy 17.12.2026: "meistens bugt die Stimme am Anfang" - very high exaggeration makes Chatterbox
        # stutter/garble, worst on the first lines (strongest emotion). Cap it, and the opening lines harder.
        ex = min(ex, 1.05)
        if (line or {}).get("_index", 99) <= 2:
            ex, cfg = min(ex, 0.85), max(cfg, 0.35)
        ex = max(0.4, ex - 0.12 * attempt)  # each retry acts a little calmer (voice check still applies)
        wav = self.m.generate(text, audio_prompt_path=ref, exaggeration=ex, cfg_weight=cfg)
        return resample(wav.squeeze(0).numpy(), self.m.sr)


ENGINES = {"kokoro": Kokoro, "pocket": Pocket, "chatterbox": Chatterbox}


def frames(seconds):
    return max(1, int(round(seconds * FPS)))


def line_wav(out_dir, i):
    return os.path.join(out_dir, "lines", f"{i:03d}.wav")


MAX_TRIES = 5
FAILED = []  # lines that never passed the voice check


def _checker():
    """voicecheck.check if Whisper is installed (VOICE_CHECK=0 turns it off), else None."""
    if os.environ.get("VOICE_CHECK", "1") == "0":
        return None
    try:
        import faster_whisper  # noqa: F401
        import voicecheck
        return voicecheck.check
    except ImportError:
        print("voice check skipped: faster-whisper is not installed")
        return None


def synth(engine, voices, line):
    """Speak one line; with the voice check, retry until Whisper hears the script (best try wins)."""
    v = voices.get(line["speaker"], voices.get("Narrator"))
    check = _checker()
    best = None
    for attempt in range(MAX_TRIES if check else 1):
        if hasattr(engine, "seed"):
            engine.seed(attempt)
        audio = engine.say(episode.spoken(line["text"]), v, line, attempt=attempt)
        if not check:
            break
        ok, d = check(audio, SR, line["text"])
        print(f"  try {attempt + 1}: {'ok' if ok else 'BAD'} {line['text']!r} -> {d['heard']!r} {d['problems']}")
        score = d["match"] - 0.5 * len(d["problems"])
        if best is None or score > best[0]:
            best = (score, audio, ok)
        if ok:
            break
    if check:
        audio = best[1]
        if not best[2]:
            FAILED.append(line["text"])
            print(f"ERROR: no clean take after {MAX_TRIES} tries: {line['text']!r}")
    # trim the noisy lead-in some takes start with, and fade edges so no click/garble at the start
    if len(audio) > SR // 2:
        env = np.abs(audio)
        thr = max(0.02, float(np.percentile(env, 90)) * 0.08)
        idx = np.where(env > thr)[0]
        if len(idx):
            audio = audio[max(0, idx[0] - int(0.03 * SR)):]
        n = min(len(audio) // 4, int(0.025 * SR))
        if n > 1:
            audio = audio.copy()
            audio[:n] *= np.linspace(0, 1, n)
            audio[-n:] *= np.linspace(1, 0, n)
    # even out loudness between lines and characters (whispers stay a bit quieter)
    rms = float(np.sqrt(np.mean(audio ** 2))) if len(audio) else 0.0
    if rms > 1e-4:
        target = 0.07 if episode.emotion(line) == "whisper" else 0.1
        audio = np.clip(audio * (target / rms), -1.0, 1.0)
    return audio.astype(np.float32)


def narrate(ep, out_dir, todo):
    """Speak passages (lists of line indexes) of a narrator and write one file + pause per line."""
    engine, todo = narration.Qwen(), list(todo)
    for ids in todo:  # grows when a passage has to be split
        voice = VOICES["narration"][ep["lines"][ids[0]]["speaker"]]
        texts = [ep["lines"][i]["text"] for i in ids]
        print(f"passage {ids[0]}-{ids[-1]}: {sum(len(t.split()) for t in texts)} words", flush=True)
        takes, sr, problems = narration.speak(engine, voice, texts)
        if problems and len(ids) > 1:  # shorter passages are easier: try again in two halves
            todo += [ids[:len(ids) // 2], ids[len(ids) // 2:]]
            continue
        if problems:
            FAILED.extend(f"lines {ids[0]}-{ids[-1]}: {p}" for p in problems)
        for i, (audio, gap) in zip(ids, takes or []):
            sf.write(line_wav(out_dir, i), resample(audio, sr), SR)
            json.dump({"gap": gap}, open(line_wav(out_dir, i)[:-4] + ".json", "w"))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    ep_path, out_dir = args[:2]
    os.makedirs(os.path.join(out_dir, "lines"), exist_ok=True)
    ep = episode.load(ep_path)
    # Jeremy 17.12.2026: whole video acted like the hook sample but less (10:08 "too exaggerated, a bit less")
    spoken_k = 0
    for l in ep["lines"]:
        if l.get("speaker"):
            # Jeremy 18.12.2026: plain story lines sounded overdone ("voll übertrieben: the sign guy messed up").
            # Only the dramatic moments get the extra push; telling lines stay natural.
            if episode.emotion(l) in ("shocked", "angry", "excited", "laugh", "nervous"):
                l.setdefault("_boost", 0.15)
            spoken_k += 1
            l["_index"] = spoken_k
    name = os.environ.get("TTS_ENGINE", VOICES.get("engine", "kokoro"))
    voices = VOICES[name]
    engine = None
    narrators = {} if os.environ.get("TTS_ENGINE") else VOICES.get("narration", {})
    passages = narration.blocks(ep, narrators)

    # --shard=k/n: only synthesize every n-th spoken line (k, k+n, ...) and stop; lets jobs run in parallel
    if "shard" in opts:
        k, n = map(int, opts["shard"].split("/"))
        part = opts.get("part", "others")
        spoken_ids = [i for i, l in enumerate(ep["lines"]) if l.get("speaker") and l["speaker"] not in narrators]
        if part == "narration":
            if passages[k::n]:
                narrate(ep, out_dir, passages[k::n])
            spoken_ids = []
        elif spoken_ids[k::n]:
            engine = ENGINES[name]()
        for i in spoken_ids[k::n]:
            sf.write(line_wav(out_dir, i), synth(engine, voices, ep["lines"][i]), SR)
        print(f"shard {k}/{n} {part}: {len(passages[k::n]) if part == 'narration' else len(spoken_ids[k::n])}")
        if FAILED:  # never ship a garbled line: stop the episode here
            sys.exit(f"voice check failed for {len(FAILED)} line(s): {FAILED}")
        return

    todo = [ids for ids in passages if not all(os.path.exists(line_wav(out_dir, i)) for i in ids)]
    if todo:
        narrate(ep, out_dir, todo)
        if FAILED:
            sys.exit(f"voice check failed: {FAILED}")

    # 1) place every line on a timeline (frames). Lines may overlap when "interrupt" is set.
    placed, f, prev_speech_end, prev_start = [], 0, 0, 0
    for i, line in enumerate(ep["lines"]):
        f += frames(line.get("pause_before", 0)) if line.get("pause_before") else 0
        if line.get("speaker"):
            if os.path.exists(line_wav(out_dir, i)):  # made by a shard job
                audio, _ = sf.read(line_wav(out_dir, i), dtype="float32")
            else:
                engine = engine or ENGINES[name]()
                audio = synth(engine, voices, line)
                sf.write(line_wav(out_dir, i), audio, SR)
            if line.get("interrupt") and placed:
                f = max(prev_start + frames(0.4), prev_speech_end - frames(line.get("overlap", 0.3)))
            n = frames(len(audio) / SR)
        else:
            audio = np.zeros(0, dtype=np.float32)
            n = frames(line.get("duration", 1.0))
        placed.append((f, n, audio))
        prev_start, prev_speech_end = f, f + n
        # keep the line on screen long enough to read its phone overlay
        gap = line.get("gap", 0.3 if narrators else GAP)  # the calmer narrator needs a breath after other voices
        if line.get("speaker") in narrators and os.path.exists(line_wav(out_dir, i)[:-4] + ".json"):
            gap = max(line.get("gap", 0), json.load(open(line_wav(out_dir, i)[:-4] + ".json"))["gap"])
        slot = max(n + frames(gap), frames(episode.overlay_need(line)))
        f = f + slot
    total = max(placed[-1][0] + placed[-1][1] + frames(ep.get("tail", 0.6)), f)

    # 2) mix the audio and work out line windows (a line lasts until the next one starts)
    mix = np.zeros(int(total / FPS * SR) + SR, dtype=np.float32)
    lines, shots = [], []
    for li, (line, (f0, n, audio)) in enumerate(zip(ep["lines"], placed)):
        a = int(f0 / FPS * SR)
        mix[a:a + len(audio)] += audio
        f1 = placed[li + 1][0] if li + 1 < len(placed) else total
        lines.append({"start": f0 / FPS, "end": f1 / FPS, "speech_end": (f0 + n) / FPS,
                      "speaker": line.get("speaker"), "text": line.get("text", "")})
        weights = [s["weight"] for s in line["shots"]]
        span = f1 - f0
        bounds = [f0 + round(span * sum(weights[:i]) / sum(weights)) for i in range(len(weights) + 1)]
        for si in range(len(weights)):
            shots.append({"start": bounds[si] / FPS, "end": bounds[si + 1] / FPS, "line": li, "shot": si})
    mix = mix[: int(total / FPS * SR)]
    peak = float(np.max(np.abs(mix))) or 1.0
    sf.write(os.path.join(out_dir, "voice.wav"), mix * min(1.0, 0.95 / peak), SR)
    json.dump({"fps": FPS, "duration": total / FPS, "engine": name, "lines": lines, "shots": shots},
              open(os.path.join(out_dir, "timing.json"), "w"), indent=1)
    print(f"voice ({name}): {total / FPS:.1f}s, {len(lines)} lines, {len(shots)} shots")


if __name__ == "__main__":
    main()
