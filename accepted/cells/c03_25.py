"""Hand-made details of cell c03_25: the old tram-station house and its plaza.

The brick hall by the tram junction stands in a pedestrian plaza with a row of
benches on Централна алея, but the plaza is bare paving: four raised concrete
planters with clipped hedges frame the house, and two steel bins serve the
bench row (the map has no waste_basket points here, so nothing is placed
automatically). Heights and offsets are named constants below."""
import math
from ks import D, ground, kit, rng

CORNERS = [(-1160.07, 3500.84), (-1148.98, 3494.43), (-1136.54, 3515.82), (-1147.63, 3522.23)]
# (edge index, position along the edge 0..1, length, hedge height): three street sides
PLANTERS = [(0, .5, 3.0, .8), (1, .3, 3.0, .7), (1, .7, 3.0, .7), (2, .5, 3.0, .8)]
OFF = 1.5             # planter centre, m out from the wall
HALF_D = .35          # planter half depth, m
BINS = [(-1014.0, 3568.0), (-1024.2, 3555.9)]     # by the bench row on Централна алея


def _planter(m, ei, t, ln, h, lod, r):
    p, q = CORNERS[ei], CORNERS[(ei + 1) % 4]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    nx, ny = uy, -ux                                     # outward normal (ring is ccw)
    cx, cy = p[0] + ux * L * t + nx * OFF, p[1] + uy * L * t + ny * OFF
    z = float(ground(cx, cy))
    a, b = ln / 2, HALF_D
    ring = [(cx + ux * a - nx * b, cy + uy * a - ny * b),
            (cx + ux * a + nx * b, cy + uy * a + ny * b),
            (cx - ux * a + nx * b, cy - uy * a + ny * b),
            (cx - ux * a - nx * b, cy - uy * a - ny * b)]
    ring = ring[::-1]                                     # prism wants ccw
    if lod >= 2:
        m.prism("flat", ring, z - .05, z + .5, [], top_color="#a8a49a", color="#a8a49a")
        return
    inner = [(cx + (x - cx) * .88, cy + (y - cy) * .88) for x, y in ring]
    m.prism("concrete", ring, z - .05, z + .5, [inner], color="#a8a49a")
    m.polygon("soil", inner, z + .42)
    s, e = (cx - ux * (a - .25), cy - uy * (a - .25)), (cx + ux * (a - .25), cy + uy * (a - .25))
    kit.hedge(m, [s, e], [z + .40, z + .40], h, min(lod, 1), r, half=.30)


def build(cell, m, lod):
    r = rng(cell, "plaza")
    for ei, t, ln, h in PLANTERS:
        _planter(m, ei, t, ln, h, lod, r)


def place(cell):
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + .13, 0., 1.0