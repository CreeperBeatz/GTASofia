"""c09_28 - the school on Biljanini izvori 7 and the depot yards to its south.
Worn dirt paths from the school gate down to the big lawn, benches and bike racks by the
school entrance, a picnic table under the trees, container groups by the depot."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06}


def _z(cell):
    """ground height + the surface offset, so props sit on the surface they stand on"""
    sf = surfaces(cell)

    def z(x, y):
        p = Point(x, y)
        for k, g in sf.items():
            if k in _DZ and g is not None and shapely.covers(g, p): return float(ground(x, y)) + _DZ[k]
        return float(ground(x, y))
    return z


def worn(m, pts, width=2.4, dz=.10, step=2, seed="path"):
    """A worn dirt shortcut: a soil ribbon on the grass, jittered so it is not a straight line."""
    r = rng(pts[0][0], pts[0][1], seed)
    mid = [(x + r.uniform(-.7, .7), y + r.uniform(-.7, .7)) for x, y in pts[1:-1]]
    g = LineString([pts[0], *mid, pts[-1]]).buffer(width / 2, cap_style=1, join_style=1)
    m.drape("soil", g, dz, step=step)


# worn shortcuts: school gate down to the lawn, and across to the depot
PATHS = [
    ([(115, 4116), (113, 4104), (108, 4092), (100, 4080), (95, 4070), (88, 4058), (78, 4048)], 2.6),   # school -> lawn -> depot
    ([(140, 4116), (143, 4104), (148, 4094)], 2.2),                            # east branch to the trees
    ([(76, 4128), (60, 4127), (45, 4130)], 2.0),                               # west side to the pavement
]


def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    for i, (pts, w) in enumerate(PATHS):
        worn(m, pts, w, step=step, seed=f"path{i}")


def place(cell):
    z = _z(cell)
    F = "furniture/"
    out = [
        # by the school entrance: benches, bike racks, drinking fountain
        ("bench", 108, 4114, 180), ("bench", 120, 4113, 180), ("bin_steel", 112, 4115, 0),
        ("bin_steel", 122, 4114, 0), ("bike_rack", 126, 4114, 90), ("drinking_fountain", 114, 4114, 0),
        ("postbox", 117, 4113, 180),
        # under the trees on the lawn
        ("picnic_table", 98, 4077, 30), ("bench", 92, 4073, 300), ("bench", 103, 4077, 0),
        # north side of the street, by the lamp
        ("bench_iron", 109, 4184, 180),
        # container group by the depot wall
        ("container", 72, 4046, 0), ("container", 73.6, 4046.2, 0), ("trashbag", 71, 4045, 0),
    ]
    for name, x, y, rot in out:
        yield F + name, x, y, z(x, y), rot, 1.0