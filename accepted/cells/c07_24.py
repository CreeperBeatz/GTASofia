"""c07_24 - the panel slabs of Илинден бл. 132/134 and the big 1992 block 129-130 by
бул. Вардар, the metro entrance "3" at the corner, the playground in the yard south of бл. 132.

What the shared modules leave empty: worn paths from the boulevard pavement to the block
entrances and the playground, a paved square round the metro plinth, benches and bins by the
bus stops, clothes lines and young trees in the court between the two slabs.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c07_24"

# ---- sizes (m) -------------------------------------------------------------------
PATH_W = 1.4          # worn dirt path
PATH_DZ = 0.085       # stands above the grass (0.06), below the pavement (0.13)
PLAZA_DZ = 0.13       # paved square, like the pavement landing
LINE_H = 2.1          # clothes-line pole
LINE_L = 7.0          # clothes-line length

_sf = {}


def _area(cell, *keys):
    if cell not in _sf:
        _sf[cell] = surfaces(cell)
    g = [s for s in (_sf[cell].get(k) for k in keys) if s is not None and not s.is_empty]
    return shapely.union_all(g) if g else Polygon()


def _cover(cell, x, y, *keys):
    if cell not in _sf:
        _sf[cell] = surfaces(cell)
    pt = Point(x, y)
    return any(k in _sf[cell] and _sf[cell][k].contains(pt) for k in keys)


def _path(m, cell, pts, allow, width=PATH_W, mat="soil", dz=PATH_DZ, tint=None):
    """A worn path along pts, clipped to the allowed surfaces so it never crosses a road."""
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=1).intersection(allow)
    if g.is_empty or g.area < 4:
        return
    m.drape(mat, g, dz, 2.0, tint)


def _clothesline(m, cell, x, y, ang, L=LINE_L):
    """Two steel poles with three sagging wires - the back-yard lines of the blocks.
    Skipped whole if a pole would land on a building or in a traffic lane."""
    bld = _area(cell, "building")
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    for s in (-1, 1):
        px, py = x + ux * L / 2 * s, y + uy * L / 2 * s
        if bld.contains(Point(px, py)) or RO.in_lane(px, py, 0.3):
            return
    z0 = ground(x, y)
    for s in (-1, 1):
        px, py = x + ux * L / 2 * s, y + uy * L / 2 * s
        z = ground(px, py)
        m.tube("metal_dark", [(px, py, z), (px, py, z0 + LINE_H)], 0.025, 5, caps=True)
    for h in (1.5, 1.75, 2.0):
        pts = []
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            px, py = x + ux * L * (t - .5), y + uy * L * (t - .5)
            pts.append((px, py, ground(px, py) + h - 0.14 * math.sin(math.pi * t)))
        m.tube("metal_dark", pts, 0.006, 4, caps=False)


def _plaza(m, cell, cx, cy, w, h, hole, allow):
    """Paved square round the metro plinth (hole = the plinth footprint, kept clear)."""
    g = sbox(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    if hole is not None:
        g = g.difference(hole)
    g = g.intersection(allow)
    if g.is_empty or g.area < 4:
        return
    m.drape("paving_slab", g, PLAZA_DZ, 2.0)


def build(cell, m, lod):
    if lod >= 1:
        return
    r = rng(cell, "details")
    soft = _area(cell, "grass", "yard")                    # what a footpath may cross
    all_ok = _area(cell, "grass", "yard", "pavement", "path_paved")

    # ---- worn paths people actually take ------------------------------------------------
    # metro entrance "3" at the Вардар corner: west along the grass to the pavement
    _path(m, cell, [(-361.0, 3211.0), (-366.0, 3206.0), (-372.0, 3203.0), (-378.0, 3203.0)], soft)
    # from the boulevard pavement across the yard to the playground
    _path(m, cell, [(-312.0, 3288.0), (-304.0, 3291.0), (-296.0, 3296.0), (-289.0, 3299.0)], soft)
    # playground on to the court between бл. 132 and 134
    _path(m, cell, [(-287.0, 3302.0), (-276.0, 3312.0), (-264.0, 3324.0), (-252.0, 3336.0), (-242.0, 3348.0)], soft)
    # бл. 132 entrance to the boulevard pavement
    _path(m, cell, [(-272.0, 3330.0), (-282.0, 3336.0), (-292.0, 3344.0), (-300.0, 3352.0)], soft)
    # tall block 129-130: from the Viktor Pavlov pavement to its shops
    _path(m, cell, [(-232.0, 3216.0), (-238.0, 3224.0), (-244.0, 3232.0)], soft)

    # ---- paved square round the metro entrance "3" ---------------------------------------
    _plaza(m, cell, -362.0, 3213.0, 9.0, 7.0, sbox(-364.3, 3210.7, -359.7, 3215.3), all_ok)

    # ---- playground yard: worn ring, benches, table ---------------------------------------
    for x, y, ang in [(-283.0, 3305.0, 30), (-291.0, 3296.0, -60)]:
        if _cover(cell, x, y, "grass", "yard") and not RO.in_lane(x, y, 2.0):
            _clothesline(m, cell, x, y, ang, L=5.5)             # lines behind the playground, not on it

    # ---- clothes lines in the court between бл. 132 and 134 -------------------------------
    for x, y, ang in [(-233.0, 3352.0, 25), (-226.0, 3364.0, 25), (-219.0, 3376.0, 25),
                      (-244.0, 3390.0, 60), (-207.0, 3346.0, 60)]:
        if _cover(cell, x, y, "grass", "yard") and not RO.in_lane(x, y, 2.0):
            _clothesline(m, cell, x, y, ang + r.uniform(-8, 8), L=r.uniform(5.5, 8.0))

    # ---- low concrete kerb round a bare yard patch (small guarded garden) ------------------
    for x, y in [(-297.0, 3270.0), (-232.0, 3320.0)]:
        if not (_cover(cell, x, y, "grass", "yard") and not RO.in_lane(x, y, 2.0)):
            continue
        w, h = r.uniform(5, 7), r.uniform(3.5, 5)
        a = r.uniform(-20, 20)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        bld = _area(cell, "building")
        ring = [(x + ca * u * w / 2 - sa * v * h / 2, y + sa * u * w / 2 + ca * v * h / 2)
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if any(bld.contains(Point(*p)) or RO.in_lane(p[0], p[1], 0.3) for p in ring):
            continue
        prof = [(-0.06, -0.1), (0.06, -0.1), (0.06, 0.35), (-0.06, 0.35), (-0.06, -0.1)]
        m.sweep("concrete", prof, ring + ring[:1], closed=True, z=ground, color="#b3ab99")


def place(cell):
    r = rng(cell, "props")
    bld = _area(cell, "building")
    ok = lambda x, y: ((not bld.contains(Point(x, y)))
                       and _cover(cell, x, y, "grass", "yard", "pavement", "path_paved")
                       and not RO.in_lane(x, y, 1.0))

    def bench(x, y, rot):
        if not ok(x, y):
            return
        z = ground(x, y) + (0.13 if _cover(cell, x, y, "pavement") else 0.06)
        yield "furniture/bench_iron" if r.random() < .6 else "furniture/bench", x, y, z, rot + r.uniform(-5, 5), 1.0

    def bin(x, y):
        if not ok(x, y):
            return
        z = ground(x, y) + (0.13 if _cover(cell, x, y, "pavement") else 0.06)
        yield "furniture/bin_steel", x, y, z, r.uniform(0, 360), 1.0

    # metro entrance "3"
    yield from bench(-358.5, 3210.0, 200)
    yield from bin(-365.0, 3209.5)
    # bus stops on Вардар: bins beside the shelters
    yield from bin(-314.0, 3252.0)
    yield from bin(-310.0, 3290.0)
    yield from bench(-309.0, 3286.0, 260)
    # playground: benches and a table at its edge
    yield from bench(-284.0, 3296.0, 300)
    yield from bench(-291.5, 3303.5, 120)
    if ok(-288.0, 3304.5):
        yield "furniture/picnic_table", -288.0, 3304.5, ground(-288.0, 3304.5) + 0.06, 15.0, 1.0
    yield from bin(-285.5, 3303.0)
    # court between the slabs
    yield from bench(-238.0, 3344.0, 200)
    yield from bench(-226.0, 3382.0, 25)
    yield from bin(-236.0, 3380.0)
    # young trees in the bare yards
    for x, y, n, s in [(-295.0, 3280.0, "trees/maple", .55), (-246.0, 3356.0, "trees/lime", .5),
                       (-230.0, 3340.0, "trees/maple", .5), (-215.0, 3390.0, "trees/fruit", .75),
                       (-300.0, 3360.0, "trees/maple", .5), (-250.0, 3260.0, "trees/fruit", .7)]:
        if ok(x, y):
            yield n, x, y, ground(x, y) + 0.06, r.uniform(0, 360), s