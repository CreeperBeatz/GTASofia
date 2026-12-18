"""c-7_05: the village strip between бул. Никола Петков (trunk) and Монтевидео / Бойчо Бойчев.

The shops along the boulevard get cafe terraces with parasols and tables; the old houses
on 671-ва get worn gravel paths from their gates to the street; shrubs and fruit trees
in the front gardens; benches and bins where people wait.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CAFES = ("w176540860", "m1687819596")          # restaurants on / near the boulevard
VILLAGE = ("w414726230", "w414726235", "w414726226", "w414726210", "w414726214", "w414726229")
SHOPS = ("m1697219419", "w414726231", "m1686919433")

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


def _clear(sf, x, y):
    p = Point(x, y)
    for k in ("building", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return False
    return True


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
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return mid, e["normal"], math.dist(p, q), e


def _to_lane(p, n, mx=30.0):
    L = 4.0
    while L < mx and not R.in_lane(p[0] + n[0] * L, p[1] + n[1] * L, .3):
        L += 2.5
    return L


def _cafe_tables(b):
    """(x, y, rot) of two parasol tables in front of a restaurant facade."""
    mid, n, L, e = _edge(b)
    s = (-n[1], n[0])
    out = []
    for k in (-1, 1):
        x, y = mid[0] + s[0] * k * L * .22 + n[0] * 2.0, mid[1] + s[1] * k * L * .22 + n[1] * 2.0
        if not R.in_lane(x, y, .3):
            out.append((x, y, math.degrees(math.atan2(n[1], n[0]))))
    return out


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    box = cell_box(cell).buffer(-1)
    box2 = cell_box(cell).buffer(-2.5)
    for bid in CAFES:
        b = D.by_id.get(bid)
        if not b:
            continue
        mid, n, L, e = _edge(b)
        s = (-n[1], n[0])
        terr = _strip(mid, n, min(L * .8, 14), 3.0, .25)
        terr = _free(sf, terr) & box
        terr = _big(terr, 3)
        if not terr.is_empty:
            m.drape("paving", terr, .13, 2, "#b6b2aa")
        # parasols: pole + canopy
        for x, y, rot in _cafe_tables(b):
            if not box2.contains(Point(x, y)):
                continue
            z = ground(x, y) + .13
            m.tube("metal_dark", [(x, y, z), (x, y, z + 2.3)], .035, 6, "#4a4a48")
            m.revolve("fabric", [(0.03, 2.42), (1.15, 2.02), (1.2, 1.98)], (x, y, z), 8, "#a63d32" if bid == "w176540860" else "#3c6e46", False)
    # worn gravel paths from the village houses to the street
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
    for bid in CAFES:
        b = D.by_id.get(bid)
        if not b:
            continue
        for x, y, rot in _cafe_tables(b):
            if _clear(sf, x, y):
                yield "furniture/picnic_table", x, y, ground(x, y) + .13, rot + 90, 1.0
        mid, n, L, e = _edge(b)
        s = (-n[1], n[0])
        x, y = mid[0] + s[0] * L * .45 + n[0] * 1.6, mid[1] + s[1] * L * .45 + n[1] * 1.6
        if not R.in_lane(x, y, .3) and _clear(sf, x, y):
            yield "furniture/bin_steel", x, y, ground(x, y) + .13, 0, 1.0
    for bid in SHOPS:
        b = D.by_id.get(bid)
        if not b:
            continue
        mid, n, L, e = _edge(b)
        s = (-n[1], n[0])
        x, y = mid[0] + n[0] * 1.8, mid[1] + n[1] * 1.8
        if not R.in_lane(x, y, .3) and _clear(sf, x, y):
            yield "furniture/bench_iron", x, y, ground(x, y) + .13, math.degrees(math.atan2(n[1], n[0])) + 90, 1.0
    r = rng(cell, "garden")
    for bid in VILLAGE:
        b = D.by_id.get(bid)
        if not b:
            continue
        mid, n, L, e = _edge(b)
        s = (-n[1], n[0])
        for k in range(3):
            t = r.uniform(.2, .8)
            p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
            x, y = p[0] + (q[0] - p[0]) * t + n[0] * r.uniform(2.5, 5.0), p[1] + (q[1] - p[1]) * t + n[1] * r.uniform(2.5, 5.0)
            if R.in_lane(x, y, .3) or not box.contains(Point(x, y)) or not _clear(sf, x, y):
                continue
            yield r.choice(["trees/shrub", "trees/shrub", "trees/fruit", "trees/thuja"]), x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.3)