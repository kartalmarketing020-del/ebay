"""Demand check per keyword around Sindelfingen (30 km). Usage: python3 market.py OUT.json
For each keyword: active offers, wanted ads, ads posted yesterday, and stock/inflow as rough days-to-sell."""
import json
import re
import statistics
import sys
import time

import ka

KEYWORDS = """waschmaschine trockner waschtrockner spülmaschine kühlschrank gefrierschrank herd kaffeevollautomat thermomix
e-bike fahrrad kinderfahrrad e-scooter fahrradträger dachbox winterreifen kompletträder pkw-anhänger
rasenmäher aufsitzmäher motorsäge holzspalter schneefräse hochdruckreiniger brennholz kaminofen heizlüfter
stromerzeuger kompressor schweißgerät betonmischer rüttelplatte gerüst leiter werkbank hilti festool makita
sofa boxspringbett kleiderschrank esstisch schreibtisch kinderwagen kindersitz lego
fernseher playstation-5 iphone laptop staubsauger dyson
laufband crosstrainer hantelbank tischkicker
gartenhaus gewächshaus paletten ibc-tank klimaanlage luftentfeuchter bautrockner
gastro kühltheke umzugskartons""".split()


def total(h):
    m = re.search(r"von ([\d.]+) Ergebnis", ka.text(h))
    return int(m.group(1).replace(".", "")) if m else 0


def check(kw, max_pages=12):
    base = "s-sindelfingen/anzeige:{t}/sortierung:neueste/{p}{kw}/k0l8991r30"
    h = ka.fetch(f"{ka.BASE}/" + base.format(t="angebote", p="", kw=kw))
    stock, ads = total(h), ka.parse_list(h)
    prices = [a["price"] for a in ads if a["price"] and a["price"] >= 10]
    yesterday, capped = 0, False
    for p in range(1, max_pages + 1):
        if p > 1:
            time.sleep(1.0)
            ads = ka.parse_list(ka.fetch(f"{ka.BASE}/" + base.format(t="angebote", p=f"seite:{p}/", kw=kw)))
        times = [a["time"] for a in ads if a["time"]]
        yesterday += sum(t.startswith("Gestern") for t in times)
        fresh = sum(t.startswith(("Heute", "Gestern")) for t in times)
        if not times or fresh < 0.3 * len(times):  # paid top ads carry old dates, so judge the page as a whole
            break
    else:
        capped = True
    time.sleep(1.0)
    wanted = total(ka.fetch(f"{ka.BASE}/" + base.format(t="gesuche", p="", kw=kw)))
    return {"kw": kw, "stock": stock, "wanted": wanted, "yesterday": yesterday, "capped": capped,
            "days": round(stock / yesterday, 1) if yesterday else None,
            "median_price": statistics.median(prices) if prices else None}


if __name__ == "__main__":
    rows = []
    for kw in KEYWORDS:
        rows.append(check(kw))
        print(rows[-1], flush=True)
        time.sleep(1.0)
    json.dump(rows, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
