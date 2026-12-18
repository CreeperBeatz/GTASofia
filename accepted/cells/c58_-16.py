"""c58_-16 (Gorublyane centre, Кална река side): street life the generic modules leave empty.

The cell is a low quarter: houses with yards, garage rows, two restaurants on Павел Красов,
a paved footway along the Кална река under big trees. What is added here:
  build: worn dirt paths through the garage yards (kept off carriageways and buildings),
         a clothes line in the garage yard.
  place: benches under the trees on the stream-side promenade, bins at its ends,
         trash bags and a bin by the garages, a picnic table at the east end.
"""
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces
from ks.roads import in_lane

# ---- the promenade: footway along the stream, benches face the water (north) ----
PROM = [(9842, -4693), (9857, -4698), (9890, -4705), (9915, -4707), (9939, -4704)]
BENCHES = [                      # x, y (grass strip north of the footway), rot facing the stream
    (9860, -4697.2, 90), (9875, -4700.3, 90), (9890, -4703.5, 90),
    (9905, -4704.7, 90), (9920, -4705.9, 90), (9926, -4704.5, 95), (9933, -4703.2, 95),
]
BINS = [(9887, -4706.0), (9929, -4706.4)]          # shop side of the footway
PICNIC = (9936, -4701.5)

# ---- worn paths people actually take (garage yards) ----
YARD_PATHS = [
    ([(9820, -4757), (9824, -4766), (9827, -4775), (9828, -4783)], 1.2),
    ([(9827, -4775), (9836, -4774), (9846, -4777)], 1.0),
    ([(9866, -4614), (9876, -4610), (9887, -4607)], 1.1),
]
TRASH = [(9831, -4778), (9834, -4777.5), (9838, -4776)]
BIN_S = (9884, -4609)

_SUR = {}


def _sur(cell):
    if cell not in _SUR:
        _SUR[cell] = surfaces(cell)
    return _SUR[cell]


def _free(x, y, sur):
    """True where it is safe to put furniture: not in a building, not on the road."""
    p = Point(x, y)
    if sur.get("building") and sur["building"].contains(p):
        return False
    if sur.get("carriageway") and sur["carriageway"].contains(p):
        return False
    return not in_lane(x, y)


def _z(x, y, sur, paved=0.13, grass=0.06):
    for c in ("pavement", "path_paved"):
        g = sur.get(c)
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + paved
    return float(ground(x, y)) + grass


def _wear(cell, m, step):
    """Dirt ribbons of the worn paths, clipped off roads and buildings."""
    sur = _sur(cell)
    cut = [sur.get(k) for k in ("carriageway", "pavement", "building", "path_paved") if sur.get(k) is not None]
    for pts, w in YARD_PATHS:
        g = LineString(pts).buffer(w, cap_style=2)
        for c in cut:
            g = g.difference(c)
        if g.is_empty:
            continue
        m.drape("soil", g, 0.09, step)          # above the grass drape (0.06), below the pavement (0.13)


def build(cell, m, lod):
    sur = _sur(cell)
    if lod == 1:
        _wear(cell, m, 4)                      # far: just the dirt ribbons, cheap
        return
    # ---- worn paths through the garage yards ----
    _wear(cell, m, 2)

    # ---- clothes line in the garage yard between the sheds ----
    a = b = None
    for pa, pb in (((9829, -4777), (9835, -4776.5)), ((9831, -4779), (9837, -4778.5)), ((9826, -4773), (9832, -4772.5))):
        if _free(*pa, sur) and _free(*pb, sur):
            a, b = pa, pb
            break
    if a is None:
        return
    za, zb = float(ground(*a)), float(ground(*b))
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.0)], 0.03, 5)
    for v in (1.85, 1.55):
        m.tube("metal", [(a[0], a[1], za + v), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, za + v - 0.12), (b[0], b[1], zb + v)], 0.012, 4)


def place(cell):
    sur = _sur(cell)
    for x, y, rot in BENCHES:
        if _free(x, y, sur):
            yield "furniture/bench", x, y, _z(x, y, sur), rot, 1.0
    for x, y in BINS:
        if _free(x, y, sur):
            yield "furniture/bin_steel", x, y, _z(x, y, sur), 0, 1.0
    x, y = PICNIC
    if _free(x, y, sur):
        yield "furniture/picnic_table", x, y, _z(x, y, sur), 20, 1.0
    rb = rng(cell, "bag")
    for x, y in TRASH:
        if _free(x, y, sur):
            yield "furniture/trashbag", x, y, float(ground(x, y)) + 0.05, rb.randrange(360), 1.0
    x, y = BIN_S
    if _free(x, y, sur):
        yield "furniture/bin_steel", x, y, float(ground(x, y)) + 0.05, 0, 1.0