"""Minuteur d'étude (Pomodoro) incrusté dans l'image + carillon doux aux changements (23/12/2026)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

from . import footage

SR = 44100
FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def schedule(focus_s: int, rest_s: int, rounds: int) -> list[tuple[str, int, int, int]]:
    """[(« focus » | « break », n° du tour, début, fin)] ; la dernière pause est gardée."""
    out, t = [], 0
    for k in range(1, rounds + 1):
        out.append(("focus", k, t, t + focus_s))
        out.append(("break", k, t + focus_s, t + focus_s + rest_s))
        t += focus_s + rest_s
    return out


def _t(s: int) -> str:
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}.00"


def write_ass(blocks: list, rounds: int, dest: str, intro: tuple[str, str] | None = None) -> None:
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Clock,Montserrat Black,330,&H10FFFFFF,&H00FFFFFF,&H60000000,&H80000000,0,0,0,0,100,100,2,0,1,5,3,5,0,0,0,1
Style: Label,Montserrat Black,64,&H10FFFFFF,&H00FFFFFF,&H60000000,&H80000000,0,0,0,0,100,100,6,0,1,3,2,5,0,0,0,1
""" + footage.INTRO_STYLE + """
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for kind, k, a, b in blocks:
        color = r"\1c&H96FF96&" if kind == "focus" else r"\1c&H5CD6FF&"      # vert = travail, jaune = pause
        label = f"FOCUS {k} OF {rounds}" if kind == "focus" else ("BREAK" if k < rounds else "WELL DONE")
        lines.append(f"Dialogue: 0,{_t(a)},{_t(b)},Label,,0,0,0,,{{\\pos(960,330){color}}}{label}")
        for s in range(a, b):
            left = b - s
            lines.append(f"Dialogue: 1,{_t(s)},{_t(s + 1)},Clock,,0,0,0,,{{\\pos(960,560)}}{left // 60:02d}:{left % 60:02d}")
    Path(dest).write_text(head + "\n".join(lines) + "\n" + (footage.intro_events(intro) if intro else ""), encoding="utf-8")


def add_chimes(audio: str, blocks: list, dest: str) -> None:
    """Carillon doux (2 notes, 3 s) à chaque changement de bloc, sauf au tout début."""
    t = np.arange(3 * SR) / SR
    x = sum(g * np.sin(2 * np.pi * f * np.maximum(t - d, 0)) * np.exp(-np.maximum(t - d, 0) / 0.7) * (t >= d)
            for f, g, d in ((528, .16, 0), (792, .09, 0), (660, .14, .35), (990, .07, .35)))
    x *= np.clip(t / 0.01, 0, 1)
    raw = str(Path(dest).with_suffix(".chime.raw"))
    np.repeat((x * 32767).astype("<i2")[:, None], 2, axis=1).tofile(raw)
    starts = [a for _, _, a, _ in blocks if a > 0]
    n = len(starts)
    fc = f"[1:a]asplit={n}" + "".join(f"[c{i}]" for i in range(n)) + ";"
    fc += "".join(f"[c{i}]adelay={s * 1000}:all=1[d{i}];" for i, s in enumerate(starts))
    fc += "[0:a]" + "".join(f"[d{i}]" for i in range(n)) + f"amix=inputs={n + 1}:normalize=0:duration=first[a]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", audio, "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", raw,
                    "-filter_complex", fc, "-map", "[a]", "-c:a", "aac", "-b:a", "192k", dest], check=True)
    Path(raw).unlink(missing_ok=True)


def mux(segment: str, audio: str, ass: str, seconds: int, dest: str, maxrate: str = "3M") -> None:
    """Réencodage complet (le minuteur change chaque seconde) : ≈ 30 à 45 min pour 2 h sur GitHub."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stats", "-stats_period", "60", "-stream_loop", "-1", "-i", segment,
                    "-i", audio, "-map", "0:v", "-map", "1:a", "-vf", f"ass={ass}:fontsdir={FONTS}",
                    "-c:v", "libx264", "-preset", "superfast", "-crf", "23", "-maxrate", maxrate, "-bufsize", "6M",
                    "-g", "60", "-pix_fmt", "yuv420p", "-c:a", "copy", "-t", str(seconds), dest], check=True)
