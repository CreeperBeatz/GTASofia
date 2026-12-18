"""c59_-13 - Obikolna street east of the garage colony: the colony itself with
worn aprons from the lane to every garage door, the three old cottages in the
trees behind the bend with their worn lane and gate aprons, and the wood by the
forest path where people actually sit: a cleared gravel spot with a fire ring
and two picnic tables; the fast food pavilion at the loop road gets a terrace.
"""
import math

import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points

from ks import D, ground, rng

# ------------------------------------------------------------------ constants
PATH_Z = 0.08            # worn dirt / gravel 2 cm above grass and wood
COTTAGE_PATH = [(10137.0, -4065.0), (10128.0, -4062.0), (10120.0, -4058.0), (10114.4, -4054.6)]
RING = (10070.5, -4024.5)      # fire ring in the wood
RING_R = 1.5


# ------------------------------------------------------------------ helpers
def _z(xs, ys):
    return ground(xs, ys) + PATH_Z


def _dirt(m, pts, width, seed):
    """worn strip with ragged edges, hugging the terrain"""
    r = rng(seed, "jit")
    P = list(pts)
    J = []
    for i, (x, y) in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1.0
        j = r.uniform(-0.3, 0.3) * width
        J.append((x - dy / n * j, y + dx / n * j))
    m.ribbon("soil", J, width, _z)
    for s, w in ((0.45, 0.4), (-0.42, 0.34)):
        r2 = rng(seed, s)
        K = [(x + r2.uniform(-0.4, 0.4), y + r2.uniform(-0.4, 0.4)) for x, y in J]
        m.ribbon("soil", K, width * w, _z, offset=width * s)


def _apron(m, a, b, width=2.6, box=None):
    """worn apron; with `box` the straight run is cut to the cell so a garage
    that reaches over the boundary does not drag gravel into the neighbour"""
    if box is not None:
        ln = shapely.LineString([a, b]).intersection(box)
        if ln.is_empty:
            return
        g0 = getattr(ln, "geoms", [ln])[0]
        a = (g0.coords[0][0], g0.coords[0][1])
        b = (g0.coords[-1][0], g0.coords[-1][1])
    m.ribbon("gravel", [a, b], width, _z)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if cell != "c59_-13":
        return
    # the cottages' lane from the service road, and gate aprons to each cottage
    ln = LineString(COTTAGE_PATH)
    _dirt(m, COTTAGE_PATH, 2.2, "cottage")
    for b in D.buildings:
        if b["cell"] != cell or b.get("kind") not in ("house", "yes"):
            continue
        poly = b.poly()
        a, g = nearest_points(poly, ln)
        if 1.2 < a.distance(g) < 14.0:
            _apron(m, (g.x, g.y), (a.x, a.y))

    # garage colony: apron from the nearest colony lane to every garage door
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    box = shapely.box(x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5)
    lanes = []
    for r in D.in_cell("roads", cell):
        if r["kind"] != "service":
            continue
        ln = shapely.LineString(r["pts"]).intersection(box)
        lanes += [g for g in getattr(ln, "geoms", [ln])] if not ln.is_empty else []
    for b in D.buildings:
        if b["cell"] != cell or b.get("kind") != "roof":
            continue
        poly = b.poly()
        best = None
        for q in lanes:
            a, g = nearest_points(poly, q)
            d = a.distance(g)
            if best is None or d < best[0]:
                best = (d, a, g)
        if best and 1.2 < best[0] < 16.0:
            _apron(m, (best[2].x, best[2].y), (best[1].x, best[1].y),
                   2.6 + rng(b["id"], "ap").uniform(-0.4, 0.6),
                   box=shapely.box(x0 - 1.0, y0 - 1.0, x1 + 1.0, y1 + 1.0))

    if lod == 0:
        # the wood clearing: gravel patch, fire ring of stones, two fallen logs
        x, y = RING
        gz = ground(x, y)
        m.drape("gravel", Point(x, y).buffer(RING_R + 0.6), PATH_Z, step=2.0)
        r = rng(cell, "ring")
        for i in range(9):
            a = 2 * math.pi * i / 9 + r.uniform(-0.1, 0.1)
            sx, sy = x + math.cos(a) * RING_R, y + math.sin(a) * RING_R
            m.box("stone", (sx, sy, gz + 0.14), (0.42, 0.34, 0.28),
                  rot=r.uniform(0, 180), color=r.choice(("#8d887c", "#9a948a", "#7f7a70")))
        m.tube("bark", [(x - 0.7, y - 0.25, gz + 0.11), (x + 0.6, y + 0.2, gz + 0.11)], 0.1, sides=6,
               color="#6b5844")
        m.tube("bark", [(x - 0.2, y + 0.6, gz + 0.1), (x + 0.7, y - 0.5, gz + 0.1)], 0.08, sides=6,
               color="#75604a")


def place(cell):
    if cell != "c59_-13":
        return
    g = ground
    # picnic tables in the wood, near the forest path and the fire ring
    yield "furniture/picnic_table", 10070.6, -4021.6, g(10070.6, -4021.6) + 0.06, 18.0, 1.0
    yield "furniture/picnic_table", 10073.4, -4019.2, g(10073.4, -4019.2) + 0.06, -64.0, 1.0
    # terrace of the fast food pavilion on the loop road
    yield "furniture/picnic_table", 10196.5, -4004.0, g(10196.5, -4004.0) + 0.06, 8.0, 1.0
    yield "furniture/picnic_table", 10199.6, -4003.0, g(10199.6, -4003.0) + 0.06, 95.0, 1.0
    # a bench where the cottages' lane leaves the service road
    yield "furniture/bench", 10133.5, -4066.8, g(10133.5, -4066.8) + 0.06, 90.0, 1.0