"""c41_-7: Младост 1 бл. 69 / 70 (8-floor ЕПЖС panels, 1969/70), Резиденция Тера office on
бул. Андрей Сахаров, a small 2-fl brick building. What the generic modules leave empty:
the courtyards between the slabs and the residential street (worn footpaths from every
staircase to the pavement), the sculpture clearing in the forest edge, a bench by the
waste-container group. Everything stands on ground(x, y); nothing in a traffic lane."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c41_-7"
X0, Y0, X1, Y1 = D.cells[CELL]["bounds"]

# ---- sizes (m)
PATH_W = 1.7          # worn footpath width from a staircase
MAX_LEN = 13.0        # how far a footpath reaches before it hits the pavement / lane
STEP = 0.6            # sampling step along the footpath
DIRT_DZ = 0.09        # worn earth sits over the grass sheet (grass is at +0.06)


def _outward_normal(b, e):
    n = e.get("normal")
    if n: return n
    p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    d = (q[0] - p[0], q[1] - p[1]); L = math.hypot(*d) or 1.0
    return (d[1] / L, -d[0] / L)


def _walk_out(b, e, inside):
    """Points of a worn footpath: from the wall outward until the lane, the cell edge or MAX_LEN."""
    ed = b["edges"][e["edge"]]
    p, q = b["ring"][ed["i"]], b["ring"][(ed["i"] + 1) % len(b["ring"])]
    d = (q[0] - p[0], q[1] - p[1]); L = math.hypot(*d) or 1.0
    d = (d[0] / L, d[1] / L)
    n = _outward_normal(b, ed)
    sx, sy = p[0] + d[0] * e["at"] + n[0] * 0.35, p[1] + d[1] * e["at"] + n[1] * 0.35
    pts = [(sx, sy)]
    t = STEP
    while t <= MAX_LEN:
        x, y = sx + n[0] * t, sy + n[1] * t
        if not (X0 + 1.2 < x < X1 - 1.2 and Y0 + 1.2 < y < Y1 - 1.2): break
        if inside.contains(Point(x, y)): break
        if R.in_lane(x, y, 0.15): break
        pts.append((x, y))
        t += STEP
    return pts


def _strip(m, pts, w):
    if len(pts) < 2: return
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2, resolution=4)
    m.drape("soil", g, DIRT_DZ, 2.0)


def build(cell, m, lod):
    if cell != CELL: return
    inside = shapely.union_all([b.poly().buffer(-0.3) for b in D.in_cell("buildings", cell)])
    # worn footpaths from every mapped staircase of the two panel slabs to the street side
    for bid in ("w96072336", "w166112129"):
        b = D.by_id[bid]
        for e in b.get("entrances") or []:
            _strip(m, _walk_out(b, e, inside), PATH_W)
    # a trodden spur from the forest edge to the sculpture clearing by Сахаров 56
    _strip(m, [(6477.0, -2924.0), (6484.0, -2927.5), (6490.5, -2930.5)], 1.5)
    # concrete pad under the waste-container group east of blk 69 (the other stand is on the road)
    m.drape("concrete", sbox(6566.6, -2934.6, 6572.6, -2931.4), 0.09, 2.0, color="#8f8c85")
    m.cover("w96072336", "w166112129")


def _z(cell_sf, x, y):
    for k in ("pavement", "path_paved"):
        if k in cell_sf and cell_sf[k].contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y)


def place(cell):
    if cell != CELL: return
    sf = surfaces(cell)
    # bench in the gap between blk 70 and blk 69, by the container group
    yield "furniture/bench", 6549.0, -2930.0, _z(sf, 6549.0, -2930.0), 315.0, 1.0
    # bench on the pavement facing the sculpture
    yield "furniture/bench", 6496.8, -2929.6, _z(sf, 6496.8, -2929.6), 165.0, 1.0
    yield "furniture/bin_steel", 6491.5, -2934.5, _z(sf, 6491.5, -2934.5), 0.0, 1.0
    yield "furniture/bin_steel", 6548.5, -2928.5, _z(sf, 6548.5, -2928.5), 0.0, 1.0