"""Cell c22_19 — the Serdika archaeological park, Maria Louiza north, Трапезица.

The park layer the data leaves bare: benches and bins on the paths between the
ruined walls (the west wall of Serdica and the church of St Panteleimon had no
seat within 100 m), planters with shrubs at the park entrances, bike racks by
the metro exits, and one café terrace (table, parasol, chairs) at Thai-Чай on
Трапезица. Positions checked offline against the traffic-lane buffers and the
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
    (2680.4, 2329.5, -103),  # Thai-Чай, Трапезица court
]

# planters: (x, y, rotation deg)
PLANTERS = [
    (2606.0, 2266.0, 90),    # Serdika park, west path
    (2606.0, 2294.0, 90),
    (2634.0, 2258.0, 0),
    (2642.0, 2282.0, 0),
    (2646.0, 2310.0, 0),
    (2662.0, 2206.0, 0),     # Maria Louiza corner
]

# extra furniture for place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 2612.9, 2325.8, -45, 1.0),
    ("furniture/bench", 2642.0, 2360.1, 45, 1.0),
    ("furniture/bench", 2647.5, 2378.9, -45, 1.0),
    ("furniture/bench", 2685.6, 2216.7, 135, 1.0),
    ("furniture/bench", 2702.7, 2232.0, 135, 1.0),
    ("furniture/bench", 2703.9, 2269.9, -45, 1.0),
    ("furniture/bench", 2722.9, 2211.3, -45, 1.0),
    ("furniture/bench", 2747.4, 2254.4, 45, 1.0),
    ("furniture/bench", 2754.4, 2214.4, 45, 1.0),
    ("furniture/bench", 2662.8, 2206.5, -90, 1.0),
    ("furniture/bin_steel", 2614.5, 2325.8, 0, 1.0),
    ("furniture/bin_steel", 2649.1, 2378.9, 0, 1.0),
    ("furniture/bin_steel", 2704.3, 2232.0, 0, 1.0),
    ("furniture/bin_steel", 2724.5, 2211.3, 0, 1.0),
    ("furniture/bin_steel", 2756.0, 2214.4, 0, 1.0),
    ("furniture/bike_rack", 2686.7, 2233.7, 180, 1.0),
    ("furniture/bike_rack", 2754.7, 2225.8, 0, 1.0),
    ("furniture/bike_rack", 2701.1, 2291.0, 135, 1.0),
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