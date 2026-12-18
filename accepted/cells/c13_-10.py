"""c13_-10: the wooded hill above the Околовръстен frontage, one brick block and a bus stop.

The hill has worn paths but nothing else: this adds dirt desire lines from the brick
block's door down to the path junctions, a worn spur at the bus stop ("Ботаническа
градина", ref 2685, no shelter), benches at two path nodes and bins by the stop and
the junction. Nothing is placed in a traffic lane or inside a building.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

BLOCK = "w221305219"
STOP = (966.7, -3451.3)          # the bus_stop point: Ботаническа градина
PATH_NODES = ((883.7, -3532.8), (921.2, -3537.4), (993.0, -3496.4))


def _sf(cell):
    return surfaces(cell)


def _desire(m, sf, p0, p1, w=1.3, color="#a89877"):
    """a worn dirt ribbon walking from p0 toward p1, stopping at paved / built surfaces"""
    x, y = p0
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    r = rng("desire", "paths")
    pts = [(x, y)]
    for k in range(70):
        x += 1.2 * math.cos(a)
        y += 1.2 * math.sin(a)
        a += math.radians(r.uniform(-12, 12))
        if math.hypot(x - p1[0], y - p1[1]) < 2.5:
            pts.append((x, y))
            break
        if any(sf.get(kk) is not None and sf[kk].covers(Point(x, y)) for kk in ("building", "carriageway", "pavement", "water")):
            break
        pts.append((x, y))
    if len(pts) > 2:
        m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + 0.10, color=color)


def build(cell, m, lod):
    if lod > 1:
        return
    sf = _sf(cell)
    b = D.by_id[BLOCK]
    R = Polygon(b.ring)
    c = R.centroid

    # ---- desire lines from the block down to the path network on the hill
    _desire(m, sf, (c.x + 6, c.y - 4), (861.9, -3578.6), 1.4)
    _desire(m, sf, (c.x + 8, c.y + 2), (883.7, -3532.8), 1.2)

    # ---- worn spur from the bus stop into the trees beside the frontage
    if lod > 0:
        _desire(m, sf, (963.0, -3452.0), (952.5, -3461.0), 0.9)


def place(cell):
    sf = _sf(cell)
    # the stop itself: sign and a steel bin at the kerb side of the pavement
    x, y = STOP
    g = min((LineString(r["pts"]) for r in D.in_cell("roads", "c13_-10")
             if r["kind"] in ("unclassified", "service") and len(r["pts"]) > 1),
            key=lambda l: l.distance(Point(x, y)))
    q = nearest_points(Point(x, y), g)[1]
    rot = math.degrees(math.atan2(q.y - y, q.x - x))
    yield "furniture/bus_sign", x, y, float(ground(x, y)) + 0.13, rot, 1.0
    yield "furniture/bin_steel", x - 1.6, y - 0.9, float(ground(x, y)) + 0.13, 0, 1.0
    # benches at the path nodes on the hill, facing the slope
    for (x, y, rot) in ((883.7, -3534.5, 120.0), (921.2, -3539.0, 60.0), (993.0, -3498.0, 300.0)):
        ok = not any(sf.get(k) is not None and sf[k].covers(Point(x, y)) for k in ("carriageway", "building", "water", "pavement"))
        if ok:
            yield "furniture/bench_iron", x, y, float(ground(x, y)) + 0.06, rot, 1.0
    # a bin where the paths meet
    yield "furniture/bin_steel", 991.0, -3495.0, float(ground(991.0, -3495.0)) + 0.06, 0, 1.0