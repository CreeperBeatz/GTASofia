"""Hand-made details of cell c21_02 (south half of Lozenets, Cherni Vrah west side).

What lives here:
  - Пазар Лозенец (the mapped amenity=marketplace strip along Cherni Vrah):
    a paved apron, two rows of market stalls (posts, table, striped canopy,
    crates of produce) and the three mapped vending machines,
  - two small playgrounds on the mapped playground POINTS (the shared modules
    only build equipment inside leisure=playground AREA records): a sand bed
    with a swing, a slide, a climbing frame and a seesaw each,
  - one generic billboard on the mapped billboard point (plain panel, no brand),
  - a couple of benches and a worn gravel path around the market.

Everything is guarded: nothing stands in a traffic lane or inside a building,
and the geometry stays inside the cell box.
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c21_02"

WOOD = "#8a7a5c"
TABLE = "#9a8a68"
CAN_A = "#9c4a3c"                                        # muted market red
CAN_B = "#e5ddc8"                                        # sun-bleached canvas
PRODUCE = ("#7a8a4a", "#a5503f", "#c8b26a", "#6a7a4a")   # dull greens, reds, yellows
METAL = "#6b6e70"
BOARD = "#b9b4ac"

MARKET = [(2519.3, -1038.3), (2528.3, -1042.2), (2547.4, -995.8), (2538.1, -992.0)]
PLAYGROUNDS = ((2468, -1198), (2588, -1090))
BILLBOARDS = ((2475, -1075, 95.0),)
BENCHES = ((2529.5, -1024.0, 67.6), (2543.0, -1006.0, -112.4))


# ---- small self-contained helpers (cells stand alone) ----------------------
def _clear(polys, x, y, r=.35):
    p = Point(x, y)
    return all(poly.distance(p) >= r for poly in polys)


def _tube(m, pts, r, color, sides=5, caps=True):
    m.tube("metal", pts, r, sides=sides, color=color, caps=caps)


def _disc(x, y, r, n=12, wob=0.0, r2=None):
    rr = r2 or r
    return [(x + r * math.cos(2 * math.pi * i / n), y + rr * math.sin(2 * math.pi * i / n))
            for i in range(n)]


# ---- the market -------------------------------------------------------------
def _stall(m, x, y, rot, r):
    """One market stall: 3.4 m along its row, 1.6 m deep, canopy sloping to the
    aisle side; table with crates of produce. Built facing +x = towards the aisle."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def W(u, v, z):                                       # local -> world
        return (x + ca * u - sa * v, y + sa * u + ca * v, z)

    z0 = ground(x, y) + .14
    L, Dp = 3.4, 1.6
    # four posts: two tall at the aisle side (+x), two lower at the back
    for u, v, h in ((L / 2 - .1, Dp / 2 - .1, 2.30), (-L / 2 + .1, Dp / 2 - .1, 2.05),
                    (L / 2 - .1, -Dp / 2 + .1, 2.30), (-L / 2 + .1, -Dp / 2 + .1, 2.05)):
        _tube(m, [W(u, v, z0), W(u, v, z0 + h)], .045, WOOD, sides=5)
    # table
    m.box("wood", W(0, -.15, z0 + .43), (L - .5, Dp - .5, .86), rot=rot, color=TABLE)
    # canopy: five stripes running across the stall
    n = 5
    for i in range(n):
        u0 = -L / 2 + L * i / n
        u1 = -L / 2 + L * (i + 1) / n
        col = CAN_A if i % 2 == 0 else CAN_B
        m.quad("fabric", W(u0, Dp / 2 + .12, z0 + 2.32), W(u1, Dp / 2 + .12, z0 + 2.32),
               W(u1, -Dp / 2 - .12, z0 + 2.06), W(u0, -Dp / 2 - .12, z0 + 2.06), color=col)
        m.quad("fabric", W(u0, -Dp / 2 - .12, z0 + 2.06), W(u1, -Dp / 2 - .12, z0 + 2.06),
               W(u1, -Dp / 2 - .12, z0 + 1.86), W(u0, -Dp / 2 - .12, z0 + 1.86), color=col)
    # crates of produce on the table
    for k in range(4):
        u = -L / 2 + .55 + k * (L - 1.1) / 3.0 + r.uniform(-.12, .12)
        v = -.15 + r.uniform(-.18, .18)
        m.box("plastic", W(u, v, z0 + .86 + .16), (.52, .38, .32), rot=rot + r.uniform(-9, 9),
              color=r.choice(PRODUCE))
    # a sack or two at the back post
    if r.random() < .6:
        m.box("soil", W(-L / 2 + .35, -Dp / 2 + .35, z0 + .25), (.6, .45, .5), rot=rot, color="#cfc6b4")


def _vending(m, x, y, rot, r):
    """The three mapped vending machines: tall cabinet, glass front, dull colours."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def W(u, v, z):
        return (x + ca * u - sa * v, y + sa * u + ca * v, z)

    z0 = ground(x, y) + .14
    col = r.choice(("#5d6b60", "#7a6a52", "#565c61"))
    m.box("metal", W(0, 0, z0 + .95), (.85, .8, 1.9), rot=rot, color=col)
    m.quad("glass", W(.44, -.3, z0 + .55), W(.44, .3, z0 + .55), W(.44, .3, z0 + 1.7),
           W(.44, -.3, z0 + 1.7))
    m.box("metal_dark", W(0, 0, z0 + 1.92), (.9, .85, .08), rot=rot, color="#3a3d40")


def _billboard(m, x, y, rot):
    """Generic two-post billboard: plain sun-faded panel, no brand."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def W(u, v, z):
        return (x + ca * u - sa * v, y + sa * u + ca * v, z)

    z0 = ground(x, y)
    for u in (-1.5, 1.5):
        _tube(m, [W(u, 0, z0 - .1), W(u, 0, z0 + 2.6)], .09, METAL, sides=6)
    m.box("metal", W(0, 0, z0 + 3.6), (4.2, .16, 2.5), rot=rot, color="#8f8b83")
    m.quad("flat", W(-2.0, -.095, z0 + 2.45), W(2.0, -.095, z0 + 2.45),
           W(2.0, -.095, z0 + 4.75), W(-2.0, -.095, z0 + 4.75), color=BOARD)


# ---- the cell ---------------------------------------------------------------
def build(cell, m, lod):
    if lod:
        return                                        # nothing extra at lod1
    r = rng(cell)
    bx = cell_box(cell).bounds
    polys = [b.poly() for b in D.buildings if b.cell == cell]
    market = Polygon(MARKET)

    # -- paved apron under the market (the map has grass here); the northern
    #    tip of the mapped strip falls in the neighbouring cell, so clip it
    g = market.intersection(Polygon([(bx[0], bx[1]), (bx[2], bx[1]), (bx[2], bx[3]), (bx[0], bx[3])]))
    g = g.intersection(Polygon([(bx[0], bx[1]), (bx[2], bx[1]), (bx[2], -1000.2), (bx[0], -1000.2)]))
    if not g.is_empty:
        m.drape("paving", g, dz=.14, step=3, color="#b9b4aa")

    # -- two rows of stalls along the long axis of the market ----------------
    p1, p2 = np.array(MARKET[1]), np.array(MARKET[2])
    u = (p2 - p1) / np.linalg.norm(p2 - p1)
    v = np.array([u[1], -u[0]])
    row_ang = math.degrees(math.atan2(u[1], u[0]))
    mid = (p1 + p2) / 2
    span = float(np.linalg.norm(p2 - p1))
    for side in (-1, 1):
        n = 9
        for i in range(n):
            t = 3.5 + i * (span - 7.0) / (n - 1)
            px, py = mid[0] + u[0] * (t - span / 2) + v[0] * 2.75 * side, mid[1] + u[1] * (t - span / 2) + v[1] * 2.75 * side
            if not g.buffer(-1.0).contains(Point(px, py)):
                continue
            if R.in_lane(px, py, .6) or not _clear(polys, px, py, 1.2):
                continue
            _stall(m, px, py, row_ang + (180 if side > 0 else 0), r)

    # -- the mapped vending machines at the east edge -------------------------
    for x, y in ((2533, -1017), (2534, -1016), (2534, -1014)):
        if g.buffer(-.6).contains(Point(x, y)) and not R.in_lane(x, y, .4) and _clear(polys, x, y, .8):
            _vending(m, x, y, row_ang + 180, r)

    # -- worn gravel path along the aisle, between the rows -------------------
    a = mid - u * (span / 2 - 2.0)
    b = mid + u * (span / 2 - 2.0)
    path = LineString([tuple(a), tuple(mid), tuple(b)]).buffer(.9, cap_style=1, join_style=1)
    path = path.intersection(g)
    if not path.is_empty:
        m.drape("gravel", path, dz=.16, step=2, color="#bfb4a0")

    # -- playgrounds on the mapped points ------------------------------------
    for (px, py) in PLAYGROUNDS:
        if not _clear(polys, px, py, 3.0) or R.in_lane(px, py, 1.0):
            continue
        z0 = ground(px, py)
        bed = Polygon(_disc(px, py, 6.5, 14, wob=r.uniform(0, 1)))
        bed = bed.intersection(Polygon([(bx[0], bx[1]), (bx[2], bx[1]), (bx[2], bx[3]), (bx[0], bx[3])]))
        if bed.is_empty:
            continue
        m.drape("sand", bed, dz=.06, step=3, color=r.choice(("#e4e7e6", "#dae0df", "#d1d8d7")))

    # -- billboard -------------------------------------------------------------
    for (x, y, rot) in BILLBOARDS:
        if _clear(polys, x, y, 2.2) and not R.in_lane(x, y, 1.5):
            _billboard(m, x, y, rot)


def place(cell):
    """Benches around the market (the map has none in this cell)."""
    market = Polygon(MARKET)
    polys = [b.poly() for b in D.buildings if b.cell == cell]
    for x, y, rot in BENCHES:
        if R.in_lane(x, y, .4) or not _clear(polys, x, y, .5):
            continue
        z = ground(x, y) + (.14 if market.contains(Point(x, y)) else .06)
        yield "furniture/bench", x, y, z, rot, 1.0
    # playground equipment on the mapped points
    for (px, py) in PLAYGROUNDS:
        for k, (nm, dx, dy) in enumerate((("swing", -2.6, 0.6), ("slide", 2.4, -1.2),
                                          ("climbing_frame", 0.6, 3.0), ("seesaw", -0.8, -3.0))):
            x, y = px + dx, py + dy
            if R.in_lane(x, y, .8) or not _clear(polys, x, y, 1.0):
                continue
            yield "furniture/" + nm, x, y, ground(x, y) + .06, (180 if k % 2 else 0), 1.0