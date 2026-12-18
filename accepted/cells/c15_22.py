"""c15_22 — the western edge of Centre/Vazrazhdane.

The ж.к. Зона Б-18 tower row (bl. 8-10, 1989) stands over the playground and its
car parks; the Vladaya river cuts diagonally through the cell with a wild strip
between water and the garage co-op rows; east of that the 1995-2011 flats of
Одрин/Инж. Иван Иванов, the retail row of Цар Симеон and the last old village
houses along Одрин with their gardens and clothes lines.

This file adds what the data does not know: the worn dirt path along the east
bank, courtyard shortcuts between the garage rows and the service road, a path
to the playground, and clothes lines in the old houses' gardens.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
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


def _edge(water, y, side):
    """the x of the water edge (east or west bank) at this y, or None."""
    xs = [c[0] for c in _coords(water.intersection(LineString([(1100, y), (1500, y)])))]
    if not xs: return None
    return max(xs) if side > 0 else min(xs)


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
    r = rng(cell, "c15_22")

    # The river here is a formal boulevard river: pavement on both banks, no wild
    # strip to wear a path into. What the cell gets instead: the courtyard paths
    # below and benches on the east-bank yard strip (in place()).

    # ---- courtyard shortcuts: garage rows <-> service road, playground, tower car parks
    for cand in (((1331, 2824), (1333, 2846), (1335, 2868), (1337, 2890)),   # between garage row and Одрин 103
                 ((1326, 2820), (1336, 2812), (1346, 2806)),                 # garage south end -> Одрин
                 ((1313, 2832), (1315, 2852), (1317, 2872), (1322, 2886)),
                 ((1341, 2858), (1345, 2876), (1349, 2887)),
                 ((1330, 2902), (1334, 2916), (1338, 2930)),
                 ((1230, 2845), (1233, 2851)),
                 ((1226, 2948), (1230, 2938), (1234, 2928))):
        keep = [p for p in cand if shapely.covers(free, Point(*p))]
        if len(keep) > 1:
            _worn(m, keep, r.uniform(1.2, 1.7), "gravel" if r.random() < .4 else "soil")

    # ---- clothes lines in the gardens of the last old houses along Одрин.
    # The gardens are one merged yard polygon, so scan the free ground for a
    # 6.4 m stretch that is clear of buildings, paving and lanes.
    if lod == 0:
        cut = free.intersection(shapely.box(1358, 2798, 1400, 2945))
        pieces = [g for g in getattr(cut, "geoms", [cut]) if not g.is_empty and g.area > 80]
        n = 0
        for g in sorted(pieces, key=lambda g: -g.area)[:4]:
            if n >= 4: break
            if r.random() < .3: continue
            x0, y0, x1, y1 = g.bounds
            cands = []
            for gy in range(int(y0) + 2, int(y1) - 1, 3):
                for gx in range(int(x0) + 2, int(x1) - 1, 3):
                    for dx, dy in ((3.2, 0.0), (0.0, 3.2)):
                        a = (gx - dx, gy - dy); b = (gx + dx, gy + dy)
                        pts = [(a[0] + 2 * dx * t / 8, a[1] + 2 * dy * t / 8) for t in range(9)]
                        if not all(shapely.covers(free, Point(*p)) for p in pts): continue
                        if any(R.in_lane(p[0], p[1], .4) for p in pts): continue
                        cands.append((a, b))
            if not cands: continue
            a, b = cands[r.randrange(len(cands))]
            _clothes(m, a, b, r.randrange(2, 5), rng(cell, "cloth", n))
            n += 1


def _free_spot(sf, free, x, y, pad=.6):
    """a spot for a prop: on free/yard ground, out of the lanes, out of the buildings."""
    if not shapely.covers(free.buffer(-pad), Point(x, y)): return None
    if R.in_lane(x, y, .35): return None
    return (x, y)


def place(cell):
    sf, free = _site(cell)
    r = rng(cell, "place")
    out = []

    # ---- playground gear on the mapped playground (1229-1245, 2852-2867)
    pg = [g for g in _polys(sf.get("playground"))]
    if pg:
        g = max(pg, key=lambda g: g.area); c = g.centroid
        for name, dx, dy, rot in (("swing", -3.2, 1.2, 20), ("slide", 1.5, 3.0, 200),
                                  ("climbing_frame", 3.6, -1.6, 300), ("spring_rider", -1.0, -3.4, 90)):
            x, y = c.x + dx, c.y + dy
            if shapely.covers(g, Point(x, y)):
                out.append((f"furniture/{name}", x, y, ground(x, y) + .06, rot + r.uniform(-8, 8), 1.0))
        out.append(("furniture/bin_steel", c.x + 5.2, c.y - 4.6, ground(c.x + 5.2, c.y - 4.6) + .06, 40, 1.0))
        out.append(("furniture/bench", c.x - 1.0, c.y - 6.2, ground(c.x - 1, c.y - 6.2) + .06, 90, 1.0))

    # ---- benches on the narrow yard strip between water and pavement of the
    # Vladaya, facing the river; the pavement at xe+3..+4 is where the cars park
    # along the kerb, so a bench there would stand inside one
    for y in (2842, 2882, 2922, 2958):
        xe = _edge(sf["water"], y, +1)
        if xe is None: continue
        x = xe + 1.7                                        # the ~2 m yard strip, water to the west
        if _cls(sf, x, y) not in ("yard", "grass", "bare") or R.in_lane(x, y, .3): continue
        out.append(("furniture/bench_iron", x, y, ground(x, y) + .06, 180.0, .95 + .1 * r.random()))   # face west, towards the water
        xb, yb = xe + 1.7, y + 2.8                          # a bin a few steps further along
        if _cls(sf, xb, yb) in ("yard", "grass", "bare") and not R.in_lane(xb, yb, .3):
            out.append(("furniture/bin_steel", xb, yb, ground(xb, yb) + .06, 0, 1.0))

    # ---- the garage co-op: waste containers at the ends of the rows, a bike rack by Одрин
    for x, y in ((1341, 2862), (1336, 2918)):
        if _free_spot(sf, free, x, y, .8):
            out.append(("furniture/container", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0))
    for x, y in ((1352, 2926), (1350, 2968)):
        if _free_spot(sf, free, x, y, .5):
            out.append(("furniture/bike_rack", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0))

    # ---- bollards between the tower car parks and the footway
    pk = [g for g in _polys(sf.get("parking")) if g.centroid.x < 1275]
    for g in sorted(pk, key=lambda g: g.centroid.y):
        xe = g.bounds[2]
        for y in range(int(g.bounds[1]) + 3, int(g.bounds[3]) - 2, 9):
            x = xe - .4
            if not shapely.covers(g.buffer(1.2), Point(x, y)): continue
            if R.in_lane(x, y, .3): continue
            if _cls(sf, x, y) in ("pavement", "path_paved", "grass", "yard", "bare"):
                out.append(("furniture/bollard", x, y, ground(x, y) + .13, 0, 1.0))
    return out