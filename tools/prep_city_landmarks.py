"""The ~250 most important buildings of Sofia and free reference photos for them.
  prep_city_landmarks.py pick     city/landmarks.json from OSM tags (wikidata, heritage, use, size) + Wikidata (fame = number of Wikipedia languages)
  prep_city_landmarks.py must     adds famous buildings that OSM does not name (table MUST)
  prep_city_landmarks.py photos   2-5 pictures per landmark from Wikimedia Commons -> city/photos/ + index.json (polite: one request at a time)
  prep_city_landmarks.py weed FILE...   takes pictures out that show no building (interiors, objects, people)
  prep_city_landmarks.py attach   writes the pictures into photos.json of the region that owns the building (run after every prep_city.py build); buildings.json is not touched"""
import sys, os, json, math, re, time, html, collections, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from prep_city import CITY, SP, WK, SAMPLE, fwd, load, dumpj, latin, reg, log, STRtree, Point, Polygon, GX0, GY0, R
import numpy as np, shapely
UA = {"User-Agent": "city-model-research/1.0"}; PH = CITY + "/photos"
def api(host, **k):
    for t in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(f"https://{host}/w/api.php?" + urllib.parse.urlencode(dict(k, format="json", formatversion=2, maxlag=5)), headers=UA), timeout=60))
        except Exception as e: err = e; time.sleep(5 * (t + 1))
    log("api failed", repr(err)[:100]); api.failed = True; return {}
def owned():
    B = []
    from ks.data import _load
    for r in json.load(open(CITY + "/index.json"))["regions"]: d = f"{CITY}/regions/{r}/"; own = set(_load("cells.json", d)); B += [b for b in _load("buildings.json", d) if b["cell"] in own]
    return B
KIND = dict(cathedral=9, mosque=8, synagogue=9, church=4, monastery=5, chapel=1, temple=5, stadium=8, train_station=8, university=5, museum=7, theatre=7, government=6, hospital=2.5, hotel=3, mall=5, public=2, civic=2.5, sports_hall=4, sports_centre=3, palace=8, castle=6, tower=4, college=2.5, school=1, retail=.6, commercial=.8, office=1, transportation=3, grandstand=3, library=5)
def step_pick():
    B = owned(); G = [Polygon(b["ring"], b["holes"]) for b in B]; T = STRtree(G); log("buildings", len(B)); W = {}
    p = SP + "/wikidata.json"; Q = json.load(open(p)) if os.path.exists(p) else []; at = collections.defaultdict(set)
    for q in Q:
        i = q["i"]["value"].rsplit("/", 1)[1]; m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", q["c"]["value"])
        if not m: continue
        w = W.setdefault(i, dict(sl=int(q["sl"]["value"]), img=None, cat=None)); w["img"] = w["img"] or urllib.parse.unquote(q.get("img", {}).get("value", "").rsplit("/", 1)[-1]) or None; w["cat"] = w["cat"] or q.get("cat", {}).get("value"); x, y = fwd(float(m[1]), float(m[2])); w["xy"] = (x, y)
        for k in T.query(Point(x, y), predicate="intersects"): at[k].add(i)
    from prep_city import Osm; O0 = Osm(); extra = {t["wikidata"] for S in (O0.ways, O0.rels) for _, t in S.values() if t.get("leisure") == "stadium" and t.get("wikidata")}; ids = sorted(extra | {b["tags"]["wikidata"].split(";")[0] for b in B if b["tags"].get("wikidata")} | {i for v in at.values() for i in v}); log("wikidata items on buildings", len(ids))
    for k in range(0, len(ids), 50):
        for i, e in api("www.wikidata.org", action="wbgetentities", ids="|".join(ids[k:k + 50]), props="labels|sitelinks|claims|descriptions", languages="bg|en").get("entities", {}).items():
            c = e.get("claims", {}); v = lambda p: next((s["mainsnak"]["datavalue"]["value"] for s in c.get(p, []) if "datavalue" in s["mainsnak"]), None); w = W.setdefault(i, {}); w.update(sl=len([s for s in e.get("sitelinks", {}) if s.endswith("wiki") and s != "commonswiki"]), img=v("P18") or w.get("img"), cat=v("P373") or w.get("cat"), bg=e.get("labels", {}).get("bg", {}).get("value"), en=e.get("labels", {}).get("en", {}).get("value"), desc=e.get("descriptions", {}).get("en", {}).get("value"), types=[s["mainsnak"]["datavalue"]["value"]["id"] for s in c.get("P31", []) if "datavalue" in s["mainsnak"]], org=bool(c.get("P452") or c.get("P1454") or c.get("P569")))
        time.sleep(.3)
    out = []; tok = lambda *x: {w[:6] for w in re.findall(r"\w{4,}", " ".join(latin(v or "") for v in x).lower())} - {"sofia", "sofiya", "bulgar", "balgar", "embass", "posols", "hotel", "church", "museum", "muzey", "nation", "natsio", "universit"[:6]}
    from prep_city import Osm, polys; O = O0; SI = []                  # stadiums and campuses: their name belongs to the buildings inside
    for kk, i, t in [("w", i, t) for i, (_, t) in O.ways.items()] + [("r", i, t) for i, (_, t) in O.rels.items()]:
        if t.get("name") and (t.get("leisure") == "stadium" or t.get("amenity") in ("university", "hospital", "college") and not t.get("building") or t.get("tourism") == "zoo"): SI += [(g, t) for g in polys(O.geom(kk, i))]
    ST_ = STRtree([q[0] for q in SI]); BAD = re.compile(r"^\W*(\d+[-\s]?\w*\s+(блок|корпус)|(сграда|корпус|блок|сектор|вход|нова сграда|поликлиника|първи|втори|трети|аудитор|стол)\b|ректорат$)", re.I); dropped = []
    big_in = collections.defaultdict(lambda: (0, None))
    for k, b in enumerate(B):
        for j in ST_.query(Point(b["centre"]), predicate="intersects"):
            if SI[j][1].get("leisure") == "stadium" and b["area"] > big_in[j][0] and b["area"] > 900: big_in[j] = (b["area"], k)
    stad = {k: j for j, (_, k) in big_in.items()}
    for k, b in enumerate(B):
        t, n = b["tags"], b["name"] or ""; w0 = (t.get("wikidata") or "").split(";")[0]; cand = [w0] if w0 else [i for i in at.get(k, ()) if W[i].get("img") and not W[i].get("org") and (tok(n, t.get("name:en")) & tok(W[i].get("bg"), W[i].get("en")) or not n and KIND.get(b["kind"], 0) >= 4)]; inside = [SI[j][1] for j in ST_.query(Point(b["centre"]), predicate="intersects")]
        if k in stad: q0 = SI[stad[k]][1]; n = b["name"] = q0["name"] + (f" ({n})" if n else ""); w0 = w0 or q0.get("wikidata", ""); cand = [w0] if w0 else cand; b["kind"] = "stadium"; t = dict(t, **{"name:en": q0.get("name:en")})
        elif n and BAD.match(n) and inside: n = f"{inside[0]['name']}: {n}"
        w = max(cand, key=lambda i: W.get(i, {}).get("sl", 0), default=None); q = W.get(w, {}) if w else {}
        s = KIND.get(b["kind"], 0); am = t.get("amenity"); s = max(s, dict(place_of_worship=4, theatre=7, university=4, townhall=5, cinema=3, courthouse=6, library=4, arts_centre=3, embassy=1.5, hospital=2, concert_hall=6).get(am, 0), dict(museum=7, gallery=4, hotel=2.5).get(t.get("tourism"), 0), 3 if t.get("shop") == "mall" else 0, 6 if t.get("leisure") == "stadium" else 3 if t.get("leisure") in ("sports_centre", "sports_hall", "ice_rink") else 0)
        nl = n.lower(); s = max(s, *(v for a, v in (("театър", 6), ("музей", 6), ("министерство", 5), ("стадион", 6), ("университет", 4), ("катедрал", 6), ("гара", 3.5), ("мол ", 4), ("хотел", 2), ("баня", 5), ("дворец", 5), ("арена", 5), ("библиотека", 4), ("посолство", 1.5), ("кула", 2), ("партийния", 5), ("опера", 6), ("народно събрание", 9), ("президент", 6)) if a in nl), 0)
        hist = (2.5 if t.get("heritage") else 0) + (1.5 if t.get("historic") else 0); vol = b["area"] * b["height"]; big = math.log10(max(1, vol / 8000)) * 1.8 if vol > 8000 else 0
        if not (n or w or hist): s += 0 if b["height"] > 60 else -5
        f = (3 + 2.2 * math.log2(1 + q.get("sl", 0)) if w0 else 2.0 * math.log2(1 + q.get("sl", 0)) if w else 0) + (1.5 if q.get("img") else 0); sc = s + hist + big + f + (1 if n else 0) + (2.5 if b["height"] > 55 else 0)
        if b["area"] < 25 or b["kind"] in ("garage", "garages", "roof", "shed") and not w0: continue
        sc -= 3.5 if BAD.match(b["name"] or "") else 0
        if sc > 4: out.append(dict(id=b["id"], name=n or q.get("bg") or q.get("en") or b["addr"] or b["id"], name_lat=t.get("name:en") or q.get("en") or latin(n or q.get("bg") or b["addr"] or b["id"]), area=f"a{int((b['centre'][0] - GX0) // 1000)}_{int((b['centre'][1] - GY0) // 1000)}", cell=b["cell"], region=reg(b["cell"]), centre=b["centre"], kind=b["kind"], size_m2=b["area"], levels=b["levels"], height=b["height"], year=b["year_est"], wikidata=w, fame=q.get("sl", 0), about=q.get("desc"), commons=q.get("cat"), image=q.get("img"), score=R(sc, 1)))
    ALIAS = {"w1575151092": ("Централна гара София", "Sofia Central Station"), "r3442483": ("Партиен дом (Ларго), Народно събрание", "Largo: former Party House, National Assembly")}
    for l in out:
        if l["id"] in ALIAS: l["name"], l["name_lat"] = ALIAS[l["id"]]
    out.sort(key=lambda l: -l["score"]); seen, L = collections.Counter(), []
    for l in out:                                                        # one entry per place: the biggest building of a university, hospital, school ...
        key = l["wikidata"] or l["name"]; near = [m for m in L if (m["wikidata"] or m["name"]) == key or m["name"] == l["name"]]
        if near and any(math.dist(m["centre"], l["centre"]) < 700 for m in near):
            m = near[0]
            if l["size_m2"] * l["levels"] > 1.6 * m["size_m2"] * m["levels"] and l["score"] > m["score"] - 4: L[L.index(m)] = dict(l, score=m["score"], also=m.get("also", []) + [m["id"]])
            else: m.setdefault("also", []).append(l["id"])
            continue
        L.append(l)
        if len(L) >= int(os.environ.get("N", 260)): break
    old = {l["id"]: l.get("photos") for l in json.load(open(CITY + "/landmarks.json", encoding="utf-8"))} if os.path.exists(CITY + "/landmarks.json") else {}
    for l in L: l["photos"] = old.get(l["id"]) or []
    dumpj(CITY + "/landmarks.json", L); log("landmarks", len(L), "with wikidata", sum(bool(l["wikidata"]) for l in L)); [print(l["score"], l["id"], l["name"][:45], "|", (l["name_lat"] or "")[:40], l["area"], l["kind"], l["levels"], "fl", l["fame"]) for l in L]
def info(titles):
    P = []
    for k in range(0, len(titles), 25):
        j = api("commons.wikimedia.org", action="query", titles="|".join(titles[k:k + 25]), prop="imageinfo|coordinates|revisions", iiprop="url|size|mime|extmetadata", iiurlwidth=1280, rvprop="content", rvslots="main", colimit="max"); P += [p for p in j.get("query", {}).get("pages", []) if p.get("imageinfo")]; time.sleep(.5)
    return P
HD = {"N": 0, "NE": 45, "E": 90, "SE": 135, "S": 180, "SW": 225, "W": 270, "NW": 315, "NNE": 22.5, "ENE": 67.5, "ESE": 112.5, "SSE": 157.5, "SSW": 202.5, "WSW": 247.5, "WNW": 292.5, "NNW": 337.5}
def step_photos():
    L = json.load(open(CITY + "/landmarks.json", encoding="utf-8")); os.makedirs(PH, exist_ok=True); ix = json.load(open(PH + "/index.json", encoding="utf-8")) if os.path.exists(PH + "/index.json") else []; have = {p["building"] for p in ix}; import pyproj
    inv = pyproj.Transformer.from_crs("+proj=tmerc +lat_0=42.6775 +lon_0=23.2885 +k=1 +ellps=WGS84 +units=m", 4326, always_xy=True).transform; txt = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()[:120]
    p = PH + "/rejected.json"; RJ = {(q["building"], q["title"]) for q in (json.load(open(p, encoding="utf-8")) if os.path.exists(p) else [])}
    for l in L:
        if l["id"] in have or l.get("tried"): continue
        api.failed = False
        c, T = l["centre"], []; first = "File:" + l["image"] if l.get("image") else None; nm = set(re.findall(r"\w{5,}", ((l["name_lat"] or "") + " " + l["name"]).lower())) - {"sofia", "софия", "hotel", "хотел", "church", "храм", "църква", "university", "университет", "national", "saint", "building", "сграда"}
        if l.get("commons"): T += [m["title"] for m in api("commons.wikimedia.org", action="query", list="categorymembers", cmtitle="Category:" + l["commons"], cmtype="file", cmlimit=60).get("query", {}).get("categorymembers", [])]; time.sleep(.4)
        ncat = len(T); lo, la = inv(*c); rad = int(min(160, 40 + math.sqrt(l["size_m2"]))); T += [m["title"] for m in api("commons.wikimedia.org", action="query", list="geosearch", gscoord=f"{la:.6f}|{lo:.6f}", gsradius=rad, gsnamespace=6, gslimit=40).get("query", {}).get("geosearch", [])] if ncat < 25 or not l["fame"] else []; time.sleep(.4); cat = set(T[:ncat]); T = list(dict.fromkeys(([first] if first else []) + T)); T = [t for t in T if t.lower().endswith((".jpg", ".jpeg", ".png")) and (l["id"], t[5:]) not in RJ][:60]; C = []
        for p in info(T):
            i = p["imageinfo"][0]; m = i.get("extmetadata", {}); li = m.get("LicenseShortName", {}).get("value", ""); t = p["title"]; low = t.lower() + " " + txt(m.get("ImageDescription", {}).get("value")).lower()
            if not re.match(r"(CC0|CC BY|CC-BY|Public domain|PD)", li, re.I) or "NC" in li or "ND" in li or i["width"] < 800: continue
            if any(w in low for w in ("interior", "inside", "plaque", "icon ", "fresco", "coat of arms", "logo", "map", "plan of", "portrait", "detail", "интериор", "вътре", "паметна плоча", "икона", "стенопис", "mural", "grave", "concert", "wedding", "conference", "bust", "tram ", "bus ", "painting")) and t != first: continue
            hit = sum(w in low for w in nm); ok = t == first or t in cat or hit
            if not ok: continue
            co = (p.get("coordinates") or [{}])[0]; wt = ((p.get("revisions") or [{}])[0].get("slots", {}).get("main", {}).get("content") or ""); h = re.search(r"heading[:=]\s*([\d.]+|[NSEW]{1,3})\b", wt); hd = None if not h else HD.get(h[1]) if h[1] in HD else float(h[1]) if re.fullmatch(r"\d+(\.\d+)?", h[1]) else None
            y = re.search(r"(19|20)\d\d", m.get("DateTimeOriginal", {}).get("value", "")); y = int(y[0]) if y else 0; a = i["width"] / i["height"]
            C.append(((8 if t == first else 0) + (3 if t in cat else 0) + 2 * min(hit, 2) + min(i["width"], 4000) / 2000 + (1.5 if y >= 2012 else 0) - (4 if y and y < 1975 else 0) + (1 if co.get("lat") else 0) + (1 if .6 < a < 1.9 else -1), t, i, m, li, co, hd, y))
        C.sort(key=lambda c: -c[0]); n = 0; used = []
        for s, t, i, m, li, co, hd, y in C:
            if n >= 5: break
            b = re.sub(r"[\d()_ .-]+", "", t.lower())
            if used.count(b) >= 3: continue
            try: d = urllib.request.urlopen(urllib.request.Request(i.get("thumburl") or i["url"], headers=UA), timeout=60).read()
            except Exception as e: log(t, repr(e)[:60]); time.sleep(3); continue
            n += 1; used.append(b); f = f"{l['id']}_{n}.jpg"
            from PIL import Image; import io
            im = Image.open(io.BytesIO(d)).convert("RGB"); im.thumbnail((1280, 1280)); im.save(f"{PH}/{f}", quality=88); ix.append(dict(file=f, building=l["id"], landmark=l["name"], title=t[5:], author=txt(m.get("Artist", {}).get("value")) or "unknown", licence=li, licence_url=m.get("LicenseUrl", {}).get("value"), page=i["descriptionurl"], lat=co.get("lat"), lon=co.get("lon"), heading=hd, year=y or None, size=list(im.size))); time.sleep(.35)
        l["tried"] = True; l["photos"] = [f"photos/landmarks/{p['file']}" for p in ix if p["building"] == l["id"]]; dumpj(PH + "/index.json", ix); L2 = json.load(open(CITY + "/landmarks.json", encoding="utf-8"))
        for q in L2:
            if q["id"] == l["id"]: q.update(photos=l["photos"], tried=not api.failed or bool(l["photos"]))
        dumpj(CITY + "/landmarks.json", L2); log(l["name"][:40], len(T), "candidates", len(C), "usable", n, "saved")
# famous buildings that have no name of their own in OSM (the name is on a point inside): added by hand, id: (name, latin name, Commons category)
MUST = {"w1575151092": ("Централна гара София", "Sofia Central Station", "Sofia Central Railway Station"), "w166212934": ("Софийска опера и балет", "Sofia Opera and Ballet", "National Opera and Ballet, Sofia"), "r5658853": ("УМБАЛСМ „Н. И. Пирогов“", "Pirogov Emergency Hospital", "Pirogov Hospital, Sofia"),
    "w171437779": ("Президентство", "Presidency of Bulgaria", "Bulgarian President's Office"), "w297451491": ("Сатиричен театър „Алеко Константинов“", "Aleko Konstantinov Satirical Theatre", None), "w166213402": ("Младежки театър „Николай Бинев“", "Nikolay Binev Youth Theatre", None), "w297990142": ("Театър „Българска армия“", "Bulgarian Army Theatre", "Bulgarian Army theatre"),
    "w451797715": ("Зала България", "Bulgaria Concert Hall", "Bulgaria hall, Sofia"), "w166214876": ("Национален музикален театър „Стефан Македонски“", "National Musical Theatre", None), "w166213691": ("Национална музикална академия", "National Academy of Music", "National Academy of Music, Sofia"), "w296765818": ("Театър „Възраждане“", "Vazrazhdane Theatre", None), "r2264042": ("Университет за национално и световно стопанство", "University of National and World Economy", None), "r2264019": ("Национална спортна академия „Васил Левски“", "National Sports Academy", None), "w134563686": ("IKEA", "IKEA Sofia", None), "w155039773": ("Antim Tower", "Antim Tower", None), "w191143864": ("BBC tower", "BBC Tower", None)}
def step_must():
    """Adds the buildings of MUST that are missing in landmarks.json; nothing else changes."""
    B = {b["id"]: b for b in owned()}; L = json.load(open(CITY + "/landmarks.json", encoding="utf-8")); have = {l["id"] for l in L} | {i for l in L for i in l.get("also", [])}; new = []
    for i, (n, e, c) in MUST.items():
        b = B.get(i)
        if not b or i in have or not n: log(i, n, "not added"); continue
        new.append(dict(id=i, name=n, name_lat=e, area=f"a{int((b['centre'][0] - GX0) // 1000)}_{int((b['centre'][1] - GY0) // 1000)}", cell=b["cell"], region=reg(b["cell"]), centre=b["centre"], kind=b["kind"], size_m2=b["area"], levels=b["levels"], height=b["height"], year=b["year_est"], wikidata=None, fame=0, about=None, commons=c, image=None, score=12, photos=[]))
    L = json.load(open(CITY + "/landmarks.json", encoding="utf-8")); dumpj(CITY + "/landmarks.json", L + new); log("added", len(new), "now", len(L) + len(new))
def step_weed():
    """FILE [FILE ...]: takes pictures out that do not show the building from outside (looked at by eye). photos/rejected.json remembers them, so they are not fetched again."""
    bad = {a if a.endswith(".jpg") else a + ".jpg" for a in sys.argv[2:]}; ix = json.load(open(PH + "/index.json", encoding="utf-8")); p = PH + "/rejected.json"; rj = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []; out = [q for q in ix if q["file"] in bad]; log("not found", sorted(bad - {q["file"] for q in out}))
    dumpj(p, rj + [dict(building=q["building"], title=q["title"]) for q in out]); ix = [q for q in ix if q["file"] not in bad]; dumpj(PH + "/index.json", ix); L = json.load(open(CITY + "/landmarks.json", encoding="utf-8")); by = collections.defaultdict(list); [by[q["building"]].append(f"photos/landmarks/{q['file']}") for q in ix]
    for l in L: l["photos"] = by.get(l["id"], [])
    dumpj(CITY + "/landmarks.json", L); [os.remove(f"{PH}/{q['file']}") for q in out if os.path.exists(f"{PH}/{q['file']}")]; log("taken out", len(out), "left", len(ix), "of", len(by), "landmarks")
def step_attach():
    """Pictures become part of D.photos, with the id of their building (px = whole picture: where exactly the building is, is not known)."""
    ix = json.load(open(PH + "/index.json", encoding="utf-8")); LM = {l["id"]: l for l in json.load(open(CITY + "/landmarks.json", encoding="utf-8"))}; P = collections.defaultdict(list)
    for p in ix:
        if p["building"] not in LM: continue
        c = LM[p["building"]]["centre"]; x, y = fwd(p["lon"], p["lat"]) if p["lat"] else c; d = math.dist((x, y), c)
        if d > 1500: x, y, d = *c, 0
        P[p["building"]].append(dict(file=f"photos/landmarks/{p['file']}", x=R(x, 1), y=R(y, 1), heading=p["heading"], title=p["title"], license=p["licence"], author=p["author"], page=p["page"], src="wikimedia", landmark=True, buildings=[dict(id=p["building"], dist=R(d, 1), px=[0, 960])]))
    from ks.data import _load; n = 0; where = collections.defaultdict(list)
    for i in P: where[LM[i]["region"]].append(i)
    for r in json.load(open(CITY + "/index.json"))["regions"]:            # buildings.json stays untouched: tiles are rebuilt when a building record changes
        d = f"{CITY}/regions/{r}/"; F0 = _load("photos.json", d); F = [p for p in F0 if not p.get("landmark")] + [p for i in where[r] for p in P[i]]
        if F != F0: dumpj(d + "photos.json", F); _load("photos.json", d); n += 1
    log("attached", sum(map(len, P.values())), "pictures of", len(P), "landmarks in", n, "regions")
if __name__ == "__main__":
    for s in ["weed"] if sys.argv[1:2] == ["weed"] else sys.argv[1:]: log("==", s); globals()["step_" + s]()
