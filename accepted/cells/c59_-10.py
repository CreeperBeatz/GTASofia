"""c59_-10: school ОУ „Цар Симеон I“ (two annex buildings + yard with basketball pitches),
EKO fuel station, parking, two low commercial buildings. Yard paths, benches and bins
where the children walk and wait."""
import math
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces

# ---- surface helpers (self-contained, copied per cell file)
_PAVED = ("pavement", "path_paved")
# my own paved slabs (x0, y0, x1, y1): people stand at the same height as on pavement
MY_PAVED = ((10036.0, -3492.0, 10039.8, -3455.0),)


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
    # ---- school yard: worn paths between the annexes, the old main building (to the west,
    #      in the next cell) and the basketball pitches to the south
    ribbon(m, [(10022.0, -3466.0), (10030.0, -3468.0), (10038.0, -3470.0)], 2.0, "soil", 0.03, step)
    ribbon(m, [(10062.0, -3474.0), (10064.0, -3500.0), (10066.0, -3540.0), (10067.0, -3572.0)], 1.8, "soil", 0.03, step)
    ribbon(m, [(10095.0, -3480.0), (10070.0, -3476.0), (10050.0, -3472.0), (10040.0, -3470.0)], 1.5, "soil", 0.03, step)
    ribbon(m, [(10048.0, -3596.0), (10052.0, -3584.0), (10056.0, -3576.0)], 1.4, "soil", 0.03, step)
    # ---- paved strip along the west face of the two annexes: the school gate path
    slab(m, 10036.0, -3492.0, 10039.8, -3455.0, "paving_slab", 0.13, step)
    # ---- EKO fuel station: worn asphalt forecourt under and around the canopy,
    #      stopping at the roads and footways (low drape, safe over the pads)
    sf = surfaces(cell)
    apron = box(10141.0, -3600.0, 10184.0, -3556.0)
    for k in ("carriageway", "pavement"):
        g = sf.get(k)
        if g is not None and not g.is_empty:
            apron = apron.difference(g)
    if not apron.is_empty:
        m.drape("asphalt_old", apron, 0.08, step)


def place(cell):
    r = rng(10000, -3400, "c59_-10")
    # benches: at the gate path, by the pitches, at the annex corner
    for x, y, rot in ((10035.0, -3470.0, 0), (10049.0, -3572.0, 90), (10060.5, -3470.0, 180),
                      (10034.0, -3486.0, 0)):
        yield "furniture/bench_iron", x, y, zat(x, y, cell), rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()
    # bins at the gates and by the pitches
    for x, y in ((10039.0, -3478.0), (10064.0, -3470.0), (10049.5, -3576.0)):
        yield "furniture/bin_steel", x, y, zat(x, y, cell), r.uniform(0, 360), 1.0
    # bike racks at the school gate
    for x, y in ((10037.5, -3486.0), (10038.0, -3468.0)):
        yield "furniture/bike_rack", x, y, zat(x, y, cell), r.uniform(0, 180), 1.0