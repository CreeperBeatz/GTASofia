"""c40_-25: Sofia Park villa estate, west half. The old village core (lime-wash houses,
tile roofs) plus the first new blocks on Рачо Петков Казанджията at the north edge.
Hand details: the playground in the middle of the estate gets its equipment and a sand
bed; benches for the parents who watch the kids."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, roads

PLAY = (6360.8, -6511.85)          # amenity=playground point, middle of the new quarter


def _houses(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        p = shapely.Polygon(b["ring"])
        if not p.is_valid: p = p.buffer(0)
        out.append(p)
    return out


def _spot(cell, hs, x, y, gap=.35):
    """Push the point out of any traffic lane and away from buildings; None if impossible."""
    if roads.in_lane(x, y, .25):
        q = roads.push_out(x, y, .55)
        if q is None or math.dist(q, (x, y)) > 4: return None
        x, y = q
    pt = Point(x, y)
    for h in hs:
        if h.buffer(gap).contains(pt): return None
    return x, y


def build(cell, m, lod):
    # sand bed under the playground: above the grass drape (0.06) so it reads as a bed
    x, y = PLAY
    m.drape("sand", Point(x, y).buffer(6.5, 16), dz=.10, step=4.0 if lod == 0 else 8.0)
    return m


def place(cell):
    hs = _houses(cell)
    x, y = PLAY
    r = rng(x, y, "play40")
    rot0 = r.uniform(0, 360)
    for nm, dx, dy in (("swing", -3.2, .5), ("slide", 2.6, 1.8),
                       ("climbing_frame", 2.2, -2.6), ("seesaw", -.5, 3.6)):
        q = _spot(cell, hs, x + dx, y + dy)
        if q is None: continue
        yield "furniture/" + nm, q[0], q[1], float(ground(*q)) + .06, rot0 + r.uniform(-25, 25), 1.0
    # bench and bin at the edge of the sand, looking at the swings
    for nm, dx, dy in (("furniture/bench_iron", 7.0, -4.5), ("furniture/bin_steel", -6.0, -4.8)):
        q = _spot(cell, hs, x + dx, y + dy, .6)
        if q is None: continue
        rot = math.degrees(math.atan2(y - q[1], x - q[0]))
        yield nm, q[0], q[1], float(ground(*q)) + (.13 if nm.endswith("bench_iron") else .0), rot, 1.0