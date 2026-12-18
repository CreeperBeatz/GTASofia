"""Hand-made details of cell c21_03 (Lozenets around the metro station, Cherni Vrah north).

What lives here:
  - the small playground on the mapped playground POINT (the shared modules
    only build equipment inside leisure=playground AREA records): sand bed plus
    the equipment placed through place(),
  - a worn gravel footway from the metro stairs towards the playground and the
    community centre (the map has pavement but no worn line where people walk),
  - two generic billboards on the mapped billboard points (plain panels, no brand),
  - a few extra benches (the map has exactly one bench for the whole cell).

Everything is guarded: nothing stands in a traffic lane or inside a building,
and the geometry stays inside the cell box.
"""
import math
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c21_03"

METAL = "#6b6e70"
BOARD = "#b9b4ac"

PLAYGROUNDS = ((2491, -892),)
BILLBOARDS = ((2533, -937, 205.0), (2580, -887, 275.0))
WORN = (((2546, -905), (2528, -899), (2508, -895), (2496, -892)),
        ((2500, -890), (2500, -878), (2500, -862)))
BENCHES = ((2486.5, -888.0, 90.0), (2556.0, -908.0, 160.0), (2505.0, -860.0, 0.0))


# ---- small self-contained helpers (cells stand alone) ----------------------
def _clear(polys, x, y, r=.35):
    p = Point(x, y)
    return all(poly.distance(p) >= r for poly in polys)


def _tube(m, pts, r, color, sides=5, caps=True):
    m.tube("metal", pts, r, sides=sides, color=color, caps=caps)


def _disc(x, y, r, n=12):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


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
    box = Polygon([(bx[0], bx[1]), (bx[2], bx[1]), (bx[2], bx[3]), (bx[0], bx[3])])
    polys = [b.poly() for b in D.buildings if b.cell == cell]

    # -- worn gravel footways where people actually walk ----------------------
    for pts in WORN:
        pts = [p for p in pts if _clear(polys, *p, .5) and not R.in_lane(*p, .5)]
        if len(pts) < 2:
            continue
        g = LineString(pts).buffer(.8, cap_style=1, join_style=1).intersection(box)
        if not g.is_empty:
            m.drape("gravel", g, dz=.08, step=2, color="#bfb4a0")

    # -- playground sand beds on the mapped points ----------------------------
    for (px, py) in PLAYGROUNDS:
        if not _clear(polys, px, py, 3.0) or R.in_lane(px, py, 1.0):
            continue
        bed = Polygon(_disc(px, py, 6.0, 14)).intersection(box)
        if bed.is_empty:
            continue
        m.drape("sand", bed, dz=.06, step=3, color=r.choice(("#e4e7e6", "#dae0df", "#d1d8d7")))

    # -- billboards -----------------------------------------------------------
    for (x, y, rot) in BILLBOARDS:
        if _clear(polys, x, y, 2.2) and not R.in_lane(x, y, 1.5):
            _billboard(m, x, y, rot)


def place(cell):
    """Benches: the map has one for the whole cell; add three more where people
    sit (playground edge, metro square, community centre front)."""
    polys = [b.poly() for b in D.buildings if b.cell == cell]
    for x, y, rot in BENCHES:
        if R.in_lane(x, y, .4) or not _clear(polys, x, y, .5):
            continue
        yield "furniture/bench", x, y, ground(x, y) + .06, rot, 1.0
    for (px, py) in PLAYGROUNDS:
        for k, (nm, dx, dy) in enumerate((("swing", -2.4, 0.8), ("slide", 2.2, -1.4),
                                          ("climbing_frame", 0.4, 2.8), ("seesaw", -0.6, -2.8))):
            x, y = px + dx, py + dy
            if R.in_lane(x, y, .8) or not _clear(polys, x, y, 1.0):
                continue
            yield "furniture/" + nm, x, y, ground(x, y) + .06, (180 if k % 2 else 0), 1.0