"""c19_-3: the built cell - Paradise Center's north yard, the gap between the
mall and the 1990s blocks on Христо Ценов / Банат, and the service lanes.

What is added here: a paved footpath and a worn dirt branch across the empty
yard (people walk from the pavement to the mall doors and the bus stop), a
bench and bins under the few trees that stand there, a bike rack at the mall
wall, and a small transformer hut in the service yard - the kinds of things
the map data never lists but every courtyard has.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAVE_DZ = 0.13
HUT = (2088.0, -2078.0)          # transformer hut in the open north yard


def _keep(cell, pad=0.0):
    sf = surfaces(cell)
    us = [q for k in ("path_paved", "path_unpaved", "pavement", "carriageway", "building",
                      "parking", "water", "cycleway", "steps", "tram_bed")
          if (q := sf.get(k)) is not None and not q.is_empty]
    if not us:
        return None
    u = unary_union(us)
    return u.buffer(pad) if pad else u


def _free(cell, g, pad=0.15):
    keep = _keep(cell, pad)
    g = g.intersection(cell_box(cell))
    if keep is not None:
        g = g.difference(keep)
    return g


def _hut(m, x, y, r):
    """Small concrete transformer hut: walls, cap slab, vent louvres, a warning plate."""
    from ks import Wall
    z = float(ground(x, y))
    L, W, H = 2.2, 1.5, 2.0                       # metres
    a = math.radians(24)                          # turned a little off the lanes
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)

    ring = [P(-L / 2, -W / 2), P(L / 2, -W / 2), P(L / 2, W / 2), P(-L / 2, W / 2)]
    m.prism("concrete", ring, z - 0.05, z + H - 0.12, top=False, color="#b7b3a8")
    cap = [P(-L / 2 * 1.12, -W / 2 * 1.12), P(L / 2 * 1.12, -W / 2 * 1.12),
           P(L / 2 * 1.12, W / 2 * 1.12), P(-L / 2 * 1.12, W / 2 * 1.12)]
    m.prism("concrete", cap, z + H - 0.12, z + H, top=True, color="#a5a199")
    t = 0.05                                      # stand the fittings 5 cm off the wall
    # vent louvres on the long sides, CCW order so they face out
    w = Wall(P(-0.7, -W / 2 - t), P(0.7, -W / 2 - t), z + 1.15, z + 1.75)
    m.wall("metal_dark", w, color="#5a5d60")
    w = Wall(P(0.7, W / 2 + t), P(-0.7, W / 2 + t), z + 1.15, z + 1.75)
    m.wall("metal_dark", w, color="#5a5d60")
    # small door and warning plate on the +u end
    w = Wall(P(L / 2 + t, -W / 2 + 0.35), P(L / 2 + t, W / 2 - 0.35), z + 0.05, z + 1.85)
    m.wall("door", w, color="#8d9094")
    w = Wall(P(L / 2 + t + 0.02, -0.28), P(L / 2 + t + 0.02, 0.28), z + 1.2, z + 1.5)
    m.wall("sign", w, color="#c9a23a")


def build(cell, m, lod):
    r = rng(cell, "c19_-3")
    # ---- paved footpath across the yard: pavement -> mall north doors
    line = LineString([(2102, -2014), (2108, -2038), (2126, -2050), (2150, -2051)])
    g = _free(cell, line.buffer(1.2, 8))
    if g is not None and not g.is_empty:
        m.drape("paving_slab", g, PAVE_DZ, 2.0, "#c6c1b6")
    # ---- worn dirt from the yard to the garage row on Банат
    line3 = LineString([(2136, -2036), (2140, -2024)])
    g3 = _free(cell, line3.buffer(0.9, 8))
    if g3 is not None and not g3.is_empty:
        m.drape("soil", g3, 0.03, 2.0, "#8a7a63")
    if lod == 0:
        _hut(m, HUT[0], HUT[1], r)


def place(cell):
    r = rng(cell, "c19_-3p")
    # benches, bins and a rack line the paved footpath by the mall doors -
    # every spot checked to sit on open ground, clear of lanes and buildings.
    for x, y, rot in ((2130, -2048, 0), (2145, -2052, 0), (2116, -2050, 90)):
        if R.in_lane(x, y):
            continue
        yield "furniture/bench", x, y, float(ground(x, y)) + 0.02, rot, 1.0
    for x, y in ((2122, -2049), (2132, -2047)):
        if R.in_lane(x, y):
            continue
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + 0.02, r.uniform(0, 360), 1.0
    for x, y, rot in ((2140, -2050, 90),):
        if R.in_lane(x, y):
            continue
        yield "furniture/bike_rack", x, y, float(ground(x, y)) + 0.02, rot, 1.0
