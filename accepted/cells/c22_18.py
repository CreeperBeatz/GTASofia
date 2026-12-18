"""Cell c22_18 — Vitosha pedestrian mall, Maria Louiza, the cathedral quarter.

The everyday layer the map data does not carry: café terraces (table, parasol,
two chairs) in front of the restaurants on Maria Louiza and Съборна, low stone
planters with shrubs along the mall kerbs, and the benches / bins that were
missing from the whole promenade (the data has 75 trees but no seat at all).
Every spot was checked offline against the traffic-lane buffers and the
building outlines; nothing stands in a lane or inside a building.
"""
import math

import shapely
from shapely.geometry import Point, box as SBox
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces

# ------------------------------------------------------------------ constants
PLANTER_W, PLANTER_D, PLANTER_H = 1.6, 0.65, 0.56      # stone trough
SHRUB_H = 0.5                                          # shrub box above the rim
TABLE_R, TABLE_Z = 0.42, 0.74                          # café table top
PARASOL_R, PARASOL_Z = 1.25, 2.05                      # canopy rim / apex
UMBRELLAS = ("#a34f3e", "#8f9a6e", "#c2b49a", "#77685a")   # muted canvas

# café terraces: (x, y, direction along the front, deg)
TERRACES = [
    (2639.2, 2064.0, 78),    # Spaghetti Kitchen, Maria Louiza
    (2637.1, 2120.9, 168),   # Happy Bar & Grill
    (2747.7, 2182.0, -104),  # restaurant by the cathedral square
]

# planters: (x, y, rotation deg)
PLANTERS = [
    (2610.0, 2166.0, 0),
    (2614.0, 2142.0, 0),
    (2638.0, 2034.0, 90),
    (2638.0, 2130.0, 90),
    (2638.0, 2162.0, 90),
    (2646.0, 2106.0, 90),
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 2644.3, 2084.8, 135, 1.0),
    ("furniture/bench", 2656.3, 2065.1, 45, 1.0),
    ("furniture/bench", 2665.1, 2157.8, -45, 1.0),
    ("furniture/bench", 2666.2, 2113.6, 45, 1.0),
    ("furniture/bench", 2672.3, 2009.9, 45, 1.0),
    ("furniture/bench", 2673.3, 2099.2, 45, 1.0),
    ("furniture/bench", 2677.2, 2033.6, -45, 1.0),
    ("furniture/bench", 2683.9, 2112.2, 45, 1.0),
    ("furniture/bench", 2691.6, 2097.4, 45, 1.0),
    ("furniture/bench", 2751.0, 2015.1, 45, 1.0),
    ("furniture/bench", 2782.9, 2017.5, 135, 1.0),
    ("furniture/bench", 2789.5, 2105.5, -45, 1.0),
    ("furniture/bench", 2635.3, 2045.2, 90, 1.0),
    ("furniture/bench", 2660.3, 2087.3, 180, 1.0),
    ("furniture/bench", 2637.2, 2161.6, 180, 1.0),
    ("furniture/bench", 2621.7, 2094.0, 45, 1.0),
    ("furniture/bin_steel", 2645.9, 2084.8, 0, 1.0),
    ("furniture/bin_steel", 2666.7, 2157.8, 0, 1.0),
    ("furniture/bin_steel", 2673.9, 2009.9, 0, 1.0),
    ("furniture/bin_steel", 2678.8, 2033.6, 0, 1.0),
    ("furniture/bin_steel", 2693.2, 2097.4, 0, 1.0),
    ("furniture/bin_steel", 2781.3, 2017.5, 0, 1.0),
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
    if lod:
        m.box("stone", (x, y, z + PLANTER_H / 2), (PLANTER_W, PLANTER_D, PLANTER_H), rot=rot, color="#b3a897")
        return
    m.box("stone", (x, y, z + PLANTER_H / 2), (PLANTER_W, PLANTER_D, PLANTER_H), rot=rot, color="#b3a897")
    m.box("grass", (x, y, z + PLANTER_H + SHRUB_H / 2 - .12), (PLANTER_W - .18, PLANTER_D - .16, SHRUB_H),
          rot=rot, color="#5f7a45", bottom=False)


def _terrace(m, x, y, along, r):
    """One café table with parasol and two chairs, on the pavement."""
    z = ground(x, y)
    a = math.radians(along)
    ux, uy = math.cos(a), math.sin(a)          # along the front
    m.tube("metal_dark", [(x, y, z), (x, y, z + PARASOL_Z + .35)], .035, 6, "#4a4d50")
    m.revolve("fabric", [(0.0, PARASOL_Z + .37), (PARASOL_R, PARASOL_Z)], (x, y, z), 8,
              color=r.choice(UMBRELLAS))
    m.tube("metal_dark", [(x, y, z), (x, y, z + TABLE_Z)], .045, 6, "#55585c")
    m.revolve("plastic", [(0.0, TABLE_Z), (TABLE_R, TABLE_Z), (TABLE_R, TABLE_Z + .04), (0.0, TABLE_Z + .04)],
              (x, y, z), 10, color="#ddd6c6")
    for s in (-1, 1):                          # chairs facing the table
        cx, cy = x + ux * s * .8, y + uy * s * .8
        m.box("metal_dark", (cx, cy, z + .43), (.4, .4, .05), rot=along, color="#6a6d70")
        m.box("metal_dark", (cx + ux * s * .18, cy + uy * s * .18, z + .62), (.4, .05, .38), rot=along, color="#6a6d70")
        m.box("metal_dark", (cx, cy, z + .21), (.34, .34, .4), rot=along, color="#55585c", bottom=False)


def build(cell, m, lod):
    lane, bld = _guards(cell)
    r = rng(cell, "street-life")
    for x, y, rot in PLANTERS:
        p = Point(x, y)
        if lane.contains(p) or bld.contains(p):
            continue
        _planter(m, x, y, rot, lod)
    if lod:
        return
    for x, y, along in TERRACES:
        p = Point(x, y)
        if shapely.intersects(lane, p.buffer(1.6)) or shapely.intersects(bld, p.buffer(1.0)):
            continue
        _terrace(m, x, y, along, r)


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