"""Génère une vidéo de pluie réaliste et la publie sur YouTube.

Usage :
    python -m src.main                          # vidéo complète + publication
    python -m src.main --hours 0.05 --dry-run   # test de 3 min, sans publication
"""
from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

from . import baby, clips as clipsort, footage, metadata, noise, soundscape, sources, timer, titles, tonal, visual

ROOT = Path(__file__).resolve().parent.parent
HISTORY = ROOT / "history.json"


def load_history() -> list:
    if HISTORY.exists():
        return json.loads(HISTORY.read_text(encoding="utf-8"))
    return []


FAMILY = {"fireplace": "fireplace", "ocean": "ocean", "waterfall": "waterfall", "binaural": "binaural",
          "frequency": "binaural", "brown_noise": "noise", "pink_noise": "noise", "green_noise": "noise",
          "white_noise": "noise",
          # sons pour endormir les bébés (01/12/2026, consigne claude/consigne-agent-web-bebe.md)
          "baby_white": "baby", "baby_womb": "baby", "baby_shush": "baby", "baby_fan": "baby",
          "baby_shh_white": "shh", "baby_shh_rain": "shh", "baby_shh_heart": "shh",      # « SHHH… » (02/01/2027)
          # nouveaux styles (23/12/2026)
          "blizzard": "winter", "snowfire": "winter", "study_rain": "study", "study_noise": "study"}
# toutes les autres ambiances = « rain »
FAMILIES = ("shh", "winter", "rain", "study", "binaural", "fireplace", "baby", "noise", "ocean", "waterfall")
STATS = ROOT / "stats" / "daily.json"


def family_of(theme: str | None) -> str:
    return FAMILY.get(theme, "rain")


def performance_weights(cfg: dict, history: list, shorts: list, stats: dict | None = None,
                        now: datetime | None = None) -> dict:
    """Poids automatique par famille d'après les vues réelles (stats/daily.json, relevé chaque jour).

    - Vidéos 8 h : vues par semaine d'ancienneté (une vidéo ancienne n'est pas avantagée).
    - Shorts : vues totales (ils font l'essentiel de leurs vues en 48 h), comptées à 15 %
      (beaucoup de vues courtes ; ce sont les vidéos longues qui rapportent des heures de visionnage).
    - Peu de données = prudence : chaque moyenne est tirée vers la moyenne de la chaîne (2 vidéos
      « fictives »), si bien qu'une famille sans chiffres vaut la moyenne et qu'un seul bon Short ne suffit pas.
    Poids auto de 1 à 3, multiplié par le choix manuel de config.yaml (family_weight)."""
    manual = {f: 1.0 for f in FAMILIES}
    manual.update({k: float(v) for k, v in (cfg.get("family_weight") or {}).items() if k in manual})
    if stats is None:
        stats = json.loads(STATS.read_text(encoding="utf-8")) if STATS.exists() else {}
    days = sorted(stats)
    if not days:
        return manual
    views = {vid: int(v.get("views", 0)) for vid, v in stats[days[-1]].get("videos", {}).items()}
    now = now or datetime.now(timezone.utc)

    def age(entry: dict) -> float:
        return (now - datetime.fromisoformat(entry["date"])).total_seconds() / 86400

    longs = {f: [views[h["video_id"]] / max(3.0, age(h)) * 7 for h in history
                 if family_of(h.get("theme")) == f and h.get("hours", 0) >= 1 and h["video_id"] in views]
             for f in FAMILIES}
    shs = {f: [views[sh["video_id"]] for sh in shorts
               if family_of(sh.get("theme")) == f and sh["video_id"] in views and age(sh) >= 2]
           for f in FAMILIES}

    def shrunk(groups: dict) -> dict:
        allv = [x for g in groups.values() for x in g]
        g = sum(allv) / len(allv) if allv else 0.0
        return {f: (sum(v) + 2 * g) / (len(v) + 2) for f, v in groups.items()}

    lg, sg = shrunk(longs), shrunk(shs)
    score = {f: lg[f] + 0.15 * sg[f] for f in FAMILIES}
    top = max(score.values())
    if top <= 0:
        return manual
    return {f: round((1 + 2 * score[f] / top) * manual[f], 2) for f in FAMILIES}


def _variant_count(v: dict, history: list) -> int:
    """Nombre de vidéos déjà publiées pour cette variante précise."""
    def same(h: dict) -> bool:
        return (h.get("theme") == v["theme"] and bool(h.get("black")) == bool(v.get("black"))
                and bool(h.get("thunder")) == bool(v.get("thunder"))
                and (h.get("hz") or None) == (float(v["hz"]) if v.get("hz") else None)
                and (h.get("bed") or None) == (v.get("bed") or None)
                and (h.get("timer") or None) == (v.get("timer") or None)
                and bool(h.get("theta")) == bool(v.get("theta")))
    return sum(1 for h in history if same(h))


def pick_variant(cfg: dict, history: list, shorts: list | None = None) -> dict:
    """Choix de la prochaine vidéo 8 h.

    - 23/12 : on compte les 21 dernières vidéos (balance_window) et non plus toute l'histoire de la chaîne :
      la pluie (faite surtout début novembre) n'était plus jamais choisie alors que c'est la plus demandée.
    - Saison (config « season ») : une famille peut n'être active que certains mois (hiver : novembre à février).
    - Équilibrage (06/11) : famille qui a le moins de vidéos par rapport à son poids.
    - Poids automatique (14/11) : les familles les plus regardées reçoivent plus de vidéos.
    - Variété (14/11) : jamais deux jours de suite la même famille (important pour l'audience et
      pour l'examen « contenu répétitif » du Programme Partenaire).
    Dans une famille : la variante de config.yaml la moins publiée (dans l'ordre du fichier)."""
    counts = {f: 0 for f in FAMILIES}
    for h in [h for h in history if h.get("hours", 0) >= 1][-int(cfg.get("balance_window", 21)):]:
        counts[family_of(h.get("theme"))] += 1
    month = datetime.now(timezone.utc).month
    off = {f for f, months in (cfg.get("season") or {}).items() if month not in months}
    weight = performance_weights(cfg, history, shorts or [])
    have = {family_of(v["theme"]) for v in cfg["variants"]} - off
    longs = [h for h in history if h.get("hours", 0) >= 1]
    last = family_of(longs[-1].get("theme")) if longs else None
    pool = [f for f in FAMILIES if f in have and f != last] or [f for f in FAMILIES if f in have]
    family = min(pool, key=lambda f: ((counts[f] + 0.5) / weight[f], FAMILIES.index(f)))
    options = [v for v in cfg["variants"] if family_of(v["theme"]) == family]
    # un seul écran noir par ambiance : on retire les variantes « black » déjà faites
    options = [v for v in options if not (v.get("black") and any(
        h.get("black") and h.get("theme") == v["theme"] for h in history))] or options
    print(f"Vidéos par famille : {counts} — poids : {weight} — hier : {last} → {family}", flush=True)
    return min(options, key=lambda v: _variant_count(v, history))


def step(msg: str, t0: list) -> None:
    now = time.time()
    print(f"[{now - t0[0]:6.0f} s] {msg}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=float, default=None)
    ap.add_argument("--dry-run", action="store_true", help="génère sans publier")
    ap.add_argument("--out", default="out")
    ap.add_argument("--theme", default=None, help="force une ambiance (ex. fireplace)")
    ap.add_argument("--thunder", action="store_true", help="avec --theme : ajoute du tonnerre lointain")
    ap.add_argument("--black", action="store_true", help="version écran noir (son seul, image noire)")
    ap.add_argument("--hz", type=float, default=None, help="frequency : fréquence de référence (432, 528, 396)")
    ap.add_argument("--beat", type=float, default=None, help="binaural : battement en Hz (10 alpha, 6 thêta, 2.5 delta)")
    ap.add_argument("--bed", choices=["rain", "ocean"], default=None, help="frequency : fond nature discret")
    ap.add_argument("--theta", action="store_true", help="frequency : annoncer le battement thêta (titre)")
    ap.add_argument("--timer", default=None, help="study_* : travail/pause x tours, ex. 25/5x4")
    ap.add_argument("--force", action="store_true", help="ignore le plafond quotidien (exceptionnel)")
    args = ap.parse_args()

    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    history = load_history()
    shorts_file = ROOT / "shorts.json"
    all_shorts = json.loads(shorts_file.read_text(encoding="utf-8")) if shorts_file.exists() else []
    if not args.dry_run and not args.force:
        # plafond déclaré à Google : 3 publications par « jour de quota » (minuit heure du Pacifique)
        from zoneinfo import ZoneInfo
        pt = ZoneInfo("America/Los_Angeles")
        today = datetime.now(pt).date()
        shorts_file = ROOT / "shorts.json"   # les Shorts comptent aussi dans le plafond déclaré à Google
        shorts = json.loads(shorts_file.read_text(encoding="utf-8")) if shorts_file.exists() else []
        done = [h for h in history + shorts if datetime.fromisoformat(h["date"]).astimezone(pt).date() == today]
        cap = int(cfg.get("max_per_day", 3))
        if cfg.get("max_per_day_alt") and today.toordinal() % 2 == 0:
            cap = int(cfg["max_per_day_alt"])   # même règle que les Shorts (src/short.py, _cap)
        if len(done) >= cap:
            print(f"::notice::Déjà {len(done)} publications aujourd'hui (plafond {cap}) : rien de publié.")
            return
    variant = pick_variant(cfg, history, all_shorts)
    if args.theme:
        if args.theme not in cfg["themes"] or args.theme == "thunder_sound":
            raise SystemExit(f"Ambiance inconnue : {args.theme}")
        variant = {"theme": args.theme, "thunder": args.thunder}
        if args.theme == "binaural":
            variant["beat"] = args.beat or 10
        if args.theme == "frequency":
            variant["hz"] = args.hz or 432
            variant["bed"] = args.bed
            variant["theta"] = args.theta
        if args.theme.startswith("study"):
            variant["timer"] = args.timer or "25/5x4"
    black = args.black or bool(variant.get("black"))
    if black and any(h.get("black") and h.get("theme") == variant["theme"] for h in history):
        # règle du propriétaire (06/11) : un seul écran noir par ambiance
        raise SystemExit(f"Un écran noir existe déjà pour l'ambiance « {variant['theme']} » : publication annulée.")
    theme, thunder = variant["theme"], bool(variant["thunder"])
    baby_mode = cfg["themes"][theme].get("mode") == "baby"
    if baby_mode:
        thunder = False   # bébé : jamais de tonnerre ni d'événement soudain
    # durée : option --hours, sinon celle de l'ambiance (bébé : 10 h), sinon config.yaml
    hours = args.hours if args.hours is not None else float(cfg["themes"][theme].get("hours", cfg["hours"]))
    blocks, tm = None, None
    if variant.get("timer"):       # minuteur d'étude : la durée vient du nombre de tours
        tm = titles.parse_timer(variant["timer"])
        unit = 60
        if args.hours is not None and args.hours < 1:      # test : mêmes blocs, en accéléré
            unit = max(1, int(args.hours * 3600 / ((tm[0] + tm[1]) * tm[2])))
        blocks = timer.schedule(tm[0] * unit, tm[1] * unit, tm[2])
        hours = blocks[-1][3] / 3600
    seconds = int(round(hours * 3600))
    beat = float(variant.get("beat", 10)) if theme == "binaural" else None
    hz = float(variant.get("hz", 432)) if theme == "frequency" else None
    bed = variant.get("bed") if theme == "frequency" else None
    theta = bool(variant.get("theta")) if theme == "frequency" else False
    seed = int(time.time()) % 1_000_000
    rng = random.Random(seed)
    t0 = [time.time()]

    recent = history[-6:]
    avoid_clips = {i for h in recent for i in h.get("clip_ids", [])}
    avoid_sounds = {i for h in recent for i in h.get("sound_ids", [])}
    blocked = {int(i) for i in cfg.get("blocked_clips") or []}

    out = Path(args.out)
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    # pour l'alerte d'échec : ambiance choisie, lisible par le workflow
    (out / "choice.txt").write_text(
        theme + (f" {beat:g} Hz" if beat else "") + (f" {hz:g} Hz" if hz else "") + (f" + {bed}" if bed else "") + (" + orage" if thunder else "") + (" écran noir" if black else ""),
        encoding="utf-8")
    step(f"Ambiance « {theme} », battement={beat}, tonnerre={thunder}, écran noir={black}, {hours:g} h, graine {seed}", t0)

    # 1. Médias réels
    tcfg = cfg["themes"][theme]
    if bed:   # musique de fréquences + fond nature : images et sons de ce fond
        tcfg = {**tcfg, **tcfg["beds"][bed]}
    n_clips = 2 if black else int(cfg.get("clips_per_video", 8))  # écran noir : clips pour la miniature seulement
    # 28/12 : on télécharge des plans en trop, puis src/clips.py garde les meilleurs qui vont ensemble
    n_try = 3 if black else int(cfg.get("clips_to_try", 14))
    queries = rng.sample(tcfg["video"], len(tcfg["video"]))
    must = set(tcfg.get("must") or [])
    light_max = float(tcfg.get("light_max", cfg.get("light_max", 95)))
    clips = sources.video_clips(queries[0], n_try, assets, rng, avoid_clips, blocked, must)
    for q in queries[1:]:
        if len(clips) >= n_try - 3:
            break
        clips += sources.video_clips(q, n_try - len(clips), assets, rng,
                                     avoid_clips | {c["id"] for c in clips}, blocked, must)
    clips = list({c["id"]: c for c in clips}.values())
    if not black:
        clips = clipsort.select(clips, n_clips, no_green=bool(tcfg.get("no_green")), sheet=str(out / "clips.jpg"),
                                ceiling=light_max)
    if len(clips) < (1 if black else 3):
        raise SystemExit("Pas assez de clips vidéo exploitables.")
    tonal_mode = tcfg.get("mode") == "tonal"
    noise_mode = tcfg.get("mode") == "noise"       # bruit coloré synthétisé : aucun enregistrement
    # bébé : seul le ventilateur utilise de vrais enregistrements, les autres sons sont calculés
    synth_only = noise_mode or (tonal_mode and not bed) or (baby_mode and tcfg.get("kind") not in ("fan", "shh_rain"))
    sounds = [] if synth_only else sources.freesound_sounds(
        rng.choice(tcfg["sound"]), int(cfg.get("sounds_per_video", 5)), assets, rng, avoid=avoid_sounds)
    if baby_mode and tcfg.get("kind") in ("fan", "shh_rain"):
        # ventilateur : on ne garde que les enregistrements réguliers (pas d'allumage, de claquement, d'oscillation)
        for q in tcfg["sound"]:
            steady = [s for s in sounds if baby.steadiness(s["path"]) <= 1.5]
            print(f"Son régulier : {len(steady)}/{len(sounds)} enregistrements réguliers", flush=True)
            if len(steady) >= 3:
                break
            sounds = steady + sources.freesound_sounds(q, 5, assets, rng,
                                                       avoid=avoid_sounds | {s["id"] for s in sounds})
        sounds = [s for s in sounds if baby.steadiness(s["path"]) <= 1.5]
        if len(sounds) < 2:
            raise SystemExit("Son bébé : pas assez d'enregistrements réguliers sur Freesound. Rien n'est publié.")
    if not synth_only and not baby_mode and len(sounds) < 3:
        sounds += sources.freesound_sounds(tcfg.get("fallback_sound", "rain"), 5 - len(sounds), assets, rng,
                                           avoid=avoid_sounds | {s["id"] for s in sounds})
    layer = []       # 2e couche sonore réelle (ex. vent de tempête derrière le feu)
    if tcfg.get("layer"):
        for q in tcfg["layer"]["sound"]:
            layer += sources.freesound_sounds(q, 3 - len(layer), assets, rng, avoid={s["id"] for s in layer})
            if len(layer) >= 2:
                break
        if not layer:
            raise SystemExit("Couche sonore introuvable sur Freesound : le titre ne serait pas tenu. Rien n'est publié.")
    thunders = []
    if thunder:
        thunders = sources.freesound_sounds(rng.choice(cfg["themes"]["thunder_sound"]), 3, assets, rng, min_dur=8)
    step("Médias téléchargés", t0)

    # 2. Vidéo : clips normalisés → segment bouclable (sauf écran noir)
    segment = str(out / "segment.mp4")
    if black:
        frame = footage.frame(clips[0]["path"], 3.0, str(out / "frame.png"))
    else:
        light = clipsort.even_light(clips, light_max)
        norm = [footage.normalize(c["path"], str(assets / f"n{i}.mp4"),
                                  ",".join(f for f in (light.get(c["id"]), tcfg.get("vf_extra")) if f) or None)
                for i, c in enumerate(clips)]
        seg_target = min(int(cfg.get("segment_minutes", 15) * 60), max(60, seconds))
        loop_len = footage.build_segment(norm, seg_target, segment, rng,
                                         tcfg.get("video_maxrate", cfg.get("video_maxrate", "3M")))
        step(f"Segment vidéo de {loop_len / 60:.1f} min prêt", t0)

    # 3. Son : mixage des enregistrements réels
    audio = str(out / "audio.m4a")
    if tonal_mode and bed:
        music, nature = str(out / "music.m4a"), str(out / "nature.m4a")
        tonal.render(seconds, music, seed, f0=hz, beat=float(tcfg.get("binaural_beat", 6)))
        soundscape.mix([s["path"] for s in sounds], [], seconds, nature, seed)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", music, "-i", nature, "-filter_complex",
                        f"[1:a]volume={float(tcfg.get('level', 0.4))}[n];[0:a][n]amix=inputs=2:normalize=0[a]",
                        "-map", "[a]", "-c:a", "aac", "-b:a", "192k", audio], check=True)
        Path(music).unlink(missing_ok=True)
        Path(nature).unlink(missing_ok=True)
    elif tonal_mode:
        tonal.render(seconds, audio, seed, f0=hz, beat=float(tcfg.get("binaural_beat", 6)))
    elif noise_mode:
        noise.render(seconds, audio, seed, color=tcfg["color"])
    elif baby_mode:
        if tcfg["kind"] in ("fan", "shh_rain"):
            raw, rain = str(out / "fan_raw.m4a"), str(out / "rain_bed.m4a")
            soundscape.mix([s["path"] for s in sounds], [], seconds, raw, seed, steady=True)
            baby.safety_pass(raw, audio if tcfg["kind"] == "fan" else rain, seconds,
                             **({} if tcfg["kind"] == "fan" else {"fade_in": 0.1, "target_rms": 0.045}))
            Path(raw).unlink(missing_ok=True)
            if tcfg["kind"] == "shh_rain":
                baby.render(seconds, audio, seed, "shh_rain", bed=rain)
                Path(rain).unlink(missing_ok=True)
        else:
            baby.render(seconds, audio, seed, tcfg["kind"])
        level = baby.check_level(audio)
        print(f"Contrôle du volume (bébé) : {level}", flush=True)
        if not level["ok"]:
            raise SystemExit(f"Son bébé refusé : pic de volume détecté ({level}). Rien n'est publié.")
    else:
        soundscape.mix([s["path"] for s in sounds], [s["path"] for s in thunders], seconds, audio, seed,
                       beat=beat, carrier=float(tcfg.get("carrier_hz", 200)),
                       bed_gain=float(tcfg.get("bed_gain", 1.0)))
    if layer:
        base, wind, both = str(out / "base.m4a"), str(out / "layer.m4a"), audio
        Path(audio).rename(base)
        soundscape.mix([s["path"] for s in layer], [], seconds, wind, seed + 1)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", base, "-i", wind, "-filter_complex",
                        f"[1:a]volume={float(tcfg['layer'].get('level', 0.5))}[n];[0:a][n]amix=inputs=2:normalize=0,alimiter=limit=0.8:level=0[a]",
                        "-map", "[a]", "-c:a", "aac", "-b:a", "192k", both], check=True)
        Path(base).unlink(missing_ok=True)
        Path(wind).unlink(missing_ok=True)
    if blocks:
        plain = str(out / "plain.m4a")
        Path(audio).rename(plain)
        timer.add_chimes(plain, blocks, audio)
        Path(plain).unlink(missing_ok=True)
    step("Paysage sonore mixé", t0)

    # 4. Miniature + textes
    if not black:      # la meilleure de 12 images (nette, lumineuse, colorée) au lieu d'une image au hasard
        shots = [footage.frame(segment, 3 + i * max(1.0, loop_len - 8) / 11, str(out / f"shot{i}.png")) for i in range(12)]
        Path(max(shots, key=visual.frame_score)).replace(out / "frame.png")
        for f in shots:
            Path(f).unlink(missing_ok=True)
        frame = str(out / "frame.png")
    meta = metadata.build(theme, thunder, hours, seed, clips, sounds + layer + thunders, black=black, beat=beat, hz=hz,
                          bed=bed, theta=theta, timer=tm, blocks=blocks)
    # 23/12 : titre jamais utilisé et nouvelle miniature (src/titles.py)
    this = {"theme": theme, "thunder": thunder, "black": black, "beat": beat, "hz": hz, "bed": bed, "theta": theta,
            "timer": variant.get("timer"), "hours": hours}
    same = sum(1 for h in history if titles.key_of(h) == titles.key_of(this))
    renamed = ROOT / "stats" / "refresh.json"      # anciennes vidéos renommées le 23/12
    used = {h["title"] for h in history} | ({v["new"] for v in json.loads(renamed.read_text(encoding="utf-8")).values()
                                             if v.get("new")} if renamed.exists() else set())
    meta.update(titles.pick(this, used, same))
    playlist_for_theme = tcfg["playlist"] if "playlist" in tcfg else cfg.get("playlist_id")
    meta["description"] = metadata.add_links(meta["description"], theme, playlist_for_theme)
    meta["localizations"] = {"ar": metadata.arabic(theme, thunder, hours, black, playlist_for_theme, beat=beat, hz=hz,
                                                     bed=bed, theta=theta)}
    meta["clips"] = [{"id": c["id"], "page": c.get("page", "")} for c in clips]
    meta["localizations"]["ar"]["title"] = re.sub(r"\s*\(20\d\d\)$", "", meta["localizations"]["ar"]["title"])
    thumb = str(out / "thumb.jpg")
    if meta.get("poster"):
        visual.poster(*meta["poster"], thumb, seed=seed)
    elif theme.startswith("study") and tm:
        visual.timer_thumbnail(frame, tm[0], "STUDY WITH RAIN" if theme == "study_rain" else "FOCUS + BROWN NOISE", thumb,
                               meta["badge"])
    else:
        visual.thumbnail(frame, meta["thumb_line1"], meta["thumb_line2"], thumb, meta["badge"], meta["accent"])
    (out / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.rmtree(assets, ignore_errors=True)  # libère le disque avant l'assemblage final

    # 5. Assemblage final (copie directe, sans réencodage)
    video = str(out / "video.mp4")
    welcome = titles.welcome(theme) if cfg.get("welcome", True) else None      # invitation à s'abonner, 3 à 13 s
    if black:
        footage.black_mux(audio, seconds, video, welcome)
    elif blocks:
        ass = str(out / "timer.ass")
        timer.write_ass(blocks, tm[2], ass, welcome)
        timer.mux(segment, audio, ass, seconds, video, tcfg.get("video_maxrate", cfg.get("video_maxrate", "3M")))
    else:
        footage.final_mux(segment, audio, seconds, video, welcome, tcfg.get("video_maxrate", cfg.get("video_maxrate", "3M")))
    step(f"Vidéo finale : {Path(video).stat().st_size / 1e9:.2f} Go", t0)

    if args.dry_run:
        print("Mode test : pas de publication.")
        return

    from . import upload
    if not upload.credentials_available():
        raise SystemExit("Identifiants YouTube absents (secrets YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN).")
    Path(segment).unlink(missing_ok=True)
    up_cfg = dict(cfg)
    if "playlist" in tcfg:
        up_cfg["playlist_id"] = tcfg["playlist"]
    if tcfg.get("no_extra"):          # bébé : pas dans la playlist anxiété (public différent)
        up_cfg["extra_playlists"] = []
    video_id = upload.upload(video, thumb, meta, up_cfg)
    entry = {
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "video_id": video_id,
        "title": meta["title"],
        "hours": hours,
        "seed": seed,
        "theme": theme,
        "thunder": thunder,
        "black": black,
        "beat": beat,
        "hz": hz,
        "bed": bed,
        "theta": theta,
        "timer": variant.get("timer"),
        "clip_ids": [c["id"] for c in clips],
        "sound_ids": [s["id"] for s in sounds + layer],
    }
    (out / "history_entry.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2), encoding="utf-8")
    history.append(entry)
    HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    step("Terminé", t0)


if __name__ == "__main__":
    main()
