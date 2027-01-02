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


def poster(big: str, line2: str, line3: str, scene: str, badge: str, path: str, seed: int = 0) -> None:
    """Affiche noir et blanc (02/01/2027) : un mot énorme sur fond noir. Sur un téléphone, c'est le contraste qui arrête le
    pouce ; nos miniatures « photo + 2 mots » font 1,2 à 2,5 % de clics. Décor dessiné ici : lune, pluie, cœur.
    Jamais de photo de bébé ni de berceau (règle « conçu pour les enfants »)."""
    k, W, H = 2, 1280, 720
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    mx, my, r = 1112, 262, 112
    glow = 62 * np.exp(-(((xx - mx) ** 2 + (yy - my) ** 2) / (2 * 260.0 ** 2)))
    if scene == "rain":
        glow = 46 * np.exp(-((yy - H) ** 2) / (2 * 300.0 ** 2))
    base = Image.fromarray((8 + glow + rng.normal(0, 1.2, (H, W))).clip(0, 255).astype(np.uint8)).convert("RGB")
    over = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    if scene.startswith("moon"):
        for _ in range(46):
            x, y, q = rng.uniform(20, W - 20), rng.uniform(15, 470), rng.choice([1.2, 1.8, 2.6])
            d.ellipse(((x - q) * k, (y - q) * k, (x + q) * k, (y + q) * k), fill=(255, 255, 255, int(rng.uniform(90, 220))))
        if "heart" in scene:
            t = np.linspace(0, 2 * np.pi, 400)
            hx, hy = 16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
            d.polygon([((mx + 6.6 * u) * k, (my - 6.6 * w_) * k) for u, w_ in zip(hx, hy)], fill=(244, 244, 240, 255))
        else:
            moon = Image.new("L", (W * k, H * k), 0)
            m = ImageDraw.Draw(moon)
            m.ellipse(((mx - r) * k, (my - r) * k, (mx + r) * k, (my + r) * k), fill=245)
            m.ellipse(((mx - r - 48) * k, (my - r - 26) * k, (mx + r - 48) * k, (my + r - 26) * k), fill=0)
            over.paste(Image.new("RGBA", over.size, (244, 244, 240, 255)), (0, 0), moon)
    if "rain" in scene:
        for _ in range(260 if scene == "rain" else 90):
            x, y, ln = rng.uniform(0 if scene == "rain" else 620, W), rng.uniform(-40, H), rng.uniform(26, 78)
            d.line((x * k, y * k, (x - ln * 0.16) * k, (y + ln) * k), fill=(255, 255, 255, int(rng.uniform(35, 120))), width=2 * k)
    fb = _fit(d, big, (400 if len(big) < 8 else 205) * k, (925 if scene != "rain" else 1180) * k)
    f2 = _fit(d, line2, 118 * k, 1180 * k)
    f3 = _fit(d, line3, 84 * k, 900 * k)
    gap = 34 * k
    hb, h2, h3 = (d.textbbox((0, 0), t, font=f, anchor="ls") for t, f in ((big, fb), (line2, f2), (line3, f3)))
    y = (H * k - ((hb[3] - hb[1]) + (h2[3] - h2[1]) + (h3[3] - h3[1]) + 2 * gap)) / 2 - 6 * k
    for t, f, bb, col in ((big, fb, hb, (255, 255, 255)), (line2, f2, h2, (255, 255, 255)), (line3, f3, h3, (190, 190, 190))):
        y += bb[3] - bb[1]
        d.text((50 * k, y - bb[3]), t, font=f, fill=(*col, 255), anchor="ls", stroke_width=5 * k, stroke_fill=(0, 0, 0, 255))
        y += gap
    fx = _font(50 * k)
    w = d.textlength(badge, font=fx)
    d.rounded_rectangle((W * k - w - 84 * k, 26 * k, W * k - 30 * k, 112 * k), 16 * k, fill=(255, 255, 255, 255))
    d.text((W * k - w - 57 * k, 69 * k), badge, font=fx, fill=(0, 0, 0, 255), anchor="lm")
    over = over.resize((W, H), Image.LANCZOS)
    Image.alpha_composite(base.convert("RGBA"), over).convert("RGB").save(path, "JPEG", quality=92)
