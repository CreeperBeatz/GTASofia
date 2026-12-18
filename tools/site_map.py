"""Map pictures and the search index of the website from city/regions: site/city/map.json, map.webp (overview), map/rI_J.webp, search.json.
  site_map.py [map] [search]      nice -n 10; about 8 processes"""
import json, os, sys, re, math, collections, gzip
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None; C, O = "/srv/krasno/city", "/srv/krasno/site/city"; PX, SS = 640, 3                      # 2000 m = 640 px, drawn 3 times larger
IX = json.load(open(C + "/index.json"))["regions"]; J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
def put(p, b): open(p + ".new", "wb").write(b); os.replace(p + ".new", p)
BG, GREEN, WOOD, WATER, BLD, PAVE = "#262b2f", "#2f3d33", "#2b3b30", "#2d4a5e", "#7d858b", "#30363a"
ROAD = [(re.compile("motorway|trunk"), "#9aa0a3", 14), (re.compile("primary"), "#8d9497", 12), (re.compile("secondary"), "#7b8387", 10), (re.compile("tertiary"), "#6a7276", 8), (re.compile("residential|unclassified|living|service|pedestrian"), "#4d555a", 5)]
def area_color(k):
    if re.search("water|riverbank|basin|reservoir", k): return WATER, 3
    if re.search("wood|forest|scrub", k): return WOOD, 1
    if re.search("park$|grass|garden|meadow|pitch|golf|recreation|cemetery|heath|village_green|orchard|playground|stadium", k): return GREEN, 1
    if re.search("parking|square|pedestrian|aerodrome|apron|runway", k): return PAVE, 2
def draw(r):
    b = IX[r]["bounds"]; d = f"{C}/regions/{r}/"; s = PX * SS / 2000; P = lambda ring: [((q[0] - b[0]) * s, (b[3] - q[1]) * s) for q in ring]; im = Image.new("RGB", (PX * SS, PX * SS), BG); g = ImageDraw.Draw(im); L = lambda f: json.load(open(d + f, encoding="utf-8"))
    A = [(area_color(a["kind"]), a) for a in L("areas.json")]
    for (c, _), a in sorted(((c, a) for c, a in A if c and len(a["ring"]) > 2), key=lambda q: (q[0][1], -q[1]["area"])): g.polygon(P(a["ring"]), fill=c)
    for w in L("lines.json"):
        if w["kind"].startswith("waterway") and (w.get("tags") or {}).get("tunnel") != "yes": g.line(P(w["pts"]), fill=WATER, width=int(3 * SS), joint="curve")
    R = []
    for q in L("roads.json"):
        if q.get("tunnel"): continue
        if q["kind"].startswith("rail") and "subway" not in q["kind"]: R.append((-1, q, "#5b5560", 4)); continue
        for i, (m, c, w) in enumerate(ROAD):
            if m.search(q["kind"]): R.append((len(ROAD) - i, q, c, max(w, q.get("width") or 0))); break
    for _, q, c, w in sorted(R, key=lambda q: q[0]):
        p = P(q["pts"]); wd = max(2, int(w * s)); g.line(p, fill=c, width=wd, joint="curve"); e = wd / 2 - .5
        if wd > 5: [g.ellipse((x - e, y - e, x + e, y + e), fill=c) for x, y in (p[0], p[-1])]
    for q in L("buildings.json"):
        g.polygon(P(q["ring"]), fill=BLD)
        for h in q.get("holes") or []: g.polygon(P(h), fill=BG)
    im = im.resize((PX, PX), Image.LANCZOS); im.save(f"{O}/map/{r}.webp.new", "WEBP", quality=72, method=4); os.replace(f"{O}/map/{r}.webp.new", f"{O}/map/{r}.webp"); return r, im.resize((160, 160), Image.LANCZOS)
def maps():
    os.makedirs(O + "/map", exist_ok=True); B = [v["bounds"] for v in IX.values()]; x0, y0, x1, y1 = min(b[0] for b in B), min(b[1] for b in B), max(b[2] for b in B), max(b[3] for b in B); k = 160 / 2000; big = Image.new("RGB", (int((x1 - x0) * k), int((y1 - y0) * k)), "#191d21")
    with ProcessPoolExecutor(8) as ex:
        for r, t in ex.map(draw, IX): b = IX[r]["bounds"]; big.paste(t, (int((b[0] - x0) * k), int((y1 - b[3]) * k)))
    big.save(O + "/map.webp.new", "WEBP", quality=74, method=6); os.replace(O + "/map.webp.new", O + "/map.webp"); meta(); print("maps", len(IX), big.size, os.path.getsize(O + "/map.webp"), sum(os.path.getsize(f"{O}/map/{f}") for f in os.listdir(O + "/map")))
KIND = re.compile("amenity=(university|college|school|kindergarten|hospital|theatre|cinema|library|townhall|courthouse|embassy|place_of_worship|marketplace|bus_station|arts_centre|clinic)|tourism=(museum|hotel|attraction|gallery)|leisure=(stadium|park|sports_centre|garden)|railway=station|station=subway|aeroway=terminal|shop=(mall|supermarket)|historic")
def one(r):
    d = f"{C}/regions/{r}/"; own = set(json.load(open(d + "cells.json"))); L = lambda f: json.load(open(d + f, encoding="utf-8")); S, A, P = {}, {}, {}
    for q in L("roads.json"):
        n = (q.get("tags") or {}).get("name")
        if not n or q["cell"] not in own: continue
        l = sum(math.dist(a[:2], b[:2]) for a, b in zip(q["pts"], q["pts"][1:])); S.setdefault(n, []).append((l, *q["pts"][len(q["pts"]) // 2][:2]))
    for b in L("buildings.json"):
        if b["cell"] not in own: continue
        x, y = b["centre"]
        if b.get("addr"): A.setdefault(b["addr"], (round(x), round(y)))
        if b.get("name"): P.setdefault((b["name"], b.get("addr") or ""), (round(x), round(y), b["area"]))
    for a in L("areas.json"):
        n = (a.get("tags") or {}).get("name") or a.get("name")
        if n and a["cell"] in own: c = [sum(q[i] for q in a["ring"]) / len(a["ring"]) for i in (0, 1)]; P.setdefault((n, ""), (round(c[0]), round(c[1]), a["area"]))
    for k, v in L("points.json").items():
        if k in ("tree", "light_pole"): continue
        for q in v:
            t = q.get("tags") or {}
            if t.get("name") and q.get("cell") in own and (k in ("subway_entrance", "station", "monument", "memorial", "artwork", "attraction", "museum", "theatre", "fountain") or KIND.search(" ".join(f"{a}={b}" for a, b in t.items()))): P.setdefault((t["name"], ""), (round(q["x"]), round(q["y"]), 0))
    return S, A, P
def search():
    S, A, P = collections.defaultdict(list), {}, {}
    with ProcessPoolExecutor(8) as ex:
        for s, a, p in ex.map(one, IX): [S[k].extend(v) for k, v in s.items()]; [A.setdefault(k, v) for k, v in a.items()]; [P.setdefault(k, v) for k, v in p.items()]
    Q = {}
    for a in json.load(open(C + "/areas.json", encoding="utf-8")):
        q = a.get("quarter") or a.get("name_bg"); b = a["bounds"]
        if q and a.get("buildings", 0) > 5: Q.setdefault(q, []).append(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, a["buildings"]))
    quarters = [[q, *(round(sum(v[i] * v[2] for v in l) / sum(v[2] for v in l)) for i in (0, 1))] for q, l in sorted(Q.items())]; streets = []
    for n, l in sorted(S.items()):                                                   # same name in different villages: one entry per cluster of 3 km
        G = []
        for e in sorted(l, reverse=True):
            g = next((g for g in G if math.dist(g[0][1:], e[1:]) < 3000), None); g.append(e) if g else G.append([e])
        for g in G[:3]: streets.append([n, round(g[0][1]), round(g[0][2])])
    by = collections.defaultdict(list)
    for a, (x, y) in A.items(): m = re.match(r"(.*?)\s+((?:бл\.\s*)?\d+\S*(?:\s*[А-Яа-я])?)$", a); by[m[1] if m else a].append([m[2] if m else "", x, y])
    places = [[n, v[0], v[1], *([s] if s else [])] for (n, s), v in sorted(P.items(), key=lambda q: -q[1][2])]
    put(O + "/search.json", J(dict(quarters=quarters, streets=streets, places=places, addresses=by)).encode()); z = gzip.compress(open(O + "/search.json", "rb").read(), 9); put(O + "/search.json.gz", z); print("search: quarters", len(quarters), "streets", len(streets), "places", len(places), "addresses", len(A), "MB", os.path.getsize(O + "/search.json") / 1e6, len(z) / 1e6)
def meta():
    B = [v["bounds"] for v in IX.values()]; put(O + "/map.json", J(dict(bounds=[min(b[0] for b in B), min(b[1] for b in B), max(b[2] for b in B), max(b[3] for b in B)], overview="map.webp", dir="map", regions=list(IX), partial={r: v["cells"] for r, v in IX.items() if len(v["cells"]) < 100})).encode())
if __name__ == "__main__": a = sys.argv[1:] or ["map", "search"]; "map" in a and maps(); "meta" in a and meta(); "search" in a and search()
