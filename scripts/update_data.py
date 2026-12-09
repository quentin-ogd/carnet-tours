import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

with open("lieux.json", "r", encoding="utf-8") as f:
    data = json.load(f)

BBOX = "47.34,0.63,47.44,0.75"
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

def query_overpass_python(query):
    last_err = None
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            req = urllib.request.Request(
                endpoint,
                data=urllib.parse.urlencode({"data": query}).encode("utf-8"),
                headers={"User-Agent": "NouveauxReperesBot/5.10"}
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                parsed = json.loads(resp.read().decode("utf-8"))
                if isinstance(parsed, dict) and isinstance(parsed.get("elements"), list):
                    return parsed
        except Exception as err:
            last_err = err
    raise last_err or RuntimeError("Overpass indisponible")

def lookup_cover_image(name, city=""):
    for q in [f"{name} {city}".strip(), name]:
        if not q:
            continue
        try:
            url = f"https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=4&gsrsearch={urllib.parse.quote(q)}&prop=imageinfo&iiprop=url|mime&iiurlwidth=900"
            req = urllib.request.Request(url, headers={"User-Agent": "NouveauxReperesBot/5.10"})
            with urllib.request.urlopen(req, timeout=12) as r:
                d = json.loads(r.read().decode("utf-8"))
                for p in ((d.get("query") or {}).get("pages") or {}).values():
                    info = (p.get("imageinfo") or [{}])[0]
                    mime = (info.get("mime") or "").lower()
                    title = (p.get("title") or "").lower()
                    if (info.get("thumburl") or info.get("url")) and mime.startswith("image/") and "svg" not in mime and "logo" not in title and "map" not in title:
                        return info.get("thumburl") or info.get("url")
        except Exception:
            pass
        try:
            wp_url = f"https://fr.wikipedia.org/w/api.php?action=query&format=json&generator=search&gsrlimit=2&gsrsearch={urllib.parse.quote(q)}&prop=pageimages&pithumbsize=900"
            req = urllib.request.Request(wp_url, headers={"User-Agent": "NouveauxReperesBot/5.10"})
            with urllib.request.urlopen(req, timeout=12) as r:
                d = json.loads(r.read().decode("utf-8"))
                for p in ((d.get("query") or {}).get("pages") or {}).values():
                    thumb = (p.get("thumbnail") or {}).get("source")
                    if thumb:
                        return thumb
        except Exception:
            pass
    return ""

try:
    sortie_query = f'''
    [out:json][timeout:25];
    (
      node["historic"~"castle|manor|monument|ruins|fort|palace|church|cathedral|chapel"]({BBOX});
      way["historic"~"castle|manor|monument|ruins|fort|palace|church|cathedral|chapel"]({BBOX});
      node["amenity"~"place_of_worship|theatre|arts_centre"]({BBOX});
      way["amenity"~"place_of_worship|theatre|arts_centre"]({BBOX});
      node["place"~"square"]({BBOX});
      node["tourism"~"museum|attraction|zoo|theme_park|aquarium|viewpoint|gallery"]({BBOX});
      way["tourism"~"museum|attraction|zoo|theme_park|aquarium|viewpoint|gallery"]({BBOX});
      node["leisure"~"park|garden|nature_reserve|playground"]({BBOX});
      way["leisure"~"park|garden|nature_reserve|playground"]({BBOX});
    );
    out center 1200;
    '''
    osm_ch = query_overpass_python(sortie_query)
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

        city = tags.get("addr:city") or tags.get("addr:suburb") or "France"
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
        elif tags.get("place") == "square" or tags.get("amenity") == "place_of_worship" or tags.get("historic") in ("church", "cathedral", "chapel", "monument"):
            cat = "patrimoine_place"
        elif tags.get("historic") in ("castle", "manor", "palace", "fort"):
            cat = "chateau"
        elif tags.get("tourism") in ("zoo", "aquarium") or tags.get("leisure") in ("park", "garden", "nature_reserve", "playground"):
            cat = "nature"

        img_url = ""
        if tags.get("wikimedia_commons"):
            fname = urllib.parse.quote(tags["wikimedia_commons"].replace("File:", ""))
            img_url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{fname}?width=900"
        else:
            img_url = lookup_cover_image(name, city)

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
    [out:json][timeout:25];
    (
      node["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food|marketplace"]({BBOX});
      way["amenity"~"bar|pub|cafe|restaurant|ice_cream|fast_food|marketplace"]({BBOX});
      node["shop"~"bakery|pastry|confectionery|tea|coffee|chocolate|greengrocer|deli|butcher|cheese|wine|convenience|supermarket|farm|health_food"]({BBOX});
      way["shop"~"bakery|pastry|confectionery|tea|coffee|chocolate|greengrocer|deli|butcher|cheese|wine|convenience|supermarket|farm|health_food"]({BBOX});
    );
    out center 1600;
    '''
    osm = query_overpass_python(overpass_query)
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
        city = tags.get("addr:city") or tags.get("addr:suburb") or tags.get("addr:street") or "France"
        opening = tags.get("opening_hours") or "Horaires habituels (voir fiche Maps)"
        website = tags.get("website") or tags.get("contact:website") or ""
        instagram = tags.get("contact:instagram") or tags.get("instagram") or (website if "instagram.com" in website.lower() else "")

        app_tags = []
        kid_friendly = "oui"
        if amenity in ("bar", "pub"):
            app_tags.extend(["bar", "bruyant"])
            kid_friendly = "non"
        elif amenity == "cafe":
            app_tags.extend(["pose_discussion", "cocooning"])
        elif shop in ("greengrocer", "deli", "butcher", "cheese", "convenience", "supermarket", "farm", "health_food"):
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
