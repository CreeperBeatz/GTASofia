"""c32_04 (Izgrev): the garden south of Latinka, the pool and the pitch west of it.
Gravel footpaths link garden - pool - pitch, picnic tables and benches stand on the
grass, a few benches under the mapped trees. lod 0 only (lod 1 adds nothing)."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as shbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
import ks.roads as R

CELL = "c32_04"

# ---- named sizes ------------------------------------------------------------------
PATH_W = 1.2          # gravel footpath width
PATH_DZ = 0.10        # laid just above grass (.06), under pavement (.13)
TABLE_SPOT = 2.0      # picnic table keeps this far from everything
BENCH_FROM_TREE = 1.8
SAND_DZ = 0.30

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
# surfaces a footpath may run over (nothing built, nothing wet, nothing played on)
_WALKABLE = ("grass", "yard", "wood", "bare", "path_unpaved", "path_paved",
             "pavement", "flowerbed", "industrial")

# the footpaths themselves, so furniture keeps clear of them
PATHS = (
    ((4704, -786), (4712, -776), (4722, -770), (4732, -762), (4740, -752)),
    ((4712, -776), (4703, -766), (4696, -756)),
    ((4686, -734), (4683, -726), (4678, -710), (4676, -698)),
    ((4689, -666), (4684, -652), (4683, -640)),
)
PATH_CLEAR = 1.5       # furniture stands this far from a path centre line

_cache = {}

def _prep():
    if "p" not in _cache:
        b = cell_box(CELL)
        blds = unary_union([Polygon(a["ring"]) for a in D.in_cell("buildings", CELL) if a.get("ring")])
        lanes = unary_union([R.line(r).buffer(r["width"] / 2, cap_style=2)
                             for r in R.drivable() if not r["bridge"] and R.line(r).intersects(b)]).intersection(b)
        sf = surfaces(CELL)
        walk = unary_union([sf[k] for k in _WALKABLE if sf.get(k) is not None]) if any(sf.get(k) for k in _WALKABLE) else shbox(*b.bounds)
        _cache["p"] = (sf, blds, lanes, b, walk)
    return _cache["p"]

def _cls(x, y):
    p = Point(x, y)
    for k, g in _prep()[0].items():
        if g is not None and g.covers(p): return k
    return None

def _z(x, y):
    return float(ground(x, y)) + _DZ.get(_cls(x, y), 0.0)

def _clear(x, y):
    """standing spot: inside the cell, off lanes and buildings, on quiet ground"""
    sf, blds, lanes, b, _ = _prep()
    p = Point(x, y)
    if not b.contains(p) or lanes.covers(p) or blds.covers(p): return False
    return _cls(x, y) not in ("building", "cut", "carriageway", "tram_bed", "water",
                              "parking", "pitch", "playground", "steps")

def _path(m, pts, w=PATH_W):
    """gravel footpath: buffered line clipped to walkable ground, off the lanes"""
    _, blds, lanes, b, walk = _prep()
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    g = g.intersection(walk).intersection(b)
    if g.is_empty: return
    m.drape("gravel", g, dz=PATH_DZ, step=2)

def _off_path(x, y, gap=PATH_CLEAR):
    return all(Point(x, y).distance(LineString(p)) > gap for p in PATHS)

# ---- the geometry itself ----------------------------------------------------------
def build(cell, m, lod):
    if lod >= 1: return                       # nothing extra at distance
    if cell != CELL: return
    # garden footpath: from the south-west corner up to the north-east, one branch west,
    # then pool and pitch links (the little street cuts the first in two, honestly)
    for p in PATHS: _path(m, p)

def place(cell):
    if cell != CELL: return
    r = rng(CELL, "detail")
    out = []

    def ok(x, y, gap=TABLE_SPOT):
        if not _clear(x, y) or not _off_path(x, y): return False
        return all(math.dist((x, y), q) > gap for q in out)

    # ---- picnic tables on the garden grass, a bin beside the first
    for x, y in ((4712, -779), (4704, -763), (4727, -772)):
        if ok(x, y):
            out.append((x, y))
            yield "furniture/picnic_table", x, y, _z(x, y), r.uniform(0, 180), 1.0
    if ok(4713.4, -779.6, 1.0) and _off_path(4713.4, -779.6, 1.2):
        out.append((4713.4, -779.6))
        yield "furniture/bin_steel", 4713.4, -779.6, _z(4713.4, -779.6), r.uniform(0, 360), 1.0

    # ---- benches by the pool, seats turned to the water
    for x, y, fx, fy in ((4674, -702, 4679, -692), (4686, -700, 4679, -692)):
        if ok(x, y, 1.2):
            out.append((x, y))
            rot = math.degrees(math.atan2(fy - y, fx - x))
            yield "furniture/bench", x, y, _z(x, y), rot + r.uniform(-4, 4), r.uniform(0.92, 1.08)

    # ---- benches under some of the mapped trees, sitter looks away from the trunk
    trees = [p for p in D.points.get("tree", ()) if p["cell"] == CELL]
    r.shuffle(trees)
    n = 0
    for p in trees:
        if n >= 9: break
        tx, ty = p["x"], p["y"]
        a = r.uniform(0, 2 * math.pi)
        x, y = tx + math.cos(a) * BENCH_FROM_TREE, ty + math.sin(a) * BENCH_FROM_TREE
        if not ok(x, y, 3.0): continue
        out.append((x, y)); n += 1
        rot = math.degrees(math.atan2(y - ty, x - tx))
        name = "furniture/bench_iron" if r.random() < 0.4 else "furniture/bench"
        yield name, x, y, _z(x, y), rot + r.uniform(-5, 5), r.uniform(0.92, 1.08)