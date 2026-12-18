"""c20_-1 (Hladilnika, west of бул. Черни връх): courtyard wear + a few stands.

The ground modules lay the surfaces and the furniture props place what the map
data carries; what is missing is what feet make: worn soil desire-lines from the
entrances, gates and stops across the grass and yard, and the benches, bins and
bike racks where people actually stand (school yard, the pitch and playground,
the two big entrances, the stop by the crossing). Everything is clipped to the
soft ground and to the cell box, so nothing lands in a lane or in a wall.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box, roads

SOFT = ("grass", "yard", "bare", "industrial")
HARD = ("building", "cut", "carriageway", "tram_bed", "water", "pavement",
        "path_paved", "path_unpaved", "cycleway", "parking", "pitch",
        "playground", "steps", "flowerbed", "wood")
WEAR_DZ = .085           # above grass (.06) and the yard patches (.035 ... .06)
WEAR_COL = "#e6ebf0"     # near-white tint: vertex colours only darken, so this
TRACK_DZ = .098          # keeps the soil texture readable, not muddy
TRACK_COL = "#f4f2ec"
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .045, "bare": .045, "industrial": .045}

# name, x, y, rot: benches / bins / racks where the data has none (all spots
# probed: on soft or paved ground, out of the lanes, out of the buildings)
SPOTS = [
    ("furniture/bench_iron", 2226.0, -1631.5, 270.0),    # north of the pitch, faces it
    ("furniture/bench", 2238.0, -1642.0, 180.0),         # east edge of the pitch
    ("furniture/bin_steel", 2247.3, -1632.0, 0.0),       # school entrance, west side
    ("furniture/bench", 2251.3, -1632.0, 0.0),           # school entrance, east side
    ("furniture/bench", 2269.0, -1652.0, 90.0),          # south of the playground
    ("furniture/bin_steel", 2267.0, -1652.0, 0.0),
    ("furniture/bench", 2272.2, -1673.0, 180.0),         # by the staircase entrance
    ("furniture/bike_rack", 2325.5, -1688.5, 90.0),      # by the main entrance
    ("furniture/bin_steel", 2326.5, -1687.5, 0.0),
    ("furniture/bin_stone", 2362.0, -1622.5, 0.0),       # the stop by the crossing
    ("furniture/bin_steel", 2388.0, -1697.0, 0.0),       # business centre, south door
]


def _soft(cell):
    sf = surfaces(cell)
    g = [sf[k] for k in SOFT if sf.get(k) is not None and not sf[k].is_empty]
    h = [sf.get(k) for k in HARD if sf.get(k) is not None and not sf[k].is_empty]
    soft = unary_union(g).difference(unary_union(h)) if g else shapely.Polygon()
    return soft.buffer(-.15).intersection(cell_box(cell).buffer(-1.0))


def _entry(b, e):
    """Entrance point on the ring and the outward normal of that edge."""
    ring = b["ring"]; p = np.asarray(ring[e["edge"] % len(ring)], float); q = np.asarray(ring[(e["edge"] + 1) % len(ring)], float)
    L = math.hypot(*(q - p)) or 1.0; u = (q - p) / L
    return p + u * min(max(e.get("at") or 0.0, 0.0), L), np.array([u[1], -u[0]])


def _soft_run(soft, p, d, lo=0.5, hi=14.0):
    """From p along the unit direction d: (start, end) of the first worn run of
    soft ground, or None. Stops sit on the carriageway, so the wear starts where
    the pavement ends."""
    for t0 in np.arange(lo, hi, 0.5):
        q = np.asarray(p) + np.asarray(d) * t0
        if soft.contains(Point(q)):
            t1 = t0
            while t1 < hi and soft.contains(Point(np.asarray(p) + np.asarray(d) * (t1 + 0.5))): t1 += 0.5
            return np.asarray(p) + np.asarray(d) * t0, np.asarray(p) + np.asarray(d) * min(t1 + 0.5, t0 + 7.0)
    return None


def _lines(cell, soft):
    """(start, mid, end, width) desire-lines: entrances, gates, stops."""
    out = []
    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "wear")
        for e in (b.get("entrances") or []):
            s, n = _entry(b, e)
            ln, w = r.uniform(5.0, 11.0), r.uniform(1.2, 1.8)
            perp = np.array([n[1], -n[0]]); bend = r.uniform(-1.5, 1.5)
            out.append((s, s + n * ln * .55 + perp * bend, s + n * ln + perp * bend * 1.6, w))
    pts = D.points
    for kind in ("gate", "swing_gate", "wicket_gate"):
        for p in [p for p in pts.get(kind, ()) if p.get("cell") == cell]:
            r = rng(p["x"], p["y"], "wear")
            # one well-worn path out of the gate: the direction with the most soft ground
            best = None
            for k in range(12):
                a = math.radians(k * 30 + r.uniform(-8, 8))
                run = _soft_run(soft, (p["x"], p["y"]), (math.cos(a), math.sin(a)), lo=0.0, hi=12.0)
                if run is None: continue
                ln = float(np.hypot(*(run[1] - run[0])))
                if best is None or ln > best[0]: best = (ln, run)
            if best is not None and best[0] > 2.0:
                s, e2 = best[1]
                out.append((s, (s + e2) / 2, e2, 1.4))
    for kind in ("tram_stop", "bus_stop", "stop"):
        for p in [p for p in pts.get(kind, ()) if p.get("cell") == cell]:
            r = rng(p["x"], p["y"], "wear")
            # where people step off: the two best directions onto soft ground
            runs = []
            for k in range(12):
                a = math.radians(k * 30 + r.uniform(-8, 8))
                run = _soft_run(soft, (p["x"], p["y"]), (math.cos(a), math.sin(a)))
                if run is not None: runs.append((float(np.hypot(*(run[1] - run[0]))), run))
            runs.sort(key=lambda t: -t[0])
            for ln, (s, e2) in runs[:2]:
                if ln > 1.5: out.append((s, (s + e2) / 2, e2, 1.5))
    return out


def build(cell, m, lod):
    soft = _soft(cell)
    step = 4 if lod == 0 else 8
    for s, mid, e2, w in _lines(cell, soft):
        line = LineString([s, mid, e2])
        poly = line.buffer(w / 2, cap_style=1).intersection(soft)
        if poly.is_empty or poly.area < 1.2: continue
        m.drape("soil", poly, WEAR_DZ, step, WEAR_COL)
        if lod == 0:
            core = line.buffer(w * .22, cap_style=1).intersection(poly)
            if core.area > 1.0: m.drape("gravel", core, TRACK_DZ, step, TRACK_COL)


def place(cell):
    sf = surfaces(cell)
    box = cell_box(cell).buffer(30)
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(box)])
    shapely.prepare(hs)
    for name, x, y, rot in SPOTS:
        if roads.in_lane(x, y, .25) or hs.contains(Point(x, y)): continue
        if not box.contains(Point(x, y)): continue
        z = float(ground(x, y))
        pt = Point(x, y)
        for k in list(_DZ) + [k for k in sf if k not in _DZ]:
            g = sf.get(k)
            if g is not None and g.contains(pt):
                z += _DZ.get(k, 0.0); break
        yield name, x, y, z, rot, 1.0