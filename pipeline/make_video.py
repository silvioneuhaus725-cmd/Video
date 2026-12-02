#!/usr/bin/env python3
"""Rendert ein Kurzvideo (1080x1920, 30 fps) aus einem Skript in content/scripts.json.

Pro Satz: Sprachausgabe (Piper „Thorsten“ high, CC0) + große animierte Illustration
(Noto Color Emoji, OFL) + Untertitel mit Wort-Hervorhebung.
Ton: selbst erzeugte Hintergrundmusik + Whoosh/Pop-Effekte (keine Urheberrechtsrisiken).

Nutzung:
    python3 pipeline/make_video.py <script-id> [ausgabe.mp4]
    python3 pipeline/make_video.py --next [--used id1,id2]   # nächstes unbenutztes Skript
"""
import hashlib
import json
import math
import os
import random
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

W, H, FPS, SR = 1080, 1920, 30, 44100
GAP = 0.32
LEAD = 0.25
TAIL = 1.0
HANDLE = "@warum.eigentlichnicht"

FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
if not Path(FONT_BOLD).exists():
    FONT_BOLD = FONT_SEMI = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

WHITE = (250, 250, 255)
UPCOMING = (165, 160, 195)
DARK = (20, 14, 40)

# Farbthemen: (oben, unten, Glow A, Glow B, Akzent)
THEMES = [
    ((10, 12, 40), (40, 18, 80), (110, 70, 255), (255, 80, 170), (255, 205, 60)),
    ((6, 22, 38), (10, 60, 80), (40, 200, 220), (90, 120, 255), (255, 220, 90)),
    ((30, 8, 30), (80, 20, 50), (255, 90, 120), (255, 170, 60), (120, 230, 255)),
    ((8, 24, 18), (18, 60, 50), (60, 220, 150), (60, 140, 255), (255, 210, 80)),
]


# ---------------------------------------------------------------- Hilfen
def load_scripts():
    return json.loads(SCRIPTS.read_text(encoding="utf-8"))


def load_state():
    if STATE.exists():  # optional; Hauptliste ist der Drive-Ordner
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"used": []}


def ease_out_back(x):
    x = max(0.0, min(1.0, x))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def tts(text, wav_path):
    subprocess.run(
        [sys.executable, "-m", "piper", "-m", str(VOICE), "-f", str(wav_path),
         "--length-scale", "0.98", "--sentence-silence", "0.0"],
        input=text.encode("utf-8"), check=True, capture_output=True,
    )
    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(wav_path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        check=True, capture_output=True,
    ).stdout
    audio = np.frombuffer(raw, dtype=np.float32).copy()
    # Stille am Anfang/Ende abschneiden
    idx = np.where(np.abs(audio) > 0.01)[0]
    if len(idx):
        audio = audio[max(0, idx[0] - 600): idx[-1] + 2000]
    return audio


# ---------------------------------------------------------------- Ton
def synth_music(total, seed):
    """Ruhiger Synth-Teppich: Akkordfolge mit weichen Übergängen."""
    rng = np.random.default_rng(seed)
    progressions = [
        [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)],   # Am F C G
        [(50, 53, 57), (46, 50, 53), (53, 57, 60), (48, 52, 55)],   # Dm Bb F C
        [(52, 55, 59), (48, 52, 55), (55, 59, 62), (50, 54, 57)],   # Em C G D
    ]
    prog = progressions[seed % len(progressions)]
    n = int(total * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, dtype=np.float32)
    chord_len = 3.2
    for ci in range(int(total / chord_len) + 2):
        notes = prog[ci % len(prog)]
        s0 = int(ci * chord_len * SR)
        s1 = min(n, int((ci + 1) * chord_len * SR + 1.2 * SR))
        if s0 >= n:
            break
        tt = t[s0:s1] - ci * chord_len
        env = np.minimum(1, tt / 0.8) * np.clip(1 - (tt - chord_len) / 1.2, 0, 1)
        for m in notes + (notes[0] - 12,):
            f = 440 * 2 ** ((m - 69) / 12)
            det = 1 + rng.uniform(-0.002, 0.002)
            tone = (np.sin(2 * np.pi * f * det * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)
                    + 0.12 * np.sin(2 * np.pi * 3 * f * det * tt))
            out[s0:s1] += (tone * env * 0.06).astype(np.float32)
    # leichtes Tremolo + sanfter Tiefpass
    out *= (0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t)).astype(np.float32)
    k = np.ones(24) / 24
    out = np.convolve(out, k, mode="same").astype(np.float32)
    fade = np.minimum(1, np.minimum(t / 1.0, (total - t) / 1.2)).astype(np.float32)
    return out * np.clip(fade, 0, 1)


def whoosh(rng):
    d = 0.45
    n = int(d * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    # gleitender Tiefpass für ein „Rauschen“, das anschwillt und abebbt
    smooth = np.convolve(noise, np.ones(6) / 6, mode="same")
    env = np.sin(np.pi * t / d) ** 2
    return (smooth * env * 0.10).astype(np.float32)


def pop():
    d = 0.12
    t = np.arange(int(d * SR)) / SR
    f = 900 * np.exp(-t * 18) + 300
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35) * 0.18).astype(np.float32)


def build_audio(segments, voices, total, seed, out_wav):
    rng = np.random.default_rng(seed)
    n = int(total * SR) + SR
    voice = np.zeros(n, dtype=np.float32)
    sfx = np.zeros(n, dtype=np.float32)
    for i, (seg, v) in enumerate(zip(segments, voices)):
        s = int(seg["start"] * SR)
        voice[s:s + len(v)] += v
        if i > 0:
            w = whoosh(rng)
            ws = max(0, s - int(0.30 * SR))
            sfx[ws:ws + len(w)] += w[: n - ws]
        p = pop()
        sfx[s:s + len(p)] += p[: n - s]
    music = np.zeros(n, dtype=np.float32)
    m = synth_music(total, seed)
    music[: len(m)] = m
    # Musik unter der Stimme absenken (Ducking)
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.55 * np.clip(env / 0.05, 0, 1)
    mix = voice * 1.0 + music * duck + sfx
    mix = mix[: int(total * SR)]
    mix /= max(1e-6, np.max(np.abs(mix))) / 0.9
    tmp = out_wav.with_suffix(".raw")
    tmp.write_bytes(mix.astype(np.float32).tobytes())
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", str(tmp),
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", str(out_wav)],
        check=True,
    )


# ---------------------------------------------------------------- Bild
def emoji_image(char, size):
    f = ImageFont.truetype(FONT_EMOJI, 109)
    im = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((30, 30), char, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    scale = size / max(im.size)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    # weicher Schatten/Glow hinter der Illustration
    pad = 60
    canvas = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    alpha = im.split()[3].point(lambda a: int(a * 0.55))
    shadow.paste((0, 0, 0, 255), (pad + 10, pad + 22), alpha)
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas.alpha_composite(shadow)
    canvas.alpha_composite(im, (pad, pad))
    return canvas


def make_background(theme):
    top, bottom = theme[0], theme[1]
    col = np.linspace(0, 1, H)[:, None]
    arr = (np.array(top)[None, :] * (1 - col) + np.array(bottom)[None, :] * col).astype(np.uint8)
    return Image.fromarray(np.repeat(arr[:, None, :], W, axis=1), "RGB")


def make_glow(color, radius, alpha=120):
    size = radius * 2
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((radius // 2, radius // 2, size - radius // 2, size - radius // 2),
                                  fill=color + (alpha,))
    return glow.filter(ImageFilter.GaussianBlur(radius // 3))


def wrap(draw, text, font, max_w):
    lines, cur = [], []
    for word in text.split():
        trial = " ".join(cur + [word])
        if cur and draw.textlength(trial, font=font) > max_w:
            lines.append(cur)
            cur = [word]
        else:
            cur.append(word)
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- Render
def render(script, out_path):
    seed = int(hashlib.md5(script["id"].encode()).hexdigest(), 16) % 10_000
    theme = THEMES[seed % len(THEMES)]
    accent = theme[4]
    emojis = script.get("emojis") or ["🤔"] * len(script["lines"])

    with tempfile.TemporaryDirectory() as wd:
        wd = Path(wd)
        segments, voices, t = [], [], LEAD
        for i, line in enumerate(script["lines"]):
            v = tts(line, wd / f"l{i}.wav")
            dur = len(v) / SR
            segments.append({"text": line, "start": t, "end": t + dur, "emoji": emojis[i]})
            voices.append(v)
            t += dur + GAP
        total = t - GAP + TAIL
        audio = wd / "mix.wav"
        build_audio(segments, voices, total, seed, audio)

        bg = make_background(theme)
        glow_a, glow_b = make_glow(theme[2], 520), make_glow(theme[3], 440)
        rnd = random.Random(seed)
        stars = [(rnd.randrange(W), rnd.randrange(H), rnd.uniform(1.5, 3.5), rnd.uniform(0, 6.28),
                  rnd.uniform(0.6, 1.6)) for _ in range(70)]
        f_hook = ImageFont.truetype(FONT_BOLD, 92)
        f_cap = ImageFont.truetype(FONT_BOLD, 72)
        f_small = ImageFont.truetype(FONT_SEMI, 38)
        measure = ImageDraw.Draw(bg)
        title_lines = wrap(measure, script["title"], f_small, W - 200)

        for i, seg in enumerate(segments):
            hook = i == 0
            font = f_hook if hook else f_cap
            seg["font"] = font
            seg["line_h"] = 108 if hook else 90
            seg["wrapped"] = wrap(measure, seg["text"], font, W - 150)
            words = seg["text"].split()
            weights = [len(w) + 2 for w in words]
            tot = sum(weights)
            acc, bounds = 0, []
            for wgt in weights:
                acc += wgt
                bounds.append(acc / tot)
            seg["bounds"] = bounds
            seg["emoji_img"] = emoji_image(seg["emoji"], 380 if hook else 330)

        n_frames = int(total * FPS)
        proc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-i", str(audio),
             "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high",
             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_path)],
            stdin=subprocess.PIPE,
        )

        for f in range(n_frames):
            t = f / FPS
            frame = bg.copy()
            ax = int(W * 0.5 + 320 * math.sin(t * 0.33)) - 520
            ay = int(H * 0.30 + 240 * math.cos(t * 0.26)) - 520
            bx = int(W * 0.5 + 300 * math.cos(t * 0.29 + 1)) - 440
            by = int(H * 0.72 + 200 * math.sin(t * 0.21 + 2)) - 440
            frame.paste(glow_a, (ax, ay), glow_a)
            frame.paste(glow_b, (bx, by), glow_b)
            d = ImageDraw.Draw(frame)
            for sx, sy, r, ph, sp in stars:
                b = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * sp + ph))
                c = tuple(int(v * b + bgc * (1 - b)) for v, bgc in zip((230, 230, 255), theme[0]))
                yy = (sy - t * 12 * sp) % H
                d.ellipse((sx - r, yy - r, sx + r, yy + r), fill=c)

            # aktueller Abschnitt (letzter bleibt bis zum Ende stehen)
            cur = None
            for seg in segments:
                if t >= seg["start"] - 0.05:
                    cur = seg
            if cur is not None:
                is_hook = cur is segments[0]
                local = t - cur["start"]
                # Illustration: Pop-in + sanftes Schweben
                em = cur["emoji_img"]
                sc = ease_out_back(local / 0.40)
                if sc > 0.01:
                    ew, eh = max(1, int(em.width * sc)), max(1, int(em.height * sc))
                    e2 = em.resize((ew, eh), Image.BILINEAR) if sc != 1 else em
                    cy = (560 if is_hook else 640) + 14 * math.sin(t * 2.0)
                    frame.paste(e2, (int(W / 2 - ew / 2), int(cy - eh / 2)), e2)

                # Untertitel
                font, lh = cur["font"], cur["line_h"]
                appear = ease_out(local / 0.25)
                y0 = (1000 if is_hook else 1020) + (1 - appear) * 50
                prog = local / max(0.01, cur["end"] - cur["start"])
                idx = 0
                for wl in cur["wrapped"]:
                    lw = d.textlength(" ".join(wl), font=font)
                    x = (W - lw) / 2
                    for word in wl:
                        ww = d.textlength(word, font=font)
                        w_start = cur["bounds"][idx - 1] if idx else 0
                        w_end = cur["bounds"][idx]
                        active = w_start <= prog < w_end
                        done = prog >= w_end
                        if is_hook:
                            color = accent if active else WHITE
                        elif active:
                            d.rounded_rectangle((x - 7, y0 - 2, x + ww + 7, y0 + lh - 14), radius=16, fill=accent)
                            color = DARK
                        else:
                            color = WHITE if done else UPCOMING
                        if color != DARK:
                            d.text((x + 3, y0 + 5), word, font=font, fill=(0, 0, 0))
                        d.text((x, y0), word, font=font, fill=color)
                        x += ww + d.textlength(" ", font=font)
                        idx += 1
                    y0 += lh

            if t >= segments[0]["end"]:
                y = 150
                for wl in title_lines:
                    s = " ".join(wl)
                    d.text(((W - d.textlength(s, font=f_small)) / 2, y), s, font=f_small, fill=UPCOMING)
                    y += 48

            d.rectangle((0, H - 12, int(W * t / total), H), fill=accent)
            d.text(((W - d.textlength(HANDLE, font=f_small)) / 2, H - 260), HANDLE, font=f_small, fill=UPCOMING)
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
