"""c18_11: hospital campus (public buildings) - quiet, well-kept grounds.

No big structures; a few benches and bins along the paved campus paths,
bollards at the gate paths, bike racks near the main entrance.
"""
import math
import shapely
from shapely.geometry import Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces


def _snap(g, x, y):
    if g is None or g.is_empty:
        return x, y
    pt = Point(x, y)
    if g.contains(pt):
        return x, y
    _, q = nearest_points(g, pt)
    return q.x, q.y


def _face_to(g, x, y, tx, ty):
    """rotation so the prop's front points at (tx, ty)"""
    return math.degrees(math.atan2(ty - y, tx - x))


def build(cell, m, lod):
    pass


def place(cell):
    S = surfaces(cell)
    paths = S.get("path_paved")
    # main campus path (1943,644)-(1979,674): two benches under the trees beside it,
    # snapped to the path centre line
    for bx, by, tx, ty in ((1958.0, 656.0, 1962.0, 664.0), (1968.0, 666.0, 1960.0, 660.0)):
        x, y = _snap(paths, bx, by)
        yield "furniture/bench", x, y, ground(x, y) + 0.13, _face_to(paths, x, y, tx, ty), 1.0
    # bin where the path meets the parking / entrance (1950,686)
    x, y = _snap(paths, 1951.0, 686.0)
    yield "furniture/bin_steel", x, y, ground(x, y) + 0.13, 20.0, 1.0
    # bollards across the gate footpaths so cars stay out (near the two gates)
    for bx, by in ((1960.8, 786.5), (1962.8, 788.0), (1960.8, 790.5),
                   (1978.0, 703.0), (1980.0, 704.5), (1982.0, 703.0)):
        yield "furniture/bollard", bx, by, ground(bx, by), 0.0, 1.0
    # bike racks by the entrance path junction (1976,691)
    for bx, by, rot in ((1973.0, 688.5, 15.0), (1975.5, 690.0, 15.0)):
        x, y = _snap(paths, bx, by)
        yield "furniture/bike_rack", x, y, ground(x, y) + 0.13, rot, 1.0
    # a bench pair on the big courtyard parking side (1935,706) area
    for bx, by, rot in ((1936.0, 706.0, 90.0), (1940.0, 710.0, 90.0)):
        x, y = _snap(paths, bx, by) if paths is not None else (bx, by)
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0