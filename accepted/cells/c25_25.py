"""c25_25: the service-yard block south-west of the depot: a low row of small shops
(КАФЕ, ХЛЕБАРИЦА, ЦВЕТЯ...) on the service road, long warehouses behind, rail switches in the
corner. Cell details: worn dirt paths from the shop row into the yard and towards the shops
at the end, gravel spread around the rail switches, bins / bench / bike rack for the shop row.
Standalone on purpose: no imports from other gen/cells files."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, cell_box

PATH_W = .7           # worn track, half-width
GRAVEL_R = (2.5, 5.0)   # gravel spread around a rail switch

def _clip(g, bx):
    q = g.intersection(bx)
    return q if not q.is_empty else None

def _worn(m, pts, rr, dz=.03):
    parts = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        n = max(2, int(math.dist(a, b) / 3))
        wob = [(a[0] + (b[0] - a[0]) * f + rr.uniform(-.3, .3),
                a[1] + (b[1] - a[1]) * f + rr.uniform(-.3, .3)) for f in
               [j / n for j in range(n + 1)]]
        parts.append(LineString(wob).buffer(PATH_W * rr.uniform(.7, 1.25), resolution=4))
    g = shapely.union_all(parts)
    if m: m.drape("gravel", g, .07, 2.0, "#ccc9c0")

def _gravel(m, x, y, rr, bx):
    """Gravel spilled around a rail switch: one big blob plus a few satellites."""
    parts = [Point(x, y).buffer(rr.uniform(*GRAVEL_R), resolution=8)]
    for _ in range(rr.randrange(2, 5)):
        a = rr.uniform(0, 360); d = rr.uniform(3, 7)
        parts.append(Point(x + d * math.cos(math.radians(a)), y + d * math.sin(math.radians(a)))
                     .buffer(rr.uniform(.8, 2.2), resolution=6))
    g = _clip(shapely.union_all(parts), bx)
    if g: m.drape("gravel", g, .03, 2.0, "#d3ccbe")

def build(cell, m, lod):
    bx = cell_box(cell)
    rr = rng(cell, "detail")
    if lod > 1: return
    # worn paths: along the shop row, then north towards the far shops and the yard
    _worn(m, [(3212, 3482), (3224, 3480), (3236, 3479), (3246, 3477)], rr)
    _worn(m, [(3222, 3482), (3221, 3500), (3220, 3518), (3221, 3530)], rr)
    if lod == 0:
        _worn(m, [(3246, 3477), (3252, 3486), (3255, 3496)], rr)
        # gravel spread around the two rail switches in this cell
        _gravel(m, 3304, 3581, rr, bx)
        _gravel(m, 3383, 3550, rr, bx)
        # oil / damp stains on the service apron by the warehouse doors
        for x, y in ((3230, 3540), (3252, 3556), (3215, 3458), (3260, 3462)):
            g = _clip(Point(x, y).buffer(rr.uniform(.6, 1.5), resolution=6), bx)
            if g: m.drape("asphalt_old", g, .035, 2.0, "#514d46")

def place(cell):
    z = lambda x, y: float(ground(x, y)) + .02
    # the shop row's little forecourt: bench for the cafe, bin, bike rack, dumped bags
    yield "furniture/bench", 3234.0, 3472.3, z(3234.0, 3472.3), 268, 1.0
    yield "furniture/bin_steel", 3237.6, 3471.8, z(3237.6, 3471.8), 0, 1.0
    yield "furniture/bike_rack", 3242.0, 3471.2, z(3242.0, 3471.2), 95, 1.0
    yield "furniture/trashbag", 3230.2, 3473.6, z(3230.2, 3473.6), 0, .9
    yield "furniture/trashbag", 3244.8, 3470.2, z(3244.8, 3470.2), 0, 1.0
    # bins by the big shops at the end of the row
    yield "furniture/bin_steel", 3202.6, 3557.2, z(3202.6, 3557.2), 0, 1.0
    yield "furniture/bench", 3198.0, 3558.0, z(3198.0, 3558.0), 195, .95