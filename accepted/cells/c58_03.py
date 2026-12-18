"""c58_03: NPZ Iskar northwest - the Trace factory hall with the service road bending
around its west wall, its office and a couple of old sheds and a house at the corner.
Yard details: worn dirt paths from the office/house to the road, roof ventilators on
the empty Trace hall roof, a tube fence around the house plot."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, Mesh
from ks import roads as R

CELL = "c58_03"
BX = (9800, -1000, 10000, -800)

_HALL = "w167326899"
_SHEDS = ["w167326933", "w408746560", "m2987519019", "w408746559"]
_OFFICE = "m2992919129"
_ANNEX = "m2993019149"
_HOUSE = "m2997819133"


def _roads():
    return [LineString([p[:2] for p in r["pts"]]) for r in D.in_cell("roads", CELL)
            if r["kind"] in ("service", "residential", "unclassified")]


def _near_buildings():
    """Our cell plus any neighbour whose footprint reaches into the cell:
    nothing may be draped or fenced over another agent's building."""
    bx = shapely.box(*BX)
    return {b.id: b for b in D.buildings if b.poly().intersects(bx)}


def _free(x, y, hs, margin=.4):
    if not (BX[0] + 1 < x < BX[2] - 1 and BX[1] + 1 < y < BX[3] - 1): return False
    if R.in_lane(x, y): return False
    return not any(b.poly().buffer(margin).contains(Point(x, y)) for b in hs.values())


def _worn_path(m, a, b, hs, w=2.6, r=None):
    """A dirt strip people actually walk: from a building edge to the road,
    clipped so it never covers the carriageway, another building or the cell."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a; L = np.hypot(*d); n = max(2, int(L / 6))
    side = np.array([-d[1], d[0]]) / (L or 1)
    pts = [tuple(a + d * u + side * (r.uniform(-.7, .7) if 0 < u < 1 else 0)) for u in np.linspace(0, 1, n + 1)]
    line = LineString(pts)
    road = _roads()
    cut = shapely.union_all([rr.buffer(2.3, cap_style=2) for rr in road]) if road else Point(1e9, 1e9)
    g = line.difference(cut)
    hs_cut = shapely.union_all([b2.poly() for b2 in hs.values()])
    g = g.difference(hs_cut).intersection(shapely.box(*BX))
    if g.is_empty: return
    parts = list(g.geoms) if g.geom_type in ("MultiLineString", "GeometryCollection") else [g]
    for p in parts:
        if p.geom_type == "LineString" and p.length > 1.5:
            m.drape("soil", p.buffer(w / 2, cap_style=1), .07, 3.0)


def _tube_fence(m, pts, hs, h=1.15, r=.025, post=1.4):
    """Sofia's metal tube fence: steel posts, two horizontal rails.
    Posts that would stand in a lane or in a neighbour's wall are left out."""
    for i in range(len(pts) - 1):
        a, b = np.array(pts[i]), np.array(pts[i + 1])
        L = np.hypot(*(b - a)); n = max(1, int(L / 2.5))
        ring = [tuple(a + (b - a) * (k / n)) for k in range(n + 1)]
        for p in ring:
            if _free(p[0], p[1], hs, margin=.1):
                m.box("metal_dark", (p[0], p[1], ground(*p) + post / 2), (.05, .05, post), 0, "#5d6165", bottom=False)
        for v in (h * .45, h * .88):
            if _free(*ring[0], hs, margin=.1) and _free(*ring[-1], hs, margin=.1):
                m.tube("metal", [(ring[0][0], ring[0][1], ground(*ring[0]) + v),
                                 (ring[-1][0], ring[-1][1], ground(*ring[-1]) + v)], r, 4, "#6a6e72")


def _roof_kit(m, bid, r, n=30):
    """Roof ventilators on the empty hall roof - only inside this cell,
    at least 3 m from the cell edge so nothing pokes into a neighbour."""
    b = D.by_id[bid]
    z = b.z1
    inside = b.poly().intersection(shapely.box(BX[0] + 4, BX[1] + 4, BX[2] - 4, BX[3] - 4)).buffer(-3)
    if inside.is_empty: return
    pts = []
    for _ in range(n * 6):
        if len(pts) >= n: break
        x0, y0, x1, y1 = inside.bounds
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if inside.contains(Point(x, y)) and all(math.hypot(x - q[0], y - q[1]) > 7 for q in pts):
            pts.append((x, y))
    for x, y in pts:
        m.box("concrete", (x, y, z + .3), (.9, .9, .6), 0, "#a5a199")
        m.box("metal", (x, y, z + .72), (1.0, 1.0, .12), 0, "#8f9089")
        m.tube("metal_dark", [(x, y, z + .78), (x, y, z + 1.15)], .09, 6, "#5c5f63")


def build(cell, m, lod):
    hs = _near_buildings()
    r = rng(cell, "yard")
    if lod >= 1:                                   # far away: nothing of this yard reads
        return
    road = min(_roads(), key=lambda L: L.distance(Point(9920, -860))) if _roads() else None
    # ---- worn paths: office, annex and the house to the service road
    for bid in (_OFFICE, _ANNEX, _HOUSE):
        b = hs.get(bid)
        if not b or road is None: continue
        poly = b.poly()
        pb = road.interpolate(road.project(poly.centroid))
        pa = poly.exterior.interpolate(poly.exterior.project(Point(pb)))
        w = 1.5 if bid == _HOUSE else r.uniform(1.8, 2.4)
        _worn_path(m, (pa.x, pa.y), (pb.x, pb.y), hs, w=w, r=r)
    # ---- the house plot: tube fence
    b = hs.get(_HOUSE)
    if b:
        rect = b.poly().buffer(3.5).minimum_rotated_rectangle.intersection(shapely.box(*BX))
        rp = list(rect.exterior.coords) if rect.geom_type == "Polygon" else []
        _tube_fence(m, rp, hs)
    # ---- roof ventilators on the empty Trace hall roof
    _roof_kit(m, _HALL, rng(cell, "roof"), n=26)


def place(cell):
    hs = _near_buildings()
    r = rng(cell, "props")
    spots = [(9905, -866), (9908, -852), (9950, -845)]     # yard between hall and office
    kinds = ["container", "container_green", "bin_steel"]
    for i, (x, y) in enumerate(spots):
        x, y = R.push_out(x, y)
        if _free(x, y, hs):
            yield "furniture/" + kinds[i], x, y, ground(x, y), r.uniform(0, 360), 1.0
    b = hs.get(_HOUSE)
    if b:
        x, y = b.centre[0] - 4, b.centre[1] - 3
        if _free(x, y, hs):
            yield "furniture/bench_iron", x, y, ground(x, y), r.uniform(0, 360), 1.0