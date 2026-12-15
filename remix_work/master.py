"""Final master: clipper -> limiter -> true-peak limiter (4x). Reads pre_master.npy from remix.py."""
import json, sys
sys.path.insert(0, "/home/user/Bahnansagen-Generator/remix_work")
from engine import *  # noqa
import pyloudnorm as pyln
import scipy.signal as ss
W = "/home/user/Bahnansagen-Generator/remix_work/"
A = json.load(open(W + "arrangement.json"))
BAR = A["bar"]
drums = np.load(W + "pre_drums.npy").astype(float)
music = np.load(W + "pre_music.npy").astype(float)
DRUM_KNEE = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
METER = pyln.Meter(SR)
SEC = {n: (b0, b1) for n, b0, b1 in A["sections"]}
TARGET = float(sys.argv[1]) if len(sys.argv) > 1 else -6.2


def softclip(x, ceil=1.0, knee=0.7):
    """knee may be a per-sample array (section automation)"""
    knee = np.broadcast_to(np.asarray(knee, float), (len(x),))[:, None] * np.ones((1, x.shape[1]))
    a = np.abs(x); over = a > knee; y = x.copy()
    k = knee[over]
    y[over] = np.sign(x[over]) * (k + (ceil - k) * np.tanh((a[over] - k) / (ceil - k)))
    return y


# clip automation: kick sections clip at knee 0.7, quiet sections stay clean (knee 0.97)
_t = np.arange(len(drums)) / SR
_pts = [(0, 0.97), (8 * BAR - 0.05, 0.97), (8 * BAR, 0.7), (64 * BAR - 0.05, 0.7), (64 * BAR, 0.97), (84 * BAR - 0.05, 0.97),
        (84 * BAR, 0.75), (96 * BAR, 0.7), (len(drums) / SR, 0.7)]
KNEE = np.interp(_t, [p for p, _ in _pts], [k for _, k in _pts])


def truepeak(x):
    return 20 * np.log10(np.abs(ss.resample_poly(x, 4, 1, axis=0)).max())


from numba import njit
from scipy.ndimage import minimum_filter1d, uniform_filter1d


@njit(cache=True)
def _release(g, coef):
    out = np.empty_like(g)
    prev = 1.0
    for i in range(g.shape[0]):
        v = prev + (1.0 - prev) * coef
        if g[i] < v:
            v = g[i]
        out[i] = v
        prev = v
    return out


def tp_limit(x, ceil_db, look_ms=1.5, rel_ms=60.0):
    """brickwall lookahead limiter in the 4x-oversampled domain (true-peak safe)"""
    fs = SR * 4
    up = ss.resample_poly(x, 4, 1, axis=0)
    c = db(ceil_db)
    peak = np.abs(up).max(axis=1)
    greq = np.minimum(1.0, c / np.maximum(peak, 1e-9))
    L = int(look_ms / 1000 * fs)
    h = minimum_filter1d(greq, size=2 * L + 1)
    g = uniform_filter1d(h, size=L + 1)
    g = _release(g, 1 - np.exp(-1.0 / (rel_ms / 1000 * fs)))
    g = np.minimum(g, h)
    up = up * g[:, None]
    return ss.resample_poly(up, 1, 4, axis=0)


def master(g):
    # drum bus clipper (kick transients take the clipping, vocals/music stay clean), then glue
    m = compress(drums + music, -16, 1.6, 20, 150, 0.0)
    m = softclip(m * db(g), 1.0, KNEE)
    m = pb.Pedalboard([pb.Limiter(threshold_db=0.0, release_ms=80)])(m.T.astype(np.float32), SR).T.astype(float)
    m = tp_limit(m, -2.0)
    tp = truepeak(m)
    if tp > -1.3:  # residual overshoot: static trim
        m = m * db(-1.3 - tp)
    return m


b0, b1 = SEC["Drop 2"]
g = 6.0
for it in range(8):
    m = master(g)
    L = METER.integrated_loudness(m[int(b0 * BAR * SR):int(b1 * BAR * SR)])
    print(f"gain {g:+.2f} -> Drop 2 {L:.2f} LUFS, TP {truepeak(m):.2f} dBTP")
    if abs(L - TARGET) < 0.12:
        break
    g += (TARGET - L) * 1.3
save(W + "out_master.wav", m)
print("integrated", round(METER.integrated_loudness(m), 2))
