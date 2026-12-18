"""c51_-5 (Druzhba Northwest 2): the courtyard block (r6577951), the big
warehouse, the office slab and the car-repair row along Проф. Константин Илиев.
Desire lines tie the parking, the courtyard, the warehouse doors and the wood
edge together; the old village house keeps its own little path. Standalone."""

import math

import shapely
from shapely.geometry import box
from ks import D, ground, rng
from ks import roads as RO

# ---- sizes (metres)
PATH_W = 1.3
PATH_DZ = 0.08          # over the grass/yard drape (0.06), under pavement (0.13)
PAD_DZ = 0.05


def _paths(m):
    z = lambda xs, ys: ground(xs, ys) + PATH_DZ
    p = lambda pts, w=PATH_W, mat="soil": m.ribbon(mat, pts, w, z)
    # service road down into the courtyard of r6577951 (its hole is at 8515,-2466)
    p([(8475, -2537), (8484, -2522), (8494, -2506), (8504, -2492), (8512, -2478), (8515, -2468)])
    # parking lot to the car-repair row (w166110080)
    p([(8480, -2468), (8472, -2452), (8466, -2436), (8464, -2420)])
    # warehouse doors along the north service road
    p([(8480, -2598), (8500, -2588), (8520, -2580), (8540, -2574)], mat="gravel")
    # the old house (m2841417411) to the road it always used
    p([(8412, -2583), (8420, -2578), (8428, -2574)])
    # worn trail along the wood edge south of the parking
    p([(8508, -2448), (8520, -2436), (8532, -2424), (8540, -2412)])
    # office slab (w167326372) entrance from the road
    p([(8470, -2556), (8468, -2548)])


def _pads(m, lod):
    """Gravel at the warehouse apron and the lift gates."""
    if lod:
        return
    for x, y, s in ((8510, -2584, 3.5), (8449, -2574, 2.2), (8465, -2401, 2.2)):
        m.drape("gravel", box(x - s, y - s * 0.7, x + s, y + s * 0.7), PAD_DZ, step=2.0)


def build(cell, m, lod):
    _paths(m)
    _pads(m, lod)


# ---------------------------------------------------------------- furniture
def _free(x, y):
    """Out of the traffic lanes and 0.8 m clear of every building polygon."""
    if RO.in_lane(x, y, margin=-0.05):
        q = RO.push_out(x, y, gap=0.8)
        if q is None or RO.in_lane(q[0], q[1], margin=-0.05):
            return None
        x, y = q
    for b in D.buildings:
        if b.cell in ("c51_-5", "c50_-5", "c50_-4", "c52_-5", "c51_-4", "c51_-6"):
            if b.poly().distance(shapely.Point(x, y)) < 0.8:
                return None
    return x, y


def place(cell):
    r = rng(cell, "furniture")
    z = lambda x, y: ground(x, y) + 0.06
    spots = [
        # benches: courtyard entrance, mid-path, wood edge
        ("furniture/bench", 8510, -2472, 160),
        ("furniture/bench", 8486, -2506, 200),
        ("furniture/bench", 8540, -2418, 120),
        # bins: warehouse, office, courtyard, repair row
        ("furniture/bin_steel", 8516, -2574, 0),
        ("furniture/bin_steel", 8470, -2558, 0),
        ("furniture/bin_steel", 8500, -2480, 0),
        ("furniture/bin_steel", 8468, -2418, 0),
        # bikes at the courtyard block and the office
        ("furniture/bike_rack", 8498, -2490, 0),
        ("furniture/bike_rack", 8500, -2487, 0),
        ("furniture/bike_rack", 8468, -2552, 0),
        # bollards along the parking edge facing the drive
        ("furniture/bollard", 8480, -2478, 0),
        ("furniture/bollard", 8484, -2479, 0),
        ("furniture/bollard", 8488, -2480, 0),
        ("furniture/bollard", 8520, -2452, 0),
        ("furniture/bollard", 8524, -2448, 0),
        # hydrant for the warehouse yard
        ("furniture/hydrant", 8492, -2568, 0),
        # container by the repair shops
        ("furniture/container", 8458, -2430, 15),
    ]
    for name, x, y, rot in spots:
        q = _free(x, y)
        if q is None:
            continue
        yield name, q[0], q[1], z(q[0], q[1]), rot + r.uniform(-8, 8), 1.0