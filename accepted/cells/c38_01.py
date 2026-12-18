"""Cell c38_01: the National Investigation Service compound west of the school.
The compound is a worn yard: gravel footways between the gatehouse, the 8-storey
government block, the two-storey offices and the garage row; a few benches and
steel bins by the courthouse entrance; cars parked nose-in on the dirt in front of
the garages and along the north face of the big block; bollards at the gate.
Nothing invented: every path follows the desire lines between the real gates."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- sizes (m) ---------------------------------------------------------------
PATH_W = 1.3            # half width of a worn footway (2.6 m across)
PATH_DZ = 0.09          # worn gravel sits above every yard patch (max .06)
RAIL_DZ = 0.06          # bench / bin feet on the yard patches
PAVE_DZ = 0.13          # ... and on the paved paths
CAR_DZ = 0.06

# desire lines between the gates of the compound (x, y), counter-clockwise not needed
WAYS = [
    [(5875, -1390), (5875.5, -1376), (5880, -1362), (5890, -1356)],          # gate -> court
    [(5890, -1356), (5884, -1346), (5878, -1340)],                            # court -> garages
    [(5890, -1356), (5886, -1332), (5879, -1312), (5872, -1297)],             # court -> big block
    [(5848, -1226), (5868, -1229), (5886, -1232)],                            # school corner -> gate road
]
WEAR = ("#b4a893", "#aca08b", "#b8ac97", "#a89c88")


def build(cell, m, lod):
    if lod > 1:
        return
    step = 3.0 if lod == 0 else 6.0
    for w, col in zip(WAYS, WEAR):
        g = LineString(w).buffer(PATH_W, cap_style=2, join_style=2).intersection(cell_box(cell))
        if g.is_empty:
            continue
        m.drape("gravel", g, PATH_DZ, step, col)


# ---- things that stand ------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)
    box = cell_box(cell)

    def z(x, y):
        """feet on the surface they stand on"""
        p = Point(x, y)
        for k in ("pavement", "path_paved"):
            g = sf.get(k)
            if g is not None and shapely.covers(g, p):
                return float(ground(x, y)) + PAVE_DZ
        return float(ground(x, y)) + RAIL_DZ

    def safe(x, y):
        if RO.in_lane(x, y, .25):
            q = RO.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4:
                return None
            return q
        return (x, y)

    out = []
    # benches: one by the gate footway, one at the school corner, one by the big block
    for x, y, rot in ((5877, -1366, 0), (5852, -1227, 20), (5870, -1228, 180)):
        q = safe(x, y)
        if q:
            out.append(("furniture/bench", q[0], q[1], z(*q), rot, 1.0))
    # steel bins by the gate, the school corner and the garage row
    for x, y in ((5874, -1370), (5856, -1229), (5878, -1331.5)):
        q = safe(x, y)
        if q:
            out.append(("furniture/bin_steel", q[0], q[1], z(*q), rng(x, y, "bin").uniform(0, 360), 1.0))
    # bollards close the gate drive without a wall
    for x, y in ((5872.6, -1388.5), (5877.4, -1388.5)):
        out.append(("furniture/bollard", x, y, float(ground(x, y)) + RAIL_DZ, 0.0, 1.0))
    # cars nose-in on the dirt: three in front of the second garage row, one in the gap,
    # two along the north face of the 8-storey block
    cars = rng(cell, "cars")
    for x, y, rot in ((5881, -1330, 90), (5886, -1330.5, 90), (5891, -1331, 90),
                      (5873.5, -1346, 90), (5861, -1231, 0), (5867, -1231.5, 0)):
        q = safe(x, y)
        if q is None:
            continue
        n = cars.choices(["punto", "compact", "hatch", "logan", "saloon", "wagon", "tucson"],
                         [10, 10, 13, 7, 9, 9, 9])[0]
        out.append((f"vehicles/{n}", q[0], q[1], float(ground(*q)) + CAR_DZ, rot, 1.0))
    return out