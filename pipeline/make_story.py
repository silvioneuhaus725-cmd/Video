#!/usr/bin/env python3
"""Renderer für die TikTok-Formate „Knaller“ und „Würdest du das überleben?“.

Ein Skript (content/stories.json) besteht aus Beats. Jeder Beat ist ein Satz
(= ein Schnitt, ca. 2–4 s) mit Szene, Emoji-Darstellern und optionalen großen
Zahlen. Dazu kommen Karten-Beats (A/B/C), ein Countdown und die Auflösung.

    python3 pipeline/make_story.py <id> [out.mp4]
"""
import hashlib
import json
import os
import math
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_video  # noqa: E402
make_video.SPEED = 0.98
from make_video import (W, H, FPS, SR, FONT_BOLD, FONT_SEMI, WHITE, BLACK, ROOT, OUT_DIR,  # noqa: E402
                        font, clamp01, ease_out, spring, tts, word_times, chunk_words, wrap_words,
                        emoji_image, text_sprite, whoosh, pop, boom, ding)

DATA = ROOT / "content" / "stories.json"
YELLOW = (255, 214, 10)
RED = (255, 64, 64)
GREEN = (52, 211, 110)
GAP = 0.18
LEAD = 0.12
COUNTDOWN = 5
SW, SH = int(W * 1.16), int(H * 1.16)    # Szenen größer für Kamerafahrt/Wackeln
CAP_X = W // 2 - 30                         # Untertitel leicht links (rechte Button-Leiste)
CAP_Y = 1430
CARD_COLORS = [(59, 130, 246), (249, 115, 22), (168, 85, 247)]


# ---------------------------------------------------------------- Szenen
def _grad(top, bottom, w=SW, h=SH, power=1.0):
    col = (np.linspace(0, 1, h) ** power)[:, None]
    arr = np.array(top)[None, :] * (1 - col) + np.array(bottom)[None, :] * col
    return np.repeat(arr[:, None, :], w, axis=1)


def _vignette(arr, k=0.5):
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w * 0.7)) ** 2 + ((yy - h / 2) / (h * 0.65)) ** 2)
    return arr * np.clip(1 - k * d ** 2, 0.35, 1)[..., None]


def _clouds(img, rng, n, y0, y1, color=(255, 255, 255), alpha=70):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        cx, cy = rng.uniform(-100, SW + 100), rng.uniform(y0, y1)
        for _ in range(6):
            rx, ry = rng.uniform(90, 220), rng.uniform(30, 70)
            ox, oy = rng.uniform(-160, 160), rng.uniform(-30, 30)
            d.ellipse((cx + ox - rx, cy + oy - ry, cx + ox + rx, cy + oy + ry), fill=color + (alpha,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(28)))


def _waves(img, rng, y0, y1, color, n=70, alpha=90):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        y = rng.uniform(y0, y1)
        k = (y - y0) / max(1, y1 - y0)
        w = 40 + 260 * k
        x = rng.uniform(-50, SW)
        d.line((x, y, x + w, y), fill=color + (int(alpha * (0.4 + 0.6 * k)),), width=max(2, int(2 + 8 * k)))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(1.5)))


def _pine(d, x, base, h, color):
    w = h * 0.42
    for i in range(4):
        top = base - h + i * h * 0.2
        bot = base - h * 0.15 - (3 - i) * h * 0.16
        ww = w * (0.45 + i * 0.2)
        d.polygon([(x, top), (x - ww, bot), (x + ww, bot)], fill=color)
    d.rectangle((x - h * 0.03, base - h * 0.17, x + h * 0.03, base), fill=color)


@lru_cache(maxsize=None)
def scene_image(name):
    rng = np.random.default_rng(int(hashlib.md5(name.encode()).hexdigest()[:8], 16))
    hz = int(SH * 0.47)
    if name in ("sky", "sea", "storm"):
        top, bot = ((20, 40, 90), (110, 160, 220)) if name != "storm" else ((18, 20, 30), (70, 75, 90))
        arr = _grad(top, bot)
        if name in ("sea", "storm"):
            sea_top, sea_bot = ((20, 70, 120), (5, 25, 55)) if name == "sea" else ((40, 50, 60), (10, 15, 20))
            arr[hz:] = _grad(sea_top, sea_bot, h=SH - hz)
        img = Image.fromarray(_vignette(arr).astype(np.uint8)).convert("RGBA")
        _clouds(img, rng, 9, 120, hz - 150 if name != "sky" else SH - 200,
                (255, 255, 255) if name != "storm" else (120, 120, 130), 60 if name != "storm" else 120)
        if name in ("sea", "storm"):
            _waves(img, rng, hz + 10, SH, (190, 225, 255) if name == "sea" else (160, 170, 180), 120)
        return img.convert("RGB")
    if name == "cabin":
        arr = _vignette(_grad((28, 30, 42), (10, 11, 16)), 0.7)
        img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        vx, vy = SW / 2, SH * 0.36
        # Gang mit Sitzreihen in Perspektive
        for i in range(9, -1, -1):
            z = 1 / (1 + i * 0.55)
            yb = vy + (SH * 0.95 - vy) * z
            hh = 520 * z
            for side in (-1, 1):
                x0 = vx + side * (90 + 260 * z) * 1.0
                x1 = vx + side * (90 + 1180 * z)
                xa, xb = sorted((x0, x1))
                shade = int(40 + 140 * z)
                d.rounded_rectangle((xa, yb - hh, xb, yb), radius=int(40 * z) + 2,
                                    fill=(shade // 3, shade // 3, int(shade * 0.55)))
                d.rounded_rectangle((xa + 10 * z, yb - hh, xb - 10 * z, yb - hh + 90 * z), radius=int(30 * z) + 2,
                                    fill=(shade // 2, shade // 2, int(shade * 0.7)))
            # Fenster
            for side in (-1, 1):
                wx = vx + side * (90 + 1250 * z)
                d.ellipse((wx - 34 * z, yb - hh - 300 * z, wx + 34 * z, yb - hh - 160 * z), fill=(150, 190, 235))
        # Deckenlichter
        for i in range(8):
            z = 1 / (1 + i * 0.55)
            y = vy - (vy - 60) * z
            d.rounded_rectangle((vx - 220 * z, y - 10 * z, vx + 220 * z, y + 10 * z), radius=8, fill=(255, 240, 200))
        img = img.filter(ImageFilter.GaussianBlur(1.2))
        return img.convert("RGB")
    if name == "underwater":
        arr = _vignette(_grad((30, 120, 170), (2, 18, 45), power=0.8), 0.6)
        img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for _ in range(7):  # Lichtstrahlen
            x = rng.uniform(0, SW)
            d.polygon([(x, 0), (x + 120, 0), (x + 420, SH), (x + 180, SH)], fill=(200, 240, 255, 26))
        for _ in range(60):  # Blasen
            x, y, r = rng.uniform(0, SW), rng.uniform(0, SH), rng.uniform(4, 18)
            d.ellipse((x - r, y - r, x + r, y + r), outline=(220, 245, 255, 120), width=3)
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(5)))
        return img.convert("RGB")
    if name == "beach":
        # Draufsicht: Meer oben, Brandung, Sand unten, Rippströmung als dunkler Kanal
        sand_y = int(SH * 0.70)
        arr = _grad((10, 60, 110), (40, 150, 185), h=SH)
        arr[sand_y:] = _grad((236, 210, 160), (214, 182, 128), h=SH - sand_y)
        img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        cx = SW * 0.5
        d.polygon([(cx - 150, sand_y), (cx + 150, sand_y), (cx + 230, 0), (cx - 230, 0)], fill=(5, 35, 70, 150))
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(40)))
        foam = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(foam)
        for k in range(5):  # Brandungslinien (unterbrochen im Kanal)
            y = sand_y - 40 - k * 150
            for x0 in range(-40, SW, 60):
                if abs(x0 + 30 - cx) < 200:
                    continue
                d.arc((x0, y - 30, x0 + 90, y + 30), 200, 340, fill=(255, 255, 255, 200 - k * 30), width=8)
        d.rectangle((0, sand_y - 8, SW, sand_y + 10), fill=(255, 255, 255, 170))
        img.alpha_composite(foam.filter(ImageFilter.GaussianBlur(2)))
        return Image.fromarray(_vignette(np.asarray(img.convert("RGB")).astype(float), 0.4).astype(np.uint8))
    if name == "forest":
        arr = _grad((40, 60, 90), (220, 150, 100), power=1.3)
        img = Image.fromarray(_vignette(arr, 0.4).astype(np.uint8)).convert("RGBA")
        layers = [((90, 100, 120), 0.62, 300, 0.25), ((60, 70, 85), 0.72, 450, 0.6),
                  ((35, 45, 50), 0.84, 650, 1.0), ((14, 20, 22), 1.02, 950, 1.0)]
        for color, base_f, size, _ in layers:
            lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            base = SH * base_f
            x = rng.uniform(-200, 0)
            while x < SW + 200:
                _pine(d, x, base + rng.uniform(-30, 30), size * rng.uniform(0.8, 1.25), color + (255,))
                x += size * rng.uniform(0.35, 0.6)
            if base < SH:
                d.rectangle((0, base, SW, SH), fill=color + (255,))
            img.alpha_composite(lay)
            mist = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(mist).rectangle((0, base - 120, SW, base + 60), fill=(230, 200, 180, 40))
            img.alpha_composite(mist.filter(ImageFilter.GaussianBlur(50)))
        return img.convert("RGB")
    if name in ("space", "earth"):
        arr = _grad((4, 6, 20), (14, 10, 40))
        img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for _ in range(500):
            x, y, r = rng.uniform(0, SW), rng.uniform(0, SH), rng.choice([1, 1, 1.5, 2, 3])
            c = int(rng.uniform(120, 255))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(c, c, min(255, c + 20)))
        if name == "earth":
            r = 1100
            cx, cy = SW / 2, SH + 520
            glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).ellipse((cx - r - 60, cy - r - 60, cx + r + 60, cy + r + 60), fill=(90, 160, 255, 140))
            img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
            planet = _grad((40, 110, 200), (10, 40, 90), w=2 * r, h=2 * r)
            pl = Image.fromarray(planet.astype(np.uint8)).convert("RGBA")
            pd = ImageDraw.Draw(pl)
            for _ in range(26):  # Kontinente grob
                x, y = rng.uniform(0, 2 * r), rng.uniform(0, r * 0.9)
                pd.ellipse((x, y, x + rng.uniform(80, 300), y + rng.uniform(40, 140)), fill=(60, 140, 80, 255))
            pl = pl.filter(ImageFilter.GaussianBlur(12))
            mask = Image.new("L", pl.size, 0)
            ImageDraw.Draw(mask).ellipse((0, 0, 2 * r, 2 * r), fill=255)
            img.paste(pl, (int(cx - r), int(cy - r)), mask)
        return img.convert("RGB")
    if name == "room":
        floor_y = int(SH * 0.68)
        arr = _grad((72, 62, 80), (40, 34, 46))
        arr[floor_y:] = _grad((96, 66, 44), (52, 34, 22), h=SH - floor_y)
        img = Image.fromarray(_vignette(arr, 0.55).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for i in range(-6, 7):  # Dielen
            d.line((SW / 2 + i * 60, floor_y, SW / 2 + i * 260, SH), fill=(40, 26, 16), width=4)
        d.rectangle((0, floor_y - 18, SW, floor_y), fill=(30, 24, 30))
        d.rounded_rectangle((120, 380, 520, 900), radius=10, fill=(20, 30, 70), outline=(200, 190, 180), width=16)
        d.line((320, 380, 320, 900), fill=(200, 190, 180), width=10)
        d.line((120, 640, 520, 640), fill=(200, 190, 180), width=10)
        for k in range(30):  # Sterne im Fenster
            x, y = rng.uniform(140, 500), rng.uniform(400, 880)
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(240, 240, 255))
        d.rectangle((700, 420, 1180, 440), fill=(110, 80, 60))  # Regal
        d.rectangle((700, 640, 1180, 660), fill=(110, 80, 60))
        for k in range(6):
            x = 720 + k * 75
            d.rounded_rectangle((x, 350, x + 50, 420), radius=10, fill=(170, 200, 230, 255))
        light = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(light).ellipse((SW / 2 - 700, -500, SW / 2 + 700, 700), fill=(255, 220, 160, 60))
        img.alpha_composite(light.filter(ImageFilter.GaussianBlur(120)))
        d = ImageDraw.Draw(img)
        d.line((SW / 2, 0, SW / 2, 160), fill=(20, 20, 20), width=6)
        d.ellipse((SW / 2 - 80, 140, SW / 2 + 80, 230), fill=(255, 230, 170))
        return img.convert("RGB")
    if name == "danger":
        arr = _vignette(_grad((70, 8, 12), (12, 2, 4)), 0.8)
        return Image.fromarray(arr.astype(np.uint8))
    # neutral / Quiz
    arr = _vignette(_grad((24, 24, 48), (8, 8, 18)), 0.7)
    return Image.fromarray(arr.astype(np.uint8))


@lru_cache(maxsize=None)
def scene_np(name, dim=False):
    a = np.asarray(scene_image(name)).astype(np.float32)
    m = a.mean(axis=2, keepdims=True)
    a = np.clip((a - m) * 1.18 + m, 0, 255)            # mehr Sättigung
    a = np.clip((a - 128) * 1.08 + 128, 0, 255)        # mehr Kontrast
    if dim:
        a = a * 0.42
    return a.astype(np.uint8)


# ---------------------------------------------------------------- Sprites
FLUENT = ROOT / "assets" / "fluent3d"     # Microsoft Fluent Emoji 3D (MIT), siehe LICENSE.txt


def _fluent_path(ch):
    k = "-".join(f"{ord(c):x}" for c in ch)
    for c in (k, k.replace("-fe0f", ""), k + "-fe0f"):
        p = FLUENT / f"{c}.webp"
        if p.exists():
            return p
    return None


@lru_cache(maxsize=512)
def emoji_sized(ch, size):
    """3D-Emoji (scharf, plastisch) mit weichem Schatten; Fallback: Noto-Emoji."""
    p = _fluent_path(ch)
    if p is None:
        return emoji_image(ch, size)
    im = Image.open(p).convert("RGBA")
    im = im.crop(im.getbbox())
    s = size / max(im.size)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    pad = 70
    canvas = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 255), (pad + 10, pad + 24), im.split()[3].point(lambda a: int(a * 0.55)))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(18)))
    canvas.alpha_composite(im, (pad, pad))
    return canvas


@lru_cache(maxsize=32)
def glow_sprite(radius, color):
    """Weicher Lichtkegel hinter dem Hauptdarsteller."""
    r = radius
    yy, xx = np.mgrid[-r:r, -r:r]
    d = np.sqrt(xx ** 2 + yy ** 2) / r
    a = np.clip(1 - d, 0, 1) ** 2.2 * 150
    arr = np.zeros((2 * r, 2 * r, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr)


# Partikel je Szene: (Anzahl, Farbe, Größe min/max, vx, vy, Form)
PARTICLES = {
    "danger": (46, (255, 150, 60), 4, 11, 0, -150, "dot"),
    "storm": (70, (190, 210, 255), 2, 3, -60, 1300, "streak"),
    "sea": (26, (255, 255, 255), 3, 6, 20, -25, "dot"),
    "underwater": (40, (200, 240, 255), 5, 16, 0, -120, "ring"),
    "room": (30, (255, 235, 190), 3, 6, 12, -14, "dot"),
    "forest": (34, (255, 240, 170), 3, 6, 10, -20, "dot"),
    "beach": (24, (255, 255, 255), 3, 5, 25, -10, "dot"),
    "sky": (26, (255, 255, 255), 3, 5, 30, -5, "dot"),
    "cabin": (26, (255, 235, 190), 3, 5, 8, -10, "dot"),
    "space": (30, (255, 255, 255), 2, 4, 0, 30, "dot"),
    "earth": (30, (255, 255, 255), 2, 4, 0, 30, "dot"),
    "quiz": (24, (255, 214, 10), 3, 5, 0, -30, "dot"),
}


def draw_particles(frame, scene, t, dim=False):
    spec = PARTICLES.get(scene)
    if not spec:
        return
    n, col, smin, smax, vx, vy, shape = spec
    rng = np.random.default_rng(abs(hash(scene)) % 10_000)
    x0 = rng.uniform(0, W, n)
    y0 = rng.uniform(0, H, n)
    sz = rng.uniform(smin, smax, n)
    sp = rng.uniform(0.6, 1.4, n)
    ph = rng.uniform(0, 6.28, n)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    amul = 0.5 if dim else 1.0
    for i in range(n):
        x = (x0[i] + vx * sp[i] * t + 18 * math.sin(t * 1.3 + ph[i])) % W
        y = (y0[i] + vy * sp[i] * t) % H
        a = int((120 + 100 * math.sin(t * 2.5 + ph[i])) * amul)
        s = sz[i]
        if shape == "streak":
            d.line((x, y, x + vx * 0.03, y + 46), fill=col + (int(a * 0.6),), width=int(s))
        elif shape == "ring":
            d.ellipse((x - s, y - s, x + s, y + s), outline=col + (a,), width=2)
        else:
            d.ellipse((x - s, y - s, x + s, y + s), fill=col + (a,))
            d.ellipse((x - 2 * s, y - 2 * s, x + 2 * s, y + 2 * s), fill=col + (a // 5,))
    frame.alpha_composite(layer)


@lru_cache(maxsize=1)
def hook_band():
    """Dunkler Verlauf hinter dem Hook-Text, damit er auf jedem Hintergrund lesbar ist."""
    h = 560
    a = np.zeros((h, W, 4), np.uint8)
    prof = np.sin(np.linspace(0, math.pi, h)) ** 0.6 * 170
    a[..., 3] = prof[:, None].astype(np.uint8)
    return Image.fromarray(a)


def first_actor(script):
    for b in script["beats"]:
        if b.get("actors"):
            return b["actors"][0][0]
    return None


@lru_cache(maxsize=256)
def big_sprite(text, size, color, max_w=940):
    spr = text_sprite(text, size, color, max(6, size // 12))
    while spr.width > max_w and size > 40:  # nie über den Bildrand
        size = int(size * 0.92)
        spr = text_sprite(text, size, color, max(6, size // 12))
    return spr


@lru_cache(maxsize=256)
def pill(text, size, bg, fg=BLACK):
    f = font(FONT_BOLD, size)
    l, t, r, b = f.getbbox(text)
    pw, ph = r - l + size, b - t + int(size * 0.7)
    im = Image.new("RGBA", (pw + 20, ph + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, 10 + pw, 10 + ph), radius=ph // 2, fill=bg + (255,))
    d.text((10 + size // 2 - l, 10 + int(size * 0.35) - t), text, font=f, fill=fg)
    return im


@lru_cache(maxsize=64)
def card_sprite(letter, text, idx, state):
    """state: normal | right | wrong | dim"""
    cw, ch = 860, 170
    im = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((26, 30, 26 + cw, 30 + ch), radius=36, fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    bg = (255, 255, 255) if state in ("normal", "right") else (200, 200, 205)
    border = {"right": GREEN, "wrong": RED}.get(state, (255, 255, 255))
    d.rounded_rectangle((20, 20, 20 + cw, 20 + ch), radius=36, fill=bg, outline=border, width=10 if state in ("right", "wrong") else 0)
    col = GREEN if state == "right" else (RED if state == "wrong" else CARD_COLORS[idx])
    d.ellipse((44, 20 + ch / 2 - 56, 156, 20 + ch / 2 + 56), fill=col)
    fl = font(FONT_BOLD, 70)
    l, t, r, b = fl.getbbox(letter)
    d.text((100 - (r - l) / 2 - l, 20 + ch / 2 - (b - t) / 2 - t), letter, font=fl, fill=WHITE)
    size = 50
    while True:
        ft = font(FONT_BOLD, size)
        lines = wrap_words(text.split(), ft, cw - 300)
        if len(lines) <= 2 or size <= 36:
            break
        size -= 2
    lh = size * 1.15
    y = 20 + ch / 2 - lh * len(lines) / 2
    for ln in lines:
        d.text((182, y), " ".join(ln), font=ft, fill=(20, 20, 30))
        y += lh
    mark = {"right": "✅", "wrong": "❌"}.get(state)
    if mark:
        e = emoji_sized(mark, 70)
        im.alpha_composite(e, (cw - 70 - 75, int(20 + ch / 2 - e.height / 2)))
    if state in ("wrong", "dim"):
        a = np.asarray(im).copy()
        a[..., 3] = (a[..., 3] * 0.75).astype(np.uint8)
        im = Image.fromarray(a)
    return im


def paste_center(frame, sprite, cx, cy, scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    if abs(scale - 1) > 0.01:
        sprite = sprite.resize((max(1, int(sprite.width * scale)), max(1, int(sprite.height * scale))), Image.BILINEAR)
    if alpha < 0.99:
        a = np.asarray(sprite).copy()
        a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
        sprite = Image.fromarray(a)
    frame.alpha_composite(sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2)))


# ---------------------------------------------------------------- Ton
def tension_music(total, seed):
    rng = np.random.default_rng(seed)
    n = int(total * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, dtype=np.float32)
    roots = [45, 41, 43, 40]  # A F G E (moll)
    bar = 60 / 112 * 4
    for bi in range(int(total / bar) + 2):
        r = roots[bi % 4]
        s0, s1 = int(bi * bar * SR), min(n, int((bi + 1) * bar * SR + 0.3 * SR))
        if s0 >= n:
            break
        tt = t[s0:s1] - bi * bar
        env = np.minimum(1, tt / 0.15) * np.clip(1 - (tt - bar) / 0.3, 0, 1)
        f = 440 * 2 ** ((r - 69) / 12)
        saw = sum(np.sin(2 * np.pi * f * k * tt) / k for k in range(1, 7))
        out[s0:s1] += (saw * env * 0.06).astype(np.float32)
        for m in (r + 12, r + 15, r + 19):  # Pad
            ff = 440 * 2 ** ((m - 69) / 12) * (1 + rng.uniform(-0.002, 0.002))
            out[s0:s1] += (np.sin(2 * np.pi * ff * tt) * env * 0.018).astype(np.float32)
    beat = 60 / 112
    for k in range(int(total / beat) + 1):
        s = int(k * beat * SR)
        d = int(0.2 * SR)
        if s + d >= n:
            break
        tt = np.arange(d) / SR
        out[s:s + d] += (np.sin(2 * np.pi * (50 + 100 * np.exp(-tt * 28)) * tt) * np.exp(-tt * 14) * 0.16).astype(np.float32)
        h = s + int(beat / 2 * SR)  # Hi-Hat auf der Offbeat
        dh = int(0.05 * SR)
        if h + dh < n:
            hh = rng.standard_normal(dh) * np.exp(-np.arange(dh) / SR * 90) * 0.035
            out[h:h + dh] += np.diff(np.concatenate([[0], hh])).astype(np.float32) * 2
    fade = np.clip(np.minimum(t / 0.3, (total - t) / 1.0), 0, 1).astype(np.float32)
    return out * fade


def tick(gain=0.22):
    d = 0.06
    tt = np.arange(int(d * SR)) / SR
    return (np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 70) * gain).astype(np.float32)


def glitch_sfx(rng, gain=0.07):
    d = 0.12
    n = int(d * SR)
    x = rng.standard_normal(n).astype(np.float32)
    x = np.repeat(x[::40], 40)[:n]
    return (x * np.exp(-np.arange(n) / SR * 25) * gain).astype(np.float32)


_EINER = ["", "ein", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf", "zwölf",
          "dreizehn", "vierzehn", "fünfzehn", "sechzehn", "siebzehn", "achtzehn", "neunzehn"]
_ZEHNER = ["", "", "zwanzig", "dreißig", "vierzig", "fünfzig", "sechzig", "siebzig", "achtzig", "neunzig"]


def _year(m):
    """Jahreszahlen 1100–1999 so, wie man sie spricht (1996 → neunzehnhundertsechsundneunzig)."""
    y = int(m.group(0))
    h, r = divmod(y, 100)
    if r < 20:
        rest = _EINER[r]
    else:
        e, z = r % 10, r // 10
        rest = (_EINER[e] + "und" if e else "") + _ZEHNER[z]
    return _EINER[h] + "hundert" + rest


def spoken_text(say):
    t = re.sub(r"\bC:", "Zeh:", say)
    return re.sub(r"\b1[1-9]\d\d\b", _year, t)


# ---------------------------------------------------------------- Timeline
def build_timeline(script, tmp):
    """Erzeugt Stimme je Beat und eine Zeitleiste mit Start/Ende je Beat."""
    if make_video.TTS_ENGINE == "qwen":
        return build_timeline_runs(script, tmp)
    beats = []
    t = LEAD
    for i, b in enumerate(script["beats"]):
        b = dict(b)
        if b.get("countdown"):
            b["start"], b["end"] = t, t + COUNTDOWN
            b["audio"] = None
            t = b["end"] + 0.15
        else:
            spoken = spoken_text(b["say"])
            for k, v in b.get("tts", {}).items():   # nur gesprochen, Untertitel behalten Ziffern
                spoken = spoken.replace(k, v)
            audio = tts(spoken, tmp / f"b{i:02d}.wav")
            words = b["say"].split()
            times = word_times(audio, words)
            b["audio"] = audio
            b["words"] = words
            b["times"] = [(t + s, t + e) for s, e in times]
            b["start"] = t
            b["end"] = t + len(audio) / SR
            t = b["end"] + GAP + b.get("pause", 0)
        beats.append(b)
    # sichtbare Dauer eines Beats bis zum nächsten Beat
    for i, b in enumerate(beats):
        b["vis_end"] = beats[i + 1]["start"] if i + 1 < len(beats) else b["end"] + 2.2
    return beats, beats[-1]["vis_end"]


def _spoken(b):
    spoken = spoken_text(b["say"])
    for k, v in b.get("tts", {}).items():   # nur gesprochen, Untertitel behalten Ziffern
        spoken = spoken.replace(k, v)
    return spoken


RUN_CHARS = 380   # so viel Text spricht die Stimme am Stück (natürlicher Fluss statt Einzelsätze)


def build_timeline_runs(script, tmp):
    """Wie build_timeline, aber mehrere Beats werden am Stück gesprochen und danach an den
    Sprechpausen zwischen den Beats zerschnitten. Klingt wie ein echter Sprecher."""
    src = [dict(b) for b in script["beats"]]
    runs, cur = [], []
    for i, b in enumerate(src):
        if b.get("countdown"):
            if cur:
                runs.append(cur); cur = []
            runs.append([i])
            continue
        if cur and (sum(len(_spoken(src[j])) for j in cur) + len(_spoken(b)) > RUN_CHARS
                    or src[cur[-1]].get("pause")):
            runs.append(cur); cur = []
        cur.append(i)
    if cur:
        runs.append(cur)
    t = LEAD
    for r, idx in enumerate(runs):
        if src[idx[0]].get("countdown"):
            b = src[idx[0]]
            b["start"], b["end"], b["audio"] = t, t + COUNTDOWN, None
            t = b["end"] + 0.15
            continue
        parts = [_spoken(src[i]) for i in idx]
        audio = tts(" ".join(parts), tmp / f"r{r:02d}.wav")
        words = " ".join(parts).split()
        times = word_times(audio, words)
        cuts, k = [0.0], 0
        for p in parts[:-1]:
            k += len(p.split())
            cuts.append(times[k][0])            # Wortgrenze = Mitte der Sprechpause
        cuts.append(len(audio) / SR)
        for n, i in enumerate(idx):
            b = src[i]
            clip = audio[int(cuts[n] * SR): int(cuts[n + 1] * SR)]
            sw = b["say"].split()
            wt = word_times(clip, sw)
            b["audio"], b["words"] = clip, sw
            b["times"] = [(t + cuts[n] + s, t + cuts[n] + e) for s, e in wt]
            b["start"], b["end"] = t + cuts[n], t + cuts[n + 1]
        t = t + cuts[-1] + GAP + src[idx[-1]].get("pause", 0)
    for i, b in enumerate(src):
        b["vis_end"] = src[i + 1]["start"] if i + 1 < len(src) else b["end"] + 2.2
    return src, src[-1]["vis_end"]


def build_audio(beats, total, seed, out_wav):
    rng = np.random.default_rng(seed)
    n = int(total * SR) + SR
    voice = np.zeros(n, np.float32)
    sfx = np.zeros(n, np.float32)

    def add(buf, clip, at):
        s = int(at * SR)
        e = min(n, s + len(clip))
        if s < n:
            buf[s:e] += clip[: e - s]

    for i, b in enumerate(beats):
        if b["audio"] is not None:
            add(voice, b["audio"], b["start"])
        if i > 0:
            add(sfx, whoosh(rng, 0.26, 0.10), b["start"] - 0.12)
            add(sfx, glitch_sfx(rng), b["start"])
        if b.get("boom"):
            add(sfx, boom() * 0.9, b["start"])
        elif b.get("hook_boom"):
            add(sfx, boom() * 0.8, 0.0)
        if b.get("big"):
            add(sfx, pop(0.2), b["start"] + 0.05)
        if b.get("cards") is not None and b.get("card_in") is not None:
            add(sfx, pop(0.22), b["start"] + 0.05)
        if b.get("reveal"):
            add(sfx, ding() * 1.6, b["start"] + 0.9)
        if b.get("countdown"):
            for k in range(COUNTDOWN):
                add(sfx, tick(), b["start"] + k)
            add(sfx, ding() * 1.4, b["end"])
    music = tension_music(total + 1, seed)[:n]
    music = np.pad(music, (0, n - len(music)))
    # Ducking unter der Stimme
    k = int(0.25 * SR)
    cs = np.concatenate([[0.0], np.cumsum(np.abs(voice), dtype=np.float64)])
    idx = np.clip(np.arange(n) + k // 2, 0, n)
    env = ((cs[idx] - cs[np.clip(idx - k, 0, n)]) / k).astype(np.float32)
    duck = 1 - 0.7 * np.clip(env / 0.02, 0, 1)
    # Im Countdown Musik voll
    mix = voice + sfx + music * 0.3 * duck  # Musik deutlich im Hintergrund
    mix = np.clip(mix, -1, 1)
    raw = out_wav.with_suffix(".raw.wav")
    pcm = (mix * 32767).astype(np.int16)
    import wave
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    af = ("acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2,"
          "alimiter=limit=0.7:level=false,loudnorm=I=-14:TP=-1.5:LRA=11")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
                    "-af", af, "-ar", "48000", "-ac", "2", str(out_wav)], check=True)


# ---------------------------------------------------------------- Bild
ANIMS = ("pop", "float", "left", "right", "sink", "rise", "shake", "pulse", "fall", "grow")


def actor_state(anim, x, y, size, lt, dur, seed):
    """Position/Skalierung eines Emoji-Darstellers zur lokalen Zeit lt."""
    sc = spring(lt / 0.45)
    ph = seed * 1.7
    if anim == "float":
        y += math.sin(lt * 2.2 + ph) * 18
        x += math.cos(lt * 1.6 + ph) * 10
    elif anim == "left":   # fliegt von rechts nach links
        x += 700 * (1 - lt / max(dur, 0.1)) - 350
        sc = 1
    elif anim == "right":
        x += -700 * (1 - lt / max(dur, 0.1)) + 350
        sc = 1
    elif anim == "sink":
        y += lt * 90
    elif anim == "rise":
        y -= lt * 110
    elif anim == "fall":
        y += min(1, lt / max(dur, 0.1)) ** 2 * 900
        sc = 1
    elif anim == "shake":
        x += math.sin(lt * 55) * 14 * max(0, 1 - lt / 1.5)
        y += math.cos(lt * 47) * 10 * max(0, 1 - lt / 1.5)
    elif anim == "pulse":
        sc *= 1 + 0.06 * math.sin(lt * 9)
    elif anim == "shrink":
        sc *= 1 - 0.65 * ease_out(lt / max(dur, 0.1))
    elif anim == "grow":
        sc *= 0.7 + 0.5 * ease_out(lt / max(dur, 0.1))
    return x, y, sc


def add_host(beats, raw, tmp, world, total, script, fps=15):
    """Moderator Nick: Beats mit "host": true zeigen Nick, der den Text in die Kamera spricht.

    Rendert nur diese Bilder (gleiche Nummern wie die Welt-Bilder) und gibt einen Ordner zurück,
    in dem Welt- und Nick-Bilder gemischt liegen. Ohne Host-Beats: unverändert raw.
    """
    hb = [i for i, b in enumerate(beats) if b.get("host") and b.get("words")]
    if not hb:
        return raw
    import lipsync
    n = int(round((total + 0.2) * fps))
    mouth = [None] * n
    for i in hb:
        b = beats[i]
        end = beats[i + 1]["start"] if i + 1 < len(beats) else total + 0.2
        i0, i1 = int(b["start"] * fps), min(n, int(end * fps))
        fr = lipsync.build(b["audio"], SR, b["words"], b["times"], fps, (i1 - i0) / fps)
        skip = int(2.2 * fps) if (script.get("hook") and script.get("hook_shot")) else 0  # Hook-Bild bleibt Welt
        for k in range(i1 - i0):
            if i0 + k >= skip:
                mouth[i0 + k] = fr[k] if k < len(fr) else {}
    (tmp / "mouth.json").write_text(json.dumps(mouth))
    hw, hh = script.get("host_res", [810, 1440])   # Nick schärfer als die Welt (540x960)
    hdir = tmp / (f"frames_host_{hw}" if hw != 540 else "frames_host")
    hdir.mkdir(exist_ok=True)
    subprocess.run([sys.executable, str(ROOT / "blender" / "host_clip.py"), world, str(tmp / "mouth.json"),
                    str(fps), str(hdir), str(script.get("host_samples", 16)), str(hw), str(hh)], check=True)
    # Nick wird höher aufgelöst gerendert (Gesichtsdetails); Welt-Bilder auf dieselbe Größe bringen
    mix = tmp / "frames_mix"
    if mix.exists():
        shutil.rmtree(mix)
    mix.mkdir()
    for f in sorted(raw.glob("*.jpg")):
        h = hdir / f.name
        if h.exists():
            os.symlink(h, mix / f.name)
        else:
            im = Image.open(f)
            if im.size != (hw, hh):
                im = im.resize((hw, hh), Image.LANCZOS)
            im.save(mix / f.name, quality=94)
    return mix


def render(script, out_path):
    seed = int(hashlib.md5(script["id"].encode()).hexdigest(), 16) % 10_000
    tmp = OUT_DIR / f"_tmp_{script['id']}{os.environ.get('TMP_SUFFIX', '')}"   # TMP_SUFFIX: eigener Arbeitsordner (z. B. andere Stimme)
    tmp.mkdir(parents=True, exist_ok=True)
    beats, total = build_timeline(script, tmp)
    if script.get("hook"):
        beats[0]["hook_boom"] = True   # Knall + Wackeln in Sekunde 0 (ohne weißen Blitz: 1. Bild = Vorschaubild)
    print(f"[{script['id']}] Dauer {total:.1f}s, {len(beats)} Beats", file=sys.stderr)
    wav = tmp / "mix.wav"
    build_audio(beats, total, seed, wav)

    header = script.get("header")          # z. B. "WÜRDEST DU DAS ÜBERLEBEN?"
    part = script.get("part")
    hook = script.get("hook")              # großer Text in Sekunde 0
    cards = script.get("cards", {})        # name -> [3 Texte]
    hook_emoji = script.get("hook_emoji") or first_actor(script)
    caps = []
    for b in beats:
        if b.get("words"):
            for c in chunk_words(b["words"], b["times"]):
                c["beat"] = b
                caps.append(c)

    world = script.get("world")            # z. B. "kitchen.html" -> 3D-Welt als Hintergrund
    frames3d = None
    if world:
        tl = []
        for i, b in enumerate(beats):
            end = beats[i + 1]["start"] if i + 1 < len(beats) else total + 1
            tl.append({"start": round(b["start"], 3), "end": round(end, 3), "shot": b.get("shot", "wide"),
                       "ev": b.get("ev", {}), "w": b.get("w", {})})
        if script.get("hook") and script.get("hook_shot"):
            # Vorschaubild/Hook: eigene Einstellung (z. B. das Feuer), danach Beat 0
            tl[0]["start"] = 2.2
            tl.insert(0, {"start": 0, "end": 2.2, "shot": script["hook_shot"], "ev": script.get("hook_ev", {}),
                          "w": script.get("hook_w", {})})
        (tmp / "tl.json").write_text(json.dumps(tl))
        frames3d = tmp / "frames3d"
        if frames3d.exists():
            for f in frames3d.glob("*.jpg"):
                f.unlink()
        if world.startswith("blender:"):
            # Fotorealistisch: Blender/Cycles mit 15 Bildern/s in 540x960, dann auf 30 Bilder/s
            # interpoliert und auf 1080x1920 hochskaliert. Zwischenstand bleibt erhalten (Fortsetzen möglich).
            raw = tmp / "frames_bl"
            raw.mkdir(exist_ok=True)
            subprocess.run([sys.executable, str(ROOT / "blender" / "render_world.py"), world.split(":", 1)[1],
                            str(tmp / "tl.json"), "15", f"{total + 0.2:.3f}", str(raw),
                            str(script.get("samples", 16))], check=True)
            frames3d.mkdir(exist_ok=True)
            raw = add_host(beats, raw, tmp, world.split(":", 1)[1], total, script)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15", "-i", str(raw / "%05d.jpg"),
                            "-vf", "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=fdiff,"
                                   "scale=1080:1920:flags=lanczos,unsharp=5:5:0.6",
                            "-q:v", "2", "-start_number", "0", str(frames3d / "%05d.jpg")], check=True)
        else:
            subprocess.run(["node", str(ROOT / "world" / "shoot.js"), world, str(tmp / "tl.json"), str(FPS),
                            f"{total:.3f}", str(frames3d)], check=True)

    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "21",
         "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-shortest",
         "-movflags", "+faststart", str(out_path)], stdin=subprocess.PIPE)
    rng = np.random.default_rng(seed)
    nframes = int(total * FPS)
    cap_f = font(FONT_BOLD, 92)
    bi = 0
    for fi in range(nframes):
        t = fi / FPS
        while bi + 1 < len(beats) and t >= beats[bi + 1]["start"]:
            bi += 1
        b = beats[bi]
        lt = t - b["start"]
        dur = b["vis_end"] - b["start"]
        card_set = b.get("cards")
        quiz = card_set is not None or b.get("countdown")
        # --- Kamera: Zoom-Punch bei jedem Schnitt + langsamer Push + Wackeln
        zoom = 1.0 + 0.07 * (1 - ease_out(lt / 0.35)) + 0.04 * clamp01(lt / max(dur, 0.1))
        shake = 0.0
        if b.get("boom"):
            shake = 26 * max(0, 1 - lt / 0.45)
        elif b.get("hook_boom") and t < 0.5:
            shake = 22 * max(0, 1 - t / 0.5)
        sx = rng.uniform(-shake, shake)
        sy = rng.uniform(-shake, shake)
        cw, ch = int(W / zoom * 1.0), int(H / zoom * 1.0)
        cx = (SW - cw) / 2 + sx + b.get("pan", 0) * clamp01(lt / max(dur, 0.1))
        cy = (SH - ch) / 2 + sy
        cx = int(np.clip(cx, 0, SW - cw))
        cy = int(np.clip(cy, 0, SH - ch))
        if frames3d is not None:
            fp = frames3d / f"{min(fi, nframes - 1):05d}.jpg"
            img = Image.open(fp).convert("RGB")
            z3 = 1.0 + 0.05 * (1 - ease_out(lt / 0.35))          # kleiner Zoom-Punch beim Schnitt
            cw3, ch3 = int(W / z3), int(H / z3)
            x3, y3 = (W - cw3) // 2, (H - ch3) // 2
            img = img.crop((x3, y3, x3 + cw3, y3 + ch3)).resize((W, H), Image.BILINEAR)
            if quiz and not (hook and t < 2.2):
                img = Image.fromarray((np.asarray(img) * 0.45).astype(np.uint8))
            frame = img.convert("RGBA")
        else:
            scene = scene_np(b.get("scene", "quiz"), bool(quiz))
            crop = scene[cy:cy + ch, cx:cx + cw]
            frame = Image.fromarray(crop).resize((W, H), Image.BILINEAR).convert("RGBA")

        hook_on = bool(hook) and t < 2.2
        if frames3d is None:
            draw_particles(frame, b.get("scene", "quiz"), t, bool(quiz))
        # --- Großes Hook-Emoji (nur wenn der erste Beat keine eigenen Darsteller zeigt)
        if hook_on and (quiz or not b.get("actors")) and hook_emoji and frames3d is None:
            hs = 1 + 0.05 * math.sin(t * 8)
            gcol = (255, 90, 40) if b.get("scene") == "danger" else (255, 220, 120)
            paste_center(frame, glow_sprite(420, gcol), W // 2 - 20, 1150, hs)
            paste_center(frame, emoji_sized(hook_emoji, 520), W // 2 - 20, 1130, hs * (0.88 + 0.12 * spring(t / 0.35)))
        # --- Darsteller
        if not quiz and (frames3d is None or b.get("actors3d")):
            for ai, a in enumerate(b.get("actors", [])):
                ch_, x, y, size = a[0], a[1], a[2], int(a[3] * 1.15)
                anim = a[4] if len(a) > 4 else "pop"
                x2, y2, sc = actor_state(anim, x, y, size, lt - ai * 0.08, dur, ai + bi)
                if ai == 0 and sc > 0.05:
                    gcol = (255, 90, 40) if b.get("scene") == "danger" else (255, 225, 150)
                    paste_center(frame, glow_sprite(max(120, int(size * 0.95)), gcol), x2, y2,
                                 min(1.0, sc) * (1 + 0.06 * math.sin(t * 5)))
                # Fallen/Shrink am Ende des Beats
                sc *= 1 - 0.25 * clamp01((lt - (dur - 0.12)) / 0.12)
                if sc > 0.02:
                    q = max(40, int(size * sc / 8) * 8)
                    paste_center(frame, emoji_sized(ch_, q), x2, y2)

        # --- Große Zahl / Wort
        if b.get("big"):
            s = 1 + 0.8 * (1 - ease_out(lt / 0.16))
            col = tuple(b.get("big_color", YELLOW))
            paste_center(frame, big_sprite(b["big"], b.get("big_size", 190), col), W // 2 - 20, b.get("big_y", 560), s,
                         clamp01(lt / 0.06))
            if b.get("sub"):
                paste_center(frame, big_sprite(b["sub"], 66, WHITE), W // 2 - 20, b.get("big_y", 560) + 150,
                             spring((lt - 0.15) / 0.4))

        # --- Etikett (z. B. "SEKUNDE 1", "AUFLÖSUNG TEIL 1")
        if b.get("tag") and not hook_on:
            paste_center(frame, pill(b["tag"], 50, tuple(b.get("tag_bg", YELLOW))), W // 2 - 20, 400,
                         spring(lt / 0.4))

        # --- Karten
        if card_set is not None and not hook_on:
            texts = cards[card_set]
            n_in = b.get("card_in", 3)
            correct = b.get("correct")
            for k in range(3):
                if k >= n_in:
                    continue
                state = "normal"
                if b.get("reveal"):
                    if lt > 0.9:
                        state = "right" if k == correct else "wrong"
                elif b.get("cta"):
                    state = "normal"
                ent = 1.0 if (k < n_in - 1 or b.get("card_in") is None) else spring(lt / 0.4)
                if hook and bi == 0:
                    ent = clamp01(spring((t - 2.2 - k * 0.12) / 0.4))
                cy0 = 640 + k * 210
                sc = 1.0
                if state == "right":
                    sc = 1 + 0.08 * spring((lt - 0.9) / 0.4) - 0.08 * clamp01((lt - 1.3) / 0.3) + 0.04
                paste_center(frame, card_sprite("ABC"[k], texts[k], k, state), W // 2 - 20,
                             cy0, sc * (0.6 + 0.4 * ent) if ent < 1 else sc, clamp01(ent * 1.5))
        if b.get("countdown"):
            k = int(lt)
            num = str(COUNTDOWN - min(k, COUNTDOWN - 1))
            frac = lt - k
            ring = Image.new("RGBA", (360, 360), (0, 0, 0, 0))
            d = ImageDraw.Draw(ring)
            d.ellipse((20, 20, 340, 340), fill=(0, 0, 0, 170))
            d.arc((20, 20, 340, 340), -90, -90 + 360 * (1 - lt / COUNTDOWN), fill=YELLOW, width=22)
            frame.alpha_composite(ring, (W // 2 - 20 - 180, 1330))
            paste_center(frame, big_sprite(num, 200, WHITE), W // 2 - 20, 1510, 1 + 0.35 * (1 - ease_out(frac / 0.25)))
            paste_center(frame, big_sprite("Was machst du?", 64, YELLOW), W // 2 - 20, 1760)

        # --- Kopfzeile (Serie + Teil)
        hook_t = 2.2
        if hook and t < hook_t:
            a = 1 - clamp01((t - (hook_t - 0.25)) / 0.25)
            band = hook_band()
            paste_center(frame, band, W // 2, 300 + band.height // 2 - 60, 1.0, a)
            yy = 360
            for li, ln in enumerate(hook):
                last = li == len(hook) - 1
                col = YELLOW if last else WHITE
                punch = 1 + (0.10 if last else 0.06) * (1 - ease_out(clamp01((t - li * 0.12) / 0.3)))
                wob = 1 + 0.03 * math.sin(t * 6 + li)
                base = 112 if not last else 136
                fsz = int(min(base, base * 780 / max(1, font(FONT_BOLD, base).getlength(ln))))
                paste_center(frame, big_sprite(ln, fsz, col), W // 2 - 20,
                             yy, punch * wob, a)
                yy += 140
        elif header:
            paste_center(frame, pill(header + (f"  ·  TEIL {part}" if part else ""), 40, (255, 255, 255)),
                         W // 2 - 20, 300)

        # --- Untertitel
        if not b.get("countdown") and not b.get("no_caps"):
            cur = None
            for c in caps:
                if c["beat"] is b and c["start"] - 0.05 <= t <= max(c["end"] + 0.25, c["start"]):
                    cur = c
            if cur is None:  # letzten Chunk des Beats stehen lassen
                own = [c for c in caps if c["beat"] is b and c["start"] <= t]
                cur = own[-1] if own else None
            if cur is not None:
                words = [b["words"][i] for i in cur["idx"]]
                lines = wrap_words(words, cap_f, 860)
                y = (CAP_Y if not card_set else 1420) - (len(lines) - 1) * 55
                wi = 0
                pop_s = 1 + 0.12 * (1 - ease_out((t - cur["start"]) / 0.12))
                for ln in lines:
                    widths = [cap_f.getlength(w + " ") for w in ln]
                    x = CAP_X - sum(widths) / 2
                    for w, ww in zip(ln, widths):
                        gi = cur["idx"][wi]
                        ws, we = b["times"][gi]
                        active = ws - 0.03 <= t
                        hot = bool(re.search(r"\d", w)) or w.strip(".,!?:;").lower() in [h.strip(".,!?:;") for h in b.get("hot", [])]
                        col = YELLOW if (active and (hot or (ws <= t < we + 0.1))) else WHITE
                        if hot and active:
                            col = (255, 90, 70) if b.get("hot_red") else YELLOW
                        spr = big_sprite(w, 92, col)
                        paste_center(frame, spr, x + ww / 2, y, pop_s if ws <= t < we else 1.0)
                        x += ww
                        wi += 1
                    y += 112

        # --- Fortschrittsbalken
        arr = np.asarray(frame.convert("RGB")).copy()
        # --- Flash
        if b.get("boom") and lt < 0.2:
            a = (1 - lt / 0.2) * 0.85
            arr = (arr * (1 - a) + 255 * a).astype(np.uint8)
        # --- Farb-Glitch beim Schnitt
        if bi > 0 and lt < 0.12:
            k = int(28 * (1 - lt / 0.12)) + 4
            g = arr.copy()
            g[..., 0] = np.roll(arr[..., 0], k, axis=1)
            g[..., 2] = np.roll(arr[..., 2], -k, axis=1)
            for _ in range(5):
                y0 = int(rng.uniform(0, H - 80))
                hgt = int(rng.uniform(20, 90))
                g[y0:y0 + hgt] = np.roll(g[y0:y0 + hgt], int(rng.uniform(-60, 60)), axis=1)
            arr = g
        arr[H - 12:, : int(W * t / total)] = YELLOW
        proc.stdin.write(arr.tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode:
        raise SystemExit("ffmpeg fehlgeschlagen")
    return total


def main():
    sid = sys.argv[1]
    data = json.loads(DATA.read_text())
    script = next(s for s in data if s["id"] == sid)
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT_DIR / f"{sid}.mp4"
    total = render(script, out)
    print(f"{out} ({total:.1f}s)")


if __name__ == "__main__":
    main()
