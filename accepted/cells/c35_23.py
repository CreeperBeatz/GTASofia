"""c35_23 (Сухата река: бл. 53 / 53А / 137 + СУ №24 "Пейо К. Яворов" + old village rows):
worn desire lines across the courtyard grass, benches under the trees along the footway,
low plaster garden walls and clothes lines in the old Topolnica / Klisura house rows."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

BLOCK = ("building", "carriageway", "tram_bed", "water", "cut")
WALK = ("grass", "yard", "bare", "path_unpaved", "path_paved", "pavement", "wood", "flowerbed")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06, "bare": .06}
WALL_C = ("#d8cfba", "#cfc6b0", "#e0d8c6", "#d3c7ac")
CAP_C = "#bdb9b1"
WALL_H = 0.72          # low garden wall above ground
WALL_T = 0.14
GATE_W = 2.4           # gate gap in the middle


def _sf(cell):
    bx = cell_box(cell)
    return {k: (g.intersection(bx) if g is not None else None) for k, g in surfaces(cell).items()}


def _cls(sf, x, y):
    p = Point(x, y)
    for k in WALK + BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return k
    return None


def _free(sf, x, y):
    if RO.in_lane(x, y, .35):
        return False
    return _cls(sf, x, y) in WALK


def _bad(cell):
    """everything my geometry must stay out of: all nearby buildings (this cell and
    the neighbours) and every traffic lane near the cell"""
    near = cell_box(cell).buffer(35)
    bs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [])
    lane = unary_union([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in RO.drivable()
                        if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)] or [])
    return unary_union([bs, lane])


def _parts(g, bad, box):
    """g cut down to what may carry geometry: inside the cell, off buildings and lanes.
    the 5 mm shrink keeps parts off the exact lane boundary, where float noise could
    put a vertex a micron inside it"""
    g = g.intersection(box).difference(bad).buffer(-.005)
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > .3]


def _trail(m, bad, box, p, q, w=1.7):
    """worn dirt desire line between two points, kept off buildings and roads"""
    for g in _parts(LineString([p, q]).buffer(w / 2, cap_style=2, join_style=2), bad, box):
        m.drape("soil", g, .085, 2)


def _paved(m, bad, box, g, dz=.15):
    for p in _parts(g, bad, box):
        m.drape("paving_slab", p, dz, 2)


def _gwall(m, r, bad, box, cx, cy, ang, L):
    """low plaster garden wall parallel to a line of direction `ang` through (cx, cy),
    gate gap in the middle, concrete cap on top; pieces that hit a building or a lane
    are cut away"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    seg = (L - GATE_W) / 2
    col = WALL_C[r.randrange(len(WALL_C))]
    for sgn in (-1, 1):
        u = sorted((sgn * GATE_W / 2, sgn * (GATE_W / 2 + seg)))
        p = (cx + ca * u[0], cy + sa * u[0])
        q = (cx + ca * u[1], cy + sa * u[1])
        line = LineString([p, q])
        for g in _parts(line.buffer(WALL_T / 2, cap_style=2), bad, box):
            x0, y0, x1, y1 = g.bounds
            z0 = min(ground(x0, y0), ground(x1, y1)) - .1
            z1 = max(ground(x0, y0), ground(x1, y1)) + WALL_H
            m.prism("plaster", list(g.exterior.coords)[:-1], z0, z1 - .07, color=col)
            for cg in _parts(g.buffer(.03), bad, box):      # cap: also kept off lanes
                m.prism("concrete", list(cg.exterior.coords)[:-1], z1 - .07, z1, color=CAP_C)


def _line(m, x, y, ang, L, h=2.0):
    """clothes line: two steel poles and a slightly sagging wire between them"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ends = []
    for sgn in (-1, 1):
        px, py = x + ca * sgn * L / 2, y + sa * sgn * L / 2
        z = ground(px, py)
        m.tube("metal_dark", [(px, py, z - .05), (px, py, z + h)], .03, 6, color="#4c4f52")
        ends.append((px, py, z))
    m.tube("metal", [(ends[0][0], ends[0][1], ends[0][2] + h - .02),
                     (x, y, (ends[0][2] + ends[1][2]) / 2 + h - .18),
                     (ends[1][0], ends[1][1], ends[1][2] + h - .02)], .008, 4, color="#84878a")


def _road_ang(line, loc):
    """direction in degrees of the segment of `line` that contains arclength `loc`"""
    co = list(line.coords)
    cum = 0.0
    for i in range(len(co) - 1):
        (x0, y0), (x1, y1) = co[i], co[i + 1]
        seg = math.hypot(x1 - x0, y1 - y0)
        if loc <= cum + seg + 1e-9:
            return math.degrees(math.atan2(y1 - y0, x1 - x0))
        cum += seg
    return math.degrees(math.atan2(co[-1][1] - co[-2][1], co[-1][0] - co[-2][0]))


def _village_road(cell, ids):
    """the service road that actually runs past the old house rows"""
    vill = [Point(b["centre"]) for b in D.in_cell("buildings", cell) if b["id"] in ids]
    near = cell_box(cell).buffer(30)
    roads = [RO.line(r) for r in RO.drivable() if RO.line(r).intersects(near)]
    return min(roads, key=lambda L: min(L.distance(c) for c in vill))


def build(cell, m, lod):
    if lod > 0:
        return                                    # far view: the ground modules carry it
    sf = _sf(cell)
    bad = _bad(cell)
    box = cell_box(cell).buffer(1.0)
    r = rng(cell, "c35_23")

    # ---- the old house rows along Topolnica: low garden wall at the plot edge,
    #      gate, dirt path to the door, clothes line in the yard
    ids = ("w315556645", "w315556646", "w315556647", "w315556653", "w315556649")
    road = _village_road(cell, ids)
    for b in D.in_cell("buildings", cell):
        if b["id"] not in ids:
            continue
        c = Point(b["centre"])
        loc = road.project(c)
        if loc < 1 or loc > road.length - 1:      # projection clamped at the end: not on this street
            continue
        rp = road.interpolate(loc)
        d = math.dist((c.x, c.y), (rp.x, rp.y))
        if d < 6 or d > 24:
            continue
        ang = _road_ang(road, loc)
        off = 5.2                                  # wall this far out from the road centre
        ux, uy = (c.x - rp.x) / d, (c.y - rp.y) / d
        wx, wy = rp.x + ux * off, rp.y + uy * off
        _gwall(m, r, bad, box, wx, wy, ang, min(b["box"][0] + 4, 11))
        _trail(m, bad, box, (wx, wy), (c.x, c.y), w=1.5)
        mid = ((wx + c.x) / 2, (wy + c.y) / 2)
        ca, sa = math.cos(math.radians(ang + 90)), math.sin(math.radians(ang + 90))
        poles = [(mid[0] + ca * s * 2.5, mid[1] + sa * s * 2.5) for s in (-1, 1)]
        if all(box.contains(Point(*p)) and not bad.contains(Point(*p)) for p in poles + [mid]):
            _line(m, mid[0], mid[1], ang + 90, 5.0)

    # ---- desire lines in the blk 53 / 53А / 137 courtyard, footway to the slabs
    slabs = {b["id"]: b for b in D.in_cell("buildings", cell)
             if b["id"] in ("w166930564", "w166930544", "w166928266")}
    for sid, p in (("w166930564", (5286, 3086)), ("w166930544", (5326, 3072)), ("w166928266", (5387, 3087))):
        b = slabs.get(sid)
        if b is None:
            continue
        c = Point(b["centre"])
        q = nearest_points(LineString([p, (c.x, c.y)]), b.poly())[1]
        _trail(m, bad, box, p, (q.x, q.y), w=1.8)
    _trail(m, bad, box, (5354, 3098), (5343, 3066), w=1.6)

    # ---- school yard: a paved strip inside the west fence
    sch = sf.get("yard")
    if sch is not None:
        x0, y0, x1, y1 = sch.bounds
        if x1 - x0 > 20 and y1 - y0 > 12:
            _paved(m, bad, box, sbox(x0, y0 + 4, x0 + 3.2, y1 - 4).intersection(sch))


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "c35_23p")
    out = []
    # benches under the trees along the footway and around the blocks
    trees = [p for p in D.points.get("tree", ()) if p["cell"] == cell]
    for p in trees:
        if len(out) >= 12:
            break
        if r.random() > .3:
            continue
        x, y = p["x"], p["y"]
        a = r.uniform(0, 360)
        bx2, by2 = x + math.cos(math.radians(a)) * 1.6, y + math.sin(math.radians(a)) * 1.6
        c = _cls(sf, bx2, by2)
        if not _free(sf, bx2, by2) or c not in ("grass", "pavement", "path_paved", "yard"):
            continue
        z = ground(bx2, by2) + _DZ.get(c, .06)
        rot = math.degrees(math.atan2(y - by2, x - bx2)) + 180   # back to the tree
        out.append(("furniture/bench_iron" if r.random() < .5 else "furniture/bench",
                    bx2, by2, z, rot, .95 + .1 * r.random()))
    # bike racks at the school gate
    for x, y in ((5281, 3141), (5284, 3137)):
        c = _cls(sf, x, y)
        if _free(sf, x, y) and c in ("yard", "pavement", "grass", "path_paved"):
            out.append(("furniture/bike_rack", x, y, ground(x, y) + _DZ.get(c, .06), r.uniform(0, 180), 1.0))
    return out