"""Cell c19_22 (Centre / Vazrazhdane: the auto-parts and small-shop quarter
between Otec Paisii, Tsar Simeon, Ekzarh Antim I and Strandzha).

A pre-war 1-3 floor shop-and-house row on Tsar Simeon / Otec Paisii / Strandzha,
2000s infill blocks around two big block yards, five 8-floor blocks on Antim and
Paisii, garage rows, a two-storey construction frame on Paisii 79-81 and an
abandoned nine-floor frame in the west yard. Hand-made details:
  - worn concrete front paths from the kerb to the house doors;
  - a worn courtyard path from the Antim side along the garage row to the trees;
  - a sheet-metal hoarding with a gate on the Paisii side around the bare
    construction plot (the frame stands right on the plot line), a site
    container and two material heaps inside;
  - clothes lines in the block yards;
  - benches by the courtyard trees, a picnic table under them, bike racks by the
    Tsar Simeon shop frontage and the courtyard gate, trash bags by the garages.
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
PATH_DZ = 0.11                      # below the 0.2 m check threshold on purpose
PATH_COLS = ("#b4afa4", "#aca79c", "#bcb7ab")
MAX_RAY = 30.0

# ---- worn courtyard path: Antim side, along the garage row, round its north
# end, past the two courtyard trees, up to the house at Paisii 88
COURT_PATH = ((2128.0, 2836.0), (2131.0, 2852.0), (2134.0, 2868.0), (2136.5, 2884.0),
              (2132.0, 2893.0), (2125.0, 2899.0), (2121.5, 2905.0), (2120.5, 2918.0),
              (2119.5, 2932.0))

# ---- construction hoarding
HOARD_H = 2.5                       # above the sidewalk-edge garden wall the ground
                                    # module builds, so the site reads as a site
HOARD_COL = "#6b767e"               # faded blue-grey sheet
HOARD_POST = "#494f55"
GATE_W = 3.4

# ---- clothes lines
LINE_H = 2.15
LINE_SAG = 0.16
CLOTH_COLS = ("#b9c4cc", "#c9b8a8", "#8fa3b0", "#c4c0b2", "#a8b5a0", "#d0c9bc", "#7e8ea0", "#b0a494")

# ---- site container and heaps inside the hoarded plot
CONT_XY = (2053.0, 2886.0)
HEAPS = ((2056.5, 2905.5, 1.4, 1.0, "#b7a98f"), (2057.0, 2879.0, 1.2, 0.8, "#8f8a80"))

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


def _at(P, s, sv):
    """Point on the open polyline P (np array) at arc length sv, s = cumsum."""
    i = int(np.searchsorted(s, sv, "right")) - 1
    i = min(max(i, 0), len(P) - 2)
    t = (sv - s[i]) / max(1e-9, s[i + 1] - s[i])
    return P[i] + (P[i + 1] - P[i]) * t


def _hoarding(cell, m, lod):
    """Sheet-metal hoarding on the bare-plot line around the construction frame.
    The plot outline runs along some neighbours, so only the clear stretches get
    fenced; gate towards Otec Paisii, a site container and two material heaps
    inside."""
    sf = surfaces(cell)
    bare = sf.get("bare")
    if bare is None or bare.is_empty: return
    parts = _polys(bare)
    plot = max(parts, key=lambda p: p.area)
    if plot.area < 200: return
    r = rng(cell, "hoarding")
    ring = list(plot.exterior.coords)
    if ring[0] != ring[-1]: ring = ring + [ring[0]]
    P = GB._resample(ring, 2.5)
    # the plot outline runs along/over a few neighbours' walls: fence only the
    # stretches that are clear of buildings (checker: nothing inside a building)
    near = [Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(plot.buffer(3))]
    blocked = shapely.union_all(near) if near else None
    ok = [True] * (len(P) - 1)
    if blocked is not None:
        ok = [not (blocked.covers(Point(P[k, 0], P[k, 1])) or blocked.covers(Point(P[k + 1, 0], P[k + 1, 1])))
              for k in range(len(P) - 1)]
    runs, cur = [], []
    for k in range(len(P) - 1):                       # group clear edges into runs
        if ok[k]:
            if not cur: cur = [tuple(P[k])]
            cur.append(tuple(P[k + 1]))
        elif cur:
            runs.append(cur); cur = []
    if cur and runs and ok[0]: runs[0] = cur + runs[0]  # join across the ring start
    elif cur: runs.append(cur)
    # gate on the side nearest a road
    cen = plot.centroid
    roads = [shapely.LineString(rr["pts"]) for rr in D.in_cell("roads", cell)]
    gpos, best = None, 1e9
    for g in roads:
        q = nearest_points(Point(cen.x, cen.y), g)[1]
        d = math.dist((cen.x, cen.y), (q.x, q.y))
        if d < best:
            best = d; gpos = (q.x, q.y)
    if gpos is not None and best >= 60: gpos = None
    for run in runs:
        Q = np.asarray(run)
        if len(Q) < 2: continue
        dd = np.hypot(*np.diff(Q, axis=0).T)
        s = np.r_[0, np.cumsum(dd)]
        if s[-1] < 2.5: continue
        pieces, gmid, gang = [Q], None, 0.0
        if gpos is not None:
            ln = LineString([tuple(p) for p in Q])
            gp = Point(gpos[0], gpos[1])
            if ln.distance(gp) < 9.0:
                sv = float(ln.project(gp))
                if GATE_W / 2 + 1.2 < sv < s[-1] - GATE_W / 2 - 1.2:
                    sa, sb = sv - GATE_W / 2, sv + GATE_W / 2
                    ia = int(np.searchsorted(s, sa, "right"))
                    ib = int(np.searchsorted(s, sb, "right"))
                    left = [tuple(p) for p in Q[:ia]] + [tuple(_at(Q, s, sa))]
                    right = [tuple(_at(Q, s, sb))] + [tuple(p) for p in Q[ib:]]
                    pieces = [np.asarray(p) for p in (left, right) if len(p) >= 2]
                    e = _at(Q, s, sv + 0.5) - _at(Q, s, sv - 0.5)
                    gang = math.atan2(e[1], e[0])
                    gmid = (float(ln.interpolate(sv).x), float(ln.interpolate(sv).y))
        for Q2 in pieces:
            Z = GB._gz(Q2)
            GB._sheet_fence(m, Q2, Z, HOARD_H, 0, r, HOARD_COL)
            for k in range(len(Q2)):                       # a post every ~2.5 m
                GB._post(m, "metal_dark", Q2[k, 0], Q2[k, 1], Z[k] - 0.1, HOARD_H + 0.18, 0.14, HOARD_POST)
        if gmid is not None and lod == 0:
            GB._gate_leaf(m, gmid[0], gmid[1], ground(*gmid), gang, GATE_W - 0.2, "metal", r, lod)
    if lod: return
    # inside the plot: site container + heaps, only where the ground is clear
    blds = [Polygon(b["ring"]).buffer(0.3) for b in D.in_cell("buildings", cell)]
    def free(x, y):
        return (plot.contains(Point(x, y)) and not any(p.contains(Point(x, y)) for p in blds)
                and not R.in_lane(x, y, 0.3))
    cx, cy = CONT_XY
    if free(cx, cy):
        zc = ground(cx, cy)
        ang = 90.0 + r.uniform(-6, 6)
        m.box("metal", (cx, cy, zc + 1.3), (6.0, 2.4, 2.6), ang, "#4e6c80")
        m.box("flat", (cx, cy, zc + 2.62), (6.1, 2.5, 0.06), ang, "#8f9aa0", bottom=False)
    for (hx, hy, hr, hh, hc) in HEAPS:
        if not free(hx, hy): continue
        zh = ground(hx, hy)
        m.revolve("gravel", [(0.0, 0.0), (hr, 0.0), (hr * 0.22, hh), (0.0, hh)], (hx, hy, zh), sides=10, color=hc)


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


def _courtyard_path(cell, m, lod):
    """One worn concrete path through the big block courtyard, clipped to the yard."""
    if lod: return
    sf = surfaces(cell)
    yards = [p for p in _polys(sf.get("yard")) if p.area > 3000]
    if not yards: return
    yd = max(yards, key=lambda p: p.area)
    strip = LineString(COURT_PATH).buffer(PATH_W / 2.0, cap_style=2, join_style=2)
    g = strip.intersection(yd)
    r = rng(cell, "courtpath")
    for part in _polys(g):
        if part.area < 4.0: continue
        m.drape("paving", part, PATH_DZ, 2, r.choice(PATH_COLS))


def build(cell, m, lod):
    if lod: return
    _front_paths(cell, m, lod)
    _hoarding(cell, m, lod)
    _clotheslines(cell, m, lod)
    _courtyard_path(cell, m, lod)


def place(cell):
    """Benches and a picnic table under the courtyard trees, bike racks by the
    shop frontage and the courtyard gate, trash bags by the garages and the
    construction gate."""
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

    out = []

    def add(name, x, y, allow, rot=None):
        c = cls(x, y)
        if c not in allow or not ok(x, y, allow): return
        z = float(ground(x, y)) + _DZ.get(c, 0.0)
        out.append((name, x, y, z, rot if rot is not None else road_face(x, y), 1.0))

    # benches and a picnic table under the two courtyard trees
    add("furniture/bench", 2122.6, 2892.6, ("yard",))
    add("furniture/bench", 2115.6, 2825.6, ("yard",))
    add("furniture/bench", 2128.0, 2946.5, ("yard",))
    add("furniture/picnic_table", 2124.5, 2901.0, ("yard",))
    # bike racks: Tsar Simeon shop frontage and the courtyard south gate
    add("furniture/bike_rack", 2050.0, 2806.0, ("pavement",))
    add("furniture/bike_rack", 2113.0, 2812.0, ("yard",))
    # trash bags by the garage row and the construction gate
    for (x, y) in ((2116.0, 2833.0), (2138.5, 2890.5)):
        add("furniture/trashbag", x, y, ("yard",))
    add("furniture/trashbag", 2086.0, 2892.0, ("pavement",))
    return out