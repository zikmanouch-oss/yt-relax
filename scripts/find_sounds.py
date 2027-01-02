"""Cherche des sons Freesound CC0 (lecture seule) : find_sounds.py "shush ; shh baby" → liste dans le journal."""
import os
import sys

import requests

for q in [x.strip() for x in " ".join(sys.argv[1:]).split(";") if x.strip()]:
    r = requests.get("https://freesound.org/apiv2/search/text/", timeout=60, params={
        "query": q, "filter": 'license:"Creative Commons 0" duration:[0.4 TO 600]', "sort": "score", "page_size": 25,
        "fields": "id,name,duration,username,avg_rating,num_ratings,num_downloads,tags,description,samplerate",
        "token": os.environ["FREESOUND_API_KEY"]}).json()
    print(f"## {q} | {r.get('count')} sons")
    for s in r.get("results", []):
        print(f"   {s['id']} | {s['duration']:.1f}s | {s['samplerate']:.0f} | dl {s['num_downloads']} | {s['avg_rating']:.1f} | {s['name'][:50]} "
              f"| {','.join(s['tags'])[:90]} | {' '.join(s['description'].split())[:170]}")

# « get=790619,173115 » : enregistre l'aperçu haute qualité (CC0) dans assets/shush/
for a in " ".join(sys.argv[1:]).split():
    if a.startswith("get="):
        os.makedirs("assets/shush", exist_ok=True)
        for i in a[4:].split(","):
            s = requests.get(f"https://freesound.org/apiv2/sounds/{i}/", timeout=60, params={"token": os.environ["FREESOUND_API_KEY"]}).json()
            assert "publicdomain/zero" in s["license"], s["license"]
            open(f"assets/shush/{i}.ogg", "wb").write(requests.get(s["previews"]["preview-hq-ogg"], timeout=120).content)
            print("   OK", i, s["name"], s["license"], s["username"], "|", " ".join(s["description"].split())[:400])
