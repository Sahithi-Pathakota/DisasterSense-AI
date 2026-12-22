"""Offline gazetteer baseline. Coordinates are approximate city centres."""
import re

PLACES = {
    "Visakhapatnam": (17.6868, 83.2185, "Andhra Pradesh"),
    "Hyderabad": (17.3850, 78.4867, "Telangana"),
    "Vijayawada": (16.5062, 80.6480, "Andhra Pradesh"),
    "Chennai": (13.0827, 80.2707, "Tamil Nadu"),
    "Mumbai": (19.0760, 72.8777, "Maharashtra"),
    "Kolkata": (22.5726, 88.3639, "West Bengal"),
    "Delhi": (28.6139, 77.2090, "Delhi"),
}
ALIASES = {"Vizag": "Visakhapatnam", "New Delhi": "Delhi"}
SOURCE = "Curated demo city centres (approximate; verify against OpenStreetMap)"


def locate(text: str) -> dict:
    names = {**{name: name for name in PLACES}, **ALIASES}
    matches = []
    for name, canonical in names.items():
        for match in re.finditer(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text, re.I):
            matches.append((match.start(), -len(name), canonical))
    if not matches:
        return {"status": "not_found", "locations": [], "source": SOURCE}
    locations = []
    seen = set()
    for _, _, name in sorted(matches):
        if name in seen:
            continue
        seen.add(name)
        lat, lon, state = PLACES[name]
        locations.append({"name": name, "state": state, "latitude": lat, "longitude": lon,
                          "precision": "approximate city centre"})
    return {"status": "matched", "locations": locations, "source": SOURCE}
