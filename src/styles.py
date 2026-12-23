"""Nouveaux styles (23/12/2026) : hiver (blizzard, feu + tempête), orage, minuteur d'étude.

Choisis d'après les vues réelles des vidéos longues publiées sur YouTube en décembre 2026
(médiane du top 20) : feu + neige 264 000, pluie 238 000, minuteur d'étude 120 000,
contre 27 000 pour le bruit blanc bébé et 21 000 pour le bruit brun.
"""
from __future__ import annotations

NEW = ("storm", "blizzard", "snowfire", "study_rain", "study_noise")

LEAD = {
    "storm": ("Heavy rain and thunder for sleep: {h} hours of steady, powerful rain with thunder rolling in the distance.",
              "The rain is dense enough to cover traffic, neighbors and a noisy house, and the thunder stays far away, "
              "so nothing makes you jump. Real recordings, no music, no talking."),
    "blizzard": ("Blizzard sounds for sleep: {h} hours of howling winter wind and falling snow while you stay warm in bed.",
                 "The wind rises, calms down and comes back, the way a real winter storm does. "
                 "Real wind recordings, no music, no talking."),
    "snowfire": ("Crackling fireplace with a snowstorm outside: {h} hours of warm fire and distant winter wind.",
                 "Close to you, logs crackle and pop. Behind them, the wind howls around the house. "
                 "Real fire and wind recordings, no music, no talking. Great on a TV in a dark living room."),
    "study_rain": ("Study timer with rain sounds: {h} hours split into {n} focus blocks of {f} minutes, with {b}-minute breaks.",
                   "The countdown stays on screen and a soft chime tells you when to stop and when to start again. "
                   "In between, only real rain: no music, no talking, nothing to pull your attention away."),
    "study_noise": ("Study timer with brown noise: {h} hours split into {n} focus blocks of {f} minutes, with {b}-minute breaks.",
                    "The countdown stays on screen and a soft chime tells you when to stop and when to start again. "
                    "In between, a low and steady brown noise covers voices, traffic and household sounds."),
}
BULLETS = {
    "storm": "🌧️ Real heavy rain recordings + distant thunder",
    "blizzard": "❄️ Real winter wind recordings",
    "snowfire": "🔥 Real fireplace recordings + ❄️ real winter wind",
    "study_rain": "⏱️ On-screen countdown + soft chime between blocks\n🌧️ Real rain recordings",
    "study_noise": "⏱️ On-screen countdown + soft chime between blocks\n🔊 Steady brown noise",
}
TAGS = {
    "storm": ["heavy rain", "heavy rain sounds for sleeping", "rain and thunder", "thunderstorm sounds", "rainstorm",
              "rain sounds", "thunderstorm for sleep", "sleep sounds", "deep sleep", "white noise"],
    "blizzard": ["blizzard sounds", "howling wind", "snowstorm sounds", "winter storm sounds", "wind sounds for sleeping",
                 "winter ambience", "snowstorm", "sleep sounds", "deep sleep", "white noise"],
    "snowfire": ["fireplace and snowstorm", "winter cabin ambience", "crackling fireplace", "blizzard and fireplace",
                 "cozy winter ambience", "fireplace sounds", "snowstorm sounds", "sleep sounds", "fireplace for tv"],
    "study_rain": ["pomodoro timer", "study with me", "study timer", "rain sounds for studying", "{f}/{b} timer",
                   "pomodoro {f} {b}", "focus timer", "deep work", "study ambience", "homework timer"],
    "study_noise": ["pomodoro timer", "brown noise for focus", "study timer", "focus timer", "{f}/{b} timer",
                    "pomodoro {f} {b}", "brown noise study", "deep work", "study with me", "homework timer"],
}
HASHTAGS = {"storm": "#heavyrain #thunderstorm #sleepsounds", "blizzard": "#blizzard #wintersounds #sleepsounds",
            "snowfire": "#fireplace #snowstorm #cozywinter", "study_rain": "#pomodoro #studywithme #rainsounds",
            "study_noise": "#pomodoro #brownnoise #studywithme"}
AR = {
    "storm": ("مطر غزير ورعد بعيد للنوم العميق", "مطر غزير حقيقي مع رعد بعيد، بدون موسيقى وبدون كلام"),
    "blizzard": ("صوت العاصفة الثلجية والرياح للنوم", "رياح شتوية حقيقية، بدون موسيقى وبدون كلام"),
    "snowfire": ("مدفأة دافئة وعاصفة ثلجية في الخارج للنوم", "طقطقة الحطب مع رياح شتوية حقيقية، بدون موسيقى وبدون كلام"),
    "study_rain": ("مؤقت بومودورو للدراسة مع صوت المطر", "عدّ تنازلي على الشاشة وجرس هادئ بين فترات الدراسة والاستراحة"),
    "study_noise": ("مؤقت بومودورو للدراسة مع الضوضاء البنية", "عدّ تنازلي على الشاشة وجرس هادئ بين فترات الدراسة والاستراحة"),
}


def build(theme: str, hours: float, clips: str, sounds: str, chapters: str, timer: tuple[int, int, int] | None,
          black: bool, blocks: list | None = None, ts=None) -> dict:
    h = f"{hours:g}"
    f, b, n = timer or (0, 0, 0)
    study = theme.startswith("study")
    a, c = LEAD[theme]
    if study and blocks:      # chapitres = blocs du minuteur (utile pour s'y retrouver)
        chapters = "\n".join(f"{ts(x)} {'Focus ' + str(k) if kind == 'focus' else 'Break ' + str(k)}"
                             for kind, k, x, _ in blocks)
    use = ("📚 For studying, homework, remote work, reading or writing\n🎧 Works on speakers or headphones" if study
           else f"🌙 {h} hours, uninterrupted: play it all night\n🎧 Best with headphones or a speaker at low volume")
    screen = "\n⬛ Black screen: no light to keep you awake, just the sound" if black else ""
    credit = f"Sounds: Freesound (freesound.org, CC0) — {sounds}" if theme != "study_noise" else "Sound: generated by Calm Haven Sounds"
    desc = (f"{a.format(h=h, f=f, b=b, n=n)}\n\n{c}\n\n{BULLETS[theme]}\n{use}{screen}\n"
            f"🚫 No mid-roll ads\n\n⏱️ {'Session plan' if study else 'Sleep timer'}\n{chapters}\n\n"
            "🔔 Subscribe to Calm Haven Sounds for new rain, fireplace, ocean and nature soundscapes every week.\n\n"
            f"— Credits —\n{'Thumbnail image' if black else 'Footage'}: Pixabay (pixabay.com) — {clips}\n{credit}\n\n{HASHTAGS[theme]}\n")
    tags = [t.format(f=f, b=b) for t in TAGS[theme]] + ["calm haven sounds"] + (["black screen"] if black else [])
    return {"title": "", "description": desc, "tags": tags, "thumb_line1": "", "thumb_line2": ""}


def arabic(theme: str, hh: str, links: str, black: bool) -> dict:
    name, what = AR[theme]
    return {"title": f"{name}{'، شاشة سوداء' if black else ''} – {hh}"[:100],
            "description": f"{name}: {hh}.\n\n{what}.\n\n🚫 بدون إعلانات في منتصف الفيديو\n\n"
                           f"🔔 اشترك في Calm Haven Sounds لمزيد من الأصوات الهادئة كل أسبوع.\n{links}\n\n#أصوات_للنوم #استرخاء"}
