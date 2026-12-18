"""c21_09 - the Sofia Arsenal museum quarter.

The museum of modern art (a U-shaped historic block) with its group of mapped
sculptures on the grass to the north, three small old service houses to the
west and footpaths through the woods. The cell lays the paved forecourt the
sculpture garden deserves, worn earth aprons around the small houses and a
trodden link from the gravel path to the nearest one, and adds seats.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

KEEP = ("grass", "wood", "yard", "bare", "industrial", "flowerbed")
PLAZA = box(2572.5, 331.0, 2604.0, 354.0)          # sculpture garden + museum front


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
    # paved forecourt for the sculpture garden (existing paths and the museum stay clear)
    g = _clip(cell, PLAZA)
    if g is not None:
        m.drape("paving", g, .13, step=4)
    # worn earth around the three small service houses
    for bid, w in (("m2250020342", 2.0), ("m2245020351", 2.0), ("m2245020392", 1.5)):
        g = _clip(cell, _ring(bid, w))
        if g is not None:
            m.drape("soil", g, .09, step=4)   # above the grass drape (.06), else it hides
    # trodden link from the gravel path to the nearest service house
    g = _clip(cell, LineString([(2548.0, 362.0), (2530.0, 355.5), (2512.0, 348.0), (2504.0, 344.5)]).buffer(.8, cap_style=2))
    if g is not None:
        m.drape("soil", g, .09, step=4)


def place(cell):
    # benches ring the sculptures, each turned towards its piece
    stones = [(2584.76, 343.74), (2591.93, 337.77), (2599.56, 339.83)]
    cx, cy = 2585.0, 347.0                                   # middle of the forecourt
    for sx, sy in stones:
        dx, dy = cx - sx, cy - sy
        L = math.hypot(dx, dy) or 1.0
        x, y = sx + dx / L * 3.4, sy + dy / L * 3.4
        if _free(cell, x, y):
            rot = math.degrees(math.atan2(sy - y, sx - x))
            yield "furniture/bench_iron", x, y, _z(cell, x, y), rot, 1.0
    # a bin at the forecourt edge by the footway
    if _free(cell, 2578.0, 349.5):
        yield "furniture/bin_steel", 2578.0, 349.5, _z(cell, 2578.0, 349.5), 20.0, 1.0
    # bike rack by the museum's street-side door
    f = _front("w166217729", dist=3.0, along=1.5)
    if f and _free(cell, f[1], f[2]):
        yield "furniture/bike_rack", f[1], f[2], _z(cell, f[1], f[2]), f[3], 1.0