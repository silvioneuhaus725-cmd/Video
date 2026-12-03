#!/usr/bin/env python3
"""Qualitätsprüfung: Dauer, Größe, Lautheit, schwarze Frames, Sprach-Transkript."""
import json, re, subprocess, sys, difflib
from pathlib import Path
import numpy as np

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stderr

def main(path, sid=None):
    p = Path(path)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                               capture_output=True, text=True).stdout)
    size = p.stat().st_size / 1e6
    ln = run(["ffmpeg", "-i", str(p), "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    lufs = json.loads(ln[ln.rfind("{"):])["input_i"]
    bl = run(["ffmpeg", "-i", str(p), "-vf", "blackdetect=d=0.1:pix_th=0.05", "-an", "-f", "null", "-"])
    blacks = re.findall(r"black_start:\S+ black_end:\S+", bl)
    print(f"Dauer {dur:.1f}s | {size:.1f} MB | {lufs} LUFS | schwarze Stellen: {blacks or 'keine'}")
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(p), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True).stdout
    audio = np.frombuffer(raw, np.float32)
    from faster_whisper import WhisperModel
    m = WhisperModel("base", device="cpu", compute_type="int8", download_root="/tmp/claude-0/whisper")
    segs, _ = m.transcribe(audio, language="de", beam_size=3)
    heard = " ".join(s.text.strip() for s in segs)
    print("GEHÖRT:", heard)
    if sid:
        data = json.loads((Path(__file__).resolve().parent.parent / "content" / "stories.json").read_text())
        s = next(x for x in data if x["id"] == sid)
        want = " ".join(b.get("say", "") for b in s["beats"])
        norm = lambda t: re.sub(r"[^a-zäöüß0-9 ]", "", t.lower()).split()
        r = difflib.SequenceMatcher(None, norm(want), norm(heard)).ratio()
        print(f"Übereinstimmung Skript/Gehört: {r:.0%}")

if __name__ == "__main__":
    main(*sys.argv[1:])
