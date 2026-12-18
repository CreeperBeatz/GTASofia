"""c20_09 - the old garrison civic centre (former Sofia Arsenal / shooting range area).

Long two-storey civic buildings and the 82 m shooting range on a grassy, wooded
slope. The mapped fine-gravel footpaths are the only formal links; the cell lays
a paved entry forecourt square to the civic building's long facade, a trodden
shortcut between the sports centre and the bench under the trees, and a few seats.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

KEEP = ("grass", "wood", "yard", "bare", "industrial", "flowerbed")


def _allowed(cell):
    """The ground a new surface may be laid on (never over anything already paved)."""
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
    """(x, y, rot facing the building, ux, uy) in front of the most street-facing free wall."""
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
        nx, ny = uy, -ux                                    # outward on a CCW ring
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
    # paved entry forecourt laid square to the long SE facade of the civic building
    ux, uy = 0.542, 0.840                       # along facade (2212,251)->(2232,282)
    nx, ny = uy, -ux                            # outward, to the SE
    cx, cy = 2222.0 + nx * 3.5, 266.5 + ny * 3.5
    corners = [(cx + sx * 9.0 * ux + sy * 3.5 * nx, cy + sx * 9.0 * uy + sy * 3.5 * ny)
               for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    g = _clip(cell, Polygon(corners))
    if g is not None:
        m.drape("paving", g, .13, step=4)
    # a trodden link from the sports centre down to the mapped bench under the trees
    g = _clip(cell, LineString([(2294.5, 374.0), (2295.6, 370.0), (2296.6, 367.6)]).buffer(1.1, cap_style=2))
    if g is not None:
        m.drape("soil", g, .09, step=4)      # 3 cm above the grass drape (.06), else it hides


def place(cell):
    # a bench and a bin on the entry forecourt, turned towards the civic building
    bx, by = 2222.0 + 0.840 * 5.5, 266.5 - 0.542 * 5.5
    rot = math.degrees(math.atan2(266.5 - by, 2222.0 - bx))
    if _free(cell, bx, by):
        yield "furniture/bench_iron", bx, by, _z(cell, bx, by), rot, 1.0
        tx, ty = bx + 0.542 * 2.4, by + 0.840 * 2.4
        if _free(cell, tx, ty):
            yield "furniture/bin_steel", tx, ty, _z(cell, tx, ty), rot + 90, 1.0
    # a seat at the head of the trodden path by the sports centre, towards the mapped bench
    x, y = 2296.0, 371.5
    if _free(cell, x, y):
        yield "furniture/bench_iron", x, y, _z(cell, x, y), math.degrees(math.atan2(366.7 - y, 2296.7 - x)), 1.0