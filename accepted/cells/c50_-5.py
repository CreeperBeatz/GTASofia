"""c50_-5 (Druzhba Northwest 2): office/tech-park block behind Магнаурска школа.
Worn desire lines over the grass and yard between the renovated factory slabs,
the garage row and the small warehouses; furniture at the main gate, the ATM,
the bicycle parking and the ГДБОП fence. Stands alone: helpers copied in."""

import math

import shapely
from shapely.geometry import box
from ks import D, ground, rng
from ks import roads as RO

# ---- sizes (metres)
PATH_W = 1.3            # worn desire line
PATH_DZ = 0.08          # above the grass/yard drape (0.06), below pavement (0.13)
PAD_DZ = 0.05
BOLLARD_STEP = 2.6


def _paths(m):
    """Worn dirt paths people actually walk here: gate to the slabs, bikes to the
    warehouses, the short cut to the ATM. All follow the terrain."""
    z = lambda xs, ys: ground(xs, ys) + PATH_DZ
    p = lambda pts, w=PATH_W, mat="soil": m.ribbon(mat, pts, w, z)
    # main gate (8296,-2526) into the courtyard between the office slabs
    p([(8296, -2526), (8305, -2518), (8318, -2510), (8332, -2502)])
    # gate south to the garage row
    p([(8294, -2530), (8286, -2542), (8276, -2552)])
    # bicycle parking -> ATM -> along the row of small warehouses
    p([(8262, -2487), (8250, -2472), (8238, -2456), (8234, -2451), (8240, -2438), (8252, -2424), (8264, -2414)])
    # from the Магнаурска школа pavement to the ГДБОП compound entrance
    p([(8348, -2484), (8360, -2472), (8372, -2462), (8384, -2456)], mat="gravel")
    # lift gate up to the Sirma (w389155250) entrance
    p([(8332, -2591), (8340, -2582), (8346, -2572)])
    # warehouses back up to the bicycle parking
    p([(8258, -2420), (8262, -2436), (8262, -2455), (8262, -2472), (8262, -2487)])


def _pads(m, lod):
    """Gravel pads at the gate and the two service entrances; only up close."""
    if lod:
        return
    for x, y, s in ((8296, -2526, 3.0), (8332, -2591, 2.5), (8262, -2487, 2.5)):
        g = box(x - s, y - s * 0.7, x + s, y + s * 0.7)
        m.drape("gravel", g, PAD_DZ, step=2.0)


def build(cell, m, lod):
    _paths(m)
    _pads(m, lod)


# ---------------------------------------------------------------- furniture
def _free(x, y):
    """A spot street furniture may stand on: out of the traffic lanes and
    outside every building near this cell."""
    if RO.in_lane(x, y, margin=-0.05):
        q = RO.push_out(x, y, gap=0.8)
        if q is None or RO.in_lane(q[0], q[1], margin=-0.05):
            return None
        x, y = q
    for b in D.buildings:
        if b.cell in ("c50_-5", "c51_-5", "c50_-4", "c49_-5", "c50_-6", "c51_-4"):
            if b.poly().distance(shapely.Point(x, y)) < 0.8:
                return None
    return x, y


def place(cell):
    r = rng(cell, "furniture")
    z = lambda x, y: ground(x, y) + 0.06
    spots = [
        # benches: by the gate facing the courtyard, by the bikes, by Sirma's door
        ("furniture/bench", 8300, -2514, 205),
        ("furniture/bench", 8266, -2482, 90),
        ("furniture/bench", 8343, -2577, 300),
        # bins
        ("furniture/bin_steel", 8299, -2522, 0),
        ("furniture/bin_steel", 8236, -2449, 0),
        ("furniture/bin_steel", 8280, -2548, 0),
        ("furniture/bin_steel", 8386, -2452, 0),
        # bike racks at the mapped bicycle_parking (8262,-2487)
        ("furniture/bike_rack", 8260, -2489, 0),
        ("furniture/bike_rack", 8262, -2486, 0),
        ("furniture/bike_rack", 8264, -2483, 0),
        # bollards closing the gate mouth, kept off the roadway
        ("furniture/bollard", 8293, -2521, 0),
        ("furniture/bollard", 8290, -2525, 0),
        ("furniture/bollard", 8287, -2529, 0),
        ("furniture/bollard", 8309, -2512, 0),
        ("furniture/bollard", 8313, -2509, 0),
        ("furniture/bollard", 8317, -2506, 0),
        # hydrants for the yard
        ("furniture/hydrant", 8350, -2470, 0),
        ("furniture/hydrant", 8240, -2540, 0),
        # a waste container by the warehouses (the repair shops' break area)
        ("furniture/container", 8255, -2443, 20),
    ]
    for name, x, y, rot in spots:
        q = _free(x, y)
        if q is None:
            continue
        yield name, q[0], q[1], z(q[0], q[1]), rot + r.uniform(-8, 8), 1.0