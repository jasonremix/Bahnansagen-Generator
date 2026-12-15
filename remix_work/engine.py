"""Tiny synthesis + mixing engine for the uptempo remix (numpy / numba / pedalboard)."""
import numpy as np
import soundfile as sf
import scipy.signal as ss
from numba import njit
import pedalboard as pb

SR = 44100
RNG = np.random.default_rng(7)


def rng(seed):
    return np.random.default_rng(seed)


def hz(m):
    return 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)


NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def m(name):
    """'A3' -> 57"""
    if name[1] in "#b":
        p, o = name[:2], int(name[2:])
        if p[1] == "b":
            return NOTE[p[0]] - 1 + 12 * (o + 1)
    else:
        p, o = name[0], int(name[1:])
    return NOTE[p] + 12 * (o + 1)


def secs(n):
    return int(round(n * SR))


def st(x):
    """mono -> stereo"""
    x = np.asarray(x, np.float64)
    return np.stack([x, x], 1) if x.ndim == 1 else x


def db(g):
    return 10 ** (g / 20)


def load(path):
    y, sr = sf.read(path, always_2d=True, dtype="float64")
    if y.shape[1] == 1:
        y = np.repeat(y, 2, 1)
    if sr != SR:
        y = ss.resample_poly(y, SR, sr, axis=0)
    return y


def save(path, y, sub="PCM_24"):
    sf.write(path, np.asarray(y, np.float32), SR, subtype=sub)


# ---------------------------------------------------------------- oscillators
def saw(freq, n, phase0=0.0):
    f = np.broadcast_to(np.asarray(freq, float), (n,)).astype(float)
    dt = f / SR
    ph = (phase0 + np.cumsum(dt)) % 1.0
    y = 2 * ph - 1
    a = ph < dt
    x = ph[a] / dt[a]
    y[a] -= x + x - x * x - 1
    b = ph > 1 - dt
    x = (ph[b] - 1) / dt[b]
    y[b] -= x * x + x + x + 1
    return y


def sine(freq, n, phase0=0.0):
    f = np.broadcast_to(np.asarray(freq, float), (n,))
    return np.sin(2 * np.pi * (phase0 + np.cumsum(f) / SR))


def square(freq, n, phase0=0.0, pw=0.5):
    return saw(freq, n, phase0) - saw(freq, n, (phase0 + pw) % 1.0)


# ---------------------------------------------------------------- filters
@njit(cache=True)
def _svf(x, fc, res, mode, sr):
    y = np.empty_like(x)
    ic1 = 0.0
    ic2 = 0.0
    k = 1.0 / res
    for i in range(x.shape[0]):
        f = fc[i]
        if f > sr * 0.45:
            f = sr * 0.45
        if f < 10.0:
            f = 10.0
        g = np.tan(np.pi * f / sr)
        a1 = 1.0 / (1.0 + g * (g + k))
        a2 = g * a1
        a3 = g * a2
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if mode == 0:
            y[i] = v2
        elif mode == 1:
            y[i] = v1
        else:
            y[i] = x[i] - k * v1 - v2
    return y


def svf(x, fc, res=0.707, mode="lp"):
    md = {"lp": 0, "bp": 1, "hp": 2}[mode]
    x = np.asarray(x, float)
    if x.ndim == 2:
        return np.stack([svf(x[:, c], fc, res, mode) for c in range(x.shape[1])], 1)
    fc = np.broadcast_to(np.asarray(fc, float), x.shape).copy()
    return _svf(x, fc, float(res), md, float(SR))


def butter(x, f, kind="low", order=4):
    sos = ss.butter(order, f, kind, fs=SR, output="sos")
    return ss.sosfilt(sos, x, axis=0)


def peq(x, f0, gain_db, q=1.0):
    A = 10 ** (gain_db / 40)
    w = 2 * np.pi * f0 / SR
    al = np.sin(w) / (2 * q)
    b = [1 + al * A, -2 * np.cos(w), 1 - al * A]
    a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
    return ss.lfilter(b, a, x, axis=0)


def shelf(x, f0, gain_db, kind="low"):
    A = 10 ** (gain_db / 40)
    w = 2 * np.pi * f0 / SR
    al = np.sin(w) / 2 * np.sqrt(2)
    c = np.cos(w)
    if kind == "low":
        b = [A * ((A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al)]
        a = [(A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al]
    else:
        b = [A * ((A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al)]
        a = [(A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al]
    return ss.lfilter(b, a, x, axis=0)


# ---------------------------------------------------------------- envelopes
def adsr(n, a=0.005, d=0.1, s=0.7, r=0.05, curve=1.0):
    na, nd, nr = secs(a), secs(d), secs(r)
    na = max(na, 1)
    env = np.full(n, s, float)
    k = min(na, n)
    env[:k] = np.linspace(0, 1, na, endpoint=False)[:k]
    if nd > 0 and na < n:
        k2 = min(na + nd, n)
        env[na:k2] = (1 - (1 - s) * (np.linspace(0, 1, nd, endpoint=False) ** curve))[: k2 - na]
    if nr > 0:
        nr = min(nr, n)
        env[n - nr:] *= np.linspace(1, 0, nr) ** 1.5
    return env


def fade(x, fin=0.002, fout=0.005):
    x = x.copy()
    a, b = secs(fin), secs(fout)
    if a:
        x[:a] *= np.linspace(0, 1, a)[:, None] if x.ndim == 2 else np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)[:, None] if x.ndim == 2 else np.linspace(1, 0, b)
    return x


# ---------------------------------------------------------------- effects
def reverb(x, room=0.8, damp=0.5, wet=0.3, width=1.0, pre=0.0, tail=2.5):
    x = st(x)
    pad = np.zeros((secs(tail), 2))
    xx = np.concatenate([x, pad])
    board = pb.Pedalboard([pb.Reverb(room_size=room, damping=damp, wet_level=1.0, dry_level=0.0, width=width)])
    w = board(xx.T.astype(np.float32), SR).T.astype(float)
    if pre > 0:
        w = np.concatenate([np.zeros((secs(pre), 2)), w])[: len(xx)]
    out = xx * (1 - wet * 0.0) + w * wet
    return out


def delay(x, t, fb=0.35, mix=0.25, tail=2.0):
    x = st(x)
    xx = np.concatenate([x, np.zeros((secs(tail), 2))])
    board = pb.Pedalboard([pb.Delay(delay_seconds=t, feedback=fb, mix=1.0)])
    w = board(xx.T.astype(np.float32), SR).T.astype(float)
    return xx + w * mix


def pingpong(x, t, fb=0.4, mix=0.25, tail=2.0, hp=400, lp=6000):
    x = st(x)
    mono = x.mean(1)
    n = len(mono) + secs(tail)
    out = np.zeros((n, 2))
    d = secs(t)
    src = np.concatenate([mono, np.zeros(secs(tail))])
    src = butter(butter(src, hp, "high", 2), lp, "low", 2)
    g = mix
    for k in range(1, 12):
        sh = d * k
        if sh >= n:
            break
        ch = (k - 1) % 2
        out[sh:, ch] += src[: n - sh] * g
        g *= fb
    xx = np.concatenate([x, np.zeros((secs(tail), 2))])
    return xx + out


def dist(x, drive=4.0, kind="tanh"):
    x = x * drive
    if kind == "tanh":
        return np.tanh(x)
    if kind == "hard":
        return np.clip(x, -1, 1)
    if kind == "fold":
        return np.sin(x)
    if kind == "asym":
        return np.tanh(x + 0.3) - np.tanh(0.3)
    return x


def width(x, amt=1.3):
    x = st(x)
    mid = (x[:, 0] + x[:, 1]) / 2
    side = (x[:, 0] - x[:, 1]) / 2 * amt
    return np.stack([mid + side, mid - side], 1)


def haas(x, ms=12):
    x = st(x).copy()
    d = secs(ms / 1000)
    x[:, 1] = np.concatenate([np.zeros(d), x[:-d, 1]]) if d else x[:, 1]
    return x


def pan(x, p):
    """p in -1..1, constant power"""
    x = st(x)
    a = (p + 1) * np.pi / 4
    return np.stack([x[:, 0] * np.cos(a) * np.sqrt(2), x[:, 1] * np.sin(a) * np.sqrt(2)], 1)


def compress(x, thresh=-18, ratio=4, attack=5, release=80, makeup=0):
    board = pb.Pedalboard([pb.Compressor(threshold_db=thresh, ratio=ratio, attack_ms=attack, release_ms=release), pb.Gain(makeup)])
    return board(st(x).T.astype(np.float32), SR).T.astype(float)


def limiter(x, thresh=-1.0, release=60):
    board = pb.Pedalboard([pb.Limiter(threshold_db=thresh, release_ms=release)])
    return board(st(x).T.astype(np.float32), SR).T.astype(float)


def stretch(x, factor, semis=0.0, crisp=True, formants=True):
    """factor > 1 = faster/shorter"""
    y = pb.time_stretch(st(x).T.astype(np.float32), SR, stretch_factor=factor, pitch_shift_in_semitones=semis,
                        high_quality=True, transient_mode="crisp" if crisp else "smooth", preserve_formants=formants)
    return y.T.astype(float)


def repitch(x, semis):
    """tape-style: pitch and speed together (resample)"""
    r = 2 ** (semis / 12)
    x = st(x)
    n = int(round(len(x) / r))
    src = np.arange(n) * r
    i0 = np.floor(src).astype(int)
    fr = src - i0
    i1 = np.minimum(i0 + 1, len(x) - 1)
    i0 = np.minimum(i0, len(x) - 1)
    return x[i0] * (1 - fr)[:, None] + x[i1] * fr[:, None]


# ---------------------------------------------------------------- buses
class Track:
    def __init__(self, n):
        self.buf = np.zeros((n, 2))

    def add(self, t, x, gain=1.0):
        x = st(x)
        i = secs(t)
        if i < 0:
            x = x[-i:]
            i = 0
        j = min(i + len(x), len(self.buf))
        if j > i:
            self.buf[i:j] += x[: j - i] * gain


def duck(n, hits, depth=0.8, attack=0.004, hold=0.02, release=0.16, curve=2.0):
    """sidechain gain curve: 1 - depth at each hit, recovering"""
    g = np.ones(n)
    shape_len = secs(attack + hold + release)
    t = np.arange(shape_len) / SR
    shp = np.ones(shape_len)
    a = t < attack
    shp[a] = 1 - depth * (t[a] / attack)
    h = (t >= attack) & (t < attack + hold)
    shp[h] = 1 - depth
    r = t >= attack + hold
    shp[r] = 1 - depth * (1 - ((t[r] - attack - hold) / release)) ** curve
    for ht in hits:
        i = secs(ht) - secs(attack)
        if i < 0 or i >= n:
            continue
        j = min(i + shape_len, n)
        g[i:j] = np.minimum(g[i:j], shp[: j - i])
    return g


def stretch_long(x, factor, semis=0.0, chunk=4.0, search=1.2, xfade=0.03, crisp=True, formants=True):
    """Chunked time-stretch: pedalboard/RubberBand drifts ~0.45 ms per second on long buffers, so stretch
    overlapping chunks and lay each at its exact position. Cuts go to the quietest point near each nominal
    boundary (pauses between phrases), joined with short linear crossfades."""
    x = st(x)
    n_in = len(x)
    n_out = int(round(n_in / factor))
    hop = secs(0.01)
    rms = np.sqrt(np.convolve(x.mean(1) ** 2, np.ones(hop) / hop, "same"))
    cuts = [0]
    t = chunk
    while secs(t) < n_in - secs(chunk / 2):
        a, b = secs(max(t - search, 0)), min(secs(t + search), n_in)
        c = a + int(np.argmin(rms[a:b]))
        cuts.append(c)
        t = c / SR + chunk
    cuts.append(n_in)
    out = np.zeros((n_out + secs(1.0), 2))
    pad = secs(0.3)
    xf = secs(xfade / 2)
    for k in range(len(cuts) - 1):
        s0, s1 = cuts[k], cuts[k + 1]
        a, b = max(0, s0 - pad), min(n_in, s1 + pad)
        y = stretch(x[a:b], factor, semis, crisp, formants)
        pos = int(round(a / factor))
        k0, k1 = int(round(s0 / factor)), int(round(s1 / factor))
        idx = np.arange(len(y)) + pos
        w_in = np.clip((idx - (k0 - xf)) / (2 * xf), 0, 1) if k > 0 else np.ones(len(y))
        w_out = np.clip(((k1 + xf) - idx) / (2 * xf), 0, 1) if k < len(cuts) - 2 else np.ones(len(y))
        w = np.minimum(w_in, w_out)
        e = min(len(out), pos + len(y))
        out[pos:e] += y[: e - pos] * w[: e - pos, None]
    return out[:n_out]
