#!/usr/bin/env python3
"""Natürlichere Stimme mit Chatterbox Multilingual (Resemble AI, MIT-Lizenz, kommerziell nutzbar).

Klont die Stimme aus einer kurzen Referenzaufnahme (10–20 s, sauber, eine Person).
Standard-Referenz: echte Aufnahmen von Thorsten Müller (Thorsten-Voice, CC-BY 4.0).

    ./setup_chatterbox.sh
    .venv-chatterbox/bin/python pipeline/chatterbox_tts.py "Dein Text" -o out.wav
    .venv-chatterbox/bin/python pipeline/chatterbox_tts.py "Text" --ref meine_stimme.wav --lebhaft

Läuft auf CPU (ca. 4 s Rechenzeit pro 1 s Audio), mit GPU deutlich schneller.
"""
import argparse
from pathlib import Path

import torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REF = ROOT / "assets/voices/thorsten-echt-ref.wav"

p = argparse.ArgumentParser()
p.add_argument("text")
p.add_argument("-o", "--out", default="chatterbox.wav")
p.add_argument("--ref", default=str(DEFAULT_REF), help="Referenzaufnahme der Stimme")
p.add_argument("--lebhaft", action="store_true", help="mehr Ausdruck/Betonung")
a = p.parse_args()

model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
ex, cfg = (0.8, 0.3) if a.lebhaft else (0.5, 0.5)
wav = model.generate(a.text, language_id="de", audio_prompt_path=a.ref, exaggeration=ex, cfg_weight=cfg)
ta.save(a.out, wav, model.sr)
print(a.out)
