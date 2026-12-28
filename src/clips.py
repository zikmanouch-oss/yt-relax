"""Tri des clips vidéo (28/12/2026) : on télécharge plus de plans que nécessaire et on ne garde que les bons.

Avant, 8 clips étaient pris au hasard parmi les plus populaires : route de nuit au milieu d'une forêt enneigée,
flammes brûlées, plans secoués. Pour chaque clip on mesure, sur de petites images :
- coupes internes (montage) et mouvement de caméra (conduite, travelling rapide) → écartés ;
- zones brûlées, image presque noire, flou ;
- la lumière et la couleur, pour composer un ensemble cohérent autour du meilleur plan.
"""
from __future__ import annotations

import math
import subprocess

import numpy as np

W, H, RATE = 192, 108, 4


def _grab(path: str, vf: str, w: int, h: int, seconds: float, start: float = 0.0) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start}", "-i", path, "-t", f"{seconds}", "-an",
                          "-vf", f"{vf},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def _shift(a: np.ndarray, b: np.ndarray, win: np.ndarray) -> float:
    """Déplacement global entre deux images (corrélation de phase), en pixels de la petite image."""
    fa, fb = np.fft.rfft2((a - a.mean()) * win), np.fft.rfft2((b - b.mean()) * win)
    c = fa * np.conj(fb)
    y, x = np.unravel_index(np.argmax(np.fft.irfft2(c / (np.abs(c) + 1e-6), a.shape)), a.shape)
    y, x = min(y, a.shape[0] - y), min(x, a.shape[1] - x)
    return math.hypot(y, x)


def measure(path: str, duration: float) -> dict:
    a = _grab(path, f"fps={RATE}", W, H, min(24.0, duration)).astype(np.float32)
    g = a.mean(axis=3)
    d = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2)) if len(g) > 1 else np.zeros(1)
    win = np.outer(np.hanning(H), np.hanning(W))
    pairs = range(0, len(g) - 1, max(1, len(g) // 16))
    shifts = [_shift(g[i], g[i + 1], win) for i in pairs]
    big = _grab(path, "fps=1", 1280, 720, 1.0, start=max(0.0, duration / 2 - 0.5)).astype(np.float32)[0].mean(axis=2)
    lap = np.abs(4 * big[1:-1, 1:-1] - big[:-2, 1:-1] - big[2:, 1:-1] - big[1:-1, :-2] - big[1:-1, 2:])
    hist = np.concatenate([np.histogram(a[..., c], bins=8, range=(0, 256))[0] for c in range(3)]) / a[..., 0].size
    return {
        "lum": float(g.mean()),
        "burnt": float((a.min(axis=3) > 244).mean()),
        "dark": float((g < 10).mean()),
        "sharp": float(np.percentile(lap, 98)),          # détails les plus fins (les plans de nuit restent jugés)
        "cut": bool(d.max() > 14 and d.max() > 7 * (np.median(d) + 0.3)),
        "pan": float(np.median(shifts)) if shifts else 0.0,
        "hist": hist,
    }


def score(m: dict, duration: float) -> float:
    """Plus haut = meilleur. Environ 0 à 3."""
    s = min(1.0, m["sharp"] / 28) + 0.5 * min(1.0, duration / 25)
    s -= 9 * max(0.0, m["burnt"] - 0.01) + 1.6 * max(0.0, m["dark"] - 0.55)
    s -= 0.25 * max(0.0, m["pan"] - 1.0) + max(0.0, 18 - m["lum"]) / 18 + max(0.0, m["lum"] - 150) / 60
    return s + 1


def select(clips: list[dict], keep: int, minimum: int = 4) -> list[dict]:
    """Garde les meilleurs plans qui vont ensemble (lumière et couleurs proches du meilleur)."""
    ok, rest = [], []
    for c in clips:
        try:
            m = measure(c["path"], float(c.get("duration") or 10))
        except (subprocess.CalledProcessError, ValueError, IndexError) as e:
            print(f"  clip {c['id']} illisible : {e}", flush=True)
            continue
        c["m"], c["q"] = m, score(m, float(c.get("duration") or 10))
        bad = m["cut"] or m["pan"] > 5 or m["burnt"] > 0.12 or m["dark"] > 0.93
        (rest if bad else ok).append(c)
        print(f"  clip {c['id']} : note {c['q']:.2f}{' ÉCARTÉ' if bad else ''} — lumière {m['lum']:.0f}, brûlé {m['burnt']:.1%}, "
              f"noir {m['dark']:.0%}, netteté {m['sharp']:.0f}, caméra {m['pan']:.1f}, coupe {m['cut']}", flush=True)
    if not ok:
        ok, rest = sorted(rest, key=lambda c: -c["q"])[:minimum], []
    if not ok:
        return []

    def far(a: dict, b: dict) -> float:
        return float(np.abs(a["m"]["hist"] - b["m"]["hist"]).sum()) / 2 + abs(a["m"]["lum"] - b["m"]["lum"]) / 90

    # point de départ : le plan qui a la meilleure note ET des voisins qui lui ressemblent
    def centre(c: dict) -> float:
        near = sorted(far(c, o) for o in ok if o is not c)[:max(1, keep - 1)]
        return c["q"] - 0.45 * (sum(near) / len(near) if near else 0)
    anchor = max(ok, key=centre)
    ranked = sorted(ok, key=lambda c: -(c["q"] - 0.75 * far(anchor, c)) if c is not anchor else -99)
    chosen = [c for i, c in enumerate(ranked) if i < minimum or (i < keep and far(anchor, c) < 1.5)]
    chosen += sorted(rest, key=lambda c: -c["q"])[:max(0, 3 - len(chosen))]
    print(f"Clips gardés : {[c['id'] for c in chosen]} sur {len(clips)}", flush=True)
    return chosen


def even_light(clips: list[dict], ceiling: float) -> dict:
    """{id: filtre ffmpeg} : rapproche la lumière des plans (aucun saut clair/sombre la nuit), sans dépasser « ceiling »."""
    lums = [c["m"]["lum"] for c in clips if c.get("m")]
    if not lums:
        return {}
    target = min(ceiling, float(np.median(lums)))
    out = {}
    for c in clips:
        if c.get("m"):
            x, y = max(6.0, c["m"]["lum"]) / 255, max(12.0, target) / 255
            g = min(1.3, max(0.68, math.log(x) / math.log(y)))      # eq : sortie = entrée^(1/gamma)
            if abs(g - 1) > 0.04:
                out[c["id"]] = f"eq=gamma={g:.3f}"
    return out
