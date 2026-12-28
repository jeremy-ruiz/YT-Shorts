"""Nightloop: turns a voice take into a timeline, and frames + sound into the finished Short.

Usage: assemble.py timing take.wav take.json build_dir    writes timing.json + voice.wav
       assemble.py video  build_dir frames_dir out.mp4    needs the output of the first step
"""
import difflib
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR, FPS = 48000, 24
# one fixed gain: automatic levelling would pull the quiet pauses, and with them the effects, up again
LEVEL = "volume=3dB,alimiter=limit=0.84:level=false"
LIB = os.path.join(HERE, "..", "sfx", "lib")
EP = json.load(open(os.path.join(HERE, "nl01.json")))
TEMPO = float(os.environ.get("NL_TEMPO", 1.0))
# seconds of silence after each line, and the shot that starts with it
AFTER = [.35, .25, .35, .55, .30, .35, 1.35, .25, .45, .45, .30, 1.15]
LEAD = .12
SHOT_OF = {0: "s1", 1: "s2", 2: "s3", 3: "s5", 4: "s6", 5: "s7", 6: "s8", 7: "s9", 8: "s10", 9: "s11", 10: "s12"}


def load(path, tempo=1.0):
    af = ["-af", f"rubberband=tempo={tempo}:formant=preserved:pitchq=quality"] if abs(tempo - 1) > .01 else []
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, *af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


def write(path, x):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac",
                    str(1 if x.ndim == 1 else 2), "-i", "-", "-c:a", "pcm_s16le", path],
                   input=np.clip(x, -1, 1).astype(np.float32).tobytes(), check=True)


def tighten(a, heard, most=.40):
    """Shortens every pause inside the take to at most `most` seconds, always cutting at its quietest place."""
    env = np.sqrt(np.convolve(a ** 2, np.ones(960) / 960, "same"))
    quiet = env < max(.006, .035 * env.max())
    keep, i = np.ones(len(a), bool), 0
    edge = np.flatnonzero(np.diff(np.r_[0, quiet.astype(np.int8), 0]))
    for lo, hi in edge.reshape(-1, 2):
        cut = (hi - lo) - int(most * SR)
        if cut > 0:
            m = lo + int(most * SR * .6)  # the breath out stays longer than the breath in
            keep[m:m + cut] = False
    new = np.cumsum(keep) / SR
    at = lambda t: float(new[min(len(new) - 1, max(0, int(t * SR)))])  # noqa: E731
    return a[keep], [(w, at(s), at(e)) for w, s, e in heard]


def timing(take, words, build):
    a = load(take, TEMPO)
    heard = [(norm(w), s / TEMPO, e / TEMPO) for w, s, e in json.load(open(words))]
    heard = [({"ren": "wren", "to": "two"}.get(w, w), s, e) for w, s, e in heard]
    a, heard = tighten(a, heard)
    want = [(norm(w), i, w) for i, l in enumerate(EP["lines"]) for w in l.split()]
    sm = difflib.SequenceMatcher(None, [w[0] for w in want], [h[0] for h in heard], autojunk=False)
    at = {m.a + k: heard[m.b + k] for m in sm.get_matching_blocks() for k in range(m.size)}
    print("matched", len(at), "of", len(want), "missing:", [want[i][2] for i in range(len(want)) if i not in at])
    # unheard words share the gap between their neighbours
    pos = []
    for i in range(len(want)):
        if i in at:
            pos.append(list(at[i][1:]))
        else:
            l = next((at[j][2] for j in range(i - 1, -1, -1) if j in at), 0)
            r = next((at[j][1] for j in range(i + 1, len(want)) if j in at), l + .3)
            pos.append([l, max(r, l + .05)])
    env = np.sqrt(np.convolve(a ** 2, np.ones(960) / 960, "same"))
    out, t, lines = [], LEAD, []
    n = len(EP["lines"])
    span = [[pos[i] for i in range(len(want)) if want[i][1] == k] for k in range(n)]
    cut = [0]
    for k in range(1, n):
        lo, hi = int((span[k - 1][-1][1] - .10) * SR), int((span[k][0][0] + .10) * SR)
        cut.append(lo + int(np.argmin(env[lo:max(hi, lo + 100)])))
    cut.append(min(len(a), int((span[-1][-1][1] + .5) * SR)))
    voice = np.zeros(int(90 * SR), np.float32)
    for k in range(n):
        p = a[cut[k]:cut[k + 1]].copy()
        loud = np.where(env[cut[k]:cut[k + 1]] > .015)[0]
        i0, i1 = max(0, loud[0] - 1400), min(len(p), loud[-1] + 3400)
        p = p[i0:i1]
        p[:500] *= np.linspace(0, 1, 500)
        p[-1500:] *= np.linspace(1, 0, 1500)
        s = int(t * SR)
        voice[s:s + len(p)] += p
        off = t - (cut[k] + i0) / SR
        ws = [[want[i][2], round(pos[i][0] + off, 3), round(pos[i][1] + off, 3)] for i in range(len(want)) if want[i][1] == k]
        for x in ws:  # the word list sometimes starts a word inside the pause before it
            x[1] = round(max(x[1], t + .02), 3)
        lines.append({"start": round(t, 3), "end": round(t + len(p) / SR, 3), "words": ws})
        t += len(p) / SR + AFTER[k]
    dur = round(t * FPS) / FPS
    q = lambda x: round(x * FPS) / FPS  # noqa: E731
    shots = []
    for k, sid in SHOT_OF.items():
        shots.append({"id": sid, "start": 0.0 if k == 0 else q(lines[k]["start"] - .12), "cues": {}})
    w = lambda k, name: next(x[1] for x in lines[k]["words"] if norm(x[0]) == name)  # noqa: E731
    # the third line is two pictures: the button, then the display
    but = q(w(2, "but") - .15)
    shots.insert(3, {"id": "s4", "start": but, "cues": {}})
    # the doors need a moment before the line "Floor minus one"
    by = {s["id"]: s for s in shots}
    for s, nx in zip(shots, shots[1:] + [None]):
        s["end"] = nx["start"] if nx else dur
    c = lambda sid, name, t: by[sid]["cues"].__setitem__(name, round(t - by[sid]["start"], 3))  # noqa: E731
    c("s1", "fade", w(0, "forgot") - .1)
    c("s2", "off", w(1, "gone") - .05)
    c("s2", "shut", by["s2"]["end"] - 2.05)
    # a cut to her boots while he talks about her, back to the wall for "now her picture is gone"
    by["s2"]["cues"]["boots"] = [round(q(lines[1]["words"][3][1] - .08) - by["s2"]["start"], 3),
                                 round(q(w(1, "now") - .10) - by["s2"]["start"], 3)]
    c("s3", "on", w(2, "basement") - .2)
    c("s4", "jump", w(2, "does") - .15)
    c("s5", "open", w(3, "one") - .1)
    c("s6", "pan", w(4, "that's") + 0 if False else [x[1] for x in lines[4]["words"] if norm(x[0]) == "that's"][2] - .1)
    c("s8", "off", lines[6]["end"] + .15)
    c("s10", "turn", lines[8]["words"][4][1])
    c("s11", "two", w(9, "two") - .05)
    c("s12", "a", w(10, "turn"))
    c("s12", "b", lines[10]["words"][9][1])
    json.dump({"fps": FPS, "duration": dur, "shots": shots, "lines": lines}, open(os.path.join(build, "timing.json"), "w"), indent=1)
    write(os.path.join(build, "voice.wav"), voice[:int(dur * SR)])
    for s in shots:
        print(s)
    print("duration", dur, "frames", round(dur * FPS))


# ---- sound -------------------------------------------------------------------------------------------------------
def verb(x, secs=2.2, wet=.35, seed=1):
    n = int(secs * SR)
    ir = np.random.default_rng(seed).normal(size=n) * np.exp(-np.linspace(0, 6.5, n))
    ir = np.convolve(ir, np.ones(5) / 5, "same")
    N = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:len(x)]
    return (1 - wet) * x + wet * y / (np.abs(y).max() + 1e-9) * np.abs(x).max()


def tone(f, d, dec, parts=((1, 1), (2.76, .35), (5.4, .14))):
    t = np.arange(int(d * SR)) / SR
    return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * dec * m ** .6) for m, a in parts) * np.minimum(1, t / .003)


def lowpass(x, hz):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / hz) ** 4), len(x))


def sound(T, voice):
    n = len(voice)
    S = {s["id"]: s for s in T["shots"]}
    cue = lambda sid, c: S[sid]["start"] + S[sid]["cues"][c]  # noqa: E731
    bus = {"amb": np.zeros(n), "fx": np.zeros(n), "mus": np.zeros(n)}

    def put(b, x, t, g=1.0):
        s = int(t * SR)
        if s < 0:
            x, s = x[-s:], 0
        x = x[:max(0, n - s)]
        bus[b][s:s + len(x)] += g * x

    def clip(name, peak=1.0, start=0, length=None):
        x = load(os.path.join(LIB, name + ".ogg"))[int(start * SR):]
        if length:
            x = x[:int(length * SR)]
            f = min(len(x) // 3, int(.15 * SR))
            x[-f:] *= np.linspace(1, 0, f)
        return x / (np.abs(x).max() + 1e-9) * peak

    def bed(name, a, b, g, fi=.4, fo=.6):
        x = clip(name)
        m = int((b - a) * SR)
        x = np.tile(x, m // len(x) + 1)[:m]
        x = x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * g
        x[:int(fi * SR)] *= np.linspace(0, 1, int(fi * SR))
        x[-int(fo * SR):] *= np.linspace(1, 0, int(fo * SR))
        put("amb", x, a)

    D, op, shut = T["duration"], cue("s5", "open"), cue("s2", "shut")
    bed("amb_room", 0, shut + 1.6, .012)
    bed("amb_hum", shut, D, .020)
    bed("amb_waves", op, S["s11"]["start"] + 1.0, .021, 1.2, 1.0)
    bed("amb_wind", op, S["s11"]["start"] + 1.0, .012, 1.0, 1.0)
    # effects
    ding = verb(tone(1046, 2.2, 3.2) + .8 * np.pad(tone(831, 2.0, 3.0), (int(.2 * SR), 0))[:int(2.2 * SR)], 1.6, .3) * .5
    put("fx", clip("reverse_whoosh", .30), cue("s1", "fade") - .3)
    put("fx", tone(1568, 1.6, 4) * .10, cue("s1", "fade") + .8)
    put("fx", clip("switch_off", .4), cue("s2", "off") - .12)
    put("fx", clip("sub_drop", .5), cue("s2", "off"))
    put("fx", lowpass(clip("servo", .6, 0, 1.7), 1800), shut, .6)
    put("fx", lowpass(clip("slam", .8), 900), shut + 1.75, .6)
    put("fx", clip("lever", .5), cue("s3", "on"))
    put("fx", tone(620, .5, 9) * .25, cue("s3", "on"))
    put("fx", clip("rumble", .55), cue("s4", "jump") - .1)
    put("fx", clip("creak", .22), cue("s4", "jump") + .35)
    put("fx", ding, op - .75, .8)
    put("fx", lowpass(clip("servo", .6, 0, 1.6), 1800), op, .6)
    put("fx", clip("riser_real", .2), op - .2)
    put("fx", clip("switch_off", .75), cue("s8", "off") + .1)
    put("fx", clip("sub_drop", .42), cue("s8", "off") + .22)
    rng = np.random.default_rng(5)
    for t in np.arange(S["s9"]["start"] + .2, S["s11"]["start"], .47):  # drips from the wet floor
        put("fx", verb(tone(rng.uniform(900, 1500), .4, 22, ((1, 1), (1.6, .3))), 1.0, .5) * .10, t + rng.uniform(-.1, .1))
    put("fx", clip("hit_creepy", .45), S["s9"]["start"] + 1.0)
    put("fx", lowpass(clip("servo", .5, 0, 1.4), 1500), S["s11"]["start"] - .3, .6)
    put("fx", tone(330, .5, 7) * .35, cue("s11", "two"))
    put("fx", tone(311, .7, 6) * .35, cue("s11", "two") + .14)
    put("fx", clip("breathing", .55, 0, 2.6), S["s11"]["end"] - .55)
    for c, f in (("a", 440), ("b", 349)):
        put("fx", clip("lever", .4), cue("s12", c))
        put("fx", verb(tone(f, 1.2, 4), 1.4, .35) * .28, cue("s12", c))
    # music: a broken music box over a low drone, both made here (no licence needed)
    t = np.arange(n) / SR
    dr = sum(a * np.sin(2 * np.pi * f * t + 1.5 * np.sin(2 * np.pi * r * t)) for f, a, r in
             ((55, 1, .07), (82.4, .55, .05), (110.4, .35, .09), (130.8, .22, .06), (164.4, .10, .11)))
    swell = np.interp(t, [0, 2, shut, cue("s4", "jump"), op, S["s7"]["start"], cue("s8", "off"), cue("s8", "off") + .3, S["s9"]["start"] + 1, cue("s11", "two"), D],
                      [.35, .5, .6, .9, .55, .7, .8, .12, .7, 1.1, 1.0])
    put("mus", dr * swell * .030, 0)
    notes = [659.3, 523.3, 587.3, 493.9, 523.3, 440, 493.9, 415.3]
    k, tt = 0, .05
    while tt < D - .3:
        quiet = cue("s8", "off") - .1 < tt < S["s9"]["start"] + 1.0
        if not quiet:
            slow = 1 + .5 * (tt > cue("s8", "off"))
            det = 2 ** (rng.normal(0, 9 + 14 * (tt > cue("s8", "off"))) / 1200)
            put("mus", tone(notes[k % 8] * det, 2.0, 3.4, ((1, 1), (3.0, .25), (6.1, .08))) * (.050 if k % 2 == 0 else .036), tt)
        else:
            slow = 1
        k += 1
        tt += .56 * slow
    bus["mus"] = verb(bus["mus"], 3.0, .40, 3)
    hb = lowpass(np.sin(2 * np.pi * 48 * np.arange(int(.22 * SR)) / SR) * np.exp(-np.arange(int(.22 * SR)) / SR * 16), 200)
    x = S["s11"]["start"] + .2
    while x < D - .2:  # heartbeat, a little faster each time
        put("fx", hb, x, .55), put("fx", hb, x + .24, .38)
        x += lerp_beat(x, S["s11"]["start"], D)
    # voice first: everything else ducks under it
    v = voice / (np.sqrt(np.mean(voice[np.abs(voice) > .02] ** 2)) + 1e-9) * .15
    v = np.tanh(v * 1.25) / 1.25
    v = v + .10 * (verb(v, .5, 1.0, 8))  # a hint of the small metal cabin
    e = np.convolve(np.abs(v), np.ones(4800) / 4800, "same")
    duck = 1 - .5 * np.clip(e / .05, 0, 1)
    # Jeremy, 28.12.: sounds were too loud. Effects sit far under the voice and are capped, also between the lines.
    fx = bus["fx"] * .20 * duck
    loud = np.sqrt(np.convolve(fx ** 2, np.ones(2400) / 2400, "same"))
    fx = fx * np.minimum(1, .030 / (loud + 1e-9))
    rest = bus["amb"] * .45 * (1 - .35 * (1 - duck)) + fx + bus["mus"] * .65 * duck
    mix = v + rest
    f = int(.06 * SR)
    mix[-f:] *= np.linspace(1, 0, f)
    wide = lowpass(np.roll(rest, int(.011 * SR)) - rest, 6000) * .30  # gentle width, voice stays in the middle
    return np.stack([mix + wide, mix - wide], -1)


def lerp_beat(x, a, b):
    return .95 - .25 * (x - a) / (b - a)


# ---- captions ----------------------------------------------------------------------------------------------------
def captions(T, path):
    def ts(t):
        t = max(0, t)
        return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n[V4+ Styles]\n"
            "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,"
            "StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
            "Style: W,Anton,138,&H00F0FAFF,&H0,&H00100804,&H90000000,0,0,0,0,100,100,2,0,1,7,4,5,60,60,0,1\n"
            "Style: S,Anton,84,&H00F0FAFF,&H0,&H00100804,&H90000000,0,0,0,0,100,100,2,0,1,5,3,5,60,60,0,1\n\n"
            "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    ev = []
    for li, l in enumerate(T["lines"]):
        chunks, cur = [], []
        for w in l["words"]:
            cur.append(w)
            if len(cur) == 3 or re.search(r"[.,?!]$", w[0]) or sum(len(x[0]) for x in cur) > 13:
                chunks.append(cur)
                cur = []
        chunks += [cur] if cur else []
        y = 1330 if li < 10 else 1500
        for ci, c in enumerate(chunks):
            end = chunks[ci + 1][0][1] if ci + 1 < len(chunks) else l["end"] + .15
            for i, w in enumerate(c):
                a, b = (w[1] if i else c[0][1] - .03), (c[i + 1][1] if i + 1 < len(c) else end)
                txt = " ".join((r"{\c&H3CC4FF&}" + x[0].upper() + r"{\c&HF0FAFF&}") if j == i else x[0].upper()
                               for j, x in enumerate(c))
                pop = r"\fscx88\fscy88\t(0,90,\fscx100\fscy100)" if i == 0 else ""
                ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},W,,0,0,0,,{{\\pos(540,{y}){pop}}}{txt}")
    a = T["lines"][11]["start"]
    ev.append(f"Dialogue: 0,{ts(a)},{ts(T['duration'])},S,,0,0,0,,{{\\pos(540,1660)\\fad(200,0)}}MOST VOTES = EPISODE 2")
    open(path, "w").write(head + "\n".join(ev) + "\n")


def glow(job):
    """Light spreading softly from lamps, displays and the eclipse."""
    from PIL import Image, ImageChops, ImageFilter
    src, dst, gain = job
    im = Image.open(src).convert("RGB")
    if abs(gain - 1) > .02:
        im = im.point(lambda v: min(255, int(v * gain)))
    w, h = im.size
    hi = im.resize((w // 4, h // 4), Image.BOX).point(lambda v: max(0, v - 150) * 255 // 105)
    acc = np.zeros((h // 4, w // 4, 3), np.float32)
    for r, a in ((w / 4 * .006, .5), (w / 4 * .02, .35), (w / 4 * .06, .3)):
        acc += a * np.asarray(hi.filter(ImageFilter.GaussianBlur(r)), np.float32)
    g = Image.fromarray(np.clip(acc * .45, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    ImageChops.screen(im, g).save(dst, quality=95)


def calm(T, frames):
    """Brightness factor per frame: softens the flickering cabin light in s4, so that it never becomes a strobe."""
    from PIL import Image
    s = next(x for x in T["shots"] if x["id"] == "s4")
    a, b = round(s["start"] * FPS) + 1, round(s["end"] * FPS)
    m = np.array([np.asarray(Image.open(os.path.join(frames, f"{f:05d}.jpg")).convert("L").resize((45, 80))).mean() for f in range(a, b + 1)])
    soft = np.convolve(np.pad(m, 4, "edge"), np.ones(9) / 9, "valid")
    return {f"{f:05d}.jpg": float(np.clip((t / v) ** .75, .5, 2.2)) for f, v, t in zip(range(a, b + 1), m, soft)}


def video(build, frames, out):
    from multiprocessing import Pool
    lit = os.path.join(build, "lit")
    os.makedirs(lit, exist_ok=True)
    T = json.load(open(os.path.join(build, "timing.json")))
    names, gain = sorted(f for f in os.listdir(frames) if f.endswith(".jpg")), calm(T, frames)
    with Pool(4) as p:
        p.map(glow, [(os.path.join(frames, f), os.path.join(lit, f), gain.get(f, 1.0)) for f in names], 16)
    frames = lit
    voice = load(os.path.join(build, "voice.wav"))
    write(os.path.join(build, "mix.wav"), sound(T, voice))
    ass = os.path.join(build, "captions.ass")
    captions(T, ass)
    vf = (f"scale=1080:1920:flags=lanczos,unsharp=5:5:0.5,noise=alls=3:allf=t,vignette=PI/8,eq=gamma=1.13:saturation=1.05,"
          f"ass={ass}:fontsdir={os.path.join(HERE, 'fonts')}")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(frames, "%05d.jpg"),
                    "-i", os.path.join(build, "mix.wav"), "-vf", vf, "-af", LEVEL, "-ar", "48000",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", "-t", str(T["duration"]), out], check=True)


if __name__ != "__main__":
    pass
elif sys.argv[1] == "timing":
    timing(*sys.argv[2:5])
elif sys.argv[1] == "mix":
    b = sys.argv[2]
    T = json.load(open(b + "/timing.json"))
    write(b + "/mix.wav", sound(T, load(b + "/voice.wav")))
else:
    video(*sys.argv[2:5])
