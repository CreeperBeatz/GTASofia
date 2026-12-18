"""c59_02: NPZ Iskar northwest - the NITEX-50 textile plant (huge flat-roofed hall),
two small workshops and two old workers' houses by the service road.
Yard details: worn dirt paths from the hall doors to the road, roof vents on the
empty NITEX roof, tube fences around the house plots, the plant's brick chimney."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, Mesh
from ks import roads as R

CELL = "c59_02"
BX = (10000, -1200, 10200, -1000)

_ROW = ["w167326440", "w167326903", "w167326842", "w408746059", "w408746060"]
_HOUSES = ["w408746061", "w408746057"]


def _roads():
    return [LineString([p[:2] for p in r["pts"]]) for r in D.in_cell("roads", CELL)
            if r["kind"] in ("service", "residential", "unclassified")]


def _near_buildings():
    bx = shapely.box(*BX)
    return {b.id: b for b in D.buildings if b.poly().intersects(bx)}


def _free(x, y, hs, margin=.4):
    if not (BX[0] + 1 < x < BX[2] - 1 and BX[1] + 1 < y < BX[3] - 1): return False
    if R.in_lane(x, y): return False
    return not any(b.poly().buffer(margin).contains(Point(x, y)) for b in hs.values())


def _worn_path(m, a, b, hs, w=2.6, r=None):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a; L = np.hypot(*d); n = max(2, int(L / 6))
    side = np.array([-d[1], d[0]]) / (L or 1)
    pts = [tuple(a + d * u + side * (r.uniform(-.7, .7) if 0 < u < 1 else 0)) for u in np.linspace(0, 1, n + 1)]
    line = LineString(pts)
    road = _roads()
    cut = shapely.union_all([rr.buffer(2.3, cap_style=2) for rr in road]) if road else Point(1e9, 1e9)
    g = line.difference(cut)
    hs_cut = shapely.union_all([b.poly() for b in hs.values()])
    g = g.difference(hs_cut).intersection(shapely.box(*BX))
    if g.is_empty: return
    parts = list(g.geoms) if g.geom_type in ("MultiLineString", "GeometryCollection") else [g]
    for p in parts:
        if p.geom_type == "LineString" and p.length > 1.5:
            m.drape("soil", p.buffer(w / 2, cap_style=1), .07, 3.0)


def _tube_fence(m, pts, hs, h=1.15, r=.025, post=1.4):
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


def _chimney(m, x, y, h):
    z = ground(x, y)
    prof = [(.95, 0), (.8, h * .35), (.62, h * .7), (.56, h * .94), (.68, h * .95), (.68, h)]
    m.revolve("brick", prof, (x, y, z), 12, "#7e6353")          # faded brick, not orange
    m.revolve("brick", [(.62, h * .3), (.64, h * .34)], (x, y, z), 12, "#6f5748")   # belt course
    m.revolve("concrete", [(.56, h), (.56, h + .3)], (x, y, z), 12, "#a09c92")


def _roof_kit(m, bid, r, n=26):
    """Roof ventilators on the empty hall roof - a textile plant roof is never bare.
    Only inside this cell, at least 3 m from the cell edge."""
    b = D.by_id[bid]
    z = b.z1
    poly = b.poly().intersection(shapely.box(BX[0] + 4, BX[1] + 4, BX[2] - 4, BX[3] - 4)).buffer(-3)
    if poly.is_empty: return
    pts = []
    for _ in range(n * 6):
        if len(pts) >= n: break
        x0, y0, x1, y1 = poly.bounds
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if poly.contains(Point(x, y)) and all(math.hypot(x - q[0], y - q[1]) > 7 for q in pts):
            pts.append((x, y))
    for x, y in pts:
        m.box("concrete", (x, y, z + .3), (.9, .9, .6), 0, "#a5a199")
        m.box("metal", (x, y, z + .72), (1.0, 1.0, .12), 0, "#8f9089")
        m.tube("metal_dark", [(x, y, z + .78), (x, y, z + 1.15)], .09, 6, "#5c5f63")


def build(cell, m, lod):
    hs = _near_buildings()
    r = rng(cell, "yard")
    if lod >= 1:
        _chimney(m, 10005.1, -1160.91, 24)
        return
    for bid in _ROW:
        b = hs.get(bid)
        if not b: continue
        poly = b.poly()
        road = min(_roads(), key=lambda L: L.distance(poly.centroid))
        pb = road.interpolate(road.project(poly.centroid))
        pa = poly.exterior.interpolate(poly.exterior.project(Point(pb)))
        _worn_path(m, (pa.x, pa.y), (pb.x, pb.y), hs, w=r.uniform(1.8, 2.4), r=r)
    for bid in _HOUSES:
        b = hs.get(bid)
        if not b: continue
        rect = b.poly().buffer(3.5).minimum_rotated_rectangle.intersection(shapely.box(*BX))
        rp = list(rect.exterior.coords) if rect.geom_type == "Polygon" else []
        _tube_fence(m, rp, hs)
        c = rect.centroid
        road = min(_roads(), key=lambda L: L.distance(c))
        pb = road.interpolate(road.project(c))
        _worn_path(m, (c.x, c.y), (pb.x, pb.y), hs, w=1.5, r=r)
    _chimney(m, 10005.1, -1160.91, 24)
    _roof_kit(m, "w167326440", rng(cell, "roof"), n=30)


def place(cell):
    hs = _near_buildings()
    r = rng(cell, "props")
    for i, (x, y) in enumerate([(10160, -1120), (10150, -1090), (10020, -1030)]):
        x, y = R.push_out(x, y)
        if _free(x, y, hs):
            yield "furniture/" + ("container" if i != 2 else "container_green"), x, y, ground(x, y), r.uniform(0, 360), 1.0
    for bid in _HOUSES:
        b = hs.get(bid)
        if not b: continue
        for p in D.points["tree"]:
            if p.get("cell") == CELL and math.hypot(p["x"] - b.centre[0], p["y"] - b.centre[1]) < 12:
                x = p["x"] + 3.0; y = p["y"] - 1.0
                if _free(x, y, hs):
                    yield "furniture/bench_iron", x, y, ground(x, y), r.uniform(0, 360), 1.0
                break
        x, y = b.centre[0] + 4, b.centre[1] + 3
        if _free(x, y, hs):
            yield "furniture/bin_steel", x, y, ground(x, y), 0, 1.0