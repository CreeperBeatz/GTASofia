"""c58_02: NPZ Iskar northwest - warehouse compound with a row of storage halls,
a big roadside hall, two old workers' houses and the rail spur with its switch.
Yard details the generic modules leave empty: worn dirt paths from the warehouse
doors to the service road, tube fences around the house plots, the brick chimney
and the rail switch cabinet."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, Mesh
from ks import roads as R

CELL = "c58_02"
BX = (9800, -1200, 10000, -1000)

# the row of storage warehouses and the other sheds that front the service road
_ROW = ["w221466954", "w221466955", "w221466956", "w221466958", "w221466959",
        "w221466960", "w221466888", "w221466957", "w221466887", "w167326432",
        "w167326518", "w221467043", "w408746561", "w167326533"]
_HOUSES = ["w408746563", "w408746557"]


def _roads():
    return [LineString([p[:2] for p in r["pts"]]) for r in D.in_cell("roads", CELL)
            if r["kind"] in ("service", "residential", "unclassified")]


def _near_buildings():
    """Our cell plus any neighbour whose footprint reaches into the cell:
    nothing may be draped or fenced over another agent's building."""
    bx = shapely.box(*BX)
    return {b.id: b for b in D.buildings if b.poly().intersects(bx)}


def _buildings():
    return {b.id: b for b in D.in_cell("buildings", CELL)}


def _free(x, y, hs, margin=.4):
    if not (BX[0] + 1 < x < BX[2] - 1 and BX[1] + 1 < y < BX[3] - 1): return False
    if R.in_lane(x, y): return False
    return not any(b.poly().buffer(margin).contains(Point(x, y)) for b in hs.values())


def _worn_path(m, a, b, hs, w=2.6, r=None):
    """A dirt strip people actually walk: from a building edge to the road,
    clipped so it never covers the carriageway, another building or the cell.
    Slight wander so it never reads as a drawn ellipse."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a; L = np.hypot(*d); n = max(2, int(L / 6))
    side = np.array([-d[1], d[0]]) / (L or 1)
    pts = [tuple(a + d * u + side * (r.uniform(-.7, .7) if 0 < u < 1 else 0)) for u in np.linspace(0, 1, n + 1)]
    line = LineString(pts)
    road = _roads()
    cut = shapely.union_all([r.buffer(2.3, cap_style=2) for r in road]) if road else Point(1e9, 1e9)
    g = line.difference(cut)
    hs_cut = shapely.union_all([b.poly() for b in hs.values()])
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


def build(cell, m, lod):
    hs = _near_buildings()
    r = rng(cell, "yard")
    if lod >= 1:                                   # far: only the chimney reads
        _chimney(m, 9996.12, -1182.94, 17.5)
        return
    # ---- worn paths: warehouse doors to the service road
    for bid in _ROW:
        b = hs.get(bid)
        if not b: continue
        poly = b.poly()
        road = min(_roads(), key=lambda L: L.distance(poly.centroid))
        pb = road.interpolate(road.project(poly.centroid))
        pa = poly.exterior.interpolate(poly.exterior.project(Point(pb)))
        # walk from the facade towards the road, stop at the kerb
        _worn_path(m, (pa.x, pa.y), (pb.x, pb.y), hs, w=r.uniform(1.8, 2.4), r=r)
    # ---- house plots: tube fence + a worn path to the road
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
    # ---- the brick chimney of the old plant
    _chimney(m, 9996.12, -1182.94, 17.5)
    # ---- rail switch cabinet beside the spur
    _switch(m, 9821.65, -1192.61, -31.5)


def _chimney(m, x, y, h):
    z = ground(x, y)
    prof = [(.9, 0), (.76, h * .35), (.6, h * .7), (.54, h * .94), (.66, h * .95), (.66, h)]
    m.revolve("brick", prof, (x, y, z), 12, "#82675a")          # faded brick, not orange
    m.revolve("brick", [(.6, h * .3), (.62, h * .34)], (x, y, z), 12, "#715a4c")    # belt course
    m.revolve("concrete", [(.54, h), (.54, h + .25)], (x, y, z), 12, "#a09c92")


def _switch(m, x, y, road_dir):
    z = ground(x, y)
    a = math.radians(road_dir + 90)
    cx, cy = x + 2.3 * math.cos(a), y + 2.3 * math.sin(a)
    gz = ground(cx, cy)
    m.box("metal", (cx, cy, gz + .8), (.9, .6, 1.1), road_dir, "#7d8a84")          # cabinet on legs
    for sx, sy in ((-.35, -.2), (.35, -.2), (-.35, .2), (.35, .2)):
        m.box("metal_dark", (cx + sx * math.cos(math.radians(road_dir)) - sy * math.sin(math.radians(road_dir)),
                             cy + sx * math.sin(math.radians(road_dir)) + sy * math.cos(math.radians(road_dir)), gz + .25),
              (.06, .06, .5), road_dir, "#4c4f52", bottom=False)
    m.box("metal_dark", (x + 1.2 * math.cos(a + math.pi), y + 1.2 * math.sin(a + math.pi), z + 1.1), (.07, .07, 2.2), 0, "#565a5e", bottom=False)
    m.box("sign", (x + 1.2 * math.cos(a + math.pi), y + 1.2 * math.sin(a + math.pi), z + 2.1), (.3, .04, .3), road_dir, "#c8c2b4", bottom=False)


def place(cell):
    hs = _near_buildings()
    r = rng(cell, "props")
    road = min(_roads(), key=lambda L: L.distance(Point(9900, -1140)))
    spots = [(9910, -1146), (9872, -1122), (9845, -1114)]          # yard side of the row
    for i, (x, y) in enumerate(spots):
        x, y = R.push_out(x, y)
        if _free(x, y, hs):
            yield "furniture/" + ("container" if i != 1 else "container_green"), x, y, ground(x, y), r.uniform(0, 360), 1.0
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