"""c56_02: бул. Искърско шосе with a row of low shops on the NE side, the tram/rail
strip, and the Hyde construction site behind its fence. The shops get the small
street furniture the data leaves empty: bins and a bench on the pavement, a bike
rack by the fitness club, and the site cabins (container office, cabinet) at the
Hyde fence."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c56_02"
SF = surfaces(CELL)
OKCLS = ("yard", "bare", "industrial", "grass", "pavement", "path_paved", "path_unpaved", "parking")


def cls(x, y):
    p = Point(x, y)
    for k, g in SF.items():
        if g.contains(p):
            return k
    return None


def free(x, y, clear=1.2):
    b = D.cells[CELL]["bounds"]
    if not (b[0] + .4 <= x <= b[2] - .4 and b[1] + .4 <= y <= b[3] - .4): return False
    if R.in_lane(x, y, .3): return False
    if cls(x, y) not in OKCLS: return False
    for t in D.points.get("tree", []):
        if (t["x"] - x) ** 2 + (t["y"] - y) ** 2 < clear * clear: return False
    for k in ("light_pole", "bench", "waste_disposal", "bus_stop", "shelter", "gate", "container", "recycling", "crossing"):
        for p in D.points.get(k, []):
            if (p["x"] - x) ** 2 + (p["y"] - y) ** 2 < 2.4 ** 2: return False
    return True


def z(x, y):
    return ground(x, y) + (.13 if cls(x, y) in ("pavement", "path_paved") else 0.)


def _on_edge(b, i, t, off):
    """Point t metres along ring edge i, pushed off the wall by off metres (outwards)."""
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    L = math.dist(p, q)
    u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (u[1], -u[0])                       # rings are ccw: right of p->q is outside
    return (p[0] + u[0] * t + n[0] * off, p[1] + u[1] * t + n[1] * off)


def _street_side(b, off):
    """The middle of the wall that faces the street (smallest road_dist), point off m out."""
    E = sorted(b.edges, key=lambda e: e.get("road_dist", 99))
    for e in E:
        if e.get("party", 0) > .5: continue
        w = b.ring[e["i"]]; L = math.dist(w, b.ring[(e["i"] + 1) % len(b.ring)])
        x, y = _on_edge(b, e["i"], L / 2, off)
        return x, y
    return None


def place(cell):
    if cell != CELL: return
    # bins + bench on the pavement in front of the NE shop row
    for bid, items in (("w408720292", (("furniture/bin_steel", 1.6), ("furniture/bench", 2.0), ("furniture/bin_steel", 1.6))),
                       ("w408720295", (("furniture/bin_steel", 1.6),)),
                       ("w167326388", (("furniture/bike_rack", 1.8), ("furniture/bin_steel", 1.6)))):
        b = D.by_id[bid]
        spots = []
        for e in sorted(b.edges, key=lambda e: e.get("road_dist", 99)):
            if e.get("party", 0) > .5: continue
            L = math.dist(b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)])
            for f in (.35, .65):
                x, y = _on_edge(b, e["i"], L * f, 1.7)
                if free(x, y, .8): spots.append((x, y))
            if len(spots) >= len(items): break
        for (name, off), (x, y) in zip(items, spots):
            yield name, x, y, z(x, y), rng(x, y, name).uniform(0, 360), 1.0
    # Hyde site cabins inside the fence, near its south corner
    for name, x, y, rot in (("furniture/container", 9527.5, -1108.5, 215.), ("furniture/cabinet", 9531.0, -1112.0, 215.)):
        if free(x, y, 1.0): yield name, x, y, z(x, y), rot, 1.0


def build(cell, m, lod):
    if cell != CELL or lod > 1: return