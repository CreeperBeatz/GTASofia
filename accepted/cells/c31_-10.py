"""c31_-10: the east end of Studentski grad - the wooded slope of the complex park in
the south, yard courts and the small modern blocks round Prof. Atanas Tinterev in the
north. A worn track through the wood joining the old path at its east corner, a worn
line through the courts, benches at the track bends and bins at the court entrances."""
import math
import shapely
from shapely.geometry import LineString, box
from shapely.ops import unary_union
from ks import D, ground, surfaces

PATH_W = 1.7          # worn track width, m
PATH_DZ = 0.08        # lies on top of the grass/wood drape (dz 0.06)
STEP = 2.0

# the wood track starts where the mapped unpaved path ends and runs to the north-east
# corner of the wood; the court line crosses the green court between the blocks
TRAILS = [
    [(4503, -3557), (4535, -3540), (4565, -3522)],
    [(4415, -3462), (4440, -3460), (4465, -3461), (4490, -3455), (4502, -3448),
     (4505, -3470), (4503, -3492)],
]
BENCHES = [
    (4447, -3456, 4445, -3460),
    (4494, -3462, 4504, -3468),
    (4531, -3545, 4536, -3541),
    (4556, -3531, 4554, -3529),
]
BINS = [(4462, -3457), (4507, -3561), (4510, -3444)]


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