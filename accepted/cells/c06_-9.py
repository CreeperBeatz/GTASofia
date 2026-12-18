"""c06_-9 - Prof. Iliya Yosifov street: the new villas, the row of 20A-20G town houses,
the garages and the one five-storey brick block at the wood edge.
Adds: worn paths from the gates to the kerb, the residents' footpath from the end of the
mapped pavement east to the brick block, a couple of benches on the forest walk and two
waste containers by the block. Heights from ground(); nothing in the traffic lanes."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DZ_PATH = .10
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02}
UT = {"garage", "garages", "carport", "shed", "warehouse", "industrial", "hangar", "roof",
      "guardhouse", "construction", "greenhouse", "static_caravan", "toilets", "parking",
      "abandoned", "annexe"}          # the map's kind for outbuildings (ks/classify.py UT)


def _lane(margin):
    return R._lane_area(margin)


def _blocks(cell):
    bx = cell_box(cell).buffer(30)
    ps = [b.poly() for b in D.buildings if b.poly().intersects(bx)]
    return shapely.union_all(ps) if ps else shapely.Polygon()


def _near_roads(cell):
    bx = cell_box(cell).buffer(40)
    return [R.line(r) for r in R.drivable() if R.line(r).intersects(bx)]


def _lane_target(pt, roads):
    """Nearest point on the closest street centre line."""
    P = Point(*pt)
    best = None
    for line in roads:
        q = shapely.line_interpolate_point(line, shapely.line_locate_point(line, P))
        d = P.distance(q)
        if best is None or d < best[0]:
            best = (d, q)
    return best[1]


def _worn(m, line, wid, mat, dz, blocks, lane, box, step):
    g = line.buffer(wid / 2, cap_style=2, join_style=1).difference(lane).difference(blocks).intersection(box)
    if g.is_empty or getattr(g, "area", 0) < .4:
        return
    m.drape(mat, g, dz, step, None)


def _street_edge(b):
    es = [e for e in (b.get("edges") or []) if e["party"] < .5 and e.get("road")]
    return min(es, key=lambda e: e.get("road_dist", 99)) if es else None


def _door_path(m, b, lane, blocks, roads, box, r, step):
    ed = _street_edge(b)
    if not ed:
        return
    ring = b.ring
    i = ed["i"]
    p = np.array(ring[i], float)
    q = np.array(ring[(i + 1) % len(ring)], float)
    d = q - p
    L = float(np.hypot(*d))
    if L < 2.0:
        return
    n = np.array([d[1], -d[0]]) / L
    door = (p + q) / 2 + n * .5
    if lane.contains(Point(*door)):
        return
    near = _lane_target((door[0], door[1]), roads)
    dd = math.dist(door, (near.x, near.y))
    if dd < 1.5 or dd > 45:
        return
    mid = ((door[0] + near.x) / 2, (door[1] + near.y) / 2)
    side = np.array([-(near.y - door[1]), near.x - door[0]])
    side = side / (np.hypot(*side) or 1)
    mid = (mid[0] + side[0] * r.uniform(-1.6, 1.6), mid[1] + side[1] * r.uniform(-1.6, 1.6))
    _worn(m, LineString([tuple(door), mid, (near.x, near.y)]), r.uniform(1.0, 1.4),
          "soil" if r.random() < .7 else "gravel", DZ_PATH, blocks, lane, box, step)


def build(cell, m, lod):
    r = rng(cell, "details")
    lane = _lane(0.0)
    blocks = _blocks(cell)
    roads = _near_roads(cell)
    box = cell_box(cell).buffer(1.99)
    step = 2.0 if lod == 0 else 4.0
    for b in D.in_cell("buildings", cell):
        if b["kind"] in UT:
            continue
        _door_path(m, b, lane, blocks, roads, box, r, step)
    # the footpath the residents wear from the end of the mapped pavement to the brick block
    _worn(m, LineString([(-519, -3271), (-505, -3268), (-488, -3266), (-472, -3264), (-459, -3263)]),
          1.7, "soil", DZ_PATH, blocks, lane, box, step)


def _site_z(x, y, sf):
    pt = Point(x, y)
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return None
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return float(ground(x, y)) + _DZ.get(k, 0.0)
    return float(ground(x, y))


def place(cell):
    sf = surfaces(cell)
    lane = _lane(.25)
    for n, x, y, rot in (("furniture/bench", -561, -3254, -112),
                         ("furniture/bench", -584, -3245, -112),
                         ("furniture/container_green", -452, -3260, 30),
                         ("furniture/container", -454.5, -3258.8, 30)):
        if lane.contains(Point(x, y)):
            continue
        z = _site_z(x, y, sf)
        if z is None:
            continue
        yield n, x, y, z, rot, 1.0