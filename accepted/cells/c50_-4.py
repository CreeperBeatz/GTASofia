"""c50_-4 (Druzhba Northwest 2): the bend of Константин Костенечки between the
office/school block to the north and the last old village houses on the south
slope, with the wood to the south-east. Desire lines connect the house lane,
the school door, the parking and the wood; nothing grand. Standalone."""

import math

import shapely
from shapely.geometry import box
from ks import D, ground, rng
from ks import roads as RO

# ---- sizes (metres)
PATH_W = 1.2            # narrower here: this is a village lane, not a campus
PATH_DZ = 0.08          # over grass/yard (0.06), under pavement (0.13)
PAD_DZ = 0.05


def _paths(m):
    z = lambda xs, ys: ground(xs, ys) + PATH_DZ
    p = lambda pts, w=PATH_W, mat="soil": m.ribbon(mat, pts, w, z)
    # the house lane between the old houses on the south slope
    p([(8208, -2232), (8218, -2240), (8228, -2244), (8238, -2242), (8246, -2236), (8252, -2226), (8258, -2214)], 1.4)
    # Костенечки pavement up to the school door (w166110332)
    p([(8322, -2266), (8328, -2274), (8332, -2282)])
    # across to the parking and into the wood
    p([(8330, -2272), (8340, -2278), (8350, -2280), (8360, -2274), (8370, -2262), (8378, -2248)], mat="gravel")
    # down to the warehouse (w166110494) doors
    p([(8300, -2252), (8294, -2240), (8290, -2230)])
    # office w166110512 entrance from the road
    p([(8228, -2300), (8224, -2308)])
    # six-storey office (w166110458) from the Костенечки branch
    p([(8308, -2298), (8306, -2312), (8304, -2326), (8302, -2338)])


def _pads(m, lod):
    """Small gravel pads: parking entrance and the school door."""
    if lod:
        return
    for x, y, s in ((8340, -2278, 2.5), (8332, -2283, 2.0)):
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
        if b.cell in ("c50_-4", "c50_-5", "c51_-4", "c49_-4", "c50_-3", "c51_-3"):
            if b.poly().distance(shapely.Point(x, y)) < 0.8:
                return None
    return x, y


def place(cell):
    r = rng(cell, "furniture")
    z = lambda x, y: ground(x, y) + 0.06
    spots = [
        # benches: parking/wood rest, house lane, school door
        ("furniture/bench", 8352, -2272, 150),
        ("furniture/bench", 8232, -2242, 20),
        ("furniture/bench", 8328, -2276, 310),
        # bins: school, warehouse, houses, parking
        ("furniture/bin_steel", 8330, -2281, 0),
        ("furniture/bin_steel", 8296, -2244, 0),
        ("furniture/bin_steel", 8240, -2239, 0),
        ("furniture/bin_steel", 8345, -2280, 0),
        # bikes at the school and the six-storey office
        ("furniture/bike_rack", 8326, -2268, 0),
        ("furniture/bike_rack", 8328, -2265, 0),
        ("furniture/bike_rack", 8300, -2340, 0),
        # bollards: parking edge, house lane mouth
        ("furniture/bollard", 8337, -2302, 0),
        ("furniture/bollard", 8341, -2302, 0),
        ("furniture/bollard", 8345, -2303, 0),
        ("furniture/bollard", 8222, -2237, 0),
        ("furniture/bollard", 8226, -2240, 0),
        # hydrant by the warehouse
        ("furniture/hydrant", 8262, -2250, 0),
        # skip for the houses: one shared container at the lane end
        ("furniture/container_green", 8210, -2228, 30),
    ]
    for name, x, y, rot in spots:
        q = _free(x, y)
        if q is None:
            continue
        yield name, q[0], q[1], z(q[0], q[1]), rot + r.uniform(-8, 8), 1.0