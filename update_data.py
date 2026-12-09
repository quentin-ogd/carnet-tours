import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

with open("lieux.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# 1. OpenAgenda (Indre-et-Loire & Loir-et-Cher)
try:
    url = (
        "https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/"
        "evenements-publics-openagenda/records?"
        "where=location_department%20IN%20(%22Indre-et-Loire%22%2C%22Loir-et-Cher%22)%20AND%20firstdate_begin%3E%3Dnow()"
        "&order_by=firstdate_begin%20asc&limit=25"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "CarnetToursBot/4.4"})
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
                "location": rec.get("location_name") or rec.get("location_city") or "Val de Loire",
                "description": (rec.get("description_fr") or "")[:200],
                "url": rec.get("canonicalurl") or ""
            })
            existing_titles.add(title.lower())
except Exception as e:
    print("OpenAgenda info:", e)

# 2. OpenStreetMap Overpass API : zone élargie autour de Tours (bounding box Val de Loire)
try:
    overpass_query = '''
    [out:json][timeout:45];
    (
      node["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food"](47.10,0.20,47.65,1.60);
      way["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food"](47.10,0.20,47.65,1.60);
    );
    out center 600;
    '''
    overpass_url = "https://overpass-api.de/api/interpreter"
    req = urllib.request.Request(
        overpass_url,
        data=urllib.parse.urlencode({"data": overpass_query}).encode("utf-8"),
        headers={"User-Agent": "CarnetToursBot/4.4"}
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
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
            city = tags.get("addr:city") or tags.get("addr:suburb") or tags.get("addr:street") or "Val de Loire"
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

            if any(k in cuisine.lower() for k in ("pastry", "cake", "tea", "coffee", "ice_cream", "bakery")):
                app_tags.append("douceurs")
            if "brunch" in cuisine.lower():
                app_tags.append("brunch")
            if tags.get("outdoor_seating") == "yes":
                app_tags.append("terrasse")

            # Si un lien image/wikimedia est présent sur OSM, on l'utilise
            img_url = ""
            if tags.get("wikimedia_commons"):
                fname = urllib.parse.quote(tags["wikimedia_commons"].replace("File:", ""))
                img_url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{fname}?width=800"
            elif tags.get("image", "").startswith("http"):
                img_url = tags["image"]

            item = {
                "id": f"osm_{el.get('id')}",
                "name": name,
                "area": city,
                "lat": round(float(lat), 5),
                "lng": round(float(lng), 5),
                "price": "€€",
                "cuisine": cuisine or amenity.capitalize(),
                "openingHours": opening,
                "tags": list(dict.fromkeys(app_tags)),
                "specialty": f"{amenity.capitalize()} ({cuisine or 'carte variée'}) — {city}.",
                "menuInfo": "Menus & tarifs selon carte sur place."
            }
            if img_url:
                item["image"] = img_url

            data["tours"].append(item)
            existing_names.add(name.lower())
except Exception as e:
    print("Overpass info:", e)

data["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

with open("lieux.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
