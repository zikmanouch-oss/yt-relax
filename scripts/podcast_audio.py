"""Version audio d'une ambiance, pour le podcast Spotify for Creators (06/12/2026).

Calcule le son seul (sans image), l'encode en MP3 et écrit à côté un fichier texte avec
le titre et la description de l'épisode. Le workflow (tâche « podcast ») dépose ensuite
le MP3 dans la release GitHub « podcast » du dépôt, d'où le propriétaire le télécharge
pour l'envoyer sur Spotify for Creators (l'extension Chrome de Claude est limitée à 3,8 Mo).

Seules les ambiances calculées sont prises en charge (aucun son Freesound, donc aucun risque
de revendication) : bébé (blanc, ventre + cœur, chut-chut), bruits colorés, musique de fréquences.

    python -m scripts.podcast_audio --theme baby_white --hours 10 --out out
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from src import baby, noise, tonal
from src.metadata import PIANO_CREDIT

CHANNEL = "https://www.youtube.com/@CalmHavenSounds-z4p"
BABY_NOTE = ("For parents: play it at a low volume and keep your phone or speaker far from the crib "
             "(about 2 m / 7 ft). A sleep aid, not a medical treatment. If you are worried about your "
             "baby's sleep, crying or health, talk to your pediatrician.")
ADULT_NOTE = "A relaxation and sleep aid, not a medical treatment."

EPISODES = {
    "baby_white": ("White Noise for Babies – {h} Hours of Soft, Steady Sound for Sleep",
                   "Softened white noise for babies: the sharp high tones are rounded off, so it sounds like a "
                   "gentle, even \"shhh\" rather than harsh static. No music, no voices, nothing sudden.", True),
    "baby_womb": ("Womb Sounds & Heartbeat for Newborns – {h} Hours",
                  "A deep, muffled womb whoosh with a slow, steady heartbeat (about 60 to 68 beats per minute), "
                  "for the newborn weeks. No music, no voices, nothing sudden.", True),
    "baby_shush": ("Gentle Shushing for Baby Sleep – {h} Hours",
                   "A soft, rhythmic \"shhh… shhh…\" over a quiet bed of pink noise, like a parent gently shushing. "
                   "No music, no voices, nothing sudden.", True),
    "brown_noise": ("Deep Brown Noise for Sleep – {h} Hours",
                    "A low, soft rumble that covers household noise without the sharpness of white noise.", False),
    "pink_noise": ("Soft Pink Noise for Sleep – {h} Hours",
                   "Balanced pink noise, softer than white noise, for sleep, focus or masking noise.", False),
    "green_noise": ("Green Noise for Sleep – {h} Hours of Calm, Natural Sound",
                    "Mid-range green noise, close to the sound of a distant waterfall or wind.", False),
    "white_noise": ("White Noise for Sleep & Focus – {h} Hours",
                    "Steady white noise for sleep, focus or masking noise.", False),
    "frequency": ("{hz} Hz Soft Piano for Deep Sleep – {h} Hours",
                  "Slow, soft piano and warm pads tuned to {hz} Hz, with long pauses and no sudden notes. "
                  "Best with soft headphones or a quiet speaker.", False),
}
NOISE = {"brown_noise": "brown", "pink_noise": "pink", "green_noise": "green", "white_noise": "white"}
BABY = {"baby_white": "white", "baby_womb": "womb", "baby_shush": "shush"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--theme", required=True, choices=sorted(EPISODES))
    ap.add_argument("--hours", type=float, default=None, help="défaut : 10 h (bébé), 8 h (autres)")
    ap.add_argument("--hz", type=float, default=432.0, help="frequency : 432, 528 ou 396")
    ap.add_argument("--seed", type=int, default=20261206)
    ap.add_argument("--out", default="out")
    a = ap.parse_args()

    hours = a.hours or (10.0 if a.theme in BABY else 8.0)
    seconds = int(hours * 3600)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    raw = str(out / "podcast_raw.m4a")

    if a.theme in BABY:
        baby.render(seconds, raw, a.seed, BABY[a.theme])
        level = baby.check_level(raw)
        print(f"Contrôle du volume (bébé) : {level}", flush=True)
        if not level["ok"]:
            raise SystemExit(f"Son bébé refusé : pic de volume détecté ({level}).")
    elif a.theme in NOISE:
        noise.render(seconds, raw, a.seed, color=NOISE[a.theme])
    else:
        tonal.render(seconds, raw, a.seed, f0=a.hz)

    hz = f"{a.hz:g}"
    stereo = a.theme == "frequency"            # musique : stéréo (battement binaural discret)
    slug = f"{a.theme}{'_' + hz if a.theme == 'frequency' else ''}_{hours:g}h"
    mp3 = out / f"calm_haven_{slug}.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-ac", "2" if stereo else "1",
                    "-c:a", "libmp3lame", "-b:a", "128k" if stereo else "64k", "-ar", "44100",
                    "-id3v2_version", "3", "-metadata", "artist=Calm Haven Sounds",
                    "-metadata", f"title={EPISODES[a.theme][0].format(h=f'{hours:g}', hz=hz)}", str(mp3)],
                   check=True)
    Path(raw).unlink(missing_ok=True)

    title_t, desc_t, is_baby = EPISODES[a.theme]
    title = title_t.format(h=f"{hours:g}", hz=hz)
    desc = "\n\n".join([desc_t.format(hz=hz), f"{hours:g} hours, uninterrupted, at a steady level.",
                        BABY_NOTE if is_baby else ADULT_NOTE,
                        f"Video versions (with a black screen) on YouTube: {CHANNEL}",
                        "Sound generated by Calm Haven Sounds."]
                       + ([PIANO_CREDIT] if a.theme == "frequency" else []))
    (out / f"calm_haven_{slug}.txt").write_text(f"TITLE: {title}\n\n{desc}\n", encoding="utf-8")
    size = mp3.stat().st_size / 1e6
    print(f"Épisode prêt : {mp3.name} ({size:.0f} Mo)\nTitre : {title}", flush=True)


if __name__ == "__main__":
    main()
