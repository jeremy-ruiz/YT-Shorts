"""License-free sound effects and music beds, synthesized with numpy only.

    make("ping") -> mono float32 array at SR
    music("tense", 30.0) -> mono float32 array at SR
"""
import numpy as np

SR = 48000
_rng = np.random.default_rng(1234)


def _t(dur):
    return np.arange(int(dur * SR)) / SR


def _env(n, attack=0.005, release=0.05):
    """Linear attack, exponential-ish release, so nothing clicks."""
    e = np.ones(n, dtype=np.float32)
    a = max(1, int(attack * SR))
    r = max(1, int(release * SR))
    e[:a] = np.linspace(0, 1, a)
    if r < n:
        e[-r:] *= np.linspace(1, 0, r) ** 2
    return e


def _lowpass(x, cutoff):
    """One-pole low-pass; cutoff may be a scalar or a per-sample array (Hz)."""
    cutoff = np.broadcast_to(np.asarray(cutoff, dtype=np.float64), x.shape)
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    # chunked python loop is too slow; use scipy-free trick when cutoff is constant
    if np.all(cutoff == cutoff.flat[0]):
        from numpy.lib.stride_tricks import sliding_window_view  # noqa: F401  (kept simple below)
        k = a.flat[0]
        # IIR via FFT convolution with truncated impulse response
        n_ir = min(len(x), int(5 / max(1e-6, (1 - k))) + 1)
        ir = (1 - k) * k ** np.arange(n_ir)
        return _fftconv(x, ir)[: len(x)].astype(np.float32)
    for i in range(len(x)):  # only used for short sweeps
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def _fftconv(x, h):
    n = len(x) + len(h) - 1
    m = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(h, m), m)[:n]


def _reverb(x, seconds=1.2, mix=0.2):
    n = int(seconds * SR)
    ir = _rng.standard_normal(n) * np.exp(-np.arange(n) / (SR * seconds / 6.0))
    ir = _lowpass_fast(ir, 4000)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    wet = _fftconv(x, ir)
    out = np.zeros(len(wet), dtype=np.float32)
    out[: len(x)] += x * (1 - mix)
    out += wet * mix
    return out


def _lowpass_fast(x, cutoff):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec *= 1 / np.sqrt(1 + (f / cutoff) ** 4)
    return np.fft.irfft(spec, len(x))


def _bandpass_fast(x, lo, hi):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec *= (1 / np.sqrt(1 + (f / hi) ** 4)) * (1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4))
    return np.fft.irfft(spec, len(x))


def _norm(x, peak=0.85):
    m = float(np.max(np.abs(x))) or 1.0
    return (x * (peak / m)).astype(np.float32)


# ---------------------------------------------------------------- effects
def _ping():
    out = np.zeros(int(0.7 * SR), dtype=np.float32)
    for start, f in ((0.0, 1318.5), (0.11, 1760.0)):
        t = _t(0.45)
        tone = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) + 0.1 * np.sin(2 * np.pi * 3 * f * t)
        tone *= np.exp(-t * 9) * _env(len(t), 0.002, 0.05)
        a = int(start * SR)
        out[a:a + len(t)] += tone[: len(out) - a]
    return _norm(_reverb(out, 0.6, 0.15), 0.8)


def _buzz():
    t = _t(0.55)
    motor = np.sign(np.sin(2 * np.pi * 150 * t)) * 0.6 + np.sin(2 * np.pi * 300 * t) * 0.4
    motor = _lowpass_fast(motor, 900)
    gate = ((t % 0.27) < 0.2).astype(float)
    gate = _lowpass_fast(gate, 60)
    rattle = _bandpass_fast(_rng.standard_normal(len(t)), 200, 2000) * 0.15
    return _norm((motor + rattle) * gate * _env(len(t), 0.01, 0.04), 0.7)


def _impact():
    t = _t(1.6)
    f = 55 * np.exp(-t * 1.8) + 30  # sub drop from ~85 Hz to 30 Hz
    phase = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(phase) * np.exp(-t * 1.6)
    click = _lowpass_fast(_rng.standard_normal(len(t)), 2500) * np.exp(-t * 35) * 0.8
    boom = _lowpass_fast(_rng.standard_normal(len(t)), 180) * np.exp(-t * 4) * 2.5
    x = sub + click + boom
    x = np.tanh(1.6 * x)  # a bit of saturation for weight
    return _norm(_reverb(x * _env(len(t), 0.001, 0.3), 1.8, 0.25), 0.84)


def _whoosh():
    t = _t(0.55)
    noise = _rng.standard_normal(len(t))
    cutoff = 300 + 5000 * np.sin(np.pi * t / t[-1]) ** 2
    x = _lowpass(noise.astype(np.float32), cutoff) - _lowpass(noise.astype(np.float32), cutoff * 0.25)
    shape = np.sin(np.pi * t / t[-1]) ** 1.5
    return _norm(x * shape * _env(len(t), 0.01, 0.05), 0.7)


def _tick():
    t = _t(0.12)
    click = _bandpass_fast(_rng.standard_normal(len(t)), 1500, 6000) * np.exp(-t * 120)
    body = np.sin(2 * np.pi * 2200 * t) * np.exp(-t * 90) * 0.5
    return _norm(_reverb((click + body) * _env(len(t), 0.0005, 0.02), 0.3, 0.1), 0.6)


def _riser():
    dur = 1.8
    t = _t(dur)
    noise = _rng.standard_normal(len(t)).astype(np.float32)
    cutoff = 200 + 7000 * (t / dur) ** 2
    hiss = _lowpass(noise, cutoff) * (t / dur) ** 2
    f = 110 * 2 ** (2.5 * t / dur)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
    tone *= (t / dur) ** 1.5 * 0.5
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * (4 + 10 * t / dur) * t)
    return _norm((hiss + tone) * trem * _env(len(t), 0.05, 0.03), 0.8)


def _door():
    t = _t(0.65)
    creak_f = 420 + 120 * np.sin(2 * np.pi * 3 * t)
    creak = np.sin(2 * np.pi * np.cumsum(creak_f) / SR) * (np.sin(2 * np.pi * 37 * t) > 0.3)
    creak = _bandpass_fast(creak, 300, 2500) * np.exp(-t * 4) * 0.25 * (t < 0.35)
    thud_t = np.clip(t - 0.35, 0, None)
    thud = (np.sin(2 * np.pi * 90 * thud_t) * np.exp(-thud_t * 18)
            + _lowpass_fast(_rng.standard_normal(len(t)), 400) * np.exp(-thud_t * 25)) * (t >= 0.35)
    return _norm(_reverb((creak + thud) * _env(len(t), 0.005, 0.05), 0.7, 0.2), 0.75)


EFFECTS = {"ping": _ping, "buzz": _buzz, "impact": _impact, "whoosh": _whoosh, "tick": _tick,
           "riser": _riser, "door": _door}
_cache = {}


import os
import subprocess

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sfx")


def recorded():
    """Names of the recorded CC0 effects (sfx/import.tsv; files in sfx/lib after the SFX import workflow)."""
    try:
        return [l.split("\t")[0] for l in open(os.path.join(LIB, "import.tsv")) if l.strip()]
    except OSError:
        return []


def _load_recorded(name):
    path = os.path.join(LIB, "lib", f"{name}.ogg")
    if not os.path.exists(path):
        return None
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).copy()
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    if peak > 1e-4:
        x *= 0.8 / peak
    return x


def make(name):
    """A sound effect: recorded (sfx/lib) when available, else the synthesized one."""
    if name not in _cache:
        rec = _load_recorded(name)
        if rec is not None:
            _cache[name] = rec
    if name not in _cache and name not in EFFECTS:
        raise KeyError(f"unknown sound effect: {name}")
    if name not in _cache:
        _cache[name] = EFFECTS[name]()
    return _cache[name].copy()


# ---------------------------------------------------------------- music
def _note(freq, dur, kind="piano"):
    t = _t(dur)
    if kind == "piano":
        x = sum(np.sin(2 * np.pi * freq * k * t) * a * np.exp(-t * (2.5 + k)) for k, a in ((1, 1), (2, 0.4), (3, 0.15), (4, 0.08)))
        return x * _env(len(t), 0.003, 0.2)
    # soft pad: detuned saws, low-passed, slow attack
    x = sum(np.sin(2 * np.pi * freq * d * t) + 0.3 * np.sin(2 * np.pi * 2 * freq * d * t) for d in (0.997, 1.0, 1.004))
    return x * _env(len(t), min(1.0, dur / 3), min(1.5, dur / 3))


def _kick(level=1.0):
    t = _t(0.35)
    f = 45 + 70 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * _env(len(t), 0.001, 0.05) * level


def _place(buf, x, at):
    a = int(at * SR)
    if a >= len(buf):
        return
    n = min(len(x), len(buf) - a)
    buf[a:a + n] += x[:n]


def music(style, duration):
    n = int(duration * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(42)
    buf = np.zeros(n, dtype=np.float64)
    if style == "tense":
        # low drone: D1/D2 + minor third shimmer, slow filter movement
        drone = (np.sin(2 * np.pi * 36.71 * t) + 0.6 * np.sin(2 * np.pi * 73.42 * t)
                 + 0.15 * np.sin(2 * np.pi * 87.31 * t * (1 + 0.002 * np.sin(2 * np.pi * 0.1 * t))))
        drone *= 0.55 + 0.25 * np.sin(2 * np.pi * 0.07 * t)
        air = _bandpass_fast(rng.standard_normal(n), 400, 1800) * 0.03 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.05 * t))
        buf += drone * 0.35 + air
        beat = 60 / 90
        k1, k2 = _kick(0.9), _kick(0.6)
        b = 0.0
        while b < duration:  # heartbeat: lub-dub
            _place(buf, k1, b)
            _place(buf, k2, b + 0.18)
            b += beat * 2
        scale = [146.83, 174.61, 196.0, 220.0, 233.08, 293.66]  # D minor-ish
        tt = 1.5
        while tt < duration - 1:
            f = scale[rng.integers(len(scale))]
            _place(buf, _note(f, 2.5) * 0.18, tt)
            tt += beat * rng.choice([3, 4, 6])
    elif style == "sad":
        chords = [(146.83, 174.61, 220.0), (116.54, 146.83, 174.61), (130.81, 164.81, 196.0), (110.0, 138.59, 164.81)]
        step = 4.0
        i, tt = 0, 0.0
        while tt < duration:
            for f in chords[i % len(chords)]:
                _place(buf, _note(f, step + 1.0, "pad") * 0.12, tt)
            _place(buf, _note(chords[i % len(chords)][2] * 2, 2.5) * 0.1, tt + 1.0)
            i += 1
            tt += step
    elif style == "eerie":
        # ghostly: detuned high pads, music-box notes in a whole-tone scale, wind
        for f, det in ((523.25, 1.003), (622.25, 0.997), (392.0, 1.002)):
            buf += 0.05 * np.sin(2 * np.pi * f * det * t + 2 * np.sin(2 * np.pi * 0.13 * t)) * (
                0.5 + 0.5 * np.sin(2 * np.pi * 0.04 * t + f))
        buf += _bandpass_fast(rng.standard_normal(n), 250, 900) * 0.05 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.06 * t))
        scale = [523.25, 587.33, 659.25, 739.99, 830.61, 932.33, 1046.5]
        tt = 0.8
        while tt < duration - 1:
            _place(buf, _note(scale[rng.integers(len(scale))], 2.0) * 0.12, tt)
            tt += rng.choice([0.6, 0.9, 1.2])
    else:
        raise KeyError(f"unknown music style: {style}")
    out = _reverb(buf.astype(np.float32), 2.0, 0.25)[:n]
    fade = int(min(2.0, duration / 4) * SR)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    return _norm(out, 0.7)


if __name__ == "__main__":
    import os
    import sys
    import time

    import soundfile as sf

    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/sfx_test"
    os.makedirs(out, exist_ok=True)
    for name in EFFECTS:
        t0 = time.time()
        sf.write(os.path.join(out, f"{name}.wav"), make(name), SR)
        print(name, f"{time.time() - t0:.2f}s")
    for style in ("tense", "sad"):
        t0 = time.time()
        sf.write(os.path.join(out, f"music_{style}.wav"), music(style, 20), SR)
        print("music", style, f"{time.time() - t0:.2f}s")
    t0 = time.time()
    music("tense", 60)
    print("music tense 60s", f"{time.time() - t0:.2f}s")
