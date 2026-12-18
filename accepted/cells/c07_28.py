"""c07_28: the Запад bar with its garden terrace at the West Park entrance,
the big flowerbed south of it, and the courtyards of the four 1950s brick blocks.

Own geometry: cafe tables, parasols, planters on the terrace; concrete curbs
rounding the mapped flowerbeds; a worn path from the terrace to the park gate.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString
from ks import D, ground, rng, Mesh, Wall


# ---------------------------------------------------------------- small helpers
def _areas(cell, kind):
    return [a for a in D.in_cell("areas", cell) if a["kind"] == kind]


def _poly(a):
    return shapely.make_valid(Polygon(a["ring"]))


def _zrow(z0fn, pts):
    """z callable for m.sweep: terrain under each polyline point (sweep wants f(xs, ys))."""
    return lambda xs, ys: np.array([z0fn(x, y) for x, y in zip(xs, ys)])


def _table(m, x, y, z, r=None):
    """Round cafe table: cast-iron base, thin top."""
    m.revolve("metal", [(0.30, 0.0), (0.30, 0.035), (0.06, 0.09), (0.045, 0.30)], (x, y, z), 8, "#5f6365")
    m.tube("metal", [(x, y, z + .05), (x, y, z + .72)], .032, 6, "#6a6e70")
    m.revolve("plastic", [(0.0, .715), (.375, .715), (.375, .75), (.0, .75)], (x, y, z), 14, "#c9c4b4")


def _chair(m, x, y, z, rot, col):
    """Simple cafe chair: sheet-metal seat and back on two side frames."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    # seat
    m.box("metal", (x, y, z + .44), (.40, .38, .03), rot, col)
    # back
    m.box("metal", (x - .19 * c, y - .19 * s, z + .68), (.03, .38, .42), rot, col)
    # legs
    for su in (-1, 1):
        lx = x + su * .17 * c - (-.16) * s * 0
        for sv in (-1, 1):
            px = x + su * .17 * c - sv * .16 * s
            py = y + su * .17 * s + sv * .16 * c
            m.box("metal_dark", (px, py, z + .21), (.03, .03, .42), rot, "#4c4f52")


def _parasol(m, x, y, z, rot, col):
    m.tube("metal", [(x, y, z), (x, y, z + 2.35)], .030, 6, "#6a6e70")
    m.revolve("fabric", [(0.0, 2.38), (.09, 2.36), (1.35, 1.78), (1.35, 1.74)], (x, y, z), 10, col)


def _planter(m, x, y, z, rot, w=1.2, d=.55, h=.5):
    m.box("concrete", (x, y, z + h / 2), (w, d, h), rot, "#a8a49a")
    m.box("soil", (x, y, z + h + .01), (w - .12, d - .12, .06), rot, "#6b5a44")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")

    # ---- the bar's terrace: paving over the mapped outdoor_seating area
    blocked = shapely.union_all([b.poly() for b in D.buildings if b.cell == cell])
    for a in _areas(cell, "leisure=outdoor_seating"):
        g = _poly(a)
        m.drape("paving_slab", g, dz=.13, step=2.0, color="#a29c92")
        # the bar building itself cuts into the mapped garden: furniture only
        # where the ground is actually open, with clearance for chairs and parasols
        free = g.difference(blocked)

        # cafe tables and parasols, scattered but deterministic
        minx, miny, maxx, maxy = g.bounds
        pts = []
        for i in range(400):
            if len(pts) >= 11: break
            x = r.uniform(minx + 2.5, maxx - 2.5); y = r.uniform(miny + 2.0, maxy - 2.0)
            p = shapely.Point(x, y)
            if not free.contains(p.buffer(1.5)): continue
            if any(math.hypot(x - qx, y - qy) < 2.6 for qx, qy in pts): continue
            pts.append((x, y))
        cols = ["#8a4a3a", "#5b6770", "#6a7a5a"]
        for i, (x, y) in enumerate(pts):
            z = ground(x, y) + .13
            _table(m, x, y, z)
            n = 3 if i % 3 else 2
            for k in range(n):
                a = r.uniform(0, 2 * math.pi)
                _chair(m, x + 1.0 * math.cos(a), y + 1.0 * math.sin(a), z,
                       math.degrees(a) + 90, r.choice(["#7d8286", "#8a8578", "#6f7a72"]))
            if i % 3 == 0:
                _parasol(m, x, y, z, 0, cols[i % 3])

        # planters along the street side (south) and the west side
        for x in np.arange(minx + 2.0, maxx - 1.0, 3.4):
            p = shapely.Point(x, miny + 1.0)
            if free.contains(p.buffer(.8)): _planter(m, x, miny + 1.0, ground(x, miny + 1.0) + .13, 0)
        for y in np.arange(miny + 2.0, maxy - 1.0, 3.4):
            p = shapely.Point(minx + 1.0, y)
            if free.contains(p.buffer(.8)): _planter(m, minx + 1.0, y, ground(minx + 1.0, y) + .13, 90)

    # ---- curbs round every mapped flowerbed in the cell: the generic ground
    #      module already sweeps one (gen/ground/areas.py); adding ours here
    #      would stand a centimetre from it and flicker

    # ---- worn dirt path from the terrace gate (-368, 4066) north to the park footway
    path = [(-368.0, 4067.0), (-369.5, 4072.0), (-370.0, 4078.0), (-368.5, 4084.0), (-366.0, 4090.0)]
    line = LineString(path).simplify(.5)
    m.drape("soil", line.buffer(0.9, cap_style=1), dz=.09, step=2.0)

    # ---- a couple of stone benches by the big flowerbed, facing it
    for (x, y, rot) in ((-352.0, 4040.0, 200.0), (-344.0, 4047.5, 215.0)):
        z = ground(x, y)
        m.box("stone", (x, y, z + .21), (1.6, .45, .42), rot, "#a9a294")
        m.box("stone", (x, y, z + .44), (1.7, .5, .06), rot, "#b5ae9e")


def place(cell):
    # bins at the terrace gate and by the flowerbed (the data has none mapped here)
    for (x, y, rot) in ((-366.5, 4068.5, 90.0), (-350.5, 4043.0, 20.0)):
        yield "furniture/bin_steel", x, y, ground(x, y) + .13, rot, 1.0