"""c52_-8 - Tsarigradsko шосе: Space Tower, the Inter Expo Center forecourt, the old
warehouse row and two metro mouths. The forecourt is one big empty paving; the mapped
billboards (four of them) have no geometry anywhere. Here: the billboards as steel
frames with plain faded panels (no invented brands), a pair of benches and bins on
the forecourt where the paving meets the hall, nothing in lanes or buildings.
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c52_-8"
SURF_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
           "path_unpaved": .02, "parking": .0, "grass": .06, "wood": .06,
           "yard": .06, "bare": .06}
PANEL = [("#8d8a82", "#7d8890", "#a59a83"), ("#9a958a", "#6f7a70", "#8d8a82"),
         ("#7d8890", "#a59a83", "#84705a"), ("#8d8a82", "#9a958a", "#6f7a70")]


def _surf(sf, x, y):
    p = shapely.Point(x, y)
    for k in ("pavement", "path_paved", "parking", "grass", "wood", "yard", "bare"):
        g = sf.get(k)
        if g is not None and g.contains(p):
            return k
    return "grass"


def _z(x, y, sf):
    return float(ground(x, y)) + SURF_DZ.get(_surf(sf, x, y), .06)


def _inbuilding(x, y):
    p = shapely.Point(x, y)
    return any(b.poly().contains(p) for b in D.buildings if b["cell"] in (CELL, "c51_-8", "c53_-8", "c52_-7"))


def _free(x, y, gap=.6):
    return not R.in_lane(x, y, gap) and not _inbuilding(x, y)


def _road_dir(x, y):
    """Angle of the nearest street's centre line, so a billboard stands along it."""
    best, bd = 0.0, 1e9
    for cell in (CELL, "c51_-8", "c53_-8", "c52_-7", "c51_-7", "c53_-7"):
        for rd in D.in_cell("roads", cell):
            if rd.get("kind") not in ("trunk", "unclassified", "primary", "service", "residential"):
                continue
            ln = shapely.LineString([p[:2] for p in rd["pts"]])
            d = ln.distance(shapely.Point(x, y))
            if d < bd:
                bd, s = d, ln.project(shapely.Point(x, y))
                a, b = ln.interpolate(max(0, s - .5)), ln.interpolate(min(ln.length, s + .5))
                best = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    return best


def _billboard(m, x, y, z, rot, cols, lod):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    u = (ca, sa)
    n = (-sa, ca)
    P = lambda a, b, h: (x + u[0] * a + n[0] * b, y + u[1] * a + n[1] * b, z + h)
    for s in (-1, 1):                                     # two tube posts
        m.tube("metal_dark", [P(s * 2.1, 0, 0), P(s * 2.1, 0, 3.1)], .11, 5, "#5d6b60" if lod else "#4a554e")
    if lod == 0:
        m.box("metal_dark", P(0, 0, 5.35), (6.2, .18, .14), rot, "#4a554e")     # top rail
        m.box("metal_dark", P(0, 0, 2.55), (6.2, .18, .14), rot, "#4a554e")     # bottom rail
        for s in (-1, 1):
            for a, c in zip((-2.0, 0.0, 2.0), cols):
                m.quad("flat", P(a - 1.0, s * .07, 2.62), P(a + 1.0, s * .07, 2.62),
                       P(a + 1.0, s * .07, 5.28), P(a - 1.0, s * .07, 5.28), c)
    else:
        m.quad("flat", P(-3.0, .07, 2.62), P(3.0, .07, 2.62), P(3.0, .07, 5.28), P(-3.0, .07, 5.28), cols[0])
        m.quad("flat", P(3.0, -.07, 2.62), P(-3.0, -.07, 2.62), P(-3.0, -.07, 5.28), P(3.0, -.07, 5.28), cols[0])


def build(cell, m, lod):
    r = rng(cell, "bb")
    for i, p in enumerate([p for p in D.points.get("billboard", []) if p["cell"] == CELL]):
        x, y = p["x"], p["y"]
        if not _free(x, y, .8):
            q = R.push_out(x, y, .9)
            if q is None:
                continue
            x, y = q
        z = float(ground(x, y)) + (.13 if _surf(surfaces(cell), x, y) in ("pavement", "path_paved") else .0)
        rot = _road_dir(x, y) + r.uniform(-6, 6)
        _billboard(m, x, y, z, rot, PANEL[i % len(PANEL)], lod)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "c52_8p")
    # benches and bins on the expo forecourt, standing on the paving, off the lanes
    cands = []
    for cx, cy in ((8757.0, -3163.0), (8745.0, -3155.0)):
        for k in range(24):
            a = r.uniform(0, 2 * math.pi)
            rad = r.uniform(2.0, 9.0)
            x, y = cx + math.cos(a) * rad, cy + math.sin(a) * rad
            if _surf(sf, x, y) not in ("pavement", "path_paved", "parking"):
                continue
            if not _free(x, y, .7) or any(math.dist((x, y), q) < 5.0 for q in cands):
                continue
            cands.append((x, y))
            if len(cands) >= 4:
                break
        if len(cands) >= 4:
            break
    for x, y in cands:
        rot = _face(x, y, 8760.0, -3172.0)
        if len(cands) and (x, y) == cands[0]:
            yield "furniture/bench", x, y, _z(x, y, sf), rot, 1.0
        elif (x, y) == cands[1]:
            yield "furniture/bench_iron", x, y, _z(x, y, sf), rot, 1.0
        else:
            yield "furniture/bin_steel", x, y, _z(x, y, sf), r.uniform(0, 360), 1.0


def _face(x, y, tx, ty):
    return math.degrees(math.atan2(ty - y, tx - x))
