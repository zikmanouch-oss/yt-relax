"""Short YouTube (30 s, vertical) qui renvoie vers une vidéo de 8 h.

Usage :
    python -m src.short                 # prend la dernière vidéo 8 h sans Short
    python -m src.short --video ID      # Short pour cette vidéo
    python -m src.short --dry-run       # génère sans publier

Le Short reprend l'ambiance de la vidéo (vrais clips Pixabay recadrés en 1080×1920,
vrais sons Freesound CC0, ou la musique de fréquences pour « frequency »), avec un texte
discret « 8 hours on my channel ». Après publication, relier le Short à la vidéo longue
dans YouTube Studio (Short → « Vidéo associée ») : l'API ne le permet pas.
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

import numpy as np

from . import baby, clips as clipsort, footage, noise, soundscape, sources, tonal
from .main import FAMILIES, family_of
from .metadata import PIANO_CREDIT
from .visual import _font

ROOT = Path(__file__).resolve().parent.parent
metadata_noise = ("brown_noise", "pink_noise", "green_noise", "white_noise")
SHORTS = ROOT / "shorts.json"
SECONDS = 30      # 23/12 : 40 → 30 s (plus de Shorts regardés jusqu'au bout)
RAW = SECONDS + 50   # son calculé plus long : on garde le meilleur passage (voir _punch)
W, H = 1080, 1920

# Plusieurs titres par ambiance : le Short prend le premier titre pas encore utilisé
# (deux Shorts au titre identique se font concurrence : constaté le 12/11).
TITLES = {
    "storm": ["Heavy Rain & Thunder to Fall Asleep ⛈️ #shorts", "Listen to This Storm With Your Eyes Closed ⛈️ #shorts",
              "Night Storm, Warm Bed ⛈️ #shorts"],
    "blizzard": ["Howling Blizzard, Warm Bed ❄️ #shorts", "This Winter Wind Will Put You to Sleep ❄️ #shorts",
                 "Snowed In Tonight ❄️ #shorts"],
    "snowfire": ["Snowstorm Outside, Fire Inside 🔥❄️ #shorts", "The Coziest Winter Sound 🔥❄️ #shorts",
                 "Crackling Fire & Howling Wind 🔥❄️ #shorts"],
    "study_rain": ["Can't Focus? Study With This Rain Timer 📚 #shorts", "Pomodoro With Rain: Start Now 📚 #shorts"],
    "study_noise": ["Brown Noise + Focus Timer 📚 #shorts", "Can't Focus? Try Brown Noise 📚 #shorts"],
    "window": ["Rain on the Window to Fall Asleep Fast 🌧️ #shorts", "Raindrops on Glass: 30 Seconds of Calm 🌧️ #shorts",
               "Cozy Rain on the Window for Sleep 🌧️ #shorts"],
    "forest": ["Forest Rain Sounds for Deep Sleep 🌧️ #shorts", "Rain in the Forest to Relax Your Mind 🌧️ #shorts",
               "Rain on Leaves: Instant Calm 🌧️ #shorts"],
    "lake": ["Gentle Rain on a Calm Lake for Sleep 🌧️ #shorts", "Soft Rain on Water to Unwind 🌧️ #shorts"],
    "roof": ["Rain on a Cabin Roof for Deep Sleep 🌧️ #shorts", "Rain on the Roof: Close Your Eyes 🌧️ #shorts"],
    "fireplace": ["Crackling Fireplace to Fall Asleep 🔥 #shorts", "Cozy Fire Crackling Sounds to Relax 🔥 #shorts",
                  "Warm Fireplace Ambience for a Calm Night 🔥 #shorts"],
    "ocean": ["Ocean Waves Sounds for Deep Sleep 🌊 #shorts", "Gentle Sea Waves to Calm Your Mind 🌊 #shorts",
              "Waves on the Shore: Breathe Slowly 🌊 #shorts"],
    "waterfall": ["Waterfall Sounds to Calm Your Mind 💧 #shorts", "Relaxing Waterfall for Deep Sleep 💧 #shorts",
                  "Waterfall White Noise to Unwind 💧 #shorts"],
    "binaural": ["Alpha Waves 10 Hz to Ease Stress 🎧 #shorts", "10 Hz Binaural Beats to Unwind 🎧 #shorts",
                 "Alpha Waves for a Calm Mind 🎧 #shorts"],
    "frequency": ["{hz} Hz Calming Piano for Anxiety & Sleep 🎹 #shorts", "{hz} Hz Soft Piano to Quiet Your Mind 🎹 #shorts",
                  "{hz} Hz Relaxing Music: Breathe and Let Go 🎹 #shorts", "Slow {hz} Hz Piano for Deep Sleep 🎹 #shorts",
                  "{hz} Hz Meditation Music for a Calm Night 🎹 #shorts"],
    "brown_noise": ["Brown Noise for Deep Sleep & Focus 🌙 #shorts", "Smooth Brown Noise to Quiet Your Mind 🌙 #shorts"],
    "pink_noise": ["Pink Noise for Deep Sleep 🌙 #shorts", "Soft Pink Noise to Relax 🌙 #shorts"],
    "green_noise": ["Green Noise for Sleep & Calm 🌿 #shorts", "Soothing Green Noise to Unwind 🌿 #shorts"],
    "white_noise": ["White Noise for Sleep & Focus 🌙 #shorts", "Soft White Noise to Block Out Noise 🌙 #shorts"],
    # sons pour bébé (01/12) : on s'adresse au parent, aucune allégation
    "baby_white": ["White Noise That Helps Babies Sleep 👶 #shorts", "Soft White Noise for Your Baby's Bedtime 👶 #shorts"],
    "baby_womb": ["Womb Sounds & Heartbeat for Newborns 👶 #shorts", "Mother's Heartbeat Sound to Soothe a Newborn 👶 #shorts"],
    "baby_shush": ["Gentle Shushing to Calm a Fussy Baby 👶 #shorts", "Shush Sound for Baby Sleep 👶 #shorts"],
    "baby_shh_white": ["SHHH… Baby Won't Sleep? Try This 👶 #shorts", "Woman's Shhh + White Noise for Baby Sleep 👶 #shorts"],
    "baby_shh_rain": ["SHHH… + Soft Rain for a Fussy Baby 👶 #shorts", "Woman's Shhh + Rain to Settle Baby 👶 #shorts"],
    "baby_shh_heart": ["SHHH… + Heartbeat for Newborns 👶 #shorts", "Woman's Shhh + Womb Heartbeat 👶 #shorts"],
    "baby_fan": ["Fan Sound to Help Babies Sleep 👶 #shorts", "Fan White Noise for a Fussy Baby 👶 #shorts"],
}
SHH = ("baby_shh_white", "baby_shh_rain", "baby_shh_heart")
BABY = ("baby_white", "baby_womb", "baby_shush", "baby_fan", *SHH)
AR_TITLES = {
    "storm": "مطر غزير ورعد للنوم العميق ⛈️ #shorts",
    "blizzard": "صوت العاصفة الثلجية للنوم ❄️ #shorts",
    "snowfire": "مدفأة دافئة وعاصفة ثلجية في الخارج 🔥❄️ #shorts",
    "study_rain": "مؤقت للدراسة مع صوت المطر 📚 #shorts",
    "study_noise": "مؤقت للدراسة مع الضوضاء البنية 📚 #shorts",
    "window": "صوت المطر على النافذة للنوم بسرعة 🌧️ #shorts",
    "forest": "صوت المطر في الغابة للنوم العميق 🌧️ #shorts",
    "lake": "صوت المطر على البحيرة للنوم 🌧️ #shorts",
    "roof": "صوت المطر على السقف للنوم العميق 🌧️ #shorts",
    "fireplace": "صوت المدفأة وطقطقة الحطب للنوم 🔥 #shorts",
    "ocean": "صوت أمواج البحر للنوم العميق 🌊 #shorts",
    "waterfall": "صوت الشلال لتهدئة الأعصاب 💧 #shorts",
    "binaural": "موجات ألفا 10 هرتز لتخفيف التوتر 🎧 #shorts",
    "frequency": "موسيقى هادئة {hz} هرتز للتخلص من القلق والنوم 🎹 #shorts",
    "brown_noise": "الضوضاء البنية للنوم العميق والتركيز 🌙 #shorts",
    "pink_noise": "الضوضاء الوردية للنوم العميق 🌙 #shorts",
    "green_noise": "الضوضاء الخضراء للنوم والهدوء 🌿 #shorts",
    "white_noise": "الضوضاء البيضاء للنوم والتركيز 🌙 #shorts",
    "baby_white": "الضوضاء البيضاء لمساعدة الرضع على النوم 👶 #shorts",
    "baby_womb": "أصوات الرحم ونبضات القلب لحديثي الولادة 👶 #shorts",
    "baby_shush": "صوت «شش» لتهدئة الرضيع 👶 #shorts",
    **{t: "صوت «ششش» لتهدئة الرضيع ومساعدته على النوم 👶 #shorts" for t in SHH},
    "baby_fan": "صوت المروحة لمساعدة الرضع على النوم 👶 #shorts",
}
LINE1 = {"storm": "HEAVY RAIN & THUNDER", "blizzard": "WINTER BLIZZARD", "snowfire": "FIRE & SNOWSTORM",
         "study_rain": "STUDY WITH RAIN", "study_noise": "BROWN NOISE FOCUS",
         "window": "RAIN ON THE WINDOW", "forest": "FOREST RAIN", "lake": "RAIN ON THE LAKE",
         "roof": "RAIN ON THE ROOF", "fireplace": "COZY FIREPLACE", "ocean": "OCEAN WAVES",
         "waterfall": "WATERFALL", "binaural": "ALPHA WAVES 10 HZ", "frequency": "{hz} HZ CALM MUSIC",
         "brown_noise": "BROWN NOISE", "pink_noise": "PINK NOISE", "green_noise": "GREEN NOISE",
         "white_noise": "WHITE NOISE", "baby_white": "WHITE NOISE FOR BABIES", "baby_womb": "WOMB & HEARTBEAT",
         "baby_shush": "GENTLE SHUSHING", "baby_shh_white": "SHHH… + WHITE NOISE",
         "baby_shh_rain": "SHHH… + SOFT RAIN", "baby_shh_heart": "SHHH… + HEARTBEAT", "baby_fan": "FAN SOUND FOR BABIES"}
HASHTAGS = {"storm": "#heavyrain #thunderstorm", "blizzard": "#blizzard #wintersounds",
            "snowfire": "#fireplace #cozywinter", "study_rain": "#pomodoro #studywithme",
            "study_noise": "#brownnoise #studywithme",
            "fireplace": "#fireplace #sleepsounds", "ocean": "#oceanwaves #sleepsounds",
            "waterfall": "#waterfallsounds #sleepsounds", "binaural": "#binauralbeats #stressrelief",
            "frequency": "#{hz}hz #relaxingmusic", "brown_noise": "#brownnoise #sleepsounds",
            "pink_noise": "#pinknoise #sleepsounds", "green_noise": "#greennoise #sleepsounds",
            "white_noise": "#whitenoise #sleepsounds",
            **{t: "#babysleep #whitenoise" for t in BABY}}


# Accroche affichée en grand pendant les 3,5 premières secondes (76 % des gens balayaient aussitôt)
HOOKS = {
    "rain": ["Can't sleep?\nListen.", "Close your eyes\nfor 30 seconds", "Hear that?\nThat's your sleep."],
    "winter": ["Freezing outside.\nWarm in here.", "Imagine being\nsnowed in tonight"],
    "fireplace": ["Long day?\nSit by the fire.", "Put your phone down.\nJust listen."],
    "binaural": ["Racing thoughts?\nBreathe with this.", "Breathe in…\nand let go"],
    "ocean": ["Breathe\nwith the waves", "Imagine sleeping\nhere tonight"],
    "waterfall": ["Noisy night?\nTry this.", "Imagine waking up\nto this sound"],
    "noise": ["Too much noise?\nTry this one.", "Brain won't\nswitch off?"],
    "baby": ["Baby won't settle?\nTry this sound."],
    "shh": ["Tired of shushing?\nLet this do it.", "Baby won't sleep?\nShhh…"],
    "study": ["Can't focus?\nStart now.", "One more hour\nof study?"],
}


def _hook(theme: str, k: int, path: str) -> None:
    pool = HOOKS[family_of(theme)]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lines, size = pool[k % len(pool)].split("\n"), 118
    while max(d.textlength(t, font=_font(size)) for t in lines) > W - 110:
        size -= 4
    y = 700
    for t in lines:
        f = _font(size)
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=(255, 255, 255, 255),
               stroke_width=7, stroke_fill=(0, 0, 0, 200))
        y += int(size * 1.25)
    img.save(path)


def _motion(clip: str) -> float:
    """Mouvement × lumière : le clip le plus vivant passe en premier."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-t", "6", "-i", clip, "-vf", "fps=2,scale=96:54,format=gray",
                          "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8)
    a = a[:len(a) // 5184 * 5184].reshape(-1, 5184).astype(np.float32)
    if len(a) < 2:
        return 0.0
    return float(np.abs(np.diff(a, axis=0)).mean()) + 0.08 * min(110.0, float(a.mean()))


def _punch(raw: str, dest: str, quiet: bool, musical: bool) -> None:
    """Le son démarre plein, dès la 1re image.

    Défaut trouvé le 23/12 : les fondus d'entrée des vidéos de 8 h (5 à 8 s) étaient gardés dans les Shorts,
    qui commençaient donc presque en silence."""
    lo, hi = 32, RAW - SECONDS - 2
    start = float(lo)
    if musical:      # on démarre juste avant une note bien marquée
        a = soundscape.decode(raw, RAW).mean(axis=1)
        n = soundscape.SR // 20
        e = np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(axis=1))
        rise = np.diff(e)[lo * 20:hi * 20]
        start = lo + int(np.argmax(rise)) / 20
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.2f}", "-i", raw, "-t", str(SECONDS), "-af",
                    f"loudnorm=I={-21 if quiet else -16}:TP=-2:LRA=11,afade=t=in:d=0.08,afade=t=out:st={SECONDS - 1}:d=1",
                    "-ar", "44100", "-c:a", "aac", "-b:a", "192k", dest], check=True)


def _choose(longs: list, shorts: list, cfg: dict, stats: dict) -> dict | None:
    """Vidéo longue à mettre en avant (23/12 : remplace « 2 Shorts sur 3 = fréquences »).

    Chaque famille reçoit des Shorts selon ses vues moyennes par Short (moyenne prudente), jamais deux fois de
    suite la même ; dans la famille, la vidéo la moins servie, puis la plus récente."""
    days = sorted(stats)
    views = {i: int(v.get("views", 0)) for i, v in stats[days[-1]].get("videos", {}).items()} if days else {}
    month = datetime.now(timezone.utc).month
    off = {f for f, months in (cfg.get("season") or {}).items() if month not in months}
    made: dict[str, int] = {}
    for sh in shorts:
        made[sh["for_video"]] = made.get(sh["for_video"], 0) + 1
    limit = {"shh": 5, "rain": 4, "winter": 9,      # 02/01 : blizzard = 259, 355 et 390 vues, 3 à 5 fois les autres
              "study": 3, "binaural": 3, "fireplace": 3}
    cands: dict[str, list] = {}
    for h in longs:
        f = family_of(h["theme"])
        if f not in off and made.get(h["video_id"], 0) < limit.get(f, 2):
            cands.setdefault(f, []).append(h)
    if not cands:
        return None
    seen = [(family_of(sh["theme"]), views[sh["video_id"]]) for sh in shorts if sh["video_id"] in views]
    mean = sum(v for _, v in seen) / len(seen) if seen else 1.0
    weight = {}
    for f in FAMILIES:
        x = [v for g, v in seen if g == f]
        # exposant 1,4 (02/01) : les ambiances qui marchent nettement mieux prennent plus de place
        weight[f] = ((sum(x) + 3 * mean) / (len(x) + 3)) ** 1.4 * float((cfg.get("short_weight") or {}).get(f, 1))
    recent = [family_of(sh["theme"]) for sh in shorts[-14:]]
    pool = [f for f in cands if not recent or f != recent[-1]] or list(cands)
    fam = min(pool, key=lambda f: (recent.count(f) + 0.5) / max(weight[f], 1e-6))
    print("Shorts — poids :", {f: round(w) for f, w in weight.items()}, "→", fam, flush=True)
    return min(cands[fam], key=lambda h: (made.get(h["video_id"], 0), -datetime.fromisoformat(h["date"]).timestamp()))


def _overlay(theme: str, hz: str, path: str, hours: float = 8) -> None:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # bandeau sombre très doux en haut et en bas pour la lisibilité
    for y in range(420):
        a = int(150 * (1 - y / 420))
        d.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    for y in range(H - 760, H):
        a = int(140 * min(1, (y - (H - 760)) / 260))
        d.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    sub = ("FOR DEEP SLEEP & CALM NIGHTS" if theme in ("frequency", "binaural")
           else "FULL VERSION WITH TIMER" if theme.startswith("study")
           else "TO HELP BABY SLEEP" if theme in BABY else "FOR DEEP SLEEP & CALM")
    # le bas de l'écran (~25 %) est masqué par l'interface des Shorts : textes placés plus haut
    lines = [(LINE1[theme].format(hz=hz), 84, 190), (sub, 52, 300),
             (f"Full {hours:g}-hour version on my channel", 46, H - 640), ("Calm Haven Sounds", 46, H - 570)]
    for text, size, y in lines:
        f = _font(size)
        while d.textlength(text, font=f) > W - 80:
            size -= 4
            f = _font(size)
        x = (W - d.textlength(text, font=f)) / 2
        d.text((x + 3, y + 4), text, font=f, fill=(0, 0, 0, 170))
        d.text((x, y), text, font=f, fill=(255, 255, 255, 240))
    img.save(path)


def _video(clips: list[str], overlay: str, audio: str, dest: str, rng: random.Random, hook: str) -> None:
    n = len(clips)
    xf = 1.5
    seg = (SECONDS + xf * (n - 1)) / n
    inputs, filters = [], []
    for k, c in enumerate(clips):
        d = footage.probe_duration(c)
        if d >= seg + 0.2:
            start = rng.uniform(0, d - seg - 0.2)
            inputs += ["-ss", f"{start:.2f}", "-t", f"{seg:.2f}", "-i", c]
        else:
            # Clip plus court que sa part du Short : on le boucle, sinon l'image
            # s'arrête avant le son (bug constaté le 27/11 : 14 s d'image sur 40 s).
            inputs += ["-stream_loop", "-1", "-t", f"{seg:.2f}", "-i", c]
        # tpad : filet de sécurité, chaque segment fait au moins `seg` secondes
        filters.append(f"[{k}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                       f"fps=30,format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS,"
                       f"tpad=stop_mode=clone:stop_duration={seg:.2f},trim=duration={seg:.2f}[s{k}]")
    prev, offset = "s0", 0.0
    for k in range(1, n):
        offset += seg - xf
        filters.append(f"[{prev}][s{k}]xfade=transition=fade:duration={xf}:offset={offset:.2f}[x{k}]")
        prev = f"x{k}"
    filters.append(f"[{n + 2}:v]format=rgba,fade=t=out:st=3.2:d=0.6:alpha=1,setpts=PTS-STARTPTS[hk]")
    filters.append(f"[{prev}][{n}:v]overlay=0:0[b];[b][hk]overlay=0:0:eof_action=pass,format=yuv420p[v]")
    cmd = (["ffmpeg", "-y", "-v", "error"] + inputs + ["-i", overlay, "-i", audio,
           "-loop", "1", "-framerate", "30", "-t", "4", "-i", hook, "-filter_complex", ";".join(filters), "-map", "[v]", "-map", f"{n + 1}:a",
           "-t", str(SECONDS), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dest])
    subprocess.run(cmd, check=True)


def _today_count(entries: list, tz: str = "America/Los_Angeles") -> int:
    from zoneinfo import ZoneInfo
    pt = ZoneInfo(tz)
    today = datetime.now(pt).date()
    return sum(1 for e in entries if datetime.fromisoformat(e["date"]).astimezone(pt).date() == today)


def _cap(cfg: dict) -> int:
    """Plafond du jour : max_per_day_alt un jour sur deux (date du Pacifique paire), sinon max_per_day."""
    from zoneinfo import ZoneInfo
    day = datetime.now(ZoneInfo("America/Los_Angeles")).date()
    if cfg.get("max_per_day_alt") and day.toordinal() % 2 == 0:
        return int(cfg["max_per_day_alt"])
    return int(cfg.get("max_per_day", 3))


def _sounds(tcfg: dict, assets: Path, rng: random.Random, fallback: bool = True) -> list:
    """Essaie chaque requête Freesound du thème, puis le son de repli (18/12 : « rain on roof » = 0 son)."""
    queries = rng.sample(tcfg["sound"], len(tcfg["sound"]))
    if fallback:
        queries.append(tcfg.get("fallback_sound", "rain"))
    sounds = []
    for q in queries:
        sounds += sources.freesound_sounds(q, 4 - len(sounds), assets, rng, avoid={x["id"] for x in sounds})
        if len(sounds) >= 2:
            break
    return sounds


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", default="out")
    args = ap.parse_args()

    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    history = json.loads((ROOT / "history.json").read_text(encoding="utf-8"))
    shorts = json.loads(SHORTS.read_text(encoding="utf-8")) if SHORTS.exists() else []
    if not args.dry_run:
        # 13/12 : une place reste réservée à la vidéo longue du jour tant qu'elle n'est pas sortie
        # (GitHub lance les tâches planifiées avec 5 à 15 h de retard : sans réserve, les Shorts
        # remplissaient le plafond et la vidéo était refusée)
        cap = _cap(cfg) - (0 if _today_count(history) else 1)
        if _today_count(history + shorts) >= cap:
            print("::notice::Plafond quotidien de mises en ligne atteint (place gardée pour la vidéo) : pas de Short.")
            return
    # écrans noirs exclus, sauf bébé (le Short montre un ciel de nuit et renvoie vers l'écran noir)
    skip = set(cfg.get("no_shorts_for") or [])  # ex. vidéo avec revendication Content ID
    longs = [h for h in history if h.get("hours", 0) >= 1 and (not h.get("black") or h.get("theme") in BABY)
             and h["video_id"] not in skip]
    if args.video:
        target = next(h for h in history if h["video_id"] == args.video)
    else:
        stats_file = ROOT / "stats" / "daily.json"
        target = _choose(longs, shorts, cfg, json.loads(stats_file.read_text(encoding="utf-8")) if stats_file.exists() else {})
        if not target:
            print("::notice::Toutes les vidéos longues ont déjà leurs Shorts.")
            return
    theme, hz = target["theme"], target.get("hz")
    hz_s = f"{hz:g}" if hz else ""
    tcfg = cfg["themes"][theme]
    seed = int(time.time()) % 1_000_000
    rng = random.Random(seed)
    out = Path(args.out)
    assets = out / "short_assets"
    assets.mkdir(parents=True, exist_ok=True)
    print(f"Short pour {target['video_id']} ({theme} {hz_s}) — graine {seed}", flush=True)

    clips = []
    for q in rng.sample(tcfg["video"], len(tcfg["video"])):
        clips += sources.video_clips(q, 7 - len(clips), assets, rng, {c["id"] for c in clips},
                                     {int(i) for i in cfg.get("blocked_clips") or []}, set(tcfg.get("must") or []))
        if len(clips) >= 6:
            break
    clips = clipsort.select(list({c["id"]: c for c in clips}.values()), 3, minimum=3, no_green=bool(tcfg.get("no_green")))      # 28/12 : 7 plans essayés, les 3 meilleurs qui vont ensemble
    if not clips:
        raise SystemExit("Aucun clip exploitable.")

    audio, raw_audio = str(out / "short_audio.m4a"), str(out / "short_raw.m4a")
    if tcfg.get("mode") == "baby" and tcfg["kind"] not in ("fan", "shh_rain"):
        baby.render(RAW, raw_audio, seed, tcfg["kind"], fade_in=2)
    elif tcfg.get("mode") == "baby":
        sounds = _sounds(tcfg, assets, rng, fallback=False)
        raw = str(out / "short_fan_raw.m4a")
        soundscape.mix([s["path"] for s in sounds], [], RAW, raw, seed, steady=True)
        if tcfg["kind"] == "shh_rain":
            rain = str(out / "short_rain.m4a")
            baby.safety_pass(raw, rain, RAW, fade_in=0.1, target_rms=0.045)
            baby.render(RAW, raw_audio, seed, "shh_rain", fade_in=2, bed=rain)
        else:
            baby.safety_pass(raw, raw_audio, RAW, fade_in=2)
    elif tcfg.get("mode") == "noise":
        noise.render(RAW, raw_audio, seed, color=tcfg["color"])
    elif tcfg.get("mode") == "tonal":
        tonal.render(RAW, raw_audio, seed, f0=float(hz or 432), beat=float(tcfg.get("binaural_beat", 6)))
    else:
        sounds = _sounds(tcfg, assets, rng)
        thunders = [x["path"] for x in sources.freesound_sounds(
            rng.choice(cfg["themes"]["thunder_sound"]), 2, assets, rng, min_dur=8)] if theme == "storm" else []
        soundscape.mix([s["path"] for s in sounds], thunders, RAW, raw_audio, seed,
                       beat=target.get("beat"), carrier=float(tcfg.get("carrier_hz", 200)),
                       bed_gain=float(tcfg.get("bed_gain", 1.0)), thunder_at=[33.5, 50.0] if thunders else None)
    if tcfg.get("layer"):      # feu + vent de tempête : les deux sons du titre
        wind, both = str(out / "short_layer.m4a"), str(out / "short_both.m4a")
        soundscape.mix([x["path"] for x in _sounds(tcfg["layer"], assets, rng, fallback=False)], [], RAW, wind, seed + 1)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw_audio, "-i", wind, "-filter_complex",
                        f"[1:a]volume={float(tcfg['layer'].get('level', 0.5))}[n];[0:a][n]amix=inputs=2:normalize=0[a]",
                        "-map", "[a]", "-c:a", "aac", "-b:a", "192k", both], check=True)
        raw_audio = both
    _punch(raw_audio, audio, quiet=theme in BABY, musical=tcfg.get("mode") == "tonal")

    overlay = str(out / "short_overlay.png")
    long_h = float(target.get("hours", 8))
    _overlay(theme, hz_s, overlay, long_h)
    hook = str(out / "short_hook.png")
    _hook(theme, len(shorts), hook)
    clips.sort(key=lambda c: -_motion(c["path"]))      # le clip le plus vivant d'abord
    video = str(out / "short.mp4")
    _video([c["path"] for c in clips], overlay, audio, video, rng, hook)
    print(f"Short prêt : {Path(video).stat().st_size / 1e6:.1f} Mo", flush=True)

    long_url = f"https://youtu.be/{target['video_id']}"
    used = {sh["title"] for sh in shorts}
    renamed = ROOT / "stats" / "refresh.json"      # titre actuel des vidéos renommées le 23/12
    long_title = (json.loads(renamed.read_text(encoding="utf-8")) if renamed.exists() else {}).get(
        target["video_id"], {}).get("new") or target["title"]
    pool = [t.format(hz=hz_s) for t in TITLES[theme]]
    # tous déjà utilisés : on reprend l'accroche dans le titre plutôt que de publier un doublon
    alt = [f"{x.replace(chr(10), ' ')} {t}" for t in pool for x in HOOKS[family_of(theme)]]
    title = next((t for t in pool + alt if t not in used and len(t) <= 100), pool[len(shorts) % len(pool)])
    desc = (f"Full {long_h:g}-hour version, no mid-roll ads: {long_url}\n\n"
            f"{long_title}\n\n"
            "Real footage and sounds, no talking. Subscribe to Calm Haven Sounds for more: "
            "https://www.youtube.com/@CalmHavenSounds-z4p?sub_confirmation=1\n\n"
            + HASHTAGS.get(theme, "#rainsounds #sleepsounds").format(hz=hz_s) + " #shorts")
    if theme in metadata_noise:
        desc = desc.replace("Real footage and sounds, no talking.", "Real footage, steady noise, no talking.")
    if theme.startswith("study"):
        desc = desc.replace("Real footage and sounds, no talking.", "The full version has an on-screen countdown and a soft chime, no talking.")
    if theme in BABY:
        desc = desc.replace("Real footage and sounds, no talking.",
                            "Calm night-sky footage, a steady sound, no music and no talking. For parents: keep the "
                            "volume low and the phone far from the crib.")
    if theme in ("frequency", "binaural"):
        desc = desc.replace("Real footage and sounds, no talking.", "Real footage, original calm music, no talking.")
    if tcfg.get("mode") == "tonal":
        desc += "\n\n" + PIANO_CREDIT
    meta = {
        "title": title[:100], "description": desc,
        "tags": (["shorts", "baby sleep sounds", "white noise for babies", "baby sleep", "calm haven sounds"]
                 if theme in BABY else ["shorts", "sleep sounds", "relaxing", "calm haven sounds", theme]),
        "localizations": {"ar": {"title": AR_TITLES[theme].format(hz=hz_s)[:100],
                                 "description": f"النسخة الكاملة {long_h:g} ساعات بدون إعلانات في المنتصف: {long_url}\n\n#shorts"}},
    }
    (out / "short_metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.dry_run:
        print("Mode test : pas de publication.")
        return

    from . import upload
    up_cfg = dict(cfg, playlist_id=None, extra_playlists=[])
    thumb = str(out / "short_thumb.jpg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "5", "-i", video, "-frames:v", "1", thumb], check=True)
    vid = upload.upload(video, thumb, meta, up_cfg)
    entry = {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "video_id": vid,
             "for_video": target["video_id"], "theme": theme, "title": meta["title"],
             "clip_ids": [c["id"] for c in clips]}
    (out / "short_entry.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Short publié : https://youtube.com/shorts/{vid} → relier à {long_url} dans Studio")


if __name__ == "__main__":
    main()
