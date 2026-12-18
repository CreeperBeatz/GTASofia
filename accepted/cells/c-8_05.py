"""c-8_05: the village end of бул. Никола Петков (west) and Проф. Иван Спасов.

A kindergarten with a flower bed along its facade, a gravel path from the service road
to its gate; worn paths from the houses to the street; shrubs and fruit trees in the
front gardens; a bench and a bin where the village waits.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

KINDER = "w416594312"
VILLAGE = ("w1287106592", "m1668519532", "w1287106586", "w381374955", "m1666019413", "w355649607")
GARAGES = ("w416594339", "w416594345", "w416594324")

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "grass": .06, "yard": .06, "bare": .06, "wood": .06, "industrial": .06,
      "playground": .06, "pitch": .06, "flowerbed": .06}
HARD = ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved", "cycleway", "steps")


def _free(sf, g):
    for k in HARD:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g = g.difference(q)
    return g


def _big(g, a=2.0):
    ps = [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.is_valid and p.area >= a]
    return shapely.MultiPolygon(ps) if len(ps) != 1 else (ps[0] if ps else shapely.Polygon())


def _strip(p, n, L, w, off=0.0):
    nx, ny = n
    s = (-ny, nx)
    p = (p[0] + nx * off, p[1] + ny * off)
    a = (p[0] + s[0] * w / 2, p[1] + s[1] * w / 2)
    b = (p[0] - s[0] * w / 2, p[1] - s[1] * w / 2)
    c = (p[0] + nx * L - s[0] * w / 2, p[1] + ny * L - s[1] * w / 2)
    d = (p[0] + nx * L + s[0] * w / 2, p[1] + ny * L + s[1] * w / 2)
    return Polygon([a, b, c, d])


def _edge(b):
    e = b.main_edge()
    p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), e["normal"], math.dist(p, q), e


def _clear(sf, x, y):
    p = Point(x, y)
    for k in ("building", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return False
    return True


def _to_lane(p, n, mx=30.0):
    L = 4.0
    while L < mx and not R.in_lane(p[0] + n[0] * L, p[1] + n[1] * L, .3):
        L += 2.5
    return L


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-1)
    b = D.by_id[KINDER]
    mid, n, L, e = _edge(b)
    # flower bed along the facade
    bed = _strip(mid, n, L * .7, 1.4, .9)
    bed = _free(sf, bed) & box
    bed = _big(bed, 2)
    if not bed.is_empty:
        m.drape("soil", bed, .09, 2, "#8a6a4a")
    # gravel path from the service road to the gate
    t = _strip(mid, n, _to_lane(mid, n), 1.8)
    t = _free(sf, t) & box
    t = _big(t, 2)
    if not t.is_empty:
        m.drape("gravel", t, .02, 2, "#dcd8d0")
    for bid in VILLAGE:
        b = D.by_id.get(bid)
        if not b:
            continue
        mid, n, L, e = _edge(b)
        t = _strip(mid, n, _to_lane(mid, n), 1.8)
        t = _free(sf, t) & box
        t = _big(t, 2)
        if not t.is_empty:
            m.drape("gravel", t, .02, 2, "#dcd8d0")


def place(cell):
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-1)
    b = D.by_id[KINDER]
    mid, n, L, e = _edge(b)
    s = (-n[1], n[0])
    x, y = mid[0] + s[0] * 4 + n[0] * 1.6, mid[1] + s[1] * 4 + n[1] * 1.6
    if not R.in_lane(x, y, .3) and _clear(sf, x, y):
        yield "furniture/bench_iron", x, y, ground(x, y) + .06, math.degrees(math.atan2(n[1], n[0])) + 90, 1.0
    g = D.by_id[GARAGES[0]]
    mid, n, L, e = _edge(g)
    for k, (x, y) in enumerate([(mid[0] + n[0] * 2.5, mid[1] + n[1] * 2.5),
                                (mid[0] + n[0] * 4.5 + s[0] * 3, mid[1] + n[1] * 4.5 + s[1] * 3)]):
        if not R.in_lane(x, y, .3) and _clear(sf, x, y):
            yield "furniture/bin_steel" if k == 0 else "furniture/container_green", x, y, ground(x, y) + .06, 0, 1.0
    r = rng(cell, "garden")
    for bid in VILLAGE:
        b = D.by_id.get(bid)
        if not b:
            continue
        mid, n, L, e = _edge(b)
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        for k in range(3):
            t = r.uniform(.2, .8)
            x, y = p[0] + (q[0] - p[0]) * t + n[0] * r.uniform(2.5, 5.0), p[1] + (q[1] - p[1]) * t + n[1] * r.uniform(2.5, 5.0)
            if R.in_lane(x, y, .3) or not box.contains(Point(x, y)) or not _clear(sf, x, y):
                continue
            yield r.choice(["trees/shrub", "trees/shrub", "trees/fruit", "trees/thuja"]), x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.3)