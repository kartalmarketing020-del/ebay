"""Hourly hunt around Sindelfingen (default) or another place: only ads posted in the last N minutes.
Usage: python3 hunt.py OUT.json [MINUTES=75] [PLACE=sindelfingen]
Writes ads that pass a coarse filter, with full text and seller info, for manual review."""
import datetime
import json
import re
import sys
import zoneinfo

import ka

# place -> (location id, search radius, max km for appliances, radius for free items, pages multiplier)
PLACES = {
    "sindelfingen": ("l8991", "r30", 30, "r20", 1),
    "unterschleissheim": ("l5583", "r100", 65, "r50", 3),
}
APPL = "s-haushaltsgeraete/{loc}/{art}/anbieter:privat/c176{lid}{rad}+haushaltsgeraete.art_s:{art}"


def searches(place):
    lid, rad, max_km, free_rad, mult = PLACES[place]
    f = lambda art: APPL.format(loc=place, art=art, lid=lid, rad=rad)
    return [
        ("masine", f("waschmaschinen_trockner"), 2 * mult, max_km),
        ("sudovi", f("spuelmaschinen"), mult, max_km),
        ("frizider", f("kuehlschraenke_gefriergeraete"), mult, max_km),
        ("poklon", f"s-zu-verschenken/{place}/c192{lid}{free_rad}", 2 * mult, max_km),
    ]

SKIP = re.compile(r"\bsuche\b|reparatur ?service|ersatzteil|\bmotor\b|schublade|t(ü|ue)rdichtung|waschmittel|"
                  r"unterschrank|zwischenbau|sockel|anleitung|vermiet", re.I)
FREE_OK = re.compile(r"waschmaschine|trockner|sp(ü|ue)lmaschine|geschirrsp|k(ü|ue)hlschrank|gefrier|herd|backofen|"
                     r"miele|bosch|siemens|aeg|werkzeug|hilti|makita|festool|stihl|k(ä|ae)rcher|fahrrad|e-bike|"
                     r"rasenm|massiv|eiche|hasena|moll|h(ü|ue)lsta|usm|vitra|thermomix|kaffeevollautomat|jura|"
                     r"weber|grill|kamin|laufband|crosstrainer|anh(ä|ae)nger", re.I)


def minutes_old(t, now):
    m = re.match(r"Heute, (\d\d):(\d\d)", t or "")
    if not m:
        return None
    return (now.hour * 60 + now.minute) - (int(m.group(1)) * 60 + int(m.group(2)))


def main(out, window, place="sindelfingen"):
    now = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Berlin"))
    hits = []
    for kind, path, pages, max_km in searches(place):
        for a in ka.search(path, pages=pages, max_km=max_km):
            age = minutes_old(a["time"], now)
            text = a["title"] + " " + a["desc"]
            if age is None or not -5 <= age <= window or SKIP.search(a["title"]):
                continue
            if kind == "poklon" and not FREE_OK.search(text):
                continue
            if kind != "poklon" and a["price"] and a["price"] > 400:
                continue
            a["kind"], a["minutes_old"] = kind, age
            hits.append(ka.detail(a))
    with open(out, "w") as f:
        json.dump({"at": now.isoformat(timespec="minutes"), "window": window, "place": place, "hits": hits}, f, ensure_ascii=False, indent=1)
    print(len(hits), "new ads in the last", window, "minutes")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 75, sys.argv[3] if len(sys.argv) > 3 else "sindelfingen")
