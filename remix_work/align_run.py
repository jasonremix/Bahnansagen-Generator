import json, sys
sys.argv = ["x"]
exec(open("/home/user/Bahnansagen-Generator/remix_work/align_w2v.py").read().split('if __name__ == "__main__":')[0])
for c in ["Brauch ein Plan und ich tanz mit der Angst", "Brauch ein Plan und ich tanze mit der Angst"]:
    print(round(score(99.6, 104.9, c), 3), c)
LINES = [
    ("Hab's versucht, aber die Sucht zieht mich an", 93.9, 99.9),
    ("Brauch' ein Plan und ich tanze mit der Angst", 99.6, 104.9),
    ("Lass mich frei, lass mich frei, lass mich frei", 105.6, 110.2),
    ("Rauch mich ein, rauch mich ein, rauch mich ein", 110.2, 115.6),
    ("Verlier' Zeit, verlier' Zeit, nur zu zweit", 115.5, 120.6),
    ("Lass mich sein, ich sterbe lieber allein", 120.6, 125.6),
    ("Lass mich frei, lass mich frei, lass mich frei", 43.0, 47.6),
]
out = []
for text, a, b in LINES:
    ws = align(a, b, text)
    out.append({"text": text, "words": ws})
    print(" ".join(f"{w['w']}@{w['t0']:.2f}({w['score']:.2f})" for w in ws))
json.dump(out, open("/home/user/Bahnansagen-Generator/remix_work/align_words.json", "w"), ensure_ascii=False, indent=1)
