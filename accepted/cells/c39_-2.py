"""Cell c39_-2: panel blocks, kindergarten, greenhouse — benches and bins on the
pavements and campus paths. Standalone: helpers copied, no cross-imports."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box, roads

# ---- small helpers (same in every cell file) -----------------------------------
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "yard": 0.0}
_OK = ("pavement", "path_paved", "cycleway", "path_unpaved", "grass",
       "wood", "playground", "pitch", "yard")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _stand(sf, x, y):
    c = _cls(sf, x, y)
    if c not in _OK or roads.in_lane(x, y, .3):
        return None
    return c


def build(cell, m, lod):
    pass  # buildings come from the archetypes; nothing hand-made here


# ---- props ----------------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)
    for x, y, rot, kind in (
            (6052.0, -1834.0, 0, "bench"),            # pavement along the south road
            (6066.0, -1832.0, 0, "bench_iron"),
            (6138.0, -1912.0, 180, "bench"),          # pavement by the east blocks
            (6014.0, -1822.0, 90, "bench"),           # outside the kindergarten yard
            (6105.0, -1867.0, 0, "bin_steel"),        # next to the recycling bells
            (6071.0, -1843.0, 0, "bin_steel"),        # next to the waste containers
            (6020.0, -1940.0, 0, "bin_steel")):       # west pavement
        c = _stand(sf, x, y)
        if not c:
            continue
        rb = rng(x, y, "a7seat")
        z = float(ground(x, y)) + _DZ.get(c, 0.0)
        yield "furniture/" + kind, x, y, z, rot + rb.uniform(-5, 5), 1.0