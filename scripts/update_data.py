import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

with open("lieux.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# 1. Collecte exhaustive des châteaux, musées, parcs, zoos & activités sur OpenStreetMap
try:
    sortie_query = '''
    [out:json][timeout:50];
    (
      node["historic"~"castle|manor|monument"](47.05,0.15,47.70,1.70);
      way["historic"~"castle|manor|monument"](47.05,0.15,47.70,1.70);
      node["tourism"~"museum|attraction|zoo|theme_park|aquarium|gallery"](47.05,0.15,47.70,1.70);
      way["tourism"~"museum|attraction|zoo|theme_park|aquarium|gallery"](47.05,0.15,47.70,1.70);
      node["leisure"~"park|garden|water_park|bowling_alley|escape_game"](47.05,0.15,47.70,1.70);
      way["leisure"~"park|garden|water_park|bowling_alley|escape_game"](47.05,0.15,47.70,1.70);
    );
    out center 700;
    '''
    req = urllib.request.Request(
        "https://overpass-api.de/api/interpreter",
        data=urllib.parse.urlencode({"data": sortie_query}).encode("utf-8"),
        headers={"User-Agent": "CarnetToursBot/5.0"}
    )
    with urllib.request.urlopen(req, timeout=55) as resp:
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
            opening = tags.get("opening_hours") or "Horaires selon saison / accès libre"
            website = tags.get("website") or tags.get("contact:website") or ""

            cat = "loisir"
            if tags.get("historic"):
                cat = "chateau"
            elif tags.get("tourism") in ("museum", "gallery"):
                cat = "musee"
            elif tags.get("tourism") in ("zoo", "aquarium") or tags.get("leisure") in ("park", "garden"):
                cat = "nature"

            img_url = ""
            if tags.get("wikimedia_commons"):
                fname = urllib.parse.quote(tags["wikimedia_commons"].replace("File:", ""))
                img_url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{fname}?width=900"

            ch_item = {
                "id": f"osm_s_{el.get('id')}",
                "name": name,
                "city": city,
                "lat": round(float(lat), 5),
                "lng": round(float(lng), 5),
                "category": cat,
                "kidFriendly": "oui",
                "visitHours": 2.0,
                "brunchStatus": "non",
                "ticketPrice": "Accès gratuit" if tags.get("fee") == "no" else "Voir billetterie / accès libre selon lieu",
                "openingHours": opening,
                "highlights": f"Lieu recensé sur OpenStreetMap ({city})."
            }
            if website:
                ch_item["website"] = website
            if img_url:
                ch_item["image"] = img_url

            data.setdefault("chateaux", []).append(ch_item)
            existing_ch_names.add(name.lower())
except Exception as e:
    print("Overpass sorties info:", e)

# 2. Collecte exhaustive des bars, pubs, cafés, salons de thé, douceurs et restaurants
try:
    overpass_query = '''
    [out:json][timeout:50];
    (
      node["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food|biergarten"](47.05,0.15,47.70,1.70);
      way["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food|biergarten"](47.05,0.15,47.70,1.70);
    );
    out center 1500;
    '''
    req = urllib.request.Request(
        "https://overpass-api.de/api/interpreter",
        data=urllib.parse.urlencode({"data": overpass_query}).encode("utf-8"),
        headers={"User-Agent": "CarnetToursBot/5.0"}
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
            kid_friendly = "oui"
            if amenity in ("bar", "pub", "biergarten"):
                app_tags.extend(["bar", "bruyant"])
                kid_friendly = "non"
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
                "kidFriendly": kid_friendly,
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

data["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

with open("lieux.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
