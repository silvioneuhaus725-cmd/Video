#!/usr/bin/env python3
"""Hintergrund-Prozess für Chatterbox (läuft in .venv-chatterbox, lädt das Modell nur einmal).

Liest pro Zeile JSON {"text", "out", "seed", "ref", "ex", "cfg"} von stdin,
schreibt die WAV-Datei und antwortet mit einer Zeile "ok" bzw. "err <Meldung>".
"""
import json
import sys
import warnings

warnings.filterwarnings("ignore")
import torch  # noqa: E402
import torchaudio as ta  # noqa: E402
from chatterbox.mtl_tts import ChatterboxMultilingualTTS  # noqa: E402

model = ChatterboxMultilingualTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")
print("ready", flush=True)
for line in sys.stdin:
    try:
        job = json.loads(line)
        torch.manual_seed(int(job.get("seed", 0)))
        wav = model.generate(job["text"], language_id="de", audio_prompt_path=job["ref"],
                             exaggeration=float(job["ex"]), cfg_weight=float(job["cfg"]))
        ta.save(job["out"], wav, model.sr)
        print("ok", flush=True)
    except Exception as exc:  # noqa: BLE001
        print("err " + str(exc).replace("\n", " "), flush=True)
