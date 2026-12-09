"""Stimmen-Worker: liest JSON-Zeilen {"text":..., "out":...} von stdin, schreibt WAV, antwortet "ok"."""
import json, sys, torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

torch.set_num_threads(4)
torch.manual_seed(1)
import os
_local = os.environ.get("CB_LOCAL", "/home/user/cb_v3")   # v3-Textmodell: weniger Gebrabbel
_local = _local if os.path.isdir(_local) else None
m = (ChatterboxMultilingualTTS.from_local(_local, "cpu") if _local
     else ChatterboxMultilingualTTS.from_pretrained(device="cpu"))
print("ready", flush=True)
for line in sys.stdin:
    job = json.loads(line)
    torch.manual_seed(job.get("seed", 1))
    w = m.generate(job["text"], language_id="de", exaggeration=job.get("exaggeration", 0.6),
                   cfg_weight=job.get("cfg", 0.5))
    ta.save(job["out"], w, m.sr)
    print("ok", flush=True)
