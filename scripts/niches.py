"""Étude des niches (lecture seule), 02/01/2027 : où une PETITE chaîne fait-elle des vues sur des vidéos longues ?

Pour chaque recherche : vidéos de plus de 20 min publiées il y a 7 à 90 jours, triées par vues. On regarde surtout les chaînes
de moins de 5 000 abonnés (comme nous), pas les grosses. Mode « live » : directs en cours et nombre de spectateurs.
Coût : 100 unités par recherche (10 000 par jour) + quelques unités. Rien n'est enregistré : résultats dans le journal du run.
Usage : niches.py top|live|typical [recherche ; recherche ; …]"""
import re
import statistics as S
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.upload import _client  # noqa: E402

TOP = ["rain sounds for sleeping", "rain sounds black screen", "thunderstorm sounds black screen", "432 hz sleep music",
       "528 hz healing music", "deep sleep music", "sleep piano music", "piano rain sleep", "delta waves sleep",
       "binaural beats sleep", "brown noise black screen", "white noise baby sleep", "baby lullaby sleep music",
       "womb sounds baby", "fan noise sleep", "fireplace sounds", "snowstorm sounds sleep", "ocean waves sleep",
       "waterfall sounds", "pomodoro timer", "study music focus", "adhd focus music", "sleep story for adults",
       "boring history for sleep", "bedtime story black screen", "sleep meditation talk down", "yoga nidra sleep",
       "dog calming music", "cat relaxing music", "tinnitus relief sound", "airplane cabin white noise",
       "train sounds sleep", "jazz cozy cafe ambience", "medieval fantasy ambience", "quran recitation sleep",
       "bible verses for sleep", "tibetan singing bowls", "green noise sleep", "vacuum cleaner sound baby",
       "hair dryer sound sleep", "space ambient sleep", "dark ambient sleep"]
LIVE = ["rain sounds live", "sleep music live", "432 hz live", "brown noise live", "white noise baby live",
        "piano music live 24/7", "study with me live pomodoro", "fireplace live", "thunderstorm live", "dog music live"]
mode = sys.argv[1] if len(sys.argv) > 1 else "top"
given = [q.strip() for q in " ".join(sys.argv[2:]).split(";") if q.strip()]
yt, now = _client(), datetime.now(timezone.utc)


def secs(d):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    a, b, c, e = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
    return a * 86400 + b * 3600 + c * 60 + e


def details(ids, part):
    out = []
    for k in range(0, len(ids), 50):
        out += yt.videos().list(part=part, id=",".join(ids[k:k + 50])).execute().get("items", [])
    return out


def channels(ids):
    ids, out = list(dict.fromkeys(ids)), {}
    for k in range(0, len(ids), 50):
        for c in yt.channels().list(part="statistics,snippet", id=",".join(ids[k:k + 50])).execute().get("items", []):
            out[c["id"]] = (int(c["statistics"].get("subscriberCount", 0)), int(c["statistics"].get("videoCount", 0)),
                            c["snippet"]["publishedAt"][:10])
    return out


iso = lambda d: (now - timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
for q in given or (LIVE if mode == "live" else TOP):
    try:
        if mode in ("live", "livetypical"):      # livetypical : sans tri par audience, pour voir un direct ordinaire
            r = yt.search().list(part="id", q=q, type="video", eventType="live", maxResults=50,
                                 order="viewCount" if mode == "live" else "date").execute()
            vs = details([i["id"]["videoId"] for i in r.get("items", [])], "snippet,liveStreamingDetails")
            ch = channels([v["snippet"]["channelId"] for v in vs])
            rows = [(int(v.get("liveStreamingDetails", {}).get("concurrentViewers", 0)), *ch.get(v["snippet"]["channelId"], (0, 0, "")),
                     v["liveStreamingDetails"].get("actualStartTime", "")[:10], v["snippet"]["title"][:70]) for v in vs]
            small = sorted([x for x in rows if x[1] < 5000], reverse=True)
            med = S.median([x[0] for x in small]) if small else 0
            n = lambda k: sum(x[0] >= k for x in small)  # noqa: E731
            print(f"## {q} | directs={len(rows)} petites={len(small)} spectateurs médians petites={med} "
                  f"moyenne={S.mean([x[0] for x in small] or [0]):.0f} | >=1:{n(1)} >=3:{n(3)} >=10:{n(10)} >=50:{n(50)} "
                  f"| moins de 500 ab. : {sorted([x[0] for x in small if x[1] < 500], reverse=True)}")
            for x in small[:6]:
                print(f"   {x[0]} spect. | {x[1]} ab. | créée {x[3]} | depuis {x[4]} | {x[5]}")
            continue
        kw = dict(order="viewCount", publishedAfter=iso(90), publishedBefore=iso(7))
        if mode == "typical":      # tirage sans tri par vues : ce que fait une vidéo ordinaire
            kw = dict(order="date", publishedAfter=iso(40), publishedBefore=iso(28))
        r = yt.search().list(part="id", q=q, type="video", videoDuration="long", maxResults=50, **kw).execute()
        vs = details([i["id"]["videoId"] for i in r.get("items", [])], "snippet,contentDetails,statistics")
        ch = channels([v["snippet"]["channelId"] for v in vs])
        rows = []
        for v in vs:
            sub, nb, born = ch.get(v["snippet"]["channelId"], (0, 0, ""))
            rows.append((int(v["statistics"].get("viewCount", 0)), sub, nb, born, v["snippet"]["publishedAt"][:10],
                         secs(v["contentDetails"].get("duration")) / 3600, v["snippet"]["title"][:80]))
        rows.sort(reverse=True)
        small = [x for x in rows if x[1] < 5000]
        allm = S.median([x[0] for x in rows[:20]]) if rows else 0
        sm = S.median([x[0] for x in small]) if small else 0
        print(f"## {q} | n={len(rows)} médiane top20={allm:.0f} | petites chaînes={len(small)} médiane={sm:.0f} "
              f">1k={sum(x[0] > 1000 for x in small)} >10k={sum(x[0] > 10000 for x in small)}")
        for x in small[:4]:
            print(f"   {x[0]} vues | {x[1]} ab. | {x[2]} vid. | créée {x[3]} | {x[4]} | {x[5]:.1f} h | {x[6]}")
    except Exception as e:
        print(f"## {q} | ERREUR {type(e).__name__} {str(e)[:160]}")
        if "quota" in str(e).lower():
            break
