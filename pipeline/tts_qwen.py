"""Qwen3-TTS-Worker (Apache-2.0, lokal): klont die feste Kanalstimme aus pipeline/voice/.

Liest JSON-Zeilen {"text", "out", "seed"} von stdin, schreibt die Aufnahme, antwortet "ok"."""
import json, os, sys
import soundfile as sf, torch
from qwen_tts import Qwen3TTSModel

torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "4")))
voice = os.environ["QWEN_VOICE"]                     # Pfad ohne Endung: .wav + .txt
m = Qwen3TTSModel.from_pretrained(os.environ.get("QWEN_MODEL", "Qwen/Qwen3-TTS-12Hz-1.7B-Base"),
                                  device_map="cpu", dtype=torch.float32)
prompt = m.create_voice_clone_prompt(ref_audio=voice + ".wav", ref_text=open(voice + ".txt", encoding="utf-8").read().strip())
print("ready", flush=True)
for line in sys.stdin:
    job = json.loads(line)
    torch.manual_seed(job.get("seed", 1))
    w, sr = m.generate_voice_clone(text=job["text"], language="German", voice_clone_prompt=prompt)
    sf.write(job["out"], w[0], sr)
    print("ok", flush=True)
