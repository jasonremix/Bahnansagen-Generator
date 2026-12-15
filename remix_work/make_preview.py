"""Cut the 60 s TikTok preview (bars 88..138) and build word-timed lyrics for the video."""
import json, sys
import numpy as np, soundfile as sf, librosa
sys.path.insert(0, "/home/user/Bahnansagen-Generator/remix_work")
from engine import SR, save, fade, secs
W = "/home/user/Bahnansagen-Generator/remix_work/"
BAR, BEAT = 1.2, 0.3
P0 = 88 * BAR            # preview start in the remix (a downbeat)
DUR = 60.0
FILM = W + "lmf-tiktok/"

# ---------------------------------------------------------------- audio
m, _ = sf.read(W + "out_master.wav")
seg = m[secs(P0): secs(P0 + DUR)].copy()
seg = fade(seg, 0.01, 1.2)
save(W + "preview_60s.wav", seg)

# ---------------------------------------------------------------- word timing (wav2vec2 forced alignment, orig time)
AL = json.load(open(W + "align_words.json"))


def ts(t_o):  # original -> stretched
    return (t_o - 0.06) * 0.92


def segB(t_o):  # cycles 12-23 are laid at remix 76.8 + (ts - 57.6)
    return 76.8 + (ts(t_o) - 57.6)


def mk(words, place, kind, text=None):
    ws = [{"w": w["w"], "t0": round(place(w["t0"]) - P0, 3), "t1": round(place(w["t1"]) - P0, 3)} for w in words]
    return {"text": text or " ".join(w["w"] for w in words), "kind": kind, "words": ws}


lines = [mk(L["words"], segB, "line", L["text"]) for L in AL[:6]]
hook = AL[2]["words"]  # hook-2 line 1, orig times
lmf = hook[:3]
for bar in (112, 116, 120, 124):
    place = lambda t, bar=bar: bar * BAR - 0.018 + (t - 106.03) * 0.92
    L = mk(lmf, place, "chop", "Lass mich frei")
    for w in L["words"]:
        w["w"] = w["w"].rstrip(",")
    lines.append(L)
    if bar in (116, 124):
        st = [{"w": "lass", "t0": round((bar + 3) * BAR + (2 + k / 2) * BEAT - P0, 3),
               "t1": round((bar + 3) * BAR + (2 + k / 2) * BEAT + 0.14 - P0, 3)} for k in range(4)]
        lines.append({"text": "lass lass lass lass", "kind": "stutter", "words": st})
for bar, w in [(114, "Ei!"), (118, "Waa!"), (122, "Ei!"), (126, "Waa!")]:
    lines.append({"text": w, "kind": "adlib", "words": [{"w": w, "t0": round(bar * BAR - P0, 3), "t1": round(bar * BAR + 0.6 - P0, 3)}]})
lines.append(mk(hook, lambda t: 128 * BAR + (ts(t) - 96.0), "outro", AL[2]["text"]))
lines.sort(key=lambda L: L["words"][0]["t0"])

A = json.load(open(W + "arrangement.json"))
kicks = [round(k - P0, 4) for k in A["kicks"] if P0 <= k < P0 + DUR]
json.dump({"lines": lines, "kicks": kicks, "bpm": 200, "start_bar": 88,
           "sections": [[n, round(b0 * BAR - P0, 3), round(b1 * BAR - P0, 3)] for n, b0, b1 in A["sections"] if b1 * BAR > P0]},
          open(FILM + "lyrics.json", "w"), ensure_ascii=False, indent=1)
json.dump({"offset": 0.0, "period": BEAT, "bpm": 200, "duration": DUR}, open(FILM + "beats.json", "w"))
for L in lines:
    print(f"{L['words'][0]['t0']:6.2f} [{L['kind']:7s}] " + " ".join(f"{w['w']}@{w['t0']:.2f}" for w in L["words"]))
