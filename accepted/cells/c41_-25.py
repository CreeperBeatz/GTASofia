"""c41_-25: Sofia Park, middle. The 4-storey low-rise row along Рачо Петков Казанджията
to the north, villa plots to the south, three little playgrounds between the blocks.
Hand details: sand beds and equipment at the playgrounds, a bench by each."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, roads

PLAYS = ((6427.9, -6494.92),        # between the villa plots and the blocks
         (6478.0, -6586.29),        # the pair by the footway ...
         (6468.77, -6591.84))       # ... one playground, two mapped points


def _houses(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        p = shapely.Polygon(b["ring"])
        if not p.is_valid: p = p.buffer(0)
        out.append(p)
    return out


def _spot(cell, hs, x, y, gap=.35):
    if roads.in_lane(x, y, .25):
        q = roads.push_out(x, y, .55)
        if q is None or math.dist(q, (x, y)) > 4: return None
        x, y = q
    pt = Point(x, y)
    for h in hs:
        if h.buffer(gap).contains(pt): return None
    return x, y


def build(cell, m, lod):
    # sand beds: one at the south playground, one merged bed for the pair at the north
    step = 4.0 if lod == 0 else 8.0
    x, y = PLAYS[0]
    m.drape("sand", Point(x, y).buffer(6.5, 16), dz=.10, step=step)
    bed = Point(*PLAYS[1]).buffer(5.5, 16).union(Point(*PLAYS[2]).buffer(5.5, 16))
    m.drape("sand", bed.simplify(.5), dz=.10, step=step)
    return m


def place(cell):
    hs = _houses(cell)
    # the south playground gets the full set
    x, y = PLAYS[0]
    r = rng(x, y, "play41a")
    rot0 = r.uniform(0, 360)
    for nm, dx, dy in (("swing", -3.2, .5), ("slide", 2.6, 1.8),
                       ("climbing_frame", 2.2, -2.6), ("seesaw", -.5, 3.6)):
        q = _spot(cell, hs, x + dx, y + dy)
        if q is None: continue
        yield "furniture/" + nm, q[0], q[1], float(ground(*q)) + .06, rot0 + r.uniform(-25, 25), 1.0
    q = _spot(cell, hs, x + 7.0, y - 4.5, .6)
    if q: yield "furniture/bench_iron", q[0], q[1], float(ground(*q)) + .13, \
        math.degrees(math.atan2(y - q[1], x - q[0])), 1.0
    # the north pair: a small set at each point (kindergarten size) and a bench between
    (ax, ay), (bx, by) = PLAYS[1], PLAYS[2]
    r = rng(ax, ay, "play41b")
    for (cx, cy), items in (((ax, ay), (("swing", 0), ("slide", 1))),
                            ((bx, by), (("seesaw", 0), ("spring_rider", 1)))):
        rr = rng(cx, cy, "play41")
        base = rr.uniform(0, 360)
        for k, (nm, i) in enumerate(items):
            ang = math.radians(base + 180 * i)
            q = _spot(cell, hs, cx + 2.6 * math.cos(ang), cy + 2.6 * math.sin(ang))
            if q is None: continue
            yield "furniture/" + nm, q[0], q[1], float(ground(*q)) + .06, base + rr.uniform(-25, 25), .85
    mx, my = (ax + bx) / 2, (ay + by) / 2
    q = _spot(cell, hs, mx + 1.5, my - 4.0, .6)
    if q: yield "furniture/bench_iron", q[0], q[1], float(ground(*q)) + .13, \
        math.degrees(math.atan2(my - q[1], mx - q[0])), 1.0