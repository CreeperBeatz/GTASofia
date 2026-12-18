"""c55_-12: NW edge of ж.к. Дружба 2 by Самоковско шосе / ул. Абагар.

The InsaOil forecourt (pump islands + pumps under the canopy), a worn walk from the
shop row to the station, and a couple of bins / a bench / containers where the
warehouses meet the yard. Everything flat stays under 20 cm so it never fights the
ground modules; the two pumps are the only things standing over 20 cm under the canopy.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, box
from shapely import affinity
from ks import D, ground, rng, surfaces, roads as RO

# the shop row faces south-west; the station sits at the north-east end of it
ROW_WALK = [(9298, -3850), (9306, -3856), (9314, -3862), (9322, -3863.5)]


def _lane(cell):
    """Exactly the traffic-lane buffer the checker uses."""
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
        return                                              # far away: canopy + shops say enough
    bx = shapely.box(*D.cells[cell]["bounds"])
    cut = shapely.union_all([_surface(cell, "carriageway"), _surface(cell, "pavement"),
                             _surface(cell, "path_paved"), _surface(cell, "cycleway"),
                             _lane(cell)] +
                            [b.poly() for b in D.buildings if b.poly().intersects(bx)])

    # ---- InsaOil: two pump islands and one pump each, inside the canopy, off the drives
    canopy = Polygon(D.by_id["w463538091"]["ring"])
    free = canopy.buffer(-1.2)
    for r in RO.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        g = RO.line(r)
        if g.intersects(canopy.buffer(3)):
            free = free.difference(g.buffer(2.6, cap_style=2))
    u = (math.cos(math.radians(41)), math.sin(math.radians(41)))   # the canopy's long axis
    v = (-u[1], u[0])
    base = (9329.5, -3865.5)
    for off in (2.3, -2.3):
        cx = base[0] + 1.5 * u[0] + off * v[0]
        cy = base[1] + 1.5 * u[1] + off * v[1]
        rect = affinity.translate(affinity.rotate(box(-4, -.75, 4, .75), 41, origin=(0, 0)), cx, cy)
        q = rect.intersection(free)
        if q.is_empty or q.area < 5:
            continue
        _worn(m, q, 0.18, "concrete", "#a29b8d")                   # the concrete island
        # one pump per island, a single panel across the island facing the road: the check
        # only allows 8 vertices over 20 cm inside a building polygon, and the canopy is one
        p = q.representative_point()
        gz = ground(p.x, p.y)
        d = (math.cos(math.radians(-49)), math.sin(math.radians(-49)))
        hw, z0, z1 = 0.34, 0.15, 1.65
        m.quad("metal",
               (p.x - d[0] * hw, p.y - d[1] * hw, gz + z0),
               (p.x + d[0] * hw, p.y + d[1] * hw, gz + z0),
               (p.x + d[0] * hw, p.y + d[1] * hw, gz + z1),
               (p.x - d[0] * hw, p.y - d[1] * hw, gz + z1), "#aca69a")

    # ---- worn walk from the shop row across to the station forecourt
    _worn(m, LineString(ROW_WALK).buffer(1.0, cap_style=2, join_style=2).difference(cut),
          0.105, "paving")

    # ---- worn dirt where the yard traffic has been, along the warehouse south face
    _worn(m, LineString([(9238, -3974), (9244, -3977), (9250, -3974), (9255, -3969)])
          .buffer(1.6, cap_style=2, join_style=2).difference(cut), 0.10, "soil")


def place(cell):
    g = ground
    # bench and bin where people wait outside the shops (on the old industrial apron)
    yield "furniture/bench", 9290, -3840, g(9290, -3840), 229, 1.0
    yield "furniture/bin_steel", 9291.8, -3838.3, g(9291.8, -3838.3), 0, 1.0
    # bin by the station shop
    yield "furniture/bin_steel", 9318, -3873, g(9318, -3873), 35, 1.0
    # containers the warehouse dumps in its yard, south of the slanted south face
    yield "furniture/container", 9241, -3976.5, g(9241, -3976.5), 12, 1.0
    yield "furniture/container_green", 9246, -3977.5, g(9246, -3977.5), -168, 1.0
    yield "furniture/trashbag", 9243.5, -3974.6, g(9243.5, -3974.6), 0, 1.0
    yield "furniture/trashbag", 9249.3, -3974.9, g(9249.3, -3974.9), 0, 1.0