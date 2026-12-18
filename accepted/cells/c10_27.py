"""c10_27 (gara Zaharna fabrika): the station square gets its paved apron reaching
from the station wall to the kerb (the zebra crossing steps straight onto it),
the old rail platform beside the main line, concrete planters along the kerb,
benches and an info board by the station.
"""
import math
import shapely
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces

CELL = "c10_27"
PLAZA_DZ = 0.12         # new paving over the ground picture, above grass (0.06)
PLAT_TOP = -23.9        # platform surface; terrain here is about -24.6


def build(cell, m, lod):
    if lod:
        return

    # --- paved apron in front of the station (station footprint stays out)
    station = D.by_id["w89573620"].poly().buffer(0.6)
    apron = shapely.box(203, 3889, 297, 3953).difference(station)
    m.drape("paving_slab", apron, PLAZA_DZ, step=4)

    # --- the old rail platform beside the main line (w583490306), station side
    rail = [(176.9, 3945.1), (212.2, 3958.9), (229.2, 3965.6), (246.7, 3972.5)]
    off = []
    for i, p in enumerate(rail):
        a = rail[max(i - 1, 0)]
        b = rail[min(i + 1, len(rail) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        off.append((p[0] + dy / L * 4.0, p[1] - dx / L * 4.0))   # south-east side
    plat = shapely.LineString(off).buffer(2.3, cap_style=2, join_style=2)
    plat = plat.intersection(shapely.box(200, 3800, 400, 4000)).difference(station)
    for part in getattr(plat, "geoms", [plat]):
        if part.is_empty or part.geom_type != "Polygon":
            continue
        m.prism("concrete", list(part.exterior.coords), PLAT_TOP - 1.2, PLAT_TOP, top_mat="concrete")

    # --- concrete planters along the kerb of the square
    for (x, y) in ((250, 3914.5), (258, 3917.5), (266, 3920.5)):
        z0 = float(ground(x, y))
        m.prism("concrete", [(x - .7, y - .7), (x + .7, y - .7), (x + .7, y + .7), (x - .7, y + .7)], z0 - .1, z0 + .5)
        m.quad("grass", (x - .6, y - .6, z0 + .56), (x + .6, y - .6, z0 + .56),
               (x + .6, y + .6, z0 + .56), (x - .6, y + .6, z0 + .56), color="#5f7048")


def place(cell):
    g = lambda x, y: float(ground(x, y)) + 0.12
    yield "furniture/bench", 243.0, 3922.0, g(243, 3922), 235.0, 1.0        # facing the station
    yield "furniture/bench", 252.0, 3926.0, g(252, 3926), 235.0, 1.0
    yield "furniture/info_board", 263.0, 3930.0, g(263, 3930), 215.0, 1.0