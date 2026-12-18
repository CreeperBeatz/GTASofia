"""Puts buildings from city/removed_buildings.json back: record, ground class, cell counts, id index, with cellver.json so that only the cells around them are rebuilt.
  buildings_restore.py ID ... | --real  [--uncut] [--out PLAN.json] [--stage DIR] [--publish BACKUP]
--real: every removed building that is probably real (see probably_real). A footprint that still reaches into a lane is cut back to .3 m behind the kerb by one straight cut; if less than 80 % would be left,
the building stays removed and is listed (--uncut: put back as it was). Without --publish nothing in city/ changes. A building that is in the city is only cut back.
After --publish: run the site_city.py line it prints, and tools/site_map.py map."""
import sys, os, json, math, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, substring
import street_fix as F
GAP, KEEP = .3, .8; R2 = lambda v, n=2: round(float(v), n); U = lambda L: unary_union(L or [Polygon()])
CAR = set("motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link primary_link secondary_link tertiary_link busway construction".split())

def around(g, d=45):
    """Streets, kerb area and lanes near a footprint (the region must be in use)."""
    from ks.data import D, surfaces; import ks.roads as R
    w = g.buffer(d); L = [q for q in R.drivable() if not q["bridge"] and q["layer"] >= 0 and q["kind"] != "service" and R.line(q).intersects(w)]; car = U([surfaces(c).get("carriageway", Polygon()).intersection(w) for c, v in D.cells.items() if box(*v["bounds"]).intersects(w)]); zone = U([R.line(q).buffer(q["width"] / 2 + 5) for q in L]); sv = U([R.line(q).buffer(q["width"] / 2 + .9, cap_style=2) for q in R.drivable() if q["kind"] == "service" and R.line(q).intersects(w)]); own = U([R.line(q).buffer(q["width"] / 2, cap_style=2) for q in L])
    return L, F.clean(U([car.intersection(zone).difference(sv), own.intersection(w)]))
def judge(g, L, K):
    """Share of the footprint in the street, does it reach into a lane, does it stand across a whole driving direction, deepest reach (m)."""
    import ks.roads as R
    lane = across = False; into = 0
    for q in L:
        l = R.line(q); w = q["width"]
        if not l.buffer(w / 2, cap_style=2).intersects(g): continue
        into = max(into, w / 2 - l.distance(g)); ls = R.lanes(q); lane |= any(LineString(p[:, :2]).buffer(R.CAR_W).intersection(g).area > .1 for p, _ in R.lane_lines(q, 2, trim=False)); half = len({round(o, 2) for o, _ in ls}) > 1 and len({d for _, d in ls}) == 2
        for s in np.arange(.25, l.length, .5):
            c = l.interpolate(s)
            if c.distance(g) > w / 2: continue
            a, b = l.interpolate(max(0, s - .5)), l.interpolate(min(l.length, s + .5)); n = math.dist(a.coords[0], b.coords[0]) or 1; nx, ny = -(b.y - a.y) / n, (b.x - a.x) / n; at = lambda o: (c.x + nx * o, c.y + ny * o)
            across |= any(LineString([at(u), at(v)]).intersection(g).length > .9 * (v - u) for u, v in (((-w / 2, 0), (0, w / 2)) if half else ((-w / 2, w / 2),)))
    return dict(share=R2(g.intersection(K).area / g.area, 3), over=R2(g.intersection(U([R.line(q).buffer(max(1, q["width"] / 2 - .4), cap_style=2) for q in L])).area / g.area, 3), lane=bool(lane), across=bool(across), into=R2(into))
def cut_back(g, L, K):
    """One straight cut per street corner or side, GAP behind the kerb; the direction that leaves most of the building, near the street's own direction if possible. None if too little is left."""
    import ks.roads as R
    a0 = g.area; o = g
    for _ in range(3):
        H = [p for p in shapely.get_parts(F.clean(K.intersection(o.buffer(GAP - .03)))) if p.area > .03]
        if not H: break
        h = max(H, key=lambda p: p.area); q = min(L, key=lambda q: R.line(q).distance(h)); l = R.line(q); s = l.project(h.centroid); a, b = l.interpolate(max(0, s - 4)), l.interpolate(min(l.length, s + 4)); th = math.atan2(b.y - a.y, b.x - a.x); best = None; P = np.array([c for p in [h] for c in p.exterior.coords]); z = o.centroid
        for dg in range(-88, 90, 2):
            t = th + math.radians(dg); n = np.array([-math.sin(t), math.cos(t)])
            for sg in (1, -1):
                m = n * sg; d = float((P @ m).max()) + GAP; e = np.array([m[1], -m[0]]); c = np.array([z.x, z.y]); c = c + m * (d - m @ c); hp = Polygon([c - e * 900, c + e * 900, c + e * 900 + m * 900, c - e * 900 + m * 900]); r = o.intersection(hp); r = max(shapely.get_parts(r), key=lambda p: p.area, default=Polygon())
                if r.geom_type == "Polygon" and not r.is_empty: v = r.area / a0 - abs(dg) * .0012; best = max(best or (-9, None), (v, r), key=lambda k: k[0])
        if not best or best[1].area < KEEP * a0: return None
        o = best[1]
    o = shapely.set_precision(o.simplify(.05), .01); o = max(shapely.get_parts(o), key=lambda p: p.area); return o if o.is_valid and o.area >= KEEP * a0 and o.distance(K) > GAP - .1 else None
def record(b, g, others):
    """The record of a building with a smaller footprint."""
    from ks.data import D, ground
    assert not (b["pois"] or b["entrances"] or b["parts"]), "entrances or parts would have to move: " + b["id"]
    g = shapely.geometry.polygon.orient(g); r = [[R2(x), R2(y)] for x, y in g.exterior.coords[:-1]]; nu = U([F.poly(q).buffer(.35) for q in others if F.poly(q).distance(g) < .4]); car = [(LineString(q["pts"]), q) for q in D.roads if q["kind"] in CAR and len(q["pts"]) > 1 and not q["tunnel"] and LineString(q["pts"]).distance(g) < 60]; E = []
    for i in range(len(r)):
        p, q = r[i], r[(i + 1) % len(r)]; s = LineString([p, q]); n = s.length
        if n < .05: continue
        nx, ny = (q[1] - p[1]) / n, -(q[0] - p[0]) / n; m = s.interpolate(.5, normalized=True); ray = LineString([(m.x + nx * .3, m.y + ny * .3), (m.x + nx * 45, m.y + ny * 45)]); h = sorted((ray.intersection(l).distance(m), k) for k, (l, _) in enumerate(car) if ray.intersects(l)); E.append(dict(i=i, len=R2(n), normal=[R2(nx, 3), R2(ny, 3)], party=R2(s.intersection(nu).length / n), **({"road_dist": R2(h[0][0], 1), "road": car[h[0][1]][1]["tags"].get("name") or car[h[0][1]][1]["kind"]} if h else {})))
    c = g.representative_point(); z = np.asarray(ground(np.array(r)[:, 0], np.array(r)[:, 1])); mc = list(g.minimum_rotated_rectangle.exterior.coords); s1, s2 = math.dist(mc[0], mc[1]), math.dist(mc[1], mc[2])
    return dict(b, centre=[R2(c.x), R2(c.y)], ring=r, holes=[[[R2(x), R2(y)] for x, y in h.coords[:-1]] for h in g.interiors], area=R2(g.area, 1), box=[R2(max(s1, s2), 1), R2(min(s1, s2), 1)], ground_min=R2(z.min()), ground_max=R2(z.max()), edges=E)
def _region(a):
    r, L, real, uncut = a; from ks.data import D; D.use(r); out = []
    for q in L:
        b = q["record"]; g = F.poly(b); S, K = around(g); j = judge(g, S, K); big = b["area"] > 100 and j["over"] < .15; reg = bool(b.get("cad")); o = dict(id=q["id"], region=r, record=b, x=b["centre"][0], y=b["centre"][1], area=b["area"], live=q.get("live", False), register=reg, big=big, **j)
        if real and not q.get("live") and not (big or reg and not (j["share"] > .4 or j["across"])): o["no"] = "no sign that it is real" if not reg else f"in the register, but {'across a whole driving direction' if j['across'] else 'more than 40 % in the carriageway'}"
        elif not uncut and (j["lane"] or g.distance(K) < GAP - .1):
            n = cut_back(g, S, K)
            if n is not None: o.update(old=b, record=record(b, n, [x for x in D.buildings if x["id"] != b["id"]]), left=R2(n.area / g.area, 3), after=judge(n, S, K))
            elif j["lane"]: o["no"] = "reaches into a lane, and a straight cut would leave less than 80 %"
            else: o["uncut"] = True                                       # stands on the edge of the street, every lane stays free
        out.append(o)
    return out
def plan(ids, real=False, uncut=False):
    L = {q["id"]: q for q in F.J(F.CITY + "/removed_buildings.json")}; by = collections.defaultdict(list); [by[L[i]["region"]].append(L[i]) for i in (L if real else ids) if i in L]
    for i in set(ids) - set(L):
        from ks.data import locate
        r = locate(i, sample=False)[0]; assert r, i + ": unknown"; by[r].append(dict(id=i, live=True, record=next(b for b in F.J(F.folder(r) + "buildings.json") if b["id"] == i)))
    A = [q for v in F.pmap(_region, [(r, v, real, uncut) for r, v in by.items()], 3) for q in v]; ok = [q for q in A if "no" not in q]
    if real:                                                                 # the map shows something else on the spot: driveways, a car park, a playground
        for q in ok:
            if q["live"] or q["register"]: continue
            d = F.folder(q["region"]); g = F.poly(q["record"]); w = sum(LineString([v[:2] for v in r["pts"]]).intersection(g).length for r in F.J(d + "roads.json") if r["kind"] == "service" and len(r["pts"]) > 1 and not r["tunnel"]); m = max([F.poly(a).intersection(g).area / g.area for a in F.J(d + "areas.json") if a["kind"] in ("amenity=parking", "leisure=playground", "leisure=pitch")] or [0])
            if w > 8 or m > .3: q["no"] = "not in the register, and the map shows driveways, a car park or a playground there"
        ok = [q for q in ok if "no" not in q]
    return dict(back=[q for q in ok if not q["live"]], recut=[q for q in ok if q["live"] and q.get("old")], out=[q for q in A if "no" in q])
if __name__ == "__main__":
    a = sys.argv[1:]; o = {}; ids = []
    while a:
        k = a.pop(0)
        if k in ("--real", "--uncut"): o[k] = 1
        elif k in ("--out", "--stage", "--publish"): o[k] = a.pop(0)
        else: ids.append(k)
    p = plan(ids, "--real" in o, "--uncut" in o); f = o.get("--out") or f"/tmp/restore_{os.getpid()}.json"; json.dump(p, open(f, "w"), ensure_ascii=False); c = collections.Counter(q["no"] for q in p["out"])
    print("put back", len(p["back"]), "of them cut", sum("old" in q for q in p["back"]), "on the edge, uncut", sum("uncut" in q for q in p["back"]), "| in the city, cut", len(p["recut"]), "| left out", dict(c))
    if "--stage" in o: F.stage(f, o["--stage"])
    if "--publish" in o: F.publish(o["--stage"], o["--publish"], [])
