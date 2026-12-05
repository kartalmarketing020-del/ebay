"""Morning scan around Sindelfingen. Usage: python3 morning.py OUTDIR
Writes OUTDIR/free.json, defekt.json, deals.json (raw candidates for manual review)."""
import json
import statistics
import sys

import ka

LOC = "sindelfingen"
LID = "l8991"
KEYWORDS = ["hilti", "festool", "makita", "milwaukee", "dewalt", "bosch-professional", "stihl",
            "husqvarna", "kaercher", "thermomix", "miele", "e-bike", "weber-grill",
            "kuehlschrank", "spuelmaschine", "waschmaschine", "trockner", "kaffeevollautomat"]


def save(out, name, rows):
    with open(f"{out}/{name}.json", "w") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print(name, len(rows))


def main(out):
    free = [a for a in ka.search(f"s-zu-verschenken/{LOC}/c192{LID}r20", pages=15, max_km=20) if ka.recent(a)]
    save(out, "free", free)

    defekt = [a for a in ka.search(f"s-haushaltsgeraete/{LOC}/anbieter:privat/sortierung:neueste/defekt/k0c176{LID}r30", pages=4, max_km=30)]
    defekt = [a for a in defekt if ka.recent(a)][:80]
    for a in defekt:
        ka.detail(a)
    save(out, "defekt", defekt)

    deals = []
    for kw in KEYWORDS:
        ads = ka.search(f"s-{LOC}/anbieter:privat/sortierung:neueste/preis:30:/{kw}/k0{LID}r30", pages=3, max_km=30)
        prices = [a["price"] for a in ads if a["price"]]
        if len(prices) < 8:
            continue
        med = statistics.median(prices)
        for a in ads:
            if ka.recent(a) and a["price"] and a["price"] <= 0.6 * med:
                a["kw"], a["median"] = kw, med
                deals.append(a)
    save(out, "deals", deals)


if __name__ == "__main__":
    main(sys.argv[1])
