"""c57_03: the service road between the big hall (SE side) and the two long
warehouse slabs (NW side). The yard is a bare empty pad: this drapes a worn
footpath along the hall side, and adds the things that belong to a working
yard - parked vans at the dock, waste containers, concrete-pole lamps and a
bench by the brick admin building."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c57_03"
SF = surfaces(CELL)
OKCLS = ("yard", "bare", "industrial", "grass", "pavement", "path_paved", "path_unpaved", "parking")
# the service road through the cell, SW -> NE
ROAD = LineString([(9614, -899), (9638, -921), (9645, -924), (9654, -923), (9759, -806), (9784, -780)])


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
    for k in ("light_pole", "bench", "waste_disposal", "bus_stop", "shelter", "gate", "container", "recycling"):
        for p in D.points.get(k, []):
            if (p["x"] - x) ** 2 + (p["y"] - y) ** 2 < 2.4 ** 2: return False
    return True


def z(x, y):
    return ground(x, y) + (.13 if cls(x, y) in ("pavement", "path_paved") else 0.)


def _offset_pt(t, off):
    """Point off metres to the right (SE) of the road at arc length t."""
    p = ROAD.interpolate(t)
    q = min(range(len(ROAD.coords) - 1), key=lambda k: p.distance(LineString(ROAD.coords[k:k + 2])))
    a, b = ROAD.coords[q], ROAD.coords[q + 1]
    L = math.dist(a, b); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); n = (u[1], -u[0])
    return (p.x + n[0] * off, p.y + n[1] * off)


def _side(off):
    """Polyline offset `off` metres to the SE (right) of the road."""
    out = []
    for i in range(len(ROAD.coords) - 1):
        p, q = ROAD.coords[i], ROAD.coords[i + 1]
        L = math.dist(p, q)
        u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (u[1], -u[0])
        out.append((p[0] + n[0] * off, p[1] + n[1] * off))
    return LineString(out)


def place(cell):
    if cell != CELL: return
    ang = math.degrees(math.atan2(93, 145))            # road direction ~33 deg
    # parked work vans and a car at the hall side (dock apron between road and hall)
    for name, t, off in (("vehicles/ducato", 40, 3.6), ("vehicles/minivan", 90, 3.8), ("vehicles/wagon", 140, 3.6), ("vehicles/hatch", 180, 3.4)):
        x, y = _offset_pt(t, off)
        if free(x, y, 1.6): yield name, x, y, z(x, y), ang, 1.0
    # waste containers by the hall wall (edge 3 runs NE->SW, t from the NE end)
    hall = D.by_id["w167326773"]
    for t in (60, 120):
        p, q = hall.ring[3], hall.ring[0]
        L = math.dist(p, q); u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); n = (u[1], -u[0])
        x, y = p[0] + u[0] * t + n[0] * 2.5, p[1] + u[1] * t + n[1] * 2.5
        if free(x, y, 1.5): yield "furniture/container_green", x, y, z(x, y), rng(x, y, "c").uniform(0, 360), 1.0
    # concrete-pole lamps along the road, hall side
    for t in (15, 75, 135):
        x, y = _offset_pt(t, 2.4)
        if free(x, y, 1.0): yield "lights/lamp_conc", x, y, z(x, y), ang + 180, 1.0
    # bench + bin by the brick admin building
    ad = D.by_id["w167327019"]
    for name, x, y, rot in (("furniture/bench", 9608.5, -876.5, 30.), ("furniture/bin_steel", 9610.5, -878.5, 0.)):
        if free(x, y, 1.0): yield name, x, y, z(x, y), rot, 1.0


def build(cell, m, lod):
    """Worn footpath on the hall side of the service road."""
    if cell != CELL or lod > 1: return
    ln = _side(3.4)
    poly = shapely.buffer(ln, 1.1)
    cb = shapely.box(*D.cells[CELL]["bounds"])
    poly = poly.intersection(cb)
    # never on the carriageway or a building
    for k in ("carriageway", "building", "cut"):
        g = SF.get(k)
        if g is not None: poly = poly.difference(g)
    if poly.is_empty: return
    m.drape("paving", poly, .06, step=2, color="#c4c1ba")