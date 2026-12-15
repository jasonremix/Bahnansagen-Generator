"""FEDX - Lass mich frei (Festival Uptempo Remix) - full arrangement at 200 BPM, A minor.

Original: 92 BPM, A minor, cycle = Am(4) F(2) Dm(2) original beats. Vocals are time-stretched 92 -> 100 BPM
(half-time of 200), so one original cycle = 16 remix beats = 4 remix bars.
"""
import json
import sys

sys.path.insert(0, "/home/user/Bahnansagen-Generator/remix_work")
from engine import *  # noqa
import instruments as I
from instruments import KickDesigner, clap, snare, hat, ride, crash, riser, downlifter, impact, snare_roll, supersaw, pad, piano, screech

W = "/home/user/Bahnansagen-Generator/remix_work/"
BPM = 200
BEAT = 60 / BPM
BAR = 4 * BEAT
I.BEAT = BEAT
NBARS = 136
TAIL = 4.0
TOTAL = NBARS * BAR + TAIL
N = secs(TOTAL)


def T(bar, beat=0.0):
    return bar * BAR + beat * BEAT


# ------------------------------------------------------------------ harmony
CHORD = {  # voice-led triads (around A3..F4)
    "Am": [57, 60, 64], "F": [57, 60, 65], "Dm": [57, 62, 65], "E": [56, 59, 64], "G": [55, 59, 62], "C": [55, 60, 64],
}
BASS = {"Am": 45, "F": 41, "Dm": 38, "E": 40, "G": 43, "C": 36}
KROOT = {"Am": 33, "F": 29, "Dm": 38, "E": 28, "G": 31, "C": 36}
NORMAL = ["Am", "Am", "F", "Dm"]
VAR = ["F", "F", "F", "Dm"]
TURN = ["Am", "Am", "F", "E"]


def orig_cycle(bar):
    if bar < 48:
        return bar // 4
    if 64 <= bar < 112:
        return 12 + (bar - 64) // 4
    return None


def chord_of(bar):
    c = orig_cycle(bar)
    if c is not None:
        return (VAR if c in (0, 8, 16) else NORMAL)[bar % 4]
    if bar in range(60, 64) or bar in range(124, 128):
        return TURN[bar % 4]
    return NORMAL[bar % 4]


SECTIONS = [("Intro", 0, 16), ("Build 1", 16, 32), ("Drop 1", 32, 48), ("Lead Drop", 48, 64), ("Breakdown", 64, 80),
            ("Climax Build", 80, 96), ("Drop 2", 96, 112), ("Raw Drop", 112, 128), ("Outro", 128, 136)]

# hook melody (from the sung hook, pYIN + cleanup). step = 1/8 remix beat-pair: 32 steps per 4-bar cycle,
# one step = 0.15 s (an original 16th = a remix 8th). (step, midi, length_steps)
HOOK = [
    [(12, 64, 2), (14, 66, 1), (15, 67, 1), (16, 67, 2), (18, 67, 2), (20, 64, 2), (22, 62, 6), (28, 60, 3), (31, 57, 9)],
    [(10, 64, 2), (12, 64, 2), (14, 65, 1), (15, 67, 1), (16, 67, 4), (20, 64, 2), (22, 62, 4), (26, 64, 2), (28, 62, 2), (30, 62, 1), (31, 64, 9)],
    [(11, 64, 1), (12, 64, 1), (13, 64, 1), (14, 67, 1), (15, 69, 1), (16, 69, 6), (22, 67, 2), (27, 64, 3), (30, 64, 10)],
    [(8, 64, 2), (10, 59, 2), (12, 60, 2), (14, 63, 1), (15, 64, 1), (16, 64, 4), (20, 64, 4), (24, 62, 4), (28, 60, 2), (30, 59, 1), (31, 57, 12)],
]
STEP = BEAT / 2

# ------------------------------------------------------------------ tracks
names = ["kick", "clap", "hats", "ride", "crash", "fx", "fxdry", "lead", "rawlead", "chords", "pad", "piano", "sub",
         "vox", "voxchop", "other", "loops", "perc"]
TR = {k: Track(N) for k in names}
KICK_HITS = []
EVENTS = []  # for the video: (time, kind, info)

kd = KickDesigner()


def put_kick(t, note, length=BEAT, style="chirp", gain=1.0, blend=0.45):
    TR["kick"].add(t, kd.kick(note, length, style, blend=blend), gain)
    KICK_HITS.append(t)


def kick_bars(b0, b1, melody=True, roll=True, gain=1.0, style="chirp", skip_last_beats=0):
    for bar in range(b0, b1):
        ch = chord_of(bar)
        r = KROOT[ch]
        pos = bar % 4
        notes = [r, r, r, r]
        if melody:
            if pos == 1:
                notes = [r, r, r, r + 3 if ch == "Am" else r]
            if pos == 2 and ch == "F":
                notes = [r, r, r + 4, r]
            if pos == 3:
                notes = [r, r, r, r]
        for b in range(4):
            if bar == b1 - 1 and b >= 4 - skip_last_beats:
                continue
            if roll and pos == 3 and b == 3 and melody:
                put_kick(T(bar, 3), notes[3], BEAT / 2, "screechkick", gain * 0.95)
                put_kick(T(bar, 3.5), notes[3] + 2, BEAT / 2, "screechkick", gain * 0.95)
            else:
                put_kick(T(bar, b), notes[b], BEAT, style, gain)


def claps(b0, b1, gain=1.0, every=False):
    for bar in range(b0, b1):
        for b in ([0, 1, 2, 3] if every else [1, 3]):
            TR["clap"].add(T(bar, b), clap(seed=bar * 4 + b), gain)
            TR["clap"].add(T(bar, b), snare(seed=bar + b, length=0.18), gain * 0.35)


def hats(b0, b1, kind="off", gain=1.0):
    for bar in range(b0, b1):
        for b in range(4):
            if kind == "off":
                TR["hats"].add(T(bar, b + 0.5), hat(seed=b, open_=True), gain * 0.8)
            elif kind == "16":
                for s in range(4):
                    TR["hats"].add(T(bar, b + s / 4), hat(seed=s + b), gain * (0.9 if s == 2 else 0.5))
            elif kind == "8":
                TR["hats"].add(T(bar, b + 0.5), hat(seed=b), gain)


def rides(b0, b1, gain=1.0):
    for bar in range(b0, b1):
        for b in range(4):
            TR["ride"].add(T(bar, b + 0.5), ride(seed=b), gain)


def crash_at(bar, gain=1.0):
    TR["crash"].add(T(bar), crash(seed=bar), gain)


def chord_pad(b0, b1, gain=1.0, cutoff=2400):
    for bar in range(b0, b1):
        ch = chord_of(bar)
        TR["pad"].add(T(bar), pad(CHORD[ch], BAR, cutoff=cutoff, seed=bar), gain)


def sub_notes(b0, b1, gain=1.0):
    for bar in range(b0, b1):
        ch = chord_of(bar)
        n = secs(BAR)
        x = sine(hz(BASS[ch] - 12), n) * adsr(n, 0.05, 0.0, 1.0, 0.1)
        TR["sub"].add(T(bar), st(x) * 0.5, gain)


def melody(track, b0, b1, transpose=12, gain=1.0, kind="saw", cutoff=9000):
    """play HOOK lines over 4-bar cycles from bar b0 to b1 (cycle line = (bar-b0)//4 % 4)"""
    for cb in range(b0, b1, 4):
        line = HOOK[((cb - b0) // 4) % 4]
        for step, note, ln in line:
            t = T(cb) + step * STEP
            if t >= T(b1):
                continue
            dur = min(ln * STEP, T(b1) - t) * 0.97
            nt = note + transpose
            if kind == "saw":
                x = supersaw([nt], dur, voices=9, detune=0.32, cutoff=cutoff, res=0.7, a=0.004, d=0.15, s=0.85, r=0.12, seed=step + cb)
                x += supersaw([nt - 12], dur, voices=5, detune=0.2, cutoff=cutoff * 0.6, a=0.004, d=0.15, s=0.8, r=0.12, seed=step + cb + 99) * 0.55
            else:  # raw lead: distorted saw stack
                x = supersaw([nt], dur, voices=7, detune=0.4, cutoff=7000, res=0.9, a=0.002, d=0.08, s=0.9, r=0.05, seed=step)
                x = np.tanh(x * 9.0) * 0.35
                x = peq(x, 1800, 5, 1.0)
            track.add(t, x, gain)
            EVENTS.append((round(t, 3), "lead", nt))


def offbeat_stabs(b0, b1, gain=1.0):
    for bar in range(b0, b1):
        ch = chord_of(bar)
        for b in range(4):
            x = supersaw([n + 12 for n in CHORD[ch]], BEAT * 0.42, voices=7, detune=0.3, cutoff=6500, a=0.002, d=0.08, s=0.6, r=0.05, seed=b)
            TR["chords"].add(T(bar, b + 0.5), x, gain)


def sustained_chords(b0, b1, gain=1.0, cutoff=7000, cut_end=None):
    for bar in range(b0, b1):
        ch = chord_of(bar)
        c = cutoff if cut_end is None else cutoff * (cut_end / cutoff) ** ((bar - b0) / max(1, b1 - b0 - 1))
        x = supersaw([n + 12 for n in CHORD[ch]] + [CHORD[ch][0]], BAR, voices=7, detune=0.3, cutoff=c, a=0.01, d=0.2, s=0.9, r=0.1, seed=bar)
        TR["chords"].add(T(bar), x, gain)


# ------------------------------------------------------------------ vocals
voc = load(W + "stems/vocals_200.wav")
oth = load(W + "stems/other_200.wav")


def chunk(x, t0, t1, fin=0.01, fout=0.08):
    return fade(x[secs(t0):secs(t1)], fin, fout)


# seg A: cycles 0-11 (t_s 0 .. 57.6) -> remix 0 .. 57.6 ; seg B: cycles 12-23 (t_s 57.6 .. 115.2) -> remix 76.8 ..
TR["vox"].add(0.0, chunk(voc, 0.0, 57.85, 0.005, 0.2))
TR["vox"].add(T(64) - 0.05, chunk(voc, 57.55, 115.45, 0.05, 0.25))

# ------------------------------------------------------------------ INTRO 0-16
x = chunk(oth, 0.0, T(16))
n = len(x)
fc = 350 * (9000 / 350) ** np.clip(np.arange(n) / secs(T(8)), 0, 1) ** 1.5
TR["other"].add(0.0, svf(x, fc, 0.9, "lp"), 0.9)
chord_pad(0, 16, 0.45, cutoff=1800)
kick_bars(8, 16, melody=False, roll=False, gain=0.85)
hats(12, 16, "8", 0.6)
crash_at(8, 0.7)
TR["fx"].add(T(12), riser(T(4), 400, 7000, seed=21, gain=0.35))
TR["fx"].add(T(16), impact(gain=0.5))
crash_at(16, 0.9)

# ------------------------------------------------------------------ BUILD 1 16-32
kick_bars(16, 24, melody=True, roll=True)
claps(16, 28, 0.8)
hats(16, 28, "off", 0.8)
psy = load(W + "src/psy.wav")[: secs(8 * 60 / 149.63)]
psy = stretch(psy, (8 * 60 / 149.63) / 2.4)  # 8 beats @ ~150 -> 8 beats @ 200
psy = butter(psy, 350, "high", 4)
for bar in range(16, 24, 2):
    TR["loops"].add(T(bar), fade(psy[: secs(2.4)], 0.003, 0.01), 0.55)
chord_pad(16, 24, 0.35, cutoff=2200)
sustained_chords(24, 32, 0.55, cutoff=500, cut_end=7000)
TR["fx"].add(T(24), snare_roll(T(8), 4, 32, gain=0.5))
TR["fx"].add(T(24), riser(T(8), 300, 10000, gain=0.45))
# kick thins out bars 24-27 (high-pass sweep applied later), stops at 28 -> tension
kick_bars(24, 28, melody=False, roll=False, gain=0.9)
TR["fx"].add(T(32), impact(gain=0.9))

# ------------------------------------------------------------------ DROP 1 32-48 (hook 1 vocals)
kick_bars(32, 48)
claps(32, 48)
hats(32, 48, "off", 0.9)
rides(32, 48, 0.5)
offbeat_stabs(32, 48, 0.55)
for b in (32, 40):
    crash_at(b)
for cb in range(32, 48, 4):  # screech accent at the end of every cycle
    TR["rawlead"].add(T(cb + 3, 2), screech(69, BEAT * 1.5, bend=-12, formant=2200), 0.7)
TR["fx"].add(T(47), downlifter(BAR * 1.5, gain=0.35))

# ------------------------------------------------------------------ LEAD DROP 48-64
kick_bars(48, 62)
kick_bars(62, 64, melody=False, roll=False)
claps(48, 64)
hats(48, 64, "off", 0.9)
rides(48, 64, 0.6)
melody(TR["lead"], 48, 64, transpose=12, gain=0.9)
melody(TR["rawlead"], 48, 64, transpose=0, gain=0.55, kind="raw")
sustained_chords(48, 64, 0.25, cutoff=4000)
for b in (48, 56):
    crash_at(b)
# vocal chop "Lass mich frei" (hook 1, first phrase) at the head of both halves
lmf1 = chunk(voc, (43.48 - 0.06) * 0.92, (44.56 - 0.06) * 0.92, 0.004, 0.05)   # "Lass mich frei" onset 43.50
for b in (48, 56):
    TR["voxchop"].add(T(b) - 0.018, lmf1, 1.0)
    EVENTS.append((round(T(b), 3), "chop", "Lass mich frei"))
TR["fx"].add(T(63), downlifter(BAR * 2, gain=0.4))

# ------------------------------------------------------------------ BREAKDOWN 64-80
x = chunk(oth, 57.6, 76.8 + 0.3)
TR["other"].add(T(64), x, 1.0)
chord_pad(64, 80, 0.55, cutoff=2600)
sub_notes(64, 80, 0.7)
for bar in range(64, 80):  # half-time piano chords
    ch = chord_of(bar)
    TR["piano"].add(T(bar), piano(CHORD[ch] + [CHORD[ch][0] + 12], BAR * 0.9, seed=bar), 0.8)
    TR["piano"].add(T(bar, 2.5), piano([CHORD[ch][2] + 12], BEAT, seed=bar + 1), 0.45)
hats(72, 80, "8", 0.35)
crash_at(64, 0.8)
TR["fx"].add(T(64), impact(gain=0.6))
TR["fx"].add(T(78), riser(T(2), 300, 6000, seed=31, gain=0.25))

# ------------------------------------------------------------------ CLIMAX BUILD 80-96
sustained_chords(80, 96, 0.5, cutoff=350, cut_end=9000)
melody(TR["lead"], 80, 88, transpose=12, gain=0.5)  # teaser (filtered later)
melody(TR["lead"], 88, 96, transpose=12, gain=0.65)
sub_notes(80, 88, 0.5)
kick_bars(84, 88, melody=False, roll=False, gain=0.7)
for bar in range(88, 96):  # kick in 8ths -> 16ths: the classic acceleration
    for s in range(8 if bar < 92 else 16):
        put_kick(T(bar, s * (4 / (8 if bar < 92 else 16))), KROOT[chord_of(bar)], BEAT / (2 if bar < 92 else 4), gain=0.75 + 0.03 * (bar - 88))
TR["fx"].add(T(84), snare_roll(T(12), 4, 32, gain=0.55))
TR["fx"].add(T(88), riser(T(8), 250, 12000, seed=41, gain=0.55))
crash_at(80, 0.8)
TR["fx"].add(T(96), impact(gain=1.0))

# ------------------------------------------------------------------ DROP 2 96-112 (hook 2, euphoric)
kick_bars(96, 112)
claps(96, 112)
hats(96, 112, "off", 1.0)
rides(96, 112, 0.6)
sustained_chords(96, 112, 0.45, cutoff=7500)
melody(TR["lead"], 96, 112, transpose=12, gain=0.75)
for b in (96, 104):
    crash_at(b)
TR["fx"].add(T(111), downlifter(BAR, gain=0.3))

# ------------------------------------------------------------------ RAW DROP 112-128 (your bass-lead loops)
riot = stretch(load(W + "src/lead_riot.wav"), 200 / 210, 5.0)  # 210 -> 200 BPM, E -> A
riot = riot[: secs(T(8))]
surge = stretch(load(W + "src/lead_surge.wav"), 200 / 210, 1.0)[: secs(T(8))]  # G#/A# -> A/B
TR["loops"].add(T(112), fade(riot, 0.001, 0.02), 1.0)
TR["loops"].add(T(120), fade(surge, 0.001, 0.02), 0.95)
for bar in range(112, 128):
    for b in range(4):
        KICK_HITS.append(T(bar, b))
claps(112, 128, 1.0)
hats(112, 128, "off", 0.9)
rides(120, 128, 0.6)
crash_at(112)
crash_at(120)
for cb in range(112, 128, 2):
    TR["rawlead"].add(T(cb + 1, 2), screech(69 if (cb // 2) % 2 == 0 else 72, BEAT * 1.4, bend=-7 if cb % 4 else 5, formant=2500), 0.75)
# vocal chops + ad-libs
lmf2 = chunk(voc, (106.03 - 0.06) * 0.92, (107.06 - 0.06) * 0.92, 0.004, 0.05)  # onset 106.05: lands on the one
lass = chunk(voc, (106.03 - 0.06) * 0.92, (106.21 - 0.06) * 0.92, 0.003, 0.025)
for b in (112, 116, 120, 124):
    TR["voxchop"].add(T(b) - 0.018, lmf2, 1.0)
    EVENTS.append((round(T(b), 3), "chop", "Lass mich frei"))
    for k, bb in enumerate([2, 2.5, 3, 3.5]):  # stutter "lass-lass-lass-lass" into the next phrase
        if b in (116, 124):
            TR["voxchop"].add(T(b + 3, bb) - 0.018, lass, 0.7 + 0.08 * k)
ei = chunk(voc, (129.78 - 0.06) * 0.92, (130.40 - 0.06) * 0.92, 0.004, 0.08)
waa = chunk(voc, (132.36 - 0.06) * 0.92, (133.05 - 0.06) * 0.92, 0.004, 0.08)
TR["voxchop"].add(T(114) - 0.018, ei, 0.9)
TR["voxchop"].add(T(118) - 0.018, waa, 0.9)
TR["voxchop"].add(T(122) - 0.018, ei, 0.9)
TR["voxchop"].add(T(126) - 0.018, waa, 0.9)
for tt, w in [(T(114), "Ei!"), (T(118), "Waa!"), (T(122), "Ei!"), (T(126), "Waa!")]:
    EVENTS.append((round(tt, 3), "adlib", w))
vl = load(W + "src/vox_loop.wav")
vl = stretch(vl, 200 / 151.17, 2.0)
vl = butter(vl, 500, "high", 3)
TR["perc"].add(T(120) + 0.011 * 151.17 / 200, vl[: secs(T(8))], 0.35)
TR["fx"].add(T(127), riser(BAR, 500, 8000, seed=51, gain=0.3))

# ------------------------------------------------------------------ OUTRO 128-136
kick_bars(128, 136, melody=False, roll=False, gain=0.95)
claps(128, 132, 0.7)
hats(128, 134, "off", 0.7)
chord_pad(128, 136, 0.5, cutoff=2000)
crash_at(128)
lmf_full = chunk(voc, (105.30 - 0.06) * 0.92, (109.60 - 0.06) * 0.92, 0.005, 0.3)
TR["vox"].add(T(128) + ((105.30 - 0.06) * 0.92 - 96.0) - 0.0, lmf_full, 1.0)
TR["fx"].add(T(136), impact(gain=1.0))
crash_at(136, 1.0)
# last chord + final kick on 136
TR["pad"].add(T(136), pad(CHORD["Am"] + [45], 3.0, cutoff=2500, seed=7), 0.7)
put_kick(T(136), 33, 0.6)

# ------------------------------------------------------------------ automation (filters on segments)
def seg_filter(track, t0, t1, f0, f1, mode="lp", res=0.8):
    a, b = secs(t0), secs(t1)
    seg = track.buf[a:b]
    n = b - a
    fc = f0 * (f1 / f0) ** (np.arange(n) / n)
    track.buf[a:b] = svf(seg, fc, res, mode)


seg_filter(TR["kick"], T(8), T(16), 180, 4000, "lp")      # intro kick opens up
seg_filter(TR["kick"], T(24), T(28), 30, 900, "hp")       # build: kick thins out
seg_filter(TR["kick"], T(84), T(95), 25, 700, "hp", 0.7)   # climax build: kick thins out while accelerating
seg_filter(TR["lead"], T(80), T(96), 400, 12000, "lp")    # teaser lead opens
seg_filter(TR["kick"], T(130), T(136), 6000, 250, "lp")   # outro closes
seg_filter(TR["pad"], T(128), T(136), 3000, 400, "lp")
# hard silence on the last beat before both main drops (all but vocals)
for k in ["kick", "clap", "hats", "ride", "chords", "pad", "loops", "lead", "rawlead", "sub", "other", "piano"]:
    for bstart in (T(31, 3), T(95, 3)):
        a, b = secs(bstart), secs(bstart + BEAT)
        g = np.ones(b - a)
        g[: secs(0.01)] = np.linspace(1, 0, secs(0.01))
        g[secs(0.01):] = 0
        TR[k].buf[a:b] *= g[:, None]
# fx gets cut too, except the impacts that land on the drops
for bstart in (T(31, 3), T(95, 3)):
    a, b = secs(bstart), secs(bstart + BEAT)
    TR["fx"].buf[a:b] *= np.linspace(1, 0.0, b - a)[:, None] ** 3

# ------------------------------------------------------------------ bus processing
KICK_HITS = sorted(set(round(k, 4) for k in KICK_HITS))
duck_hard = duck(N, KICK_HITS, depth=0.85, attack=0.003, hold=0.015, release=0.2)
duck_mid = duck(N, KICK_HITS, depth=0.55, attack=0.003, hold=0.01, release=0.18)
duck_soft = duck(N, KICK_HITS, depth=0.25, attack=0.003, hold=0.0, release=0.15)


def bus(name, chain):
    return chain(TR[name].buf)


def vocal_chain(x, verb=0.18, dly=0.14):
    x = butter(x, 110, "high", 3)
    x = peq(x, 320, -2.5, 1.0)
    x = peq(x, 3200, 3.0, 0.9)
    x = shelf(x, 9000, 2.5, "high")
    x = compress(x, -22, 3.5, 4, 90, 6)
    x = np.tanh(x * 1.3) / 1.3
    wet = reverb(x, room=0.72, damp=0.45, wet=1.0, tail=0)[: len(x)] * verb
    wet = butter(wet, 300, "high", 2)
    d = pingpong(x, BEAT * 2, fb=0.32, mix=1.0, tail=0)[: len(x)] - x
    return x + wet + d * dly


kick = TR["kick"].buf
kick = peq(kick, 55, 1.5, 0.8)
kick = compress(kick, -8, 2.0, 2, 60, 0)
clp = TR["clap"].buf
clp = clp + reverb(clp, room=0.5, damp=0.4, wet=1.0, tail=0)[:N] * 0.25
hts = butter(TR["hats"].buf, 6000, "high", 2) + TR["ride"].buf
crs = TR["crash"].buf
lead = TR["lead"].buf
lead = lead + reverb(lead, room=0.85, damp=0.35, wet=1.0, tail=0)[:N] * 0.35
lead = lead + (pingpong(lead, BEAT * 1.5, fb=0.3, mix=1.0, tail=0)[:N] - lead) * 0.15
lead = peq(width(lead, 1.25), 2600, -3.0, 0.8) * duck_hard[:, None]
raw = TR["rawlead"].buf
raw = raw + reverb(raw, room=0.6, wet=1.0, tail=0)[:N] * 0.2
raw = raw * duck_hard[:, None]
chd = TR["chords"].buf
chd = chd + reverb(chd, room=0.8, wet=1.0, tail=0)[:N] * 0.3
chd = peq(width(chd, 1.3), 2600, -3.0, 0.8) * duck_hard[:, None]
pd = TR["pad"].buf
pd = (pd + reverb(pd, room=0.9, damp=0.5, wet=1.0, tail=0)[:N] * 0.45) * duck_mid[:, None]
pno = TR["piano"].buf
pno = pno + reverb(pno, room=0.85, wet=1.0, tail=0)[:N] * 0.4
sub = TR["sub"].buf * duck_mid[:, None]
oth_b = butter(TR["other"].buf, 140, "high", 2) * duck_mid[:, None]
vox = vocal_chain(TR["vox"].buf) * duck_soft[:, None]
chop = vocal_chain(TR["voxchop"].buf, verb=0.22, dly=0.2) * duck_soft[:, None]
loops = TR["loops"].buf
_a, _b = secs(T(112)), secs(T(128))
_l = loops[_a:_b]
_l = peq(_l, 950, 4.5, 0.9)
_l = peq(_l, 2600, 3.5, 1.0)
_l = _l + butter(np.tanh(butter(_l, 250, "high", 2) * 4.0), 9000, "low", 2) * 0.35  # parallel grit on the mids
loops[_a:_b] = _l
perc = TR["perc"].buf * duck_mid[:, None]
fxb = TR["fx"].buf
fxb = fxb + reverb(fxb, room=0.8, wet=1.0, tail=0)[:N] * 0.2

RAW = {"kick": kick, "clap": clp, "hats": hts, "crash": crs, "lead": lead, "rawlead": raw, "chords": chd, "pad": pd,
       "piano": pno, "sub": sub, "other": oth_b, "vox": vox, "voxchop": chop, "loops": loops, "perc": perc, "fx": fxb}
import pyloudnorm as pyln  # noqa
import pedalboard as pb  # noqa
METER = pyln.Meter(SR)
SEC = {name: (b0, b1) for name, b0, b1 in SECTIONS}
# gain staging: (reference section, target LUFS of that stem inside it)
TARGET = {
    "kick": ("Drop 2", -12.0), "loops": ("Raw Drop", -12.5), "clap": ("Drop 2", -19.5), "hats": ("Drop 2", -27.0),
    "crash": ("Drop 2", -28.0), "lead": ("Drop 2", -19.5), "rawlead": ("Lead Drop", -22.5), "chords": ("Drop 2", -23.0),
    "pad": ("Breakdown", -23.0), "piano": ("Breakdown", -22.0), "sub": ("Breakdown", -23.0), "other": ("Breakdown", -19.5),
    "vox": ("Drop 2", -15.0), "voxchop": ("Lead Drop", -16.5), "perc": ("Raw Drop", -29.0), "fx": ("Climax Build", -19.0),
}
STEMS = {}
for k, x in RAW.items():
    sec, tgt = TARGET[k]
    b0, b1 = SEC[sec]
    L = METER.integrated_loudness(x[secs(T(b0)):secs(T(b1))])
    g = tgt - L
    STEMS[k] = x * db(g)
    print(f"  {k:8s} {L:6.1f} LUFS in {sec:12s} -> gain {g:+5.1f} dB")
mix = sum(STEMS.values())
# macro dynamics: quieter intro / breakdown so the drops hit harder
DYN = [(0, -7.5), (T(8), -7.5), (T(8) + 0.01, -5.0), (T(16) - 0.01, -2.5), (T(16), -1.8), (T(32) - 0.01, -1.2), (T(32), 0.0), (T(64) - 0.6, 0.0), (T(64), -6.5),
       (T(80) - 0.01, -6.0), (T(80), -5.0), (T(95), -1.0), (T(96), 0.0), (T(130), 0.0), (TOTAL, -2.0)]
_tt = np.arange(N) / SR
dyn_db = np.interp(_tt, [p for p, _ in DYN], [g for _, g in DYN])
mix = mix * db(dyn_db)[:, None]
np.savez_compressed(W + "stems_mix.npz", **{k: v.astype(np.float32) for k, v in STEMS.items()})
DRUMS = ["kick", "clap", "loops"]
_dyn = db(dyn_db)[:, None]
drum_bus = sum(STEMS[k] for k in DRUMS) * _dyn
music_bus = sum(v for k, v in STEMS.items() if k not in DRUMS) * _dyn
for _nm, _b in (("drums", drum_bus), ("music", music_bus)):
    _b = butter(_b, 25, "high", 2)
    _b = peq(_b, 250, -1.0, 0.8)
    _b = shelf(_b, 11000, 1.0, "high")
    np.save(W + f"pre_{_nm}.npy", _b.astype(np.float32))

# ------------------------------------------------------------------ master
pre = butter(mix, 25, "high", 2)
pre = peq(pre, 250, -1.0, 0.8)
pre = shelf(pre, 11000, 1.0, "high")
pre = compress(pre, -16, 1.6, 20, 150, 0.0)
np.save(W + "pre_master.npy", pre.astype(np.float32))


def softclip(x, ceil=0.95, knee=0.75):
    a = np.abs(x)
    over = a > knee
    y = x.copy()
    y[over] = np.sign(x[over]) * (knee + (ceil - knee) * np.tanh((a[over] - knee) / (ceil - knee)))
    return y


def tp_limit(x, ceil_db=-1.6):
    """true-peak limiter: band-limit, limit at 4x oversampling, back down"""
    import scipy.signal as _ss
    x = butter(x, 19000, "low", 8)
    up = _ss.resample_poly(x, 4, 1, axis=0)
    up = pb.Pedalboard([pb.Limiter(threshold_db=ceil_db, release_ms=60)])(up.T.astype(np.float32), SR * 4).T.astype(float)
    up = np.clip(up, -db(ceil_db), db(ceil_db))
    return _ss.resample_poly(up, 1, 4, axis=0)


def master(gain_db):
    m = softclip(pre * db(gain_db), 1.0, 0.7)   # clipper takes the kick transients (classic hard-dance mastering)
    m = limiter(m * db(-0.3), -1.5, 80)
    m = tp_limit(m, -1.8)
    return np.clip(m, -db(-1.6), db(-1.6))


b0, b1 = SEC["Drop 2"]
g = 0.0
for it in range(6):
    m = master(g)
    L = METER.integrated_loudness(m[secs(T(b0)):secs(T(b1))])
    print(f"  master gain {g:+.2f} dB -> Drop 2 {L:.2f} LUFS")
    if abs(L - (-6.0)) < 0.15:
        break
    g += (-6.0 - L) * 1.2
save(W + "out_master.wav", m)
json.dump({"bpm": BPM, "bar": BAR, "sections": SECTIONS, "kicks": KICK_HITS, "events": EVENTS, "total": TOTAL,
           "chords": [chord_of(b) for b in range(NBARS)]}, open(W + "arrangement.json", "w"))
print("rendered", TOTAL, "s; peak", np.abs(m).max(), "integrated", METER.integrated_loudness(m))
