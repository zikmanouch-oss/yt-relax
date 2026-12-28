"""Musique « 432 Hz / 528 Hz / 396 Hz » : vrai piano feutré + nappe d'ensemble, composée par morceaux.

28/12/2026 : réécriture. L'ancienne version (3 sinusoïdes par note, une seule grille d'accords en boucle)
sonnait synthétique et toutes les vidéos se ressemblaient.

- Piano : enregistrements d'un Yamaha C5 (Salamander Grand Piano, Alexander Holm, CC BY 3.0, assets/piano/),
  3 nuances très douces, réaccordés pour que la tonique soit EXACTEMENT f0, attaque et aigus adoucis (feutre).
- Nappe : son d'ensemble calculé (spectre élargi à phases aléatoires, boucle sans raccord audible).
- Écriture : la nuit est une suite de morceaux de 5 à 8 min, chacun avec son mode, son tempo, sa mesure, son
  accompagnement, ses deux thèmes et une forme (introduction, thème, variation, milieu, retour, sortie).
  Accords enrichis, voix conduites au plus proche, phrasé et toucher irréguliers comme chez un pianiste.
- La nuit se dépouille : au fil des 2 h 30 premières, moins de notes, toucher plus léger, puis ça reste ainsi.
- Bourdon discret sur f0/4 avec un léger battement binaural (« beat » Hz entre les deux oreilles).
Rendu par blocs à partir du temps absolu : aucune coupure sur 8 h.
"""
from __future__ import annotations

import bisect
import itertools
import math
import random
import re
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import signal

SR = 44100
CHUNK_S = 20
PIANO = Path(__file__).resolve().parent.parent / "assets" / "piano"
LAYERS = (3, 5, 8)
NAMES = ["C", "Cs", "D", "Ds", "E", "F", "Fs", "G", "Gs", "A", "As", "B"]

# ---------------------------------------------------------------- harmonie (demi-tons au-dessus de la tonique)
# accord = (basse, notes)
CHORDS = {
    "I": (0, (0, 4, 7, 2)), "I6": (0, (0, 4, 7, 9)), "Imaj": (0, (4, 7, 11)), "I/3": (4, (0, 7, 2)),
    "ii": (2, (2, 5, 9, 0)), "iii": (4, (4, 7, 11, 2)), "IV": (5, (5, 9, 0, 4)), "IV9": (5, (5, 9, 0, 7)),
    "V": (7, (7, 11, 2)), "Vs": (7, (7, 0, 2, 5)), "V/7": (11, (7, 2, 11)), "vi": (9, (9, 0, 4, 7)),
    "vi9": (9, (4, 7, 11, 0)), "II/1": (0, (2, 6, 9)),
    "i": (0, (0, 3, 7, 2)), "i7": (0, (3, 7, 10)), "III": (3, (3, 7, 10, 2)), "iv": (5, (5, 8, 0, 3)),
    "v": (7, (7, 10, 2, 5)), "VI": (8, (8, 0, 3, 7)), "VII": (10, (10, 2, 5, 0)), "i/3": (3, (0, 7, 2)),
    "IVd": (5, (5, 9, 0, 3)),
}
MODES = {
    "major": dict(weight=5, scale=(0, 2, 4, 7, 9, 11), progs=[
        ["I", "IV9", "vi9", "Vs"], ["I", "iii", "IV", "I/3"], ["vi", "IV", "I", "Vs"], ["IV", "I/3", "ii", "Vs"],
        ["I", "V/7", "vi", "IV9"], ["Imaj", "vi9", "ii", "Vs"], ["IV", "iii", "ii", "I6"], ["I6", "ii", "I/3", "IV9"]]),
    "minor": dict(weight=3, scale=(0, 2, 3, 5, 7, 10), progs=[
        ["i", "VI", "III", "VII"], ["i", "iv", "VI", "v"], ["i", "VII", "VI", "VII"], ["VI", "VII", "i", "i7"],
        ["i", "III", "iv", "VI"], ["i7", "v", "VI", "i/3"]]),
    "dorian": dict(weight=1, scale=(0, 2, 3, 5, 7, 9, 10), progs=[
        ["i", "IVd", "i7", "IVd"], ["i", "VII", "IVd", "i"], ["III", "IVd", "i", "v"]]),
    "lydian": dict(weight=1, scale=(0, 2, 4, 7, 9, 11), progs=[
        ["I", "II/1", "I", "vi9"], ["Imaj", "II/1", "iii", "I6"]]),
}
RHYTHMS = {   # début des notes d'un motif, en temps, sur la durée d'un accord (2 mesures)
    4: [(0, 3), (0, 2, 4), (0, 1.5, 4), (1, 2, 4), (0, 4, 6), (0, 1, 2, 4), (0, 2, 3, 6), (1, 4), (0, 2.5, 4, 5)],
    3: [(0, 3), (0, 2, 3), (0, 1, 3), (1, 3, 5), (0, 2, 3, 5), (0, 1.5, 3), (1, 2, 3)],
}
FORMS = [   # (thème ou None, accompagnement présent)
    [None, "A", "A", "B", "A", None], [None, "A", "A", "B", "B", "A", None, "A"],
    [None, "A", "B", None, "A", "B", "A"], ["A", "A", None, "B", "A", None], [None, "A", "A", None, "B", "A", "A", None],
]
TEXTURES = ("roll", "rise", "sway", "sparse", "wave")


@dataclass
class Note:
    start: float
    semi: int            # demi-tons au-dessus de f0
    vel: float           # 0 à 1
    end: float           # lever de la pédale (s)
    pan: float = 0.0     # -1 à 1


@dataclass
class Pad:
    start: float
    end: float
    semis: tuple
    gain: float


def _smooth(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _window(f0: float, lo: float, hi: float) -> range:
    return range(math.ceil(12 * math.log2(lo / f0)), math.floor(12 * math.log2(hi / f0)) + 1)


def _voicing(pcs: tuple, prev: tuple | None, win: range) -> tuple:
    """Position de l'accord la plus proche de la précédente, sans frottement dans le grave."""
    centre = (win[0] + win[-1]) / 2
    best, best_cost = None, 1e9
    choices = [[s for s in win if s % 12 == p % 12] for p in pcs]
    for combo in itertools.product(*choices):
        v = tuple(sorted(combo))
        gaps = [b - a for a, b in zip(v, v[1:])]
        if min(gaps) < 2 or gaps[0] < 3 or v[-1] - v[0] > 17:
            continue
        cost = 0.35 * sum(abs(s - centre) for s in v)
        if prev:
            cost += sum(min(abs(s - q) for q in prev) for s in v)
        if cost < best_cost:
            best, best_cost = v, cost
    return best or tuple(sorted(c[0] for c in choices if c))


class _Composer:
    def __init__(self, seconds: float, f0: float, rng: random.Random):
        self.T, self.f0, self.rng = seconds, f0, rng
        self.notes: list[Note] = []
        self.pads: list[Pad] = []
        self.mid = _window(f0, 150, 420)
        self.top = _window(f0, 300, 880)
        self.low = _window(f0, 52, 128)
        self.prev = None

    def calm(self, t: float) -> float:
        """1 au début de la nuit, 0,55 après 2 h 30."""
        return 1 - 0.45 * _smooth((t - 1200) / 7800)

    def add(self, t: float, semi: int, vel: float, end: float, pan: float = 0.0) -> None:
        r = self.rng
        self.notes.append(Note(max(0.0, t + r.gauss(0, 0.012)), semi, min(1.0, max(0.05, vel * r.uniform(0.9, 1.08))),
                               max(end, t + 0.6), pan))

    # ---------------------------------------------------------------- mélodie
    def motif(self, meter: int) -> list:
        """[(début en temps, pas dans l'échelle depuis la note de départ)] : peu de notes, mouvement conjoint."""
        r, pos, out = self.rng, 0, []
        for b in r.choice(RHYTHMS[meter]):
            out.append((b, pos))
            pos += r.choice([1, 1, -1, -1, 2, -2, 0, 3])
        return out

    def theme(self, mode: str, meter: int) -> dict:
        r = self.rng
        a, b = self.motif(meter), self.motif(meter)
        return {"prog": r.choice(MODES[mode]["progs"]), "cells": [a, a, b, None], "start": r.uniform(0.35, 0.7),
                "shift": [0, r.choice([-1, 0, 1]), r.choice([1, 2, -1]), 0]}

    def melody(self, th: dict, k: int, t0: float, beat: float, length: float, chord: tuple, voic: tuple, scale: tuple,
               vary: bool, vel: float) -> None:
        r = self.rng
        cell = th["cells"][k]
        tones = {p % 12 for p in chord}
        ok = [s for s in self.top if s % 12 in scale and s % 12 in tones | {p for p in scale if (p - 1) % 12 not in tones}
              and all(abs(s - v) != 1 for v in voic)]          # jamais de demi-ton collé à l'accord
        strong = [s for s in ok if s % 12 in tones]
        base = ok[int(th["start"] * (len(ok) - 1))]
        if cell is None:      # fin de phrase : une note tenue, parfois précédée d'une approche
            target = min(strong, key=lambda s: abs(s - base) + 2 * (s % 12 not in (0, 3, 4, 7)))
            if r.random() < 0.5:
                near = [s for s in ok if 0 < abs(s - target) <= 4]
                if near:
                    self.add(t0, r.choice(near), vel * 0.8, t0 + length, 0.12)
                    self.add(t0 + 2 * beat, target, vel * 0.85, t0 + length + 1.5, 0.12)
                    return
            self.add(t0 + (beat if r.random() < 0.4 else 0), target, vel * 0.9, t0 + length + 1.5, 0.12)
            return
        events = list(cell)
        if vary and len(events) > 2 and r.random() < 0.5:
            events.pop(r.randrange(1, len(events)))
        i0 = min(range(len(ok)), key=lambda j: abs(ok[j] - base)) + th["shift"][k] + (r.choice([0, 0, 1]) if vary else 0)
        n = len(events)
        for j, (b, step) in enumerate(events):
            if j and r.random() > self.calm(t0) + 0.08:
                continue
            s = ok[min(len(ok) - 1, max(0, i0 + step))]
            nxt = events[j + 1][0] if j + 1 < n else 2 * 4
            if (b == int(b) and b % 2 == 0 and nxt - b >= 2) or j == n - 1:      # note longue : note de l'accord
                s = min(strong, key=lambda q: abs(q - s))
            shape = 0.86 + 0.14 * math.sin(math.pi * (j + 1) / (n + 1))
            self.add(t0 + b * beat, s, vel * shape, t0 + length + 0.4, 0.12)

    # ---------------------------------------------------------------- accompagnement
    def accomp(self, tex: str, t0: float, beat: float, meter: int, length: float, bass: int, voic: tuple,
               vel: float, busy: bool) -> None:
        r, end = self.rng, t0 + length + 0.25
        thin = self.calm(t0)
        self.add(t0, bass, vel * 0.85, end + 0.3, -0.15)
        v = list(voic)
        if tex == "sparse":
            for j, s in enumerate(v[-3:]):
                self.add(t0 + 0.07 * j + (beat if busy else 0), s, vel * 0.62, end, -0.1)
            return
        if tex == "roll":         # accord égrené puis tenu
            seq = [(1 + j, s) for j, s in enumerate(v[:3])]
        elif tex == "rise":       # arpège large qui monte
            seq = [(0.5 + 0.5 * j, s) for j, s in enumerate([bass + 12] + v)] + ([] if busy else [(meter + 1, v[-1])])
        elif tex == "sway":       # balancement deux notes
            seq = [(b, v[(b * 2) % len(v)]) for b in range(1, 2 * meter, 2 if busy else 1)]
        else:                     # wave : monte puis redescend
            up = v + v[-2:0:-1]
            seq = [(1 + j, s) for j, s in enumerate(up[:2 * meter - 1])]
        for j, (b, s) in enumerate(seq):
            if b * beat >= length or (j and r.random() > thin + 0.05):
                continue
            self.add(t0 + b * beat, s, vel * (0.62 - 0.04 * min(j, 4)), end, -0.1 + 0.06 * j)

    # ---------------------------------------------------------------- morceaux
    def piece(self, t: float, first: bool, last_mode: str | None) -> tuple[float, str]:
        r = self.rng
        modes = [m for m in MODES if m != last_mode or m == "major"]
        mode = r.choices(modes, [MODES[m]["weight"] for m in modes])[0]
        meter = r.choice([4, 4, 3])
        beat = 60 / (r.uniform(46, 56) if meter == 4 else r.uniform(50, 62))
        scale = MODES[mode]["scale"]
        themes = {"A": self.theme(mode, meter), "B": self.theme(mode, meter)}
        tex = r.choice(TEXTURES)
        tex2 = r.choice([x for x in TEXTURES if x != tex])
        form = r.choice([f for f in FORMS if f[0]] if first else FORMS)   # la vidéo s'ouvre sur un thème
        seen: dict = {}
        for n, part in enumerate(form):
            th = themes[part or "A"]
            count = seen[part] = seen.get(part, 0) + 1
            for half in range(2 if part else 1):
                for k, name in enumerate(th["prog"]):
                    length = 2 * meter * beat * (1.05 if k == 3 else 1.0)      # la phrase respire à la fin
                    root, pcs = CHORDS[name]
                    voic = _voicing(pcs, self.prev, self.mid)
                    self.prev = voic
                    bass = min((s for s in self.low if s % 12 == root % 12), key=lambda s: abs(s - self.low[len(self.low) // 2]))
                    level = (0.62 if n == len(form) - 1 else 0.78) * (0.75 + 0.25 * self.calm(t))
                    self.accomp(tex2 if part == "B" else tex, t, beat, meter, length, bass, voic, level, bool(part))
                    if part:
                        self.melody(th, k, t, beat, length, pcs, voic, scale, vary=count > 1 or half == 1, vel=level + 0.12)
                    self.pads.append(Pad(t, t + length, (bass + 12, *voic[:3]), 1.0 if part else 1.15))
                    t += length
                    if t > self.T + 30:
                        return t, mode
        # respiration entre deux morceaux : nappe seule
        rest = r.uniform(6, 14)
        self.pads.append(Pad(t, t + rest, (self.low[0] + 12 + (-self.low[0]) % 12, *(self.prev or ())[:2]), 0.8))
        return t + rest, mode

    def run(self) -> None:
        t, mode, first = 0.4, None, True
        while t < self.T:
            t, mode = self.piece(t, first, mode)
            first = False
        self.notes = sorted((n for n in self.notes if n.start < self.T), key=lambda n: n.start)


# ---------------------------------------------------------------- sons
@lru_cache(maxsize=None)
def _bank() -> dict:
    """{(nuance, midi): (son stéréo à 48 kHz, fréquence mesurée)}"""
    out = {}
    for p in sorted(PIANO.glob("*.ogg")):
        m = re.fullmatch(r"([A-G]s?)(\d)_v(\d+)", p.stem)
        midi = 12 * (int(m[2]) + 1) + NAMES.index(m[1])
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "2", "-ar", "48000", "-"],
                             check=True, capture_output=True).stdout
        a = np.frombuffer(raw, np.float32).reshape(-1, 2)
        start = max(0, int(np.argmax(np.abs(a).max(axis=1) > 0.04 * np.abs(a).max())) - 240)
        a = a[start:start + 13 * 48000]
        # hauteur réelle de l'enregistrement (piano accordé « étiré ») → corrigée à la lecture
        f = 440 * 2 ** ((midi - 69) / 12)
        x = a.mean(axis=1)[4800:4800 + 3 * 48000]
        spec, fr = np.abs(np.fft.rfft(x * np.hanning(len(x)), 1 << 20)), np.fft.rfftfreq(1 << 20, 1 / 48000)
        band = (fr > f * 0.985) & (fr < f * 1.015)
        out[int(m[3]), midi] = (a, float(fr[band][spec[band].argmax()]))
    if len(out) < 40:
        raise RuntimeError(f"Banque de piano incomplète : {len(out)} fichiers dans {PIANO}")
    return out


class Piano:
    def __init__(self, f0: float):
        self.f0, self.cache = f0, {}

    def note(self, semi: int, layer: int) -> np.ndarray:
        if (semi, layer) in self.cache:
            return self.cache[semi, layer]
        f = self.f0 * 2 ** (semi / 12)
        midi = 69 + 12 * math.log2(f / 440)
        src = min((k for k in _bank() if k[0] == layer), key=lambda k: abs(k[1] - midi))
        a, real = _bank()[src]
        n = int(round(len(a) * (SR / 48000) * real / f))
        y = signal.resample(np.vstack([a, np.zeros((2400, 2), np.float32)]), int(round(n * (len(a) + 2400) / len(a))), axis=0)[:n]
        # feutre : aigus adoucis (moins dans le médium), petit coup de marteau estompé
        sos = signal.butter(1, min(4800, max(1900, 7.0 * f)), "low", fs=SR, output="sos")
        y = signal.sosfilt(sos, y, axis=0)
        sos = signal.butter(2, max(28, 0.55 * f), "high", fs=SR, output="sos")       # bruit de mécanique grave
        y = signal.sosfilt(sos, y, axis=0)
        t = np.arange(n) / SR
        y *= (np.clip(t / 0.018, 0, 1) ** 1.5 * np.clip((n / SR - t) / 1.5, 0, 1))[:, None]
        mid = y.mean(axis=1, keepdims=True)
        y = mid + (y - mid) * (0.35 if f < 200 else 0.5)        # grave au centre
        rms = float(np.sqrt((y[:SR] ** 2).mean())) + 1e-9
        # même volume perçu d'une touche à l'autre ; l'aigu un peu plus discret
        y *= 0.05 * min(1.25, max(0.6, (330 / f) ** 0.35)) / rms
        self.cache[semi, layer] = y.astype(np.float32)
        return self.cache[semi, layer]


class PadBank:
    """Nappe d'ensemble : harmoniques élargies à phases aléatoires, bouclées sans raccord (boucle de 24 s)."""
    N = 1 << 20

    def __init__(self, f0: float, seed: int):
        self.f0, self.rng, self.cache = f0, np.random.default_rng(seed + 7), {}

    def tone(self, semi: int) -> np.ndarray:
        if semi not in self.cache:
            f, fr = self.f0 * 2 ** (semi / 12), np.fft.rfftfreq(self.N, 1 / SR)
            amp = np.zeros_like(fr)
            for h in range(1, 13):
                fh = f * h
                if fh > 2600:
                    break
                bw = fh * 0.006 + 0.25                 # ± 10 cents : effet d'ensemble
                amp += (1 / h ** 1.7) * np.exp(-0.5 * ((fr - fh) / bw) ** 2) / math.sqrt(bw)
            y = np.stack([np.fft.irfft(amp * np.exp(2j * np.pi * self.rng.random(len(fr))), self.N) for _ in range(2)], 1)
            y = 0.62 * y + 0.38 * y[:, ::-1]
            y *= 0.05 * min(1.2, (220 / f) ** 0.4) / np.sqrt((y ** 2).mean())
            self.cache[semi] = y.astype(np.float32)
        return self.cache[semi]


def _impulse(rng: np.random.Generator, seconds: float = 4.6) -> np.ndarray:
    """Grande salle douce : le grave dure ~3,8 s, l'aigu s'éteint vite ; gauche et droite décorrélées."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    edges = [(60, 400, 3.8, 1.0), (400, 1200, 3.1, 0.8), (1200, 3000, 1.9, 0.4), (3000, 7000, 0.9, 0.12)]
    for ch in range(2):
        for lo, hi, rt, g in edges:
            sos = signal.butter(2, (lo, hi), "band", fs=SR, output="sos")
            x = signal.sosfilt(sos, rng.standard_normal(n))
            ir[:, ch] += g * x / np.sqrt((x ** 2).mean()) * 10 ** (-3 * t / rt)
    ir *= np.clip(t / 0.02, 0, 1)[:, None]
    ir = np.vstack([np.zeros((int(0.028 * SR), 2)), ir])
    return ir / np.sqrt((ir ** 2).sum(axis=0))


class Reverb:
    def __init__(self, ir: np.ndarray, block: int):
        self.L = len(ir)
        self.n = 1 << int(np.ceil(np.log2(block + self.L)))
        self.H = np.fft.rfft(ir, self.n, axis=0)
        self.tail = np.zeros((self.L - 1, 2))

    def __call__(self, x: np.ndarray) -> np.ndarray:
        m = len(x)
        y = np.fft.irfft(np.fft.rfft(x, self.n, axis=0) * self.H, self.n, axis=0)[:m + self.L - 1]
        k = min(len(self.tail), len(y))
        y[:k] += self.tail[:k]
        tail = np.zeros((self.L - 1, 2))
        tail[:len(y) - m] = y[m:]
        self.tail = tail
        return y[:m]


def render(seconds: int, out_path: str, seed: int, f0: float = 432.0, beat: float = 6.0) -> None:
    comp = _Composer(seconds, f0, random.Random(seed))
    comp.run()
    notes, pads = comp.notes, comp.pads
    nstarts, pstarts = [n.start for n in notes], [p.start for p in pads]
    piano, padbank = Piano(f0), PadBank(f0, seed)
    chunk = CHUNK_S * SR
    reverb = Reverb(_impulse(np.random.default_rng(seed)), chunk)
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-",
         "-c:a", "aac", "-b:a", "192k", out_path], stdin=subprocess.PIPE)
    total = int(seconds * SR)
    dither = np.random.default_rng(seed + 1)
    pad_fade = 3.5
    for s0 in range(0, total, chunk):
        s1 = min(total, s0 + chunk)
        n = s1 - s0
        t = np.arange(s0, s1, dtype=np.float64) / SR
        t0, t1 = s0 / SR, s1 / SR
        keys, pad = np.zeros((n, 2)), np.zeros((n, 2))
        for nt in notes[bisect.bisect_left(nstarts, t0 - 26):bisect.bisect_left(nstarts, t1)]:
            layer = LAYERS[0] if nt.vel < 0.5 else LAYERS[1] if nt.vel < 0.8 else LAYERS[2]
            y = piano.note(nt.semi, layer)
            a = int(nt.start * SR)
            i0, i1 = max(s0, a), min(s1, a + len(y))
            if i0 >= i1:
                continue
            seg = y[i0 - a:i1 - a] * (0.35 + 0.65 * nt.vel) ** 1.5
            rel = np.arange(i0, i1) / SR - nt.end
            if rel[-1] > 0:          # la pédale se relève : extinction douce
                seg = seg * np.exp(-np.maximum(rel, 0) / 0.55)[:, None]
            seg = seg * np.array([1 - 0.5 * nt.pan, 1 + 0.5 * nt.pan])
            keys[i0 - s0:i1 - s0] += seg
        for p in pads[max(0, bisect.bisect_left(pstarts, t0 - 40)):bisect.bisect_left(pstarts, t1 + pad_fade)]:
            a, b = p.start - pad_fade / 2, p.end + pad_fade / 2
            if b <= t0 or a >= t1:
                continue
            env = np.sin(np.clip((t - a) / pad_fade, 0, 1) * np.pi / 2) * np.sin(np.clip((b - t) / pad_fade, 0, 1) * np.pi / 2)
            idx = np.arange(s0, s1) % PadBank.N
            for s in dict.fromkeys(p.semis):
                pad += padbank.tone(s)[idx] * (p.gain * env)[:, None]
        swell = 0.8 + 0.2 * np.sin(2 * np.pi * t / 83.0)
        drone = np.stack([np.sin(2 * np.pi * f0 / 4 * t), np.sin(2 * np.pi * (f0 / 4 + beat) * t)], 1) * swell[:, None]
        out = 1.55 * keys + 0.25 * pad + 0.018 * drone + 0.62 * reverb(1.0 * keys + 0.12 * pad)
        out *= (np.clip(t / 0.8, 0, 1) * np.clip((seconds - t) / 15, 0, 1))[:, None]
        out *= LEVEL
        out = np.where(np.abs(out) > 0.6, np.sign(out) * (0.6 + 0.3 * np.tanh((np.abs(out) - 0.6) / 0.3)), out)
        out = out * 32767 + dither.random((n, 2)) - dither.random((n, 2))      # évite le grain dans les fins de notes
        enc.stdin.write(np.clip(np.round(out), -32768, 32767).astype("<i2").tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("Encodage audio échoué")


LEVEL = 0.56       # ≈ −21 LUFS, crête sous −6 dB : grande marge, aucune note qui surprend
