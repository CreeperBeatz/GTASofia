"""c32_03 (Izgrev): the courtyard between the north blocks and the big grass park in
the south. Sandbox, picnic table and a clothesline in the courtyard; a gravel footpath
with benches and a table across the park. lod 0 only (lod 1 adds nothing)."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as shbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
import ks.roads as R

CELL = "c32_03"

# ---- named sizes ------------------------------------------------------------------
PATH_W = 1.2          # gravel footpath width
PATH_DZ = 0.10        # laid just above grass (.06), under pavement (.13)
BOX_S = 2.2           # sandbox outer size
BOX_T = 0.20          # sandbox wall thickness
BOX_H = 0.38          # sandbox wall height
SAND_DZ = 0.30        # sand surface inside the frame
LINE_H = 1.8          # clothesline post height
LINE_SAG = 0.07       # how much the wires sag between posts
CLOTH = ("#b9c4cc", "#c9b8a8", "#a8b0a0", "#c4b8c0", "#d0c8b8", "#9fb0bc", "#b8a898")
BENCH_FROM_TREE = 1.8

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_WALKABLE = ("grass", "yard", "wood", "bare", "path_unpaved", "path_paved",
             "pavement", "flowerbed", "industrial")

# the footpath itself, so furniture keeps clear of it
PATHS = (((4706, -852), (4722, -845), (4740, -840), (4758, -834), (4772, -828)),)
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
    _, blds, lanes, b, walk = _prep()
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(walk).intersection(b)
    if g.is_empty: return
    m.drape("gravel", g, dz=PATH_DZ, step=2)

def _off_path(x, y, gap=PATH_CLEAR):
    return all(Point(x, y).distance(LineString(p)) > gap for p in PATHS)

def _sandbox(m, x, y):
    """wooden frame with sand inside, the classic courtyard sandbox"""
    if not _clear(x, y): return
    z = _z(x, y)
    h = BOX_S / 2
    for cx, cy, sx, sy in ((x, y - h + BOX_T / 2, BOX_S, BOX_T), (x, y + h - BOX_T / 2, BOX_S, BOX_T),
                           (x - h + BOX_T / 2, y, BOX_T, BOX_S - 2 * BOX_T), (x + h - BOX_T / 2, y, BOX_T, BOX_S - 2 * BOX_T)):
        m.box("wood", (cx, cy, z + BOX_H / 2), (sx, sy, BOX_H), color="#8a6a42")
    s = h - BOX_T
    m.polygon("sand", [(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)], z + SAND_DZ, color="#cbb894")

def _clothesline(m, x0, y0, x1, y1, r):
    """two wooden posts, two sagging wires, a few pieces of laundry on them"""
    if not (_clear(x0, y0) and _clear(x1, y1)): return
    z0, z1 = _z(x0, y0), _z(x1, y1)
    for x, y, z in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(x, y, z - 0.05), (x, y, z + LINE_H)], 0.045, 6, "#7a6a52")
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(3, int(L / 0.8))
    for w in range(2):                                  # two wires, 45 cm apart
        h = LINE_H - 0.12 - w * 0.45
        pts = []
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            z = z0 + (z1 - z0) * t + h - LINE_SAG * math.sin(math.pi * t)
            pts.append((x, y, z))
        m.tube("metal_dark", pts, 0.012, 4, "#4a4d50")
        if w: continue
        for _ in range(r.randrange(2, 5)):              # laundry on the upper wire
            t = r.uniform(0.12, 0.88)
            x, y, z = pts[min(int(t * n), n)]
            cw, cl = r.uniform(0.5, 0.9), r.uniform(0.65, 1.05)
            col = CLOTH[r.randrange(len(CLOTH))]
            dx, dy = (x1 - x0) / L * cw / 2, (y1 - y0) / L * cw / 2
            m.quad("fabric", (x - dx, y - dy, z - 0.02), (x + dx, y + dy, z - 0.02),
                   (x + dx, y + dy, z - cl), (x - dx, y - dy, z - cl), col)

# ---- the geometry itself ----------------------------------------------------------
def build(cell, m, lod):
    if lod >= 1: return                       # nothing extra at distance
    if cell != CELL: return
    r = rng(CELL, "detail")
    # courtyard between the blocks: sandbox, clothesline
    _sandbox(m, 4734, -928)
    _clothesline(m, 4724, -906, 4734, -906, r)
    # footpath across the south park, west to east
    for p in PATHS: _path(m, p)

def place(cell):
    if cell != CELL: return
    r = rng(CELL, "detail")
    out = []

    def ok(x, y, gap=2.0):
        if not _clear(x, y) or not _off_path(x, y): return False
        return all(math.dist((x, y), q) > gap for q in out)

    # ---- courtyard: picnic table and a bench facing the sandbox
    for x, y in ((4752, -926),):
        if ok(x, y):
            out.append((x, y))
            yield "furniture/picnic_table", x, y, _z(x, y), r.uniform(0, 180), 1.0
    for x, y, fx, fy in ((4744, -922, 4734, -928), (4740, -930, 4734, -928)):
        if ok(x, y, 1.5):
            out.append((x, y))
            rot = math.degrees(math.atan2(fy - y, fx - x))
            yield "furniture/bench", x, y, _z(x, y), rot + r.uniform(-4, 4), r.uniform(0.92, 1.08)

    # ---- park: table and benches beside the new footpath
    for x, y in ((4712, -853), (4750, -833)):
        if ok(x, y):
            out.append((x, y))
            yield "furniture/picnic_table", x, y, _z(x, y), r.uniform(0, 180), 1.0
    for x, y in ((4734, -836), (4760, -831)):
        if ok(x, y, 1.5):
            out.append((x, y))
            rot = math.degrees(math.atan2(-840 - y, 4740 - x)) if x < 4740 else math.degrees(math.atan2(-834 - y, 4758 - x))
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