"""c15_23 — north half of the Centre/Vazrazhdane strip.

The ж.к. Зона Б-18 tower row continues (bl. 3-7) over big car parks; the Vladaya
runs along the south-east with the old quarter of бул. Сливница (1930s houses),
the hotel "Романс" and the last village houses along Инж. Иван Иванов / Одрин
between the road and the water; the south edge is sheds and a warehouse yard.

This file adds what the data does not know: the worn path along the west bank of
the river, courtyard shortcuts between the towers and their car parks, and
clothes lines in the old houses' gardens.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "playground": .06, "parking": .0, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0", "#93a0a8"]
_POST = "#8a7a62"


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _coords(g):
    """all vertices of anything shapely returns from an intersection."""
    if g is None or g.is_empty: return []
    t = g.geom_type
    if t in ("LineString", "LinearRing"): return list(g.coords)
    if t == "Polygon": return list(g.exterior.coords)
    out = []
    for sub in getattr(g, "geoms", []): out += _coords(sub)
    return out


def _site(cell):
    """surfaces + the polygon worn paths may stand on (yards/grass/bare, minus everything built or paved)."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "parking", "industrial"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _z(sf, x, y):
    return ground(x, y) + _DZ.get(_cls(sf, x, y), .06)


def _bank(water, ys, side, off):
    """points off the water edge: for each y, the east (side>0) or west (side<0) bank, `off` metres out."""
    out = []
    for y in ys:
        xs = [c[0] for c in _coords(water.intersection(LineString([(1100, y), (1500, y)])))]
        if not xs:
            out.append(None); continue
        out.append(((max(xs) if side > 0 else min(xs)) + side * off, y))
    return out


def _runs(pts, free):
    """split into polylines whose points all stand on `free`; drop runs of one point."""
    runs, cur = [], []
    for p in pts:
        if p is not None and shapely.covers(free, Point(*p)):
            cur.append(p)
        else:
            if len(cur) > 1: runs.append(cur)
            cur = []
    if len(cur) > 1: runs.append(cur)
    return runs


def _worn(m, pts, w, mat="soil"):
    r = rng(round(pts[0][0]), round(pts[0][1]), "worn")
    m.ribbon(mat, pts, w * r.uniform(.85, 1.15), lambda xs, ys: ground(xs, ys) + .10)


def _clothes(m, a, b, n, r):
    """two posts, a sagging wire and a few pieces of laundry between (x, y) pairs."""
    za, zb = ground(*a), ground(*b)
    for (x, y), z in ((a, za), (b, zb)):
        m.box("wood", (x, y, z + 1.02), (.09, .09, 2.04), color=_POST)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 3: return
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    wire = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
             za + (zb - za) * t + 1.98 - .22 * math.sin(math.pi * t)) for t in (0, .25, .5, .75, 1.)]
    m.tube("metal_dark", wire, .014, sides=4, caps=False)
    for i in range(n):
        t = r.uniform(.18, .82)
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 1.98 - .22 * math.sin(math.pi * t)
        wd = r.uniform(.35, .55); hgt = r.uniform(.8, 1.15)
        col = _CLOTH[r.randrange(len(_CLOTH))]
        p0 = (x - ux * wd, y - uy * wd, z); p1 = (x + ux * wd, y + uy * wd, z)
        q0 = (p0[0], p0[1], z - hgt); q1 = (p1[0], p1[1], z - hgt)
        m.quad("fabric", p0, p1, q1, q0, color=col)
        m.quad("fabric", q1, q0, p0, p1, color=col)      # the other side too


def build(cell, m, lod):
    sf, free = _site(cell)
    water = sf.get("water")
    if water is None or water.is_empty: return
    r = rng(cell, "c15_23")

    # ---- the worn path along the west bank of the Vladaya (tower / Сливница side)
    ys = list(range(3006, 3141, 8))
    pts = _bank(water, ys, -1, 5.0)
    for run in _runs(pts, free):
        _worn(m, run, r.uniform(1.5, 2.1))

    # ---- courtyard shortcuts between the tower blocks and their car parks / the road
    for cand in (((1252, 3060), (1256, 3072), (1260, 3084)),        # bl.5 -> the steps by the river
                 ((1258, 3104), (1262, 3112), (1266, 3120)),        # bl.4 courtyard
                 ((1230, 3130), (1234, 3138), (1238, 3146)),        # bl.3
                 ((1238, 3034), (1242, 3042), (1246, 3050)),        # bl.7 -> bl.6
                 ((1300, 3104), (1306, 3110), (1312, 3116)),        # hotel front -> Сливница houses
                 ((1330, 3186), (1336, 3190), (1342, 3194))):       # shed yard at the south edge
        keep = [p for p in cand if shapely.covers(free, Point(*p))]
        if len(keep) > 1:
            _worn(m, keep, r.uniform(1.2, 1.7), "gravel" if r.random() < .4 else "soil")

    # ---- clothes lines in the gardens of the old houses (Сливница 87-89,
    # Инж. Иван Иванов 94-102). The gardens are merged yard polygons, so scan
    # the free ground for a 6 m stretch clear of buildings, paving and lanes.
    if lod == 0:
        n = 0
        for box in ((1294, 3098, 1348, 3140), (1348, 3040, 1400, 3102)):
            cut = free.intersection(shapely.box(*box))
            pieces = [g for g in getattr(cut, "geoms", [cut]) if not g.is_empty and g.area > 80]
            for g in sorted(pieces, key=lambda g: -g.area)[:2]:
                if n >= 4: break
                x0, y0, x1, y1 = g.bounds
                cands = []
                for gy in range(int(y0) + 2, int(y1) - 1, 3):
                    for gx in range(int(x0) + 2, int(x1) - 1, 3):
                        for dx, dy in ((3.0, 0.0), (0.0, 3.0)):
                            a = (gx - dx, gy - dy); b = (gx + dx, gy + dy)
                            pts = [(a[0] + 2 * dx * t / 8, a[1] + 2 * dy * t / 8) for t in range(9)]
                            if not all(shapely.covers(free, Point(*p)) for p in pts): continue
                            if any(R.in_lane(p[0], p[1], .4) for p in pts): continue
                            cands.append((a, b))
                if not cands: continue
                a, b = cands[r.randrange(len(cands))]
                _clothes(m, a, b, r.randrange(2, 5), rng(cell, "cloth", n))
                n += 1


def _free_spot(free, x, y, pad=.6):
    """a spot for a prop: on free ground, out of the lanes."""
    if not shapely.covers(free.buffer(-pad), Point(x, y)): return None
    if R.in_lane(x, y, .35): return None
    return (x, y)


def place(cell):
    sf, free = _site(cell)
    r = rng(cell, "place")
    out = []

    # ---- benches and bins along the river path (west bank, facing the water)
    for y in (3030, 3062, 3094, 3122):
        xs = [c[0] for c in _coords(sf["water"].intersection(LineString([(1100, y), (1500, y)])))]
        if not xs: continue
        x = min(xs) - 2.2
        if _free_spot(free, x, y, .3) is None: continue
        out.append(("furniture/bench_iron", x, y, _z(sf, x, y), 0.0, .95 + .1 * r.random()))    # face east, towards the water
        out.append(("furniture/bin_steel", x - .3, y + 2.6, _z(sf, x - .3, y + 2.6), 0, 1.0))

    # ---- one bench and a bin by the hotel, one by the Сливница houses
    for x, y, rot in ((1321.5, 3099.5, 90), (1310.0, 3124.0, 0)):
        if _free_spot(free, x, y, .4):
            out.append(("furniture/bench", x, y, _z(sf, x, y), rot, 1.0))
    if _free_spot(free, 1327.5, 3100.0, .4):
        out.append(("furniture/bin_steel", 1327.5, 3100.0, ground(1327.5, 3100.0) + .06, 0, 1.0))

    # ---- an outdoor gym in the courtyard of bl. 5/6, bike racks by the towers
    if _free_spot(free, 1256.0, 3056.0, 1.2):
        out.append(("furniture/fitness", 1256.0, 3056.0, ground(1256.0, 3056.0) + .06, 20, 1.0))
    for x, y in ((1232.0, 3138.0), (1250.0, 3082.0), (1318.0, 3101.0)):
        if _free_spot(free, x, y, .5):
            out.append(("furniture/bike_rack", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0))

    # ---- waste containers at the shed yard on the south edge
    for x, y in ((1338.0, 3188.0), (1352.0, 3194.0)):
        if _free_spot(free, x, y, .8):
            out.append(("furniture/container", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0))
    return out