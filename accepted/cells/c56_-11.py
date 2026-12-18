"""c56_-11: the warehouse and house cluster west of бул. Обиколна, the basketball
courts on the far side, the bare lot and the old dirt road along the south.

What we add: the service track from the dirt road to the warehouse door, the worn
line from the houses down to the dirt road, and a bench + bins at the courts -
the courts themselves are drawn by the ground module, they just had no people furniture.
(The courts are east of the 13 m Обиколна, so no footpath is invented across it.)
"""
import shapely
from shapely.geometry import LineString, box
from ks import D, ground, rng, surfaces, roads as RO

TRUCK = [(9516, -3774), (9500, -3752), (9496, -3743)]       # dirt road -> warehouse south door
HOUSE_WALK = [(9523, -3760), (9521, -3772)]                 # house row -> dirt road
NORTH_WALK = [(9528, -3708), (9534, -3698), (9537, -3692)]  # parking -> north service road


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
                             _surface(cell, "cycleway"),
                             _lane(cell)] +
                            [b.poly() for b in D.buildings if b.poly().intersects(bx)])

    # ---- the truck track from the mapped dirt road to the warehouse
    _worn(m, LineString(TRUCK).buffer(1.7, cap_style=2, join_style=2).difference(cut),
          0.10, "soil", step=2.0)

    # ---- worn foot lines
    _worn(m, LineString(HOUSE_WALK).buffer(0.8, cap_style=2).difference(cut),
          0.105, "soil")
    _worn(m, LineString(NORTH_WALK).buffer(0.9, cap_style=2).difference(cut),
          0.105, "soil")


def place(cell):
    g = ground
    # courtside: bench facing the hoops, bins at the path edge
    yield "furniture/bench", 9564.5, -3742, g(9564.5, -3742), 0, 1.0
    yield "furniture/bin_steel", 9565.2, -3738.2, g(9565.2, -3738.2), 0, 1.0
    yield "furniture/trashbag", 9566.0, -3746.5, g(9566.0, -3746.5), 0, 1.0