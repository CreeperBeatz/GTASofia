"""c06_-10 - villa quarter off Prolet / Podgarama / Radetski.
The generic modules leave the gardens empty: this adds the worn dirt paths people really
take from every gate to the kerb, gravel aprons around the garden outbuildings, and a
few clothes lines in the back yards. Nothing new is invented: only what the map already
implies (a house has a door and a street, a shed has a yard)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DZ_PATH = .10          # worn dirt a few cm above the lawn (grass .06, yard .06), below pavement .13
DZ_GRAVEL = .08
UT = {"garage", "garages", "carport", "shed", "warehouse", "industrial", "hangar", "roof",
      "guardhouse", "construction", "greenhouse", "static_caravan", "toilets", "parking",
      "abandoned", "annexe"}          # the map's kind for outbuildings (ks/classify.py UT)
CLOTH = ["#b9b4a6", "#8fa3b8", "#a8564e", "#c9c2b0", "#7d8a70", "#b8a98c"]   # sun-faded laundry


def _lane(margin):
    return R._lane_area(margin)


def _blocks(cell):
    """Union of every building footprint near this cell: paths and clothes must not cross them."""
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
    """The edge record that faces the street and is free (the door side)."""
    es = [e for e in (b.get("edges") or []) if e["party"] < .5 and e.get("road")]
    return min(es, key=lambda e: e.get("road_dist", 99)) if es else None


def _edge_frame(b, ed):
    ring = b.ring
    i = ed["i"]
    p = np.array(ring[i], float)
    q = np.array(ring[(i + 1) % len(ring)], float)
    d = q - p
    L = float(np.hypot(*d))
    if L < 2.0:
        return None
    n = np.array([d[1], -d[0]]) / L
    return p, q, d, L, n


def _door_path(m, b, lane, blocks, roads, box, r, step):
    ed = _street_edge(b)
    if not ed:
        return
    f = _edge_frame(b, ed)
    if not f:
        return
    p, q, d, L, n = f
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
    _worn(m, LineString([tuple(door), mid, (near.x, near.y)]), r.uniform(1.0, 1.5),
          "soil" if r.random() < .7 else "gravel", DZ_PATH, blocks, lane, box, step)


def _clothes_line(m, x, y, ang, box, r):
    g = ground(x, y)
    ca, sa = math.cos(ang), math.sin(ang)
    half = 3.0
    p0 = (x - ca * half, y - sa * half)
    p1 = (x + ca * half, y + sa * half)
    if not (box.contains(Point(*p0)) and box.contains(Point(*p1))):
        return False
    for p in (p0, p1):
        m.box("metal", (p[0], p[1], g + 1.1), (.07, .07, 2.2), 0, "#787d80")
    m.tube("rail", [(p0[0], p0[1], g + 2.16), (x, y, g + 2.02), (p1[0], p1[1], g + 2.16)], .012, 3, "#4b4b48")
    for t in sorted(r.sample([.2, .4, .6, .8], k=r.randint(2, 4))):
        cx, cy = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        w = r.uniform(.5, .9)
        h = r.uniform(.7, 1.1)
        sag = 2.16 - .14 * math.sin(math.pi * t)
        top = (cx - ca * w / 2, cy - sa * w / 2, g + sag)
        m.quad("fabric", top, (top[0] + ca * w, top[1] + sa * w, g + sag),
               (top[0] + ca * w, top[1] + sa * w, g + sag - h), (top[0], top[1], g + sag - h),
               color=r.choice(CLOTH))
    return True


def build(cell, m, lod):
    r = rng(cell, "details")
    lane = _lane(0.0)
    blocks = _blocks(cell)
    roads = _near_roads(cell)
    box = cell_box(cell).buffer(1.99)
    sf = surfaces(cell)
    greens = [sf[k] for k in ("grass", "yard") if k in sf and not sf[k].is_empty]
    green = shapely.union_all(greens) if greens else shapely.Polygon()
    step = 2.0 if lod == 0 else 4.0
    n_line = 0
    for b in D.in_cell("buildings", cell):
        k = b["kind"]
        if k in UT:
            g = b.poly().buffer(1.3).difference(lane).difference(blocks).intersection(box)
            if not g.is_empty and getattr(g, "area", 0) > 1:
                m.drape("gravel", g, DZ_GRAVEL, step, "#c8c4bc")
            continue
        _door_path(m, b, lane, blocks, roads, box, r, step)
        if lod == 0 and k == "house" and n_line < 6 and b.levels >= 2 and r.random() < .3:
            ed = _street_edge(b)
            if not ed:
                continue
            f = _edge_frame(b, ed)
            if not f:
                continue
            p, q, d, L, n = f
            if L < 5:
                continue
            c = np.array(b.centre, float)
            depth = abs(float(np.dot(c - (p + q) / 2, n)))
            pt = c - n * (depth + 3.0 + r.uniform(0, 2.5))
            if not green.contains(Point(*pt)) or lane.contains(Point(*pt)) or blocks.contains(Point(*pt)):
                continue
            if not cell_box(cell).buffer(-1).contains(Point(*pt)):
                continue
            if _clothes_line(m, pt[0], pt[1], math.atan2(d[1], d[0]), cell_box(cell).buffer(1.9), r):
                n_line += 1