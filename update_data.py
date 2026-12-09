import json
import urllib.request
import urllib.parse
from datetime import datetime

with open("lieux.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# 1. Récupération automatique d'événements publics autour de Tours / Châteaux via OpenDataSoft (OpenAgenda public)
try:
    url = (
        "https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/"
        "evenements-publics-openagenda/records?"
        "where=location_department%3D%22Indre-et-Loire%22%20AND%20firstdate_begin%3E%3Dnow()"
        "&order_by=firstdate_begin%20asc&limit=15"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "CarnetToursBot/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        events = []
        for rec in res.get("results", []):
            title = rec.get("title_fr") or "Événement en Touraine"
            loc = rec.get("location_name") or rec.get("location_city") or "Indre-et-Loire"
            date_str = (rec.get("firstdate_begin") or "")[:10]
            desc = (rec.get("description_fr") or "")[:180]
            link = rec.get("canonicalurl") or ""
            events.append({
                "title": title,
                "dateLabel": date_str,
                "location": loc,
                "description": desc,
                "url": link
            })
        if events:
            data["events"] = events
except Exception as e:
    print("OpenAgenda fetch warning:", e)

# 2. Enrichissement automatique des cafés / salons de thé / restos à Tours via OpenStreetMap (Overpass API)
try:
    overpass_query = '''
    [out:json][timeout:25];
    area["name"="Tours"]["boundary"="administrative"]->.searchArea;
    (
      node["amenity"~"cafe|restaurant|tea"](area.searchArea);
    );
    out body 120;
    '''
    overpass_url = "https://overpass-api.de/api/interpreter"
    req = urllib.request.Request(
        overpass_url,
        data=urllib.parse.urlencode({"data": overpass_query}).encode("utf-8"),
        headers={"User-Agent": "CarnetToursBot/1.0"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        osm = json.loads(resp.read().decode("utf-8"))
        existing_names = {t["name"].lower() for t in data.get("tours", [])}
        for el in osm.get("elements", []):
            tags = el.get("tags", {})
            name = tags.get("name")
            if not name or name.lower() in existing_names:
                continue
            amenity = tags.get("amenity", "")
            cuisine = tags.get("cuisine", "")
            app_tags = []
            if amenity == "cafe" or "coffee" in cuisine or "tea" in cuisine:
                app_tags.extend(["pose_discussion", "douceurs"])
            if "pastry" in cuisine or "cake" in cuisine or "ice_cream" in cuisine:
                app_tags.append("douceurs")
            if "brunch" in cuisine:
                app_tags.append("brunch")
            if amenity == "restaurant":
                app_tags.append("resto")
            if tags.get("outdoor_seating") == "yes":
                app_tags.append("terrasse")
            if not app_tags:
                app_tags.append("resto")

            data["tours"].append({
                "id": f"osm_{el.get('id')}",
                "name": name,
                "area": tags.get("addr:street") or "Tours",
                "tags": list(dict.fromkeys(app_tags)),
                "specialty": f"Importé auto OSM ({cuisine or amenity})"
            })
            existing_names.add(name.lower())
except Exception as e:
    print("Overpass fetch warning:", e)

data["updatedAt"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

with open("lieux.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
