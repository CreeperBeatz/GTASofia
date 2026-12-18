"""Cell c19_21 (Vazrazhdane centre, south slope below the tsar gradina park).

A pre-war villa quarter (1-3 storey houses on Sofronii Vrachanski, Egzarh Antim I,
Otec Paisii, Pirotska), 1930s-50s brick flats, the 2009-10 infill blocks on
Egzarh Antim I, a row of car-parts shops on Tsar Simeon, garage rows and one
chapel. Hand-made details:
  - worn concrete front paths from the kerb to the house doors;
  - a sheet-metal hoarding with a gate around the bare construction plot in the
    NW corner, a site container and two material heaps inside;
  - clothes lines in the big block yards;
  - two KUT transformer cabinets on the grass;
  - a cafe terrace (picnic tables) on the pavement by the Ararat restaurant and
    benches on the two grass wedges west of Otec Paisii.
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

# ---- construction hoarding
HOARD_H = 2.0
HOARD_COLS = ("#6b767e", "#768189", "#64707a")   # faded blue-grey sheets, one tone per panel run
HOARD_POST = "#565c61"
HOARD_INSET = 1.0                   # hoarding stands this far inside the plot
GATE_W = 3.4

# ---- clothes lines
LINE_H = 2.15
LINE_SAG = 0.16
CLOTH_COLS = ("#b9c4cc", "#c9b8a8", "#8fa3b0", "#c4c0b2", "#a8b5a0", "#d0c9bc", "#7e8ea0", "#b0a494")

# ---- KUT cabinets
KUT_SPOTS = ((2020.0, 2722.0), (2085.0, 2616.0))
KUT_COL = "#79857f"

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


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


def _cut_loop(P, s0, s1):
    """Closed polyline P (np array, last == first) minus the arc (s0, s1):
    returns the one open run covering the rest, in order."""
    d = np.hypot(*np.diff(P, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    L = s[-1]
    s0 %= L; s1 %= L

    def at(sv):
        sv = sv % L
        i = int(np.searchsorted(s, sv, "right")) - 1
        i = min(max(i, 0), len(P) - 2)
        t = (sv - s[i]) / max(1e-9, s[i + 1] - s[i])
        return P[i] + (P[i + 1] - P[i]) * t

    if s0 <= s1:
        sel = [i for i in range(1, len(P) - 1) if s[i] >= s1 or s[i] <= s0]
    else:
        sel = [i for i in range(1, len(P) - 1) if s1 <= s[i] <= s0]
    return [tuple(at(s1))] + [tuple(P[i]) for i in sel] + [tuple(at(s0))]


def _hoarding(cell, m, lod):
    """Sheet-metal hoarding around the construction plot, gate towards the road,
    a site container and two material heaps inside."""
    sf = surfaces(cell)
    bare = sf.get("bare")
    if bare is None or bare.is_empty: return
    r = rng(cell, "hoarding")
    plot = bare.buffer(-HOARD_INSET, join_style=2)
    if plot.is_empty: return
    ring = list(plot.exterior.coords)
    if ring[0] != ring[-1]: ring = ring + [ring[0]]
    P = GB._resample(ring, 2.5)
    z = GB._gz(P)
    # gate on the side nearest a road
    cen = plot.centroid
    roads = [shapely.LineString(rr["pts"]) for rr in D.in_cell("roads", cell)]
    gpos, best = None, 1e9
    for g in roads:
        q = nearest_points(Point(cen.x, cen.y), g)[1]
        d = math.dist((cen.x, cen.y), (q.x, q.y))
        if d < best:
            best = d; gpos = (q.x, q.y)
    gmid, gang = None, 0.0
    if gpos is not None and best < 60:
        dd = np.hypot(*np.diff(P, axis=0).T)
        s = np.r_[0, np.cumsum(dd)]
        d2 = np.hypot(P[:, 0] - gpos[0], P[:, 1] - gpos[1])
        i = int(np.argmin(d2))
        j = min(i + 1, len(P) - 1)
        e = P[j] - P[i]
        gang = math.atan2(e[1], e[0])
        gmid = ((P[i, 0] + P[j, 0]) / 2, (P[i, 1] + P[j, 1]) / 2)
        run = _cut_loop(P, s[i] - GATE_W / 2, s[i] + GATE_W / 2)
    else:
        run = [tuple(P[k]) for k in range(len(P))]
    Q = np.asarray(run); Z = GB._gz(Q)
    dd = np.hypot(*np.diff(Q, axis=0).T)
    ss = np.r_[0, np.cumsum(dd)]
    k0, ci = 0, 0
    while k0 < len(Q) - 1:                      # panels in slightly different tones,
        k1 = k0                                 # like real hoarding sheets
        while k1 < len(Q) - 1 and ss[k1] - ss[k0] < 12.0: k1 += 1
        GB._sheet_fence(m, Q[k0:k1 + 1], Z[k0:k1 + 1], HOARD_H, 0, r, HOARD_COLS[ci % 3])
        ci += 1; k0 = k1
    for k in range(0, len(Q), 2):          # posts every ~2.5 m (resampled)
        GB._post(m, "metal_dark", Q[k, 0], Q[k, 1], Z[k] - 0.1, HOARD_H + 0.12, 0.08, HOARD_POST)
    if gmid is not None and lod == 0:
        GB._gate_leaf(m, gmid[0], gmid[1], ground(*gmid), gang, GATE_W - 0.2, "metal", r, lod)
    if lod: return
    # inside the plot: site container + heaps, only where the ground is clear
    blds = [Polygon(b["ring"]).buffer(0.3) for b in D.in_cell("buildings", cell)]
    def free(x, y):
        return (plot.contains(Point(x, y)) and not any(p.contains(Point(x, y)) for p in blds)
                and not R.in_lane(x, y, 0.3))
    cx, cy = 2030.0, 2770.0
    if free(cx, cy):
        zc = ground(cx, cy)
        ang = 24.0 + r.uniform(-6, 6)
        m.box("metal", (cx, cy, zc + 1.3), (6.0, 2.4, 2.6), ang, "#4e6c80")
        m.box("flat", (cx, cy, zc + 2.62), (6.1, 2.5, 0.06), ang, "#8f9aa0", bottom=False)
    for (hx, hy, hr, hh, hc) in ((2043.0, 2782.0, 1.6, 1.0, "#b7a98f"), (2052.0, 2758.0, 1.3, 0.8, "#8f8a80")):
        if not free(hx, hy): continue
        zh = ground(hx, hy)
        m.revolve("gravel", [(0.0, 0.0), (hr, 0.0), (hr * 0.22, hh), (0.0, hh)], (hx, hy, zh), sides=10, color=hc)


def _clotheslines(cell, m, lod):
    """A clothes line or two in the big block yards."""
    if lod: return
    sf = surfaces(cell)
    yards = sorted((p for p in _polys(sf.get("yard")) if p.area > 300), key=lambda p: -p.area)
    blds = [Polygon(b["ring"]).buffer(0.8) for b in D.in_cell("buildings", cell)]
    r = rng(cell, "lines")
    for wi, yd in enumerate(yards):
        if wi >= 2 and r.random() < 0.5: continue     # the two biggest yards always get one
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
        if best is None or best[0] < 6.0: continue
        length, t0, t1, a = best
        if length > 14.0:                       # nobody hangs 40 m of washing
            t0 += (length - 14.0) / 2; t1 = t0 + 14.0
            length = 14.0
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
        m.tube("metal_dark", pts, 0.022, sides=4, color="#3c4043")
        # washing
        n = max(2, min(5, int(length / 2.6)))
        for _ in range(n):
            t = r.uniform(0.12, 0.88)
            k = t * 6
            i0 = min(int(k), 5); f = k - i0
            p0 = np.array(pts[i0][:2]) + (np.array(pts[i0 + 1][:2]) - np.array(pts[i0][:2])) * f
            zline = pts[i0][2] + (pts[i0 + 1][2] - pts[i0][2]) * f
            ang = r.uniform(0, math.pi)
            u = np.array((math.cos(ang), math.sin(ang))) * 0.28
            drop = r.uniform(0.6, 0.8)
            col = r.choice(CLOTH_COLS)
            a3 = (p0[0] - u[0], p0[1] - u[1], zline)
            b3 = (p0[0] + u[0], p0[1] + u[1], zline)
            c3 = (b3[0] + u[0] * 0.25, b3[1] + u[1] * 0.25, zline - drop)
            d3 = (a3[0] + u[0] * 0.25, a3[1] + u[1] * 0.25, zline - drop)
            GB._ds(m, "fabric", a3, b3, c3, d3, col)


def _kut(cell, m, lod):
    """Two KUT transformer cabinets on the grass, on a concrete slab."""
    if lod: return
    r = rng(cell, "kut")
    blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    for x, y in KUT_SPOTS:
        if R.in_lane(x, y, 0.3): continue
        if any(p.contains(Point(x, y)) for p in blds): continue
        z = ground(x, y)
        ang = r.uniform(0, 180)
        m.box("concrete", (x, y, z + 0.05), (1.5, 1.1, 0.1), ang, "#a9a59b")
        m.box("metal", (x, y, z + 0.1 + 0.72), (1.15, 0.7, 1.44), ang, KUT_COL, bottom=False)
        m.box("metal_dark", (x, y, z + 0.1 + 1.44 + 0.025), (1.22, 0.76, 0.05), ang, "#5d6660", bottom=False)


def build(cell, m, lod):
    if lod: return
    _front_paths(cell, m, lod)
    _hoarding(cell, m, lod)
    _clotheslines(cell, m, lod)
    _kut(cell, m, lod)


def place(cell):
    """Cafe terrace by the Ararat restaurant, benches on the grass wedges,
    a couple of trash bags by the garages."""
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

    # cafe terrace on the pavement west of Ararat (Egzarh Antim I 36)
    for (x, y) in ((2115.1, 2625.0), (2115.1, 2629.0)):
        add("furniture/picnic_table", x, y, ("pavement",))
    add("furniture/bench_iron", 2114.5, 2622.5, ("pavement",))
    # benches on the two grass wedges west of Otec Paisii
    add("furniture/bench", 2020.0, 2636.0, ("grass",))
    add("furniture/bench_iron", 2014.0, 2719.0, ("grass",))
    # trash bags by the garage row and the construction gate
    for (x, y) in ((2084.0, 2680.0), (2103.5, 2732.5), (2062.5, 2741.5)):
        add("furniture/trashbag", x, y, ("yard", "bare", "grass", "pavement"))
    return out