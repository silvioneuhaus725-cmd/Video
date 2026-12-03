#!/usr/bin/env python3
"""Alltagswissen-Videos „ausführlich erklärt“ (Stil der älteren Kanal-Videos).

Szenen-Bühne mit großen 3D-Emoji-Requisiten, Label-Schildern, gelben Schlüsselwort-
Untertiteln, Stimme, Musik und Effekten.

    python3 pipeline/make_long.py <id> [--yt] [out.mp4]

--yt rendert die Kurzfassung (bis yt_end) für YouTube Shorts.
"""
import hashlib
import json
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_video import (  # noqa: E402
    W, H, FPS, SR, HANDLE, FONT_BOLD, FONT_SEMI, WHITE, BLACK, ROOT, OUT_DIR,
    font, clamp01, ease_out, ease_out_back, spring, tts, word_times, chunk_words,
    wrap_words, emoji_image, text_sprite, synth_music, whoosh, pop, boom, ding,
)

DATA = ROOT / "content" / "alltag.json"
GAP, LEAD, CTA_LEN = 0.28, 0.15, 1.9
YELLOW = (255, 214, 10)
DIM = (225, 220, 240)
CTA_TEXT = "Folge für mehr Alltagswissen"

# (Wand oben, Wand unten, Boden vorn, Boden hinten, Lichtfarbe)
ROOMS = [
    ((28, 34, 74), (66, 58, 120), (122, 78, 52), (82, 52, 38), (255, 210, 150)),
    ((20, 52, 70), (40, 98, 118), (130, 92, 60), (88, 62, 42), (255, 225, 170)),
    ((58, 30, 66), (110, 60, 112), (118, 74, 56), (78, 48, 40), (255, 200, 170)),
    ((24, 44, 40), (52, 96, 82), (128, 88, 56), (86, 58, 40), (255, 230, 160)),
    ((60, 40, 30), (128, 84, 60), (96, 62, 48), (62, 40, 34), (255, 215, 160)),
]
HORIZON = 1180


def make_room(room):
    wt, wb, ff, fb, light = room
    img = np.zeros((H, W, 3), dtype=np.float32)
    # Wand
    y = np.linspace(0, 1, HORIZON)[:, None]
    img[:HORIZON] = (np.array(wt) * (1 - y) + np.array(wb) * y)[:, None, :]
    # Boden
    y = np.linspace(0, 1, H - HORIZON)[:, None]
    img[HORIZON:] = (np.array(fb) * (1 - y) + np.array(ff) * y)[:, None, :]
    out = Image.fromarray(img.astype(np.uint8), "RGB")
    d = ImageDraw.Draw(out, "RGBA")
    # Dielen in Perspektive (Fluchtpunkt mittig über dem Horizont)
    vx, vy = W / 2, HORIZON - 900
    for k in range(-14, 15):
        xb = W / 2 + k * 150
        t0 = (HORIZON - vy) / (H - vy)
        x0 = vx + (xb - vx) * t0
        d.line((x0, HORIZON, xb, H), fill=(0, 0, 0, 38), width=3)
    for k in range(1, 9):
        yy = HORIZON + (H - HORIZON) * (k / 9) ** 1.6
        d.line((0, yy, W, yy), fill=(0, 0, 0, 22), width=2)
    # Fußleiste
    d.rectangle((0, HORIZON - 22, W, HORIZON), fill=(255, 255, 255, 40))
    # Wandvertäfelung (Lamellen wie im Original)
    for x in range(0, W, 54):
        d.rectangle((x, 0, x + 6, HORIZON - 22), fill=(0, 0, 0, 26))
    # Lichtkegel von oben
    cone = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(cone).polygon([(W / 2 - 120, 0), (W / 2 + 120, 0), (W / 2 + 560, H - 420), (W / 2 - 560, H - 420)],
                                 fill=light + (34,))
    out = Image.alpha_composite(out.convert("RGBA"), cone.filter(ImageFilter.GaussianBlur(60)))
    # Lichtfleck auf dem Boden
    spot = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(spot).ellipse((W / 2 - 470, HORIZON - 60, W / 2 + 470, HORIZON + 380), fill=light + (60,))
    out = Image.alpha_composite(out, spot.filter(ImageFilter.GaussianBlur(70)))
    # Vignette
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H * 0.48) / (H * 0.62)) ** 2)
    v = np.clip(1 - 0.5 * dist ** 2, 0.4, 1)[..., None]
    return Image.fromarray((np.asarray(out.convert("RGB")) * v).astype(np.uint8), "RGB")


def floor_shadow(w):
    sh = Image.new("RGBA", (int(w * 1.4), int(w * 0.5)), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((w * 0.2, w * 0.12, w * 1.2, w * 0.38), fill=(0, 0, 0, 120))
    return sh.filter(ImageFilter.GaussianBlur(w * 0.05))


def label_sprite(text):
    f = font(FONT_BOLD, 58)
    tw = f.getlength(text)
    pw, ph = int(tw + 70), 104
    im = Image.new("RGBA", (pw + 40, ph + 70), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((26, 30, 26 + pw, 30 + ph), radius=52, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + pw, 20 + ph), radius=52, fill=(255, 255, 255, 255))
    cx = 20 + pw / 2
    d.polygon([(cx - 18, 20 + ph - 2), (cx + 18, 20 + ph - 2), (cx, 20 + ph + 26)], fill=(255, 255, 255, 255))
    d.text((cx - tw / 2, 20 + ph / 2), text, font=f, fill=(20, 20, 30), anchor="lm")
    return im


def scale_img(img, s):
    if abs(s - 1) < 0.004:
        return img
    return img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BILINEAR)


def paste_center(frame, img, cx, cy, s=1.0, rot=0.0):
    if s <= 0.02:
        return
    img = scale_img(img, s)
    if rot:
        img = img.rotate(rot, resample=Image.BILINEAR, expand=True)
    frame.paste(img, (int(cx - img.width / 2), int(cy - img.height / 2)), img)


def build_audio(segments, scenes, labels_at, total, seed, cta_start, out_wav):
    rng = np.random.default_rng(seed)
    n = int(total * SR) + SR
    voice, sfx = np.zeros(n, np.float32), np.zeros(n, np.float32)

    def add(buf, sig, at):
        s = max(0, int(at * SR))
        e = min(n, s + len(sig))
        buf[s:e] += sig[: e - s]

    for seg in segments:
        add(voice, seg["audio"], seg["start"])
    add(sfx, boom() * 0.8, segments[0]["start"])
    for sc in scenes[1:]:
        add(sfx, whoosh(rng, 0.4, 0.09), sc["start"] - 0.3)
    for t in labels_at:
        add(sfx, pop(0.13), t)
    add(sfx, ding(), cta_start)
    music = np.zeros(n, np.float32)
    m = synth_music(total, seed)
    music[: len(m)] = m * 0.8
    env = np.convolve(np.abs(voice), np.ones(3000) / 3000, mode="same")
    duck = 1 - 0.62 * np.clip(env / 0.04, 0, 1)
    mix = (voice + music * duck + sfx)[: int(total * SR)]
    mix /= max(1e-6, np.max(np.abs(mix))) / 0.9
    tmp = out_wav.with_suffix(".raw")
    tmp.write_bytes(mix.astype(np.float32).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", str(tmp),
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", str(out_wav)], check=True)


PROP_POS = {  # Anzahl Requisiten -> [(x, y_boden, größe)]
    1: [(540, 1150, 600)],
    2: [(420, 1150, 560), (800, 1200, 330)],
    3: [(540, 1130, 540), (190, 1230, 290), (890, 1230, 290)],
}


def render(script, out_path, yt=False):
    seed = int(hashlib.md5(script["id"].encode()).hexdigest(), 16) % 10_000
    room = ROOMS[seed % len(ROOMS)]
    lines = list(script["lines"])
    scenes_def = [list(s) for s in script["scenes"]]
    if yt:
        lines = lines[: script["yt_end"]]
        scenes_def = [s for s in scenes_def if s[0] < len(lines)]

    with tempfile.TemporaryDirectory() as wd:
        wd = Path(wd)
        segments, t = [], LEAD
        for i, line in enumerate(lines):
            audio = tts(line, wd / f"l{i}.wav")
            words = line.split()
            wt = word_times(audio, words)
            dur = len(audio) / SR
            seg = {"words": words, "audio": audio, "start": t, "end": t + dur,
                   "times": [(t + a, t + b) for a, b in wt]}
            seg["chunks"] = chunk_words(words, seg["times"])
            segments.append(seg)
            gap = GAP + (0.25 if any(s[0] == i + 1 for s in scenes_def) else 0)
            t += dur + gap
        cta_start = segments[-1]["end"] + 0.35
        total = cta_start + CTA_LEN

        scenes = []
        for k, (li, emo, label) in enumerate(scenes_def):
            start = segments[li]["start"] - (0.15 if li else 0)
            end = segments[scenes_def[k + 1][0]]["start"] - 0.15 if k + 1 < len(scenes_def) else cta_start
            chars = list(dict.fromkeys(c for c in _split_emojis(emo)))[:3]
            pos = PROP_POS[len(chars)]
            props = [{"img": emoji_image(c, sz), "x": x, "y": y, "size": sz, "sh": floor_shadow(sz),
                      "delay": 0.1 * j} for j, (c, (x, y, sz)) in enumerate(zip(chars, pos))]
            scenes.append({"start": start, "end": end, "props": props, "label": label_sprite(label),
                           "label_at": (segments[0]["end"] + 0.15) if k == 0 else start + 0.45})
        audio_path = wd / "mix.wav"
        build_audio(segments, scenes, [s["label_at"] for s in scenes], total, seed, cta_start, audio_path)

        bg = make_room(room)
        hook = segments[0]
        hook_size = 96
        hook_lines = wrap_words(hook["words"], font(FONT_BOLD, hook_size), W - 120)
        f_small = font(FONT_SEMI, 40)
        title = script["title"]
        title_lines = wrap_words(title.split(), f_small, W - 160)
        cache = {}

        def spr(word, size, color, stroke):
            key = (word, size, color, stroke)
            if key not in cache:
                cache[key] = text_sprite(word, size, color, stroke)
            return cache[key]

        cta_hand = emoji_image("👉", 220)
        n_frames = int(total * FPS)
        proc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
             "-r", str(FPS), "-i", "-", "-i", str(audio_path),
             "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_path)],
            stdin=subprocess.PIPE)

        for fi in range(n_frames):
            t = fi / FPS
            frame = bg.copy()
            d = ImageDraw.Draw(frame)
            shake = 12 * (1 - clamp01((t - hook["start"]) / 0.35)) if t < hook["start"] + 0.35 else 0
            ox, oy = shake * math.sin(t * 90), shake * math.cos(t * 77)

            # Szene + Requisiten
            sc = scenes[0]
            for s in scenes:
                if t >= s["start"]:
                    sc = s
            local = t - sc["start"]
            out_p = clamp01((t - (sc["end"] - 0.22)) / 0.22) if t < cta_start else 0
            push = 1 + 0.05 * clamp01(local / max(1, sc["end"] - sc["start"]))  # langsamer Kamera-Push
            for p in (sc["props"] if t < cta_start else []):
                pl = local - p["delay"]
                if pl <= 0:
                    continue
                s_in = spring(pl / 0.6)
                s = max(0.0, s_in * (1 - out_p)) * push
                fl = 14 * math.sin(t * 1.8 + p["x"] * 0.01)
                cx = W / 2 + (p["x"] - W / 2) * push + ox
                paste_center(frame, p["sh"], cx, p["y"] + 10, s * (1 - fl / 200))
                paste_center(frame, p["img"], cx, p["y"] - p["size"] * 0.48 * s - 20 + fl + oy, s,
                             2.5 * math.sin(t * 1.3 + p["x"]))
            # Label
            lp = t - sc["label_at"]
            if lp > 0 and t < cta_start:
                main = sc["props"][0]
                ls = ease_out_back(lp / 0.35) * (1 - out_p)
                ly = main["y"] - main["size"] * 1.05 - 90 + 6 * math.sin(t * 2.2)
                paste_center(frame, sc["label"], W / 2 + (main["x"] - W / 2) * push, ly, ls)

            if t < cta_start:
                cur = segments[0]
                for seg in segments:
                    if t >= seg["start"] - 0.06:
                        cur = seg
                if cur is hook:
                    f = font(FONT_BOLD, hook_size)
                    y = 300
                    k = 0
                    for wl in hook_lines:
                        widths = [f.getlength(w) for w in wl]
                        sp_w = f.getlength(" ") * 1.3
                        x = (W - (sum(widths) + sp_w * (len(wl) - 1))) / 2
                        for w, wdt in zip(wl, widths):
                            ws, we = hook["times"][k]
                            pr = (t - ws + 0.04) / 0.22
                            if pr > 0:
                                s = 1 + 0.5 * (1 - ease_out(pr))
                                col = YELLOW if (ws <= t < we + 0.05) or w.lower().startswith("eigentlich") else WHITE
                                paste_center(frame, spr(w, hook_size, col, 9), x + wdt / 2 + ox, y + oy, s)
                            x += wdt + sp_w
                            k += 1
                        y += 116
                else:
                    ch = None
                    for c in cur["chunks"]:
                        if t >= c["start"] - 0.04:
                            ch = c
                    if ch is not None and t < cur["end"] + 0.25:
                        size = 100
                        f = font(FONT_BOLD, size)
                        words = [cur["words"][j] for j in ch["idx"]]
                        lines_w = wrap_words(words, f, W - 150)
                        cs = 0.85 + 0.15 * ease_out_back((t - ch["start"] + 0.04) / 0.14)
                        y = 1450 - (len(lines_w) - 1) * 60
                        k = 0
                        for wl in lines_w:
                            widths = [f.getlength(w) for w in wl]
                            sp_w = f.getlength(" ") * 1.5
                            x = (W - (sum(widths) + sp_w * (len(wl) - 1)) * cs) / 2
                            for w, wdt in zip(wl, widths):
                                ws, we = cur["times"][ch["idx"][k]]
                                active = ws - 0.02 <= t < we - 0.03
                                paste_center(frame, spr(w, size, YELLOW if active else WHITE, 10),
                                             x + wdt * cs / 2, y, cs * (1.06 if active else 1.0))
                                x += (wdt + sp_w) * cs
                                k += 1
                            y += 120
                    # Titel oben
                    yy = 130
                    for tl in title_lines:
                        txt = " ".join(tl)
                        d.text(((W - d.textlength(txt, font=f_small)) / 2, yy), txt, font=f_small, fill=DIM,
                               stroke_width=3, stroke_fill=(0, 0, 0))
                        yy += 52
            else:
                p = (t - cta_start) / 0.35
                s = ease_out_back(p)
                paste_center(frame, spr(CTA_TEXT.split(" Alltag")[0], 96, WHITE, 10), W / 2, 560, s)
                paste_center(frame, spr("Alltagswissen", 110, YELLOW, 10), W / 2, 700, s)
                paste_center(frame, cta_hand, W / 2 + 22 * math.sin(t * 12), 960, s)

            d.text(((W - d.textlength(HANDLE, font=f_small)) / 2, H - 290), HANDLE, font=f_small, fill=DIM,
                   stroke_width=3, stroke_fill=(0, 0, 0))
            d.rectangle((0, H - 14, int(W * t / total), H), fill=YELLOW)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg fehlgeschlagen")
    return total


def _split_emojis(s):
    """Zerlegt eine Emoji-Folge in einzelne Emojis (inkl. Variation Selector)."""
    out, cur = [], ""
    for ch in s:
        if ch in ("️", "‍") or (cur.endswith("‍")):
            cur += ch
        else:
            if cur:
                out.append(cur)
            cur = ch
    if cur:
        out.append(cur)
    return out


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    yt = "--yt" in args
    args = [a for a in args if a != "--yt"]
    script = next(s for s in json.loads(DATA.read_text()) if s["id"] == args[0])
    OUT_DIR.mkdir(exist_ok=True)
    out = Path(args[1]) if len(args) > 1 else OUT_DIR / f"{script['id']}-{'yt' if yt else 'lang'}.mp4"
    dur = render(script, out, yt)
    print(json.dumps({"id": script["id"], "file": str(out), "duration": round(dur, 1)}))


if __name__ == "__main__":
    main()
