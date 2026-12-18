"""c-1_35: the village heart of Lyulin 1 - old houses with deep yards, the brick
blocks of the 60s, the new builds on the north slope, the park and the wood.
Worn dirt paths from doors to kerbs, a footpath into the wood, park furniture.
Standalone file: no imports from other cell/landmark modules.
"""
import math
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-1_35"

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
    # a footpath into the wood, from the park up the north slope
    r = rng(CELL, "woodpath")
    pts = [(-1856.0, 5452.0)]
    for x, y in [(-1872, 5470), (-1890, 5492), (-1908, 5516), (-1926, 5538), (-1944, 5556), (-1958, 5570)]:
        pts.append((x + r.uniform(-2, 2), y + r.uniform(-2, 2)))
    x0, y0, x1, y1 = _bounds()
    g = LineString(pts).buffer(.8, cap_style=2, join_style=2).intersection(sbox(x0 + 2.2, y0 + 2.2, x1 - 2.2, y1 - 2.2))
    if not g.is_empty and g.area > 1:
        m.drape("soil", g, .085, 3.0)   # above the wood drape (.06)


# ---------------------------------------------------------------- furniture
def place(cell):
    r = rng(cell, "place")
    # ---- the park around the playground: benches looking at it, picnic tables, bins
    pc = (-1847, 5433)
    for x, y in [(-1862, 5418), (-1852, 5414), (-1838, 5414), (-1828, 5420), (-1826, 5444), (-1836, 5450), (-1862, 5446), (-1866, 5432)]:
        if _free(x, y):
            yield "furniture/bench", x, y, _z(x, y), _face(x, y, *pc) + r.uniform(-7, 7), 1.0
    for x, y in [(-1858, 5424), (-1832, 5442)]:
        if _free(x, y):
            yield "furniture/picnic_table", x, y, _z(x, y), r.uniform(0, 180), 1.0
    for x, y in [(-1855, 5416), (-1830, 5418), (-1842, 5450)]:
        if _free(x, y):
            yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    if _free(-1849, 5413):
        yield "furniture/info_board", -1849, 5413, _z(-1849, 5413), 180.0 + r.uniform(-6, 6), 1.0
    # ---- the wood: a bench and a bin where the footpath enters
    for x, y in [(-1926, 5538), (-1944, 5556)]:
        if _free(x, y):
            yield "furniture/bench", x, y, _z(x, y), _face(x, y, -1908, 5516) + r.uniform(-10, 10), 1.0
    if _free(-1935, 5547):
        yield "furniture/bin_steel", -1935, 5547, _z(-1935, 5547), r.uniform(0, 360), 1.0
    # ---- garage rows: bins at the yard mouth
    for x, y in [(-1901.5, 5452.0), (-1899.0, 5493.0), (-1874.0, 5415.0)]:
        if _free(x, y):
            yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    # ---- the new builds on the north slope: a bin and a bench at the first court
    for x, y in [(-1879.0, 5508.0), (-1848.0, 5502.0)]:
        if _free(x, y):
            yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    if _free(-1883.0, 5506.0):
        yield "furniture/bench", -1883.0, 5506.0, _z(-1883.0, 5506.0), r.uniform(0, 180), 1.0
    # ---- village street: benches where the pavements widen
    for x, y in [(-1963.0, 5412.0), (-1941.0, 5420.0), (-1907.0, 5405.0)]:
        if _free(x, y):
            yield "furniture/bench", x, y, _z(x, y), _face(x, y, x + 1, y) + r.uniform(-6, 6), 1.0


def build(cell, m, lod):
    _paths(m, lod)