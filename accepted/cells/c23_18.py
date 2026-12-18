"""Cell c23_18 — the Съборна / Цар Калоян junction, the Presidency and the Rotunda.

A quiet layer of city furniture: low stone planters with shrubs on the wide
pavements of the junction and along Съборна, benches where the existing seven
stop (the parliament end of the cell had none), a bin beside each bench group
and a bike rack by the metro entrance. Positions checked offline against the
traffic-lane buffers and building outlines; nothing stands in a lane.
"""
import shapely
from shapely.geometry import Point, box as SBox
from shapely.ops import unary_union

from ks import D, ground, surfaces

# ------------------------------------------------------------------ constants
PLANTER_W, PLANTER_D, PLANTER_H = 1.6, 0.65, 0.56      # stone trough
SHRUB_H = 0.5                                          # shrub box above the rim

# planters: (x, y, rotation deg)
PLANTERS = [
    (2818.0, 2094.0, 0),     # Съборна, west of the junction
    (2854.0, 2094.0, 0),
    (2886.0, 2014.0, 0),     # Цар Калоян south pavement
    (2894.0, 2050.0, 90),
    (2894.0, 2074.0, 90),
    (2906.0, 2190.0, 0),     # Presidency, east corner
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 2833.2, 2142.3, -90, 1.0),
    ("furniture/bench", 2884.7, 2008.7, 180, 1.0),
    ("furniture/bench", 2922.1, 2063.9, 45, 1.0),
    ("furniture/bench", 2991.7, 2003.5, 45, 1.0),
    ("furniture/bench", 2851.5, 2162.9, -45, 1.0),
    ("furniture/bench", 2876.6, 2167.8, -135, 1.0),
    ("furniture/bench", 2903.9, 2119.2, 45, 1.0),
    ("furniture/bench", 2920.2, 2082.8, -45, 1.0),
    ("furniture/bench", 2922.6, 2101.5, 45, 1.0),
    ("furniture/bench", 2931.0, 2145.8, 45, 1.0),
    ("furniture/bin_steel", 2834.8, 2142.3, 0, 1.0),
    ("furniture/bin_steel", 2923.7, 2063.9, 0, 1.0),
    ("furniture/bin_steel", 2853.1, 2162.9, 0, 1.0),
    ("furniture/bin_steel", 2905.5, 2119.2, 0, 1.0),
    ("furniture/bin_steel", 2924.2, 2101.5, 0, 1.0),
    ("furniture/bike_rack", 2921.9, 2158.3, 270, 1.0),
]

_CACHE = {}


def _guards(cell):
    """(lane, buildings) buffers exactly like the checker uses."""
    g = _CACHE.get(cell)
    if g is None:
        bx = D.cells[cell]["bounds"]
        near = SBox(*bx).buffer(30)
        from ks import roads as RO
        lane = unary_union([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                            for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                            and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
        bld = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
        shapely.prepare(lane); shapely.prepare(bld)
        g = _CACHE[cell] = (lane, bld)
    return g


def _planter(m, x, y, rot, lod):
    z = ground(x, y)
    m.box("stone", (x, y, z + PLANTER_H / 2), (PLANTER_W, PLANTER_D, PLANTER_H), rot=rot, color="#b3a897")
    if not lod:
        m.box("grass", (x, y, z + PLANTER_H + SHRUB_H / 2 - .12), (PLANTER_W - .18, PLANTER_D - .16, SHRUB_H),
              rot=rot, color="#5f7a45", bottom=False)


def build(cell, m, lod):
    lane, bld = _guards(cell)
    for x, y, rot in PLANTERS:
        p = Point(x, y)
        if lane.contains(p) or bld.contains(p):
            continue
        _planter(m, x, y, rot, lod)


def place(cell):
    lane, bld = _guards(cell)
    sf = surfaces(cell)
    hard = [sf.get(k) for k in ("pavement", "path_paved")]
    soft = [sf.get(k) for k in ("grass", "yard")]
    for name, x, y, rot, sc in PROPS:
        p = Point(x, y)
        if lane.contains(p) or bld.contains(p):
            continue
        z = ground(x, y)
        if any(g is not None and not g.is_empty and shapely.contains(g, p) for g in hard):
            z += 0.13
        elif any(g is not None and not g.is_empty and shapely.contains(g, p) for g in soft):
            z += 0.06
        yield name, x, y, z, rot, sc