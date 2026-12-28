"""Récupération de médias réels et gratuits.

- Vidéos : API Pixabay (ou Pexels), licences gratuites avec usage commercial autorisé.
- Sons   : API Freesound, uniquement licence CC0 (domaine public).
"""
from __future__ import annotations

import os
import random
import time
from pathlib import Path

import requests

UA = {"User-Agent": "yt-relax/1.0"}

# Mots-clés qui signalent souvent des logos, enseignes, textes ou personnes à l'image.
BANNED_TAGS = {
    "signpost", "sign post", "signage", "road sign", "arrow", "letters", "lettering", "writing", "flag", "logo",
    "city", "cityscape", "building", "buildings", "skyscraper", "skyline", "urban", "downtown",
    "neon", "sign", "signs", "advertising", "advertisement", "billboard", "logo", "brand", "text",
    "shop", "store", "restaurant", "cafe", "street", "traffic", "car", "cars", "taxi", "bus",
    "people", "person", "man", "woman", "girl", "boy", "child", "crowd", "umbrella", "face",
    "couple", "family", "human", "humans", "walking", "walker", "walkers", "hiker", "hikers", "hiking", "skier", "skiing",
    "bird", "birds", "seagull", "gull", "duck", "ducks", "deer", "horse", "horses", "insect", "wildlife",
    "cat", "cats", "kitten", "dog", "dogs", "puppy", "pet", "pets", "animal", "animals",
    "christmas", "santa", "gift", "gifts", "stocking", "candle", "candles", "tv", "television",
    "surf", "surfer", "surfing", "boat", "boats", "ship", "yacht", "swimming", "swimmer", "bikini",
    "drone", "aerial", "highway", "road", "roads", "driving", "headlights", "streetlight", "street light", "lamp post", "sunbathing", "tourist", "tourists", "resort", "hotel",
    # sons pour bébé (01/12) : rien qui s'adresse aux enfants (règle « conçu pour les enfants »)
    "baby", "babies", "infant", "newborn", "kid", "kids", "toy", "toys", "teddy", "nursery", "crib",
    "cradle", "mobile", "lullaby", "cute", "kawaii",
    # images de synthèse : la chaîne déclare « pas de contenu IA »
    "earth", "planet", "planets", "globe", "outer space", "solar system", "astronaut", "spaceship", "black hole",   # presque toujours de la 3D
    "ai", "ai generated", "ai-generated", "generated", "artificial intelligence", "3d", "3d render",
    "render", "rendering", "cgi", "digital art", "illustration", "animation", "animated", "cartoon",
}


def _get(url: str, **kw) -> requests.Response:
    for attempt in range(4):
        try:
            r = requests.get(url, timeout=60, headers={**UA, **kw.pop("headers", {})}, **kw)
            if r.status_code == 429:
                time.sleep(10 * (attempt + 1))
                continue
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(url)


def _download(url: str, dest: Path, headers: dict | None = None) -> Path:
    for attempt in range(5):
        try:
            with requests.get(url, stream=True, timeout=120, headers={**UA, **(headers or {})}) as r:
                if r.status_code == 429 or r.status_code >= 500:
                    raise requests.HTTPError(f"{r.status_code} pour {url}")
                r.raise_for_status()
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            return dest
        except requests.RequestException:
            if attempt == 4:
                raise
            time.sleep(15 * (attempt + 1))   # le CDN limite le débit : on patiente
    return dest


# --------------------------------------------------------------- Pixabay

def pixabay_clips(query: str, count: int, dest: Path, rng: random.Random,
                  avoid: set[int] = frozenset(), blocked: set[int] = frozenset(),
                  must: set[str] = frozenset()) -> list[dict]:
    """must : au moins un de ces mots dans les tags. Pixabay est très large : « snowstorm trees » renvoyait
    des forêts vertes en plein été (test du 28/12)."""
    key = os.environ["PIXABAY_API_KEY"]
    r = _get("https://pixabay.com/api/videos/", params={
        "key": key, "q": query, "per_page": 200, "safesearch": "true", "order": "popular"})
    found = []
    for v in r.json().get("hits", []):
        if v.get("duration", 0) < 8 or v["id"] in blocked:
            continue
        tags = {t.strip().lower() for t in v.get("tags", "").split(",")}
        words = {w for t in tags for w in t.split()}
        if (tags | words) & BANNED_TAGS or v.get("type") in ("animation",):
            continue
        if must and not (tags | words) & must:
            continue
        vids = v.get("videos", {})
        # « medium » = 1920×1080 en général ; sinon « large » (souvent 4K)
        cand = [vids.get(k) for k in ("medium", "large", "small")]
        cand = [c for c in cand if c and c.get("url") and c.get("width", 0) >= 1280]
        if not cand:
            continue
        best = min(cand, key=lambda c: abs(c["width"] - 1920))
        found.append({"id": v["id"], "url": best["url"], "duration": v["duration"],
                      "author": v.get("user", "Pixabay"), "page": v.get("pageURL", "")})
    fresh = [c for c in found if c["id"] not in avoid] or found
    top = fresh[:max(count * 3, 20)]
    rng.shuffle(top)
    chosen = top[:count]
    dest.mkdir(parents=True, exist_ok=True)
    for c in chosen:
        c["path"] = str(_download(c["url"], dest / f"pixabay_{c['id']}.mp4"))
    print(f"Pixabay « {query} » : {len(chosen)} clips — IDs {[c['id'] for c in chosen]}", flush=True)
    return chosen


def video_clips(query: str, count: int, dest: Path, rng: random.Random,
                avoid: set[int] = frozenset(), blocked: set[int] = frozenset(),
                must: set[str] = frozenset()) -> list[dict]:
    """Utilise Pixabay si la clé existe, sinon Pexels."""
    if os.environ.get("PIXABAY_API_KEY"):
        return pixabay_clips(query, count, dest, rng, avoid, blocked, set(must))
    return [c for c in pexels_clips(query, count, dest, rng, avoid | blocked)]


# ---------------------------------------------------------------- Pexels

def pexels_clips(query: str, count: int, dest: Path, rng: random.Random,
                 avoid: set[int] = frozenset()) -> list[dict]:
    key = os.environ["PEXELS_API_KEY"]
    found: list[dict] = []
    for page in (1, 2, 3):
        r = _get("https://api.pexels.com/videos/search",
                 headers={"Authorization": key},
                 params={"query": query, "orientation": "landscape", "per_page": 80, "page": page})
        for v in r.json().get("videos", []):
            if v["duration"] < 8 or v["width"] < 1280:
                continue
            files = [f for f in v["video_files"]
                     if f.get("width") and 1280 <= f["width"] <= 2560 and f.get("file_type") == "video/mp4"]
            if not files:
                continue
            best = min(files, key=lambda f: abs(f["width"] - 1920))
            found.append({"id": v["id"], "url": best["link"], "duration": v["duration"],
                          "author": v.get("user", {}).get("name", "Pexels"), "page": v["url"]})
        if len(found) >= count * 4:
            break

    fresh = [c for c in found if c["id"] not in avoid] or found
    rng.shuffle(fresh)
    chosen = fresh[:count]
    dest.mkdir(parents=True, exist_ok=True)
    for c in chosen:
        c["path"] = str(_download(c["url"], dest / f"pexels_{c['id']}.mp4"))
    print(f"Pexels « {query} » : {len(chosen)} clips", flush=True)
    return chosen


# ------------------------------------------------------------- Freesound

def blocked_sounds() -> set[int]:
    """Sons Freesound à ne plus jamais utiliser (`blocked_sounds` de config.yaml).
    Ex. 698108 « City Beach at Night » : une chanson captée en fond a déclenché
    une revendication Content ID sur G2vdBfBuoAk (24/11/2026)."""
    try:
        import yaml
        cfg = yaml.safe_load((Path(__file__).resolve().parent.parent / "config.yaml").read_text(encoding="utf-8"))
        return {int(i) for i in (cfg or {}).get("blocked_sounds") or []}
    except Exception as e:  # la liste noire ne doit jamais bloquer une publication
        print(f"blocked_sounds illisible : {e}", flush=True)
        return set()


def freesound_sounds(query: str, count: int, dest: Path, rng: random.Random,
                     min_dur: int = 90, avoid: set[int] = frozenset()) -> list[dict]:
    key = os.environ["FREESOUND_API_KEY"]
    # Pas de voix, pas de musique, pas de foule ni de circulation :
    # une prise de son en ville peut contenir une chanson diffusée sur place → Content ID.
    exclude = " ".join(f"-tag:{t}" for t in
                       ("voice", "speech", "talking", "music", "melody", "synth", "people", "birds", "bird",
                        "crowd", "chatter", "traffic", "radio", "song"))
    r = _get("https://freesound.org/apiv2/search/text/", params={
        "query": query,
        "filter": f'license:"Creative Commons 0" duration:[{min_dur} TO 3600] {exclude}',
        "sort": "rating_desc",
        "page_size": 60,
        "fields": "id,name,duration,previews,username,url,avg_rating,num_ratings",
        "token": key,
    })
    blocked = blocked_sounds()
    results = [s for s in r.json().get("results", []) if s.get("previews") and s["id"] not in blocked]
    fresh = [s for s in results if s["id"] not in avoid] or results
    top = fresh[:max(count * 3, 12)]
    rng.shuffle(top)
    chosen = top[:count]
    dest.mkdir(parents=True, exist_ok=True)
    out = []
    for s in chosen:
        url = s["previews"].get("preview-hq-ogg") or s["previews"]["preview-hq-mp3"]
        ext = ".ogg" if url.endswith(".ogg") else ".mp3"
        path = _download(url, dest / f"fs_{s['id']}{ext}")
        out.append({"id": s["id"], "path": str(path), "name": s["name"],
                    "author": s["username"], "page": s["url"], "duration": s["duration"]})
    print(f"Freesound « {query} » : {len(out)} sons", flush=True)
    return out
