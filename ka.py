"""Kleinanzeigen helper: fetch search result pages and ad detail pages, parse them into dicts."""
import html
import json
import re
import subprocess
import time

BASE = "https://www.kleinanzeigen.de"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")
DATE = r"(?:Heute|Gestern), \d\d:\d\d|\d\d\.\d\d\.\d{4}"


def fetch(url):
    r = subprocess.run(["curl", "-sS", "-L", "-m", "40", "--compressed", "-A", UA,
                        "-H", "Accept-Language: de-DE,de;q=0.9", url], capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def text(s):
    s = re.sub(r"<(script|style).*?</\1>", " ", s, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def parse_list(h):
    out = []
    for m in re.finditer(r'<article[^>]*data-adid="(\d+)"[^>]*data-href="([^"]+)"(.*?)</article>', h, re.S):
        adid, href, body = m.groups()
        title = desc = ""
        ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', body, re.S)
        if ld:
            try:
                j = json.loads(ld.group(1))
                title, desc = j.get("title", ""), j.get("description", "")
            except ValueError:
                pass
        rest = text(body)
        pm = re.search(r"(\d{1,3}(?:\.\d{3})+|\d+)\s*€(\s*VB)?", rest)
        tm = re.search(DATE, rest)
        loc = (re.search(r"(\d{5}) ([^\d(]+?)\s*\(\s*(?:ca\.\s*)?(\d+)\s*km\s*\)", rest)
               or re.search(r"(\d{5}) ([^\d(]+?)\s*()(?=" + DATE + "|$)", rest))
        out.append({
            "id": adid, "url": BASE + href, "title": title, "desc": desc,
            "price": int(pm.group(1).replace(".", "")) if pm else None,
            "vb": bool(pm and pm.group(2)) or (pm is None and " VB" in rest),
            "free": "Zu verschenken" in rest,
            "time": tm.group(0) if tm else None,
            "plz": loc.group(1) if loc else None,
            "ort": loc.group(2).strip()[:40] if loc else None,
            "km": int(loc.group(3)) if loc and loc.group(3) else None,
        })
    return out


def search(path, pages=1, delay=1.2, max_km=None):
    """path like 's-sindelfingen/anbieter:privat/hilti/k0l8991r30'; 'seite:N' is inserted before the last segment."""
    seen = {}
    parts = path.split("/")
    # the page segment goes before the keyword segment when the last segment is a keyword search (k0...)
    at = len(parts) - 2 if parts[-1].startswith("k0") else len(parts) - 1
    for p in range(1, pages + 1):
        url = BASE + "/" + "/".join(parts[:at] + (["seite:%d" % p] if p > 1 else []) + parts[at:])
        ads = parse_list(fetch(url))
        new = [a for a in ads if a["id"] not in seen and (max_km is None or a["km"] is None or a["km"] <= max_km)]
        for a in new:
            seen[a["id"]] = a
        time.sleep(delay)
        if not new:
            break
    return list(seen.values())


def detail(ad, delay=1.0):
    """Adds full description and seller info to an ad dict (in place)."""
    h = fetch(ad["url"])
    m = re.search(r'id="viewad-description-text"[^>]*>(.*?)</p>', h, re.S)
    ad["full"] = text(m.group(1)) if m else None
    t = text(h)
    ad["seller_type"] = ("gewerblich" if "Gewerblicher Nutzer" in t else
                         "privat" if "Privater Nutzer" in t else None)
    m = re.search(r"Aktiv seit (\d\d\.\d\d\.\d{4})", t)
    ad["seller_since"] = m.group(1) if m else None
    m = re.search(r"(\d+) Anzeigen? online", t)
    ad["seller_ads"] = int(m.group(1)) if m else None
    time.sleep(delay)
    return ad


def recent(ad, days=("Heute", "Gestern")):
    return bool(ad["time"]) and ad["time"].startswith(tuple(days))


DEFEKT = re.compile(r"defekt|bastler|kaputt|ersatzteil|funktioniert nicht|reparatur", re.I)


def resale(query, pages=2, min_price=40):
    """Median asking price nationwide for a model/keyword query (all sellers, working items only)."""
    kw = re.sub(r"[^a-z0-9äöüß]+", "-", query.lower()).strip("-")
    ads = search(f"s-preis:{min_price}:/{kw}/k0", pages=pages)
    words = [w for w in kw.split("-") if len(w) > 2]
    p = sorted(a["price"] for a in ads if a["price"] and not DEFEKT.search(a["title"] + a["desc"])
               and all(w in (a["title"] + " " + a["desc"]).lower().replace("-", "").replace(" ", "") or w in (a["title"] + " " + a["desc"]).lower() for w in words[-1:]))
    if not p:
        return None
    return {"n": len(p), "low": p[len(p) // 4], "median": p[len(p) // 2], "high": p[(3 * len(p)) // 4]}
