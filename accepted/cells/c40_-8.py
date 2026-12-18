"""c40_-8: the wooded slope south of бул. Андрей Ляпчев. One 6-fl brick apartment block on
the boulevard, two detached houses on Проф. Стоян Киркович, a forest crossed by a service
road and a dirt track. What the generic modules leave empty: the houses' yard gets a
clothesline, and the paved forest path and the track get a bench each so the walk has a
rest point."""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c40_-8"
X0, Y0, X1, Y1 = D.cells[CELL]["bounds"]

# ---- sizes (m)
LINE_H = 2.2           # clothesline posts
POST = 0.09            # post thickness
WOOD = "#8a6f52"       # weathered wood: the texture is neutral grey, pass the colour


def _clothesline(m, posts):
    """Four wooden posts with two wire runs strung between the end pairs, two heights."""
    zs = [ground(x, y) for (x, y) in posts]
    zmin = min(zs)
    for (x, y), z in zip(posts, zs):
        m.box("wood", (x, y, z + LINE_H / 2), (POST, POST, LINE_H), rot=0.0, color=WOOD)
    for h in (LINE_H - 0.15, LINE_H - 0.55):
        for a, b in ((0, 1), (3, 2)):
            xa, ya = posts[a]; xb, yb = posts[b]
            m.tube("metal_dark", [(xa, ya, zmin + h), (xb, yb, zmin + h)], 0.012, sides=4, color="#403e3b")


def build(cell, m, lod):
    if cell != CELL: return
    # clothesline in the yard west of the house on Киркович 27А
    _clothesline(m, [(6199.8, -3160.8), (6204.6, -3161.4), (6204.4, -3165.8), (6199.6, -3165.2)])


def _z(cell_sf, x, y):
    for k in ("pavement", "path_paved"):
        if k in cell_sf and cell_sf[k].contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y)


def place(cell):
    if cell != CELL: return
    sf = surfaces(cell)
    # bench and bin on the grass between the boulevard and the forest path, facing the path
    yield "furniture/bench", 6340.0, -3083.8, _z(sf, 6340.0, -3083.8), 270.0, 1.0
    yield "furniture/bin_steel", 6342.0, -3084.4, _z(sf, 6342.0, -3084.4), 0.0, 1.0
    # bench and picnic table where the dirt track bends through the meadow
    yield "furniture/bench", 6350.5, -3157.5, _z(sf, 6350.5, -3157.5), 0.0, 1.0
    yield "furniture/picnic_table", 6356.0, -3163.5, _z(sf, 6356.0, -3163.5), 20.0, 1.0