import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

with open("lieux.json", "r", encoding="utf-8") as f:
    data = json.load(f)

BBOX = "46.75,0.05,48.10,2.20"

try:
    sortie_query = f'''
    [out:json][timeout:65];
    (
      node["historic"~"castle|manor|monument|ruins|fort|palace|archaeological_site|mine|church|cathedral|chapel|memorial"]({BBOX});
      way["historic"~"castle|manor|monument|ruins|fort|palace|archaeological_site|mine|church|cathedral|chapel|memorial"]({BBOX});
      node["amenity"~"place_of_worship|theatre|arts_centre|cinema|library|fountain|townhall"]({BBOX});
      way["amenity"~"place_of_worship|theatre|arts_centre|cinema|library|fountain|townhall"]({BBOX});
      node["place"~"square"]({BBOX});
      way["place"~"square"]({BBOX});
      node["tourism"~"museum|attraction|zoo|theme_park|aquarium|viewpoint|gallery|artwork"]({BBOX});
      way["tourism"~"museum|attraction|zoo|theme_park|aquarium|viewpoint|gallery|artwork"]({BBOX});
      node["leisure"~"park|garden|water_park|bowling_alley|escape_game|nature_reserve|playground|bird_hide|dog_park"]({BBOX});
      way["leisure"~"park|garden|water_park|bowling_alley|escape_game|nature_reserve|playground|bird_hide|dog_park"]({BBOX});
    );
    out center 2500;
    '''
    req = urllib.request.Request(
        "https://overpass-api.de/api/interpreter",
        data=urllib.parse.urlencode({"data": sortie_query}).encode("utf-8"),
        headers={"User-Agent": "CarnetToursBot/5.6"}
    )
    with urllib.request.urlopen(req, timeout=75) as resp:
        osm_ch = json.loads(resp.read().decode("utf-8"))
        existing_ch_keys = {f"{c['name'].lower().strip()}_{round(float(c.get('lat', 0)), 4)}" for c in data.get("chateaux", [])}
        for el in osm_ch.get("elements", []):
            tags = el.get("tags", {})
            name = (tags.get("name") or "").strip()
            lat = el.get("lat") or (el.get("center") or {}).get("lat")
            lng = el.get("lon") or (el.get("center") or {}).get("lon")
            if not name or lat is None or lng is None:
                continue
            key = f"{name.lower().strip()}_{round(float(lat), 4)}"
            if key in existing_ch_keys:
                continue

            city = tags.get("addr:city") or tags.get("addr:suburb") or "Val de Loire"
            opening = tags.get("opening_hours") or "Horaires selon lieu / accès libre"
            website = tags.get("website") or tags.get("contact:website") or ""
            instagram = tags.get("contact:instagram") or tags.get("instagram") or (website if "instagram.com" in website.lower() else "")

            combo = f"{name} {tags.get('historic', '')} {tags.get('tourism', '')} {tags.get('amenity', '')} {tags.get('place', '')} {tags.get('leisure', '')}".lower()
            cat = "loisir"
            if any(k in combo for k in ("troglody", "cave", "labyrinthe", "montgolfi", "toue", "gabarre", "minier")):
                cat = "insolite"
            elif tags.get("amenity") in ("theatre", "arts_centre") or any(k in combo for k in ("théâtre", "theatre", "opéra")):
                cat = "theatre"
            elif tags.get("tourism") in ("museum", "gallery") or any(k in combo for k in ("musée", "musee", "galerie", "gallery")):
                cat = "musee"
            elif tags.get("place") == "square" or tags.get("amenity") == "place_of_worship" or tags.get("historic") in ("church", "cathedral", "chapel", "monument", "memorial"):
                cat = "patrimoine_place"
            elif tags.get("historic") in ("castle", "manor", "palace", "fort"):
                cat = "chateau"
            elif tags.get("tourism") in ("zoo", "aquarium") or tags.get("leisure") in ("park", "garden", "nature_reserve", "playground", "bird_hide", "dog_park"):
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
                "ticketPrice": "Accès libre / gratuit" if tags.get("fee") == "no" else "Voir billetterie / accès libre selon lieu",
                "openingHours": opening,
                "highlights": f"Lieu recensé sur OpenStreetMap ({city})."
            }
            if website:
                ch_item["website"] = website
            if instagram:
                ch_item["instagram"] = instagram
            if img_url:
                ch_item["image"] = img_url

            data.setdefault("chateaux", []).append(ch_item)
            existing_ch_keys.add(key)
except Exception as e:
    print("Overpass sorties info:", e)

try:
    overpass_query = f'''
    [out:json][timeout:70];
    (
      node["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food|biergarten|food_court|marketplace"]({BBOX});
      way["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food|biergarten|food_court|marketplace"]({BBOX});
      node["shop"~"bakery|pastry|confectionery|tea|coffee|chocolate|greengrocer|deli|butcher|cheese|seafood|wine|convenience|supermarket|farm|health_food|frozen_food|spices|nuts|beverages|alcohol"]({BBOX});
      way["shop"~"bakery|pastry|confectionery|tea|coffee|chocolate|greengrocer|deli|butcher|cheese|seafood|wine|convenience|supermarket|farm|health_food|frozen_food|spices|nuts|beverages|alcohol"]({BBOX});
    );
    out center 3500;
    '''
    req = urllib.request.Request(
        "https://overpass-api.de/api/interpreter",
        data=urllib.parse.urlencode({"data": overpass_query}).encode("utf-8"),
        headers={"User-Agent": "CarnetToursBot/5.6"}
    )
    with urllib.request.urlopen(req, timeout=75) as resp:
        osm = json.loads(resp.read().decode("utf-8"))
        existing_keys = {f"{t['name'].lower().strip()}_{round(float(t.get('lat', 0)), 4)}" for t in data.get("tours", [])}
        for el in osm.get("elements", []):
            tags = el.get("tags", {})
            name = (tags.get("name") or "").strip()
            lat = el.get("lat") or (el.get("center") or {}).get("lat")
            lng = el.get("lon") or (el.get("center") or {}).get("lon")
            if not name or lat is None or lng is None:
                continue
            key = f"{name.lower().strip()}_{round(float(lat), 4)}"
            if key in existing_keys:
                continue

            amenity = tags.get("amenity") or ""
            shop = tags.get("shop") or ""
            kind_tag = amenity or shop
            cuisine = (tags.get("cuisine") or "").replace(";", ", ")
            city = tags.get("addr:city") or tags.get("addr:suburb") or tags.get("addr:street") or "Val de Loire"
            opening = tags.get("opening_hours") or "Horaires habituels (voir fiche Maps)"
            website = tags.get("website") or tags.get("contact:website") or ""
            instagram = tags.get("contact:instagram") or tags.get("instagram") or (website if "instagram.com" in website.lower() else "")

            app_tags = []
            kid_friendly = "oui"
            if amenity in ("bar", "pub", "biergarten"):
                app_tags.extend(["bar", "bruyant"])
                kid_friendly = "non"
            elif amenity == "cafe":
                app_tags.extend(["pose_discussion", "cocooning"])
            elif shop in ("greengrocer", "deli", "butcher", "cheese", "seafood", "convenience", "supermarket", "farm", "health_food", "frozen_food", "spices", "nuts", "beverages", "alcohol"):
                app_tags.append("epicerie")
            elif shop in ("bakery", "pastry"):
                app_tags.extend(["boulangerie_patisserie", "douceurs"])
            elif amenity == "marketplace" or shop == "wine":
                app_tags.extend(["marche_traiteur", "epicerie"])
            elif amenity == "fast_food":
                app_tags.extend(["snack_rapide", "resto"])
            elif shop in ("ice_cream", "confectionery", "tea", "coffee", "chocolate"):
                app_tags.append("douceurs")
            else:
                app_tags.append("resto")

            if any(k in f"{name} {cuisine}".lower() for k in ("burger", "pizza", "kebab", "tacos", "sandwich", "wrap", "snack")):
                app_tags.append("snack_rapide")
            if any(k in f"{cuisine} {shop}".lower() for k in ("pastry", "cake", "tea", "coffee", "ice_cream", "bakery", "chocolate")):
                app_tags.append("douceurs")
            if "brunch" in f"{name} {cuisine}".lower():
                app_tags.append("brunch")
            if tags.get("outdoor_seating") == "yes":
                app_tags.append("terrasse")

            img_url = ""
            if tags.get("wikimedia_commons"):
                fname = urllib.parse.quote(tags["wikimedia_commons"].replace("File:", ""))
                img_url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{fname}?width=900"
            elif tags.get("image", "").startswith("http"):
                img_url = tags["image"]

            item = {
                "id": f"osm_{el.get('id')}",
                "name": name,
                "area": city,
                "lat": round(float(lat), 5),
                "lng": round(float(lng), 5),
                "price": "€" if kind_tag in ("convenience", "supermarket", "marketplace", "bakery", "fast_food") else "€€",
                "cuisine": cuisine or kind_tag.replace("_", " ").capitalize(),
                "kidFriendly": kid_friendly,
                "openingHours": opening,
                "tags": list(dict.fromkeys(app_tags)),
                "specialty": f"{kind_tag.replace('_', ' ').capitalize()}{f' ({cuisine})' if cuisine else ''} — {city}.",
                "menuInfo": "Tarifs, menus & produits selon carte / étal sur place."
            }
            if website:
                item["website"] = website
            if instagram:
                item["instagram"] = instagram
            if img_url:
                item["image"] = img_url

            data.setdefault("tours", []).append(item)
            existing_keys.add(key)
except Exception as e:
    print("Overpass tours info:", e)

data["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

with open("lieux.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
