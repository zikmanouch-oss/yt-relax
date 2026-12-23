"""Rajeunit les anciennes vidéos longues : titre unique sans année + nouvelle miniature (23/12/2026).

- Les vidéos de KEEP ne sont pas touchées : ce sont les 3 meilleures, elles servent de témoins.
- La miniature est refaite à partir des clips Pixabay de la vidéo elle-même (clip_ids de history.json).
- Seuls le titre et la miniature changent. Chaque changement est noté dans stats/refresh.json (vues avant).
Usage : refresh_old.py [nombre max de vidéos]   — coût ≈ 100 unités d'API par vidéo (10 000 par jour).
"""
import io
import json
import os
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

import requests
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import titles, visual  # noqa: E402
from src.upload import _client  # noqa: E402

KEEP = {"-szMb_roUyM", "xSfWpwl3D3w", "IGSU5AuUTSo"}
LOG = ROOT / "stats" / "refresh.json"
TMP = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
limit = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 60


def frames(clip_ids: list) -> list[str]:
    out = []
    for cid in clip_ids[:6]:
        try:
            r = requests.get("https://pixabay.com/api/videos/",
                             params={"key": os.environ["PIXABAY_API_KEY"], "id": cid}, timeout=60)
            vids = r.json()["hits"][0]["videos"]
            url = next(vids[k]["thumbnail"] for k in ("medium", "large", "small") if vids.get(k, {}).get("thumbnail"))
            img = requests.get(url, timeout=60)
            img.raise_for_status()
            from PIL import Image
            p = str(TMP / f"clip_{cid}.png")
            Image.open(io.BytesIO(img.content)).convert("RGB").save(p)
            out.append(p)
        except Exception as e:
            print(f"  clip {cid} : image indisponible ({type(e).__name__})")
        time.sleep(0.7)
    return out


def own_frames(vid: str) -> list[str]:
    """Premières vidéos (clips non notés) : images que YouTube a tirées de la vidéo elle-même."""
    from PIL import Image
    out = []
    for name in ("maxres1", "maxres2", "maxres3", "hq720_1", "sd1", "sd2", "sd3"):
        r = requests.get(f"https://i.ytimg.com/vi/{vid}/{name}.jpg", timeout=30)
        if r.status_code != 200:
            continue
        img = Image.open(io.BytesIO(r.content)).convert("RGB")
        if img.width < 640:
            continue
        if img.width * 9 != img.height * 16:      # sd = 4:3 avec bandes noires
            h = img.width * 9 // 16
            img = img.crop((0, (img.height - h) // 2, img.width, (img.height + h) // 2))
        p = str(TMP / f"own_{vid}_{name}.png")
        img.save(p)
        out.append(p)
        if name == "maxres3":
            break
    return out


yt = _client()
history = json.loads((ROOT / "history.json").read_text(encoding="utf-8"))
log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
stats = json.loads((ROOT / "stats" / "daily.json").read_text(encoding="utf-8"))
views = stats[max(stats)]["videos"]
used = {h["title"] for h in history if h["video_id"] in KEEP} | {v["new"] for v in log.values() if v.get("new")}
rank, done = Counter(), 0
for h in history:
    vid, key = h["video_id"], titles.key_of(h) + ("_black" if h.get("black") else "")
    n = rank[key]
    rank[key] += 1
    # déjà fait, témoin, aperçu de 3 min, ou publié avec le nouveau modèle (titre sans année)
    if vid in KEEP or log.get(vid, {}).get("thumb") or h.get("hours", 0) < 1 or "(20" not in h["title"] or done >= limit:
        continue
    new = titles.pick(h, used, n)
    before = log.get(vid)       # titre déjà changé, miniature manquante : on ne refait que la miniature
    if before and before.get("new"):
        new["title"] = before["new"]
    item = yt.videos().list(part="snippet", id=vid).execute().get("items", [])
    if not item:
        print("introuvable :", vid)
        continue
    sn = item[0]["snippet"]
    entry = before or {"date": date.today().isoformat(), "old": sn["title"], "new": None, "thumb": False,
             "views_before": views.get(vid, {}).get("views", 0)}
    body = {k: sn[k] for k in ("description", "categoryId", "tags", "defaultLanguage", "defaultAudioLanguage") if k in sn}
    body["title"] = new["title"]
    if body.get("defaultAudioLanguage") == "zxx":     # l'API refuse toute modification avec cette valeur
        body["defaultAudioLanguage"] = "en"
    try:
        if sn["title"] != new["title"]:
            yt.videos().update(part="snippet", body={"id": vid, "snippet": body}).execute()
        entry["new"] = new["title"]
        used.add(new["title"])
    except HttpError as e:
        print("  titre refusé :", vid, e.reason)
    shots = frames(h.get("clip_ids") or []) or ([] if h.get("black") else own_frames(vid))
    if shots:
        thumb = str(TMP / f"{vid}.jpg")
        visual.thumbnail(max(shots, key=visual.frame_score), new["thumb_line1"], new["thumb_line2"], thumb,
                         new["badge"], new["accent"])
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb, mimetype="image/jpeg")).execute()
            entry["thumb"] = True
        except HttpError as e:
            print("  miniature refusée :", vid, e.reason)
    log[vid] = entry
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    done += 1
    print(f"{vid} | {entry['old']} → {entry['new']} | miniature {entry['thumb']}", flush=True)
print(f"{done} vidéos mises à jour, {len(log)} au total.")
