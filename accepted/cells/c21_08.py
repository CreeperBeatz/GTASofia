"""c21_08 - bul. Арсеналски: the old arsenal's working edge.

A busway cuts diagonally through; behind it a concrete service yard with the
long workshop hall, sheds and the guard house, and along the boulevard the
1929 villa, the 1956 co-op block, the 7-floor flats over shops and the car
works. The cell adds worn earth in the yard, paved shop aprons, a trodden
spur to the playground, and a few seats and bins along the boulevard.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

KEEP = ("grass", "wood", "yard", "bare", "industrial", "flowerbed")


def _allowed(cell):
    gs = [g for k, g in surfaces(cell).items() if k in KEEP and g is not None and not g.is_empty]
    return unary_union(gs) if gs else None


def _clip(cell, g):
    a = _allowed(cell)
    if a is None:
        return None
    g = g.intersection(a).intersection(cell_box(cell).buffer(1.0))
    return g if (not g.is_empty and g.area >= 2.0) else None


def _ring(bid, pad=0.0):
    return Polygon(D.by_id[bid]["ring"]).buffer(pad)


def _front(bid, dist=6.0, along=0.0):
    b = D.by_id[bid]
    ring = [tuple(p[:2]) for p in b["ring"]]
    best = None
    for i, p in enumerate(ring):
        e = b["edges"][i] if i < len(b["edges"]) else {}
        if e.get("party", 0) > .5:
            continue
        q = ring[(i + 1) % len(ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 1.0:
            continue
        ux, uy = dx / L, dy / L
        nx, ny = uy, -ux
        score = -(e.get("road_dist") if e.get("road_dist") is not None else 99)
        if best is None or score > best[0]:
            best = (score, (p[0] + q[0]) / 2 + nx * dist + ux * along,
                    (p[1] + q[1]) / 2 + ny * dist + uy * along,
                    math.degrees(math.atan2(-ny, -nx)), ux, uy)
    return best


def _free(cell, x, y, pad=.5):
    if R.in_lane(x, y, .2):
        return False
    p, bx = Point(x, y), cell_box(cell).buffer(40)
    for b in D.buildings:
        poly = Polygon(b["ring"])
        if poly.intersects(bx) and poly.buffer(-pad).contains(p):
            return False
    return True


def _z(cell, x, y):
    sf = surfaces(cell)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("grass", .06), ("wood", .06), ("playground", .06), ("flowerbed", .06), ("pitch", .06)):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return float(ground(x, y)) + dz
    return float(ground(x, y))


def build(cell, m, lod):
    if lod > 1:
        return
    # worn earth and hardstanding around the service-yard buildings
    for bid, w in (("m2253620081", 2.5), ("m2249720072", 2.0), ("m2254420079", 2.0),
                   ("w1309294686", 2.5), ("w1309294687", 2.0), ("w364822570", 2.5)):
        g = _clip(cell, _ring(bid, w))
        if g is not None:
            m.drape("soil", g, .09, step=4)   # above the yard/grass drape (.06), else it hides
    # paved apron in front of the little shop on Зорница
    g = _clip(cell, _ring("w641348945", 2.5))
    if g is not None:
        m.drape("paving", g, .13, step=4)
    # trodden spur from the playground towards the concrete path
    g = _clip(cell, LineString([(2566.0, 98.5), (2556.0, 101.0), (2548.0, 101.5)]).buffer(.8, cap_style=2))
    if g is not None:
        m.drape("soil", g, .09, step=4)


def place(cell):
    # two benches on the boulevard side, turned towards the road
    for x, y in ((2547.5, 21.5), (2558.0, 29.0)):
        if _free(cell, x, y):
            rot = math.degrees(math.atan2(33.0 - y, 2545.0 - x))   # towards bul. Арсеналски
            yield "furniture/bench_iron", x, y, _z(cell, x, y), rot, 1.0
    # bins: one by the shop door on its paved apron, one where the yard road
    # meets the busway footway
    if _free(cell, 2553.1, 11.7):
        yield "furniture/bin_steel", 2553.1, 11.7, _z(cell, 2553.1, 11.7), 216.0, 1.0
    if _free(cell, 2515.5, 39.5):
        yield "furniture/bin_steel", 2515.5, 39.5, _z(cell, 2515.5, 39.5), 130.0, 1.0