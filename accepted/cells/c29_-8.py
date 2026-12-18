"""c29_-8: the yard of the Student Town blocks (бл. 42) and the panel slab on Проф. Кирил Попов.
Worn and paved paths between the two long blocks, the fountain court, a clothes line in the
service gap, benches by the fountain, a hard standing for the waste containers, and a gravel
link to the fitness corner by Франсоа Митеран."""
import math
import numpy as np
from shapely.geometry import LineString, Point
from ks import D, ground, rng, cell_box
from ks import roads as R

PAVE_DZ = 0.13          # square slabs on the pavement level
WORN_DZ = 0.02          # dirt / gravel shortcuts
GRASS_DZ = 0.06

PATH_W = 2.0            # main paved path
WORN_W = 1.4            # worn shortcut


def _ribbon(m, pts, w, mat, dz, color=None):
    m.ribbon(mat, pts, w, z=lambda xs, ys: ground(xs, ys) + dz, color=color)


def _post(m, x, y, h, r=0.04, mat="metal"):
    z = ground(x, y)
    m.tube(mat, [(x, y, z), (x, y, z + h)], r, sides=6)


def build(cell, m, lod):
    r = rng(cell, "yard")
    cb = cell_box(cell)

    # ---- main paved path: from the Митеран pavement, round the university, to the fountain
    main = [(4162, -3066), (4160, -3086), (4158, -3110), (4156, -3132), (4146, -3146), (4137, -3152)]
    if lod == 0:
        _ribbon(m, main, PATH_W, "paving", PAVE_DZ)
        # spur to the dormitory east face and on to the south cell edge
        _ribbon(m, [(4137, -3152), (4128, -3154), (4122, -3155)], 1.6, "paving", PAVE_DZ)
        _ribbon(m, [(4137, -3152), (4135, -3172), (4132, -3190), (4131, -3199)], 1.6, "paving", PAVE_DZ)
        # worn service path through the gap between slab and dormitory
        _ribbon(m, [(4062, -3162), (4075, -3163), (4086, -3164), (4087, -3180), (4086, -3196)], WORN_W, "gravel", WORN_DZ)
        # gravel link from the Митеран pavement to the fitness corner
        _ribbon(m, [(4166, -3064), (4172, -3062), (4176, -3058)], 1.6, "gravel", WORN_DZ)
        # hard standing under the waste containers
        m.polygon("concrete", [(4172.5, -3066.5), (4177.5, -3066.5), (4177.5, -3062.0), (4172.5, -3062.0)],
                  z=lambda xs, ys: ground(xs, ys) + 0.05)
    else:
        _ribbon(m, main, PATH_W, "paving", PAVE_DZ)

    if lod == 0:
        # ---- clothes line in the service gap between the two blocks
        for x, y in ((4086.6, -3160), (4086.6, -3170), (4086.6, -3180)):
            _post(m, x, y, 2.2, 0.035, "metal_dark")
        for y in (-3160, -3170, -3180):
            m.tube("metal", [(4086.6, y, ground(4086.6, y) + 2.1), (4088.8, y, ground(4088.8, y) + 2.1)], 0.008, sides=4, caps=False)
        # a few clothes on the lines
        for i, y in enumerate((-3162, -3166, -3172, -3176)):
            x = 4087.2 + (i % 2) * 0.9
            z = ground(x, y)
            m.quad("fabric", (x, y, z + 1.9), (x + 0.7, y, z + 1.9), (x + 0.7, y, z + 1.1), (x, y, z + 1.1),
                   color=r.choice(["#c8c2b4", "#8fa3b8", "#b98a6a", "#d6d2c6"]))


def place(cell):
    # benches around the fountain court and on the Митеран pavement
    for x, y, rot in ((4131.5, -3147.5, 90), (4141.5, -3156.5, -90), (4159.5, -3067.5, 0)):
        z = ground(x, y) + PAVE_DZ
        yield "furniture/bench", x, y, z, rot, 1.0