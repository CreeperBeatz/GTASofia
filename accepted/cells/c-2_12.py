"""c-2_12 - the west edge of ж.к. Овча купел, where the neighbourhood stops and the
Лисашка ravine wood begins: a row of private garages, a transformer station, a shed on
the forest path and the little residential street that serves them.

Nothing here is a yard with lawns - it is gravel, dirt and forest. The details are the
worn dirt lines people actually walk (street <-> garages, street <-> forest path), a
gravel service patch by the garages, and the few pieces of furniture a forest edge keeps:
a bench and a bin where the path comes out of the trees."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "parking": .0, "flowerbed": .06, "playground": .06}
_PAVE = ("pavement", "path_paved", "cycleway")


def _site(cell):
    sf = surfaces(cell)

    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + _PAVE + ("parking", "industrial"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    return None


def _ok(free, x, y, lane=.5):
    return free.contains(Point(x, y)) and not R.in_lane(x, y, lane)


def _dirt(m, free, pts, r, w=1.4):
    """a worn dirt line: soil-coloured drape clipped to the free ground, with darker patches"""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(free)
    if g.is_empty or g.area < 3:
        return
    m.drape("soil", g, .125, 2.0, None)
    for _ in range(max(1, int(g.area / 50))):
        q = g.buffer(-.4)
        if q.is_empty:
            continue
        p = q.representative_point()
        s = r.uniform(.3, .7)
        gg = shapely.box(p.x - s, p.y - s * .7, p.x + s, p.y + s * .7).intersection(g)
        if not gg.is_empty and gg.area > .4:
            m.drape("soil", gg, .137, 2.0, "#9b9488")


def _gravel(m, free, g):
    g = g.intersection(free)
    if g.area < 4:
        return
    m.drape("gravel", g, .125, 2.0, None)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "edge")
    sf, free = _site(cell)

    # ---- worn dirt lines: street pavement <-> garages, and street <-> forest path
    _dirt(m, free, [(-2020.5, 861.0), (-2022.0, 845.0), (-2024.5, 828.0), (-2027.0, 812.0), (-2029.5, 806.0)], r)
    # street <-> forest path: the free strip runs between the wood edge and the
    # access road, drifting west as the road swings north (verified inside free ground)
    _dirt(m, free, [(-2027.5, 861.0), (-2028.5, 868.0), (-2030.0, 878.0), (-2031.5, 888.0), (-2033.0, 898.0),
                    (-2034.5, 908.0), (-2035.5, 918.0), (-2036.0, 928.0), (-2035.0, 936.0), (-2033.5, 942.0),
                    (-2031.0, 948.0), (-2029.0, 951.0)], r)
    # a second, older line from the garage row north-west into the wood
    _dirt(m, free, [(-2030.0, 806.0), (-2040.0, 812.0), (-2052.0, 820.0), (-2062.0, 830.0)], r, 1.1)

    # ---- gravel service patch at the north-east corner of the garage row
    _gravel(m, free, shapely.box(-2036, 800, -2026, 812))
    # and a gravel strip along the north face of the garages (their back door side)
    b = D.by_id.get("w431698965")
    if b:
        ring = b["ring"]
        e = b["edges"][2] if b["edges"][2]["len"] > 40 else b["edges"][0]
        i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        n = e["normal"]
        poly = shapely.Polygon([(p[0] + n[0] * .6, p[1] + n[1] * .6), (q[0] + n[0] * .6, q[1] + n[1] * .6),
                                (q[0] + n[0] * 4.5, q[1] + n[1] * 4.5), (p[0] + n[0] * 4.5, p[1] + n[1] * 4.5)])
        _gravel(m, free, poly)

    # ---- gravel pad around the shed on the forest path
    b = D.by_id.get("m1789020979")
    if b:
        _gravel(m, free, shapely.Polygon(b["ring"]).buffer(1.6))


# ---------------------------------------------------------------- place
def place(cell):
    sf, free = _site(cell)

    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    r = rng(cell, "place")
    out = []
    for n, x, y, rot in (
        ("furniture/bench_iron", -2022.0, 930.0, 250),    # forest path mouth, looks into the wood
        ("furniture/bench", -2058.0, 993.0, 185),         # bare clearing north of the path
        ("furniture/bench", -2024.5, 813.0, 250),         # garage corner, by the gravel patch
    ):
        if free.contains(Point(x, y)) and not R.in_lane(x, y, .3):
            out.append((n, x, y, z(x, y), rot + r.uniform(-6, 6), .95 + .1 * r.random()))
    for x, y in ((-2020.0, 928.0), (-2055.0, 992.0), (-2026.5, 815.0)):
        if free.contains(Point(x, y)) and not R.in_lane(x, y, .3):
            out.append(("furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0))
    return out
