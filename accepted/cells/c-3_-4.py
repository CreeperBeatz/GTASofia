"""Cell c-3_-4: the big-lot villa street Иван Багрянов and its service lanes, north into the
construction scrub that reaches the Boyana swamp (Gardova glava east).

House after house of the 1990s-2000s on half an acre or more - some plastered, one in bare
brick - with long drives, lawns and deep back yards; two service lanes and three farm tracks
where the asphalt stops. What the generic modules leave empty here: worn paths from the
front doors to the lane, gravel drives from the lane to the sheds, front flower beds,
clothes lines in the back yards, and a bench and a bin where the villa street ends at the
tracks towards the scrub.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W, PATH_DZ = 1.3, .10          # worn footpath: width, height above the terrain
DRIVE_W, DRIVE_DZ = 3.2, .07        # gravel drive to a shed / garage
POLE_H = 2.3                        # clothes-line poles
UTIL = ("garage", "carport", "shed")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .02}


def _strip(a, b, w):
    """Rectangle polygon from a to b, w metres wide."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 1e-6: return None
    n = np.array([-d[1], d[0]]) / L * w / 2
    return Polygon([a - n, b - n, b + n, a + n])


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, p): return k
    return None


def _road_lines(cell):
    """[(LineString, record)] of every non-tunnel road that passes within 80 m of the cell."""
    cb = cell_box(cell).buffer(80)
    out = []
    for r in D.roads:
        pts = [p[:2] for p in r["pts"]]
        if len(pts) < 2 or r.get("tunnel") or r.get("bridge"): continue
        L = LineString(pts)
        if L.intersects(cb): out.append((L, r))
    return out


def _fronts(cell, roads):
    """(building, street-facing edge, nearest road line, road width) for the small buildings
    that face a street."""
    out = []
    for b in D.in_cell("buildings", cell):
        if b.kind in ("industrial", "office", "retail", "commercial"): continue
        if (b.area or 0) > 430 or (b.levels or 0) > 4: continue
        E = [e for e in (b.edges or []) if e.get("road") and e.get("party", 0) <= .5 and e.get("len", 0) >= 1.2]
        if not E: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        p = np.asarray(b.ring[e["i"]], float)
        L, rec = min(roads, key=lambda t: t[0].distance(Point(p)))
        out.append((b, e, L, rec.get("width") or 6.0))
    return out


def _hs(cell):
    """building footprints shrunk 30 cm - nothing may stand inside them"""
    near = cell_box(cell).buffer(30)
    return [Polygon(b.ring).buffer(-.3) for b in D.buildings if Polygon(b.ring).intersects(near)]


def build(cell, m, lod):
    if lod > 0: return                              # paths and lines are close-up detail
    cb = cell_box(cell)
    sf = surfaces(cell)
    fronts = _fronts(cell, _road_lines(cell))
    own = {b.id: Polygon(b.ring).buffer(.4) for b in D.in_cell("buildings", cell)
           if b.kind not in UTIL}
    others = list(own.values())
    for o in others: shapely.prepare(o)

    # ---- front paths and gravel drives
    for b, e, L, w_road in fronts:
        r = rng(b.id, "door")
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        d = p + (q - p) * (.38 + .24 * r.random())               # the front door
        n = np.asarray(e["normal"], float)
        s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
        t1 = float(np.hypot(*(d - rp))) - w_road / 2 - .35       # stop at the asphalt edge
        is_util = b.kind in UTIL
        w, dz, mat, tmin = (DRIVE_W, DRIVE_DZ, "gravel", .8) if is_util else (PATH_W, PATH_DZ, "paving", 1.2)
        if t1 < tmin or t1 > 18: continue                # nobody walks a 30 m strip of paving
        g = _strip(d + n * .25, d + n * t1, w).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(o is not own.get(b.id) and o.intersects(g) for o in others): continue
        m.drape(mat, g, dz, 2)

    # ---- front flower beds beside some doors, clothes lines in the back yards
    villas = [(b, e, L) for b, e, L, _ in fronts if b.kind in ("house", "yes") and (b.area or 0) < 350]
    inner = cb.buffer(-3)
    for b, e, L in villas:
        r = rng(b.id, "garden")
        if r.random() > .5: continue
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        d = p + (q - p) * (.38 + .24 * rng(b.id, "door").random())
        n = np.asarray(e["normal"], float)
        t = np.array([-n[1], n[0]])
        c = d + n * 1.7 + t * (2.0 + r.random() * 2.5) * (1 if r.random() < .5 else -1)
        g = _strip(c - t * 1.3, c + t * 1.3, 1.6)
        if g is None or not inner.contains(g): continue
        if _cls(sf, *c) in ("carriageway", "pavement", "parking", "path_paved", "water", "building"): continue
        if any(o is not own.get(b.id) and o.intersects(g) for o in others): continue
        m.drape("soil", g, .09, 2, "#8a7a62")
    for b, e, L in villas:
        r = rng(b.id, "line")
        if r.random() > .45: continue
        c0 = np.asarray(b.centre, float)
        rp = np.array(L.interpolate(L.project(Point(c0))).coords[0])
        dirv = c0 - rp; dn = float(np.hypot(*dirv))
        if dn < 1e-6: continue
        c = c0 + dirv / dn * (max(b.box) / 2 + 4.0 + r.random() * 3)   # back yard, away from the street
        if not cb.buffer(-5).contains(Point(c).buffer(3.2)): continue
        if any(o is not own.get(b.id) and o.distance(Point(c)) < 2.0 for o in others): continue
        t = np.array([-dirv[1], dirv[0]]) / dn
        spots = [c + t * s * 2.4 for s in (-1, 1)]
        hs = _hs(cell)
        if any(R.in_lane(p[0], p[1], 1.0) or any(h.contains(Point(p)) for h in hs) for p in spots): continue
        for p in spots:                                      # two wooden poles
            zb = ground(p[0], p[1]); top = zb + POLE_H; a = .05
            for (u0, v0), (u1, v1) in (((-a, -a), (a, -a)), ((a, -a), (a, a)), ((a, a), (-a, a)), ((-a, a), (-a, -a))):
                m.quad("wood", (p[0] + u0, p[1] + v0, zb), (p[0] + u1, p[1] + v1, zb),
                       (p[0] + u1, p[1] + v1, top), (p[0] + u0, p[1] + v0, top))
        A, B = spots                                        # two clothes lines
        for h in (2.18, 1.72):
            za, zb2 = ground(A[0], A[1]) + h, ground(B[0], B[1]) + h
            nn = np.array([t[1], -t[0]]) * .012
            m.quad("metal_dark", (A[0] - nn[0], A[1] - nn[1], za), (B[0] - nn[0], B[1] - nn[1], zb2),
                   (B[0] + nn[0], B[1] + nn[1], zb2 + .03), (A[0] + nn[0], A[1] + nn[1], za + .03))
            m.quad("metal_dark", (B[0] - nn[0], B[1] - nn[1], zb2), (A[0] - nn[0], A[1] - nn[1], za),
                   (A[0] + nn[0], A[1] + nn[1], za + .03), (B[0] + nn[0], B[1] + nn[1], zb2 + .03))


def place(cell):
    """A bench and a bin where the villa street dies into the tracks and the scrub."""
    S = surfaces(cell)
    cb = cell_box(cell).buffer(-6)
    hs = _hs(cell)
    roads = _road_lines(cell)

    def ok(x, y):
        if not cb.contains(Point(x, y)) or R.in_lane(x, y, .3): return False
        p = Point(x, y)
        return not any(h.contains(p) for h in hs)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(S, x, y), .02)

    # where the service lane stops at the northern tracks
    tracks = [(L, rec) for L, rec in roads if rec.get("kind") == "track"]
    servs = [(L, rec) for L, rec in roads if rec.get("kind") == "service"]
    if tracks and servs:
        L, rec = min(servs, key=lambda t: t[0].distance(Point(-2337, -2270)))
        s = L.project(Point(-2337, -2270))
        end = np.array(L.interpolate(s).coords[0])
        v = np.array([-1.0, 1.0]); v /= np.hypot(*v)          # towards the north-west, off the lane
        p = end + v * 3.0
        if ok(*p):
            rp = np.array(L.interpolate(L.project(Point(p))).coords[0])
            yield "furniture/bench", p[0], p[1], z(*p), math.degrees(math.atan2(rp[1] - p[1], rp[0] - p[0])), 1.0
            q = p + np.array([2.0, .5])
            if ok(*q):
                yield "furniture/bin_steel", q[0], q[1], z(*q), 0.0, 1.0
    # bin by the biggest villa's gate, on Иван Багрянов
    b = D.by_id.get("w174497834")
    if b:
        e = b.main_edge()
        ring = b.ring; i = e["i"]
        p2, q2 = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        n = np.asarray(e["normal"], float)
        c = (p2 + q2) / 2 + n * 2.2
        if ok(*c):
            yield "furniture/bin_steel", c[0], c[1], z(*c), 0.0, 1.0