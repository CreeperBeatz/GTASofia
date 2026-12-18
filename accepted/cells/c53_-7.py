"""c53_-7 - the Druzhba II metro mouth in the park and the corner shop block.
The generic modules leave the park empty: no bench, no bin, no worn shortcut.
Here: a few benches and bins where people actually stand (under the trees by the
entrance path), a worn gravel desire line from the entrance to the shop block,
and pads under the benches. Nothing in lanes, nothing in buildings.
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c53_-7"
ENT = (8853.42, -2991.44)          # metro entrance "ж.к. Дружба II"
SHOP = (8880.0, -2947.5)           # the shop block's south-west corner
SURF_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
           "path_unpaved": .02, "parking": .0, "grass": .06, "wood": .06,
           "yard": .06, "bare": .06}


def _surf(sf, x, y):
    p = shapely.Point(x, y)
    for k in ("pavement", "path_paved", "parking", "grass", "wood", "yard", "bare"):
        g = sf.get(k)
        if g is not None and g.contains(p):
            return k
    return "grass"


def _z(x, y, sf):
    return float(ground(x, y)) + SURF_DZ.get(_surf(sf, x, y), .06)


def _face(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))


def _trees(cell):
    return [p for p in D.points.get("tree", []) if p["cell"] == cell]


def _free(x, y, gap=.5):
    return not R.in_lane(x, y, gap)


def build(cell, m, lod):
    sf = surfaces(cell)
    if lod > 0:
        return
    r = rng(cell, "c53_7")
    # worn desire line: metro mouth -> shop block (people cut the corner of the park)
    line = shapely.LineString([ENT, (8862.0, -2985.0), (8871.0, -2966.0), SHOP]).buffer(.7, cap_style=1)
    m.drape("gravel", line, .03, 2.0)
    # short spur from the entrance apron to the bike rack / road side
    line = shapely.LineString([(8853.4, -2991.4), (8858.0, -2990.0), (8861.4, -2992.8)]).buffer(.6, cap_style=1)
    m.drape("gravel", line, .03, 2.0)
    # concrete pads under the benches placed in place()
    for x, y, rot in _BENCH_SPOTS(cell, sf, r):
        m.box("concrete", (x, y, float(ground(x, y)) + .03), (2.0, .8, .06), rot)


def _BENCH_SPOTS(cell, sf, r):
    """(x, y, rot) benches: by the trees nearest the entrance and the shop block."""
    out = []
    taken = []
    for seed in (ENT, (8870.0, -2960.0), SHOP, (8861.4, -2992.8)):
        cand = sorted(_trees(cell), key=lambda p: (p["x"] - seed[0]) ** 2 + (p["y"] - seed[1]) ** 2)
        for p in cand[:8]:
            x, y = p["x"], p["y"]
            if not _free(x, y):
                continue
            if _surf(sf, x, y) not in ("grass", "wood", "yard"):
                continue
            d = math.dist((x, y), seed) or 1.0
            bx, by = x + (seed[0] - x) / d * 2.2, y + (seed[1] - y) / d * 2.2
            if not _free(bx, by) or any(math.dist((bx, by), q) < 5.0 for q in taken):
                continue
            taken.append((bx, by))
            out.append((bx, by, _face(bx, by, seed[0], seed[1]) + r.uniform(-8, 8)))
            break
        if len(out) >= 4:
            break
    return out


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "c53_7p")
    for x, y, rot in _BENCH_SPOTS(cell, sf, r):
        yield "furniture/bench", x, y, _z(x, y, sf), rot, 1.0
    # bins: one by the entrance apron, one by the bike rack
    for x, y in ((8856.5, -2989.5), (8860.2, -2991.0)):
        if _free(x, y, .4):
            yield "furniture/bin_steel", x, y, _z(x, y, sf), r.uniform(0, 360), 1.0
