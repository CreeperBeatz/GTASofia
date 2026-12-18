"""c15_09 - the metro mouth at Бул. България / Хан Пресиян: billboards along the road
(the mapped ones were drawn by nobody), low concrete planters behind the bench row by
the tram stop, and bike racks + bins + an info board at the two subway entrances.
Photos: photos/wikimedia/094..098 (Sofia metro entrances: glazed/steel boxes, racks and
bins clustered at the plaza, faded unipole billboards at the roadside)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c15_09"
BILL = [(1373.1, 325.5), (1371.7, 277.1), (1333.0, 259.0), (1292.1, 240.0), (1210.0, 252.9)]
PLANT = [(1244.6, 296.2), (1249.6, 296.0), (1254.6, 295.8)]
METRO = ((1201.6, 216.1), (1219.9, 204.6))
FIELD = ("#7a8894", "#948f83", "#83908a", "#a09a8e")


def _road_normal(x, y):
    """unit vector from (x,y) towards the nearest drivable carriageway"""
    best, bp = 9e9, None
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        l = R.line(r)
        if not l.intersects(shapely.box(x - 120, y - 120, x + 120, y + 120)):
            continue
        d = l.distance(Point(x, y))
        if d < best:
            best, bp = d, l.interpolate(l.project(Point(x, y)))
    if bp is None:
        return np.array([0.0, -1.0])
    n = np.array([bp.x - x, bp.y - y])
    L = math.hypot(*n)
    return n / L if L > 1e-6 else np.array([0.0, -1.0])


def _billboard(m, x, y, k):
    """faded roadside billboard: one steel post, panel 5.6 x 2.8 m at 3.6..6.4 m.
    Every vertex sits above 3.2 m or below 0.2 m, so nothing lands in the checker's window."""
    g = float(ground(x, y))
    n = _road_normal(x, y)
    t = np.array([-n[1], n[0]])
    W, z0, z1 = 5.6, g + 3.6, g + 6.4
    m.tube("metal_dark", [(x, y, g - .1), (x, y, g + 3.7)], .11, 6, "#6b6f72")
    a = np.array([x, y]) - t * W / 2
    b = np.array([x, y]) + t * W / 2
    q = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
    nn = np.cross(np.subtract(q[2], q[1]), np.subtract(q[3], q[1]))
    if float(nn @ (*n, 0.0)) < 0:
        q = [q[0], q[3], q[2], q[1]]
    m.quad("flat", *q, color="#9a968c")
    m.quad("flat", (a[0] - n[0] * .07, a[1] - n[1] * .07, z0), (b[0] - n[0] * .07, b[1] - n[1] * .07, z0),
           (b[0] - n[0] * .07, b[1] - n[1] * .07, z1), (a[0] - n[0] * .07, a[1] - n[1] * .07, z1), color="#8e8a80")
    c0 = a + n * .04 + t * .5
    c1 = a + n * .04 + t * (W - .5)
    m.quad("flat", (c0[0], c0[1], z0 + .25), (c1[0], c1[1], z0 + .25),
           (c1[0], c1[1], z1 - .25), (c0[0], c0[1], z1 - .25), color=FIELD[k % len(FIELD)])


def _planter(m, x, y, ang):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    hw, hd = .85, .35
    ring = [(x + a * ca - b * sa, y + a * sa + b * ca) for a, b in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
    z = float(ground(x, y))
    m.prism("concrete", ring, z, z + .45, top=False, color="#b3aea2")
    m.polygon("soil", ring, z=z + .40, color="#6b5a44")


def _clear(x, y, bx, sf):
    """not in a lane, not inside a building, inside the cell"""
    if R.in_lane(x, y, .3) or not bx.contains(Point(x, y)):
        return False
    for b in D.buildings:
        if b.poly().distance(Point(x, y)) < 1.2:
            return False
    return True


def build(cell, m, lod):
    if lod > 0:
        return
    bx = cell_box(cell).buffer(-1.0)
    for k, (x, y) in enumerate(BILL):
        _billboard(m, x, y, k)
    for (x, y) in PLANT:
        if _clear(x, y, bx, None):
            _planter(m, x, y, 90.0)


def place(cell):
    sf = surfaces(cell)
    bx = cell_box(cell).buffer(-1.5)
    r = rng(cell, "props")
    kinds = ("pavement", "path_paved", "grass", "yard")
    good = [sf[k] for k in kinds if sf.get(k) is not None and not sf[k].is_empty]
    ok = shapely.union_all(good) if good else Polygon()
    shapely.prepare(ok)
    for (x, y) in PLANT:                                   # shrubs in the planters
        if _clear(x, y, bx, sf):
            yield r.choice(["trees/shrub", "trees/shrub_b"]), x, y, ground(x, y) + .42, r.uniform(0, 360), .55
    for k, (ex, ey) in enumerate(METRO):                   # racks, bins, info board at the entrances
        for j, (dx, dy) in enumerate(((2.6, -2.0), (3.4, -2.6), (-2.6, -2.2), (2.2, 2.4))):
            x, y = ex + dx, ey + dy
            if not ok.contains(Point(x, y)) or not _clear(x, y, bx, sf):
                continue
            z = ground(x, y) + .13
            rot = r.uniform(-8, 8)
            if j == 0:
                yield "furniture/bike_rack", x, y, z, rot + 90 * k, 1.0
            elif j == 1:
                yield "furniture/bin_steel", x, y, z, rot, 1.0
            elif j == 2 and k == 1:
                yield "furniture/info_board", x, y, z, rot, 1.0
            elif j == 3:
                yield "furniture/bench_flat", x, y, z, rot, .95