"""Turn rendered frames + voice into the final Short: captions, phone overlays, sound effects, music.

Usage: python assemble.py build/ep01 episodes/ep01.json [--frames DIR]
Reads  build/ep01/{frames/%04d.jpg, voice.wav, timing.json}
Writes build/ep01/{captions.ass, overlays/*.png, mix.wav, final.mp4} (1080x1920, H.264 + AAC)
"""
import json
import os
import re
import subprocess
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(__file__))
import darkness  # noqa: E402
import episode  # noqa: E402
import overlays  # noqa: E402
import music as music_lib  # noqa: E402
import sfx  # noqa: E402

SR = sfx.SR
W, H = 1080, 1920
SPEAKER_COLOURS = {  # ASS colours are &HBBGGRR
    "Milo": "&H0035A0FF", "Juno": "&H00FFB4C8", "Rook": "&H0050D060", "Theo": "&H00D0D020",
    "Ava": "&H0040C8FF",
}
YELLOW = "&H0000E5FF"
EMPH = "&H003050FF"  # red-orange: emphasis on the yellow word captions
FX_GAIN = 0.4  # all sound effects and ambience, after levelling: about -8 dB (Jeremy 24.12.2026: still too loud)
END_BLACK = 0.25  # seconds of black at the very end


# ---------------------------------------------------------------- captions
def ts(t):
    t = max(t, 0)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def chunk_words(words):
    """2–3 words per caption; break after punctuation so phrases stay together."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == 3 or (len(cur) >= 2 and re.search(r"[.,!?…]$", w)) or (len(cur) == 1 and re.search(r"[.!?…]$", w) and len(w) > 6):
            out.append(cur)
            cur = []
    if cur:
        if out and len(cur) == 1 and len(out[-1]) < 3:
            out[-1].extend(cur)
        else:
            out.append(cur)
    return out


CAPTION_FONT = os.environ.get("BH_CAPTION_FONT", "Fredoka One")  # downloaded into fonts/ by the workflows
FONTS_DIR = os.path.join(os.path.dirname(__file__), "..", "fonts")


def captions(timing, mode="word", low=()):
    """low = [(start, end)] while a chat window fills the middle: words move below it."""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{{FONT}},112,&H0040F2E8,&H0040F2E8,&H00000000,&H64000000,-1,0,0,0,100,100,1,0,1,9,3,5,120,160,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    out = [head]
    for line in timing["lines"]:
        if not line.get("speaker") or not line.get("text"):
            continue
        start = line["start"]
        end = min(line["speech_end"], line["end"])
        words = line["text"].split()
        groups = [[w] for w in words] if mode == "word" else chunk_words(words)
        weights = [sum(len(w) + 1 for w in g) for g in groups]
        t = start
        for gi, (g, wt) in enumerate(zip(groups, weights)):
            d = (end - start) * wt / sum(weights)
            parts = []
            for wi, w in enumerate(g):
                txt = w.replace("{", "(").replace("}", ")")
                if mode == "word" and txt not in ("I", "I'm", "I'll", "I've", "I'd"):
                    txt = txt.lower()
                if episode.emphasised(w):
                    parts.append("{\\c" + (EMPH if mode == "word" else YELLOW) + "\\fscx115\\fscy115}" + txt + "{\\r}")
                elif mode != "word" and gi == 0 and wi == 0 and line["speaker"] in SPEAKER_COLOURS:
                    parts.append("{\\c" + SPEAKER_COLOURS[line["speaker"]] + "}" + txt + "{\\r}")
                else:
                    parts.append(txt)
            pop = "{\\fscx70\\fscy70\\t(0,70,\\fscx108\\fscy108)\\t(70,140,\\fscx100\\fscy100)}"
            y = 0.86 if any(a < t + d and t < b for a, b in low) else 0.57
            pos = "{\\an5\\pos(" + f"{W // 2 - 20},{int(H * y)}" + ")}"
            out.append(f"Dialogue: 0,{ts(t)},{ts(t + d - 0.02)},Cap,,0,0,0,,{pos}{pop}{' '.join(parts)}\n")
            t += d
    font = "DejaVu Sans"
    ttfs = sorted(f for f in os.listdir(FONTS_DIR) if f.lower().endswith(".ttf")) if os.path.isdir(FONTS_DIR) else []
    if ttfs:
        font = os.environ.get("BH_CAPTION_FONT") or CAPTION_FONT
        try:  # use the downloaded font's real family name
            fam = subprocess.run(["fc-scan", "--format", "%{family[0]}", os.path.join(FONTS_DIR, ttfs[0])],
                                 capture_output=True, text=True, timeout=20).stdout.strip()
            font = fam or font
        except Exception:
            pass
    return "".join(out).replace("{FONT}", font)


# ---------------------------------------------------------------- audio
def load_mono(path):
    a, sr = sf.read(path, dtype="float32", always_2d=True)
    a = a.mean(axis=1)
    if sr != SR:
        x = np.linspace(0, len(a), int(len(a) * SR / sr), endpoint=False)
        a = np.interp(x, np.arange(len(a)), a).astype(np.float32)
    return a


def place(buf, clip, t, gain=1.0):
    i = int(t * SR)
    if i >= len(buf) or i < 0:
        return
    n = min(len(clip), len(buf) - i)
    buf[i:i + n] += clip[:n] * gain


def moving_avg(x, win):
    c = np.cumsum(np.concatenate([np.zeros(win // 2 + 1), x.astype(np.float64), np.zeros(win)]))
    return ((c[win:win + len(x)] - c[:len(x)]) / win).astype(np.float32)


def envelope(x, win):
    return np.sqrt(moving_avg(x * x, win))


def _even(clip, target=0.05, peak=0.45):
    """One-shot effects come from different libraries at very different levels (a sub drop was 13 dB louder than
    a light switch). Bring each to the same loudness over its audible part, with a peak cap
    (Jeremy 18.12.2026: "Soundeffekte zu laut")."""
    if not len(clip):
        return clip
    act = clip[np.abs(clip) > 0.02 * (np.max(np.abs(clip)) or 1)]
    rms = float(np.sqrt(np.mean(act ** 2))) if len(act) else 0.0
    if rms <= 1e-6:
        return clip
    g = min(target / rms, peak / float(np.max(np.abs(clip))))
    return clip * g


def _level_cap(x, cap, win=0.05, release=0.25):
    """Slow limiter: wherever the short-term level of x goes above cap, turn it down smoothly."""
    env = envelope(x, int(win * SR))
    g = np.minimum(1.0, cap / np.maximum(env, 1e-6))
    blk = int(0.01 * SR)
    nb = len(g) // blk + 1
    gb = np.ones(nb, dtype=np.float32)
    for b in range(nb):
        seg = g[b * blk:(b + 1) * blk]
        if len(seg):
            gb[b] = seg.min()
    k = max(1, int(release / 0.01))
    pad = np.concatenate([np.ones(k), gb, np.ones(k)])
    gmin = np.array([pad[b:b + 2 * k + 1].min() for b in range(nb)], dtype=np.float32)  # look ahead + hold
    gs = moving_avg(gmin, max(1, k // 2))
    gs = np.minimum(gs, gmin * 1.0 + (1 - gmin) * 0.5)  # smoothing must not undo most of the reduction
    t = np.arange(len(x)) / blk
    return x * np.interp(t, np.arange(nb), gs).astype(np.float32)


MUSIC_PAUSE = 2.5   # seconds of silence for "music": "stop" (a shot can set its own "music_pause")
LOOP_FROM = 4.0     # a repeated track starts again here, after its intro


def music_bed(m, n):
    """The track, repeated with a soft crossfade until it is n samples long."""
    fade, out = int(1.0 * SR), m[:n].copy()
    body = m[int(LOOP_FROM * SR):] if len(m) > int(3 * LOOP_FROM * SR) else m
    if len(body) <= 2 * fade:
        return np.tile(m, n // max(len(m), 1) + 1)[:n].copy()
    up = np.sqrt(np.linspace(0, 1, fade, dtype=np.float32))
    while len(out) < n:
        out = np.concatenate([out[:-fade], out[-fade:] * up[::-1] + body[:fade] * up, body[fade:]])
    return out[:n].copy()


def music_gain(n, stops):
    """Volume curve: a pause at every stop, then the music comes back and plays to the end of the video.

    Jeremy 22.12.2026: the music must not just stop before the end; a short pause for the drama is fine.
    A stop too close to the end for the music to come back is left out.
    """
    g = np.ones(n, dtype=np.float32)
    down, up = int(0.25 * SR), int(1.2 * SR)
    for t, pause in stops:
        a = int(t * SR)
        b = a + int(pause * SR)
        if b + up + 2 * SR > n:
            continue
        g[a:a + down] *= np.linspace(1, 0, down)
        g[a + down:b] = 0
        g[b:b + up] *= np.linspace(0, 1, up)
    return g


def mix_audio(ep, timing, build):
    dur = timing["duration"]
    n = int(dur * SR)
    voice = np.zeros(n, dtype=np.float32)
    v = load_mono(os.path.join(build, "voice.wav"))
    voice[: min(n, len(v))] = v[:n]

    fx = np.zeros(n, dtype=np.float32)
    music_stops = []
    for s in timing["shots"]:
        shot = ep["lines"][s["line"]]["shots"][s["shot"]]
        amb = shot.get("amb")  # ambience bed under the whole shot (wind, night, rain, room tone...)
        if amb:
            a = sfx.make(amb)
            i0, i1 = int(s["start"] * SR), min(n, int(s["end"] * SR))
            if len(a) and i1 > i0:
                a = np.tile(a, (i1 - i0) // len(a) + 1)[: i1 - i0].copy()
                f = min(len(a) // 3, int(0.3 * SR))
                if f > 1:
                    a[:f] *= np.linspace(0, 1, f)
                    a[-f:] *= np.linspace(1, 0, f)
                fx[i0:i1] += a * 0.15   # Jeremy 19.12.2026: "leisere Soundeffekte"
        for item in shot.get("sfx", []):
            name, off = item[0], item[1]
            vol = item[2] if len(item) > 2 else 1.0
            if name == "tick":
                clip = sfx.make("tick")
                t = s["start"] + off
                while t < s["end"] - 0.05:
                    place(fx, clip, t, 0.8)
                    t += 0.5
            else:
                place(fx, _even(sfx.make(name)) * vol, s["start"] + off)
        if shot.get("music") == "stop":
            music_stops.append((s["start"], min(4.0, float(shot.get("music_pause", MUSIC_PAUSE)))))

    music = np.zeros(n, dtype=np.float32)
    if ep.get("music"):
        track, credit = music_lib.pick(ep)
        if track:
            m = load_mono(track)
            start = int(ep.get("music_start", 0.0) * SR)
            m = m[start:]
            m = music_bed(m, n)
            fade_in = int(0.3 * SR)
            m[:fade_in] *= np.linspace(0, 1, fade_in)
            if credit:
                open(os.path.join(build, "credits.txt"), "w").write(credit + "\n")
                print(credit)
        else:
            m = sfx.music(ep["music"], dur)
        music[: min(n, len(m))] = m[:n]
        # the bed must stay a bed: tame stabs/drops in the track (the chosen song has a +20 dB hit at 1.8 s that
        # landed on every hook line, Jeremy 18.12.2026: "am Anfang buggt es")
        menv = envelope(music, int(0.05 * SR))
        if np.any(menv > 0):
            music = _level_cap(music, 1.6 * float(np.median(menv[menv > 1e-4])) if np.any(menv > 1e-4) else 1.0)
        # music bed ~20 dB under the voice peak level
        vref = np.percentile(np.abs(voice[voice != 0]), 99) if np.any(voice) else 0.5
        mref = np.percentile(np.abs(music), 99) or 1.0
        music *= (vref * 10 ** (-20 / 20) * 4) / mref
        # ducking: -6 dB while someone talks (smoothed)
        env = envelope(voice, int(0.05 * SR))
        talking = (env > 0.02).astype(np.float32)
        talking = moving_avg(talking, int(0.25 * SR))
        music *= 1.0 - 0.5 * np.clip(talking, 0, 1)
        music *= music_gain(n, music_stops)

    # effects sit under the voice: duck while someone talks, and never louder than ~ -9 dB below the voice level
    venv = envelope(voice, int(0.05 * SR))
    vact = venv[venv > 0.01]
    vlevel = float(np.median(vact)) if len(vact) else 0.1
    talk = moving_avg((venv > 0.02).astype(np.float32), int(0.3 * SR))
    fx *= 1.0 - 0.6 * np.clip(talk, 0, 1)
    fx = _level_cap(fx, vlevel * 0.4)   # Jeremy 19.12.2026: effects quieter again (was 0.55)
    fx *= FX_GAIN
    mix = voice + fx + music
    end_i = int(max(0, dur - END_BLACK) * SR)
    # loudness: aim around -14 LUFS (approximated by RMS of the active parts), peak <= -1 dBFS
    active = mix[np.abs(mix) > 1e-3]
    rms = float(np.sqrt(np.mean(active ** 2))) if len(active) else 0.1
    mix *= 10 ** (-12.5 / 20) / max(rms, 1e-6)
    peak = float(np.max(np.abs(mix))) or 1.0
    lim = 10 ** (-1.6 / 20)  # leaves room for inter-sample peaks after AAC
    if peak > lim:  # soft limit instead of hard clipping
        mix = np.tanh(mix / lim) * lim
    mix[end_i + int(0.3 * SR):] *= 0  # silence after the reverb tail of the last hit
    out = os.path.join(build, "mix.wav")
    sf.write(out, mix.astype(np.float32), SR)
    return out


# ---------------------------------------------------------------- video
# simple colour grades a shot can ask for with "grade"
GRADES = {
    "flashback": "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131:{en},vignette=PI/3.5:{en},"
                 "noise=alls=10:allf=t:{en}",
    "noir": "hue=s=0:{en},eq=contrast=1.25:brightness=-0.03:{en},vignette=PI/4:{en}",
    "dream": "gblur=sigma=2.5:{en},eq=saturation=1.3:brightness=0.06:{en},vignette=PI/4:{en}",
    "cold": "colorbalance=bs=0.18:bm=0.12:rs=-0.08:{en}",
    "warm": "colorbalance=rs=0.15:rm=0.08:bs=-0.1:{en}",
}


def chat_times(ep, timing):
    out = []
    for s in timing["shots"]:
        spec = ep["lines"][s["line"]]["shots"][s["shot"]].get("overlay") or {}
        if spec.get("type") == "chat":
            t0 = s["start"] + spec.get("at", 0.0)
            out.append((t0, max(s["end"], t0 + episode.overlay_hold(spec)) if spec.get("flow") else s["end"]))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    build, ep_path = args[0], args[1]
    frames = os.path.join(build, "frames")
    for a in sys.argv:
        if a.startswith("--frames="):
            frames = a.split("=", 1)[1]
    if "--frames" in sys.argv:
        frames = sys.argv[sys.argv.index("--frames") + 1]
    ep = episode.load(ep_path)
    timing = json.load(open(os.path.join(build, "timing.json")))
    dur, fps = timing["duration"], timing["fps"]

    ass = os.path.join(build, "captions.ass")
    open(ass, "w").write(captions(timing, ep.get("captions", "word"), chat_times(ep, timing)))
    audio = mix_audio(ep, timing, build)

    ov_dir = os.path.join(build, "overlays")
    os.makedirs(ov_dir, exist_ok=True)
    inputs, chain, last = [], [], "[base]"
    # base toy-look grade: punchier colours than the raw Cycles output (reference channels are very saturated)
    sat = ep.get("saturation", 1.3)
    chain.append(f"[0:v]scale={W}:{H}:flags=lanczos,setsar=1,eq=saturation={sat}:contrast=1.06[base0]")
    # cuts to another location get a short blur + light flash instead of a hard cut (Jeremy 17.12.2026)
    cuts = []
    prev = None
    for s in timing["shots"]:
        sh = ep["lines"][s["line"]]["shots"][s["shot"]]
        st = sh.get("set", ep.get("set", "town"))
        if prev is not None and st != prev and s["start"] > 0.2:
            cuts.append(s["start"])
        prev = st
    if cuts:
        win = "+".join(f"between(t,{c - 0.09:.3f},{c + 0.09:.3f})" for c in cuts)
        flash = "+".join(f"0.18*max(0,1-abs(t-{c:.3f})/0.12)" for c in cuts)
        chain.append(f"[base0]gblur=sigma=14:enable='{win}',eq=brightness='{flash}':eval=frame[base]")
    else:
        chain.append("[base0]null[base]")
    # camera-footage look ("grade": "camcorder"): grey-green, grainy, blinking REC + timestamp
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
    for gi, s in enumerate(timing["shots"]):
        shot = ep["lines"][s["line"]]["shots"][s["shot"]]
        g = shot.get("grade")
        t0, t1 = s["start"], s["end"]
        en = f"enable='between(t,{t0:.3f},{t1:.3f})'"
        if g in GRADES:
            chain.append(f"{last}{GRADES[g].format(en=en)}[g{gi}]")
            last = f"[g{gi}]"
            continue
        if g != "camcorder":
            continue
        stamp = shot.get("stamp", "12:00 AM").replace(":", "\\:")
        chain.append(
            f"{last}hue=s=0:{en},colorchannelmixer=rr=0.75:gg=1.0:bb=0.7:{en},"
            f"noise=alls=22:allf=t:{en},vignette=PI/4:{en},"
            f"drawtext=fontfile={font}:text='REC':fontcolor=red:fontsize=72:x=70:y=140:"
            f"enable='between(t,{t0:.3f},{t1:.3f})*lt(mod(t,1),0.6)',"
            f"drawtext=fontfile={font}:text='{stamp}':fontcolor=white:fontsize=60:x=w-tw-70:y=146:{en}"
            f"[g{gi}]")
        last = f"[g{gi}]"
    extra = []
    if darkness.used(ep):   # failing eyes: a black edge closes in, under captions and overlays
        raw = os.path.join(build, "dark.gray")
        dw, dh = darkness.write_video(ep, timing, raw)
        extra = ["-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{dw}x{dh}", "-r", str(fps), "-i", raw]
        idx = 2 + sum(1 for s in timing["shots"] if ep["lines"][s["line"]]["shots"][s["shot"]].get("overlay"))   # after frames, overlays, audio
        chain.append(f"[{idx}:v]scale={W}:{H}:flags=bicubic,format=gbrp[dk]")
        chain.append(f"{last}format=gbrp[dkb]")
        chain.append("[dkb][dk]blend=all_mode=multiply:eof_action=repeat,format=yuv420p[dark]")
        last = "[dark]"
    # start time of every overlay, so a "flow" overlay can make way for the next one
    ov_starts = sorted(s["start"] + ep["lines"][s["line"]]["shots"][s["shot"]]["overlay"].get("at", 0.0)
                       for s in timing["shots"] if ep["lines"][s["line"]]["shots"][s["shot"]].get("overlay"))
    k = 0
    for s in timing["shots"]:
        shot = ep["lines"][s["line"]]["shots"][s["shot"]]
        spec = shot.get("overlay")
        if not spec:
            continue
        k += 1
        png = overlays.render(spec, os.path.join(ov_dir, f"ov{k:02d}.png"))
        t0, t1 = s["start"] + spec.get("at", 0.0), s["end"]
        if spec.get("flow"):
            t1 = min(max(t1, t0 + episode.overlay_hold(spec)), dur)
            t1 = min([t1] + [x for x in ov_starts if x > t0 + 0.01])
        inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{t1 - t0 + 0.1:.3f}", "-i", png]
        idx = k  # input 0 is the frames, overlay k is input k
        notif = spec["type"] == "notification"
        # fade in 0.15 s; notification slides down from above, chat pops in place
        chain.append(f"[{idx}:v]format=rgba,fade=in:st=0:d=0.15:alpha=1,setpts=PTS+{t0:.3f}/TB[o{k}]")
        y = f"'if(lt(t,{t0 + 0.15:.3f}),-120+120*(t-{t0:.3f})/0.15,0)'" if notif else "0"
        chain.append(f"{last}[o{k}]overlay=x=0:y={y}:eof_action=pass:enable='between(t,{t0:.3f},{t1:.3f})'[v{k}]")
        last = f"[v{k}]"
    ass_esc = ass.replace(":", "\\:").replace("'", "\\'")
    fdir = os.path.abspath(FONTS_DIR).replace(":", "\\:")
    fonts_opt = f":fontsdir='{fdir}'" if os.path.isdir(FONTS_DIR) else ""
    chain.append(f"{last}subtitles='{ass_esc}'{fonts_opt}[cap]")
    end_t = max(0, dur - END_BLACK)
    last_shot = ep["lines"][timing["shots"][-1]["line"]]["shots"][timing["shots"][-1]["shot"]]
    if last_shot.get("end") == "black":
        chain.append(f"[cap]drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='gte(t,{end_t:.3f})'[outv]")
    else:
        chain.append("[cap]null[outv]")

    out = os.path.join(build, "final.mp4")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-framerate", str(fps), "-i", os.path.join(frames, "%04d.jpg")] + inputs + [
        "-i", audio] + extra + [
        "-filter_complex", ";".join(chain),
        "-map", "[outv]", "-map", f"{k + 1}:a",
        "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "5M", "-bufsize", "10M",
        # 2-minute episodes at crf 20 reached 116 MB; the renders branch (git) refuses files over 100 MB
        "-pix_fmt", "yuv420p", "-r", str(fps),
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
