"""c-8_-7 Stamen Pantchev / Dimitrov Majstora / Sekvoyai lanes of the villa quarter.
Densest of the three cells: 1960-70s semidetached pairs, 1990s two-storey houses,
a row of garages at the west edge, an industrial unit and two apartment blocks.
What the generic modules leave empty: driveways and worn paths from the lanes to the
front doors, landings at the office and the shops, a transformer hut by the industrial
unit, a waste corner by the garages, a bench by the semidetached pair, clothes lines,
shrubs in the gardens."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, cell_box, surfaces
from ks import roads as R
from ks.build import arch_of

BOX = cell_box("c-8_-7")
NEIGH = ["c-8_-7", "c-7_-7", "c-9_-7", "c-8_-6", "c-7_-6", "c-8_-8", "c-9_-8", "c-7_-8"]


def _roads(cell):
    out = []
    for c in NEIGH:
        try:
            rs = D.in_cell("roads", c)
        except Exception:
            rs = []
        for r in rs:
            if r.get("kind") in ("footway", "steps", "cycleway") or r.get("tunnel") or r.get("bridge"):
                continue
            ln = LineString([p[:2] for p in r["pts"]])
            if ln.distance(BOX) < 90:
                out.append((ln, float(r.get("width") or 6.0)))
    return out


def _drape(m, mat, poly, dz, step=2.0):
    if poly.is_empty or poly.area < 0.5:
        return
    if not BOX.buffer(-0.8).contains(poly):
        return
    m.drape(mat, poly, dz, step)


def _free(poly, cell):
    """clip a strip so that no vertex ends up inside a building"""
    if poly is None:
        return None
    for bb in D.in_cell("buildings", cell):
        g = Polygon(bb["ring"])
        if poly.distance(g) < 3:
            poly = poly.difference(g)
    return poly


def _strip(m, mat, a, b, w, dz):
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 0.6:
        return
    d /= L; n = np.array([-d[1], d[0]]) * (w / 2)
    return Polygon([a - n, b - n, b + n, a + n])


def _fence_segs(cell):
    """the low garden fences the barriers module builds, so paths/driveways do not cross them"""
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None:
        return []
    pb = pav.buffer(0.9)
    segs = []
    for y in (yards.geoms if yards.geom_type == "MultiPolygon" else [yards]):
        if y.geom_type != "Polygon" or y.area < 60:
            continue
        for bl in (y.boundary.geoms if y.boundary.geom_type == "MultiLineString" else [y.boundary]):
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    segs.append(LineString([p, q]))
    return segs


def _door(b):
    """(point, outward normal) of the front door, same rule as arch/house"""
    ring = b["ring"]
    cands = [ed["edge"] for ed in (b.get("entrances") or [])]
    me = b.main_edge()
    if me is not None:
        cands.append(me["i"])
    for i in cands:
        if i is None or i >= len(b["edges"]):
            continue
        e = b["edges"][i]
        if e.get("party", 0) > 0.5:
            continue
        p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
        d = q - p; L = float(np.hypot(*d))
        if L < 3.0:
            continue
        d /= L; n = np.array([d[1], -d[0]])
        narea = max(1, round(L / (3.4 + .8 * min(1, max(0, (Polygon(ring).area - 160) / 120)))))
        if narea < 3:
            continue
        s = L / narea; u = (narea // 2) * s + (s - 1.0) / 2 + .5
        return p + d * u + n * .35, n
    return None


def _near(roads, pt, maxd):
    best = None
    for ln, w in roads:
        d = ln.distance(Point(pt))
        if d < maxd and (best is None or d < best[0]):
            best = (d, ln, w)
    return best


def _path(m, b, roads, segs, r):
    dm = _door(b)
    if dm is None:
        return
    dp, _ = dm
    near = _near(roads, dp, 45)
    if near is None:
        return
    _, ln, w = near
    c = ln.interpolate(ln.project(Point(dp)))
    v = dp - np.array([c.x, c.y]); L = float(np.hypot(*v))
    if L < 3 or L > 55:
        return
    v /= L
    a = np.array([c.x, c.y]) + v * (w / 2 + 1.4)
    if LineString([a, dp]).intersection(Polygon(b["ring"])).length > 2.0:
        return  # the lane is on the far side of the house: no straight worn path
    mat = "gravel" if r.random() < .6 else "soil"
    poly = _free(_strip(m, mat, a, dp, 1.2, 0.08), "c-8_-7")
    poly = None if poly is None else poly.intersection(BOX.buffer(-0.6))
    if poly is None or poly.is_empty:
        return
    for s in segs:
        if poly.intersection(s).length > 0.2:
            return
    _drape(m, mat, poly, 0.08)


def _driveway(m, b, roads, segs, r):
    poly = Polygon(b["ring"])
    near = _near(roads, np.array(poly.centroid.coords[0]), 45)
    if near is None:
        return
    d, ln, w = near
    gap = d - w / 2
    if not (4.0 < gap < 30.0):
        return
    c = ln.interpolate(ln.project(poly.centroid))
    p = np.array([c.x, c.y])
    # prefer a garage / shed in the same plot
    end = None
    for u in D.in_cell("buildings", "c-8_-7"):
        if arch_of(u) != "utility":
            continue
        up = Polygon(u["ring"])
        if up.distance(poly) < 30:
            uc = np.array(up.exterior.interpolate(up.exterior.project(Point(p))).coords[0])
            if end is None or np.linalg.norm(uc - p) < np.linalg.norm(end - p):
                end = uc
    if end is None and r.random() < 0.5 and gap < 20:
        q = poly.exterior.interpolate(poly.exterior.project(Point(p)))
        end = np.array([q.x, q.y])
    if end is None:
        return
    v = end - p; L = float(np.hypot(*v))
    if L < 2:
        return
    v /= L
    a = p + v * (w / 2 + 1.2)
    e = end - v * .3
    mat = "paving" if r.random() < .6 else "gravel"
    poly_s = _free(_strip(m, mat, a, e, 2.4, 0.13), "c-8_-7")
    poly_s = None if poly_s is None else poly_s.intersection(BOX.buffer(-0.6))
    if poly_s is None or poly_s.is_empty:
        return
    for s in segs:
        if poly_s.intersection(s).length > 0.2:
            return
    _drape(m, mat, poly_s, 0.13)


def _apron(m, b, roads, segs):
    """paved landing in front of the entrance of a non-house building"""
    try:
        e = b.main_edge()
    except Exception:
        return
    if e.get("party", 0) > 0.5:
        return
    i = e["i"]; Rg = b["ring"]
    a = np.asarray(Rg[i], float); bq = np.asarray(Rg[(i + 1) % len(Rg)], float)
    mid = (a + bq) / 2
    n = np.asarray(e["normal"], float); n = n / (np.hypot(*n) or 1)
    if np.dot(n, mid - np.asarray(b["centre"], float)) < 0:
        n = -n
    near = _near(roads, mid, 40)
    if near is None:
        return
    _, ln, w = near
    gap = float(ln.distance(Point(mid))) - w / 2
    if not (1.2 < gap < 22.0):
        return
    L = min(gap - 0.9, 5.0)
    t = np.array([-n[1], n[0]]) * 1.9
    a2 = mid + n * 0.35; b2 = mid + n * (0.35 + L)
    poly = _free(Polygon([a2 - t, b2 - t, b2 + t, a2 + t]), "c-8_-7")
    if poly is not None and not poly.is_empty:
        _drape(m, "paving", poly, 0.13)
    # deep plot: a worn path from the lane to the landing
    if gap - 0.9 > L + 1.0:
        cc = ln.interpolate(ln.project(Point(mid)))
        c0 = np.array([cc.x, cc.y])
        u = b2 - c0; L2 = float(np.hypot(*u))
        if L2 > 2:
            u /= L2
            a3 = c0 + u * (w / 2 + 1.4)
            strip = _free(_strip(m, "gravel", a3, b2, 1.2, 0.08), "c-8_-7")
            strip = None if strip is None else strip.intersection(BOX.buffer(-0.6))
            if strip is not None and not strip.is_empty:
                if not any(strip.intersection(sg).length > 0.2 for sg in segs):
                    _drape(m, "gravel", strip, 0.08)


def _hut(m, x, y, ang, r):
    """transformer hut (CHEZ / EVN box) on its little concrete pad"""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + .06), (1.9, 1.4, .12), ang)
    m.box("metal", (x, y, z + .95), (1.5, 1.0, 1.7), ang, "#8b9499")
    d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    n = np.array([-d[1], d[0]])
    for s in (-.28, .28):
        c = np.array([x, y]) + d * .76 + n * s * 0
        m.quad("metal_dark", (c[0] - n[0] * .01, c[1] - n[1] * .01, z + .15), (c[0] + n[0] * .01, c[1] + n[1] * .01, z + .15),
               (c[0] + n[0] * .01, c[1] + n[1] * .01, z + 1.6), (c[0] - n[0] * .01, c[1] - n[1] * .01, z + 1.6), "#5d666c")
    m.box("metal_dark", (x + n[0] * .52, y + n[1] * .52, z + 1.85), (1.5, .06, .12), ang, "#aa3333")


def _clothes(m, a, b):
    za = float(ground(*a)) + 1.75; zb = float(ground(*b)) + 1.75
    m.box("metal_dark", (a[0], a[1], za - .85), (.06, .06, 1.7), bottom=False)
    m.box("metal_dark", (b[0], b[1], zb - .85), (.06, .06, 1.7), bottom=False)
    m.quad("metal_dark", (a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb - .03), (a[0], a[1], za - .03))


def build(cell, m, lod):
    if lod:
        return
    roads = _roads(cell)
    segs = _fence_segs(cell)
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    for b in houses:
        r = rng(b["id"], "yard")
        _driveway(m, b, roads, segs, r)
        _path(m, b, roads, segs, r)
    for b in D.in_cell("buildings", cell):
        if arch_of(b) in ("office", "retail", "modern", "brick"):
            _apron(m, b, roads, segs)
    # transformer hut by the industrial shed
    for b in D.in_cell("buildings", cell):
        if arch_of(b) != "utility" or b["kind"] not in ("industrial",):
            continue
        r = rng(b["id"], "hut")
        poly = Polygon(b["ring"])
        c = np.array(poly.centroid.coords[0])
        ang = r.uniform(0, 360)
        d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
        q = poly.exterior.interpolate(poly.exterior.project(Point(c + d * 20)))
        x, y = q.x + d[0] * 2.6, q.y + d[1] * 2.6
        if R.in_lane(x, y, .6) or not BOX.buffer(-1.5).contains(Point(x, y)):
            continue
        if any(Polygon(bb["ring"]).buffer(1.2).contains(Point(x, y)) for bb in D.in_cell("buildings", cell)):
            continue
        _hut(m, x, y, ang, r)
    # two clothes lines in the gaps between houses
    def _ok_spot(cell, x, y):
        if R.in_lane(x, y, .5) or not BOX.buffer(-1.5).contains(Point(x, y)):
            return False
        return not any(Polygon(bb["ring"]).buffer(1.0).contains(Point(x, y)) for bb in D.in_cell("buildings", cell))

    gaps = []
    for i, b1 in enumerate(houses):
        for b2 in houses[i + 1:]:
            c1 = np.array(b1["centre"], float); c2 = np.array(b2["centre"], float)
            dd = float(np.linalg.norm(c1 - c2))
            if 11 < dd < 26:
                mid = (c1 + c2) / 2
                v = (c2 - c1) / dd
                n = np.array([-v[1], v[0]]) * 2.2
                if not all(_ok_spot(cell, *p) for p in (mid, c1 + n, c2 + n)):
                    continue
                gaps.append((c1, c2, dd))
    r = rng(cell, "clothes")
    for (c1, c2, dd) in (r.sample(gaps, min(2, len(gaps))) if gaps else []):
        v = (c2 - c1) / dd
        n = np.array([-v[1], v[0]]) * 2.2
        _clothes(m, c1 + n, c2 + n)


def place(cell):
    r = rng(cell, "props")
    gy = lambda x, y, dz=0.06: float(ground(x, y)) + dz
    blds = [Polygon(bb["ring"]) for bb in D.in_cell("buildings", cell)]

    def clear(x, y, m=0.8):
        return (not R.in_lane(x, y, m) and BOX.buffer(-1.5).contains(Point(x, y))
                and not any(g.buffer(m).contains(Point(x, y)) for g in blds))

    # waste corner by the garages at the south-west corner of the cell
    for x, y in ((-3391.0, -2993.0), (-3388.5, -2995.5)):
        if clear(x, y, .8):
            yield "furniture/container", x, y, gy(x, y, .02), r.uniform(0, 360), 1.0
    for x, y in ((-3393.5, -2990.0), (-3389.0, -2989.5)):
        if clear(x, y, .5):
            yield "furniture/bin_steel", x, y, gy(x, y), r.uniform(0, 360), 1.0
    # two cars parked nose-in by the garages
    for x, y in ((-3392.0, -2984.0), (-3388.5, -2986.0)):
        if clear(x, y, .4):
            yield r.choice(["vehicles/hatch", "vehicles/logan", "vehicles/saloon", "vehicles/merc"]), x, y, gy(x, y, .02), 250.0 + r.uniform(-8, 8), 1.0
    # bench for the semidetached pair on Majstora 13, on their entrance side
    pair = D.by_id["w1458060913"]
    bx, by, bang = -3236.0, -2978.0, 180.0
    try:
        e = pair.main_edge()
        if e.get("party", 0) <= 0.5:
            Rg = pair["ring"]; i = e["i"]
            a = np.asarray(Rg[i], float); bq = np.asarray(Rg[(i + 1) % len(Rg)], float)
            mid = (a + bq) / 2
            n = np.asarray(e["normal"], float); n = n / (np.hypot(*n) or 1)
            if np.dot(n, mid - np.asarray(pair["centre"], float)) < 0:
                n = -n
            bx, by = mid + n * 4.0
            bang = math.degrees(math.atan2(n[0], -n[1]))
    except Exception:
        pass
    if clear(bx, by, .6):
        yield "furniture/bench_iron", bx, by, gy(bx, by), bang, 1.0
    # shrubs in the gardens, at the corners of the houses
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    for b in houses:
        rr = rng(b["id"], "shrub")
        ring = b["ring"]; i = rr.randrange(len(ring))
        p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
        c = np.array(b["centre"], float)
        n = (p + q) / 2 - c; n = n / (np.hypot(*n) or 1)
        x, y = (p + q) / 2 + n * rr.uniform(1.6, 3.2)
        if R.in_lane(x, y, .6) or not BOX.buffer(-1.2).contains(Point(x, y)):
            continue
        if any(Polygon(bb["ring"]).buffer(.6).contains(Point(x, y)) for bb in D.in_cell("buildings", cell)):
            continue
        yield rr.choice(["trees/shrub", "trees/shrub_b"]), x, y, gy(x, y), rr.uniform(0, 360), rr.uniform(.8, 1.4)