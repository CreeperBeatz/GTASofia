"""c-8_18: the warehouse yard north of Sukhodolska - a big store behind the
mapped fence loop, a two-storey office, and the little pond north-east of it.
The fence itself is mapped data (ground/barriers builds it). What the cell adds:
the gravel service track around the warehouse, worn paths to the office door and
the pond, bollards, vans, a container, and the bench/bin the pond lacks."""
import math
import shapely
from shapely.geometry import LineString, box as SBox
from ks import ground, rng

_DZ = .06          # yard/grass surfaces stand here

# ------------------------------------------------------------------ helpers (cell files stand alone)
def _path(m, pts, w=1.5, mat="soil", dz=.09, step=2, color=None):
    m.drape(mat, LineString(pts).buffer(w / 2, join_style=1, cap_style=1), dz, step, color)

def _track(m, pts, w=3.0, dz=.06):
    """Compacted-gravel service track inside the yard."""
    m.drape("gravel", LineString(pts).buffer(w / 2, join_style=1, cap_style=1), dz, 2)

# ------------------------------------------------------------------ layout
TRACK = [(-3228.5, 2000.0), (-3228.5, 2036.0), (-3234.0, 2041.0), (-3244.0, 2043.5)]
PATHS = [
    # office south door -> pond bench
    ([(-3298.0, 2043.6), (-3293.0, 2047.0), (-3288.0, 2051.0), (-3286.6, 2055.5)], 1.4),
]

BOLLARDS = [(-3312.0, 2041.8), (-3306.0, 2041.8), (-3300.0, 2041.8), (-3294.0, 2041.8),
            (-3231.2, 2000.8), (-3225.8, 2000.8)]

def build(cell, m, lod):
    r = rng(cell, "yard")
    step = 2 if lod == 0 else 4
    for pts, w in PATHS:
        _path(m, pts, w=w, step=step, color=None if lod else r.choice([None, "#d8cdb8"]))
    if lod == 0:
        _track(m, TRACK)

def place(cell):
    g = lambda x, y: ground(x, y) + _DZ
    # vans: one on the service track by the warehouse, one further north
    yield "vehicles/ducato", -3225.8, 2031.0, ground(-3225.8, 2031.0), 90.0, 1.0
    yield "vehicles/minivan", -3221.5, 2039.5, ground(-3221.5, 2039.5), 0.0, 1.0
    # container west of the office, inside the fence
    yield "furniture/container", -3326.0, 2042.0, g(-3326.0, 2042.0), 0.0, 1.0
    # bollards: office frontage + the track entrance
    for x, y in BOLLARDS:
        yield "furniture/bollard", x, y, g(x, y), 0.0, 1.0
    # the pond: a bench facing the water, a bin, shrubs on the banks
    yield "furniture/bench", -3288.5, 2062.0, g(-3288.5, 2062.0), 0.0, 1.0
    yield "furniture/bin_steel", -3286.8, 2058.8, g(-3286.8, 2058.8), 0.0, 1.0
    yield "furniture/trashbag", -3321.5, 2041.8, g(-3321.5, 2041.8), 0.0, 1.0
    yield "furniture/trashbag", -3231.5, 2044.5, g(-3231.5, 2044.5), 0.0, 1.0
    # street lamps inside the yard
    yield "lights/lamp_conc", -3227.0, 2045.5, g(-3227.0, 2045.5), 180.0, 1.0
    yield "lights/lamp_conc", -3245.0, 2070.0, g(-3245.0, 2070.0), 90.0, 1.0
    for x, y in ((-3272.0, 2050.8), (-3258.0, 2051.2), (-3249.5, 2055.5),
                 (-3289.5, 2072.0), (-3255.5, 2096.5), (-3283.0, 2097.0)):
        yield "trees/shrub", x, y, g(x, y), 0.0, 1.0