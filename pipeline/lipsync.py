"""Lippen-Daten für Moderator Nick: Audio + Text -> pro Bild Viseme-Gewichte.

Lautstärke steuert die Mundöffnung, die Buchstaben des gerade gesprochenen Worts
(aus Whisper-Wortzeiten) wählen die Mundform. Ausgabe: JSON-Liste je Bild.
"""
import json
import re
import numpy as np

# Buchstabe -> Microsoft-Viseme (MPFB visemes01)
_MAP = [("sch", "sh_ch_jh_zh_16"), ("ch", "k_g_ng_20"), ("ei", "ay_11"), ("au", "aw_09"), ("eu", "oy_10"),
        ("a", "aa_02"), ("ä", "ey_eh_uh_04"), ("e", "ey_eh_uh_04"), ("i", "y_iy_ih_ix_06"), ("o", "ow_08"),
        ("ö", "ow_08"), ("u", "w_uw_07"), ("ü", "w_uw_07"), ("m", "p_b_m_21"), ("b", "p_b_m_21"),
        ("p", "p_b_m_21"), ("f", "f_v_18"), ("v", "f_v_18"), ("w", "f_v_18"), ("s", "s_z_15"), ("z", "s_z_15"),
        ("ß", "s_z_15"), ("l", "l_14"), ("r", "r_13"), ("t", "d_t_n_19"), ("d", "d_t_n_19"), ("n", "d_t_n_19"),
        ("k", "k_g_ng_20"), ("g", "k_g_ng_20"), ("h", "h_12"), ("j", "y_iy_ih_ix_06")]
CLOSED = {"p_b_m_21", "f_v_18"}


def letters_to_visemes(word):
    w, out = re.sub(r"[^a-zäöüß]", "", word.lower()), []
    i = 0
    while i < len(w):
        for k, v in _MAP:
            if w.startswith(k, i):
                out.append(v); i += len(k); break
        else:
            i += 1
    return out or ["aa_02"]


def build(audio, sr, words, times, fps, dur, offset=0.0):
    """Gibt [{viseme: gewicht}] je Bild zurück (Bild i bei Zeit i/fps)."""
    n = int(round(dur * fps))
    hop = int(sr / fps)
    env = np.array([np.sqrt(np.mean(audio[i * hop:(i + 1) * hop] ** 2) + 1e-12) if i * hop < len(audio) else 0
                    for i in range(n)])
    ref = np.percentile(env[env > 0.003], 90) if (env > 0.003).any() else 1
    open_ = np.clip(env / ref, 0, 1) ** 0.7
    frames = []
    for i in range(n):
        t = i / fps - offset
        vis = None
        for w, (a, b) in zip(words, times):
            if a <= t < b:
                seq = letters_to_visemes(w)
                vis = seq[min(len(seq) - 1, int((t - a) / max(1e-3, b - a) * len(seq)))]
                break
        d = {}
        if vis and open_[i] > 0.05:
            d[vis] = 1.0 if vis in CLOSED else float(min(1, 0.35 + open_[i]))
        frames.append(d)
    # Glätten: jedes Gewicht mit Nachbarbildern mischen (keine harten Sprünge)
    keys = sorted({k for f in frames for k in f})
    sm = []
    for i in range(n):
        d = {}
        for k in keys:
            v = 0.25 * frames[max(0, i - 1)].get(k, 0) + 0.5 * frames[i].get(k, 0) + 0.25 * frames[min(n - 1, i + 1)].get(k, 0)
            if v > 0.02:
                d[k] = round(v, 3)
        sm.append(d)
    return sm


def save(path, frames):
    json.dump(frames, open(path, "w"))
