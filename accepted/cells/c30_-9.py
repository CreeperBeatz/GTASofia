"""c30_-9: the park of the Studentski complex south of the north edge, the low blocks
and the kindergarten of Prof. Atanas Manchev street along the south, the tower of the
west court. The park already has its paved path network and one worn north-south cut;
this cell adds the worn continuation north into the trees, a worn cross-link to the
east wood, benches at the cuts and at the street, bins at the entrances."""
import math
import shapely
from shapely.geometry import LineString, box
from shapely.ops import unary_union
from ks import D, ground, surfaces

PATH_W = 1.7          # worn path width, m
PATH_DZ = 0.08        # lies on top of the grass drape (dz 0.06)
STEP = 2.0

TRAILS = [
    [(4302, -3320), (4300, -3342), (4302, -3366), (4300, -3392)],   # worn cut, north on
    [(4288, -3323), (4301.5, -3322), (4302.5, -3322), (4322, -3325),
     (4342, -3322), (4358, -3326)],                                 # cross-link east
]
BENCHES = [
    (4299, -3333, 4301, -3335),
    (4306, -3352, 4303, -3352),
    (4330, -3319, 4330, -3324),
    (4290, -3249, 4290, -3243),
    (4316, -3247, 4316, -3242),
]
BINS = [(4304, -3345), (4306, -3260), (4296, -3249)]
PICNIC = [(4308, -3348, 0.0)]


def _free(cell):
    """Cell ground a path may cover: not building, road, pavement, parking, water or
    an already mapped path."""
    sf = surfaces(cell)
    keys = ("building", "cut", "carriageway", "tram_bed", "pavement", "path_paved",
            "path_unpaved", "parking", "water", "steps", "cycleway", "playground", "pitch")
    parts = [sf[k] for k in keys if sf.get(k) is not None]
    blocked = shapely.make_valid(unary_union(parts)) if parts else shapely.Polygon()
    return shapely.make_valid(box(*D.cells[cell]["bounds"]).difference(blocked))


def build(cell, m, lod):
    if lod > 0:
        return
    free = _free(cell)
    worn = unary_union([LineString(p).buffer(PATH_W / 2, cap_style=2, join_style=1)
                        for p in TRAILS]).intersection(free)
    if not worn.is_empty and worn.area > 1.0:
        m.drape("soil", worn, dz=PATH_DZ, step=STEP)


def place(cell):
    for x, y, fx, fy in BENCHES:
        yield "furniture/bench", x, y, ground(x, y), math.degrees(math.atan2(fy - y, fx - x)), 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y), 0.0, 1.0
    for x, y, rot in PICNIC:
        yield "furniture/picnic_table", x, y, ground(x, y), rot, 1.0