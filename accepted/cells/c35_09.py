"""c35_09 — Geo Milev South, west cell: the MFA ring, the anthropology museum and the
park strip along Tsarigradsko. The ground modules draw the paved footway through the
park and the mapped yard/grass/wood; this file adds what people actually leave on the
grass: worn dirt shortcuts between the footway, the MFA yard and the museum forecourt,
a gravel pad where the shortcuts meet, and the benches / bins / racks that make the
walk readable. Muted earth colours, everything hugs the terrain."""
import math
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---- colours (muted, dry Sofia summer) ------------------------------------------
SOIL = "#a4906c"          # worn dirt shortcut
SOIL_D = "#96825f"        # darker rutted centre
GRAVEL = "#b3ab99"        # gravel pad at the junctions
PATH_W = 2.0              # main shortcut width
BRANCH_W = 1.5            # side branches
DZ = 0.09                 # above the terrain (grass drapes at 0.06)

# the paved park footway passes (5300,288); shortcuts leave it towards the MFA yard
# (west side of the ring) and the museum forecourt on the north side of the road
MAIN = [(5301, 292), (5305, 305), (5309, 320), (5311, 335), (5312, 347), (5313, 358)]
BRANCH_N = [(5312, 347), (5317, 351), (5320, 352)]                        # to the MFA west door
MUSEUM = [(5389, 240), (5394, 242), (5398, 244)]                          # along the museum forecourt
JUNCTIONS = [(5301, 292), (5312, 347), (5390, 241)]                       # gravel pads here

BENCHES = [(5297, 293, 230), (5309, 341, 0), (5316, 356, 180)]            # x, y, rot (towards the path)
BINS = [("bin_steel", 5314, 351, 0), ("bin_steel", 5391, 243, 0),
        ("container_green", 5307, 344, 20)]
BIKES = [(5317, 360, 90)]


def _bldgs(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return [b for b in D.buildings if b.poly().intersects(sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30))]


def _ok(blds, x, y, gap=0.35):
    """not in a traffic lane, not inside a building footprint"""
    if RO.in_lane(x, y, gap):
        return False
    p = Point(x, y)
    return not any(b.poly().covers(p) for b in blds)


def _zg(x, y):
    return float(ground(x, y))


def _path(m, pts, w, color=SOIL):
    m.ribbon("soil", pts, w, z=lambda xs, ys: ground(xs, ys) + DZ, color=color)


def build(cell, m, lod):
    r = rng(cell, "paths")
    # worn dirt shortcuts across the park grass, slight width wobble per segment
    for pts, w in ((MAIN, PATH_W), (BRANCH_N, BRANCH_W), (MUSEUM, BRANCH_W)):
        if lod >= 1 and pts is MAIN:
            pts = pts[::2] + ([pts[-1]] if len(pts) % 2 == 0 else [])
        _path(m, pts, w * r.uniform(0.9, 1.1))
        # darker rutted centre line of the main shortcut
        if pts is MAIN and lod == 0:
            _path(m, pts, w * 0.35, color=SOIL_D)
    # gravel pads where paths meet (slightly irregular, deterministic)
    for x, y in JUNCTIONS:
        ring = [(x + (1.6 + r.uniform(-0.3, 0.3)) * math.cos(a),
                 y + (1.3 + r.uniform(-0.3, 0.3)) * math.sin(a))
                for a in [2 * math.pi * k / 7 for k in range(7)]]
        m.polygon("gravel", ring, z=lambda xs, ys: ground(xs, ys) + DZ + 0.02, color=GRAVEL)


def place(cell):
    blds = _bldgs(cell)
    for x, y, rot in BENCHES:
        if _ok(blds, x, y):
            yield "furniture/bench_iron", x, y, _zg(x, y) + 0.06, rot + rng(x, y, "br").uniform(-5, 5), 1.0
    for name, x, y, rot in BINS:
        if _ok(blds, x, y, 0.6):
            yield "furniture/" + name, x, y, _zg(x, y) + 0.06, rot + rng(x, y, "bn").uniform(-6, 6), 1.0
    for x, y, rot in BIKES:
        if _ok(blds, x, y, 0.6):
            yield "furniture/bike_rack", x, y, _zg(x, y) + 0.06, rot, 1.0