"""Miniature YouTube à partir d'une image de la vidéo.

23/12/2026 : nouveau modèle. L'ancien (petit texte centré sur image assombrie) faisait 2,5 % de clics.
Image éclaircie, deux mots très gros à gauche (lisibles sur téléphone et sur TV), une couleur par
ambiance, durée en haut à droite (le coin bas droit est caché par la durée affichée par YouTube).
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_CANDIDATES = [
    str(FONTS / "Montserrat-900.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
ACCENT = {"rain": (120, 214, 255), "fire": (255, 178, 62), "winter": (190, 230, 255), "music": (255, 214, 92),
          "noise": (255, 170, 110), "water": (110, 240, 220), "baby": (255, 226, 130), "study": (150, 255, 150)}


def _font(size: int) -> ImageFont.ImageFont:
    for f in FONT_CANDIDATES:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def frame_score(path: str) -> float:
    """Image nette, colorée et ni trop sombre ni brûlée = meilleure miniature."""
    a = np.asarray(Image.open(path).convert("RGB").resize((320, 180)), np.float32)
    lum = a.mean(axis=2)
    color = float((a.max(axis=2) - a.min(axis=2)).mean())
    bright = 1 - min(1.0, abs(float(lum.mean()) - 105) / 105)
    burnt = float((lum > 243).mean())      # zones brûlées (flammes blanches, ciel cramé)
    right = float(lum[:, 170:].std())      # le texte couvre la gauche : le sujet doit être à droite
    return 0.5 * float(lum.std()) + 0.7 * right + 0.6 * color + 45 * bright - 420 * burnt


def _fit(d: ImageDraw.ImageDraw, text: str, size: int, width: int) -> ImageFont.ImageFont:
    while d.textlength(text, font=_font(size)) > width and size > 40:
        size -= 4
    return _font(size)


def thumbnail(frame_path: str, line1: str, line2: str, path: str, badge: str = "", accent: str = "rain") -> None:
    img = Image.open(frame_path).convert("RGB")
    scale = max(1280 / img.width, 720 / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    x0, y0 = (img.width - 1280) // 2, (img.height - 720) // 2
    img = img.crop((x0, y0, x0 + 1280, y0 + 720))
    arr = np.asarray(img, np.float32) / 255
    mean = float(arr.mean())
    if mean < 0.36:      # scène de nuit : on remonte les tons moyens, sinon la miniature est noire
        arr = arr ** max(0.55, np.log(0.36) / np.log(max(mean, 0.05)))
    img = Image.fromarray((arr * 255).clip(0, 255).astype(np.uint8))
    img = ImageEnhance.Contrast(ImageEnhance.Color(img).enhance(1.3)).enhance(1.1)
    # ombre à gauche seulement, derrière le texte
    xx = np.linspace(0, 1, 1280)[None, :]
    shade = 1 - 0.72 * np.clip(1 - xx / 0.72, 0, 1) ** 0.8
    img = Image.fromarray((np.asarray(img, np.float32) * shade[..., None]).clip(0, 255).astype(np.uint8)).convert("RGBA")

    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    f1, f2 = _fit(d, line1, 215, 1000), _fit(d, line2, 215, 1000)
    h1, h2 = f1.size, f2.size
    y = (720 - (h1 + h2) * 1.0) / 2 - 24
    for text, f, col in ((line1, f1, (255, 255, 255)), (line2, f2, ACCENT.get(accent, ACCENT["rain"]))):
        d.text((56 + 5, y + 7), text, font=f, fill=(0, 0, 0, 190), stroke_width=7, stroke_fill=(0, 0, 0, 150))
        d.text((56, y), text, font=f, fill=(*col, 255), stroke_width=4, stroke_fill=(0, 0, 0, 230))
        y += f.size * 1.02
    if badge:
        fb = _fit(d, badge, 62, 620)
        w = d.textlength(badge, font=fb)
        d.rounded_rectangle((1280 - w - 92, 34, 1280 - 36, 34 + fb.size + 40), 22, fill=(0, 0, 0, 185))
        d.text((1280 - w - 64, 34 + 12), badge, font=fb, fill=(255, 255, 255, 255))
    Image.alpha_composite(img, over).convert("RGB").save(path, "JPEG", quality=90)


def timer_thumbnail(frame_path: str, minutes: int, label: str, path: str, badge: str = "") -> None:
    """Miniature des minuteurs d'étude (02/01/2027) : l'horloge elle-même, énorme, dans un anneau.

    L'ancien modèle (« 25 / 5 RAIN TIMER ») : 8 400 affichages, 0,5 % de clics."""
    img = Image.open(frame_path).convert("RGB")
    scale = max(1280 / img.width, 720 / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    x0, y0 = (img.width - 1280) // 2, (img.height - 720) // 2
    img = ImageEnhance.Color(img.crop((x0, y0, x0 + 1280, y0 + 720))).enhance(1.25)
    arr = np.asarray(img, np.float32)
    arr *= min(1.0, 78 / max(1.0, float(arr.mean())))      # fond calme et sombre : l'horloge ressort
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    k = 2      # dessin en double taille puis réduit : anneau lisse
    over = Image.new("RGBA", (1280 * k, 720 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    green, cx, cy, r = (150, 255, 150, 255), 640 * k, 318 * k, 276 * k
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(0, 0, 0, 150))
    d.arc((cx - r, cy - r, cx + r, cy + r), 0, 360, fill=(255, 255, 255, 70), width=26 * k)
    d.arc((cx - r, cy - r, cx + r, cy + r), -90, 180, fill=green, width=26 * k)
    clock, f = f"{minutes}:00", _font(178 * k)
    while d.textlength(clock, font=f) > 2 * r - 84 * k:
        f = _font(f.size - 4)
    d.text((cx, cy), clock, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=4 * k, stroke_fill=(0, 0, 0, 220))
    fl = _fit(d, label, 104 * k, 1050 * k)      # à gauche : YouTube affiche la durée dans le coin bas droit
    d.text((44 * k, 655 * k), label, font=fl, fill=green, anchor="lm", stroke_width=7 * k, stroke_fill=(0, 0, 0, 240))
    if badge:
        fb = _font(56 * k)
        w = d.textlength(badge, font=fb)
        d.rounded_rectangle((1244 * k - w - 56 * k, 30 * k, 1244 * k, 124 * k), 20 * k, fill=(0, 0, 0, 190))
        d.text((1216 * k - w, 77 * k), badge, font=fb, fill=(255, 255, 255, 255), anchor="lm")
    over = over.resize((1280, 720), Image.LANCZOS)
    Image.alpha_composite(img, over).convert("RGB").save(path, "JPEG", quality=90)
