"""Cell c21_18 (Centre / Triaditsa: the Palace-of-Justice quarter between
bul. Dondukov, the Knyaz Boris I tram loop, Pozitano and Stamboliyski).

Dense central Sofia: the Palace of Justice (landmark) on the south-west corner,
seven-floor 1930s-50s office and apartment blocks around two block courtyards,
a service yard with a parking lot by the tram loop, the Pozitano 20 (former
BSP HQ) long block with its statue nook. Hand-made details:
  - worn concrete front paths from the kerb to the house doors;
  - two worn courtyard paths: one from the Pozitano kerb to the statue nook,
    one from the service-road end through the back court;
  - clothes lines in the big block yards;
  - iron benches on the pavement by the Samuil memorial and under the north
    courtyard tree, a wooden bench in the statue nook and in the east court,
    a steel bin by the tram stop, a bike rack by the parking entrance.
Sizes in metres, everything follows the terrain.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.build import arch_of
import ground.barriers as GB

# ---- worn front paths
PATH_W = 1.2
PATH_DZ = 0.15                      # above the 0.13 m pavement (2 cm clear, no fight);
                                    # still below the 0.2 m lane-check threshold
COURT_DZ = 0.11                     # courtyard paths over grass at 0.06
PATH_COLS = ("#b4afa4", "#aca79c", "#bcb7ab")
MAX_RAY = 30.0

# ---- worn courtyard paths in the big west court (Pozitano 20 block)
COURT_PATHS = (
    ((2406.0, 2090.0), (2416.0, 2090.8), (2424.0, 2091.6), (2432.0, 2092.0)),  # kerb -> statue nook
    ((2428.0, 2123.0), (2420.0, 2124.6), (2410.0, 2127.0)),                     # service-road end -> back court
)

# ---- clothes lines
LINE_H = 2.15
LINE_SAG = 0.16
CLOTH_COLS = ("#b9c4cc", "#c9b8a8", "#8fa3b0", "#c4c0b2", "#a8b5a0", "#d0c9bc", "#7e8ea0", "#b0a494")

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _coords(g):
    """First coordinate point of every part of any intersection result."""
    if g is None or g.is_empty: return []
    t = g.geom_type
    if t == "GeometryCollection": return [c for q in g.geoms for c in _coords(q)]
    if t.startswith("Multi"): return [c for q in g.geoms for c in _coords(q)]
    if t == "Point": return [g]
    if t == "LineString": return [Point(g.coords[0])]
    if t == "Polygon": return [Point(g.exterior.coords[0])]
    return []


def _front_paths(cell, m, lod, kinds=("house", "brick")):
    """One worn path per front door: from the kerb (or the pavement edge) to the wall."""
    sf = surfaces(cell)
    pav = sf.get("pavement")
    if pav is None or pav.is_empty: return
    bx = cell_box(cell).buffer(2.0)
    cw = sf.get("carriageway")
    blds = D.in_cell("buildings", cell)
    for b in blds:
        if arch_of(b) not in kinds: continue
        r = rng(b["id"], "front")
        es = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 22 and e["len"] >= 3.0]
        if not es: continue
        e = min(es, key=lambda e: e["road_dist"])
        ring = b["ring"]; i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        M = np.array([(p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0])
        n = np.array(e["normal"], float)
        ln = np.linalg.norm(n)
        if ln < 1e-9: continue
        n = n / ln
        cen = np.array(Polygon(ring).centroid.coords[0])
        if float(np.dot(n, M - cen)) < 0: n = -n
        L = LineString([tuple(M), tuple(M + n * MAX_RAY)]).intersection(bx)
        if L.is_empty or L.length < 3.0: continue
        t_end = None
        ts = [L.project(c) for c in _coords(L.intersection(pav))]
        if ts: t_end = min(ts)
        if cw is not None:                     # path stops at the kerb
            ts = [t for t in (L.project(c) for c in _coords(L.intersection(cw))) if t > 1.0]
            if ts: t_end = min(t_end, min(ts)) if t_end is not None else min(ts)
        for o in blds:                         # and never through a neighbour
            if o["id"] == b["id"]: continue
            ts = [t for t in (L.project(c) for c in _coords(L.intersection(Polygon(o["ring"])))) if t > 0.5]
            if ts:
                t = min(ts)
                t_end = t if t_end is None else min(t_end, t)
        if t_end is None or t_end < 2.2: continue
        S = M + n * t_end
        u = np.array([-n[1], n[0]]) * (PATH_W / 2.0)
        ring_p = [tuple(S + u), tuple(M + u), tuple(M - u), tuple(S - u)]
        a = sum(ring_p[k][0] * ring_p[(k + 1) % 4][1] - ring_p[(k + 1) % 4][0] * ring_p[k][1] for k in range(4))
        if a < 0: ring_p.reverse()
        m.drape("paving", Polygon(ring_p), PATH_DZ, 2, r.choice(PATH_COLS))


def _court_paths(cell, m, lod):
    """The two hand-drawn courtyard paths, clipped to the yard surface."""
    if lod: return
    sf = surfaces(cell)
    yards = [p for p in _polys(sf.get("yard")) if p.area > 300]
    if not yards: return
    r = rng(cell, "courtpath")
    for pts in COURT_PATHS:
        strip = LineString(pts).buffer(PATH_W / 2.0, cap_style=2, join_style=2)
        for yd in yards:
            g = strip.intersection(yd)
            for part in _polys(g):
                if part.area < 4.0: continue
                m.drape("paving", part, COURT_DZ, 2, r.choice(PATH_COLS))


def _clotheslines(cell, m, lod):
    """A clothes line or two in the big block yards."""
    if lod: return
    sf = surfaces(cell)
    yards = [p for p in _polys(sf.get("yard")) if p.area > 300]
    blds = [Polygon(b["ring"]).buffer(0.8) for b in D.in_cell("buildings", cell)]
    r = rng(cell, "lines")
    for yd in yards:
        if r.random() < 0.3: continue
        c = yd.centroid
        best = None
        for da in (0.0, 0.35, -0.35, 0.7, -0.7, 1.1, -1.1):
            a = r.uniform(0, math.pi) + da
            u = np.array((math.cos(a), math.sin(a)))
            ts = np.arange(-20, 20.01, 0.5)
            ok = [yd.contains(Point(c.x + u[0] * t, c.y + u[1] * t))
                  and not any(p.contains(Point(c.x + u[0] * t, c.y + u[1] * t)) for p in blds)
                  and not R.in_lane(c.x + u[0] * t, c.y + u[1] * t, 0.2) for t in ts]
            # longest contiguous valid run
            k = 0
            while k < len(ts):
                if not ok[k]: k += 1; continue
                j = k
                while j + 1 < len(ts) and ok[j + 1]: j += 1
                if best is None or (ts[j] - ts[k]) > best[0]:
                    best = (ts[j] - ts[k], ts[k], ts[j], a)
                k = j + 1
        if best is None or best[0] < 7.0: continue
        length, t0, t1, a = best
        A = np.array((c.x + math.cos(a) * t0, c.y + math.sin(a) * t0))
        B = np.array((c.x + math.cos(a) * t1, c.y + math.sin(a) * t1))
        za, zb = ground(*A), ground(*B)
        for (P, zz) in ((A, za), (B, zb), ((A + B) / 2 if length > 9 else None, 0)):
            if P is None: continue
            GB._post(m, "wood", P[0], P[1], zz - 0.1, LINE_H + 0.1, 0.09, "#8b765e")
        # the wire: 6 segments with a shallow sag
        pts = []
        for k in range(7):
            t = k / 6.0
            P = A + (B - A) * t
            zz = za + (zb - za) * t + LINE_H - LINE_SAG * math.sin(math.pi * t)
            pts.append((P[0], P[1], zz))
        m.tube("metal_dark", pts, 0.014, sides=4, color="#3c4043")
        # washing
        n = max(2, min(5, int(length / 2.6)))
        for _ in range(n):
            t = r.uniform(0.12, 0.88)
            k = t * 6
            i0 = min(int(k), 5); f = k - i0
            p0 = np.array(pts[i0][:2]) + (np.array(pts[i0 + 1][:2]) - np.array(pts[i0][:2])) * f
            zline = pts[i0][2] + (pts[i0 + 1][2] - pts[i0][2]) * f
            ang = r.uniform(0, math.pi)
            u = np.array((math.cos(ang), math.sin(ang))) * 0.24
            drop = r.uniform(0.55, 0.75)
            col = r.choice(CLOTH_COLS)
            a3 = (p0[0] - u[0], p0[1] - u[1], zline)
            b3 = (p0[0] + u[0], p0[1] + u[1], zline)
            c3 = (b3[0] + u[0] * 0.25, b3[1] + u[1] * 0.25, zline - drop)
            d3 = (a3[0] + u[0] * 0.25, a3[1] + u[1] * 0.25, zline - drop)
            GB._ds(m, "fabric", a3, b3, c3, d3, col)


def build(cell, m, lod):
    if lod: return
    _front_paths(cell, m, lod)
    _court_paths(cell, m, lod)
    _clotheslines(cell, m, lod)


def place(cell):
    """Benches where people actually sit here: on the pavement by the Samuil
    memorial and under the north-court tree, in the statue nook and the east
    court; a steel bin by the tram stop; a bike rack by the parking entrance."""
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]).buffer(0.3) for b in D.in_cell("buildings", cell)]

    def cls(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and not g.is_empty and shapely.covers(g, pt): return k
        return None

    def ok(x, y, allow):
        if R.in_lane(x, y, 0.2): return False
        if any(p.contains(Point(x, y)) for p in blds): return False
        return cls(x, y) in allow

    def road_face(x, y):
        best, bd = None, 1e18
        for rr in D.in_cell("roads", cell):
            g = shapely.LineString(rr["pts"])
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd: bd, best = d, (q.x, q.y)
        if best is None: return 0.0
        return math.degrees(math.atan2(best[1] - y, best[0] - x))

    def face(x, y, tx, ty):
        """Bench facing a target point (the statue / the memorial)."""
        return math.degrees(math.atan2(ty - y, tx - x))

    out = []

    def add(name, x, y, allow, rot=None):
        c = cls(x, y)
        if c not in allow or not ok(x, y, allow): return
        z = float(ground(x, y)) + _DZ.get(c, 0.0)
        out.append((name, x, y, z, rot if rot is not None else road_face(x, y), 1.0))

    # statue nook under the Pozitano 20 wall, bench facing the artwork
    add("furniture/bench", 2426.0, 2089.0, ("yard",), face(2426.0, 2089.0, 2424.1, 2092.2))
    # east court (Lavelle side), seat facing into the court
    add("furniture/bench", 2507.0, 2134.0, ("yard",), face(2507.0, 2134.0, 2500.0, 2140.0))
    # pavement by the Samuil memorial
    add("furniture/bench_iron", 2403.0, 2179.0, ("pavement",), face(2403.0, 2179.0, 2405.5, 2175.9))
    # north strip, under the courtyard tree
    add("furniture/bench_iron", 2440.0, 2182.0, ("yard",), face(2440.0, 2182.0, 2437.5, 2182.1))
    # steel bin by the tram stop
    add("furniture/bin_steel", 2486.0, 2053.0, ("yard",))
    # bike rack on the pavement by the parking entrance
    add("furniture/bike_rack", 2518.0, 2036.0, ("pavement",))
    return out