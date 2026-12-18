"""c58_-10: Дружба 2 бл. 320/321/330, school ОУ Цар Симеон I (main building), retail row,
garage row. Courtyard details the generic modules leave empty: worn paths people really
take, a small playground at the mapped point, benches and bins at the entrances."""
import math
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces

# ---- surface helpers (self-contained, copied per cell file)
_PAVED = ("pavement", "path_paved")
# my own paved slabs (x0, y0, x1, y1): people stand at the same height as on pavement
MY_PAVED = ((9956.0, -3521.0, 9964.5, -3507.0), (9875.5, -3526.0, 9877.8, -3478.0))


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
    # ---- worn paths (desire lines) through the courtyard between бл. 320 / 321
    ribbon(m, [(9856.5, -3452.0), (9846, -3456), (9836, -3461), (9830.5, -3464.0)], 1.6, "soil", 0.03, step)
    ribbon(m, [(9830.5, -3464.0), (9826, -3476), (9823, -3492)], 1.5, "soil", 0.03, step)
    ribbon(m, [(9808, -3434.0), (9806, -3460), (9810, -3490), (9813, -3520), (9816, -3548)], 1.6, "soil", 0.03, step)
    # small playground at the mapped point: a cross of worn strips
    ribbon(m, [(9822, -3464.0), (9838, -3464.0)], 1.4, "soil", 0.03, step)
    ribbon(m, [(9830.0, -3456.0), (9830.0, -3472.0)], 1.4, "soil", 0.03, step)
    # ---- school forecourt: paved slab in front of the west entrance, from the footway
    slab(m, 9956.0, -3521.0, 9964.5, -3507.0, "paving_slab", 0.13, step)
    # ---- garage row: gravel drive in front of the doors (the SE, road-facing side),
    #      clipped at the cell edge where the neighbour cell takes over
    drive = LineString([(9840.9, -3608.1), (9866.4, -3565.6)]).buffer(2.5, cap_style=2, join_style=2)
    drive = drive.intersection(box(9800.0, -3601.8, 10000.0, -3400.0))
    if not drive.is_empty:
        m.drape("gravel", drive, 0.08, step)
    # ---- retail row: a paved service strip behind the shop row
    slab(m, 9875.5, -3526.0, 9877.8, -3478.0, "paving_slab", 0.13, step)


def place(cell):
    r = rng(9800, -3400, "c58_-10")
    # small playground at the mapped point (9830, -3464): no area, only the point
    for nm, x, y, rot in (("swing", 9826.5, -3461.5, 20), ("slide", 9833.5, -3466.5, 200),
                          ("climbing_frame", 9829.5, -3469.5, 90)):
        yield "furniture/" + nm, x, y, ground(x, y) + 0.06, rot + r.uniform(-8, 8), 0.9
    # benches: at the stairwell entrances, at the playground, by the fitness station, school gate
    for x, y, rot in ((9843.5, -3456.5, 250), (9812.0, -3436.0, 180), (9824.0, -3462.0, 90),
                      (9961.0, -3570.0, 90), (9959.0, -3510.0, 90)):
        yield "furniture/bench_iron", x, y, zat(x, y, cell), rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()
    # bins next to the entrances and the school gate
    for x, y in ((9854.0, -3450.0), (9849.0, -3434.5), (9963.0, -3512.0)):
        yield "furniture/bin_steel", x, y, zat(x, y, cell), r.uniform(0, 360), 1.0
    # bike racks at the two stairwells and the school
    for x, y in ((9856.0, -3447.0), (9820.0, -3435.0), (9963.0, -3515.0)):
        yield "furniture/bike_rack", x, y, zat(x, y, cell), r.uniform(0, 180), 1.0