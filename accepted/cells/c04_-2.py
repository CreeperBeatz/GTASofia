"""c04_-2: quiet houses on Българска легия / Родопски извор and the wooded hillside
park east of them (the road Родопски извор cuts through the wood).

What the generic modules leave empty here:
- the wood has no paths at all: people walk in along and through it. Worn dirt
  desire lines (1.3 m) from the bus stop and the road to the mapped info board,
  and across the wood towards the service road in the north-east.
- no bench anywhere in the cell: one by the info board, one at the bus stop,
  a picnic table in the clearing by the board.
"""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

W = 1.3            # path width, m
DZ = 0.09          # worn dirt on top of the grass drape (grass = 0.06)

# desire lines through the wood (hand-placed anchors, metres)
PATHS = [
    [(-893.5, -1943.0), (-889.0, -1925.0), (-885.5, -1900.0), (-883.5, -1880.0), (-882.5, -1860.0)],   # bus stop -> board
    [(-882.5, -1858.6), (-866.0, -1850.0), (-845.0, -1850.0), (-825.0, -1853.0), (-806.0, -1851.0)],   # board -> service road
    [(-872.0, -1836.0), (-850.0, -1830.0), (-828.0, -1833.0), (-808.0, -1838.0)],                       # across the wood
]

BOARD = (-882.5, -1858.6)
BUS = (-894.6, -1944.5)


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.contains(p): return k
    return None


def _path(m, sf, pts, width=W):
    """Worn dirt strip along pts, only where the ground is wood / grass / bare."""
    line = LineString(pts)
    n = max(2, int(line.length / 1.5))
    prev = None
    for i in range(n + 1):
        x, y = line.interpolate(min(i * 1.5, line.length)).coords[0]
        c = _cls(sf, x, y)
        good = c in ("wood", "grass", "bare", "yard")
        if prev and good and prev[2] in ("wood", "grass", "bare", "yard"):
            (x0, y0, _), (x1, y1, _c), w2 = prev, (x, y, c), width
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy) or 1e-9
            nx, ny = -dy / L * w2 / 2, dx / L * w2 / 2
            z0, z1 = ground(x0, y0) + DZ, ground(x1, y1) + DZ
            m.quad("soil", (x0 - nx, y0 - ny, z0), (x1 - nx, y1 - ny, z1),
                   (x1 + nx, y1 + ny, z1), (x0 + nx, y0 + ny, z0))
        prev = (x, y, c) if good else None


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    for pts in PATHS:
        _path(m, sf, pts)
    # a gravel patch under the bench by the board: somewhere people stand and look
    m.quad("gravel", (BOARD[0] - 1.6, BOARD[1] - 1.0, ground(*BOARD) + .10),
           (BOARD[0] + 1.8, BOARD[1] - 1.2, ground(BOARD[0] + 1.8, BOARD[1]) + .10),
           (BOARD[0] + 1.6, BOARD[1] + 1.2, ground(BOARD[0] + 1.6, BOARD[1] + 1.2) + .10),
           (BOARD[0] - 1.8, BOARD[1] + 1.0, ground(BOARD[0] - 1.8, BOARD[1] + 1.0) + .10))


def _pavement_near(sf, x, y, rad=6.0):
    """first pavement / path point within rad of (x, y), else None"""
    best, bd = None, rad
    g = sf.get("pavement")
    if g is None: return None
    for a in range(0, 360, 30):
        for rr in [rad * .5, rad * .8, rad]:
            xx, yy = x + rr * math.cos(math.radians(a)), y + rr * math.sin(math.radians(a))
            if g.contains(Point(xx, yy)) and not R.in_lane(xx, yy, .3):
                d = math.hypot(xx - x, yy - y)
                if d < bd: best, bd = (xx, yy), d
    return best


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "detail")
    # bench and picnic table by the info board in the wood
    bx, by = BOARD[0] + 2.2, BOARD[1] - 1.6
    if _cls(sf, bx, by) in ("wood", "grass"):
        yield "furniture/bench", bx, by, ground(bx, by) + .06, 200.0 + r.uniform(-6, 6), 1.0
    px, py = BOARD[0] - 2.6, BOARD[1] - 2.2
    if _cls(sf, px, py) in ("wood", "grass"):
        yield "furniture/picnic_table", px, py, ground(px, py) + .06, r.uniform(0, 180), 1.0
    # bench + bin at the bus stop, on the pavement beside it
    q = _pavement_near(sf, BUS[0], BUS[1], 5.0)
    if q:
        x, y = q
        rot = math.degrees(math.atan2(BUS[1] - y, BUS[0] - x))     # towards the stop
        yield "furniture/bench_iron", x, y, ground(x, y) + .13, rot, 1.0
        yield "furniture/bin_steel", x + 1.6, y - 1.2, ground(x + 1.6, y - 1.2) + .13, 0, 1.0