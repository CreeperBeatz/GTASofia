"""c18_-3: the wooded park south-west of the quarter, with one old garage
standing at its east edge where the footpath from the houses comes in.

Added: a gravel apron in front of the garage and a worn dirt branch that
follows the path people take from the apron into the park, one bench and a bin
where the path bends. Small things, but the cell is otherwise empty lawn.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

GAR = (1993.5, -2131.5)          # the garage w1576493430


def _keep(cell, pad=0.0):
    sf = surfaces(cell)
    us = [q for k in ("path_paved", "path_unpaved", "pavement", "carriageway", "building",
                      "parking", "water", "cycleway", "steps")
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


def build(cell, m, lod):
    r = rng(cell, "c18_-3")
    # gravel apron in front of the garage door
    g = _free(cell, Point(*GAR).buffer(3.2, 16), pad=0.1)
    if g is not None and not g.is_empty:
        m.drape("gravel", g, 0.04, 2.0, "#c8c4bc")
    # worn branch from the apron into the park, following the bend of the path
    line = LineString([(GAR[0] - 2.5, GAR[1] - 0.5), (1982, -2133), (1974, -2128)])
    g2 = _free(cell, line.buffer(0.8, 8), pad=0.05)
    if g2 is not None and not g2.is_empty:
        m.drape("soil", g2, 0.03, 2.0, "#8a7a63")
    if lod == 0:
        # a few low stones at the apron edge, the kind that end up there anyway
        for k in range(6):
            aa = r.uniform(0, 2 * math.pi); rr = r.uniform(2.6, 3.4)
            sx, sy = GAR[0] + rr * math.cos(aa), GAR[1] + rr * math.sin(aa)
            sz = float(ground(sx, sy))
            m.box("kerb", (sx, sy, sz + 0.06), (0.35, 0.25, 0.16), r.uniform(0, 180), "#9a968c")


def place(cell):
    r = rng(cell, "c18_-3p")
    x, y, rot = 1981.0, -2135.0, 20
    if not R.in_lane(x, y):
        yield "furniture/bench", x, y, float(ground(x, y)) + 0.02, rot, 1.0
    x, y = 1984.0, -2132.0
    if not R.in_lane(x, y):
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + 0.02, 0, 1.0
