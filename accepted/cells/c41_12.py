"""c41_12 hand-made details: worn desire lines from the parking lots across the grass to the
grandstand entrance, benches and bins on the entrance path, and a bike rack. The stadium bowl
itself belongs to the public archetype; these are the human traces around it."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads

# ---- the worn paths: parking -> grass -> grandstand door (edge 1 at 53 m: (6497.8, 900.3))
DESIRES = [((6470, 857), (6477, 867), (6483, 877), (6489, 888), (6494, 896), (6497, 900.5)),
           ((6478, 850), (6481, 862), (6482, 872)),
           ((6461, 880), (6471, 884), (6480, 889), (6487, 893))]


def _ok(sf, x, y, allow=("yard", "grass", "pavement", "path_paved", "parking")):
    if roads.in_lane(x, y, .3): return False
    for k in allow:
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return True
    return False


def _on_pave(sf, x, y):
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return True
    return False


def build(cell, m, lod):
    if lod: return                                    # lod 1 and 2: nothing extra
    r = rng(cell, "cells")
    for pts, wdt in zip(DESIRES, (1.4, 1.2, 1.0)):
        line = LineString([(x + r.uniform(-.6, .6), y + r.uniform(-.6, .6)) for x, y in pts])
        m.drape("gravel", line.buffer(wdt / 2, cap_style=1, join_style=1), dz=.08, step=3.0,
                color="#a89e8b")


def place(cell):
    """Benches and bins on the entrance path, a bike rack, and a little clutter by the sheds."""
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    r = rng(cell, "places")
    # the two benches look out over the parking, backs to the grandstand wall
    for bx, by, rot in ((6493.0, 898.5, 195.0), (6494.0, 902.0, 170.0)):
        if not _ok(sf, bx, by): continue
        z = ground(bx, by) + (.13 if _on_pave(sf, bx, by) else 0)
        yield "furniture/bench_iron", bx, by, z, rot + r.uniform(-5, 5), 1.0
        qx, qy = bx - 1.3, by + .8
        if _ok(sf, qx, qy):
            yield "furniture/bin_steel", qx, qy, ground(qx, qy) + (.13 if _on_pave(sf, qx, qy) else 0), r.uniform(0, 360), 1.0
    x, y = 6491.0, 904.5
    if _ok(sf, x, y):
        yield "furniture/bike_rack", x, y, ground(x, y) + (.13 if _on_pave(sf, x, y) else 0), 90.0, 1.0
    # a container and some bags that did not fit, by the two sheds north of the bowl
    for x, y in ((6494.0, 981.0), (6490.5, 983.0)):
        if not _ok(sf, x, y, ("yard", "parking")): continue
        yield "furniture/container", x, y, ground(x, y), 20.0 + r.uniform(-6, 6), 1.0
        for _ in range(2):
            tx, ty = x + r.uniform(-2, 2), y - r.uniform(1, 2.5)
            if _ok(sf, tx, ty, ("yard", "parking")):
                yield "furniture/trashbag", tx, ty, ground(tx, ty), r.uniform(0, 360), r.uniform(.8, 1.1)