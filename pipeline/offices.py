"""Issuing office -> short label and, for territorial offices, the town it sits in."""
import re

from .gazetteer import key

TOWN_FIX = {"chitoor": "Chittoor", "tirupathi": "Tirupati", "narsaraopeta": "Narasaraopet", "cuddapah": "Kadapa",
            "vishakapatnam": "Visakhapatnam", "hindupuram": "Hindupur", "pulivendula": "Pulivendla", "markapur": "Markapuram"}
TOWNS = ["bhimavaram", "kakinada", "machilipatnam", "chitoor", "chittoor", "visakhapatnam", "vishakapatnam", "vijayawada",
         "anantapur", "nandyal", "eluru", "madanapalle", "amalapuram", "cuddapah", "rajampet", "tenali", "proddatur", "guntur",
         "vizianagaram", "tirupathi", "narsaraopeta", "kovvur", "rajahmundry", "rajamahendravaram", "kurnool", "kadapa", "gudur",
         "dharmavaram", "pulivendula", "srikakulam", "nellore", "adoni", "tekkali", "ongole", "kanigiri", "parvathipuram",
         "markapur", "mylavaram", "kavali", "kalyandurg", "paderu", "peddapuram", "hindupuram"]


def office_info(raw, gazetteer):
    """-> (label, anchor (lat, lon, district) or None, is_territorial)."""
    low = re.sub(r"\s+", " ", raw.lower())
    town = next((t for t in TOWNS if t in low), None)
    nice = TOWN_FIX.get(town, town.title() if town else None)
    if "electrical" in low:
        kind = "Electrical circle" if re.search(r"\bcircle\b", low) else "Electrical division"
    elif re.search(r"\bnh\b", low):
        kind = "NH circle" if low.startswith("se") else "NH division"
    elif low.startswith("se"):
        kind = "SE circle"
    else:
        kind = "EE office"
    label = f"{kind}, {nice}" if nice else re.sub(r"\s+", " ", raw).strip()
    anchor = None
    if nice:
        hits = list(gazetteer.by_key.get(key(nice), ()))
        if hits:
            best = max(hits, key=lambda p: (p.pop, -p.gid))
            anchor = (best.lat, best.lon, best.d)
    # electrical and highway offices serve several districts: too wide to use as a location
    return label, anchor, kind in ("EE office", "SE circle")
