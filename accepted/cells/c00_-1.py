"""Hand-made details of cell c00_-1 (Buxton South / Бъкстон - юг).

The cell's one landmark is the little traffic-island park (w659267743) wedged
between Narodен pecets and Kupenite: bare grass and a fountain prop so far.
Here it gets what a Sofia pocket park has: a paved plaza around the fountain,
paths to both street ends and the western tip, three kerbed flowerbeds, and -
from place() - benches facing the fountain, two bins and bollards along the
kerb lines where cars could enter the grass.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.affinity import rotate, scale, translate
from ks import D, ground, rng, surfaces
from ks import roads as RO

PARK_ID = "w659267743"
FOUNTAIN = (-1685.8, -1700.8)              # the fountain point of props/furniture
PLAZA_R = 4.3
PATH_DZ, SOIL_DZ = .13, .10                # pavement level; soil a touch above the grass (.06)
BED_R, BED_D = 6.8, (1.05, 2.4)            # flowerbed distance from the fountain, (short, long) semi-axes
FLOWERS = ["#a84a55", "#c07038", "#b08a3a", "#7d4a68", "#b5484a", "#c2a04a"]


def _park():
    for a in D.areas:
        if a.get("id") == PARK_ID and a.get("ring"):
            return shapely.Polygon([(p[0], p[1]) for p in a["ring"]])
    return None


def _dbl(m, mat, A, B, C, Dd, color):
    """Double-sided quad, as ground/areas.dbl."""
    m.tri(mat, [A, B, C, A, C, Dd, C, B, A, Dd, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump (as in ground/areas)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        _dbl(m, "plastic", (x - ca, y - sa, z), (x + ca, y + sa, z), (x + ca, y + sa, z + h), (x - ca, y - sa, z + h), color)


def _bed(m, g, r, lod):
    m.drape("soil", g, SOIL_DZ, 2)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .18), (-.06, .18)], list(g.exterior.coords),
            closed=True, z=lambda xs, ys: ground(xs, ys) + SOIL_DZ, caps=False)
    if lod: return
    inner = g.buffer(-.2)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(max(6, min(30, int(g.area / 3)))):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)): break
        else: continue
        _clump(m, cx, cy, ground(cx, cy) + SOIL_DZ, r.uniform(.5, .85), r.uniform(.22, .38), r.choice(FLOWERS))


def build(cell, m, lod):
    if lod >= 2: return
    park = _park()
    if park is None or park.is_empty: return
    r = rng(cell, "park")
    S = surfaces(cell)
    hard = S.get("pavement")                       # never drape over the existing pavement
    f = Point(*FOUNTAIN)

    plaza = f.buffer(PLAZA_R, 24).intersection(park)
    if hard is not None: plaza = plaza.difference(hard)
    m.drape("paving_slab", plaza, PATH_DZ, 2)

    # paths: plaza -> north-east street corner, -> the existing pavement strip, -> the west tip
    tips = [(-1675.6, -1693.6), (-1689.6, -1706.6), (-1697.6, -1703.4)]
    paths = shapely.union_all([LineString([FOUNTAIN, t]).buffer(1.15, 8) for t in tips])
    paths = paths.intersection(park.buffer(-.35))
    if hard is not None: paths = paths.difference(hard)
    paths = paths.difference(plaza)
    m.drape("paving", paths, PATH_DZ, 2)

    # three flowerbeds on the grass around the plaza
    for deg in (95, 200, 340):
        a = math.radians(deg)
        cx, cy = FOUNTAIN[0] + BED_R * math.cos(a), FOUNTAIN[1] + BED_R * math.sin(a)
        g = rotate(scale(Point(0, 0).buffer(BED_D[1], 16), 1, BED_D[0] / BED_D[1], origin=(0, 0)),
                   deg - 90, origin=(0, 0))
        g = translate(g, cx, cy)
        g = g.intersection(park.buffer(-1.4))
        if hard is not None: g = g.difference(hard.buffer(.4))
        g = g.intersection(park)
        if g.is_empty or g.area < 5: continue
        _bed(m, g if g.geom_type == "Polygon" else max(shapely.get_parts(g), key=lambda p: p.area), r, lod)


def place(cell):
    """Benches facing the fountain, bins at the plaza rim, bollards along the kerb."""
    park = _park()
    if park is None or park.is_empty: return
    r = rng(cell, "park_furniture")
    f = Point(*FOUNTAIN)

    for deg in (20, 150, 260):                        # benches, fronts to the fountain
        a = math.radians(deg)
        x, y = FOUNTAIN[0] + 3.3 * math.cos(a), FOUNTAIN[1] + 3.3 * math.sin(a)
        yield "furniture/bench_iron", x, y, ground(x, y) + .13, (deg + 180) % 360, 1.0
    for deg, kind in ((90, "furniture/bin_steel"), (45, "furniture/bin_steel")):
        a = math.radians(deg)
        x, y = FOUNTAIN[0] + 3.9 * math.cos(a), FOUNTAIN[1] + 3.9 * math.sin(a)
        yield kind, x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0

    # bollards on a line 1.2 m inside the park edge, gaps where the paths come out
    inner = park.buffer(-1.2)
    ring = inner.exterior
    exits = [LineString([FOUNTAIN, t]) for t in ((-1675.6, -1693.6), (-1689.6, -1706.6), (-1697.6, -1703.4))]
    n = max(6, int(ring.length / 3.4))
    for i in range(n):
        p = ring.interpolate((i + .5) / n, normalized=True)
        x, y = p.x, p.y
        if any(e.distance(p) < 2.2 for e in exits): continue
        if RO.in_lane(x, y, .25): continue
        yield "furniture/bollard", x, y, ground(x, y), r.uniform(0, 360), 1.0