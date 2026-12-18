"""c41_11 hand-made details: the dormitory's garden strip south of the wings gets worn dirt paths
between the trees, and the Алпин Спорт shopfront (edge 2 of w154269613) gets planters and a bike
rack. Benches and a bin go under the garden trees. Muted, faded colours."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads

WOOD = "#7d654a"
SOIL = "#4c4034"
DRY = "#77804e"

# ---- the worn paths through the dormitory garden (all on grass, south of the south wing)
GARDEN_PATHS = [((6511, 727.5), (6520, 725.5), (6528, 724.5), (6538, 726.5), (6548, 726.0)),
                ((6533, 727.0), (6533.6, 730.5), (6534.5, 732.5))]
# ---- the shopfront of w154269613 (edge 2: (6482, 778) -> (6470, 781), outward = north, all yard)
SA = (6482.0, 778.0)
_sd = (-12.0, 3.0)
_sl = math.hypot(*_sd)
SD = (_sd[0] / _sl, _sd[1] / _sl)
SN = (SD[1], -SD[0])


def _P(u, t):
    return (SA[0] + SD[0] * u + SN[0] * t, SA[1] + SD[1] * u + SN[1] * t)


def _ok(sf, x, y, allow=("yard", "grass", "pavement", "path_paved")):
    if roads.in_lane(x, y, .3): return False
    for k in allow:
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return True
    return False


def build(cell, m, lod):
    if lod: return                                    # lod 1 and 2: nothing extra
    r = rng(cell, "cells")
    sf = {k: g.intersection(cell_box(cell)) for k, g in surfaces(cell).items() if g is not None}

    # ---- worn dirt paths, 3 cm above the grass, following the terrain
    for pts, wdt in zip(GARDEN_PATHS, (1.5, 1.1)):
        m.drape("soil", LineString(pts).buffer(wdt / 2, cap_style=1), dz=.09, step=3.0)

    # ---- planters beside the shop door, with dried-out shrubs
    ang = math.degrees(math.atan2(SD[1], SD[0]))
    for u in (3.5, 9.5):
        x, y = _P(u, 1.1); z = ground(x, y)
        m.box("wood", (x, y, z + .26), (1.3, .42, .46), rot=ang, color=WOOD)
        m.box("soil", (x, y, z + .47), (1.18, .3, .06), rot=ang, color=SOIL)
        for _ in range(3):
            tx = x + SD[0] * r.uniform(-.4, .4) + SN[0] * r.uniform(-.05, .05)
            ty = y + SD[1] * r.uniform(-.4, .4) + SN[1] * r.uniform(-.05, .05)
            m.box("grass", (tx, ty, z + .6), (r.uniform(.24, .38), r.uniform(.24, .38), r.uniform(.2, .32)),
                  rot=r.uniform(0, 90), color=DRY)


def place(cell):
    """Benches and a bin under the four garden trees; a bike rack by the shop."""
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    r = rng(cell, "places")
    for x, y in ((6533.0, 727.8), (6525.0, 724.0), (6545.0, 723.5), (6517.4, 732.5)):
        bx, by = x + r.uniform(-1.5, 1.5), y - r.uniform(2.0, 3.2)     # a couple of metres south of the trunk
        if not _ok(sf, bx, by): continue
        rot = math.degrees(math.atan2(y - by, x - bx)) + r.uniform(-8, 8)  # face the tree
        yield "furniture/" + r.choice(("bench", "bench_iron")), bx, by, ground(bx, by), rot, .95 + .12 * r.random()
    bx, by = 6533.0, 725.6
    if _ok(sf, bx, by):
        yield "furniture/bin_steel", bx, by, ground(bx, by), r.uniform(0, 360), 1.0
    x, y = _P(6.5, 1.8)
    if _ok(sf, x, y):
        yield "furniture/bike_rack", x, y, ground(x, y), math.degrees(math.atan2(SD[1], SD[0])) + 90, 1.0