"""Instruments for the uptempo remix."""
import numpy as np
from engine import *  # noqa

SRC = "/home/user/Bahnansagen-Generator/remix_work/src/"


# ------------------------------------------------------------------ KICK
class KickDesigner:
    """Layered uptempo kick: sample punch (kickG / kick3 transient) + synthesized distorted tonal tail.

    Tail is tuned to a MIDI note so the kick can play melodies (uptempo kick-melody).
    """

    def __init__(self):
        self.kG = load(SRC + "kickG.wav").mean(1)
        self.k3 = load(SRC + "kick3.wav").mean(1)
        self.k1 = load(SRC + "kick1.wav").mean(1)
        self.cache = {}

    def punch(self, length):
        # transient: first 45 ms of kick3 (clicky pitch drop) blended with kickG attack
        n = secs(length)
        p = np.zeros(n)
        a = self.k3[: secs(0.045)] * np.linspace(1, 0, secs(0.045)) ** 1.5
        b = self.kG[: secs(0.03)] * np.linspace(1, 0, secs(0.03)) ** 1.2
        p[: len(a)] += a * 0.8
        p[: len(b)] += b * 0.6
        return p

    def tail(self, note, length, style="hard", seed=0):
        n = secs(length)
        t = np.arange(n) / SR
        f_end = hz(note)
        # pitch envelope: fast sweep from ~6x down to the note (the "punch"), slight overshoot settle
        f = f_end + (f_end * 7.0) * np.exp(-t / 0.011) + f_end * 0.6 * np.exp(-t / 0.05)
        body = sine(f, n)
        if style == "hard":
            # hardcore chain: drive -> mid boost -> drive -> shape
            x = np.tanh(body * 6.0)
            x = peq(x, 1300, 9, 0.9)
            x = peq(x, 3400, 5, 1.2)
            x = np.tanh(x * 3.5)
            x = x + 0.35 * np.sin(3.0 * x)  # folding grit
            x = np.tanh(x * 1.6)
            x = butter(x, 9000, "low", 2)
            x = peq(x, 280, -4, 0.8)
        elif style == "screech":
            # brighter, more "screechy" tail for melodic kicks
            x = np.tanh(body * 9.0)
            x = peq(x, 2200, 12, 1.4)
            x = np.tanh(x * 4.0)
            x = x + 0.5 * np.sin(4.0 * x)
            x = np.tanh(x * 2.0)
            x = butter(x, 10000, "low", 2)
        else:  # "deep" - clean-ish rumble
            x = np.tanh(body * 2.5)
            x = butter(x, 4000, "low", 2)
        # keep the low end solid: add a clean sine sub under the distortion
        sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.55
        sub = butter(sub, 120, "low", 2)
        x = butter(x, 70, "high", 2) + sub
        return x

    def sample_kick(self, note, length, release=0.012):
        """kickG (a G1 uptempo kick) resampled to `note` (MIDI, 31 = G1); tail extended with synth if short."""
        n = secs(length)
        semis = note - 31
        k = repitch(self.kG, semis)[:, 0]
        out = np.zeros(n)
        L = min(len(k), n)
        out[:L] = k[:L]
        if len(k) < n:  # extend with the synthesized tail, crossfaded
            tl = self.tail(note, length, "hard") * 0.8
            xf = secs(0.03)
            s0 = max(len(k) - xf, 0)
            ramp = np.linspace(0, 1, len(k) - s0)
            out[s0:len(k)] = k[s0:] * (1 - ramp) + tl[s0:len(k)] * ramp
            out[len(k):] = tl[len(k):n]
        r = secs(release)
        out[-r:] *= np.linspace(1, 0, r) ** 2
        return out

    def chirp_kick(self, note, length, release=0.012, src="k3"):
        """kick3 ('extreme uptempo hardcore kick', tail F#1 = MIDI 30) or kick1 (tail G2 = 43) resampled
        so its tail sits on `note`; the source window scales with the pitch so the output is always `length`."""
        base, x = (30, self.k3) if src == "k3" else (43, self.k1)
        r = 2 ** ((note - base) / 12)
        n = secs(length)
        need = int(np.ceil(n * r)) + 2
        seg = x[:need]
        if len(seg) < need:
            seg = np.concatenate([seg, np.zeros(need - len(seg))])
        pos = np.arange(n) * r
        i0 = np.floor(pos).astype(int)
        fr = pos - i0
        y = seg[i0] * (1 - fr) + seg[i0 + 1] * fr
        y = butter(y, 9500, "low", 2)
        rr = secs(release)
        y[-rr:] *= np.linspace(1, 0, rr) ** 2
        return y

    def kick(self, note, length, style="hard", tail_gain=1.0, punch_gain=1.0, release=0.012, blend=0.45):
        """style: 'chirp' (kick3 tuned + kickG click), 'screechkick' (kick1 tuned), 'sample' (kickG repitched +
        synth layer), 'hard', 'screech', 'deep'"""
        key = (note, round(length, 4), style, tail_gain, punch_gain, blend)
        if key in self.cache:
            return self.cache[key]
        n = secs(length)
        if style in ("chirp", "screechkick"):
            t = np.arange(n) / SR
            f_end = hz(note)
            # clean body: the long uptempo chirp (≈400 Hz -> note in ~120 ms), lightly saturated sine
            f = f_end + (420 - f_end) * np.exp(-t / 0.032) + 900 * np.exp(-t / 0.0025)
            body = np.sin(2 * np.pi * np.cumsum(f) / SR)
            body = np.tanh(body * 2.2) / np.tanh(2.2)
            # grit: the supplied extreme kick, tuned to the same note, high-passed so the sub stays clean
            grit = self.chirp_kick(note, length, release, "k3" if style == "chirp" else "k1")
            grit = butter(grit, 140 if style == "chirp" else 90, "high", 3)
            click = np.zeros(n)
            c = self.kG[: secs(0.015)] * np.linspace(1, 0, secs(0.015)) ** 2
            click[: len(c)] = c
            y = body * 0.85 + grit * (0.42 * tail_gain) + click * 0.3 * punch_gain
            if style == "screechkick":
                y = body * 0.6 + grit * 0.7 * tail_gain + click * 0.3
            env = np.ones(n)
            env[-secs(release):] = np.linspace(1, 0, secs(release)) ** 2
            y = np.tanh(y * 1.3) / np.tanh(1.3) * env
            out = st(fade(y, 0.0003, release)) * 0.9
            self.cache[key] = out
            return out
        if style == "sample":
            y = self.sample_kick(note, length, release)
            tl = self.tail(note, length, "hard")
            env = np.ones(n)
            env[: secs(0.04)] = np.linspace(0, 1, secs(0.04)) ** 2
            r = secs(release)
            env[-r:] *= np.linspace(1, 0, r) ** 2
            y = y + tl * env * blend * tail_gain
            y = np.tanh(y * 1.1) / np.tanh(1.1)
            out = st(fade(y, 0.0003, release)) * 0.9
            self.cache[key] = out
            return out
        tl = self.tail(note, length, style)
        env = np.ones(n)
        # slight dip after punch so the transient pops
        tt = np.arange(n) / SR
        env *= 1 - 0.25 * np.exp(-((tt - 0.03) / 0.018) ** 2)
        r = secs(release)
        env[-r:] *= np.linspace(1, 0, r) ** 2
        y = tl * env * tail_gain * 0.9 + self.punch(length) * punch_gain
        y = np.tanh(y * 1.2) / np.tanh(1.2)
        y = fade(y, 0.0005, release)
        out = st(y) * 0.9
        self.cache[key] = out
        return out


# ------------------------------------------------------------------ DRUMS
def clap(seed=1, length=0.35, tone=1.0):
    r = rng(seed)
    n = secs(length)
    t = np.arange(n) / SR
    noise = r.standard_normal(n)
    env = np.zeros(n)
    for k, off in enumerate([0.0, 0.009, 0.018, 0.026]):
        i = secs(off)
        seg = np.exp(-(t[: n - i]) / (0.006 if k < 3 else 0.09))
        env[i:] = np.maximum(env[i:], seg * (0.8 if k < 3 else 1.0))
    x = svf(noise * env, 1400, 1.2, "bp") * 2.2
    x += butter(noise * env, 5000, "high", 2) * 0.35
    x = np.tanh(x * 1.5)
    l = x
    rr = np.concatenate([np.zeros(secs(0.004)), x[:-secs(0.004)]])
    return np.stack([l, rr], 1) * 0.8 * tone


def snare(seed=2, length=0.25, pitch=1.0, bright=1.0):
    r = rng(seed)
    n = secs(length)
    t = np.arange(n) / SR
    f = 190 * pitch * (1 + 0.6 * np.exp(-t / 0.01))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.05)
    nz = r.standard_normal(n) * np.exp(-t / 0.07)
    nz = svf(nz, 3500 * bright, 0.8, "bp") * 1.4 + butter(nz, 7000, "high", 2) * 0.4
    x = np.tanh((body * 0.8 + nz) * 1.6)
    return st(fade(x, 0.0005, 0.02)) * 0.7


def hat(seed=3, length=0.07, open_=False):
    r = rng(seed)
    if open_:
        length = 0.28
    n = secs(length)
    t = np.arange(n) / SR
    # metallic: six detuned squares (808 ratios) + noise
    fr = [205.3, 304.4, 369.6, 522.7, 540.0, 800.0]
    mt = sum(np.sign(np.sin(2 * np.pi * f * 1.8 * t + r.uniform(0, 6))) for f in fr) / 6
    nz = r.standard_normal(n)
    x = mt * 0.5 + nz * 0.6
    x = butter(x, 7500, "high", 4)
    x *= np.exp(-t / (0.09 if open_ else 0.018))
    return st(fade(x, 0.0003, 0.01)) * 0.5


def ride(seed=4, length=0.6):
    r = rng(seed)
    n = secs(length)
    t = np.arange(n) / SR
    fr = [420, 637, 780, 1013, 1325, 1660, 2210]
    x = sum(np.sin(2 * np.pi * f * 2.3 * t + r.uniform(0, 6)) * (1 / (1 + i * 0.3)) for i, f in enumerate(fr))
    x = x * 0.25 + r.standard_normal(n) * 0.5
    x = butter(x, 5000, "high", 3)
    x *= np.exp(-t / 0.22) * (0.6 + 0.4 * np.exp(-t / 0.01))
    return st(fade(x, 0.0003, 0.05)) * 0.35


def crash(seed=5, length=3.0):
    r = rng(seed)
    n = secs(length)
    t = np.arange(n) / SR
    nzl = r.standard_normal(n)
    nzr = r.standard_normal(n)
    env = np.exp(-t / 0.9) * (0.7 + 0.3 * np.exp(-t / 0.03))
    fr = [523, 780, 1130, 1480, 2010, 2950, 3700]
    mt = sum(np.sin(2 * np.pi * f * 1.7 * t + r.uniform(0, 6)) for f in fr) / len(fr)
    l = butter(nzl * 0.8 + mt * 0.4, 4000, "high", 3) * env
    rr = butter(nzr * 0.8 + mt * 0.4, 4000, "high", 3) * env
    return fade(np.stack([l, rr], 1), 0.0005, 0.3) * 0.45


# ------------------------------------------------------------------ FX
def riser(length, f0=300, f1=9000, seed=6, gain=0.5):
    r = rng(seed)
    n = secs(length)
    p = np.linspace(0, 1, n)
    fc = f0 * (f1 / f0) ** (p ** 1.6)
    nzl = svf(r.standard_normal(n), fc, 2.5, "bp")
    nzr = svf(r.standard_normal(n), fc * 1.03, 2.5, "bp")
    env = p ** 1.8
    # pitched component: saw rising two octaves
    fs = 110 * 4 ** (p ** 1.5)
    tone = (saw(fs, n) + saw(fs * 1.007, n) + saw(fs * 0.993, n)) / 3
    tone = svf(tone, 400 + 6000 * p ** 2, 1.0, "lp") * 0.35 * env
    x = np.stack([nzl * env + tone, nzr * env + tone], 1)
    return fade(x, 0.01, 0.01) * gain


def downlifter(length=2.4, seed=8, gain=0.45):
    r = rng(seed)
    n = secs(length)
    p = np.linspace(0, 1, n)
    fc = 8000 * (200 / 8000) ** (p ** 0.6)
    x = np.stack([svf(r.standard_normal(n), fc, 1.8, "bp"), svf(r.standard_normal(n), fc * 0.97, 1.8, "bp")], 1)
    return fade(x * ((1 - p) ** 1.5)[:, None], 0.002, 0.05) * gain


def impact(seed=9, gain=0.9):
    n = secs(2.5)
    t = np.arange(n) / SR
    f = 30 + 80 * np.exp(-t / 0.25)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.7)
    r = rng(seed)
    nz = butter(r.standard_normal(n), 1500, "low", 2) * np.exp(-t / 0.25) * 0.6
    x = np.tanh((sub + nz) * 1.5)
    y = reverb(st(x) * 0.6, room=0.95, damp=0.3, wet=0.5, tail=0.5)[:n]
    y = y / (np.abs(y).max() + 1e-9) * 0.5
    return fade(y, 0.0005, 0.3) * gain


def snare_roll(length, start_div=4, end_div=32, seed=11, pitch_rise=12, gain=0.55):
    """Snare roll accelerating from quarter (div 4) to 32nds over `length` seconds at the global BEAT."""
    from engine import SR as _sr  # noqa
    hits = []
    t = 0.0
    # piecewise: quarter -> 8th -> 16th -> 32nd in equal quarters of the length
    divs = [d for d in [4, 8, 16, 32] if start_div <= d <= end_div]
    seg = length / len(divs)
    for k, d in enumerate(divs):
        step = BEAT * 4 / d
        tt = k * seg
        while tt < (k + 1) * seg - 1e-6:
            hits.append(tt)
            tt += step
    out = np.zeros((secs(length) + secs(0.4), 2))
    for i, ht in enumerate(hits):
        p = ht / length
        s = snare(seed + i % 5, 0.2, pitch=2 ** (pitch_rise * p / 12), bright=0.8 + p)
        g = 0.25 + 0.75 * p ** 1.3
        j = secs(ht)
        out[j: j + len(s)] += s * g
    return out * gain


BEAT = 0.3  # overwritten by remix.py


# ------------------------------------------------------------------ SYNTHS
def supersaw(notes, length, voices=7, detune=0.22, cutoff=7000, res=0.8, a=0.01, d=0.3, s=0.85, r=0.25,
             cut_env=0.0, seed=12, oct_sub=False, stereo=1.0, glide=None):
    rr = rng(seed)
    n = secs(length + r)
    out = np.zeros((n, 2))
    det = np.linspace(-1, 1, voices)
    for note in np.atleast_1d(notes):
        f0 = hz(note)
        for v, dd in enumerate(det):
            f = f0 * 2 ** (dd * detune / 12)
            x = saw(f, n, rr.uniform())
            amp = 1.0 if abs(dd) < 0.01 else 0.75
            p = dd * 0.9 * stereo
            out[:, 0] += x * amp * np.cos((p + 1) * np.pi / 4)
            out[:, 1] += x * amp * np.sin((p + 1) * np.pi / 4)
        if oct_sub:
            sub = saw(f0 / 2, n, rr.uniform()) * 0.5
            out += st(sub)
    out /= voices * max(1, len(np.atleast_1d(notes))) ** 0.6
    t = np.arange(n) / SR
    fc = cutoff * (1 + cut_env * np.exp(-t / 0.15))
    out = svf(out, fc, res, "lp")
    env = adsr(n, a, d, s, r)
    return out * env[:, None]


def pluck_saw(notes, length, cutoff=5000, decay=0.12, seed=13):
    rr = rng(seed)
    n = secs(length + 0.1)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for note in np.atleast_1d(notes):
        f0 = hz(note)
        for dd in (-0.08, 0, 0.08):
            out += saw(f0 * 2 ** (dd / 12), n, rr.uniform())
    fc = 300 + cutoff * np.exp(-t / decay)
    out = svf(out, fc, 1.2, "lp") * np.exp(-t / (decay * 2.5))
    return st(fade(out, 0.001, 0.05)) * 0.3


def screech(note, length, bend=0.0, seed=14, drive=6.0, formant=1800):
    """Hardcore screech: distorted detuned square with pitch bend + resonant band."""
    n = secs(length)
    t = np.arange(n) / SR
    f0 = hz(note) * 2 ** ((bend * np.clip(t / max(length, 1e-3), 0, 1)) / 12)
    vib = 1 + 0.012 * np.sin(2 * np.pi * 6.5 * t) * np.clip(t / 0.15, 0, 1)
    x = square(f0 * vib, n, 0.0, 0.3) + saw(f0 * vib * 1.004, n, 0.3) * 0.8 + saw(f0 * vib * 0.5, n, 0.6) * 0.5
    x = np.tanh(x * drive)
    x = svf(x, formant * (1 + 0.5 * np.sin(2 * np.pi * 3 * t)), 3.0, "bp") * 1.5 + svf(x, 6000, 0.7, "lp") * 0.5
    x = np.tanh(x * 2.0)
    env = adsr(n, 0.004, 0.05, 0.9, 0.03)
    return st(x * env) * 0.35


def pad(notes, length, cutoff=2500, seed=15):
    x = supersaw(notes, length, voices=5, detune=0.12, cutoff=cutoff, a=0.6, d=0.5, s=0.9, r=1.0, seed=seed)
    return x


def sub_bass(note, length, a=0.005, r=0.02):
    n = secs(length)
    x = sine(hz(note), n)
    return st(x * adsr(n, a, 0.0, 1.0, r)) * 0.6


def piano(notes, length, seed=16):
    """Soft FM electric-piano-ish keys for the breakdown."""
    n = secs(length + 1.0)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for note in np.atleast_1d(notes):
        f = hz(note)
        mod = np.sin(2 * np.pi * f * 2 * t) * 1.2 * np.exp(-t / 0.4)
        car = np.sin(2 * np.pi * f * t + mod)
        car += 0.3 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t / 0.3)
        out += car * np.exp(-t / 1.4) * (1 - np.exp(-t / 0.002))
    return st(fade(out, 0.001, 0.2)) * 0.25
