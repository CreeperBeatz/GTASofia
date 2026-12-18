"""c30_-10: the west side of Studentski grad - 1970s-80s blocks round Prof. Atanas
Ishirkov, the park of the student complex in the north-east, yard courts and a court
corridor with garages between the blocks in the west. Worn dirt paths where people
cut across the park, the courts and the corridor, paved
slabs at the entrances, benches and steel bins under the trees. Nothing else: the
blocks and the streets carry this cell."""
import math
import shapely
from shapely.geometry import LineString, box
from shapely.ops import unary_union
from ks import D, ground, surfaces

PATH_W = 1.7          # worn path width, m
PATH_DZ = 0.08        # a worn path lies on top of the grass drape (grass dz 0.06)
SLAB_DZ = 0.10        # paved court slab, a step above the yard (yard dz 0.06)
STEP = 2.0

# worn shortcuts: three into the park (west gate, east gate, one down to the court
# pavement), two through the courts between the blocks south of Ishirkov
TRAILS = [
    [(4265, -3410), (4269, -3428), (4267, -3445)],          # west park gate -> worn loop
    [(4342, -3410), (4344, -3428), (4344, -3444)],          # east park gate -> worn loop
    [(4300, -3444), (4306, -3460), (4310, -3475)],          # park middle -> court pavement
    [(4288, -3500), (4305, -3505), (4322, -3510)],          # west court between the blocks
    [(4332, -3520), (4345, -3530), (4355, -3540)],          # east court, toward the trees
]
SLABS = [(4310, -3478, 6, 4), (4252, -3512, 6, 4), (4340, -3524, 6, 4)]
# benches stand beside a path, their front (+x) turned to the point given
BENCHES = [
    (4261.5, -3420, 4268, -3426),
    (4347.5, -3424, 4344, -3428),
    (4305.5, -3452, 4302, -3452),
    (4300, -3497, 4300, -3503),
    (4256, -3516, 4252, -3512),
    (4344, -3520, 4340, -3524),
]
BINS = [(4263, -3414), (4346, -3414), (4345, -3468)]


def _free(cell):
    """Cell ground a path or slab may cover: not building, road, pavement, parking,
    water or an already mapped path - the new worn trails only add to what is there."""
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
    for cx, cy, w, h in SLABS:
        g = box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2).intersection(free)
        if not g.is_empty and g.area > 4.0:
            m.drape("paving_slab", g, dz=SLAB_DZ, step=1.0)


def place(cell):
    for x, y, fx, fy in BENCHES:
        yield "furniture/bench", x, y, ground(x, y), math.degrees(math.atan2(fy - y, fx - x)), 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y), 0.0, 1.0