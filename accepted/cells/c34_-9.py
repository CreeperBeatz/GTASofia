"""c34_-9: the park south of the estate - the chapel of SS. Cyril and Methodius,
the footways from the service road, and the worn dirt paths people actually take
across the grass: from the footway ends to the chapel door and on to the car parks.
Benches and a litter bin where the path meets the chapel, an info board by the door.

Everything is placed from the real surfaces: paths only on wood/grass/yard clear of
traffic, props only on free ground, heights from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_PAVE = ("pavement", "path_paved", "path_unpaved", "parking", "industrial", "markings")

# worn paths: from the end of a mapped footway towards the chapel / across the park
PATHS = [
    [(5072.19, -3368.82), (5076.5, -3369.6), (5078.0, -3370.2)],          # footway end -> chapel door
    [(5058.61, -3346.01), (5066.0, -3352.0), (5073.0, -3360.0), (5078.5, -3366.5)],   # NW footway end -> chapel
    [(5109.64, -3351.43), (5098.0, -3356.0), (5088.0, -3362.0), (5082.0, -3367.0)],   # N footway end -> chapel
    [(5078.5, -3366.5), (5086.0, -3374.0), (5096.0, -3382.0)],            # on through the park to the SE
    [(5104.0, -3422.1), (5104.5, -3395.0), (5103.0, -3372.0), (5096.0, -3382.0)],     # south footway -> mid park
]


def _site(cell):
    """surfaces + the polygon worn paths may run on (yard/grass/bare/wood minus roads and buildings)."""
    sf = surfaces(cell)

    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    free = U(("yard", "grass", "bare", "wood", "playground")).difference(U(_BLOCK + _PAVE)).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    return None


def _ok(free, x0, y0, x1, y1, step=.6):
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(2, math.ceil(L / step))
    return all(free.contains(Point(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)) for i in range(n + 1))


def _trim(free, x0, y0, x1, y1):
    """the segment if it stays on free ground, else a shorter centred piece, else None"""
    if _ok(free, x0, y0, x1, y1):
        return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if _ok(free, x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def build(cell, m, lod):
    if lod > 0:
        return
    sf, free = _site(cell)
    for pts in PATHS:
        r = rng(cell, "parkpath")
        for a, b in zip(pts, pts[1:]):
            s = _trim(free, a[0], a[1], b[0], b[1])
            if not s:
                continue
            line = LineString([(s[0], s[1]), (s[2], s[3])]).buffer(r.uniform(.7, .95), cap_style=2).intersection(free)
            if line.is_empty or line.area < 1.0:
                continue
            mat = r.choice(("gravel", "soil"))
            # cool tints pull the rust out of the soil texture, as the ground module uses them
            m.drape(mat, line, .10, 2.0, ("#acc4d8", "#a0b8cc", "#94aac0")[r.randrange(3)] if mat == "soil" else None)


def place(cell):
    sf, free = _site(cell)
    z = lambda x, y: ground(x, y) + (.13 if _cls(sf, x, y) in ("pavement", "path_paved") else .06)
    r = rng(cell, "parkprops")
    spots = [                                            # bench by the chapel door, on the path bend
        ("furniture/bench_iron", 5074.6, -3366.2, 105),
        ("furniture/bench_iron", 5081.5, -3364.5, 60),
        ("furniture/bench_iron", 5060.5, -3348.5, 250),
        ("furniture/bench_iron", 5106.5, -3353.5, 270),
    ]
    for name, x, y, rot in spots:
        if free.contains(Point(x, y)):
            yield name, x, y, z(x, y), rot + r.uniform(-6, 6), r.uniform(.92, 1.05)
    for x, y in ((5075.6, -3367.4), (5061.5, -3349.5), (5105.5, -3352.5)):
        if free.contains(Point(x, y)):
            yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    if free.contains(Point(5082.5, -3368.5)):
        yield "furniture/info_board", 5082.5, -3368.5, z(5082.5, -3368.5), 90, 1.0