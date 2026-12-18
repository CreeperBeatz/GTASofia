"""c17_-8 — Krastova vada centre: the villa quarter on Емилиян Станев.

The south half of this cell has no pavement: the plots of the 1960-80 villas
open straight onto the street across lawn.  What this file adds, all of it
following the terrain:

* a worn gravel front path for every house whose yard faces a road
  (door edge -> kerb, slight S-bend, round ends),
* gravel aprons for the two garages/sheds that stand back from a road,
* the gravel courtyard between block 74 and its garage row, and a gravel
  path round the west (back) face of the block,
* clotheslines in a few side yards and in the back yard,
* shrub clusters and small soil flowerbeds at the porch corners,
* props: a waste container, recycling bells, two bins, a bench, bollards at
  the courtyard mouth.

lod 1 draws nothing: the details are street-level only.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ------------------------------------------------------------------ constants
PATH_W = (0.95, 1.3)          # worn front-path width, m
APRON_W = (2.6, 3.4)          # garage / shed driveway width, m
COURT_DZ = 0.08               # gravel above terrain (yard and grass are 0.06)
SOIL_DZ = 0.07                # flowerbed soil
SHRUB_H = (0.45, 0.9)         # porch shrub heights, m
LINE_H = 1.75                 # clothesline pole height, m

# houses whose front yard faces a road: worn path from the door to the kerb
PATH_HOUSES = ("w174324973", "w174325018", "w174325039", "w174325042",
               "w174326013", "w174326018", "w407560986", "w174326000",
               "m2170916938", "w1117649754", "w174326010", "w174326012",
               "w174326033", "w174326284", "w407582023", "w174325049",
               "w174326024")
# garages / sheds that stand back from a road and need a driveway
APRON_HOUSES = ("w407580209", "w1247346576")
# houses with a clothesline in the side yard (the 4th is in the back yard)
LINE_HOUSES = ("w174325042", "w174326013", "w407560986")
COURT_SEED = box(1682.0, -3122.0, 1699.0, -3104.0)     # between block 74 and the garages
BACK_PATH = ((1681.5, -3134.0), (1675.0, -3131.5), (1670.8, -3126.0),
             (1669.8, -3118.0), (1671.0, -3110.5), (1675.5, -3106.0))
BACK_LINE = ((1667.5, -3124.0), (1667.5, -3116.0))

LAUNDRY = ("#d9d5cb", "#b9c3ca", "#c9b9a9", "#cfd4d6", "#d5cec2")


# ------------------------------------------------------------------ helpers
def _lanes(cell):
    """The traffic-lane union the checker uses: drivable road lines buffered."""
    near = box(*D.cells[cell]["bounds"]).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
          and RO.line(r).intersects(near)]
    g = unary_union(gs) if gs else Polygon()
    shapely.prepare(g)
    return g


def _hulls(cell):
    """Building footprints shrunk 0.3 m, the way the checker tests places."""
    near = box(*D.cells[cell]["bounds"]).buffer(30)
    gs = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
    g = unary_union(gs) if gs else Polygon()
    shapely.prepare(g)
    return g


def _free(cell, sf, lanes, hulls):
    """Yard / grass / bare ground, minus buildings, lanes and pavement."""
    keys = ("yard", "grass", "bare")
    g = unary_union([sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty])
    g = g.difference(hulls).difference(lanes)
    if sf.get("pavement") is not None:
        g = g.difference(sf["pavement"])
    shapely.prepare(g)
    return g


def _parts(g, amin=0.8):
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area >= amin]


def _drape(m, g, mat, dz, step=2.0):
    for p in _parts(g):
        m.drape(mat, p, dz, step)


def _strip(m, pts, width, mat, dz, hulls, lanes):
    """A worn strip along a polyline, clipped out of buildings and lanes."""
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=1)
    _drape(m, g.difference(hulls).difference(lanes), mat, dz)


def _nearest_road(poly):
    """(distance, road line, point on poly, point on line) for the closest drivable road."""
    best = None
    for r in RO.drivable():
        ln = RO.line(r)
        d = poly.distance(ln)
        if best is None or d < best[0]:
            best = (d, ln, r["width"])
    d, ln, w = best
    a, b = nearest_points(poly, ln)
    return d, ln, w, (a.x, a.y), (b.x, b.y)


def _bend(a, b, t, off):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    return (a[0] + dx * t - dy / L * off, a[1] + dy * t + dx / L * off)


def _front_edge(poly, road_pt):
    """The footprint edge whose midpoint is closest to the road point."""
    best, bp = None, None
    cs = list(poly.exterior.coords)
    for i in range(len(cs) - 1):
        p, q = cs[i], cs[i + 1]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        d = math.dist(mid, road_pt)
        if best is None or d < best:
            best, bp = d, (p, q)
    return bp


def _free_spot(x, y, rad, hulls, lanes):
    """True when no vertex of a card of this radius would stand in a building or a lane."""
    for k in range(8):
        a = math.radians(45 * k)
        px, py = x + math.cos(a) * rad, y + math.sin(a) * rad
        if hulls.contains(Point(px, py)) or lanes.contains(Point(px, py)):
            return False
    return True


def _shrub(m, x, y, z, h, wd, rot, tint):
    """One bush: two crossed leaf cards, uv 0..1 over the whole card."""
    for k in range(2):
        a = math.radians(rot + 75 * k)
        dx, dy = math.cos(a) * wd / 2, math.sin(a) * wd / 2
        m.quad("hedge", (x - dx, y - dy, z), (x + dx, y + dy, z),
               (x + dx, y + dy, z + h), (x - dx, y - dy, z + h),
               color=tint, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _flowerbed(m, x, y, free, hulls, lanes, r, n=None):
    """A small soil patch with shrubs around it, on free ground only."""
    g = Point(x, y).buffer(r.uniform(.8, 1.2), resolution=8)
    g = g.difference(hulls).difference(lanes)
    if g.is_empty or g.area < 1.0:
        return
    _drape(m, g.intersection(free) if not free.is_empty else g, "soil", SOIL_DZ)
    z = ground(x, y)
    for _ in range(n or r.randint(3, 5)):
        a = r.uniform(0, 2 * math.pi); d = r.uniform(0, .8)
        sx, sy = x + math.cos(a) * d, y + math.sin(a) * d
        wd = r.uniform(.5, .95); rot = r.uniform(0, 180)
        if not _free_spot(sx, sy, wd / 2 + .05, hulls, lanes):
            continue
        _shrub(m, sx, sy, z + .02, r.uniform(*SHRUB_H), wd, rot,
               r.choice((None, "#eef2e8", "#e2ecda")))


def _clothesline(m, a, b, hulls, lanes, r):
    """Two wooden poles, a sagging wire and a few pieces of laundry."""
    za, zb = ground(*a), ground(*b)
    for (x, y), z in ((a, za), (b, zb)):
        if hulls.contains(Point(x, y)) or lanes.contains(Point(x, y)) or RO.in_lane(x, y):
            return
    m.tube("wood", [(a[0], a[1], za - .05), (a[0], a[1], za + LINE_H)], .045, sides=6, color="#8b765e")
    m.tube("wood", [(b[0], b[1], zb - .05), (b[0], b[1], zb + LINE_H)], .045, sides=6, color="#8b765e")
    top_a = (a[0], a[1], za + LINE_H); top_b = (b[0], b[1], zb + LINE_H)
    sag = [(top_a[0], top_a[1], top_a[2]),
           ((top_a[0] + top_b[0]) / 2, (top_a[1] + top_b[1]) / 2, (za + zb) / 2 + LINE_H - .14),
           (top_b[0], top_b[1], top_b[2])]
    m.tube("metal_dark", sag, .012, sides=4, color="#666c72")
    L = math.dist(a, b)
    n_it = max(1, int(L / 1.4))
    for t in sorted(r.sample(range(1, n_it + 1), min(r.randint(2, 3), n_it))):
        f = t / (n_it + 1)
        p0 = (a[0] + (b[0] - a[0]) * (f - .12), a[1] + (b[1] - a[1]) * (f - .12))
        p1 = (a[0] + (b[0] - a[0]) * (f + .12), a[1] + (b[1] - a[1]) * (f + .12))
        zt = za + (zb - za) * f + LINE_H - .04
        m.quad("fabric", (p0[0], p0[1], zt), (p1[0], p1[1], zt),
               (p1[0], p1[1], zt - r.uniform(.7, 1.0)), (p0[0], p0[1], zt - r.uniform(.7, 1.0)),
               color=r.choice(LAUNDRY))


# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    lanes = _lanes(cell)
    hulls = _hulls(cell)
    free = _free(cell, sf, lanes, hulls)

    # ---- worn front paths, door edge -> kerb
    for bid in PATH_HOUSES:
        b = D.by_id.get(bid)
        if b is None:
            continue
        r = rng(bid, "path")
        d, ln, w, (px, py), (qx, qy) = _nearest_road(b.poly())
        if not (3.0 <= d <= 20.0):
            continue
        ux, uy = px - qx, py - qy
        L = math.hypot(ux, uy) or 1.0
        ux, uy = ux / L, uy / L
        end = (qx + ux * (w / 2 - .2), qy + uy * (w / 2 - .2))
        pts = [(px, py), _bend((px, py), end, .35, r.uniform(-.6, .6)),
               _bend((px, py), end, .7, r.uniform(-.6, .6)), end]
        _strip(m, pts, r.uniform(*PATH_W), "gravel", COURT_DZ, hulls, lanes)

    # ---- gravel aprons for the garages / sheds that stand back
    for bid in APRON_HOUSES:
        b = D.by_id.get(bid)
        if b is None:
            continue
        r = rng(bid, "apron")
        d, ln, w, (px, py), (qx, qy) = _nearest_road(b.poly())
        if not (4.0 <= d <= 16.0):
            continue
        ux, uy = px - qx, py - qy
        L = math.hypot(ux, uy) or 1.0
        end = (qx + ux / L * (w / 2 - .2), qy + uy / L * (w / 2 - .2))
        _strip(m, [(px, py), end], r.uniform(*APRON_W), "gravel", COURT_DZ, hulls, lanes)

    # ---- the courtyard between block 74 and its garage row
    g = free.intersection(COURT_SEED)
    _drape(m, g, "gravel", COURT_DZ, step=2.0)

    # ---- gravel path round the back (west) face of the block
    _strip(m, BACK_PATH, 1.2, "gravel", COURT_DZ, hulls, lanes)

    # ---- clotheslines: three side yards and the back yard
    for bid in LINE_HOUSES:
        b = D.by_id.get(bid)
        if b is None:
            continue
        r = rng(bid, "line")
        d, ln, w, (px, py), (qx, qy) = _nearest_road(b.poly())
        ux, uy = px - qx, py - qy
        L = math.hypot(ux, uy) or 1.0
        ux, uy = ux / L, uy / L
        side = -1 if r.random() < .5 else 1
        cx, cy = px - ux * 3.0 - uy * side * 3.5, py - uy * 3.0 + ux * side * 3.5
        ax, ay = cx + ux * 3.0, cy + uy * 3.0
        bx, by = cx - ux * 3.0, cy - uy * 3.0
        _clothesline(m, (ax, ay), (bx, by), hulls, lanes, r)
    r = rng(cell, "backline")
    _clothesline(m, BACK_LINE[0], BACK_LINE[1], hulls, lanes, r)

    # ---- porch shrubs and flowerbeds at the front corners
    for bid in PATH_HOUSES:
        b = D.by_id.get(bid)
        if b is None:
            continue
        r = rng(bid, "bed")
        d, ln, w, (px, py), (qx, qy) = _nearest_road(b.poly())
        (p, q) = _front_edge(b.poly(), (qx, qy))
        for c in (p, q):
            cx, cy = c[0] + (px - qx) / (math.hypot(px - qx, py - qy) or 1) * .8, \
                     c[1] + (py - qy) / (math.hypot(px - qx, py - qy) or 1) * .8
            if hulls.contains(Point(cx, cy)) or lanes.contains(Point(cx, cy)):
                continue
            if r.random() < .35:
                continue
            _flowerbed(m, cx, cy, free, hulls, lanes, r)

    # ---- a hedge along the courtyard mouth, a few bushes
    r = rng(cell, "court")
    for t in (.15, .4, .65, .9):
        x, y = _bend((1696.5, -3116.8), (1692.0, -3108.5), t, r.uniform(-.3, .3))
        wd = r.uniform(.7, 1.0)
        if not _free_spot(x, y, wd / 2 + .05, hulls, lanes):
            continue
        _shrub(m, x, y, ground(x, y) + .02, r.uniform(.7, 1.0), wd, r.uniform(0, 180), None)


def place(cell):
    """Street furniture the props modules do not place in this villa quarter."""
    lanes = _lanes(cell)
    hulls = _hulls(cell)
    items = (
        ("furniture/container_green", 1697.6, -3110.2, 205.0, 1.0),
        ("furniture/bell_blue", 1695.2, -3108.6, 205.0, 1.0),
        ("furniture/bell_green", 1694.4, -3109.6, 205.0, 1.0),
        ("furniture/bin_steel", 1685.0, -3109.6, 160.0, 1.0),
        ("furniture/bin_steel", 1677.6, -3111.6, 340.0, 1.0),
        ("furniture/bench", 1688.6, -3113.8, 180.0, 1.0),
        ("furniture/bollard", 1695.8, -3115.6, 0.0, 1.0),
        ("furniture/bollard", 1694.2, -3117.2, 0.0, 1.0),
    )
    for name, x, y, rot, sc in items:
        if lanes.contains(Point(x, y)) or hulls.contains(Point(x, y)) or RO.in_lane(x, y):
            continue
        yield name, x, y, ground(x, y), rot, sc