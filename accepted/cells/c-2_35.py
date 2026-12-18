"""c-2_35: the south-east edge of Lyulin 1 where the old village meets the 2000s
blocks along bul. Slivnica. Worn dirt paths from the village doors to the street,
furniture for the two parks and the metro plazas, a working yard at the warehouse.
Standalone file: no imports from other cell/landmark modules.
"""
import math
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-2_35"

_DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "wood": .06, "yard": .06,
       "playground": .06, "flowerbed": .06, "parking": .0, "industrial": .0, "carriageway": .0}
_SF = None
_HB = None


def _bounds():
    return D.cells[CELL]["bounds"]


def _sf():
    global _SF
    if _SF is None:
        _SF = surfaces(CELL)
    return _SF


def _cls(x, y):
    p = Point(x, y)
    for k, g in _sf().items():
        if g.contains(p):
            return k
    return "grass"


def _hblocks():
    global _HB
    if _HB is None:
        x0, y0, x1, y1 = _bounds()
        near = sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
        _HB = [b.poly() for b in D.buildings if b.poly().intersects(near)]
    return _HB


def _free(x, y, pad=.0):
    """A small object may stand here: out of the lanes, out of buildings, inside the cell."""
    x0, y0, x1, y1 = _bounds()
    if not (x0 + 1 <= x <= x1 - 1 and y0 + 1 <= y <= y1 - 1):
        return False
    if R.in_lane(x, y, .35):
        return False
    p = Point(x, y)
    return all(not g.buffer(-.3 - pad).contains(p) for g in _hblocks())


def _z(x, y):
    return float(ground(x, y)) + _DZ.get(_cls(x, y), .06)


def _face(x, y, cx, cy):
    return math.degrees(math.atan2(cy - y, cx - x))


# ---------------------------------------------------------------- worn paths
def _paths(m, lod):
    """Dirt strips from the village doors to the kerb: the yards here are walked, not mown."""
    if lod:
        return
    roads = {r.get("name"): r for r in D.roads if r.get("name")}
    for b in D.in_cell("buildings", CELL):
        if b.get("kind") not in ("house", "residential", "yes", "apartments") or b["levels"] > 3:
            continue
        r = rng(b["id"], "path")
        if r.random() < .22:
            continue
        cands = [e for e in b["edges"] if e.get("road") and e["party"] < .5 and e["len"] > 5 and e.get("road_dist", 99) < 30]
        if not cands:
            continue
        e = min(cands, key=lambda e: e.get("road_dist", 99))
        rec = roads.get(e["road"]) or {}
        w2 = rec.get("width", 7) / 2
        ring = b["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        L = e["len"]
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        u0 = (.35 + .3 * r.random()) * L
        s0 = (p[0] + dx * u0, p[1] + dy * u0)
        end_d = max(2.0, e["road_dist"] - w2 - 1.4)
        n = e["normal"]
        pts = [s0]
        for i in range(1, 5):
            d = end_d * i / 4
            lat = (r.random() - .5) * 1.0 * math.sin(math.pi * i / 4)
            pts.append((s0[0] + n[0] * d - dy * lat, s0[1] + n[1] * d + dx * lat))
        x0, y0, x1, y1 = _bounds()
        g = LineString(pts).buffer(.65, cap_style=2, join_style=2).intersection(sbox(x0 + 2.2, y0 + 2.2, x1 - 2.2, y1 - 2.2))
        if g.is_empty or g.area < 1:
            continue
        m.drape("soil", g, .085, 2.5)   # above the grass drape (.06) or it vanishes under it


# ---------------------------------------------------------------- furniture
def place(cell):
    r = rng(cell, "place")
    # ---- the little park by metro Люлин VIII: benches around the edge, two bins
    pc = (-2166, 5429)
    for x, y in [(-2181, 5419), (-2174, 5412), (-2160, 5411), (-2149, 5418), (-2146, 5430), (-2152, 5441)]:
        if _free(x, y):
            yield "furniture/bench", x, y, _z(x, y), _face(x, y, *pc) + r.uniform(-6, 6), 1.0
    for x, y in [(-2178, 5415), (-2150, 5436)]:
        if _free(x, y):
            yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    # ---- metro plazas: a few benches, bins, bike racks, bollards at the open edge
    for mx, my in [(-2094.92, 5545.13), (-2120.94, 5581.82)]:
        for i, a in enumerate((200, 250, 300, 340)):
            x = mx + 6.5 * math.cos(math.radians(a))
            y = my + 6.5 * math.sin(math.radians(a))
            if _free(x, y):
                yield "furniture/bollard", x, y, _z(x, y), 0.0, 1.0
        for a in (160, 20):
            x = mx + 9.0 * math.cos(math.radians(a))
            y = my + 9.0 * math.sin(math.radians(a))
            if _free(x, y):
                yield "furniture/bench", x, y, _z(x, y), _face(x, y, mx, my) + r.uniform(-8, 8), 1.0
            x = mx + 11.0 * math.cos(math.radians(a + 8))
            y = my + 11.0 * math.sin(math.radians(a + 8))
            if _free(x, y):
                yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
        x = mx + 8.0 * math.cos(math.radians(90))
        y = my + 8.0 * math.sin(math.radians(90))
        if _free(x, y):
            yield "furniture/bike_rack", x, y, _z(x, y), r.uniform(0, 180), 1.0
    # ---- bus stops: bins a few steps off the shelter
    for bx, by in [(-2112.62, 5416.41), (-2116.02, 5540.94)]:
        for dx, dy in ((2.6, -2.2), (-2.4, -2.6)):
            x, y = bx + dx, by + dy
            if _free(x, y):
                yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    # ---- shops on Slivnica: bins and a rack at the kerb side of the pavement
    for x, y in [(-2057.5, 5423.5), (-2062.0, 5427.0), (-2068.0, 5431.5), (-2035.0, 5441.0)]:
        if _free(x, y):
            yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    # ---- warehouse yard: containers and a few bins by the loading side
    for x, y in [(-2166.0, 5549.0), (-2163.0, 5553.5), (-2159.5, 5557.0)]:
        if _free(x, y, .3):
            yield "furniture/container", x, y, _z(x, y), r.uniform(0, 180), 1.0
    for x, y in [(-2152.0, 5562.0), (-2148.0, 5546.0)]:
        if _free(x, y):
            yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    # ---- village: a bench and a bin where the path meets the street
    for x, y in [(-2014.0, 5462.0), (-2004.0, 5487.0), (-2016.0, 5560.0)]:
        if _free(x, y):
            yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    if _free(-2012.0, 5455.0):
        yield "furniture/bench", -2012.0, 5455.0, _z(-2012.0, 5455.0), 90.0 + r.uniform(-5, 5), 1.0


def build(cell, m, lod):
    _paths(m, lod)