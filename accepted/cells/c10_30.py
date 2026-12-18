"""c10_30: the three EPK towers of ж.к. Захарна фабрика (бл. 56-58, 1978-81) with their
yards, the shop block on Кукуш and the scrub edge to the east.

What the generic modules leave empty here: the worn dirt paths the residents actually
take from each stair door to the pavement, benches and bins by the entrances, bike racks,
and a couple of benches where the footpath enters the scrub. Lod 1 keeps only the paths.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

TOWERS = ("w109380293", "w109380038", "w109379989")     # бл. 58, 57, 56
SHOP = "w211851737"
PATH_W = 1.6            # worn path width, m
GRASSY = ("grass", "yard", "wood", "bare", "industrial")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ("building", "carriageway", "pavement", "path_paved", "parking", "water", "path_unpaved"):
        g = sf.get(k)
        if g is not None and g.contains(pt):
            return k
    for k in GRASSY:
        g = sf.get(k)
        if g is not None and g.contains(pt):
            return k
    return None


def _out_normal(b, i):
    """Outward unit normal of ring edge i (ring is counter-clockwise)."""
    p = np.array(b.ring[i], float); q = np.array(b.ring[(i + 1) % len(b.ring)], float)
    d = q - p; n = np.array([d[1], -d[0]]); n /= np.linalg.norm(n) or 1
    c = np.array(b.poly().centroid.coords[0])
    mid = (p + q) / 2
    if np.dot(n, mid - c) < 0: n = -n
    return n


def _door(b):
    """(point on the wall, outward normal) of the most used entrance: the longest
    free edge that faces a road."""
    cands = [e for e in b.edges if e.get("road") and e["party"] < .5]
    if not cands: cands = [e for e in b.edges if e["party"] < .5]
    e = max(cands, key=lambda e: e["len"])
    i = e["i"]; p = np.array(b.ring[i], float); q = np.array(b.ring[(i + 1) % len(b.ring)], float)
    return (p + q) / 2, _out_normal(b, i)


def _worn_path(sf, start, n, length=14.0):
    """March from the wall outward while the ground is still grass; return a polygon
    of the walk or None when there is no lawn to cross."""
    pts = [np.array(start, float) + np.array(n) * .4]
    p = pts[0]
    for _ in range(int(length / .5)):
        p = p + np.array(n) * .5
        if _cls(sf, p[0], p[1]) not in GRASSY: break
        pts.append(p.copy())
    if len(pts) < 3: return None
    line = LineString([tuple(q) for q in pts])
    g = line.buffer(PATH_W / 2, cap_style=2)
    return g


def build(cell, m, lod):
    sf = _sf(cell)
    r = rng(cell, "paths")
    # --- worn paths from every tower door and the shop door across the lawn
    doors = []
    for bid in (*TOWERS, SHOP):
        b = D.by_id[bid]
        pt, n = _door(b)
        doors.append((bid, pt, n))
        g = _worn_path(sf, pt, n)
        if g is None: continue
        mat = "gravel" if r.random() < .5 else "soil"
        tint = r.choice(["#d8d4cc", "#cfc9bd", "#dcd6ca", "#c9c2b4"])
        m.drape(mat, g, .095, 2, tint)
    # --- small gravel apron in front of each tower door so boots stay clean
    for bid, pt, n in doors:
        g = Point(pt + np.array(n) * 1.1).buffer(1.5, resolution=8)
        if _cls(sf, *(pt + np.array(n) * 1.1)) in GRASSY:
            m.drape("gravel", g, .1, 2, "#d5d0c6")
    # --- two benches where the footpath dives into the scrub in the east
    for x, y in ((322.0, 4523.0), (352.0, 4560.0)):
        if _cls(sf, x, y) in ("grass", "wood") and not R.in_lane(x, y):
            g = Point(x, y).buffer(1.3, resolution=8)
            m.drape("gravel", g, .09, 2, "#d8d4cc")


# furniture slots relative to a door: (kind, out-from-wall, along-wall). The 57/58
# entrances face the carriageway with the pavement across or hugging the wall, so each
# slot is tried in order and the first spot off the lane wins.
SLOTS = (("bin", 1.6, 2.6), ("bin", 1.6, -3.0), ("bin", .55, 3.0), ("bin", .55, 4.6),
         ("bin", .55, -3.0), ("bin", 5.8, 2.6), ("bin", 5.8, -2.6), ("bin", 5.8, 4.6),
         ("bench", 4.2, 3.0), ("bench", .55, 6.0), ("bench", 5.8, 4.6), ("bench", 5.8, -4.6),
         ("rack", 3.2, -3.2), ("rack", .55, 7.6), ("rack", 5.8, -6.2), ("rack", 5.8, 6.4))
CAPS = {"bin": 2, "bench": 1, "rack": 1}
PROP = {"bin": "furniture/bin_steel", "bench": "furniture/bench", "rack": "furniture/bike_rack"}
OKCLS = ("pavement", "path_paved", "yard", "grass", "wood", "bare", "industrial", "parking")


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "furn")
    for bid in (*TOWERS, SHOP):
        b = D.by_id[bid]
        pt, n = _door(b)
        t = np.array([-n[1], n[0]])                     # along the wall
        got = {}
        for kind, dn, to in SLOTS:
            if got.get(kind, 0) >= CAPS[kind]: continue
            x, y = pt + np.array(n) * dn + np.array(t) * to
            c = _cls(sf, x, y)
            if c not in OKCLS or R.in_lane(x, y): continue
            if kind == "bin": rot = r.uniform(0, 360)
            elif kind == "bench": rot = math.degrees(math.atan2(-n[1], -n[0]))
            else: rot = math.degrees(math.atan2(n[1], n[0])) + 90
            yield PROP[kind], x, y, ground(x, y) + _DZ.get(c, .06), rot, 1.0
            got[kind] = got.get(kind, 0) + 1
    # benches under the trees where the path enters the scrub
    for x, y, a in ((322.0, 4521.6, 200.0), (352.0, 4558.6, 160.0)):
        if _cls(sf, x, y) in ("grass", "wood") and not R.in_lane(x, y):
            yield "furniture/bench", x, y, ground(x, y) + .06, a, 1.0
    # a bin by the shop door too
    b = D.by_id[SHOP]; pt, n = _door(b)
    x, y = pt + np.array(n) * 2.4 + np.array([-n[1], n[0]]) * 2.0
    if not R.in_lane(x, y):
        x, y = R.push_out(x, y, 1.0) or (x, y)
        yield "furniture/container", x, y, ground(x, y) + .06, math.degrees(math.atan2(n[1], n[0])), 1.0