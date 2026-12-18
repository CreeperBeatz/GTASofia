"""Cell c22_16: the old centre quarter (пл. Райко Даскалов, Витоша / Солунска / Ангел Кънчев).
Hand-made details here are only the small square: stone planting basins (the round one rings the
fountain by the Райко Даскалов memorial), two planters flanking the cocktail-bar pavilion,
a line of bollards closing the pedestrian part of the square against the road, and two
iron benches facing the memorial. Standalone file: no imports from other cells."""
import math
from ks import ground, rng

STONE = "#a89c86"          # dusty limestone kerbs, like the rest of the square's setts
COPING = "#b5a98f"         # slightly lighter top edge
SOIL_TINT = None           # soil material keeps its own colour

SQ_C = (2799.3, 1644.4)    # the fountain / "Похищението на Европа" point
PAV = (2773.0, 1638.0)     # cocktail-bar pavilion (Ангел Кънчев 9А)


def _circle(cx, cy, r, n=14):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _rect(cx, cy, w, d):
    return [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)]


def _basin(m, ring, z, h, t=.16, seg=None):
    """A stone planter: outer ring extruded to z+h with a t-wide wall, soil 0.12 below the rim."""
    cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
    inner = []
    for x, y in ring:
        dx, dy = x - cx, y - cy; L = math.hypot(dx, dy) or 1.0
        inner.append((x - dx / L * t, y - dy / L * t))
    m.prism("stone", ring, z, z + h - .05, holes=[inner], top=False)
    m.prism("stone", ring, z + h - .05, z + h, holes=[_shrunk(ring, cx, cy, t - .03)], color=COPING)
    m.polygon("soil", inner, z + h - .12)


def _shrunk(ring, cx, cy, t):
    out = []
    for x, y in ring:
        dx, dy = x - cx, y - cy; L = math.hypot(dx, dy) or 1.0
        out.append((x - dx / L * t, y - dy / L * t))
    return out


def build(cell, m, lod):
    if lod > 1: return
    r = rng("c22_16")
    # --- the round basin around the fountain in the square -------------------
    z = ground(*SQ_C) + .13
    _basin(m, _circle(*SQ_C, 2.1, 14 if lod == 0 else 8), z, .5)
    # --- rectangular basin on the north side of the square -------------------
    z = ground(2787.5, 1663.5) + .13
    _basin(m, _rect(2787.5, 1663.5, 3.0, 1.2), z, .45)
    # --- a planter east of the pavilion entrance ------------------------------
    z = ground(2779.6, 1635.6) + .13
    _basin(m, _rect(2779.6, 1635.6, 1.4, .7), z, .5)


def place(cell):
    """Extra furniture the mapped points do not cover: bollards, benches, shrubs in the basins."""
    z = lambda x, y: ground(x, y) + .13
    # bollard line closing the pedestrian part of the square against the road (road edge ~1626)
    for i in range(8):
        x = 2783.0 + i * 2.3
        yield "furniture/bollard", x, 1631.8, z(x, 1631.8), 90, 1.0
    # two iron benches facing the Райко Даскалов memorial (2798.0, 1628.5)
    yield "furniture/bench_iron", 2788.0, 1636.6, z(2788.0, 1636.6), 235, 1.0
    yield "furniture/bench_iron", 2793.2, 1636.0, z(2793.2, 1636.0), 265, 1.0
    # shrubs in the basins
    yield "trees/shrub", 2786.6, 1663.5, z(2786.6, 1663.5) + .3, 0, 1.0
    yield "trees/shrub_b", 2788.6, 1663.5, z(2788.6, 1663.5) + .3, 0, 1.0
    yield "trees/shrub", 2798.0, 1645.6, z(2798.0, 1645.6) + .3, 0, .8