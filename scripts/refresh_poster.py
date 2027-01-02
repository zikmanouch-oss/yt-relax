"""Affiche noir et blanc + nouveau titre sur des vidéos déjà en ligne (02/01/2027).

Usage : refresh_poster.py ID [ID …]. Titres : TITLES ci-dessous (sinon le titre ne change pas). Chaque changement est noté dans
stats/refresh.json (ancien et nouveau titre), comme pour scripts/refresh_old.py."""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import titles, visual  # noqa: E402
from src.upload import _client  # noqa: E402

TITLES = {"DLvhj_-Bvps": "SHHH… Soft Shushing for Baby Sleep | 10 Hours, Black Screen",
          "-RR7xkKcE5o": "SHHH… Gentle Shushing for a Fussy Baby | 10 Hours, Night Sky"}
LOG = ROOT / "stats" / "refresh.json"
hist = {h["video_id"]: h for h in json.loads((ROOT / "history.json").read_text(encoding="utf-8"))}
log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {}
yt = _client()
for vid in sys.argv[1:]:
    h = hist[vid]
    p = titles.POSTER.get(h["theme"]) or titles.POSTER_BLACK[h["theme"]]
    thumb = str(Path(os.environ.get("RUNNER_TEMP", "/tmp")) / f"{vid}.jpg")
    visual.poster(*p, f"{h['hours']:g} HOURS", thumb, seed=h["seed"])
    if vid in TITLES:
        sn = yt.videos().list(part="snippet", id=vid).execute()["items"][0]["snippet"]
        old = sn["title"]
        keep = {k: sn[k] for k in ("description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage") if k in sn}
        if keep.get("defaultAudioLanguage") == "zxx":      # valeur refusée par l'API
            keep["defaultAudioLanguage"] = "en"
        yt.videos().update(part="snippet", body={"id": vid, "snippet": {**keep, "title": TITLES[vid]}}).execute()
        log[vid] = {**log.get(vid, {}), "old": log.get(vid, {}).get("old", old), "before": old, "new": TITLES[vid],
                    "date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "poster": True}
        print("titre :", vid, old, "→", TITLES[vid])
    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb, mimetype="image/jpeg")).execute()
    print("affiche :", vid, p)
LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
