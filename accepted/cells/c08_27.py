"""c08_27 - the big yard behind houses bl. 72-74 and the park strip by the railway.
Worn dirt desire lines from the step street to the house doors, benches under the trees,
a small playground, container group by bl. 74."""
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


# worn desire lines across the yard, from the step street in the west to the doors
PATHS = [
    ([(-156, 3980), (-150, 3976), (-130, 3968), (-110, 3965), (-90, 3968), (-70, 3972), (-60, 3974)], 3.0),
    ([(-70, 3972), (-52, 3963), (-40, 3956), (-33, 3950)], 2.2),               # on to bl. 72
    ([(-70, 3972), (-55, 3978), (-45, 3982)], 2.2),                            # on to bl. 74
    ([(-110, 3965), (-109, 3945), (-106, 3925), (-100, 3910)], 2.0),           # south into the trees
]


def build(cell, m, lod):
    step = 2 if lod == 0 else 4
    for i, (pts, w) in enumerate(PATHS):
        worn(m, pts, w, step=step, seed=f"path{i}")


def place(cell):
    z = _z(cell)
    F = "furniture/"
    out = [
        # benches under the trees along the main line
        ("bench_iron", -131, 3957, 225), ("bench_iron", -118, 3954, 200), ("bench", -97, 3941, 180),
        ("bench", -80, 3968, 270),
        # bins where the paths pass
        ("bin_steel", -125, 3966, 0), ("bin_steel", -100, 3966, 0), ("bin_steel", -70, 3970, 0),
        # a small playground on the grass, west of the main bench
        ("slide", -136, 3948, 45), ("swing", -133, 3949, 0), ("seesaw", -130, 3952, 90),
        # containers by bl. 74 and a postbox at bl. 73
        ("container", -48, 3985, 90), ("container_green", -46.4, 3985.3, 90), ("trashbag", -49.5, 3984.2, 0),
        ("postbox", -62, 3968, 180),
    ]
    for name, x, y, rot in out:
        yield F + name, x, y, z(x, y), rot, 1.0