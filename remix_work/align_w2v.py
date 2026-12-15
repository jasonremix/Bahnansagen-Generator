"""Forced alignment of the preview lyrics on the ORIGINAL vocal stem with a German wav2vec2 CTC model,
plus acoustic scoring of disputed readings. Writes align_words.json (orig-time word onsets/offsets)."""
import glob, json, re, sys
import numpy as np, torch, torchaudio, librosa
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

W = "/home/user/Bahnansagen-Generator/remix_work/"
path = glob.glob("/root/.cache/huggingface/hub/models--jonatasgrosman--wav2vec2-large-xlsr-53-german/snapshots/*/")[0]
proc = Wav2Vec2Processor.from_pretrained(path)
model = Wav2Vec2ForCTC.from_pretrained(path).eval()
vocab = proc.tokenizer.get_vocab()
blank = vocab["<pad>"]
torch.set_num_threads(4)
y, _ = librosa.load(W + "stems/htdemucs_ft/song/vocals.wav", sr=16000)
STRIDE = 320 / 16000


def norm(t):
    t = t.lower().replace("ß", "ss")
    t = re.sub(r"[^a-zäöü' ]", "", t).replace("'", "")
    return re.sub(r" +", " ", t).strip()


def emis(a, b):
    x = y[int(a * 16000):int(b * 16000)]
    x = (x - x.mean()) / (x.std() + 1e-7)
    with torch.no_grad():
        lg = model(torch.tensor(x)[None]).logits
    return torch.log_softmax(lg, -1)[0]


def tokens(text):
    return [vocab[c] if c != " " else vocab["|"] for c in norm(text)]


def score(a, b, text):
    em = emis(a, b)
    tk = torch.tensor([tokens(text)])
    loss = torch.nn.functional.ctc_loss(em[:, None, :], tk, torch.tensor([em.shape[0]]), torch.tensor([tk.shape[1]]), blank=blank, reduction="sum")
    return loss.item() / tk.shape[1]


def align(a, b, text):
    em = emis(a, b)
    tk = tokens(text)
    ali, sc = torchaudio.functional.forced_align(em[None], torch.tensor([tk], dtype=torch.int32), blank=blank)
    ali = ali[0].numpy()
    sc = sc[0].exp().numpy()
    # token spans
    spans = []
    i = 0
    tki = 0
    prev = blank
    frames_for = [[] for _ in tk]
    j = -1
    for f, tok in enumerate(ali):
        if tok != blank and (tok != prev or prev == blank):
            j += 1
        if tok != blank:
            frames_for[j].append(f)
        prev = tok
    words, cur = [], []
    for k, t in enumerate(tk):
        if t == vocab["|"]:
            if cur:
                words.append(cur)
            cur = []
        else:
            cur.append(k)
    if cur:
        words.append(cur)
    out = []
    shown = text.split()
    for wi, idxs in enumerate(words):
        fr = [f for k in idxs for f in frames_for[k]]
        out.append({"w": shown[wi], "t0": round(a + min(fr) * STRIDE, 3), "t1": round(a + (max(fr) + 1) * STRIDE, 3),
                    "score": round(float(np.mean([sc[f] for f in fr])), 3)})
    return out


if __name__ == "__main__":
    # 1. disputed readings: lower CTC loss per token = the audio agrees more
    DISPUTES = [
        (99.6, 104.9, ["Brauch ein Blunt und ich tanz mit der Angst", "Brauch ein Plan und ich tanze mit der Angst",
                       "Brauch ein Blond und ich tanz mit der Angst", "Brauch keinen Plan und ich tanz mit der Angst",
                       "Brauch ein Blunt und ich tanze mit der Angst"]),
        (115.5, 120.6, ["Verlier Zeit verlier Zeit nur zu zweit", "Verliert Zeit verliert Zeit nur zur Zeit",
                        "Verlier Zeit verlier Zeit nur zur Zeit"]),
        (120.6, 125.6, ["Lass mich sein ich sterbe lieber allein", "Lass mich sein ich sterb in Liebe allein",
                        "Lass mich sein ich sterb lieber allein"]),
        (93.9, 99.9, ["Habs versucht aber die Sucht zieht mich an", "Hab es versucht aber die Sucht zieht mich an"]),
    ]
    best = {}
    for a, b, cands in DISPUTES:
        res = sorted((score(a, b, c), c) for c in cands)
        print(f"@ {a}-{b}")
        for l, c in res:
            print(f"   {l:.3f}  {c}")
        best[(a, b)] = res[0][1]
    # 2. align the preview lines
    LINES = json.loads(sys.argv[1]) if len(sys.argv) > 1 else None
