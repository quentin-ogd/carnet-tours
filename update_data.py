import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

with open("lieux.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# 1. Collecte exhaustive des châteaux & manoirs sur la zone Val de Loire / Touraine / Loir-et-Cher via OpenStreetMap
try:
    castle_query = '''
    [out:json][timeout:45];
    (
      node["historic"~"castle|manor"](47.05,0.15,47.70,1.70);
      way["historic"~"castle|manor"](47.05,0.15,47.70,1.70);
      relation["historic"~"castle|manor"](47.05,0.15,47.70,1.70);
    );
    out center 400;
    '''
    req = urllib.request.Request(
        "https://overpass-api.de/api/interpreter",
        data=urllib.parse.urlencode({"data": castle_query}).encode("utf-8"),
        headers={"User-Agent": "CarnetToursBot/4.5"}
    )
    with urllib.request.urlopen(req, timeout=50) as resp:
        osm_ch = json.loads(resp.read().decode("utf-8"))
        existing_ch_names = {c["name"].lower().strip() for c in data.get("chateaux", [])}
        for el in osm_ch.get("elements", []):
            tags = el.get("tags", {})
            name = (tags.get("name") or "").strip()
            if not name or name.lower() in existing_ch_names:
                continue
            lat = el.get("lat") or (el.get("center") or {}).get("lat")
            lng = el.get("lon") or (el.get("center") or {}).get("lon")
            if lat is None or lng is None:
                continue

            city = tags.get("addr:city") or tags.get("addr:suburb") or "Val de Loire"
            opening = tags.get("opening_hours") or "Horaires selon saison / visite extérieure"
            website = tags.get("website") or tags.get("contact:website") or ""

            img_url = ""
            if tags.get("wikimedia_commons"):
                fname = urllib.parse.quote(tags["wikimedia_commons"].replace("File:", ""))
                img_url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{fname}?width=900"

            ch_item = {
                "id": f"osm_ch_{el.get('id')}",
                "name": name,
                "city": city,
                "lat": round(float(lat), 5),
                "lng": round(float(lng), 5),
                "visitHours": 2.0,
                "brunchStatus": "non",
                "brunchInfo": "Consulter sur place / environs",
                "ticketPrice": "Voir billetterie / accès libre selon domaine",
                "openingHours": opening,
                "highlights": f"Château / domaine recensé sur OpenStreetMap ({city})."
            }
            if website:
                ch_item["website"] = website
            if img_url:
                ch_item["image"] = img_url

            data.setdefault("chateaux", []).append(ch_item)
            existing_ch_names.add(name.lower())
except Exception as e:
    print("Overpass castles info:", e)

# 2. Collecte exhaustive des bars, pubs, cafés, salons de thé, douceurs et restaurants sur OpenStreetMap
try:
    overpass_query = '''
    [out:json][timeout:50];
    (
      node["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food|biergarten"](47.05,0.15,47.70,1.70);
      way["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food|biergarten"](47.05,0.15,47.70,1.70);
    );
    out center 1200;
    '''
    req = urllib.request.Request(
        "https://overpass-api.de/api/interpreter",
        data=urllib.parse.urlencode({"data": overpass_query}).encode("utf-8"),
        headers={"User-Agent": "CarnetToursBot/4.5"}
    )
    with urllib.request.urlopen(req, timeout=55) as resp:
        osm = json.loads(resp.read().decode("utf-8"))
        existing_names = {t["name"].lower().strip() for t in data.get("tours", [])}
        for el in osm.get("elements", []):
            tags = el.get("tags", {})
            name = (tags.get("name") or "").strip()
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
            website = tags.get("website") or tags.get("contact:website") or ""

            app_tags = []
            if amenity in ("bar", "pub", "biergarten"):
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
            if website:
                item["website"] = website
            if img_url:
                item["image"] = img_url

            data.setdefault("tours", []).append(item)
            existing_names.add(name.lower())
except Exception as e:
    print("Overpass tours info:", e)

# 3. Événements publics OpenAgenda (Indre-et-Loire & Loir-et-Cher)
try:
    url = (
        "https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/"
        "evenements-publics-openagenda/records?"
        "where=location_department%20IN%20(%22Indre-et-Loire%22%2C%22Loir-et-Cher%22)%20AND%20firstdate_begin%3E%3Dnow()"
        "&order_by=firstdate_begin%20asc&limit=25"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "CarnetToursBot/4.5"})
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

data["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

with open("lieux.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
