#!/usr/bin/env python3
"""Rendert ein Kurzvideo (1080x1920, 30 fps) aus einem Skript in content/scripts.json.

Version 3 – Stil viraler Shorts:
- Hook: Frage knallt Wort für Wort ins Bild (Zoom-Punch, leichter Wackler, Bass-Schlag)
- Untertitel in 1–3-Wort-Häppchen, riesig, mit Kontur; aktives Wort farbig + größer
- Wort-genaues Timing über Spracherkennung (faster-whisper) der erzeugten Stimme
- große Illustration pro Satz mit Federeffekt + leichtem Wackeln
- Abschluss ohne gesprochenen Aufruf: kurzer „Folgen“-Hinweis, dann sauberer Loop
- Stimme: Piper „Thorsten“ high (CC0) · Illustrationen: Noto Color Emoji (OFL)
- Ton: selbst erzeugte Musik + Effekte (keine Urheberrechtsrisiken)

Nutzung:
    python3 pipeline/make_video.py <script-id> [ausgabe.mp4]
    python3 pipeline/make_video.py --next [--used id1,id2]   # nächstes unbenutztes Skript
"""
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "content" / "scripts.json"
STATE = ROOT / "content" / "state.json"
OUT_DIR = ROOT / "output"
VOICE_DIR = Path(os.environ.get("VOICE_DIR", "/tmp/claude-0/voices"))
VOICE = VOICE_DIR / "de_DE-thorsten-high.onnx"
WHISPER_DIR = os.environ.get("WHISPER_DIR", "/tmp/claude-0/whisper")
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

W, H, FPS, SR = 1080, 1920, 30, 44100
GAP = 0.22          # Pause zwischen Sätzen
LEAD = 0.15         # Stille vor dem ersten Wort
CTA_LEN = 1.6       # Länge des „Folgen“-Abschlusses
SPEED = 0.92        # <1 = schneller sprechen
HANDLE = "@warum.eigentlichnicht"
CTA_RE = re.compile(r"^folge für mehr", re.I)

FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
if not Path(FONT_BOLD).exists():
    FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
if not Path(FONT_BOLD).exists():
    FONT_BOLD = FONT_SEMI = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

WHITE = (255, 255, 255)
DIM = (175, 170, 205)
BLACK = (0, 0, 0)

# Farbthemen: (oben, unten, Glow A, Glow B, Akzent)
THEMES = [
    ((10, 12, 40), (40, 18, 80), (110, 70, 255), (255, 80, 170), (255, 214, 10)),
    ((6, 22, 38), (10, 60, 80), (40, 200, 220), (90, 120, 255), (255, 214, 10)),
    ((30, 8, 30), (80, 20, 50), (255, 90, 120), (255, 170, 60), (90, 235, 255)),
    ((8, 24, 18), (18, 60, 50), (60, 220, 150), (60, 140, 255), (255, 214, 10)),
    ((35, 14, 6), (85, 30, 10), (255, 120, 40), (255, 60, 90), (120, 240, 255)),
]

_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


# ---------------------------------------------------------------- Hilfen
def load_scripts():
    return json.loads(SCRIPTS.read_text(encoding="utf-8"))


def load_state():
    if STATE.exists():  # optional; Hauptliste ist der Drive-Ordner
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"used": []}


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease_out_back(x, s=1.9):
    x = clamp01(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def ease_out(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def spring(x):
    """Gedämpfte Feder 0→1 mit Überschwingen."""
    if x <= 0:
        return 0.0
    return 1 - math.exp(-7 * x) * math.cos(14 * x)


# ---------------------------------------------------------------- Stimme + Timing
def _tts_synth(text, wav_path):
    subprocess.run(
        [sys.executable, "-m", "piper", "-m", str(VOICE), "-f", str(wav_path),
         "--length-scale", str(SPEED), "--sentence-silence", "0.0"],
        input=text.encode("utf-8"), check=True, capture_output=True,
    )


# Stimme: "qwen" (feste, menschliche Kanalstimme, Standard), "chatterbox" oder "piper" (alt, schnell).
TTS_ENGINE = os.environ.get("TTS_ENGINE", "qwen")
QWEN_VENV = Path(os.environ.get("QWEN_VENV", "/home/user/qwenv"))
QWEN_VOICE = os.environ.get("QWEN_VOICE", str(ROOT / "pipeline" / "voice" / "stimme"))
# Mikrofon-Klang: wärmer, präsenter, leichter Raum (Gesamtlautheit macht build_audio)
# Sprechtempo (13.12.: Top-Videos der Nische ~2,8 Wörter/s, wir lagen bei ~2,5)
QWEN_TEMPO = float(os.environ.get("QWEN_TEMPO", "1.08"))
QWEN_MIC = ("highpass=f=75,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.4:g=2.5,"
            "equalizer=f=9000:t=h:w=1:g=1.5,acompressor=threshold=-22dB:ratio=3:attack=6:release=90:makeup=2,"
            "aecho=0.85:0.6:14|27:0.05|0.03")
_qw = None
CB_TEMPO = float(os.environ.get("CB_TEMPO", "1.0"))
CB_VENV = Path(os.environ.get("CB_VENV", "/home/user/cbenv"))
_cb = None


_cbcheck = None


_E = ["null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf", "zwölf",
      "dreizehn", "vierzehn", "fünfzehn", "sechzehn", "siebzehn", "achtzehn", "neunzehn"]
_Z = ["", "", "zwanzig", "dreißig", "vierzig", "fünfzig", "sechzig", "siebzig", "achtzig", "neunzig"]


def _de_num(n):
    """Zahl als deutsches Wort (bis 999.999), damit Ziffern der Spracherkennung zum Skript passen."""
    if n < 20:
        return _E[n]
    if n < 100:
        e, z = n % 10, n // 10
        return (("ein" if e == 1 else _E[e]) + "und" if e else "") + _Z[z]
    if n < 1000:
        h, r = divmod(n, 100)
        return ("ein" if h == 1 else _E[h]) + "hundert" + (_de_num(r) if r else "")
    if n < 1000000:
        t, r = divmod(n, 1000)
        return ("ein" if t == 1 else _de_num(t)) + "tausend" + (_de_num(r) if r else "")
    return str(n)


def _norm_words(t):
    t = re.sub(r"(?<=\d)[.](?=\d{3})", "", t.lower())
    t = re.sub(r"\d+", lambda m: " " + _de_num(int(m.group())) + " ", t)
    return re.sub(r"[^a-zäöüß ]", " ", t).split()


def _tts_chatterbox(text, wav_path, gen=None):
    """KI-Stimmen erfinden manchmal Gebrabbel: jede Aufnahme nachhören, schlechte neu würfeln,
    Rest nach dem letzten echten Wort abschneiden."""
    gen = gen or _cb_generate
    global _cbcheck
    import difflib
    from faster_whisper import WhisperModel
    if _cbcheck is None:
        _cbcheck = WhisperModel("small", device="cpu", compute_type="int8", download_root=WHISPER_DIR)
    want = _norm_words(text)
    best = None
    for seed in (1, 7, 23, 42, 99, 123):
        tmp = Path(str(wav_path) + f".s{seed}.wav")
        gen(text, tmp, seed)
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(tmp), "-f", "f32le", "-ac", "1",
                              "-ar", "16000", "-"], check=True, capture_output=True).stdout
        a16 = np.frombuffer(raw, dtype=np.float32)
        segs, _ = _cbcheck.transcribe(a16, language="de", word_timestamps=True, beam_size=1)
        words = [w for sg in segs for w in (sg.words or [])]
        got, owner = [], []
        for w in words:
            for tok in _norm_words(w.word):
                got.append(tok); owner.append(w)
        sm = difflib.SequenceMatcher(None, want, got)
        score = sm.ratio()
        # Ende = letztes erkanntes Wort, das zum Skript passt (danach kommt nur Gebrabbel)
        end = len(a16) / 16000
        blocks = [b for b in sm.get_matching_blocks() if b.size]
        if blocks:
            end = min(end, owner[blocks[-1].b + blocks[-1].size - 1].end + 0.45)
            complete = blocks[-1].a + blocks[-1].size >= len(want)   # letztes Skriptwort gesprochen?
            # Gebrabbel hinten zählt nicht, wenn es abgeschnitten wird
            score = difflib.SequenceMatcher(None, want, got[:blocks[-1].b + blocks[-1].size]).ratio()
        else:
            complete = False
        if not complete:
            score -= 0.15
        if best is None or score > best[0]:
            best = (score, tmp, end)
        else:
            tmp.unlink(missing_ok=True)
        if score >= 0.9:
            break
    score, tmp, end = best
    print(f"  Stimme {score:.0%}: {text[:50]}", file=sys.stderr)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp), "-t", f"{end:.2f}", str(wav_path)], check=True)
    for f in Path(wav_path).parent.glob(Path(wav_path).name + ".s*.wav"):
        f.unlink()


def _cb_generate(text, wav_path, seed):
    global _cb
    if _cb is None:
        subprocess.run(["bash", str(ROOT / "pipeline" / "setup_chatterbox.sh")], check=True)   # idempotent
        _cb = subprocess.Popen([str(CB_VENV / "bin" / "python"), str(ROOT / "pipeline" / "tts_chatterbox.py")],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               text=True, env={**os.environ, "HF_HUB_DISABLE_XET": "1"})
        for line in _cb.stdout:          # Bibliothek schreibt vorher eigene Meldungen
            if line.strip() == "ready":
                break
        else:
            raise RuntimeError("Chatterbox-Stimme startet nicht")
    _cb.stdin.write(json.dumps({"text": text, "out": str(wav_path), "seed": seed}) + "\n")
    _cb.stdin.flush()
    if _cb.stdout.readline().strip() != "ok":
        raise RuntimeError("Chatterbox-Stimme fehlgeschlagen")


def _qwen_generate(text, wav_path, seed):
    global _qw
    if _qw is None:
        subprocess.run(["bash", str(ROOT / "pipeline" / "setup_qwen.sh")], check=True)   # idempotent
        _qw = subprocess.Popen([str(QWEN_VENV / "bin" / "python"), str(ROOT / "pipeline" / "tts_qwen.py")],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                               env={**os.environ, "HF_HUB_DISABLE_XET": "1", "QWEN_VOICE": QWEN_VOICE})
        for line in _qw.stdout:
            if line.strip() == "ready":
                break
        else:
            raise RuntimeError("Qwen-Stimme startet nicht")
    _qw.stdin.write(json.dumps({"text": text, "out": str(wav_path), "seed": seed}) + "\n")
    _qw.stdin.flush()
    if _qw.stdout.readline().strip() != "ok":
        raise RuntimeError("Qwen-Stimme fehlgeschlagen")


def _tts_qwen(text, wav_path):
    _tts_chatterbox(text, wav_path, gen=_qwen_generate)


def tts_sig(text):
    if TTS_ENGINE == "piper":
        return f"{VOICE}|{SPEED}|{text}"
    if TTS_ENGINE == "qwen":
        vh = hashlib.sha1(Path(QWEN_VOICE + ".wav").read_bytes()).hexdigest()[:10]
        return f"qwen|{vh}|{text}"
    return f"chatterbox|{text}"


def tts(text, wav_path):
    # Piper klingt bei jedem Lauf minimal anders lang: vorhandene Aufnahme wiederverwenden,
    # damit beim Fortsetzen eines Renders die Zeitleiste gleich bleibt.
    wav_path = Path(wav_path)
    key = wav_path.with_suffix(".txt")
    sig = tts_sig(text)
    if not (wav_path.exists() and key.exists() and key.read_text("utf-8") == sig):
        {"piper": _tts_synth, "qwen": _tts_qwen}.get(TTS_ENGINE, _tts_chatterbox)(text, wav_path)
        key.write_text(sig, "utf-8")
    af = {"piper": [], "qwen": ["-af", QWEN_MIC + (f",atempo={QWEN_TEMPO}" if QWEN_TEMPO != 1 else "")]}.get(TTS_ENGINE, ["-af", f"atempo={CB_TEMPO}"])
    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(wav_path)]
        + af
        + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        check=True, capture_output=True,
    ).stdout
    audio = np.frombuffer(raw, dtype=np.float32).copy()
    idx = np.where(np.abs(audio) > 0.01)[0]
    if len(idx):
        audio = audio[max(0, idx[0] - 400): idx[-1] + 1500]
    return audio


_whisper = None


def word_times(audio, words):
    """Start/Ende je Skript-Wort (Sekunden relativ zum Satzbeginn).

    Spracherkennung liefert Zeiten für die erkannten Wörter; diese werden über den
    Zeichen-Fortschritt auf die Skript-Wörter abgebildet (robust gegen abweichende
    Schreibweisen). Ohne Spracherkennung: Verteilung nach Wortlänge.
    """
    global _whisper
    dur = len(audio) / SR
    weights = [len(w) + 1 for w in words]
    cum = np.cumsum([0] + weights) / sum(weights)
    try:
        from faster_whisper import WhisperModel
        if _whisper is None:
            _whisper = WhisperModel("base", device="cpu", compute_type="int8", download_root=WHISPER_DIR)
        a16 = audio[:: max(1, SR // 16000)] if SR % 16000 == 0 else np.interp(
            np.arange(0, len(audio), SR / 16000), np.arange(len(audio)), audio).astype(np.float32)
        segs, _ = _whisper.transcribe(a16, language="de", word_timestamps=True, beam_size=1)
        ww = [w for s in segs for w in s.words]
        if len(ww) < 2:
            raise ValueError("zu wenig Wörter erkannt")
        wl = [len(w.word.strip()) + 1 for w in ww]
        wcum = np.cumsum([0] + wl) / sum(wl)
        # Zeitpunkte an den Wortgrenzen der Erkennung
        bounds_t = [ww[0].start] + [ (ww[i].end + ww[i + 1].start) / 2 for i in range(len(ww) - 1)] + [ww[-1].end]
        tpoints = np.interp(cum, wcum, bounds_t)
    except Exception as exc:  # Fallback
        print(f"[timing] Fallback: {exc}", file=sys.stderr)
        tpoints = cum * dur
    return [(float(tpoints[i]), float(tpoints[i + 1])) for i in range(len(words))]


# ---------------------------------------------------------------- Ton
def synth_music(total, seed):
    rng = np.random.default_rng(seed)
    progressions = [
        [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)],
        [(50, 53, 57), (46, 50, 53), (53, 57, 60), (48, 52, 55)],
        [(52, 55, 59), (48, 52, 55), (55, 59, 62), (50, 54, 57)],
    ]
    prog = progressions[seed % len(progressions)]
    n = int(total * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, dtype=np.float32)
    chord_len = 2.4
    for ci in range(int(total / chord_len) + 2):
        notes = prog[ci % len(prog)]
        s0 = int(ci * chord_len * SR)
        if s0 >= n:
            break
        s1 = min(n, int((ci + 1) * chord_len * SR + 1.0 * SR))
        tt = t[s0:s1] - ci * chord_len
        env = np.minimum(1, tt / 0.5) * np.clip(1 - (tt - chord_len) / 1.0, 0, 1)
        for m in notes + (notes[0] - 12,):
            f = 440 * 2 ** ((m - 69) / 12)
            det = 1 + rng.uniform(-0.002, 0.002)
            tone = (np.sin(2 * np.pi * f * det * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)
                    + 0.12 * np.sin(2 * np.pi * 3 * f * det * tt))
            out[s0:s1] += (tone * env * 0.05).astype(np.float32)
    # leiser Puls (Kick) für Tempo, 100 BPM
    beat = 60 / 100
    for k in range(int(total / beat) + 1):
        s = int(k * beat * SR)
        d = int(0.18 * SR)
        if s + d >= n:
            break
        tt = np.arange(d) / SR
        out[s:s + d] += (np.sin(2 * np.pi * (55 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 18) * 0.10).astype(np.float32)
    out = np.convolve(out, np.ones(16) / 16, mode="same").astype(np.float32)
    fade = np.clip(np.minimum(t / 0.6, (total - t) / 0.8), 0, 1).astype(np.float32)
    return out * fade


def whoosh(rng, d=0.32, gain=0.08):
    n = int(d * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    smooth = np.convolve(noise, np.ones(5) / 5, mode="same")
    return (smooth * np.sin(np.pi * t / d) ** 2 * gain).astype(np.float32)


def pop(gain=0.16):
    d = 0.10
    t = np.arange(int(d * SR)) / SR
    f = 1000 * np.exp(-t * 20) + 320
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 38) * gain).astype(np.float32)


def boom():
    d = 0.7
    t = np.arange(int(d * SR)) / SR
    f = 38 + 110 * np.exp(-t * 9)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5)
    click = np.random.default_rng(1).standard_normal(len(t)) * np.exp(-t * 60) * 0.3
    return ((body + click) * 0.55).astype(np.float32)


def ding():
    d = 0.6
    t = np.arange(int(d * SR)) / SR
    tone = np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 1976 * t)
    return (tone * np.exp(-t * 7) * 0.10).astype(np.float32)


def build_audio(segments, total, seed, cta_start, out_wav):
    rng = np.random.default_rng(seed)
    n = int(total * SR) + SR
    voice = np.zeros(n, dtype=np.float32)
    sfx = np.zeros(n, dtype=np.float32)

    def add(buf, sig, at):
        s = max(0, int(at * SR))
        e = min(n, s + len(sig))
        buf[s:e] += sig[: e - s]

    for i, seg in enumerate(segments):
        add(voice, seg["audio"], seg["start"])
        if i == 0:
            add(sfx, boom(), seg["start"])
        else:
            add(sfx, whoosh(rng), seg["start"] - 0.22)
            add(sfx, pop(), seg["start"])
    add(sfx, ding(), cta_start)
    music = np.zeros(n, dtype=np.float32)
    m = synth_music(total, seed)
    music[: len(m)] = m
    env = np.convolve(np.abs(voice), np.ones(3000) / 3000, mode="same")
    duck = 1 - 0.6 * np.clip(env / 0.04, 0, 1)
    mix = (voice + music * duck + sfx)[: int(total * SR)]
    mix /= max(1e-6, np.max(np.abs(mix))) / 0.9
    tmp = out_wav.with_suffix(".raw")
    tmp.write_bytes(mix.astype(np.float32).tobytes())
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", str(tmp),
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", str(out_wav)],
        check=True,
    )


# ---------------------------------------------------------------- Bild-Bausteine
def emoji_image(char, size):
    im = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((40, 40), char, font=font(FONT_EMOJI, 109), embedded_color=True)
    im = im.crop(im.getbbox())
    scale = size / max(im.size)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    pad = 70
    canvas = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    alpha = im.split()[3].point(lambda a: int(a * 0.6))
    shadow.paste((0, 0, 0, 255), (pad + 12, pad + 26), alpha)
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(20)))
    canvas.alpha_composite(im, (pad, pad))
    return canvas


def make_background(theme):
    top, bottom = theme[0], theme[1]
    col = np.linspace(0, 1, H)[:, None]
    arr = (np.array(top)[None, :] * (1 - col) + np.array(bottom)[None, :] * col).astype(np.uint8)
    img = Image.fromarray(np.repeat(arr[:, None, :], W, axis=1), "RGB")
    # Vignette
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
    v = np.clip(1 - 0.45 * d ** 2, 0.45, 1)[..., None]
    return Image.fromarray((np.asarray(img) * v).astype(np.uint8), "RGB")


def make_glow(color, radius, alpha=120):
    size = radius * 2
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((radius // 2, radius // 2, size - radius // 2, size - radius // 2),
                                  fill=color + (alpha,))
    return glow.filter(ImageFilter.GaussianBlur(radius // 3))


def text_sprite(word, size, color, stroke):
    f = font(FONT_BOLD, size)
    l, t, r, b = f.getbbox(word, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 20, b - t + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # weicher Schlagschatten
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((10 - l + 6, 15 - t + 10), word, font=f, fill=(0, 0, 0, 170),
                            stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d.text((10 - l, 15 - t), word, font=f, fill=color, stroke_width=stroke, stroke_fill=BLACK)
    return im


def chunk_words(words, times):
    """Gruppiert Wörter in Häppchen von max. 3 Wörtern / ~16 Zeichen."""
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        text_len = sum(len(words[j]) + 1 for j in cur)
        nxt = words[i + 1] if i + 1 < len(words) else ""
        if (len(cur) >= 3 or re.search(r"[.,!?:;]$", w) or text_len + len(nxt) > 17 or not nxt):
            chunks.append(cur)
            cur = []
    return [{"idx": c, "start": times[c[0]][0], "end": times[c[-1]][1]} for c in chunks]


def wrap_words(words, f, max_w):
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        if cur and f.getlength(trial) > max_w:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- Render
def render(script, out_path):
    seed = int(hashlib.md5(script["id"].encode()).hexdigest(), 16) % 10_000
    theme = THEMES[seed % len(THEMES)]
    accent = theme[4]
    lines = list(script["lines"])
    emojis = list(script.get("emojis") or ["🤔"] * len(lines))
    cta_text = "Folge für mehr 👉"
    if lines and CTA_RE.match(lines[-1]):
        lines, emojis = lines[:-1], emojis[:-1]

    with tempfile.TemporaryDirectory() as wd:
        wd = Path(wd)
        segments, t = [], LEAD
        for i, line in enumerate(lines):
            audio = tts(line, wd / f"l{i}.wav")
            words = line.split()
            wt = word_times(audio, words)
            dur = len(audio) / SR
            seg = {"text": line, "words": words, "audio": audio, "start": t, "end": t + dur,
                   "emoji": emojis[i] if i < len(emojis) else "🤔",
                   "times": [(t + a, t + b) for a, b in wt]}
            seg["chunks"] = chunk_words(words, seg["times"])
            segments.append(seg)
            t += dur + GAP
        cta_start = t - GAP + 0.25
        total = cta_start + CTA_LEN
        audio_path = wd / "mix.wav"
        build_audio(segments, total, seed, cta_start, audio_path)

        # Vorbereitungen
        bg = make_background(theme)
        glow_a, glow_b = make_glow(theme[2], 540), make_glow(theme[3], 460)
        rnd = random.Random(seed)
        stars = [(rnd.randrange(W), rnd.randrange(H), rnd.uniform(1.5, 3.5), rnd.uniform(0, 6.28),
                  rnd.uniform(0.6, 1.6)) for _ in range(80)]
        for i, seg in enumerate(segments):
            seg["emoji_img"] = emoji_image(seg["emoji"], 420 if i == 0 else 360)
        hook = segments[0]
        hook_size = 112
        hook_lines = wrap_words(hook["words"], font(FONT_BOLD, hook_size), W - 120)
        f_small = font(FONT_SEMI, 40)
        title = script["title"]
        sprite_cache = {}

        def sprite(word, size, color, stroke):
            key = (word, size, color, stroke)
            if key not in sprite_cache:
                sprite_cache[key] = text_sprite(word, size, color, stroke)
            return sprite_cache[key]

        def paste_center(frame, img, cx, cy, scale=1.0, rot=0.0):
            if scale <= 0.02:
                return
            if scale != 1.0:
                img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
            if rot:
                img = img.rotate(rot, resample=Image.BILINEAR, expand=True)
            frame.paste(img, (int(cx - img.width / 2), int(cy - img.height / 2)), img)

        n_frames = int(total * FPS)
        proc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(audio_path),
             "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high",
             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_path)],
            stdin=subprocess.PIPE,
        )

        for fi in range(n_frames):
            t = fi / FPS
            frame = bg.copy()
            ax = int(W * 0.5 + 320 * math.sin(t * 0.5)) - 540
            ay = int(H * 0.30 + 240 * math.cos(t * 0.37)) - 540
            bx = int(W * 0.5 + 300 * math.cos(t * 0.41 + 1)) - 460
            by = int(H * 0.72 + 200 * math.sin(t * 0.31 + 2)) - 460
            frame.paste(glow_a, (ax, ay), glow_a)
            frame.paste(glow_b, (bx, by), glow_b)
            d = ImageDraw.Draw(frame)
            for sx, sy, r, ph, sp in stars:
                b = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * sp * 1.5 + ph))
                c = tuple(int(v * b + bgc * (1 - b)) for v, bgc in zip((235, 235, 255), theme[0]))
                yy = (sy - t * 18 * sp) % H
                d.ellipse((sx - r, yy - r, sx + r, yy + r), fill=c)

            # Wackler beim Hook-Schlag
            shake = 0.0
            if t < hook["start"] + 0.35:
                shake = 14 * (1 - clamp01((t - hook["start"]) / 0.35))
            ox = shake * math.sin(t * 90)
            oy = shake * math.cos(t * 77)

            if t < cta_start:
                cur = segments[0]
                for seg in segments:
                    if t >= seg["start"] - 0.06:
                        cur = seg
                local = t - cur["start"]
                is_hook = cur is hook

                # Illustration
                sc = spring(local / 0.55) if local > -0.06 else 0
                wob = 4 * math.sin(t * 2.4)
                ey = (520 if is_hook else 640) + 16 * math.sin(t * 2.0)
                paste_center(frame, cur["emoji_img"], W / 2 + ox, ey + oy, sc, wob)

                if is_hook:
                    # Frage Wort für Wort mit Zoom-Punch
                    f = font(FONT_BOLD, hook_size)
                    y = 1000 - (len(hook_lines) * 128) / 2 + 60
                    k = 0
                    for wl in hook_lines:
                        widths = [f.getlength(w) for w in wl]
                        sp_w = f.getlength(" ")
                        x = (W - (sum(widths) + sp_w * (len(wl) - 1))) / 2
                        for w, wdt in zip(wl, widths):
                            ws, we = hook["times"][k]
                            p = (t - ws + 0.04) / 0.22
                            if p > 0:
                                s = 1 + 0.6 * (1 - ease_out(p))
                                active = ws <= t < we + 0.05
                                col = accent if active or w.lower().startswith("eigentlich") else WHITE
                                spr = sprite(w, hook_size, col, 9)
                                paste_center(frame, spr, x + wdt / 2 + ox, y + 64 + oy, s)
                            x += wdt + sp_w
                            k += 1
                        y += 128
                else:
                    # Häppchen-Untertitel
                    ch = None
                    for c in cur["chunks"]:
                        if t >= c["start"] - 0.04:
                            ch = c
                    if ch is not None:
                        size = 118
                        f = font(FONT_BOLD, size)
                        words = [cur["words"][j] for j in ch["idx"]]
                        lines_w = wrap_words(words, f, W - 160)
                        cp = (t - ch["start"] + 0.04) / 0.14
                        cs = 0.82 + 0.18 * ease_out_back(cp)
                        y = 1120 - (len(lines_w) - 1) * 70
                        k = 0
                        for wl in lines_w:
                            widths = [f.getlength(w) for w in wl]
                            sp_w = f.getlength(" ") * 1.6
                            x = (W - (sum(widths) + sp_w * (len(wl) - 1)) * cs) / 2
                            for w, wdt in zip(wl, widths):
                                j = ch["idx"][k]
                                ws, we = cur["times"][j]
                                active = ws - 0.02 <= t < we - 0.03
                                col = accent if active else WHITE
                                s = cs * (1.06 if active else 1.0)
                                paste_center(frame, sprite(w, size, col, 10), x + wdt * cs / 2, y, s)
                                x += (wdt + sp_w) * cs
                                k += 1
                            y += 140
            else:
                # Abschluss: Folgen-Hinweis
                p = (t - cta_start) / 0.35
                s = ease_out_back(p)
                emo = segments[-1]["emoji_img"]
                paste_center(frame, emo, W / 2, 640 + 16 * math.sin(t * 2.0), 1.0)
                spr = sprite(cta_text.replace(" 👉", ""), 104, accent, 10)
                paste_center(frame, spr, W / 2, 1080, s)
                hand = emoji_image("👉", 230) if "hand" not in sprite_cache else sprite_cache["hand"]
                sprite_cache["hand"] = hand
                paste_center(frame, hand, W / 2 + 22 * math.sin(t * 12), 1290, s)

            # Kopfzeile (nach dem Hook), Absender, Fortschritt
            if t >= hook["end"]:
                tw = d.textlength(title, font=f_small)
                d.text(((W - tw) / 2, 150), title, font=f_small, fill=DIM)
            d.text(((W - d.textlength(HANDLE, font=f_small)) / 2, H - 300), HANDLE, font=f_small, fill=DIM)
            d.rectangle((0, H - 14, int(W * t / total), H), fill=accent)
            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg fehlgeschlagen")
    return total


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    scripts = load_scripts()
    if args[0] == "--next":
        used = set(load_state()["used"])
        if "--used" in args:
            used |= set(args[args.index("--used") + 1].split(","))
            del args[args.index("--used"):args.index("--used") + 2]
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
    print(json.dumps({"id": script["id"], "title": script["title"], "file": str(out),
                      "duration": round(dur, 1)}))


if __name__ == "__main__":
    main()
