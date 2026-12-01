#!/usr/bin/env python3
"""Rendert ein Kurzvideo (1080x1920) aus einem Skript in content/scripts.json.

Ablauf: jede Zeile -> Sprachausgabe (Piper, Stimme "Thorsten", CC0)
        -> animierte Untertitel mit Wort-Hervorhebung -> MP4 (H.264/AAC).

Nutzung:
    python3 pipeline/make_video.py <script-id> [ausgabe.mp4]
    python3 pipeline/make_video.py --next            # nächstes unbenutztes Skript
"""
import json
import math
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "content" / "scripts.json"
STATE = ROOT / "content" / "state.json"
OUT_DIR = ROOT / "output"
VOICE = Path(os.environ.get("PIPER_VOICE", "/tmp/claude-0/voices/de-thorsten-low.onnx"))

W, H, FPS = 1080, 1920, 30
GAP = 0.30          # Pause zwischen Sätzen (Sekunden)
TAIL = 0.8          # Nachlauf am Ende
HANDLE = "@warum.eigentlichnicht"

FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
if not Path(FONT_BOLD).exists():
    FONT_BOLD = FONT_SEMI = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

ACCENT = (255, 205, 60)
WHITE = (245, 245, 250)
DIM = (170, 170, 200)


def load_scripts():
    return json.loads(SCRIPTS.read_text(encoding="utf-8"))


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"used": []}


def tts(text, path):
    subprocess.run(
        [sys.executable, "-m", "piper", "-m", str(VOICE), "-f", str(path), "--length-scale", "1.05"],
        input=text.encode("utf-8"), check=True, capture_output=True,
    )
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], []
    for word in words:
        trial = " ".join(cur + [word])
        if cur and draw.textlength(trial, font=font) > max_w:
            lines.append(cur)
            cur = [word]
        else:
            cur.append(word)
    if cur:
        lines.append(cur)
    return lines


def make_background():
    """Dunkler Nacht-Verlauf (passend zur Marke 'nachtfreqenz')."""
    top, bottom = (12, 10, 35), (45, 15, 70)
    grad = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / (H - 1)
        grad.putpixel((0, y), tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return grad.resize((W, H))


def make_glow(color, radius):
    size = radius * 2
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    d.ellipse((radius // 2, radius // 2, size - radius // 2, size - radius // 2), fill=color + (110,))
    return glow.filter(ImageFilter.GaussianBlur(radius // 3))


def build_timeline(lines, workdir):
    segments, t = [], 0.4
    wavs = []
    for i, line in enumerate(lines):
        p = Path(workdir) / f"l{i}.wav"
        dur = tts(line, p)
        wavs.append((p, t))
        segments.append({"text": line, "start": t, "end": t + dur})
        t += dur + GAP
    return segments, wavs, t - GAP + TAIL


def mix_audio(wavs, total, out_path):
    inputs, filters = [], []
    for i, (p, start) in enumerate(wavs):
        inputs += ["-i", str(p)]
        ms = int(start * 1000)
        filters.append(f"[{i}]aresample=44100,adelay={ms}|{ms}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(wavs)))
    filters.append(f"{mix}amix=inputs={len(wavs)}:normalize=0,apad,atrim=0:{total:.3f},loudnorm=I=-14:TP=-1.5[out]")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters),
         "-map", "[out]", "-ac", "2", "-ar", "44100", str(out_path)],
        check=True,
    )


def render(script, out_path):
    with tempfile.TemporaryDirectory() as wd:
        segments, wavs, total = build_timeline(script["lines"], wd)
        audio = Path(wd) / "audio.wav"
        mix_audio(wavs, total, audio)

        bg = make_background()
        glow_a = make_glow((120, 60, 255), 520)
        glow_b = make_glow((255, 80, 160), 420)
        f_title = ImageFont.truetype(FONT_BOLD, 86)
        f_cap = ImageFont.truetype(FONT_BOLD, 76)
        f_small = ImageFont.truetype(FONT_SEMI, 40)
        measure = ImageDraw.Draw(bg)

        # Titel (oben) vorab umbrechen
        title_lines = wrap(measure, script["title"], f_small, W - 160)
        # Untertitel vorab umbrechen
        for seg in segments:
            seg["wrapped"] = wrap(measure, seg["text"], f_cap if seg is not segments[0] else f_title, W - 140)
            n_words = len(seg["text"].split())
            seg["n_words"] = n_words

        n_frames = int(total * FPS)
        proc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(audio),
             "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_path)],
            stdin=subprocess.PIPE,
        )

        for f in range(n_frames):
            t = f / FPS
            frame = bg.copy()
            # langsam wandernde Lichtflecken
            ax = int(W * 0.5 + 300 * math.sin(t * 0.35)) - 520
            ay = int(H * 0.35 + 220 * math.cos(t * 0.27)) - 520
            bx = int(W * 0.5 + 280 * math.cos(t * 0.31 + 1)) - 420
            by = int(H * 0.68 + 200 * math.sin(t * 0.23 + 2)) - 420
            frame.paste(glow_a, (ax, ay), glow_a)
            frame.paste(glow_b, (bx, by), glow_b)
            d = ImageDraw.Draw(frame)

            # Kopfzeile: Frage klein oben (ab Satz 2)
            if t >= segments[0]["end"]:
                y = 170
                for wl in title_lines:
                    s = " ".join(wl)
                    d.text(((W - d.textlength(s, font=f_small)) / 2, y), s, font=f_small, fill=DIM)
                    y += 52

            # aktueller Satz
            cur = None
            for seg in segments:
                if seg["start"] - 0.05 <= t <= seg["end"] + GAP or (seg is segments[-1] and t >= seg["start"]):
                    cur = seg
            if cur is not None:
                is_hook = cur is segments[0]
                font = f_title if is_hook else f_cap
                line_h = 104 if is_hook else 94
                block_h = len(cur["wrapped"]) * line_h
                appear = min(1.0, (t - cur["start"] + 0.05) / 0.18)
                y0 = (H - block_h) / 2 + (1 - appear) * 40
                prog = (t - cur["start"]) / max(0.01, cur["end"] - cur["start"])
                spoken = int(prog * cur["n_words"] + 0.5)
                idx = 0
                for wl in cur["wrapped"]:
                    line_w = d.textlength(" ".join(wl), font=font)
                    x = (W - line_w) / 2
                    for word in wl:
                        color = ACCENT if (is_hook or idx < spoken) else WHITE
                        # Schatten für Lesbarkeit
                        d.text((x + 4, y0 + 5), word, font=font, fill=(0, 0, 0))
                        d.text((x, y0), word, font=font, fill=color)
                        x += d.textlength(word + " ", font=font)
                        idx += 1
                    y0 += line_h

            # Fortschrittsbalken + Absender
            d.rectangle((0, H - 14, int(W * t / total), H), fill=ACCENT)
            d.text(((W - d.textlength(HANDLE, font=f_small)) / 2, H - 250), HANDLE, font=f_small, fill=DIM)

            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg fehlgeschlagen")
    return total


def main():
    args = sys.argv[1:]
    scripts = load_scripts()
    if not args:
        print(__doc__)
        sys.exit(1)
    if args[0] == "--next":
        used = set(load_state()["used"])
        remaining = [s for s in scripts if s["id"] not in used]
        if not remaining:
            print("KEINE_SKRIPTE_MEHR", file=sys.stderr)
            sys.exit(2)
        script = remaining[0]
    else:
        script = next(s for s in scripts if s["id"] == args[0])
    OUT_DIR.mkdir(exist_ok=True)
    out = Path(args[1]) if len(args) > 1 else OUT_DIR / f"{script['id']}.mp4"
    dur = render(script, out)
    print(json.dumps({"id": script["id"], "file": str(out), "duration": round(dur, 1)}))


if __name__ == "__main__":
    main()
