"""c33_07: club-zone tennis courts, the brick slab east of them and the Яворов alley.

build(): worn dirt footways - one running between the court rows, one linking the courts
to the alley past the building's south end.
place(): bins and a bench by the courts, info board at the alley.
"""
import math
import shapely
from shapely.geometry import LineString

from ks import D, ground, rng

PATHS = [
    ([(4824.8, -156.0), (4820.0, -140.0), (4816.0, -120.0), (4818.0, -100.0), (4822.0, -80.0), (4828.0, -68.0)], 1.4),
    ([(4828.0, -68.0), (4840.0, -64.0), (4852.0, -62.0), (4864.0, -62.0)], 1.3),
    ([(4845.0, -130.0), (4860.0, -128.0), (4874.0, -128.0), (4886.0, -132.0)], 1.2),
]


def _path_poly(pts, w):
    return LineString(pts).buffer(w / 2.0, cap_style=2, join_style=2)


def build(cell, m, lod):
    step = 2.0 if lod == 0 else 6.0
    for pts, w in PATHS:
        m.drape("soil", _path_poly(pts, w), 0.09, step)


def place(cell):
    r = rng("c33_07", "detail")
    out = [
        ("furniture/bin_steel", 4857.2, -97.0, ground(4857.2, -97.0) + 0.02, r.uniform(0, 360), 1.0),
        ("furniture/bin_steel", 4831.0, -72.0, ground(4831.0, -72.0) + 0.02, r.uniform(0, 360), 1.0),
        ("furniture/bench_iron", 4866.0, -88.0, ground(4866.0, -88.0) + 0.06, 180.0, 1.0),
        ("furniture/info_board", 4876.0, -102.0, ground(4876.0, -102.0) + 0.13, 225.0, 1.0),
    ]
    for item in out:
        yield item