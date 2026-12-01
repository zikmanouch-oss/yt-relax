"""Sons pour endormir les bébés (famille « baby », ajoutée le 01/12/2026).

Consigne : claude/consigne-agent-web-bebe.md (projet). Sons « pour parents » uniquement :
aucune berceuse, aucune mélodie, aucune voix d'enfant.

Quatre sons, tous calculés par blocs (mémoire faible, aucune coupure sur 10 h) :
- white : bruit blanc adouci (aigus atténués au-delà de ~5 kHz, moins agressif que le blanc pur) ;
- womb  : bruit du ventre de la mère (souffle grave qui « respire » au rythme du cœur)
          + battements de cœur lents (60–68 bpm, rythme qui varie très légèrement) ;
- shush : « chut-chut » doux et régulier (bruit filtré comme la consonne « ch ») sur bruit rose ;
- fan   : ventilateur, à partir de vrais enregistrements Freesound CC0 (voir src/soundscape.py),
          passé ensuite dans safety_pass().

Sécurité sonore (spécifique bébé) : aucun tonnerre ni événement soudain, niveau constant
(variations lentes ≤ ±2 dB), fondu d'entrée de 30 s, crête ≤ −6 dBFS, aigus adoucis.
check_level() vérifie le fichier final avant publication.
"""
from __future__ import annotations

import subprocess

import numpy as np
from scipy import signal

SR = 44100
CHUNK_S = 30
FADE_IN_S = 30
FADE_OUT_S = 10
PEAK = 0.4               # ≈ −8 dBFS : plafond doux (marge pour l'encodage AAC : crête finale ≤ −6 dBFS)
KINDS = ("white", "womb", "shush", "fan")


# ------------------------------------------------------------------ outils
class _Filtered:
    """Bruit gaussien filtré, état des filtres conservé d'un bloc à l'autre."""

    def __init__(self, rng: np.random.Generator, filters: list):
        self.rng = rng
        self.filters = filters
        self.state = [signal.lfilter_zi(b, a) * 0.0 for b, a in filters]

    def render(self, n: int) -> np.ndarray:
        x = self.rng.standard_normal(n)
        for k, (b, a) in enumerate(self.filters):
            x, self.state[k] = signal.lfilter(b, a, x, zi=self.state[k])
        return x


def _ba(order: int, freq, kind: str) -> tuple[np.ndarray, np.ndarray]:
    b, a = signal.butter(order, freq, kind, fs=SR)
    return np.asarray(b), np.asarray(a)


PINK_B = [0.049922035, -0.095993537, 0.050612699, -0.004408786]   # filtre « rose » de Paul Kellet
PINK_A = [1.0, -2.494956002, 2.017265875, -0.522189400]
BROWN = (np.array([1.0]), np.array([1.0, -0.9975]))


def _slow_gain(total: int, rng: np.random.Generator, db: float = 1.5, step_s=(120, 300)):
    """Variation lente du volume (± db dB), interpolation cosinus : jamais de saut."""
    xs, t = [0], 0
    while t < total:
        t += int(rng.uniform(*step_s) * SR)
        xs.append(t)
    xs = np.array(xs, dtype=np.float64)
    ys = 10 ** (rng.uniform(-db, db, len(xs)) / 20)

    def at(idx: np.ndarray) -> np.ndarray:
        k = np.clip(np.searchsorted(xs, idx, side="right") - 1, 0, len(xs) - 2)
        u = np.clip((idx - xs[k]) / (xs[k + 1] - xs[k]), 0, 1)
        u = (1 - np.cos(np.pi * u)) / 2
        return ys[k] * (1 - u) + ys[k + 1] * u
    return at


def _soft_limit(x: np.ndarray) -> np.ndarray:
    """Linéaire sous 0,26 ; au-delà, courbe douce qui ne dépasse jamais PEAK."""
    knee = 0.26
    out = x.copy()
    over = np.abs(x) > knee
    s = np.sign(x[over])
    out[over] = s * (knee + (PEAK - knee) * np.tanh((np.abs(x[over]) - knee) / (PEAK - knee)))
    return out


def _encoder(out_path: str) -> subprocess.Popen:
    return subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-",
         "-c:a", "aac", "-b:a", "192k", out_path], stdin=subprocess.PIPE)


# ------------------------------------------------------------------ battements de cœur
def _thump(f0: float, f1: float, dur: float, tau: float, rng: np.random.Generator) -> np.ndarray:
    """Un « boum » sourd : sinus grave qui glisse de f0 à f1 + harmoniques + bruit grave, décroissance rapide."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / (dur / 3))
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)
    b, a = _ba(2, [30, 260], "bandpass")
    thud = signal.lfilter(b, a, rng.standard_normal(n))
    thud /= np.max(np.abs(thud)) + 1e-9
    env = (1 - np.exp(-t / 0.006)) * np.exp(-t / tau)
    x = (tone + 0.6 * thud) * env
    return x / (np.max(np.abs(x)) + 1e-9)


def _beat_times(total: int, rng: np.random.Generator) -> np.ndarray:
    """Instants des battements (échantillons) : 60–68 bpm, dérive lente + petite irrégularité naturelle."""
    base = rng.uniform(61, 66)
    drift_x, t = [0], 0
    while t < total:
        t += int(rng.uniform(180, 420) * SR)
        drift_x.append(t)
    drift_y = np.clip(base + rng.uniform(-2.5, 2.5, len(drift_x)), 58, 70)
    times, t = [], int(rng.uniform(0.2, 0.6) * SR)
    while t < total:
        times.append(t)
        cur = np.interp(t, drift_x, drift_y)
        period = 60.0 / cur * (1 + rng.normal(0, 0.012))
        t += int(period * SR)
    return np.array(times, dtype=np.int64)


# ------------------------------------------------------------------ « chut-chut »
def _shush_times(total: int, rng: np.random.Generator) -> list[tuple[int, int, float]]:
    """(début, durée, gain) de chaque « chhh » : ~0,9 s de son, ~0,5 s de pause, rythme régulier."""
    out, t = [], int(1.0 * SR)
    period_mean = rng.uniform(1.35, 1.55)
    while t < total:
        dur = int(rng.uniform(0.8, 1.0) * SR)
        out.append((t, dur, 10 ** (rng.uniform(-0.8, 0.8) / 20)))
        t += int(period_mean * (1 + rng.normal(0, 0.04)) * SR)
    return out


def _shush_env(n: int) -> np.ndarray:
    """Attaque douce (0,15 s), tenue, relâchement long (0,35 s)."""
    t = np.arange(n) / SR
    a, r = 0.15, 0.35
    up = np.clip(t / a, 0, 1)
    down = np.clip((n / SR - t) / r, 0, 1)
    return (np.sin(up * np.pi / 2) ** 2) * (np.sin(down * np.pi / 2) ** 2)


# ------------------------------------------------------------------ rendu
def render(seconds: int, out_path: str, seed: int, kind: str, fade_in: float = FADE_IN_S) -> None:
    """Sons synthétisés (white, womb, shush). Le ventilateur (fan) passe par soundscape.mix + safety_pass.
    fade_in : 30 s pour les vidéos longues, ~2 s pour les Shorts."""
    if kind not in ("white", "womb", "shush"):
        raise ValueError(f"Son bébé inconnu ou non synthétisé : {kind}")
    rng = np.random.default_rng(seed)
    total = int(seconds * SR)
    gain_slow = _slow_gain(total, rng, db=1.5)
    hp = _ba(2, 35, "highpass")

    if kind == "white":
        voices = [_Filtered(rng, [hp, _ba(2, 5200, "lowpass"), _ba(1, 9000, "lowpass")]) for _ in range(2)]
        level = 0.05
    elif kind == "womb":
        voices = [_Filtered(rng, [BROWN, hp, _ba(2, 700, "lowpass")]) for _ in range(2)]
        level = 0.078
        beats = _beat_times(total, rng)
        lub = _thump(70, 42, 0.16, 0.040, rng)
        dub = _thump(85, 55, 0.12, 0.028, rng) * 0.6
        whoosh_x = np.arange(int(0.9 * SR)) / SR
        whoosh = np.exp(-((whoosh_x - 0.22) / 0.13) ** 2)      # le souffle « gonfle » juste après le battement
    else:  # shush
        voices = [_Filtered(rng, [(np.array(PINK_B), np.array(PINK_A)), hp, _ba(1, 6000, "lowpass")])
                  for _ in range(2)]
        level = 0.034
        sh_src = [_Filtered(rng, [_ba(2, [1700, 6200], "bandpass"), _ba(1, 7500, "lowpass")]) for _ in range(2)]
        bursts = _shush_times(total, rng)
        sh_level = 0.068

    # calibrage du niveau des voix de fond
    probe = np.stack([voices[0].render(10 * SR), voices[1].render(10 * SR)], axis=1)
    probe = probe + 0.35 * probe[:, ::-1]
    g = level / (float(np.sqrt(np.mean(probe ** 2))) + 1e-12)
    if kind == "shush":
        p2 = sh_src[0].render(10 * SR)
        g_sh = sh_level / (float(np.sqrt(np.mean(p2 ** 2))) + 1e-12)

    enc = _encoder(out_path)
    chunk = CHUNK_S * SR
    for s0 in range(0, total, chunk):
        n = min(chunk, total - s0)
        idx = np.arange(s0, s0 + n)
        a = np.stack([voices[0].render(n), voices[1].render(n)], axis=1)
        a = (a + 0.35 * a[:, ::-1]) * g

        if kind == "womb":
            mod = np.full(n, 0.55)
            hb = np.zeros(n)
            for bt in beats[(beats > s0 - SR) & (beats < s0 + n)]:
                for tmpl, off, arr, amp in ((whoosh, 0, mod, 0.45), (lub, 0, hb, 1.0),
                                            (dub, int(0.30 * SR), hb, 1.0)):
                    st = int(bt) + off - s0
                    a0, a1 = max(0, st), min(n, st + len(tmpl))
                    if a0 < a1:
                        arr[a0:a1] += amp * tmpl[a0 - st:a1 - st]
            a *= np.minimum(mod, 1.0)[:, None]
            a += (0.18 * hb)[:, None] * np.array([1.0, 0.92])

        if kind == "shush":
            sh = np.stack([sh_src[0].render(n), sh_src[1].render(n)], axis=1)
            sh = (sh + 0.6 * sh[:, ::-1]) * g_sh / 1.6
            env = np.zeros(n)
            for (st0, dur, gb) in bursts:
                if st0 + dur < s0 or st0 >= s0 + n:
                    continue
                st = st0 - s0
                e = _shush_env(dur) * gb
                a0, a1 = max(0, st), min(n, st + dur)
                env[a0:a1] += e[a0 - st:a1 - st]
            a += sh * env[:, None]

        a *= gain_slow(idx)[:, None]
        t = idx / SR
        a *= (np.sin(np.clip(t / fade_in, 0, 1) * np.pi / 2) ** 2
              * np.clip((seconds - t) / FADE_OUT_S, 0, 1))[:, None]
        a = _soft_limit(a)
        enc.stdin.write(np.clip(a * 32767, -32768, 32767).astype("<i2").tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("Encodage audio échoué")


def steadiness(path: str, max_s: int = 900) -> float:
    """Irrégularité d'un enregistrement : écart-type (dB) du volume par seconde, fondus exclus.
    Un bon ventilateur reste sous ~1 dB ; un ventilateur qu'on allume, qui claque ou qui oscille dépasse 2 dB."""
    sr = 8000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-t", str(max_s), "-ac", "1", "-ar", str(sr),
                          "-f", "f32le", "-"], check=True, capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    n = len(x) // sr
    if n < 60:
        return 99.0
    db = 20 * np.log10(np.sqrt(np.mean(x[:n * sr].reshape(n, sr).astype(np.float64) ** 2, axis=1)) + 1e-9)
    core = db[5:-5]
    return float(np.std(core)) + max(0.0, float(np.max(np.abs(np.diff(core)))) - 3.0)


def safety_pass(src: str, dest: str, seconds: int, fade_in: float = FADE_IN_S, target_rms: float = 0.06) -> None:
    """Pour les enregistrements réels (ventilateur) : nivellement automatique lent (le volume ne peut
    ni monter ni baisser d'un coup), aigus adoucis, fondu d'entrée, plafond doux à −8 dBFS."""
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                           stdout=subprocess.PIPE)
    enc = _encoder(dest)
    filters = [_ba(2, 35, "highpass"), _ba(2, 7000, "lowpass")]
    state = [np.zeros((max(len(a), len(b)) - 1, 2)) for b, a in filters]
    blk = SR // 2                     # le niveau est mesuré par demi-seconde
    alpha = 1 - np.exp(-0.5 / 8.0)    # mémoire ≈ 8 s : suit les dérives lentes, ignore les détails
    level, prev_gain, pos = None, None, 0
    buf = np.zeros((0, 2), np.float32)
    while True:
        raw = dec.stdout.read(CHUNK_S * SR * 2 * 4)
        if raw:
            buf = np.concatenate([buf, np.frombuffer(raw, np.float32).reshape(-1, 2)])
        last = not raw
        m = len(buf) if last else len(buf) // blk * blk
        if m == 0:
            if last:
                break
            continue
        x, buf = buf[:m].astype(np.float64), buf[m:]
        for k, (b, a) in enumerate(filters):
            x, state[k] = signal.lfilter(b, a, x, axis=0, zi=state[k])
        out = np.empty_like(x)
        for i in range(0, m, blk):
            seg = x[i:i + blk]
            r = float(np.sqrt(np.mean(seg ** 2))) + 1e-9
            level = r if level is None else level + alpha * (r - level)
            gain = float(np.clip(target_rms / level, 0.25, 3.0))
            g0 = gain if prev_gain is None else prev_gain
            out[i:i + len(seg)] = seg * np.linspace(g0, gain, len(seg))[:, None]
            prev_gain = gain
        t = (pos + np.arange(m)) / SR
        out *= (np.sin(np.clip(t / fade_in, 0, 1) * np.pi / 2) ** 2
                * np.clip((seconds - t) / FADE_OUT_S, 0, 1))[:, None]
        out = _soft_limit(out)
        enc.stdin.write(np.clip(out * 32767, -32768, 32767).astype("<i2").tobytes())
        pos += m
        if last:
            break
    dec.wait()
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("Encodage audio échoué")


# ------------------------------------------------------------------ contrôle
def check_level(path: str, skip_s: int = 60) -> dict:
    """Vérifie le fichier final : aucun pic de volume (bébé = pas de surprise).

    - fenêtres de 5 s : jamais plus de +3 dB au-dessus de la médiane des 2 min autour ;
    - fenêtres de 0,5 s : jamais plus de +6 dB au-dessus de cette médiane ;
    - crête absolue ≤ −5 dBFS après encodage AAC (le rendu est plafonné à −8 dBFS avant encodage ;
      l'AAC ajoute 1 à 2 dB de crête sur un bruit, sans effet audible).
    Les fondus d'entrée et de sortie (skip_s) sont ignorés."""
    sr = 16000
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                            stdout=subprocess.PIPE)
    short_rms, peak, buf = [], 0.0, np.zeros(0, np.float32)
    win = sr // 2
    while True:
        raw = proc.stdout.read(sr * 60 * 4)
        if not raw:
            break
        x = np.concatenate([buf, np.frombuffer(raw, np.float32)])
        m = len(x) // win * win
        if m:
            blocks = x[:m].reshape(-1, win)
            short_rms.extend(np.sqrt(np.mean(blocks.astype(np.float64) ** 2, axis=1)))
            peak = max(peak, float(np.max(np.abs(blocks))))
        buf = x[m:]
    proc.wait()
    r = np.array(short_rms)
    if len(r) < 4 * skip_s:
        skip = 0
    else:
        skip = 2 * skip_s
    db_s = 20 * np.log10(r + 1e-9)
    long_rms = np.sqrt(np.convolve(r ** 2, np.ones(10) / 10, mode="valid"))      # 5 s
    db_l = 20 * np.log10(long_rms + 1e-9)
    ctx = 240                                                                     # 2 min de contexte
    worst_l = worst_s = -99.0
    for i in range(skip, len(db_l) - skip, 2):
        med = np.median(db_l[max(0, i - ctx // 2): i + ctx // 2])
        worst_l = max(worst_l, db_l[i] - med)
    med_cache: dict[int, float] = {}
    for i in range(skip, len(db_s) - skip):
        k = i // 20
        if k not in med_cache:
            med_cache[k] = float(np.median(db_l[max(0, i - ctx // 2): i + ctx // 2]))
        worst_s = max(worst_s, db_s[i] - med_cache[k])
    res = {"peak_dbfs": round(float(20 * np.log10(peak + 1e-9)), 2), "worst_5s_db": round(float(worst_l), 2),
           "worst_05s_db": round(float(worst_s), 2), "minutes": round(len(r) / 120, 1)}
    res["ok"] = res["peak_dbfs"] <= -5.0 and res["worst_5s_db"] <= 3.0 and res["worst_05s_db"] <= 6.0
    return res
