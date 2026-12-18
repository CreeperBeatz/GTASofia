"""c40_05: BAN institutes (molecular biology, neurobiology, microbiology, mineralogy),
garage rows, the plant-physiology greenhouses, the cafe terrace by Теса.
Place details: tables on the mapped outdoor seating, benches and bins along the
footways between the institutes, planters on the terrace, park lamps."""
import math
from ks import Mesh, D, ground, rng
from ks import roads as R

SOIL = "#8a7358"
CONC = "#a9a49a"


def _pts(cell, kind):
    return [p for p in D.points.get(kind, ()) if p.get("cell") == cell]


_PT = None
def _pt(x, y):
    global _PT
    if _PT is None:
        from shapely.geometry import Point
        _PT = Point
    return _PT(x, y)


def _surfaces(cell):
    key = "_sf_" + cell
    if key not in _surfaces.__dict__:
        try:
            from ks import surfaces
            _surfaces.__dict__[key] = list((surfaces(cell) or {}).items())
        except Exception:
            _surfaces.__dict__[key] = []
    return _surfaces.__dict__[key]


def _cls(cell, x, y):
    for k, g in _surfaces(cell):
        try:
            if g.contains(_pt(x, y)):
                return k
        except Exception:
            pass
    return None


def _z(cell, x, y):
    g = ground(x, y)
    c = _cls(cell, x, y)
    if c in ("pavement", "path_paved", "steps"):
        return g + 0.13
    if c in ("grass", "yard", "wood", "flowerbed", "pitch", "playground"):
        return g + 0.06
    if c == "path_unpaved":
        return g + 0.02
    return g


def _free(cell, x, y, rad=0.0):
    """A spot out of the traffic lanes and out of buildings, near (x, y)."""
    if R.in_lane(x, y, .3):
        q = R.push_out(x, y, .6)
        if q is None or math.dist(q, (x, y)) > 6:
            return None
        x, y = q
    if not _blocked(cell, x, y):
        return (x, y)
    for r in (2.0, 4.0, 6.0, 8.0 + rad):
        for k in range(8):
            a = math.radians(k * 45)
            xx, yy = x + math.cos(a) * r, y + math.sin(a) * r
            if not R.in_lane(xx, yy, .3) and not _blocked(cell, xx, yy):
                return (xx, yy)
    return None


_BS = {}
def _blocked(cell, x, y):
    """True inside a building footprint."""
    p = _pt(x, y)
    if cell not in _BS:
        import shapely
        bx = shapely.box(*D.cells[cell]["bounds"]).buffer(40)
        _BS[cell] = [b.poly() for b in D.buildings if b.poly().intersects(bx)]
    return any(g.buffer(-.3).contains(p) for g in _BS[cell])


def build(cell, m, lod):
    """Cafe terrace by the mapped outdoor seating (6299.7,-482.9): a worn pad and
    two low concrete planters with hedge, so the tables do not float on grass."""
    if lod >= 2:
        return
    tx, ty = 6299.7, -482.9
    z = ground(tx, ty)
    # low planters framing the terrace on the open side
    for px, py, rot in ((6295.6, -481.0, 12), (6303.9, -484.6, 12)):
        pz = ground(px, py)
        m.box("concrete", (px, py, pz + .23), (1.8, .55, .46), rot=rot, color=CONC)
        if lod == 0:
            m.box("hedge", (px, py, pz + .62), (1.7, .45, .34), rot=rot, color="#4c6b3c")


def place(cell):
    r = rng(cell, "details")

    # cafe tables on the terrace
    for x, y, a in ((6298.2, -482.2, 30), (6301.3, -483.6, 200)):
        q = _free(cell, x, y)
        if q:
            yield "furniture/picnic_table", q[0], q[1], _z(cell, *q), a, 1.0

    # benches along the footway between the institutes (neurobiology <-> mineralogy)
    for x, y, a in ((6330.0, -520.0, 90.0), (6345.0, -470.0, 0.0), (6300.0, -452.0, 180.0),
                    (6270.0, -490.0, 270.0), (6322.0, -430.0, 0.0), (6250.0, -430.0, 90.0)):
        q = _free(cell, x, y)
        if q:
            yield "furniture/bench_iron", q[0], q[1], _z(cell, *q), a + r.uniform(-5, 5), 1.0

    # bins by the garage rows and the fast-food pavilion
    for x, y in ((6320.0, -434.0), (6308.5, -494.5), (6266.0, -521.0), (6281.0, -455.0)):
        q = _free(cell, x, y)
        if q:
            yield "furniture/bin_steel", q[0], q[1], _z(cell, *q), r.uniform(0, 360), 1.0

    # park lamps at the parking between the institutes
    for x, y, a in ((6288.0, -470.0, 0), (6310.0, -420.0, 90), (6280.0, -515.0, 0), (6230.0, -410.0, 90)):
        q = _free(cell, x, y, 1.2)
        if q:
            yield "lights/lamp_park", q[0], q[1], ground(*q), float(a + r.uniform(-6, 6)), 1.0