"""c-1_26: Lyulin 7 east of bl. 703: the kindergarten yard of ДГ №64 "Първи юни", the
bus stops on бул. Д-р Петър Дертлиев, the retail row (Слави Ауто, Хубавата баница), the
garage sheds at the south and the big grass with the mapped playground point.
This file adds worn paths, the sand box and beds of the kindergarten yard, paved pads at
the stops and in front of the shops, gravel aprons at the sheds and the transformer hut,
play equipment at the mapped playground point and benches / bins / shrubs under the trees.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R

CELL = "c-1_26"

# ---- sizes (m) --------------------------------------------------------------------
PATH_W = 0.9
BED_H = 0.14
PAD_DZ = 0.14
EMBED = 0.12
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


def _bed(m, cx, cy, ang, L, Wd, dz=BED_H, mat="soil", color=SOIL_C):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ring = [(cx + u * L / 2 * c - v * Wd / 2 * s, cy + u * L / 2 * s + v * Wd / 2 * c)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.drape(mat, shapely.Polygon(ring), dz, 2.0, color=color)


def _apron(m, bid, buf, mat="gravel", dz=0.12):
    b = D.by_id[bid]
    g = shapely.Polygon(b.ring).buffer(buf, join_style=2)
    m.drape(mat, g, dz, 3.0, color=GRAVEL_C if mat == "gravel" else None)


# worn paths: yard links, stops, gate, parking to bl. 703
_PATHS = [
    ([(-1990.0, 3650.0), (-1985.0, 3644.0), (-1976.0, 3640.0)], PATH_W),      # between the two kindergartens
    ([(-1976.0, 3640.0), (-1962.0, 3633.0), (-1952.0, 3628.0)], 0.8),         # yard to the small pitch
    ([(-1910.0, 3610.0), (-1900.0, 3614.0), (-1888.0, 3618.0)], 0.8),         # stop along the sheds
    ([(-1920.0, 3726.0), (-1924.0, 3712.0), (-1927.0, 3703.0)], PATH_W),      # car park to bl. 703
    ([(-1999.9, 3771.3), (-1995.0, 3765.0), (-1990.0, 3760.0)], 0.8),         # mapped gate into the grass
    ([(-1939.0, 3771.0), (-1944.0, 3766.0)], 0.8),                            # playground point
]


def build(cell, m, lod):
    if cell != CELL:
        return
    polys = [b.poly() for b in D.buildings if b.get("cell") == CELL]
    for _p in polys:
        shapely.prepare(_p)

    for pts, w in _PATHS:
        _path(m, pts, w)

    # paved pads: bus stops on the boulevard and in front of the retail row
    for x, y in ((-1855.0, 3604.5), (-1910.1, 3614.0)):
        m.drape("paving_slab", Point(x, y).buffer(2.4, resolution=8), PAD_DZ, 3.0)
    _apron(m, "w26649805", 2.2, mat="paving_slab", dz=PAD_DZ)
    # gravel aprons: the three garage sheds and the transformer hut
    for bid in ("w26671142", "w26670703", "w26670866", "w26649908", "w26669557"):
        _apron(m, bid, 1.8)

    # kindergarten yard: sand box, beds along the fence
    _bed(m, -1985.0, 3646.0, 10, 3.4, 2.4, dz=0.10, mat="sand", color=SAND_C)
    for cx, cy, ang in ((-1988.0, 3634.0, 20), (-1978.0, 3636.0, 20), (-1998.0, 3664.0, -40)):
        _bed(m, cx, cy, ang, 4.0, 1.0)
    # flower beds at the boulevard
    for cx, cy, ang in ((-1857.0, 3608.0, -12), (-1851.0, 3636.0, -35), (-1912.0, 3609.0, -12)):
        _bed(m, cx, cy, ang, 3.2, 1.0)

    if lod >= 1:
        return
    # low timber edge around the sand box
    cx, cy = -1985.0, 3646.0
    for u, v, L, Wd in ((0, 1.25, 3.6, 0.10), (0, -1.25, 3.6, 0.10), (1.75, 0, 0.10, 2.6), (-1.75, 0, 0.10, 2.6)):
        z0 = ground(cx + u, cy + v) - EMBED
        w = Wall((cx + u - (L / 2 if Wd > 0.5 else Wd / 2), cy + v - (Wd / 2 if L > 0.5 else L / 2)),
                 (cx + u + (L / 2 if Wd > 0.5 else Wd / 2), cy + v + (Wd / 2 if L > 0.5 else L / 2)), z0, z0 + EMBED + 0.22)
        m.block("wood", w, 0, 0, w.L, 0.22, -0.05, 0.05, "#8d7a5f", back=True)


def place(cell):
    if cell != CELL:
        return
    polys = [b.poly() for b in D.buildings if b.get("cell") == CELL]
    spots = [
        ("furniture/bench", -1856.5, 3606.5, 250, 0.14),
        ("furniture/bench", -1911.5, 3616.0, 250, 0.14),
        ("furniture/bench_iron", -1852.0, 3636.5, 200, 0.14),
        ("furniture/bench", -1988.0, 3646.0, 190, 0.06),
        ("furniture/bench", -1921.0, 3724.5, 210, 0.06),
        ("furniture/bin_steel", -1858.5, 3605.0, 0, 0.14),
        ("furniture/bin_steel", -1913.0, 3615.0, 0, 0.14),
        ("furniture/bin_steel", -1849.5, 3638.0, 0, 0.14),
        ("furniture/picnic_table", -1941.0, 3773.5, 30, 0.06),
        ("furniture/swing", -1937.5, 3769.5, 20, 0.06),
        ("furniture/slide", -1941.5, 3772.0, 200, 0.06),
        ("trees/shrub", -1860.0, 3612.0, 0, 0.06),
        ("trees/shrub", -1870.0, 3616.0, 0, 0.06),
        ("trees/shrub", -1905.0, 3610.0, 0, 0.06),
        ("trees/shrub", -1915.0, 3614.0, 0, 0.06),
        ("trees/shrub", -1848.0, 3634.0, 0, 0.06),
        ("trees/shrub_b", -1925.0, 3726.0, 0, 0.06),
    ]
    for name, x, y, rot, dz in spots:
        if not _free(x, y, polys):
            continue
        yield name, x, y, ground(x, y) + dz, rot, 1.0