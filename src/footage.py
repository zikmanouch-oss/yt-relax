"""Montage vidéo à partir de vrais clips de pluie.

1. Chaque clip (trié par src/clips.py) est mis au format 1920×1080, 30 i/s, sans son.
2. On compose un segment long (≈ 15 min) : extraits tirés au hasard,
   enchaînés par fondus lents. Le segment se termine sur l'image exacte
   par laquelle il commence → la boucle est invisible.
3. Le segment est répété (copie directe, sans réencodage) sur toute la durée.
4. Les 16 premières secondes portent une courte invitation à s'abonner (28/12/2026) : l'écran de fin d'une vidéo
   de 8 h n'est presque jamais vu, la durée moyenne regardée est de 16 min.
"""
from __future__ import annotations

import json
import random
import subprocess
from pathlib import Path

FPS = 30
XFADE = 3.0  # durée des fondus entre extraits (s)
KEY_S = 2    # une image clé toutes les 2 s exactement : on peut couper à la seconde paire sans réencoder
INTRO_S = 16  # début réencodé avec le texte
FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def _x264(maxrate: str) -> list[str]:
    """Mêmes réglages pour le segment et l'introduction (indispensable pour les mettre bout à bout).
    « medium » + aq-mode 3 : même poids que « veryfast », mais ciels et scènes sombres bien plus propres."""
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", maxrate, "-bufsize", "6M",
            "-x264-params", "aq-mode=3:scenecut=0", "-g", str(FPS * KEY_S), "-keyint_min", str(FPS * KEY_S),
            "-pix_fmt", "yuv420p"]


def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def probe_duration(path: str) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                         check=True, capture_output=True, text=True).stdout
    return float(json.loads(out)["format"]["duration"])


def normalize(src: str, dest: str, vf_extra: str | None = None) -> str:
    """vf_extra : filtre ajouté (ex. bébé : image assombrie et désaturée, pas de lumière vive la nuit)."""
    vf = f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps={FPS}"
    if vf_extra:
        vf += "," + vf_extra
    _run(["ffmpeg", "-y", "-v", "error", "-i", src, "-an",
          "-vf", vf + ",format=yuv420p",
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", dest])
    return dest


def build_segment(clips: list[str], target_s: int, dest: str, rng: random.Random,
                  maxrate: str = "3M") -> float:
    durs = [probe_duration(c) for c in clips]
    occ, total, last = [], 0.0, -1
    while total < target_s:
        i = rng.choice([k for k in range(len(clips)) if k != last] or [0])
        d = durs[i]
        length = min(d - 0.2, rng.uniform(26, 55))
        if length < XFADE * 2 + 1:
            last = i
            continue
        start = rng.uniform(0, max(0.0, d - length - 0.1))
        occ.append((i, start, length))
        total += length - XFADE
        last = i
    # retour sur le premier extrait, même point de départ → raccord parfait
    i0, s0, _ = occ[0]
    occ.append((i0, s0, XFADE + 1.0))

    inputs, filters = [], []
    for k, (i, s, l) in enumerate(occ):
        inputs += ["-ss", f"{s:.3f}", "-t", f"{l:.3f}", "-i", clips[i]]
        filters.append(f"[{k}:v]settb=AVTB,setpts=PTS-STARTPTS,fps={FPS}[s{k}]")
    prev, offset = "s0", 0.0
    for k in range(1, len(occ)):
        offset += occ[k - 1][2] - XFADE
        filters.append(f"[{prev}][s{k}]xfade=transition=fade:duration={XFADE}:offset={offset:.3f}[x{k}]")
        prev = f"x{k}"
    loop_len = offset  # début du dernier fondu
    filters.append(f"[{prev}]trim=start={XFADE}:duration={loop_len:.3f},setpts=PTS-STARTPTS[out]")

    script = Path(dest).with_suffix(".filter")
    script.write_text(";\n".join(filters), encoding="utf-8")
    _run(["ffmpeg", "-y", "-v", "error", "-stats", "-stats_period", "60", *inputs,
          "-filter_complex_script", str(script), "-map", "[out]",
          *_x264(maxrate), dest])
    return loop_len


def frame(video: str, at_s: float, dest: str) -> str:
    _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at_s:.2f}", "-i", video, "-frames:v", "1", dest])
    return dest


def intro_events(lines: tuple[str, str], dim: bool = False) -> str:
    """Deux lignes en bas de l'image, de 3 à 13 s, avec fondus (format ASS, 1920×1080)."""
    a = "&H70FFFFFF" if dim else "&H18FFFFFF"
    out = ""
    for text, y, size in ((lines[0], 895, 46), (lines[1], 966, 60)):
        out += (f"Dialogue: 2,0:00:03.00,0:00:13.00,Intro,,0,0,0,,{{\\pos(960,{y})\\fs{size}\\1a{a[:4]}&"
                f"\\fad(1200,1500)}}{text}\n")
    return out


INTRO_STYLE = ("Style: Intro,Montserrat,48,&H00FFFFFF,&H00FFFFFF,&H90000000,&HA0000000,-1,0,0,0,100,100,1,0,1,2,2,5,"
               "0,0,0,1\n")


def _write_intro(lines: tuple[str, str], dest: str, dim: bool = False) -> str:
    fields = ("Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
              "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
              "MarginR, MarginV, Encoding")
    Path(dest).write_text(
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n\n[V4+ Styles]\nFormat: " + fields + "\n"
        + INTRO_STYLE + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        + intro_events(lines, dim), encoding="utf-8")
    return dest


def final_mux(segment: str, audio: str, seconds: int, dest: str, intro: tuple[str, str] | None = None,
              maxrate: str = "3M") -> None:
    """Segment répété sans réencodage ; avec « intro », seules les 16 premières secondes sont réencodées."""
    src = ["-stream_loop", "-1", "-i", segment]
    if intro:
        d = Path(dest).parent
        ass = _write_intro(intro, str(d / "intro.ass"))
        head, tail, listing = d / "head.mp4", d / "tail.mp4", d / "concat.txt"
        _run(["ffmpeg", "-y", "-v", "error", "-i", segment, "-t", str(INTRO_S), "-an",
              "-vf", f"ass={ass}:fontsdir={FONTS}", *_x264(maxrate), str(head)])
        _run(["ffmpeg", "-y", "-v", "error", "-ss", str(INTRO_S), "-i", segment, "-an", "-c", "copy", str(tail)])
        loops = int(seconds / max(1.0, probe_duration(segment))) + 2
        files = [head, tail] + [Path(segment)] * loops
        listing.write_text("".join(f"file '{f.resolve()}'\n" for f in files), encoding="utf-8")
        src = ["-f", "concat", "-safe", "0", "-i", str(listing)]
    _run(["ffmpeg", "-y", "-v", "error", "-stats", "-stats_period", "60", *src, "-i", audio,
          "-map", "0:v", "-map", "1:a", "-c", "copy", "-t", str(seconds), dest])


def black_mux(audio: str, seconds: int, dest: str, intro: tuple[str, str] | None = None) -> None:
    """Écran noir 1080p à 1 image/s + son : fichier léger, rendu en quelques minutes. Texte d'accueil gris, discret."""
    vf = []
    if intro:
        ass = _write_intro(intro, str(Path(dest).parent / "intro.ass"), dim=True)
        vf = ["-vf", f"ass={ass}:fontsdir={FONTS}"]
    _run(["ffmpeg", "-y", "-v", "error", "-stats", "-stats_period", "60",
          "-f", "lavfi", "-i", "color=c=black:s=1920x1080:r=1", "-i", audio, *vf,
          "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
          "-crf", "30", "-pix_fmt", "yuv420p", "-g", "60", "-c:a", "copy", "-t", str(seconds), dest])
