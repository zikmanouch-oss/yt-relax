"""Nouvelle miniature « horloge » des minuteurs d'étude déjà en ligne (02/01/2027). Titre inchangé, pour mesurer
l'effet de la miniature seule. Repère avant : 0,5 % de clics (wu0oCmO1JNw) et 0,4 % (RGwPcAOGKhs)."""
import io
import json
import os
import sys
import time
from pathlib import Path

import requests
from PIL import Image
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import titles, visual  # noqa: E402
from src.upload import _client  # noqa: E402

TMP = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
yt = _client()
ONLY = set(sys.argv[1:])      # IDs à refaire ; vide = tous
for h in json.loads((ROOT / "history.json").read_text(encoding="utf-8")):
    if not h["theme"].startswith("study") or not h.get("timer") or (ONLY and h["video_id"] not in ONLY):
        continue
    shots = []
    for cid in (h.get("clip_ids") or [])[:10]:
        try:
            v = requests.get("https://pixabay.com/api/videos/", params={"key": os.environ["PIXABAY_API_KEY"], "id": cid},
                             timeout=60).json()["hits"][0]
            print("clip", cid, ":", v["tags"])
            if h["theme"] == "study_rain" and "rain" not in v["tags"].lower():
                continue      # fumée colorée le 02/01 : l'image doit montrer la pluie annoncée
            v = v["videos"]
            url = next(v[k]["thumbnail"] for k in ("medium", "large", "small") if v.get(k, {}).get("thumbnail"))
            p = str(TMP / f"st_{cid}.png")
            Image.open(io.BytesIO(requests.get(url, timeout=60).content)).convert("RGB").save(p)
            shots.append(p)
        except Exception as e:
            print("clip", cid, type(e).__name__)
        time.sleep(0.7)
    if not shots:
        print("aucune image :", h["video_id"])
        continue
    thumb = str(TMP / f"{h['video_id']}.jpg")
    visual.timer_thumbnail(max(shots, key=visual.frame_score), titles.parse_timer(h["timer"])[0],
                           "STUDY WITH RAIN" if h["theme"] == "study_rain" else "FOCUS + BROWN NOISE", thumb,
                           f"{h['hours']:g} HOURS")
    yt.thumbnails().set(videoId=h["video_id"], media_body=MediaFileUpload(thumb, mimetype="image/jpeg")).execute()
    print("miniature changée :", h["video_id"], h["title"])
