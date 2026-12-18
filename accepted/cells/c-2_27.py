"""c-2_27: the north part of Lyulin 7: bl. 727, the school "704-та" with its yard and the
memorial plaza of Индира Ганди, bl. 708, bl. 707 with the small playground at the west,
the kiosk, the substation and the bus shelter on "704-та".
This file adds worn dirt paths (gate, doors, shelter), the paved memorial plaza with its
bed and benches, the shelter paving, the sand under the west playground and gravel aprons
at the kiosk and the substation. Nothing is invented: every path joins a real door, gate
or footway; every prop is kept out of traffic lanes and out of buildings.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-2_27"

# ---- sizes (m) --------------------------------------------------------------------
PATH_W = 0.9
PLAZA_R = 5.0           # paved plaza around the memorial
PAD_DZ = 0.14
SOIL_C = None          # the soil texture already carries its natural colour
SAND_C = None          # ... and so does the sand texture
GRAVEL_C = "#a9a49a"

_SF = {}


def _cls(x, y):
    sf = _SF.get("s")
    if sf is None:
        sf = _SF["s"] = surfaces(CELL)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, Point(x, y)):
            return k
    return None


_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _free(x, y, polys):
    if R.in_lane(x, y):
        return False
    if _cls(x, y) in _BLOCK:
        return False
    for poly in polys:
        if poly.buffer(-0.3).contains(Point(x, y)):
            return False
    return True


def _path(m, pts, width=PATH_W, mat="soil", dz=0.10, color=SOIL_C):
    f = lambda xs, ys: ground(xs, ys) + dz
    m.ribbon(mat, pts, width, f, color=color)


def _bed(m, cx, cy, ang, L, Wd, dz=0.14, mat="soil", color=SOIL_C):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ring = [(cx + u * L / 2 * c - v * Wd / 2 * s, cy + u * L / 2 * s + v * Wd / 2 * c)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.drape(mat, shapely.Polygon(ring), dz, 2.0, color=color)


def _apron(m, bid, buf, mat="gravel", dz=0.12):
    b = D.by_id[bid]
    g = shapely.Polygon(b.ring).buffer(buf, join_style=2)
    m.drape(mat, g, dz, 3.0, color=GRAVEL_C if mat == "gravel" else None)


# worn paths: school gate into the yard, memorial plaza to the footway, bl. 727 west
# side down to the passage footway of its north door, west gate into the parking, shelter
_PATHS = [
    ([(-2094.85, 3877.36), (-2097.0, 3871.0), (-2098.5, 3866.5)], PATH_W),
    ([(-2095.79, 3834.8), (-2095.3, 3825.3)], PATH_W),
    ([(-2170.0, 3838.2), (-2169.8, 3833.0), (-2169.6, 3828.0), (-2169.4, 3824.0), (-2169.45, 3821.25)], PATH_W),
    ([(-2189.92, 3847.79), (-2178.0, 3849.5)], PATH_W),
    ([(-2108.0, 3961.2), (-2113.2, 3964.4)], 0.8),
]


def build(cell, m, lod):
    if cell != CELL:
        return
    polys = [b.poly() for b in D.buildings if b.get("cell") == CELL]
    for _p in polys:
        shapely.prepare(_p)

    for pts, w in _PATHS:
        _path(m, pts, w)

    # paved memorial plaza around the statue, shelter paving, sand under the west playground
    m.drape("paving_slab", Point(-2095.79, 3838.01).buffer(PLAZA_R, resolution=16), 0.13, 3.0)
    m.drape("paving_slab", Point(-2114.69, 3965.74).buffer(2.6, resolution=12), PAD_DZ, 3.0)
    m.drape("sand", Point(-2192.59, 3953.05).buffer(4.2, resolution=16), 0.09, 3.0, color=SAND_C)

    # gravel aprons: the substation and the kiosk (3 cm below the pavement on purpose)
    _apron(m, "w26668237", 1.2, dz=0.11)
    _apron(m, "m1799123908", 1.2, dz=0.11)

    # planted bed at the north-east corner of the plaza, on its paving
    _bed(m, -2093.0, 3841.6, 30, 3.2, 1.0, dz=0.16)


def place(cell):
    if cell != CELL:
        return
    polys = [b.poly() for b in D.buildings if b.get("cell") == CELL]
    spots = [
        # memorial plaza: benches with their backs to the school wall, facing the statue
        ("furniture/bench", -2099.3, 3838.0, 0, 0.13),
        ("furniture/bench", -2092.3, 3838.0, 180, 0.13),
        ("furniture/bin_steel", -2094.0, 3835.6, 0, 0.13),
        ("trees/shrub", -2091.8, 3840.8, 0, 0.14),
        # north gate of the school yard
        ("furniture/bench", -2093.0, 3875.6, 229, 0.06),
        ("furniture/bike_rack", -2096.6, 3875.6, 327, 0.06),
        # bus shelter on "704-та"
        ("furniture/bench", -2113.0, 3964.2, 329, 0.14),
        ("furniture/bin_steel", -2116.2, 3964.6, 0, 0.14),
        # block doors
        ("furniture/bench", -2145.8, 3912.0, 143, 0.06),
        ("furniture/bin_steel", -2038.0, 3957.6, 0, 0.06),
        # the small playground at the west end, on its sand
        ("furniture/swing", -2194.0, 3953.8, 332, 0.10),
        ("furniture/slide", -2191.8, 3955.0, 200, 0.10),
        ("furniture/picnic_table", -2193.2, 3956.4, 30, 0.10),
        ("furniture/bench", -2195.8, 3955.2, 326, 0.10),
        ("furniture/bin_steel", -2191.5, 3950.6, 0, 0.10),
    ]
    for name, x, y, rot, dz in spots:
        if not _free(x, y, polys):
            continue
        yield name, x, y, ground(x, y) + dz, rot, 1.0