import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

with open("lieux.json", "r", encoding="utf-8") as f:
    data = json.load(f)

try:
    url = (
        "https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/"
        "evenements-publics-openagenda/records?"
        "where=location_department%3D%22Indre-et-Loire%22%20AND%20firstdate_begin%3E%3Dnow()"
        "&order_by=firstdate_begin%20asc&limit=20"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "CarnetToursBot/4.3"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        existing_titles = {e["title"].lower() for e in data.get("events", [])}
        for rec in res.get("results", []):
            title = rec.get("title_fr")
            if not title or title.lower() in existing_titles:
                continue
            data.setdefault("events", []).append({
                "title": title,
                "dateLabel": (rec.get("firstdate_begin") or "")[:10] or "À venir",
                "location": rec.get("location_name") or rec.get("location_city") or "Indre-et-Loire",
                "description": (rec.get("description_fr") or "")[:200],
                "url": rec.get("canonicalurl") or ""
            })
            existing_titles.add(title.lower())
except Exception as e:
    print("OpenAgenda info:", e)

try:
    overpass_query = '''
    [out:json][timeout:30];
    area["name"="Tours"]["boundary"="administrative"]->.searchArea;
    (
      node["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food"](area.searchArea);
      way["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food"](area.searchArea);
    );
    out center 250;
    '''
    overpass_url = "https://overpass-api.de/api/interpreter"
    req = urllib.request.Request(
        overpass_url,
        data=urllib.parse.urlencode({"data": overpass_query}).encode("utf-8"),
        headers={"User-Agent": "CarnetToursBot/4.3"}
    )
    with urllib.request.urlopen(req, timeout=35) as resp:
        osm = json.loads(resp.read().decode("utf-8"))
        existing_names = {t["name"].lower() for t in data.get("tours", [])}
        for el in osm.get("elements", []):
            tags = el.get("tags", {})
            name = tags.get("name")
            if not name or name.lower() in existing_names:
                continue
            lat = el.get("lat") or (el.get("center") or {}).get("lat")
            lng = el.get("lon") or (el.get("center") or {}).get("lon")
            if lat is None or lng is None:
                continue

            amenity = tags.get("amenity", "")
            cuisine = (tags.get("cuisine") or "").replace(";", ", ")
            opening = tags.get("opening_hours") or "Horaires habituels (voir fiche Maps)"
            app_tags = []
            if amenity in ("bar", "pub"):
                app_tags.extend(["bar", "bruyant"])
            elif amenity == "cafe":
                app_tags.extend(["pose_discussion", "cocooning"])
            elif amenity == "ice_cream":
                app_tags.append("douceurs")
            else:
                app_tags.append("resto")

            if "pastry" in cuisine or "cake" in cuisine or "tea" in cuisine or "coffee" in cuisine:
                app_tags.append("douceurs")
            if "brunch" in cuisine:
                app_tags.append("brunch")
            if tags.get("outdoor_seating") == "yes":
                app_tags.append("terrasse")

            data["tours"].append({
                "id": f"osm_{el.get('id')}",
                "name": name,
                "area": tags.get("addr:street") or tags.get("addr:suburb") or "Tours",
                "lat": round(float(lat), 5),
                "lng": round(float(lng), 5),
                "price": "€€",
                "cuisine": cuisine or amenity.capitalize(),
                "openingHours": opening,
                "tags": list(dict.fromkeys(app_tags)),
                "specialty": f"Lieu recensé à Tours ({cuisine or amenity}).",
                "menuInfo": "Menus & tarifs selon carte de l'établissement."
            })
            existing_names.add(name.lower())
except Exception as e:
    print("Overpass info:", e)

data["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

with open("lieux.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
