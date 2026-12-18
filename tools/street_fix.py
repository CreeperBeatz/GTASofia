"""Frees streets of buildings that no longer exist, and widens streets where a house leaves less than one lane. Works on the finished region folders, touches no heights and no road data.
  street_fix.py plan  OUT.json            which buildings go, which stay and why (reads work/roads3/cand.json = candidates)
  street_fix.py stage OUT.json DIR        new files for every region that changes, into DIR/<region>/, with cellver.json (only the listed cells are rebuilt)
  street_fix.py publish DIR BACKUP [rI_J ...]   moves them into city/ (the old files are kept in BACKUP first)
OUT.json: go = buildings to remove; back = buildings to put back [{id, region, record}]; recut = footprints that change [{id, region, old, record}]; shift = [{wkt}] ground that becomes carriageway;
pave = [{wkt}] carriageway that becomes pavement; set = {way id: {field: value}} for roads whose looks do not change; ways = {way id: [pieces]}, nodes = [[x, y, new x, new y]] (tools/street_width.py). Every key may be missing.
Undo: city/removed_buildings.json holds the full records with the reason (tools/buildings_restore.py), city/cut_buildings.json the old footprints."""
import sys, os, json, math, glob, re, pickle, hashlib, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
CITY = "/srv/krasno/city"; ROOT = "/srv/krasno/project"; BIG = ("motorway", "trunk", "primary", "secondary", "tertiary"); NEAR = 40; GAP, LANE = .3, 3.0
KEYF = ("roads.json", "areas.json", "lines.json", "points.json", "tram.json", "surfaces.pkl", "terrain.npy", "roadnet.pkl")
cellof = lambda x, y: f"c{math.floor((x + 1800) / 200):02d}_{math.floor((y + 1600) / 200):02d}"
def regs(): return sorted(os.listdir(CITY + "/regions"))
def folder(r): return f"{CITY}/regions/{r}/"
def J(f): return json.load(open(f, encoding="utf-8"))
def P2(g): return unary_union([p for p in shapely.get_parts(shapely.get_parts(g)) if p.geom_type == "Polygon"]) if not g.is_empty else Polygon()
def clean(g): return P2(shapely.make_valid(shapely.set_precision(shapely.make_valid(g), .01)))
def poly(b): g = Polygon(b["ring"], b["holes"]); return g if g.is_valid else g.buffer(0)
def pmap(f, L, n=4):
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(n, maxtasksperchild=1) as P: return P.map(f, L, chunksize=1)

# ---------------------------------------------------------------- which buildings go
def _plan(a):
    r, C = a; from ks.data import D; D.use(r); import ks.roads as R
    BP = [poly(b) for b in D.buildings]; T = shapely.STRtree(BP); tun = [(q, LineString(q["pts"])) for q in D.roads if q["tunnel"] and q["layer"] >= 0 and len(q["pts"]) > 1 and not q["kind"].startswith("rail")]; TT = shapely.STRtree([l for _, l in tun]) if tun else None; out = []
    for b, g in zip(D.buildings, BP):
        if b["id"] not in C or b["cell"] not in D.cells: continue
        why = []
        if b.get("name"): why.append("name in the register")
        if b.get("photos"): why.append("photo")
        if b.get("pois") or b.get("entrances"): why.append("shop, entrance or similar mapped in it")
        if b.get("addr"): why.append("address")
        o = [(D.buildings[k]["id"], round(BP[k].intersection(g).area, 1)) for k in T.query(g, predicate="intersects") if D.buildings[k]["id"][0] in "wr"]; o = [q for q in o if q[1] > 1]
        if o: why.append(f"overlaps OpenStreetMap building {o[0][0]} ({o[0][1]} m2)")
        if tun:
            h = [tun[k][0] for k in TT.query(g, predicate="intersects") if tun[k][1].intersection(g).length > 1]
            if h: why.append(f"way {h[0]['id']} is mapped as a covered passage through it")
        out.append(dict(id=b["id"], region=r, cell=b["cell"], x=b["centre"][0], y=b["centre"][1], area=b["area"], height=b["height"], keep=why, record=b))
    return out
def plan(out):
    c = J("/srv/krasno/work/roads3/cand.json"); S = {q["id"]: q for q in J("/srv/krasno/work/street_survey.json")["M"]}; H = {q["id"]: q for q in J("/srv/krasno/work/houses_in_street.json")}; C = set(c["list"]) | set(c["gateway"]); own = collections.defaultdict(set); [own[S[i]["region"] if i in S else H[i]["region"]].add(i) for i in C]
    A = [q for L in pmap(_plan, [(r, v) for r, v in own.items()]) for q in L]; ov = {}; lm = {l["id"] for l in J(CITY + "/landmarks.json")}
    for f in [f for d in ("accepted", "gen") for k in ("overrides/*", "cells/*.py", "landmarks/*.py") for f in glob.glob(f"{ROOT}/{d}/{k}")]:
        for i in set(re.findall(r"\bm\d{2,12}\b", open(f, encoding="utf-8").read() + " " + os.path.basename(f))) & C: ov[i] = f[len(ROOT) + 1:]
    for q in A:
        if q["id"] in ov: q["keep"].append("override file " + ov[q["id"]])
        if q["id"] in lm: q["keep"].append("landmark")
        s = S.get(q["id"]) or {}; h = H.get(q["id"]) or {}; q["street"] = s.get("street") or h.get("street") or ""; q["road"] = s.get("road") or h.get("road"); k = s.get("kinds") or [h.get("kind")]; q["reason"] = f"satellite footprint stands in {', '.join(k)} {q['street']}".strip(); q["main"] = any(x.startswith(BIG) for x in k); q["gateway"] = q["id"] in c["gateway"]; q["into"] = s.get("intomax") or {h.get("kind"): h.get("into")}
    assert {q["id"] for q in A} == C, C - {q["id"] for q in A}
    go = [q for q in A if not q["keep"]]; ids = {q["id"] for q in go}; N = pmap(_narrow, [(r, sorted(ids)) for r in regs()])
    json.dump(dict(go=go, keep=[q for q in A if q["keep"]], shift=[s for a in N for s in a[0]], noroom=[s for a in N for s in a[1]]), open(out, "w"), ensure_ascii=False)
    print("candidates", len(A), "go", len(go), "on main roads", sum(q["main"] for q in go), "stay", len(A) - len(go)); [print("  stays", q["id"], q["cell"], q["street"], "main" if q["main"] else "", "|", "; ".join(q["keep"])) for q in A if q["keep"]]
    for n, k in (("shift", 0), ("no room", 1)): L = [s for a in N for s in a[k]]; print(n, len(L), "places", round(sum(s["len"] for s in L)), "m")

# ---------------------------------------------------------------- streets with less than one lane between or beside houses
def _narrow(a):
    r, gone = a; gone = set(gone); from ks.data import D; D.use(r); import ks.roads as R
    BL = [b for b in D.buildings if b["id"] not in gone and b["kind"] not in ("roof", "carport", "canopy") and (b["min_height"] or 0) <= 3]; BP = []
    for b in BL: g = poly(b); p = R._passage(b["id"]); BP.append(g.difference(p["area"]) if p else g)
    T = shapely.STRtree(BP); own = set(D.cells); shift, no = [], []
    for q in R.drivable():
        if q["bridge"] or q["layer"] < 0 or q["kind"] == "service" or q["tunnel"]: continue
        l = R.line(q); w = q["width"]
        if not len(T.query(l.buffer(w / 2 - .3), predicate="intersects")): continue
        S = np.arange(.5, l.length, 1.0); W = []
        for s in S:
            c, u, v = l.interpolate(s), l.interpolate(max(0, s - .5)), l.interpolate(min(l.length, s + .5)); n = math.hypot(v.x - u.x, v.y - u.y) or 1; nx, ny = -(v.y - u.y) / n, (v.x - u.x) / n; M = w / 2 + 4
            ray = LineString([(c.x - nx * M, c.y - ny * M), (c.x + nx * M, c.y + ny * M)]); K = T.query(ray, predicate="intersects"); cut = unary_union([BP[k] for k in K]) if len(K) else Polygon(); iv = []
            for p in shapely.get_parts(ray.difference(cut)):                      # free pieces across the street
                if p.length > .2: e = sorted(Point(z).distance(Point(ray.coords[0])) - M for z in (p.coords[0], p.coords[-1])); iv.append((e[0] + (GAP if e[0] > -M + .01 else 0), e[1] - (GAP if e[1] < M - .01 else 0)))
            old = max([(min(b, w / 2) - max(a, -w / 2), a, b) for a, b in iv] or [(0, 0, 0)]); W.append((c.x, c.y, nx, ny, old, [BL[k]["id"] for k in K]))
        runs = []
        for k in [k for k, v in enumerate(W) if v[4][0] < LANE and v[5]]:
            if runs and k - runs[-1][-1] <= 2: runs[-1].append(k)
            else: runs.append([k])
        for R_ in runs:
            k0, k1 = R_[0], R_[-1]; m = W[(k0 + k1) // 2]; Z = range(k0, k1 + 1)
            if cellof(m[0], m[1]) not in own: continue
            d = dict(region=r, road=q["id"], kind=q["kind"], street=q["tags"].get("name") or "", x=round(m[0], 1), y=round(m[1], 1), len=float(len(R_)), width=w, free=round(float(min(W[k][4][0] for k in Z)), 2), room=round(float(min(W[k][4][2] - W[k][4][1] for k in Z)), 2), houses=sorted({i for k in Z for i in W[k][5]})[:6])
            if d["room"] < LANE: no.append(d); continue
            E = []
            for k in range(max(0, k0 - 4), min(len(W), k1 + 5)):                  # one lane wide, as close to the old place as the houses allow
                _, a, b = W[k][4]; x0, x1 = max(a, -w / 2), min(b, w / 2)
                if b - a < LANE: continue
                if x1 - x0 < LANE: x0 = max(a, min(x0, b - LANE)) if a > -w / 2 else max(a, x1 - LANE); x1 = min(b, max(x1, x0 + LANE))
                E.append((W[k], x0, x1))
            at = lambda v, o: (v[0] + v[2] * o, v[1] + v[3] * o)
            g = unary_union([Polygon([at(v, a), at(z, c_), at(z, d_), at(v, b)]).buffer(.02) for (v, a, b), (z, c_, d_) in zip(E, E[1:]) if math.dist(v[:2], z[:2]) < 1.6] or [Polygon()]); g = clean(g.buffer(.6, join_style=1).buffer(-.6, join_style=1).difference(unary_union([BP[k].buffer(GAP - .02) for k in T.query(g)] or [Polygon()])))
            shift.append(dict(d, wkt=shapely.to_wkt(g, rounding_precision=2)))
    return shift, no

# ---------------------------------------------------------------- new files
def fill(hole, near, SF):
    """Which surface lies under a removed building: the same rules as tools/prep_city.py (_surf), on the spot."""
    from ks.roads import corner_fillets
    rd, ar, tr = near; CAR = set("motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link primary_link secondary_link tertiary_link busway construction".split()); PV = {"primary": 2.6, "secondary": 2.6, "tertiary": 2.2, "residential": 1.7, "unclassified": 1.5, "living_street": 1.3}; BAD = ("ground", "dirt", "earth", "gravel", "fine_gravel", "unpaved", "grass", "compacted", "sand", "woodchips"); HARD = ("asphalt", "paved", "concrete", "paving_stones")
    up = [q for q in rd if not q["tunnel"] and not q["bridge"] and q["layer"] >= 0 and q["tags"].get("indoor") != "yes" and len(q["pts"]) > 1]; U = lambda L: unary_union(L or [Polygon()])
    buf = lambda L, f=lambda q: q["width"] / 2: U([LineString(q["pts"]).buffer(f(q), cap_style=2, join_style=1, quad_segs=4) for q in L])
    def lay(a):
        try: return int(float(a["tags"].get("layer") or 0))
        except ValueError: return 0
    A = lambda *k: U([Polygon(a["ring"], a["holes"]).buffer(0) for a in ar if a["kind"] in k and lay(a) >= 0 and a["tags"].get("parking") not in ("underground", "multi-storey", "rooftop")])
    car = [q for q in up if q["kind"] in CAR]; foot = [q for q in up if q["kind"] in ("footway", "path", "pedestrian", "bridleway", "track")]; pav = [q for q in car if q["kind"] in PV and q["tags"].get("sidewalk") not in ("no", "none", "separate") and not q.get("own_sidewalk")]
    O = [("cut", buf([q for q in rd if q["layer"] < 0 and not q["tunnel"] and not q["bridge"] and q["kind"] in CAR and len(q["pts"]) > 1], lambda q: q["width"] / 2 + .6)),
        ("carriageway", U([buf(car), A("area:highway=residential", "area:highway=service", "area:highway=tertiary", "area:highway=secondary", "area:highway=primary", "aeroway=runway", "aeroway=taxiway", "aeroway=apron")] + list(corner_fillets(car, 5.0))).buffer(.8, join_style=1).buffer(-.8, join_style=1)),
        ("tram_bed", U([LineString(t["pts"]).buffer(1.25, cap_style=2) for t in tr] + [buf([q for q in up if q["kind"] == "rail_tram"], lambda q: 1.35)])), ("water", A("natural=water", "leisure=swimming_pool", "landuse=basin", "landuse=reservoir")), ("steps", buf([q for q in up if q["kind"] == "steps"])), ("cycleway", buf([q for q in up if q["kind"] == "cycleway"])),
        ("pavement", U([buf(pav, lambda q: q["width"] / 2 + PV[q["kind"]]), buf([q for q in foot if q["tags"].get("footway") in ("sidewalk", "crossing", "traffic_island")])])),
        ("path_paved", U([buf([q for q in foot if q["kind"] != "track" and q["tags"].get("surface") not in BAD or q["kind"] == "track" and q["tags"].get("surface") in HARD]), A("highway=pedestrian", "highway=footway", "platform", "place=square", "amenity=marketplace", "area:highway=footway", "area:highway=pedestrian", "leisure=outdoor_seating")])),
        ("path_unpaved", buf([q for q in foot if q["tags"].get("surface") in BAD or q["kind"] == "track" and q["tags"].get("surface") not in HARD])), ("parking", A("amenity=parking", "highway=service", "amenity=fuel", "amenity=car_wash"))]
    rest, out = hole, {}
    for k, g in O:
        if rest.is_empty: break
        g = clean(g)
        if g.is_empty or not g.intersects(rest) or k == "cut" and "cut" not in SF: continue
        q = P2(shapely.intersection(clean(g.intersection(rest.buffer(1))), rest, grid_size=.01))
        if q.area > .05: out[k] = q; rest = clean(shapely.difference(rest, q, grid_size=.01))
    for p in shapely.get_parts(rest):                                         # gardens, yards, open land: what lies around it goes on
        if p.geom_type != "Polygon" or p.area < .05: continue
        a, k = max(((p.buffer(.3).intersection(SF[k]).area, k) for k in ("grass", "yard", "bare", "wood", "industrial", "parking", "flowerbed", "pitch", "playground", "pavement", "path_paved") if k in SF), default=(0, "yard")); k = k if a > 0 else "yard"; out[k] = unary_union([out[k], p]) if k in out else p
    return out
def _cells(a):
    """New surfaces of some own cells of a region: {file: {cell: {class: geometry}}}."""
    r, G, Z, N, V = a; d = folder(r); cells = J(d + "cells.json"); rd, ar, tr = [q for q in J(d + "roads.json") if len(q["pts"]) > 1], J(d + "areas.json"), [t for t in J(d + "tram.json") if len(t["pts"]) > 1]; gone = {q["id"] for q in G}; U = lambda L: unary_union(L or [Polygon()])
    hole, solid, wide, pave = U([poly(q["record"]) for q in G]), U([poly(q) for q in N]), U([shapely.from_wkt(s["wkt"]) for s in Z]), U([shapely.from_wkt(s["wkt"]) for s in V]); out = {}
    rl, al, tl = [LineString(q["pts"]) for q in rd], [Polygon(q["ring"]).envelope for q in ar], [LineString(t["pts"]) for t in tr]; rest = [poly(b) for b in J(d + "buildings.json") if b["id"] not in gone and not b["min_height"] and b["kind"] not in ("roof", "carport")] + [poly(q) for q in N]; T = shapely.STRtree(rest); hole = hole.difference(U([rest[k] for k in T.query(hole, predicate="intersects")]))
    for f in ("surfaces.pkl", "surfaces_raw.pkl"):
        SF = pickle.load(open(d + f, "rb")); out[f] = {}
        for c in cells:
            b = box(*cells[c]["bounds"]); h, n, w, v = (g.intersection(b) for g in (hole, solid, wide, pave))
            if max(h.area, n.area, w.area, v.area) < .02: continue
            S = dict(SF.get(c, {})); a0 = sum(g.area for g in S.values())
            if h.area >= .02 and "building" in S:
                h = clean(S["building"].intersection(h.buffer(.02)))
                if not h.is_empty:
                    S["building"] = clean(S["building"].difference(h)); W = h.buffer(40)
                    for k, g in fill(h, ([q for q, l in zip(rd, rl) if l.intersects(W)], [q for q, l in zip(ar, al) if l.intersects(W)], [q for q, l in zip(tr, tl) if l.intersects(W)]), S).items(): S[k] = unary_union([S[k], g]) if k in S else g
            def move(S, g, take, to):
                g = clean(unary_union([S[k].intersection(g) for k in take if k in S] or [Polygon()]))
                for k in take:
                    if k in S: S[k] = clean(S[k].difference(g))
                S[to] = clean(unary_union([S[to], g])) if to in S else g
            if n.area >= .02: move(S, n, [k for k in S if k not in ("building", "cut")], "building")
            if v.area >= .02: move(S, v, ["carriageway"], "pavement")
            if w.area >= .02: move(S, w, ["pavement", "path_paved", "path_unpaved", "parking", "grass", "yard", "bare", "flowerbed", "industrial", "wood", "playground", "pitch"], "carriageway")
            S = {k: g for k, g in S.items() if not g.is_empty and g.area > .05}; out[f][c] = S; e = abs(sum(g.area for g in S.values()) - a0)
            if e > .6: print("area changes", r, c, f, round(e, 2), flush=True)
    return r, out
def new_roads(d, o, ways, nodes, put={}):
    """roads.json and roadnet.pkl of a region with some ways cut into pieces of their own width. Returns True if something changed."""
    R = J(d + "roads.json"); n = pickle.load(open(d + "roadnet.pkl", "rb")) if os.path.exists(d + "roadnet.pkl") else None; mv = {(round(a, 2), round(b, 2)): (x, y) for a, b, x, y in nodes}; out, arm, hit, near = [], {}, False, set(); cum = lambda p: np.r_[0, np.cumsum(np.hypot(*np.diff(np.asarray(p, float), axis=0).T))]
    for r in R:
        if r["id"] in put and any(r.get(k) != v for k, v in put[r["id"]].items()): hit = True; r = dict(r, **put[r["id"]])
        if r["id"] in ways and len(r["pts"]) > 1:
            hit = True; S = cum(r["pts"]); pr = n["prof"].get(r["id"]) if n else None; L = []
            for q in ways[r["id"]]:
                s = cum(q["pts"]); k = (q["s1"] - q["s0"]) / (s[-1] or 1); old = q["s0"] + s * k; m = dict(r, id=q["id"], pts=q["pts"], z=[round(float(v), 2) for v in np.interp(old, S, r["z"])], width=q["width"], width_src="houses" if q["width"] != r["width"] else r["width_src"]); c = LineString(q["pts"]).interpolate(.5, normalized=True); m["cell"] = cellof(c.x, c.y); m["tags"] = {**{k: v for k, v in r["tags"].items() if not k.startswith("parking:")}, "parking:both": "no"} if q["changed"] else r["tags"]; out.append(m); L.append((q, s[-1], k))      # nobody parks where the street is narrow
                if pr is not None: u = np.unique(np.r_[q["s0"], pr[0][(pr[0] > q["s0"]) & (pr[0] < q["s1"])], q["s1"]]); L[-1] += ((np.round((u - q["s0"]) / k, 3), np.interp(u, pr[0], pr[1])),)
            if pr is not None: del n["prof"][r["id"]]; n["prof"].update({l[0]["id"]: l[3] for l in L})
            arm[r["id"]] = L; continue
        p = [list(mv.get((round(q[0], 2), round(q[1], 2)), q)) for q in r["pts"]]
        if p != [list(q) for q in r["pts"]] and len(p) > 1:
            hit = True; a, b = cum(r["pts"]), cum(p); r = dict(r, pts=p); near.add(r["id"])
            if n and r["id"] in n["prof"]: s, z = n["prof"][r["id"]]; n["prof"][r["id"]] = (np.interp(s, a, b), z)
        out.append(r)
    if not hit: return False
    near |= {q[0]["id"] for L in arm.values() for q in L}; LN = {r["id"]: LineString([q[:2] for q in r["pts"]]) for r in out if len(r["pts"]) > 1} if n else {}
    for j in (n or {}).get("junctions") or []:
        k = mv.get((round(j["x"], 2), round(j["y"], 2)))
        if k: j["x"], j["y"] = k
        for a in j["arms"]:
            for l in arm.get(a["road"], []):
                q = l[0]
                if (q["s0"] - .05 <= a["s"] < q["s1"] - .05) if a["sign"] > 0 else (q["s0"] + .05 < a["s"] <= q["s1"] + .05): a.update(road=q["id"], s=float((a["s"] - q["s0"]) / l[2]), width=q["width"]); break
            if a["road"] in LN and (k or a["road"] in near): l = LN[a["road"]]; s = a["s"] = float(l.project(Point(j["x"], j["y"]))); e = l.interpolate(min(l.length, max(0, s + 6 * a["sign"]))); c = l.interpolate(s); m = c.distance(e) or 1; a["dir"] = [(e.x - c.x) / m, (e.y - c.y) / m]
    json.dump(out, open(o + "roads.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if n: pickle.dump(n, open(o + "roadnet.pkl", "wb"), protocol=5)
    return True
def dhash(d, new={}):
    """ks.build._data_hash() for a folder in which some files are replaced."""
    from ks import pack as PK
    return hashlib.md5("".join(PK.filehash(new.get(n) or d + n) for n in KEYF).encode()).hexdigest()[:12]
def stage(pl, OUT):
    import sqlite3; p = J(pl); go, sh, back, cut, pav, ways, nodes = (p.get(k) or ({} if k == "ways" else []) for k in ("go", "shift", "back", "recut", "pave", "ways", "nodes")); ids = {q["id"] for q in go}; cutr = {q["id"]: q["record"] for q in cut}; by = collections.defaultdict(lambda: ([], [], [], [])); W = shapely.from_wkt
    def around(g): x0, y0, x1, y1 = g.bounds; return [f"r{i}_{j}" for i in range(math.floor((x0 + 1800) / 2000), math.floor((x1 + 1800) / 2000) + 1) for j in range(math.floor((y0 + 1600) / 2000), math.floor((y1 + 1600) / 2000) + 1)]
    for q in go + [dict(q, record=q["old"]) for q in cut]: [by[r][0].append(q) for r in around(poly(q["record"]))]
    for q in back + cut: [by[r][2].append(q["record"]) for r in around(poly(q["record"]))]
    for L, k in ((sh, 1), (pav, 3)): [by[r][k].append(s) for s in L if not W(s["wkt"]).is_empty for r in around(W(s["wkt"]))]
    R = set(regs()); C = dict(pmap(_cells, [(r, *v) for r, v in by.items() if r in R], 3)); NEW = {f: {c: s for o in C.values() for c, s in o[f].items()} for f in ("surfaces.pkl", "surfaces_raw.pkl")}; n = collections.Counter(); rep = {}
    TT = shapely.STRtree([poly(q["record"]) for q in go + back] + [poly(q["old"]) for q in cut] + [W(s["wkt"]) for s in sh + pav] + [LineString(q["pts"]).buffer(q["width"] / 2) for v in ways.values() for q in v if q["changed"]] + [Point(q[2:]).buffer(1) for q in nodes])
    for r in sorted(R):
        d = folder(r); o = f"{OUT}/{r}/"; cells = J(d + "cells.json"); BL = J(d + "buildings.json"); have = {b["id"] for b in BL}; gone = [b for b in BL if b["id"] in ids]; b4 = [c["bounds"] for c in cells.values()]; reg = box(min(b[0] for b in b4), min(b[1] for b in b4), max(b[2] for b in b4), max(b[3] for b in b4)); add = [q["record"] for q in back if q["id"] not in have and poly(q["record"]).distance(reg) < 300 and (q.get("in") is None or r in q["in"])]; ch_ = [b for b in BL if b["id"] in cutr]
        SFs = {f: pickle.load(open(d + f, "rb")) for f in NEW}; sf = {f: [c for c in NEW[f] if c in SFs[f]] for f in NEW}; os.makedirs(o, exist_ok=True); rds = new_roads(d, o, ways, nodes, p.get("set") or {}) if ways or p.get("set") else False
        if not (gone or add or ch_ or sf["surfaces.pkl"] or rds): os.rmdir(o); continue
        if gone or add or ch_:
            keep = [cutr.get(b["id"], b) for b in BL if b["id"] not in ids] + add; KP = [poly(b) for b in keep]; KT = shapely.STRtree(KP)
            for k in {int(k) for g in gone + add + ch_ for k in KT.query(poly(g).buffer(.5), predicate="intersects")}:              # a wall that stood against it is free now, or the other way round
                b = keep[k]; nb = unary_union([KP[j].buffer(.35) for j in KT.query(KP[k].buffer(.4)) if j != k] or [Polygon()])
                for e in b["edges"]:
                    s = LineString([b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]]); v = round(s.intersection(nb).length / (s.length or 1), 2)
                    if abs(v - e["party"]) > .05: n["walls freed" if v < e["party"] else "walls joined"] += 1; e["party"] = v
            json.dump(keep, open(o + "buildings.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
            for L, s, k in ((gone, -1, "removed"), (add, 1, "put back"), (ch_, 0, "cut")):
                for b in L:
                    if b["cell"] in cells: cells[b["cell"]]["buildings"] += s; n[k] += 1
                    else: n[k + ", copies"] += 1
            json.dump(cells, open(o + "cells.json", "w"), ensure_ascii=False, separators=(",", ":"))
        for f in NEW:
            if sf[f]: SFs[f].update({c: NEW[f][c] for c in sf[f]}); pickle.dump(SFs[f], open(o + f, "wb"), protocol=5)
        rd = J(d + "roads_done.json") if os.path.exists(d + "roads_done.json") else None; new = {f: o + f for f in KEYF if os.path.exists(o + f)}
        if rd and new:
            for f in new:
                if f in rd: rd[f] = hashlib.md5(open(o + f, "rb").read()).hexdigest()
            json.dump(rd, open(o + "roads_done.json", "w"))
        ch = [c for c, v in cells.items() if len(TT.query(box(*v["bounds"]).buffer(NEAR), predicate="intersects"))]; old = J(d + "cellver.json") if os.path.exists(d + "cellver.json") else None; now0 = dhash(d); old = old if old and old["now"] == now0 else None; nv = lambda c: "s" + str(int(old["cells"].get(c, "s0")[1:]) + 1) if old else "s1"
        json.dump(dict(now=dhash(d, new), base=old["base"] if old else now0, cells={**(old["cells"] if old else {}), **{c: nv(c) for c in ch}}, mt=old["mt"] if old else {f: os.stat(d + f).st_mtime_ns for f in ("surfaces.pkl", "terrain.npy")}), open(o + "cellver.json", "w")); json.dump(dict(hash=now0, buildings=os.stat(d + "buildings.json").st_mtime_ns), open(o + ".from", "w")); n["cells"] += len(ch); n["regions"] += 1; n["regions with new roads"] += rds; rep[r] = sorted(ch)
    c = sqlite3.connect(f"file:{CITY}/ids.sqlite?mode=ro", uri=True); dst = sqlite3.connect(OUT + "/ids.sqlite"); c.backup(dst); dst.executemany("delete from ids where id=?", [(i,) for i in ids]); dst.executemany("insert or replace into ids values(?,?,?)", [(q["id"], q["region"], q["record"]["cell"]) for q in back]); dst.commit(); n["ids"] = dst.execute("select count(*) from ids").fetchone()[0] - c.execute("select count(*) from ids").fetchone()[0]; dst.close()
    A = J(CITY + "/areas.json"); k = collections.Counter(q["record"]["cell"] for q in back); k.subtract(q["record"]["cell"] for q in go)
    for a in A:
        for c_ in a["cells"]:
            if k[c_]: a["cell_buildings"][c_] = a["cell_buildings"].get(c_, 0) + k[c_]; a["buildings"] += k[c_]; n["areas"] += k[c_]
    json.dump(A, open(OUT + "/areas.json", "w", encoding="utf-8"), ensure_ascii=False); L = lambda f: J(CITY + f) if os.path.exists(CITY + f) else []; b_ = {q["id"] for q in back}
    json.dump([q for q in L("/removed_buildings.json") if q["id"] not in b_ | ids] + [dict(id=q["id"], reason=q["reason"], region=q["region"], cell=q["cell"], road=q["road"], into=q["into"], was_gateway=q["gateway"], record=q["record"]) for q in go], open(OUT + "/removed_buildings.json", "w", encoding="utf-8"), ensure_ascii=False)
    CU = [dict(id=q["id"], region=q["region"], cell=q["record"]["cell"], record=q["old"]) for q in cut + [q for q in back if q.get("old")]]; json.dump([q for q in L("/cut_buildings.json") if q["id"] not in {c["id"] for c in CU}] + CU, open(OUT + "/cut_buildings.json", "w", encoding="utf-8"), ensure_ascii=False); json.dump(rep, open(OUT + "/changed_cells.json", "w")); print(dict(n))
ORDER = ("cellver.json", "roads_done.json", "roads.json", "roadnet.pkl", "cells.json", "buildings.json", "surfaces_raw.pkl", "surfaces.pkl")      # cellver first, surfaces last: the tile builder starts new workers when the last one changes
def publish(S, B, L):
    import shutil; V = J(S + "/changed_cells.json"); done = []
    def put(src, dst): shutil.copyfile(src, dst + ".new"); os.utime(dst + ".new"); os.replace(dst + ".new", dst)
    for r in L or sorted(V):
        s, d, b = f"{S}/{r}/", folder(r), f"{B}/{r}/"; v = J(s + "cellver.json"); fr = J(s + ".from")
        if dhash(d) == v["now"] and os.path.exists(b) and J(d + "cellver.json") == v and (not os.path.exists(s + "buildings.json") or open(s + "buildings.json", "rb").read() == open(d + "buildings.json", "rb").read()): continue
        if dhash(d) != fr["hash"] or os.stat(d + "buildings.json").st_mtime_ns != fr["buildings"]: print("SKIPPED, the city data changed since staging:", r); continue
        os.makedirs(b, exist_ok=True); F = [f for f in ORDER if os.path.exists(s + f)]
        for f in F:
            if os.path.exists(d + f): shutil.copy2(d + f, b + f); assert open(d + f, "rb").read() == open(b + f, "rb").read()
        for f in F: put(s + f, d + f)
        done.append(r); ok = dhash(d) == v["now"]
        if not ok: print("HASH DIFFERS", r)
    if not L:
        for f in ("ids.sqlite", "areas.json", "removed_buildings.json", "cut_buildings.json"):
            if os.path.exists(f"{CITY}/{f}") and not os.path.exists(f"{B}/{f}"): os.makedirs(B, exist_ok=True); shutil.copy2(f"{CITY}/{f}", f"{B}/{f}")
            put(f"{S}/{f}", f"{CITY}/{f}")
    print("published", len(done), "regions; then run: tools/site_city.py " + " ".join(done))
if __name__ == "__main__":
    a = sys.argv; plan(a[2]) if a[1] == "plan" else stage(a[2], a[3]) if a[1] == "stage" else publish(a[2], a[3], a[4:])
