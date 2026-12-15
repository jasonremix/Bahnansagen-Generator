import json, sys
from faster_whisper import WhisperModel
model_name = sys.argv[1]; out = sys.argv[2]
m = WhisperModel(model_name, device='cpu', compute_type='int8', cpu_threads=4)
segs, info = m.transcribe('stems/htdemucs_ft/song/vocals.wav', language='de', word_timestamps=True, beam_size=5,
                          vad_filter=False, condition_on_previous_text=False, temperature=0.0)
res=[]
for s in segs:
    res.append({'t0':s.start,'t1':s.end,'text':s.text.strip(),'nsp':s.no_speech_prob,'words':[{'w':w.word.strip(),'t0':w.start,'t1':w.end,'p':w.probability} for w in s.words]})
    print(f"{s.start:7.2f}-{s.end:7.2f} [{s.no_speech_prob:.2f}] {s.text.strip()}", flush=True)
json.dump(res, open(out,'w'), ensure_ascii=False, indent=1)
