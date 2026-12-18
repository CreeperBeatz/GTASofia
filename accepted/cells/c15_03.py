"""c15_03 - north end of the park on bul. Petko Yu. Todorov: the duck pond ringed by
ornamental flower beds, the cafe terrace (leisure=outdoor_seating) in front of the BBQ
bar, kiosks along the boulevard.

What this file adds on top of the generic modules:
  * paved deck under the mapped outdoor-seating area, cafe tables with chairs and two
    parasols, concrete planters with clipped shrubs (photo 035: benches, paved terrace,
    trimmed shore);
  * nothing else - benches, bins, lamps, trees, flower beds and playgrounds come from
    the shared modules and the map data.
"""
import math
from shapely.geometry import Polygon, Point
from ks import D, ground, rng

DECK = "#b6b0a1"          # pale square paving slabs, worn
WOOD = "#8a6a42"          # weathered table top
SEAT = "#9a8a72"          # faded cafe-chair slats
STEEL = "#6a6f72"
PARASOL = "#a84a36"       # faded red canvas
PARASOL2 = "#5c6a48"
PLANTER = "#a19d92"
SHRUB = "#4c6a3c"


def _areas(cell, kind):
    out = []
    for a in D.in_cell("areas", cell):
        if a["kind"] == kind:
            out.append(Polygon(a["ring"], a.get("holes") or []))
    return out


def _spots(poly, n, sep, r, avoid=()):
    """n spread points >=1.6 m inside poly, away from the avoid polygons"""
    inner = poly.buffer(-1.6)
    if inner.is_empty:
        return []
    x0, y0, x1, y1 = inner.bounds
    step = 0.8
    cand = []
    yy = y0 + step / 2
    while yy <= y1:
        xx = x0 + step / 2
        while xx <= x1:
            p = Point(xx, yy)
            if inner.contains(p) and not any(q.buffer(1.3).covers(p) for q in avoid):
                cand.append(p)
            xx += step
        yy += step
    r.shuffle(cand)
    out = []
    for p in cand:
        if all(p.distance(q) > sep for q in out):
            out.append(p)
        if len(out) == n:
            break
    return out


def _chair(m, x, y, z, rot, r):
    """one cafe chair: post foot, seat, low back; rot = direction it looks"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.box("metal", (x, y, z + 0.22), (0.34, 0.34, 0.03), rot, STEEL)          # foot
    m.box("metal", (x, y, z + 0.45), (0.06, 0.06, 0.44), rot, STEEL)          # post
    m.box("wood", (x, y, z + 0.68), (0.40, 0.38, 0.035), rot, SEAT)           # seat
    bx, by = x - 0.18 * c, y - 0.18 * s
    m.box("wood", (bx, by, z + 0.86), (0.035, 0.38, 0.34), rot, SEAT)         # back


def _table(m, x, y, z, rot, r):
    m.box("metal", (x, y, z + 0.02), (0.46, 0.46, 0.04), rot, STEEL)
    m.box("metal", (x, y, z + 0.38), (0.07, 0.07, 0.72), rot, STEEL)
    ring = [(x + 0.40 * math.cos(a), y + 0.40 * math.sin(a))
            for a in [i / 9 * 2 * math.pi for i in range(9)]]
    m.prism("wood", ring, z + 0.74, z + 0.775, color="#9a8a72")
    for k in range(4):
        a = rot + k * math.pi / 2 + r.uniform(-0.25, 0.25)
        _chair(m, x + 0.78 * math.cos(a), y + 0.78 * math.sin(a), z,
               math.degrees(a) + 180.0, r)


def _parasol(m, x, y, z, rot, color):
    m.box("metal", (x, y, z + 1.15), (0.05, 0.05, 2.30), rot, STEEL)
    m.revolve("fabric", [(0.0, 2.42), (0.55, 2.30), (1.30, 2.02), (1.42, 1.96)],
              (x, y, z), 10, color=color, smooth=False)


def _planter(m, x, y, z, rot, r):
    m.box("concrete", (x, y, z + 0.25), (0.85, 0.85, 0.50), rot, PLANTER)
    m.revolve("hedge", [(0.0, 0.45), (0.30, 0.60), (0.40, 0.80), (0.26, 0.98), (0.0, 1.02)],
              (x, y, z), 8, color=SHRUB, smooth=False)


def build(cell, m, lod):
    r = rng(cell, "terrace")
    seats = _areas(cell, "leisure=outdoor_seating")
    if not seats:
        return
    g = seats[0]
    from shapely.geometry import Polygon as _P
    # every building near the terrace (the BBQ bar stands inside it) keeps its furniture off
    avoid = [_P(b["ring"]) for b in D.in_cell("buildings", cell)
             if _P(b["ring"]).buffer(3.0).intersects(g)]
    # paved deck a little above the yard around it
    m.polygon("paving", g.exterior.coords, z=lambda xs, ys: ground(xs, ys) + 0.10, color=DECK)
    if lod > 0:
        return
    spots = _spots(g, 5, 3.4, r, avoid)
    for i, p in enumerate(spots):
        z = float(ground(p.x, p.y)) + 0.10
        _table(m, p.x, p.y, z, r.uniform(0, 360), r)
    # two parasols at the free ends of the terrace
    free = [p for p in _spots(g, 8, 2.0, r, avoid) if all(p.distance(q) > 2.6 for q in spots)]
    for p, col in zip(free[:2], (PARASOL, PARASOL2)):
        _parasol(m, p.x, p.y, float(ground(p.x, p.y)) + 0.10, r.uniform(0, 360), col)
    # planters along the terrace edge facing the pond
    edge = g.exterior
    n = 4
    for i in range(n):
        t = (i + 0.5) / n
        p = edge.interpolate(t, normalized=True)
        q = g.representative_point()
        d = Point(q.x, q.y).distance(p) or 1.0
        px, py = p.x + (q.x - p.x) / d * 1.0, p.y + (q.y - p.y) / d * 1.0
        if any(a.buffer(1.6).covers(Point(px, py)) for a in avoid):
            continue
        _planter(m, px, py, float(ground(px, py)) + 0.10, r.uniform(0, 90), r)