"""c52_10: one field cottage on the Iztochna tangenta, with the small fenced vegetable
garden and worn dirt path its owner keeps. Nothing else: this is open grass between
the expressway and the airfield edge."""
import math
import shapely
from ks import D, ground, rng

# worn path: from the tangenta kerb to the cottage door (east side)
PATH = [(8621.5, 427.0), (8614.0, 425.0), (8608.0, 423.5), (8605.6, 422.8)]
# vegetable plot south of the cottage, clear of the road which runs NE of the house
GARDEN = [(8603.0, 407.0), (8615.0, 407.0), (8615.0, 416.0), (8603.0, 416.0)]
GATE = (8607.0, 8609.6)          # gap in the north fence
POST_H = 1.05                    # fence post height, m
WIRE_Z = (.35, .62, .88)         # wire heights along the post


def _fence_run(m, m2, a, b, gz):
    """One straight fence run: posts every ~2.4 m, three wires (lod 0 only)."""
    L = math.dist(a, b); n = max(1, round(L / 2.4))
    for k in range(n + 1):
        t = k / n; x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = ground(x, y)
        m.tube("wood", [(x, y, z - .05), (x, y, z + POST_H)], .05, 5, "#8a7355")
    if m2 == 0:
        for h in WIRE_Z:
            z1 = ground(*a) + h; z2 = ground(*b) + h
            m.tube("metal_dark", [(a[0], a[1], z1), (b[0], b[1], z2)], .012, 4, "#5f5c55")


def build(cell, m, lod):
    step = 2 if lod == 0 else 8
    # worn dirt path from the road to the door
    m.drape("soil", shapely.LineString(PATH).buffer(.75, cap_style=2, join_style=2), .09, step)
    if lod == 0:
        # gravel apron at the door
        m.drape("gravel", shapely.Point(8606.4, 423.2).buffer(1.5), .08, step)
        # vegetable plot: tilled soil, low ridges draped on the ground (no floating boxes)
        plot = shapely.Polygon(GARDEN)
        m.drape("soil", plot, .12, step)
        for k in range(5):
            y = 408.4 + k * 1.7
            ridge = shapely.LineString([(8604.3, y), (8613.7, y)]).buffer(.28, cap_style=2)
            m.drape("soil", ridge, .17, step, "#8f7a58")
        # a few cabbage dots on three of the rows, never a full grid
        r = rng(cell, "crops")
        for k in (0, 2, 4):
            y = 408.4 + k * 1.7
            for j in range(9):
                if r.random() < .3: continue
                x = 8605.2 + j * 1.05 + r.uniform(-.12, .12)
                yy = y + r.uniform(-.1, .1); z = ground(x, yy)
                s = r.uniform(.16, .24)
                m.box("grass", (x, yy, z + .16 + s * .4), (s, s, s * .8), r.uniform(0, 60), "#5d7046")
        # low wire fence with a gate gap on the north side
        c = GARDEN
        _fence_run(m, lod, c[3], (GATE[0], 416.0), 0)
        _fence_run(m, lod, (GATE[1], 416.0), c[2], 0)
        _fence_run(m, lod, c[2], c[1], 0)
        _fence_run(m, lod, c[1], c[0], 0)
        _fence_run(m, lod, c[0], c[3], 0)
        if lod == 0:  # gate posts a little taller, a board leaning open
            for x in GATE:
                z = ground(x, 416.0)
                m.tube("wood", [(x, 416.0, z), (x, 416.0, z + 1.2)], .06, 5, "#7c6547")


def place(cell):
    return []