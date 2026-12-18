"""c31_09: edge of the TV-tower park with the abandoned sports base and the sunken pools.

build(): worn dirt footpaths (bulvar sidewalk -> complex entrance -> pool deck) and a
concrete kerb ring where the pool deck meets the grass.
place(): the few benches / bins / info board the mapped data does not carry.
"""
import math
import shapely
from shapely.geometry import LineString, Polygon

from ks import D, ground, rng

# ---- worn dirt paths: [points, width m]
PATHS = [
    ([(4517.5, 358.0), (4508.0, 352.0), (4496.0, 346.0), (4486.0, 342.0), (4478.0, 344.0)], 1.6),
    ([(4478.0, 344.0), (4468.0, 352.0), (4461.0, 362.0), (4458.0, 372.0), (4462.0, 381.0)], 1.4),
    ([(4512.0, 303.0), (4508.0, 312.0), (4503.0, 322.0), (4500.0, 332.0), (4496.0, 346.0)], 1.3),
]
# ---- pool deck: the swimming-pool ring, buffered to a deck, kerbed where it meets grass
POOL = [(4456.23, 374.58), (4474.47, 358.47), (4495.72, 382.33), (4477.47, 398.46)]


def _path_poly(pts, w):
    return LineString(pts).buffer(w / 2.0, cap_style=2, join_style=2)


def build(cell, m, lod):
    step = 2.0 if lod == 0 else 6.0
    for pts, w in PATHS:
        g = _path_poly(pts, w)
        m.drape("soil", g, 0.09, step)                      # 3 cm above the grass drape
    if lod == 0:
        # concrete deck ring around the big pool: deck 2.5 m wide, low kerb at its outer edge
        pool = Polygon(POOL)
        bx = D.cells[cell]["bounds"]
        cellbox = shapely.box(*bx)
        deckfull = pool.buffer(2.5, join_style=2)
        m.drape("concrete", deckfull.intersection(cellbox), 0.10, 2.0)
        ring = list(deckfull.exterior.coords)
        for i in range(len(ring) - 1):
            clipped = shapely.LineString([ring[i], ring[i + 1]]).intersection(cellbox)
            for g in shapely.get_parts(clipped):
                if g.geom_type != "LineString" or g.length < 0.5:
                    continue                                  # no kerb across the cell border
                a, b = g.coords[0], g.coords[-1]
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                za = ground(*a) + 0.10
                m.box("kerb", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, za + 0.06),
                      (L, 0.18, 0.22), ang, "#a5a199")


def place(cell):
    r = rng("c31_09", "detail")
    # spots verified free of the w172049886 footprint (its ring covers the complex yard)
    out = [
        ("furniture/bench_iron", 4520.0, 360.0, ground(4520.0, 360.0) + 0.06, -120.0, 1.0),   # by the entrance gate
        ("furniture/bench_iron", 4466.5, 352.5, ground(4466.5, 352.5) + 0.06, 116.0, 1.0),    # pool-side path
        ("furniture/bin_steel", 4516.0, 355.0, ground(4516.0, 355.0) + 0.02, r.uniform(0, 360), 1.0),
        ("furniture/bin_steel", 4470.0, 350.0, ground(4470.0, 350.0) + 0.02, r.uniform(0, 360), 1.0),
        ("furniture/trashbag", 4471.0, 349.2, ground(4471.0, 349.2) + 0.02, r.uniform(0, 360), 0.9),
        ("furniture/info_board", 4511.5, 303.5, ground(4511.5, 303.5) + 0.02, -35.0, 1.0),
    ]
    for item in out:
        yield item