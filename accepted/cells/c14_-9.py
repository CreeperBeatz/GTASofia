"""c14_-9: the brick block at Околовръстен 77 standing in a wooded cutting.

The service road runs past its south-east face (the "Диском" shop edge). What is here
but unmodelled: a worn door-to-road desire line, a spur from the road end into the
wood, a bench and two bins by the door. Nothing in a lane, nothing inside the block.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from ks import D, ground, rng, surfaces

BLOCK = "w1233291823"


def _sf(cell):
    return surfaces(cell)


def _desire(m, sf, p0, ang, stop_at_road=True, w=1.4):
    """a worn dirt ribbon walking from p0 in direction ang, stopping at built / paved surfaces"""
    x, y = p0
    a = math.radians(ang)
    r = rng("desire9", "paths")
    pts = [(x, y)]
    for k in range(60):
        x += 1.2 * math.cos(a)
        y += 1.2 * math.sin(a)
        a += math.radians(r.uniform(-10, 10))
        if any(sf.get(kk) is not None and sf[kk].covers(Point(x, y)) for kk in ("building", "carriageway", "pavement", "water")):
            pts.append((x, y))
            break
        pts.append((x, y))
    if len(pts) > 2:
        m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + 0.10, color="#a89877")


def build(cell, m, lod):
    if lod > 1:
        return
    sf = _sf(cell)
    b = D.by_id[BLOCK]
    R = b.ring
    # the door side: edge 2 (the "Диском" edge), facing the service road to the north-east
    p, q = R[2], R[3]
    L = math.dist(p, q)
    u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (u[1], -u[0])
    if n[0] < 0:
        n = (-n[0], -n[1])
    door = (p[0] + u[0] * 16.5, p[1] + u[1] * 16.5)
    ang = math.degrees(math.atan2(n[1], n[0]))

    # ---- worn line from the door out to the service road
    _desire(m, sf, (door[0] + n[0] * 0.6, door[1] + n[1] * 0.6), ang, w=1.5)
    # ---- and a spur from the road's north end into the wood
    if lod > 0:
        _desire(m, sf, (1038.5, -3377.5), 80.0, w=1.1)


def place(cell):
    sf = _sf(cell)
    b = D.by_id[BLOCK]
    R = b.ring
    p, q = R[2], R[3]
    L = math.dist(p, q)
    u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (u[1], -u[0])
    if n[0] < 0:
        n = (-n[0], -n[1])
    door = (p[0] + u[0] * 16.5, p[1] + u[1] * 16.5)
    bx, by = door[0] + n[0] * 2.6, door[1] + n[1] * 2.6
    ok = not any(sf.get(k) is not None and sf[k].covers(Point(bx, by)) for k in ("carriageway", "building", "water"))
    if ok:
        yield "furniture/bench_iron", bx, by, float(ground(bx, by)) + 0.06, math.degrees(math.atan2(n[1], n[0])) + 90, 1.0
    for (x, y) in ((door[0] + n[0] * 1.6 - u[0] * 1.8, door[1] + n[1] * 1.6 - u[1] * 1.8),
                   (door[0] + n[0] * 1.6 + u[0] * 2.6, door[1] + n[1] * 1.6 + u[1] * 2.6)):
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + 0.06, 0, 1.0