"""c58_-1: the Монетен двор yards. The map already has the service roads
(w703361945 along the hall front, w221314852 across the south yard), so this
cell only adds what people leave on the ground beside them: a worn gravel
pad in front of the restaurant where cars pull off the road, a dirt footpath
from the pad round to the yard gate, benches and bins there, and shrubs in
the dirt corners the map left empty."""
import math
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "industrial": 0.06, "bare": 0.06}

PAD = sbox(9922.5, -1783.9, 9930.0, -1781.2)   # gravel pull-off in front of the restaurant


def z_at(x, y, sf):
    if PAD.contains(Point(x, y)):
        return float(ground(x, y)) + 0.08
    for c, d in _DZ.items():
        g = sf.get(c)
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + d
    return float(ground(x, y)) + 0.06


def worn(m, pts, w, mat="soil", dz=0.085):
    """A dirt footpath people actually take: a soft-edged strip draped on the terrain."""
    line = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, line, dz, 3.0, color="#a89a86")


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- gravel pull-off pad beside the restaurant door ----
    m.drape("gravel", PAD, 0.08, 3.0, color="#b0a795")
    # ---- worn footpath from the pad round to the yard gate ----
    worn(m, [(9930.5, -1783.0), (9944.0, -1789.5), (9952.0, -1794.6)], 1.4)
    # ---- worn strip where the pad meets the road, so the gravel does not end raw ----
    worn(m, [(9923.0, -1784.2), (9928.0, -1786.0)], 1.2, mat="gravel", dz=0.075)


def place(cell):
    sf = surfaces(cell)

    def free(x, y):
        return R.push_out(x, y) or (x, y)
    # benches and a bin on the restaurant pad
    for nm, x, y, rot in (("bench_iron", 9923.5, -1782.4, 200), ("bench", 9926.5, -1782.3, 200),
                          ("bin_steel", 9928.5, -1783.2, 0)):
        x, y = free(x, y)
        yield "furniture/" + nm, x, y, z_at(x, y, sf), rot, 1.0
    # bench and bin by the yard gate at the end of the service road
    for nm, x, y, rot in (("bench_iron", 9954.5, -1795.2, 45), ("bin_steel", 9957.0, -1796.3, 0)):
        x, y = free(x, y)
        yield "furniture/" + nm, x, y, z_at(x, y, sf), rot, 1.0
    # shrubs in the dirt corners, away from the roads and the halls
    for nm, x, y, sc, rot in (("shrub", 9846.0, -1755.0, 0.9, 0), ("shrub_b", 9893.0, -1766.0, 0.8, 40),
                              ("shrub", 9940.0, -1788.0, 0.9, 0), ("shrub", 9945.0, -1706.0, 0.9, 90),
                              ("shrub_b", 9900.0, -1745.0, 0.8, 0)):
        x, y = free(x, y)
        yield "trees/" + nm, x, y, float(ground(x, y)) + 0.06, rot, sc