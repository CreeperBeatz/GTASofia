"""c55_-11: бл. 292 (ж.к. Дружба 2) on бул. Копенхаген, the old house row to the east
and the big lot by the Корабчето shops.

What the place lacks without us: the walk from the bus stop to the stairwell door
(the mapper never drew one - it is grass in between), a bench / bin / bike rack at the
main entrance, and the worn dirt line from the parking lot up to the house row.
"""
import shapely
from shapely.geometry import LineString, box
from ks import D, ground, rng, surfaces, roads as RO

STOP_WALK = [(9221.7, -3662.3), (9221.5, -3653), (9221.4, -3647.0)]   # bus stop -> stairwell 292
PARK_WALK = [(9362, -3762), (9366, -3750), (9370, -3740)]             # lot -> house row


def _lane(cell):
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable()
          if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else shapely.Point(1e9, 1e9)


def _surface(cell, k):
    s = surfaces(cell)
    if k not in s:
        return shapely.Point(1e9, 1e9)
    v = s[k]
    return v if isinstance(v, shapely.Geometry) else shapely.union_all(v)


def _worn(m, g, dz, mat, color=None, step=2.0):
    if g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step, color)


def build(cell, m, lod):
    if lod > 0:
        return
    bx = shapely.box(*D.cells[cell]["bounds"])
    cut = shapely.union_all([_surface(cell, "carriageway"), _surface(cell, "pavement"),
                             _surface(cell, "path_paved"), _surface(cell, "cycleway"),
                             _lane(cell)] +
                            [b.poly() for b in D.buildings if b.poly().intersects(bx)])

    # ---- the paved walk the bus stop is missing: stop -> entrance of бл. 292
    _worn(m, LineString(STOP_WALK).buffer(1.1, cap_style=2, join_style=2).difference(cut),
          0.13, "paving")

    # ---- worn dirt from the parking lot up past the shops to the old house row
    _worn(m, LineString(PARK_WALK).buffer(1.0, cap_style=2, join_style=2).difference(cut),
          0.105, "soil")


def place(cell):
    g = ground
    # entrance of бл. 292, mid of the long south-west face (бул. Копенхаген)
    yield "furniture/bench_iron", 9219.3, -3647.9, g(9219.3, -3647.9), 238, 1.0
    yield "furniture/bin_steel", 9223.3, -3648.2, g(9223.3, -3648.2), 0, 1.0
    yield "furniture/bike_rack", 9217.6, -3644.6, g(9217.6, -3644.6), 32, 1.0
    # a bin by the third stairwell, further down the same face
    yield "furniture/bin_steel", 9234.8, -3656.4, g(9234.8, -3656.4), 0, 1.0