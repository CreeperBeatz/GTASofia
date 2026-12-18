"""кв. Полигона, cell c47_00: the 2000s wave around the two 1982 EPP towers.
Hand details the mapped data has no class for: worn dirt desire lines between the
playground, the private car parks and the pavements, the sheet-steel hoarding of the
two landuse=construction sites, and the street furniture OSM never mapped here
(benches by the playground, bins at the block doors, bollards at the car park gate)."""
import json
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks.data import D, DATA, ground, surfaces
from ks import roads as R

# ---- anchors read off the map data (areas.json / points.json of this region)
PLAYGROUND = (7627, -1448)          # w862836977 leisure=playground
PARK_W = (7651, -1442)              # w387326714, бл.35 side
PARK_S = (7679, -1557)              # w908987189
PARK_E = (7753, -1458)              # w908987202
GATE = (7706.67, -1548.35)          # parking_entrance point
MEADOW = (7725, -1466)              # w1235287461 natural=grassland
SITES = ((7667, -1527), (7723, -1529))   # w1235287463, w1235287464 landuse=construction
TOWERS = ("w224214838", "w224204140")    # the two 18fl EPP towers, doors face these

_cache = {}


def _lanes(cell):
    if cell not in _cache:
        _cache[cell] = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                          for r in R.drivable() if not r["tunnel"] and not r["bridge"]])
    return _cache[cell]


def _buildings(cell):
    if (cell, "b") not in _cache:
        _cache[(cell, "b")] = [(b.id if hasattr(b, "id") else b["id"],
                                Polygon(b["ring"] if isinstance(b, dict) else b.ring))
                               for b in D.in_cell("buildings", cell)]
    return _cache[(cell, "b")]


def _free(cell, x, y, gap=.4):
    """Nowhere a person or a bench may stand: not in a lane, not inside a building."""
    if R.in_lane(x, y, .3):
        return False
    for _id, poly in _buildings(cell):
        if poly.buffer(-gap).contains(Point(x, y)):
            return False
    return True


def _pavement(cell):
    return surfaces(cell).get("pavement")


def _nearest(geom, pt):
    if geom is None or geom.is_empty:
        return None
    from shapely.ops import nearest_points
    return nearest_points(geom, Point(pt))[1].coords[0]


def _path(m, cell, a, b, w=1.1, mat="soil", dz=.05, tint="#e8e6e2"):
    """A worn desire line from a to b, clipped where a car would drive through it."""
    g = LineString([a, b]).buffer(w, cap_style=2).difference(_lanes(cell))
    if g.is_empty or g.area < 1:
        return
    m.drape(mat, g, dz, 4, tint)


def _door(cell, bid, out=3.2):
    """A point `out` m in front of the most street-facing non-party wall of a building."""
    b = next(bb for bb in D.in_cell("buildings", cell) if (bb["id"] if isinstance(bb, dict) else bb.id) == bid)
    ring = b["ring"]; edges = b["edges"]
    cands = [e for e in edges if (e.get("party") or 0) < .5 and e["len"] > 4]
    e = min(cands, key=lambda e: e.get("road_dist") or 99) if cands else min(edges, key=lambda e: e.get("road_dist") or 99)
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    n = e.get("normal") or (0, -1)
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    return mx + n[0] * out, my + n[1] * out


def _hoarding(m, cell, ring, gate_i):
    """Sheet-steel construction hoarding: grey-green panels on concrete feet, one gate gap."""
    lanes = _lanes(cell)
    pts = list(ring)
    n = len(pts)
    run = []
    for i in range(n):
        if i == gate_i % n:
            if run:
                _hoard_run(m, run); run = []
            continue
        a = pts[i]; b = pts[(i + 1) % n]
        L = math.dist(a, b)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if L < 2.5 or not _free(cell, *mid) or lanes.covers(Point(*mid)):
            if run:
                _hoard_run(m, run); run = []
            continue
        run.append((a, b, L))
    if run:
        _hoard_run(m, run)


def _hoard_run(m, run):
    for a, b, L in run:
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        zg = ground(mx, my)
        m.box("metal", (mx, my, zg + .95), (L + .04, .05, 1.8), ang, color="#9aa09c")     # the sheeting
        m.box("concrete", (a[0], a[1], zg + .12), (.5, .3, .24), ang)                     # a foot at each corner post


def build(cell, m, lod):
    if lod:
        return                                  # far tiles keep the clean mapped ground
    pav = _pavement(cell)

    # ---- desire lines: car parks and playground to the nearest pavement, tower doors to the parkings
    for a in (PLAYGROUND, PARK_W, PARK_S, PARK_E):
        q = _nearest(pav, a)
        if q and math.dist(a, q) < 90:
            _path(m, cell, a, q, 1.2)
    _path(m, cell, PLAYGROUND, _door(cell, TOWERS[0], 4.5), 1.0)
    _path(m, cell, PARK_W, _door(cell, "w224204085", 4.0), 1.0)
    _path(m, cell, MEADOW, _nearest(pav, MEADOW) or MEADOW, .9, tint="#eae8e4")

    # ---- the two construction sites get their hoarding (barriers module has nothing here)
    try:
        areas = json.load(open(DATA + "areas.json"))
        k = 0
        for a in areas:
            if a["cell"] == cell and a["kind"] == "landuse=construction":
                _hoarding(m, cell, a["ring"], 2 + k); k += 1
    except (OSError, ValueError):
        pass


def place(cell):
    """Street furniture the map data does not contain for this cell."""
    pav = _pavement(cell)
    z = lambda x, y: ground(x, y) + (.13 if pav and pav.contains(Point(x, y)) else .02)

    # benches facing the playground, under its fence line
    pg = Point(PLAYGROUND)
    for i, (dx, dy, rot) in enumerate(((-9, 2, 0), (-8.5, -3.5, 25), (2, 9.5, 180))):
        x, y = PLAYGROUND[0] + dx, PLAYGROUND[1] + dy
        if _free(cell, x, y):
            yield "furniture/bench", x, y, z(x, y), rot, .95

    # bins at the doors of the three mapped blocks
    for bid in ("w224214838", "w224204085", "w224204313", "w1235287468"):
        x, y = _door(cell, bid, 2.6)
        if _free(cell, x, y):
            yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0

    # a line of bollards across the car park gate
    gx, gy = GATE
    for i in range(-2, 3):
        x, y = gx + i * 1.4, gy
        if _free(cell, x, y):
            yield "furniture/bollard_stone" if i % 2 else "furniture/bollard", x, y, z(x, y), 0, 1.0

    # two benches in the unmapped meadow by the east car park, one by the bus route
    for x, y, rot in ((MEADOW[0] + 6, MEADOW[1] - 2, 210), (MEADOW[0] - 4, MEADOW[1] + 5, 150)):
        if _free(cell, x, y):
            yield "furniture/bench_iron", x, y, z(x, y), rot, 1.0

    # a hydrant and a post box where a new quarter needs them
    x, y = _door(cell, "w224204140", 7.0)
    if _free(cell, x, y):
        yield "furniture/hydrant", x, y, z(x, y), 0, 1.0
    x, y = _door(cell, "w224204085", 5.5)
    if _free(cell, x, y):
        yield "furniture/postbox", x, y, z(x, y), 90, 1.0