"""c21_-1 (Hladilnika, east of бул. Черни връх): the business centre's back yard.

The centre (w362848937) puts all its doors on the west face, in c20_-1; what is
left here is the big bare court behind it, the parking, a stray grass patch and
the stop at the south-east corner. This file lays the wear the feet make across
the bare court and puts the few things a working yard needs: a lunch spot on the
grass patch, a bike rack at the parking, a bin by the stop. Everything is
clipped to the soft ground and to the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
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

# name, x, y, rot: where the data has none (all spots probed: on soft or paved
# ground, out of the lanes, out of the buildings)
SPOTS = [
    ("furniture/picnic_table", 2473.0, -1739.0, 30.0),   # lunch spot, grass patch
    ("furniture/bench", 2471.0, -1742.0, 150.0),
    ("furniture/bin_steel", 2470.0, -1742.0, 0.0),
    ("furniture/bike_rack", 2470.0, -1658.0, 90.0),      # east end of the parking,
                                                         # 4.6 m clear of the yard fence
    ("furniture/bin_steel", 2589.0, -1788.0, 0.0),       # the stop, SE corner
]


def _blob(p, a, l, w, rr):
    """Irregular worn patch: an ellipse of uneven radius, never a clean circle."""
    n = np.array([-a[1], a[0]])
    pts = [p + a * (math.cos(t) * l / 2 * rr.uniform(0.78, 1.12))
           + n * (math.sin(t) * w / 2 * rr.uniform(0.78, 1.12))
           for t in np.linspace(0, 2 * math.pi, 9, endpoint=False)]
    return Polygon(pts)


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
    # the big bare court gets no desire-lines (every door of the centre faces the
    # other cell), so scatter irregular worn-soil patches: feet never leave a
    # rectangle of clean dirt for long. Darker tint than WEAR_COL: the bare
    # texture underneath is already soil-coloured, a pale tint would vanish.
    # Centres are drawn from the bare zone (spilling 8 m onto neighbours) so the
    # patches land on the dirt they belong to, not across the whole cell.
    sf = surfaces(cell)
    bg = sf.get("bare")
    zone = soft.intersection(bg.buffer(8)) if bg is not None and not bg.is_empty else soft
    if not zone.is_empty:
        r = rng(cell, "scatter")
        zx0, zy0, zx1, zy1 = zone.bounds
        for _ in range(30 if lod == 0 else 16):
            x, y = r.uniform(zx0, zx1), r.uniform(zy0, zy1)
            if not zone.contains(Point(x, y)): continue
            ang = r.uniform(0.0, 2.0 * math.pi)
            poly = _blob(np.array([x, y]), np.array([math.cos(ang), math.sin(ang)]),
                         r.uniform(4.0, 10.0), r.uniform(2.5, 6.0), r).intersection(soft.buffer(-.4))
            if poly.is_empty or poly.area < 3.0: continue
            m.drape("soil", poly, WEAR_DZ, step, "#b9b5ad")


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