"""c58_-9: Дружба 2 бл. 314/315, office and retail buildings along the street, courtyard
with the mapped playground, several car parks. Worn paths between the stairwells, the
playground and the parking; benches, bins, bike racks where people stand."""
import math
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces

# ---- surface helpers (self-contained, copied per cell file)
_PAVED = ("pavement", "path_paved")
# my own paved slabs (x0, y0, x1, y1): people stand at the same height as on pavement
MY_PAVED = ((9908.5, -3348.0, 9912.5, -3311.0), (9940.0, -3268.5, 9962.0, -3264.5))


def _cls(cell, x, y):
    sf = surfaces(cell)
    pt = Point(x, y)
    for x0, y0, x1, y1 in MY_PAVED:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return "path_paved"
    for k in ("carriageway", "parking", "building", "path_paved", "pavement", "playground",
              "pitch", "path_unpaved", "grass", "yard", "wood", "bare", "industrial"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(pt):
            return k
    return "?"


def zat(x, y, cell):
    """z a person or a bench stands on: +0.13 on paved, +0.06 on grass / yard."""
    return ground(x, y) + (0.13 if _cls(cell, x, y) in _PAVED else 0.06)


def ribbon(m, pts, w, mat, dz, step):
    """A worn or paved path: a strip of width w draped on the terrain."""
    m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2, join_style=2), dz, step)


def slab(m, x0, y0, x1, y1, mat, dz, step):
    m.drape(mat, box(x0, y0, x1, y1), dz, step)


def build(cell, m, lod):
    step = 2.0 if lod == 0 else 6.0
    if lod > 1:
        return
    # ---- courtyard west of бл. 314: worn paths from the stairwells to the playground
    ribbon(m, [(9852.5, -3300.0), (9846.0, -3304.0), (9842.5, -3307.0)], 1.6, "soil", 0.03, step)
    ribbon(m, [(9820.0, -3288.0), (9822.0, -3300.0), (9826.0, -3311.0)], 1.6, "soil", 0.03, step)
    ribbon(m, [(9818.0, -3308.0), (9806.0, -3306.0), (9802.0, -3305.0)], 1.4, "soil", 0.03, step)
    # ---- worn strip along the north face of бл. 315, from stairwell to stairwell
    ribbon(m, [(9802.0, -3289.0), (9820.0, -3290.0), (9838.0, -3290.0), (9852.0, -3290.5)], 1.8, "soil", 0.03, step)
    # ---- short links from the бл. 315 doors down to the parking to the south
    for x in (9810.0, 9830.0, 9850.0):
        ribbon(m, [(x, -3269.0), (x, -3262.5)], 1.5, "soil", 0.03, step)
    # ---- paved entry strip west of the office building (Еконт), from the pavement
    slab(m, 9908.5, -3348.0, 9912.5, -3311.0, "paving_slab", 0.13, step)
    # ---- small paved forecourt south of the five-storey office on the boulevard
    slab(m, 9940.0, -3268.5, 9962.0, -3264.5, "paving_slab", 0.13, step)


def place(cell):
    r = rng(9800, -3200, "c58_-9")
    # benches: around the playground, in the courtyard, at the office front
    for x, y, rot in ((9845.0, -3306.0, 270), (9815.0, -3306.0, 90), (9852.0, -3295.0, 270),
                      (9830.0, -3300.0, 0), (9910.5, -3330.0, 0), (9950.0, -3266.0, 90)):
        yield "furniture/bench_iron", x, y, zat(x, y, cell), rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()
    # bins at the stairwells and at the office front
    for x, y in ((9850.0, -3300.0), (9830.0, -3292.0), (9912.0, -3325.0), (9960.0, -3266.0)):
        yield "furniture/bin_steel", x, y, zat(x, y, cell), r.uniform(0, 360), 1.0
    # bike racks at the two stairwells and at the office
    for x, y in ((9852.0, -3302.0), (9806.0, -3291.0), (9911.0, -3318.0)):
        yield "furniture/bike_rack", x, y, zat(x, y, cell), r.uniform(0, 180), 1.0