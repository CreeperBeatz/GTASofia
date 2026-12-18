"""c56_03: Lidl forecourt on the service road, gravel track through the wood belt,
metro entrance at the west end. The generic modules leave the forecourt empty:
this adds the parking lamps, waste containers by the dock, a bin by the entrance
and a bench at the metro stairs - the small things a real forecourt has."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c56_03"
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
    for k in ("light_pole", "bench", "waste_disposal", "bus_stop", "shelter", "subway_entrance", "gate", "container", "recycling"):
        for p in D.points.get(k, []):
            if (p["x"] - x) ** 2 + (p["y"] - y) ** 2 < 2.4 ** 2: return False
    return True


def z(x, y):
    return ground(x, y) + (.13 if cls(x, y) in ("pavement", "path_paved") else 0.)


def _spread(g, step, sep, n):
    """Up to n points inside g, at least sep apart, spread over the whole shape."""
    if g is None: return []
    inner = g.buffer(-1.0)
    if inner.is_empty: return []
    x0, y0, x1, y1 = inner.bounds
    cand = []
    yy = y0 + step / 2
    while yy <= y1:
        xx = x0 + step / 2
        while xx <= x1:
            if inner.contains(Point(xx, yy)): cand.append((xx, yy))
            xx += step
        yy += step
    r = rng(CELL, "spread")
    r.shuffle(cand)
    out = []
    for p in cand:
        if all(math.dist(p, q) > sep for q in out): out.append(p)
        if len(out) >= n: break
    return out


def _on_edge(b, i, t, off):
    """Point t metres along ring edge i, pushed off the wall by off metres (outwards)."""
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    L = math.dist(p, q)
    u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (u[1], -u[0])                       # rings are ccw: right of p->q is outside
    return (p[0] + u[0] * t + n[0] * off, p[1] + u[1] * t + n[1] * off)


def place(cell):
    if cell != CELL: return
    b = D.by_id["w167326808"]                       # Lidl
    # parking lamps: spread over the mapped parking lot
    for x, y in _spread(SF.get("parking"), 9, 11, 4):
        if not free(x, y, 1.0): continue
        yield "lights/lamp_park", x, y, z(x, y), rng(x, y, "lamp").uniform(0, 360), 1.0
    # waste containers by the dock (long back wall, edge 4)
    for t in (20, 34):
        x, y = _on_edge(b, 4, t, 2.6)
        if free(x, y, 1.4): yield "furniture/container", x, y, z(x, y), rng(x, y, "cont").uniform(0, 360), 1.0
    # a bin by the mapped entrance (edge 0)
    x, y = _on_edge(b, 0, 62, 1.6)
    if free(x, y, 1.0): yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0
    # bench + bin at the metro stairs (west end)
    for name, x, y, rot in (("furniture/bench", 9412.6, -841.8, 200.), ("furniture/bin_steel", 9411.2, -843.6, 0.)):
        if free(x, y, 1.0): yield name, x, y, z(x, y), rot, 1.0
    # electrical cabinet against the little shed at the north-east
    s = D.by_id["m2948519034"]
    x, y = _on_edge(s, 0, 2.0, 1.2)
    if free(x, y, .8): yield "furniture/cabinet", x, y, z(x, y), 0.0, 1.0


def build(cell, m, lod):
    """Worn gravel footpath from the metro stairs down to the gravel track."""
    if cell != CELL or lod > 1: return
    poly = shapely.buffer(LineString([(9409.5, -841.5), (9414, -840.5), (9419.5, -840.2)]), 1.1)
    if not shapely.box(*D.cells[CELL]["bounds"]).contains(poly): return
    m.drape("gravel", poly, .035, step=2, color="#c2beb6")