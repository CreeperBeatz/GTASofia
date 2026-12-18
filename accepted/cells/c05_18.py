"""c05_18: the school with its Billa, bl. 235 with five stairwells along Voyzoresenie,
the 18-storey tower bl. 9 and the police post. Worn paths from the crossings to the
school gate and along the slab entrances, benches and bins where people queue,
bike racks at the school, containers at the tower and bl. 235 ends."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ----------------------------------------------------------------
PATH_W = 1.9
PATH_DZ = 0.085
TINTS = ("#c9c5bb", "#bfbab0", "#d2cec4")

_s = {}
def _site(cell):
    if cell not in _s:
        sf = surfaces(cell)
        bx = D.cells[cell]["bounds"]
        inner = sbox(bx[0] + 1.5, bx[1] + 1.5, bx[2] - 1.5, bx[3] - 1.5)
        keep = shapely.union_all([g for k in ("yard", "grass", "bare", "path_unpaved")
                                  if (g := sf.get(k)) is not None])
        lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - 0.1, cap_style=2)
                                  for r in R.drivable() if not r.get("tunnel") and not r.get("bridge")])
        _s[cell] = (inner, keep.difference(lane.buffer(0.5)))
    return _s[cell]

def _parts(g):
    if g.is_empty: return []
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > 3.0]

def paths(m, cell, segs, w=PATH_W, mat="gravel", dz=PATH_DZ):
    inner, keep = _site(cell)
    for a, b in segs:
        g = LineString([a, b]).buffer(w / 2, cap_style=2, join_style=2)
        for q in _parts(g.intersection(inner).intersection(keep)):
            r = rng(a[0], a[1], q.area, "path")
            m.drape(mat, q, dz, 4, r.choice(TINTS))

def z_at(x, y):
    sf = surfaces("c05_18")
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        g = sf.get(k)
        if g is not None and g.covers(Point(x, y)): return float(ground(x, y)) + 0.13
    return float(ground(x, y)) + 0.06

def build(cell, m, lod):
    if lod != 0: return
    paths(m, cell, [
        # along the five stairwells of bl. 235 to the zebra
        ((-762, 2090), (-740, 2092)), ((-740, 2092), (-715, 2093)),
        ((-715, 2093), (-690, 2094)), ((-690, 2094), (-680, 2097)),
        # from the zebra up to the school gate, west of the car park
        ((-676, 2110), (-672, 2115)), ((-672, 2115), (-668, 2130)),
        ((-668, 2130), (-660, 2150)), ((-660, 2150), (-653, 2161)),
        # the bus stop joins that path
        ((-651, 2106), (-655, 2118)), ((-655, 2118), (-665, 2126)),
        # along the school frontage
        ((-660, 2158), (-640, 2156)), ((-640, 2156), (-620, 2158)),
        # tower bl. 9 into the yard between tower and bl. 18
        ((-762, 2180), (-748, 2176)), ((-748, 2176), (-733, 2176)),
        # shop front by the little retail pavilion
        ((-630, 2052), (-640, 2054)), ((-640, 2054), (-646, 2056)),
    ], w=2.0)

def place(cell):
    def ok(x, y):
        return not R.in_lane(x, y, 0.2)
    # benches: zebra, bl.235 stairwells, school yard, tower yard
    for n, x, y, rot, s in (("furniture/bench_iron", -672.5, 2103, 265, 1.0), ("furniture/bench", -700, 2091, 265, 1.0),
                            ("furniture/bench_iron", -655.5, 2144, 180, 1.0), ("furniture/bench", -644, 2144, 180, 0.95),
                            ("furniture/bench_iron", -757, 2188, 285, 1.0), ("furniture/bench", -754, 2186, 270, 0.95)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, s
    # bike racks at the school gate and by bl.235
    for n, x, y, rot in (("furniture/bike_rack", -649, 2144.5, 175), ("furniture/bike_rack", -650.4, 2145.6, 175),
                         ("furniture/bike_rack", -720, 2091.5, 265)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, 1.0
    # litter bins where people wait
    for n, x, y, rot in (("furniture/bin_steel", -683, 2095.5, 265), ("furniture/bin_steel", -652.5, 2144.5, 185),
                         ("furniture/bin_steel", -637, 2048.5, 350), ("furniture/bin_stone", -761, 2181, 270)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, 1.0
    # waste containers at the ends of the blocks
    for n, x, y, rot in (("furniture/container", -757, 2190, 8), ("furniture/container_green", -688, 2093.5, 4),
                         ("furniture/container", -728.5, 2222, 90)):
        if ok(x, y): yield n, x, y, z_at(x, y), rot, 1.0