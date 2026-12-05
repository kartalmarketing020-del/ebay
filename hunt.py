"""Hourly hunt around Sindelfingen: only ads posted in the last N minutes.
Usage: python3 hunt.py OUT.json [MINUTES=75]
Writes ads that pass a coarse filter, with full text and seller info, for manual review."""
import datetime
import json
import re
import sys
import zoneinfo

import ka

L = "sindelfingen"
APPL = "s-haushaltsgeraete/{loc}/{art}/anbieter:privat/c176l8991r30+haushaltsgeraete.art_s:{art}"
SEARCHES = [
    ("masine", APPL.format(loc=L, art="waschmaschinen_trockner"), 2),
    ("sudovi", APPL.format(loc=L, art="spuelmaschinen"), 1),
    ("frizider", APPL.format(loc=L, art="kuehlschraenke_gefriergeraete"), 1),
    ("poklon", f"s-zu-verschenken/{L}/c192l8991r20", 2),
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


def main(out, window):
    now = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Berlin"))
    hits = []
    for kind, path, pages in SEARCHES:
        for a in ka.search(path, pages=pages, max_km=30):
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
        json.dump({"at": now.isoformat(timespec="minutes"), "window": window, "hits": hits}, f, ensure_ascii=False, indent=1)
    print(len(hits), "new ads in the last", window, "minutes")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 75)
