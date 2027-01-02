"""Titres et textes de miniature (23/12/2026).

- Plus d'année dans les titres : « (2026) » vieillirait toute la chaîne au 1er janvier, et aucune des vidéos
  qui marchent dans la niche n'en met.
- Jamais deux vidéos avec le même titre : 4 vidéos « Ocean Waves… » identiques se faisaient concurrence et
  ressemblaient à du contenu produit en série (règle « contenu non authentique » du Programme Partenaire).
- Aucune allégation médicale ; rien que la vidéo ne tienne pas. {h} = heures, {z} = fréquence.
"""
from __future__ import annotations

TITLES = {
    "window": [
        "Rain on the Window at Night | {h} Hours of Cozy Rain Sounds for Sleep",
        "Can't Sleep? Let the Rain on the Window Do the Work | {h} Hours",
        "Steady Rain Against the Glass for Restless Nights | {h} Hours, No Music",
        "Rainy Night Indoors | {h} Hours of Raindrops on Glass for Sleep & Study",
        "Soft Rain Tapping on the Window | {h} Hours to Drift Off Slowly",
        "Quiet Window Rain, No Talking, No Music | {h} Hours for Deep Sleep"],
    "forest": [
        "Rain Falling in a Quiet Forest | {h} Hours to Sleep Deeply",
        "Deep Forest Rain for Sleep | {h} Hours of Rain on Leaves",
        "Lost in the Forest Rain | {h} Hours of Nature Sounds for Sleep"],
    "forest_t": [
        "Forest Rain & Distant Thunder | {h} Hours for Deep Sleep",
        "A Storm Rolls Over the Forest | {h} Hours of Rain & Soft Thunder",
        "Thunder Far Away, Rain on the Leaves | {h} Hours to Fall Asleep"],
    "lake": [
        "Gentle Rain on a Still Lake | {h} Hours to Slow Your Thoughts",
        "Raindrops on Calm Water | {h} Hours of Soft Rain for Sleep",
        "Soft Lake Rain | {h} Hours of Peaceful Rain, No Music"],
    "roof": [
        "Rain on a Cabin Roof | {h} Hours of Cozy Sleep Sounds",
        "Warm Inside, Raining Outside | {h} Hours of Rain on the Roof"],
    "roof_t": [
        "Rain on the Roof & Distant Thunder | {h} Hours of Cozy Sleep Sounds",
        "Stormy Night Under a Warm Roof | {h} Hours of Rain & Thunder",
        "Safe Inside While It Storms | {h} Hours of Roof Rain & Soft Thunder"],
    "storm": [
        "Heavy Rain & Thunder All Night | {h} Hours for Deep Sleep",
        "Night Thunderstorm for Sleep | {h} Hours of Heavy Rain & Rolling Thunder",
        "Fall Asleep to a Real Rainstorm | {h} Hours of Heavy Rain & Thunder",
        "The Storm Outside, You in Bed | {h} Hours of Heavy Rain Sounds",
        "Powerful Rain & Far-Off Thunder | {h} Hours to Block Out Everything"],
    "fireplace": [
        "Crackling Fire All Night Long | {h} Hours of Cozy Fireplace Sounds",
        "Fall Asleep by the Fire | {h} Hours of Real Crackling Logs",
        "Slow Evening by the Fireplace | {h} Hours to Relax, Read & Sleep",
        "Warm Fireplace for Cold Nights | {h} Hours of Crackling Fire",
        "Just the Fire, No Music | {h} Hours of Fireplace Sounds for Sleep",
        "Fireplace for Your TV | {h} Hours of Real Fire & Crackling Sound",
        "Crackling Wood & Warm Light | {h} Hours to Wind Down at Night"],
    "ocean": [
        "Slow Ocean Waves at Night | {h} Hours to Breathe & Fall Asleep",
        "Sleep by the Sea | {h} Hours of Real Waves Rolling Ashore",
        "Ocean Waves to Quiet a Busy Mind | {h} Hours, No Music",
        "Gentle Surf, Soft Rhythm | {h} Hours of Ocean Sleep Sounds",
        "Let the Tide Carry You to Sleep | {h} Hours of Ocean Sounds",
        "Unhurried Waves on the Shore | {h} Hours for Deep, Calm Rest"],
    "waterfall": [
        "Hidden Waterfall for Deep Sleep | {h} Hours of Natural White Noise",
        "Falling Water to Block Out Noise | {h} Hours for Sleep & Focus",
        "Constant, Soothing Waterfall | {h} Hours of Steady Water Sounds",
        "Nature's Own White Noise | {h} Hours of Rushing Waterfall",
        "Sleep Beside a Waterfall | {h} Hours of Real Water, No Music",
        "Steady Waterfall for Light Sleepers | {h} Hours of Water Sounds",
        "Endless Waterfall | {h} Hours of Calm Water for Rest & Study",
        "Cool Mountain Water | {h} Hours of Waterfall Sounds for Sleep"],
    "blizzard": [
        "Howling Blizzard Outside Your Window | {h} Hours for Deep Sleep",
        "Winter Storm Sounds for Sleep | {h} Hours of Howling Wind & Snow",
        "Snowed In for the Night | {h} Hours of Blizzard Wind, No Music",
        "Cold Wind, Warm Bed | {h} Hours of Snowstorm Sounds for Sleep",
        "The Longest Winter Night | {h} Hours of Snow & Howling Wind"],
    "snowfire": [
        "Snowstorm Outside, Warm Fire Inside | {h} Hours for Deep Sleep",
        "Crackling Fireplace & Howling Winter Wind | {h} Hours of Cozy Sounds",
        "Snowed In by the Fire | {h} Hours of Blizzard & Fireplace Sounds",
        "Winter Cabin Fireplace | {h} Hours of Fire Crackling & Snowstorm Wind",
        "Cozy Winter Night | {h} Hours of Fireplace & Distant Blizzard"],
    "study_rain": [
        "{f}/{b} Pomodoro Timer with Rain Sounds | {h}-Hour Study Session",
        "Study With Rain | {h} Hours, {f}-Minute Focus Blocks & Timer",
        "Deep Work Timer {f}/{b} | {h} Hours of Rain, No Music, No Talking"],
    "study_noise": [
        "{f}/{b} Pomodoro Timer with Brown Noise | {h}-Hour Focus Session",
        "Brown Noise Study Timer | {h} Hours, {f}-Minute Focus Blocks",
        "Block Out Everything & Focus | {f}/{b} Timer, Brown Noise, {h} Hours"],
    "frequency": [
        "{z} Hz Slow Piano for a Racing Mind | {h} Hours of Sleep Music",
        "{z} Hz Night Piano | {h} Hours to Let the Day Go",
        "{z} Hz Soft Piano & Warm Pads | {h} Hours for Sleep & Meditation",
        "{z} Hz Calm Piano for Late Evenings | {h} Hours of Quiet Music",
        "Breathe Slower | {h} Hours of {z} Hz Piano for Deep Rest",
        "{z} Hz Music for Quiet Nights | {h} Hours of Gentle Piano"],
    "frequency_theta": [
        "{z} Hz Piano & Theta Waves | {h} Hours of Deep Sleep Music",
        "{z} Hz Piano over 6 Hz Theta Beats | {h} Hours to Drift Off",
        "Theta Waves & Soft {z} Hz Piano | {h} Hours for Deep Relaxation",
        "Drift Into Sleep | {h} Hours of {z} Hz Piano with Theta Beats"],
    "frequency_rain": [
        "{z} Hz Piano & Gentle Rain | {h} Hours of Deep Sleep Music",
        "Soft Piano & Slow Rain | {h} Hours of {z} Hz Sleep Music",
        "Rain on the Window & Slow {z} Hz Piano | {h} Hours for Sleep",
        "Piano in the Rain | {h} Hours of Calm {z} Hz Music for Sleep"],
    "frequency_ocean": [
        "{z} Hz Piano & Ocean Waves | {h} Hours of Deep Sleep Music",
        "Slow Piano by the Sea | {h} Hours of {z} Hz Music & Waves"],
    "binaural": [
        "{b} Hz Binaural Beats to Unwind | {h} Hours with Soft Nature Sounds",
        "Calm Focus | {h} Hours of {b} Hz Binaural Beats & Quiet Nature"],
    "brown_noise": [
        "Deep Brown Noise for a Busy Mind | {h} Hours for Sleep & Study",
        "Smooth Brown Noise | {h} Hours to Block Out the World",
        "Brown Noise Under the Stars | {h} Hours of Low, Steady Sound"],
    "pink_noise": [
        "Soft Pink Noise | {h} Hours of Gentle, Steady Sleep Sound",
        "Pink Noise for Light Sleepers | {h} Hours, No Interruptions in Sound"],
    "green_noise": [
        "Green Noise | {h} Hours of Calm, Natural Sound for Sleep",
        "Soothing Green Noise | {h} Hours for Sleep, Study & Rest"],
    "white_noise": [
        "Soft White Noise | {h} Hours to Block Out Neighbors & Traffic",
        "White Noise for Light Sleepers | {h} Hours of Steady Sound"],
    "baby_white": [
        "Soft White Noise for Baby Sleep | {h} Hours, Calm Night Sky",
        "White Noise for Naps & Bedtime | {h} Hours of Steady Baby Sleep Sound"],
    "baby_womb": [
        "Womb Sounds & Slow Heartbeat | {h} Hours for Newborn Sleep",
        "Heartbeat & Womb Sounds for Newborns | {h} Hours, Dim Night Sky"],
    "baby_shh_white": [
        "SHHH… Woman's Voice + White Noise for Baby Sleep | {h} Hours",
        "SHHH… Real Shushing + White Noise for a Fussy Baby | {h} Hours"],
    "baby_shh_rain": [
        "SHHH… Woman's Voice + Soft Rain for Baby Sleep | {h} Hours",
        "SHHH… Real Shushing + Gentle Rain for Naps & Bedtime | {h} Hours"],
    "baby_shh_heart": [
        "SHHH… Woman's Voice + Heartbeat for Newborn Sleep | {h} Hours",
        "SHHH… Shushing + Womb Heartbeat for Newborns | {h} Hours"],
    "baby_shush": [
        "Gentle Shushing for Fussy Babies | {h} Hours, Calm Night Sky",
        "Shh… Soft Shushing for Baby Sleep | {h} Hours of Steady Sound"],
    "baby_fan": [
        "Fan Sound for Baby Sleep | {h} Hours of Real Fan White Noise",
        "Steady Fan Noise for Naps & Bedtime | {h} Hours for Babies"],
}
BLACK = {   # écran noir : un seul par ambiance, donc un titre suffit
    "window": "Rain on the Window, Black Screen | {h} Hours of Rain Sounds for Sleep",
    "forest": "Forest Rain, Black Screen | {h} Hours of Rain Sounds for Sleep",
    "lake": "Rain on a Lake, Black Screen | {h} Hours of Soft Rain for Sleep",
    "roof": "Rain on the Roof & Thunder, Black Screen | {h} Hours for Deep Sleep",
    "storm": "Heavy Rain & Thunder, Black Screen | {h} Hours for Deep Sleep",
    "fireplace": "Crackling Fire, Black Screen | {h} Hours of Fireplace Sounds",
    "ocean": "Ocean Waves, Black Screen | {h} Hours of Wave Sounds for Sleep",
    "waterfall": "Waterfall, Black Screen | {h} Hours of Water Sounds for Sleep",
    "blizzard": "Howling Blizzard, Black Screen | {h} Hours of Winter Wind for Sleep",
    "snowfire": "Fireplace & Snowstorm, Black Screen | {h} Hours for Deep Sleep",
    "frequency_ocean": "{z} Hz Piano & Ocean Waves, Black Screen | {h} Hours for Sleep",
    "frequency_rain": "{z} Hz Piano & Night Rain, Black Screen | {h} Hours for Sleep",
    "frequency": "{z} Hz Calm Piano, Black Screen | {h} Hours of Sleep Music",
    "brown_noise": "Brown Noise, Black Screen | {h} Hours for Deep Sleep & Focus",
    "pink_noise": "Pink Noise, Black Screen | {h} Hours for Deep Sleep",
    "green_noise": "Green Noise, Black Screen | {h} Hours for Calm Sleep",
    "white_noise": "White Noise, Black Screen | {h} Hours for Deep Sleep",
    "baby_white": "White Noise for Babies, Black Screen | {h} Hours of Soft, Steady Sound",
    "baby_womb": "Womb Sounds & Heartbeat for Newborns, Black Screen | {h} Hours",
    "baby_shush": "SHHH… Soft Shushing for Baby Sleep | {h} Hours, Black Screen",
    "baby_shh_white": "SHHH… Woman's Voice + White Noise for Baby Sleep | {h} Hours, Black Screen",
    "baby_shh_rain": "SHHH… Woman's Voice + Soft Rain for Baby Sleep | {h} Hours, Black Screen",
    "baby_shh_heart": "SHHH… Woman's Voice + Heartbeat for Newborn Sleep | {h} Hours, Black Screen",
    "baby_fan": "Fan Sound for Babies, Black Screen | {h} Hours of White Noise",
}
# (mot 1, mot 2) sur la miniature ; plusieurs choix pour que deux vidéos proches ne se ressemblent pas
THUMBS = {
    "window": [("RAINY", "NIGHT"), ("WINDOW", "RAIN"), ("SLEEP", "RAIN")],
    "forest": [("FOREST", "RAIN"), ("DEEP", "FOREST")], "forest_t": [("FOREST", "STORM"), ("RAIN &", "THUNDER")],
    "lake": [("LAKE", "RAIN"), ("SOFT", "RAIN")],
    "roof": [("CABIN", "RAIN")], "roof_t": [("CABIN", "STORM"), ("ROOF", "RAIN")],
    "storm": [("HEAVY", "RAIN"), ("NIGHT", "STORM"), ("RAIN &", "THUNDER")],
    "fireplace": [("COZY", "FIRE"), ("WARM", "NIGHT"), ("REAL", "FIRE")],
    "ocean": [("OCEAN", "WAVES"), ("SLEEP", "BY THE SEA"), ("SLOW", "WAVES")],
    "waterfall": [("FALLING", "WATER"), ("HIDDEN", "WATERFALL"), ("WATER", "SOUNDS")],
    "blizzard": [("SNOW", "STORM"), ("SNOWED", "IN"), ("HOWLING", "WIND")],
    "snowfire": [("FIRE &", "SNOWSTORM"), ("COZY", "WINTER"), ("WARM", "INSIDE")],
    "study_rain": [("{f} / {b}", "RAIN TIMER"), ("STUDY", "WITH RAIN")],
    "study_noise": [("{f} / {b}", "FOCUS TIMER"), ("DEEP", "FOCUS")],
    "frequency": [("{z} HZ", "PIANO"), ("{z} HZ", "DEEP SLEEP"), ("{z} HZ", "CALM MIND")],
    "frequency_theta": [("{z} HZ", "THETA"), ("{z} HZ", "DRIFT OFF")],
    "frequency_rain": [("{z} HZ", "PIANO + RAIN"), ("PIANO", "& RAIN")],
    "frequency_ocean": [("{z} HZ", "PIANO + SEA")], "binaural": [("{b} HZ", "BINAURAL")],
    "brown_noise": [("BROWN", "NOISE")], "pink_noise": [("PINK", "NOISE")],
    "green_noise": [("GREEN", "NOISE")], "white_noise": [("WHITE", "NOISE")],
    "baby_white": [("BABY", "WHITE NOISE")], "baby_womb": [("WOMB", "SOUNDS")],
    "baby_shush": [("BABY", "SHUSHING")], **{k: [("SHHH…", "BABY SLEEP")] for k in ("baby_shh_white", "baby_shh_rain", "baby_shh_heart")},
    "baby_fan": [("BABY", "FAN SOUND")],
}
ACCENT = {"fireplace": "fire", "snowfire": "fire", "blizzard": "winter", "ocean": "water", "waterfall": "water",
          "frequency": "music", "binaural": "music", "study_rain": "study", "study_noise": "study",
          **{k: "noise" for k in ("brown_noise", "pink_noise", "green_noise", "white_noise")},
          **{k: "baby" for k in ("baby_white", "baby_womb", "baby_shush", "baby_fan", "baby_shh_white", "baby_shh_rain", "baby_shh_heart")}}
# Affiches noir et blanc (02/01) : (très gros, ligne 2, ligne 3, décor), à la place d'une image + 2 mots
POSTER = {"baby_shush": ("SHHH…", "SOFT SHUSHING", "FOR BABY SLEEP", "moon"),
          "baby_shh_white": ("SHHH…", "WOMAN'S VOICE + WHITE NOISE", "FOR BABY SLEEP", "moon"),
          "baby_shh_rain": ("SHHH…", "WOMAN'S VOICE + SOFT RAIN", "FOR BABY SLEEP", "moonrain"),
          "baby_shh_heart": ("SHHH…", "WOMAN'S VOICE + HEARTBEAT", "FOR NEWBORN SLEEP", "moonheart")}
POSTER_BLACK = {"storm": ("BLACK SCREEN", "HEAVY RAIN + THUNDER", "FOR DEEP SLEEP", "rain")}


def key_of(e: dict) -> str:
    """Clé de titre pour une vidéo (entrée de history.json ou variante de config.yaml)."""
    theme = e["theme"]
    if theme == "frequency":
        return theme + (f"_{e['bed']}" if e.get("bed") else "_theta" if e.get("theta") else "")
    return theme + "_t" if e.get("thunder") and theme in ("forest", "roof") else theme


def parse_timer(t: str) -> tuple[int, int, int]:
    """« 25/5x4 » → 25 min de travail, 5 min de pause, 4 tours."""
    focus, rest = t.split("/")
    rest, rounds = rest.split("x")
    return int(focus), int(rest), int(rounds)


def pick(e: dict, used: set[str], n_same: int = 0) -> dict:
    """Titre jamais utilisé + textes de miniature. n_same = nombre de vidéos déjà faites avec cette clé."""
    key, hours = key_of(e), float(e.get("hours") or 8)
    f, b, _ = parse_timer(e["timer"]) if e.get("timer") else (0, 0, 0)
    v = {"h": f"{hours:g}", "z": f"{float(e.get('hz') or 432):g}", "f": f, "b": b or f"{float(e.get('beat') or 10):g}"}
    pool = [BLACK[key if key in BLACK else e["theme"]]] if e.get("black") else TITLES[key]
    pool = [t.format(**v) for t in pool]
    title = next((t for t in pool if t not in used), None)
    if title is None:      # tous pris : numéro de volume, toujours unique
        base, k = pool[n_same % len(pool)], 2
        while f"{base} (Vol. {k})" in used:
            k += 1
        title = f"{base} (Vol. {k})"
    a, c = THUMBS[key][n_same % len(THUMBS[key])]
    badge = ("BLACK SCREEN" if e.get("black") else f"{hours:g} HOURS") if hours >= 1 else ""
    return {"title": title[:100], "thumb_line1": a.format(**v), "thumb_line2": c.format(**v), "badge": badge,
            "accent": ACCENT.get(e["theme"], "rain"),
            "poster": (*p, f"{hours:g} HOURS") if (p := POSTER.get(e["theme"]) or (e.get("black") and POSTER_BLACK.get(e["theme"])))
            else None}


def welcome(theme: str) -> tuple[str, str]:
    """Texte des premières secondes : l'écran de fin d'une vidéo de 8 h n'est presque jamais vu (28/12)."""
    if theme.startswith("baby"):
        return "Keep the volume low, about 2 m from the crib", "Subscribe to find this sound again tonight"
    if theme.startswith("study"):
        return "Good luck with your session", "Subscribe for more study timers"
    if theme == "frequency" or theme == "binaural":
        return "Welcome to Calm Haven Sounds", "Subscribe for new sleep music every week"
    return "Welcome to Calm Haven Sounds", "Subscribe for new sleep sounds every week"
