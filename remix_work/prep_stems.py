import sys; sys.path.insert(0,'.')
from engine import *
F = 100/92.0   # speed-up: 92 BPM -> 100 BPM (half-time of 200)
OFF = 0.06     # original beat 0
for s in ['vocals','other','bass','drums']:
    y = load(f'stems/htdemucs_ft/song/{s}.wav')
    y = y[secs(OFF):]          # so stretched t=0 is original beat 0
    z = stretch_long(y, F, 0.0, crisp=(s!="other"), formants=True)
    save(f'stems/{s}_200.wav', z, 'FLOAT')
    print(s, len(y)/SR, '->', len(z)/SR)
