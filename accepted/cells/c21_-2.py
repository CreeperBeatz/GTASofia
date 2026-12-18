"""c21_-2: the open market on Сребърна (stalls on the paved plaza), the worn courtyard
paths and washing lines between the Сребърна 10/15 blocks, benches under the trees.
Sizes in metres, everything standing on ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

BOX = (2400.0, -2000.0, 2600.0, -1800.0)          # cell box x0 y0 x1 y1
MARKET = "amenity=marketplace"

AWNING = ["#a8523f", "#5b7c8a", "#b7b19f", "#7a8a5c", "#b08a2e", "#8a4a3a"]   # faded canvas, some striped
WOOD = "#8a6a42"
CRATE = "#9a7a4e"
SACK = "#c9bfa2"
POLE = "#79837c"


def _cellpoly():
    x0, y0, x1, y1 = BOX
    return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def _area_polys(cell, kind):
    out = []
    for a in D.in_cell("areas", cell):
        if a["kind"] == kind:
            out.append(Polygon(a["ring"], a["holes"]))
    return out


def _buildings(cell):
    return [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]


def _stall(m, x, y, rot, r, lod):
    """One market stall: four posts, a table with crates, a canvas awning sloping
    down towards the aisle. Local +u runs along the row, +v away from the aisle."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
    h = 2.25
    for u, v in ((-1.6, -0.9), (1.6, -0.9), (-1.6, 0.9), (1.6, 0.9)):
        m.box("metal", (*P(u, v), ground(*P(u, v)) + h / 2), (.06, .06, h), rot, color=POLE)
    z = ground(x, y)
    m.box("wood", (*P(0, .1), z + .45), (3.0, .8, .9), rot, color=WOOD)             # table
    for u, col in ((-.9, CRATE), (.2, SACK), (1.0, CRATE)):                        # goods on the table
        m.box("flat", (*P(u, .1), z + 1.02), (.5, .4, .25), rot, color=col)
    for u in (-1.2, 1.1):                                                          # crates on the ground
        m.box("wood", (*P(u, -.5), z + .22), (.55, .45, .44), rot, color=CRATE)
    col = r.choice(AWNING)
    hi, lo = z + h + .15, z + h - .40
    m.quad("fabric", (*P(-1.75, .9), hi), (*P(1.75, .9), hi), (*P(1.75, -1.1), lo), (*P(-1.75, -1.1), lo), color=col)
    if lod == 0 and r.random() < .5:                                               # a striped half
        m.quad("fabric", (*P(-1.75, .9), hi + .02), (*P(-.5, .9), hi + .02),
               (*P(-.5, -1.1), lo + .02), (*P(-1.75, -1.1), lo + .02), color="#d8d2c2")
    m.quad("fabric", (*P(-1.75, -1.1), lo - .14), (*P(1.75, -1.1), lo - .14),
           (*P(1.75, -1.1), lo), (*P(-1.75, -1.1), lo), color=col)                  # valance over the aisle


def build(cell, m, lod):
    if lod >= 1:
        return
    r = rng(cell, "market")
    bpolys = _buildings(cell)
    mk = _area_polys(cell, MARKET)
    if not mk:
        return
    g = mk[0].buffer(-1.5)
    # the plaza runs south-west to north-east; stalls in two rows either side of the aisle
    ax = (0.865, 0.500)
    perp = (-ax[1], ax[0])
    c = shapely.Polygon(mk[0].exterior).centroid
    p0 = (c.x - ax[0] * 42, c.y - ax[1] * 42)
    for side in (4.6, -4.6):
        for t in range(6, 86, 8):
            x = p0[0] + ax[0] * t + perp[0] * side
            y = p0[1] + ax[1] * t + perp[1] * side
            if not g.contains(Point(x, y)):
                continue
            if R.in_lane(x, y, 1.2):
                continue
            if any(p.contains(Point(x, y)) for p in bpolys):
                continue
            if any(p.distance(Point(x, y)) < 3.0 for p in bpolys):
                continue
            rot = math.degrees(math.atan2(ax[1], ax[0])) + (0 if side > 0 else 180)
            _stall(m, x, y, rot, rng(round(x), round(y), "stall"), lod)
    # worn paths in the courtyard between the Сребърна 10/15 blocks
    path = [(2412, -1884), (2422, -1876), (2432, -1866), (2442, -1858), (2452, -1852)]
    m.ribbon("gravel", path, 1.7, lambda xs, ys: ground(xs, ys) + 0.08)
    path2 = [(2422, -1876), (2416, -1868), (2410, -1858)]
    m.ribbon("gravel", path2, 1.4, lambda xs, ys: ground(xs, ys) + 0.08)
    # washing line in the courtyard
    for (x, y) in ((2426, -1864), (2434, -1860)):
        z = ground(x, y)
        m.tube("metal", [(x, y, z), (x, y, z + 2.1)], .045, 6, color=POLE)
    z0 = ground(2426, -1864)
    m.tube("metal", [(2426, -1864, z0 + 2.05), (2434, -1860, z0 + 2.05)], .012, 5, color="#4a4a48")
    rc = rng(cell, "laundry")
    for k in range(3):
        t = .25 + .22 * k
        u = 2426 + 8 * t
        v = -1864 + 4 * t
        m.quad("fabric", (u - .5, v, z0 + 1.9), (u + .5, v, z0 + 1.9),
               (u + .5, v, z0 + 1.1), (u - .5, v, z0 + 1.1),
               color=rc.choice(["#c9c2b2", "#7a8a9a", "#b08a8a"]))


def place(cell):
    out = []
    for x, y, rot in ((2428, -1866, 200), (2437, -1858, 210), (2417, -1873, 120)):
        out.append(("furniture/bench", x, y, ground(x, y) + .06, rot, 1.0))
    out.append(("furniture/bin_steel", 2444, -1862, ground(2444, -1862) + .06, 0, 1.0))
    out.append(("furniture/bike_rack", 2443, -1903, ground(2443, -1903) + .13, 0, 1.0))  # paved plaza
    return out