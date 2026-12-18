"""c53_-8 - the slope below the expo service road: a row of old warehouse sheds, a
park of spruces and maples between the car park and the sheds, one gate. The park has
no paths of its own; people cut across it from the car park to the gate and to the
sheds. Here: worn gravel desire lines, benches under the biggest trees, bins by the
gate. Nothing in lanes, nothing in buildings.
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c53_-8"
GATE = (8831.1, -3049.8)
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


def _inbuilding(x, y):
    p = shapely.Point(x, y)
    return any(b.poly().contains(p) for b in D.buildings if b["cell"] == CELL)


def _free(x, y, gap=.5):
    return not R.in_lane(x, y, gap) and not _inbuilding(x, y)


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    # worn desire lines: car park -> gate -> the park under the trees -> shed row
    lines = [
        [(8858.0, -3098.0), (8848.0, -3076.0), (8838.0, -3060.0), GATE],
        [GATE, (8836.0, -3062.0), (8846.0, -3074.0), (8862.0, -3088.0), (8880.0, -3098.0)],
        [(8880.0, -3098.0), (8905.0, -3110.0), (8930.0, -3122.0), (8952.0, -3130.0)],
    ]
    for pts in lines:
        m.drape("gravel", shapely.LineString(pts).buffer(.75, cap_style=1), .03, 2.0)
    # pads under the benches
    for x, y, rot in _spots(cell, sf, rng(cell, "c53_8")):
        m.box("concrete", (x, y, float(ground(x, y)) + .03), (2.0, .8, .06), rot)


def _spots(cell, sf, r):
    """Benches under the trees of the park, near the gate and the desire lines."""
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    out, taken = [], []
    for seed in (GATE, (8862.0, -3088.0), (8846.0, -3074.0), (8905.0, -3110.0)):
        for p in sorted(trees, key=lambda q: (q["x"] - seed[0]) ** 2 + (q["y"] - seed[1]) ** 2)[:10]:
            x, y = p["x"], p["y"]
            if _surf(sf, x, y) not in ("grass", "wood", "yard", "bare") or not _free(x, y):
                continue
            d = math.dist((x, y), seed) or 1.0
            if d > 30:
                continue
            bx, by = x + (seed[0] - x) / d * 2.4, y + (seed[1] - y) / d * 2.4
            if not _free(bx, by) or any(math.dist((bx, by), q) < 6.0 for q in taken):
                continue
            taken.append((bx, by))
            out.append((bx, by, math.degrees(math.atan2(seed[1] - by, seed[0] - bx)) + r.uniform(-10, 10)))
            break
        if len(out) >= 4:
            break
    return out


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "c53_8p")
    for x, y, rot in _spots(cell, sf, r):
        yield "furniture/bench", x, y, _z(x, y, sf), rot, 1.0
    for x, y in ((8833.5, -3052.0), (8859.0, -3096.0)):
        if _free(x, y, .4):
            yield "furniture/bin_steel", x, y, _z(x, y, sf), r.uniform(0, 360), 1.0
