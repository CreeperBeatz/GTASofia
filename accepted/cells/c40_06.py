"""c40_06: Stadion Akademik-Pliiska (track + pitches), Zala Akademik sports hall with
pool, theSU building on Tsarigradsko, garages and sheds among the woods.
Place details: worn dirt shortcuts across the grass, benches and bins by the
pitches and the hall, a drinking fountain at the hall."""
import math
from ks import Mesh, D, ground, rng
from ks import roads as R

SOIL = "#8a7358"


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
    """Worn shortcuts across the grass: parking -> hall door, footway -> stadium gate."""
    if lod >= 2:
        return
    g = lambda xs, ys: ground(xs, ys) + 0.03
    # parking by the hall (6327.6,-205.9) to the hall entrance, bending round the shed
    m.ribbon("soil", [(6326.0, -207.5), (6333.0, -207.0), (6341.0, -205.0), (6347.5, -203.5)], 1.6, g, color=SOIL)
    # from the futsal pitch to the track side, where the grass is always eaten away
    m.ribbon("soil", [(6317.0, -224.0), (6312.0, -232.0), (6308.0, -243.0), (6309.0, -255.0)], 1.4, g, color=SOIL)
    # hall -> sports-hall car park
    m.ribbon("soil", [(6352.0, -212.0), (6349.0, -216.0), (6342.0, -222.0), (6335.0, -228.0)], 1.4, g, color=SOIL)


def place(cell):
    r = rng(cell, "details")

    # benches: two by each futsal pitch facing it, two on the track straight side
    for x, y, a in ((6303.0, -238.0, 0.0), (6338.0, -250.0, 180.0),
                    (6240.0, -352.0, 90.0), (6222.0, -322.0, 0.0),
                    (6345.0, -215.0, 270.0), (6352.0, -222.0, 250.0)):
        q = _free(cell, x, y)
        if q:
            yield "furniture/bench_iron", q[0], q[1], _z(cell, *q), a + r.uniform(-5, 5), 1.0

    # bins by the hall entrance, the futsal pitch and the big parking
    for x, y in ((6346.0, -206.5), (6322.5, -226.0), (6392.0, -272.0), (6247.0, -207.0)):
        q = _free(cell, x, y)
        if q:
            yield "furniture/bin_steel", q[0], q[1], _z(cell, *q), r.uniform(0, 360), 1.0

    # drinking fountain at the hall (mapped: Басейн Академик)
    q = _free(cell, 6349.5, -209.5, )
    if q:
        yield "furniture/drinking_fountain", q[0], q[1], _z(cell, *q), 180.0, 1.0

    # a couple of park lamps where the woods meet the pitches
    for x, y, a in ((6300.0, -262.0, 90), (6262.0, -300.0, 0), (6357.0, -243.0, 180)):
        q = _free(cell, x, y, 1.2)
        if q:
            yield "lights/lamp_park", q[0], q[1], ground(*q), float(a + r.uniform(-6, 6)), 1.0