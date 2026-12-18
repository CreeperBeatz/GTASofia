"""c16_28 — the courtyards of bl. 211 / 212 (ж.к. Фондови жилища) on Подполк. Калитин
and the tram-depot edge around them.

What the generic modules leave empty here: the worn dirt paths the residents actually
take between the stairwell doors, the pitch and the street; clothes lines in the sunny
back yard; benches and bins by the entrances; a gravel track between the depot sheds.
Nothing stands in a traffic lane, nothing inside a building, everything sits on ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, Wall, ground, rng, surfaces
from ks import roads as R

# ---------------------------------------------------------------- helpers (copied, standalone)

def _cell_box(cell):
    return box(*D.cells[cell]["bounds"])


def _lane(cell, pad=.3):
    """Traffic lanes + tram beds + building footprints near the cell: places my geometry must not stand in."""
    near = _cell_box(cell).buffer(40)
    parts = []
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        g = R.line(r)
        if g.intersects(near):
            parts.append(g.buffer(r["width"] / 2 + pad, cap_style=2))
    for r in D.in_cell("roads", cell):
        if r["kind"].startswith("rail") and len(r["pts"]) > 1:
            parts.append(R.line(r).buffer(r.get("width", 3) / 2 + pad, cap_style=2))
    hs = [b.poly() for b in D.buildings if b.poly().intersects(near)]
    return shapely.union_all(parts + hs) if parts else None


def _keep(g, avoid):
    """Clip a path polygon so it never covers a lane, a rail bed or a building."""
    if avoid is None:
        return g
    return g.difference(avoid)


def _path(m, cell, avoid, pts, w, dz=.10, mat="soil", color=None):
    # keep everything inside the cell (bl. 212 reaches west into the next cell; the
    # continuation is drawn there — clip at bounds+1 so we stay inside the ±2 m rule)
    g = _keep(LineString(pts).buffer(w / 2, cap_style=2, join_style=2), avoid)
    g = g.intersection(_cell_box(cell).buffer(1.0))
    if g.is_empty:
        return
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        if q.area > .5:
            m.drape(mat, q, dz, 4.0, color)


def _ground_pts(g):
    return [(p[0], p[1]) for p in (g.coords if hasattr(g, "coords") else g.exterior.coords)]


def _dz_on(cell, x, y):
    """Height of the surface a prop stands on (pavement .13, lawn .06, bare dirt .02)."""
    try:
        sf = surfaces(cell)
    except Exception:
        return .06
    p = Point(x, y)
    for k, d in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                 ("grass", .06), ("wood", .06), ("pitch", .06), ("playground", .06),
                 ("flowerbed", .06), ("yard", .06), ("bare", .04), ("industrial", .04),
                 ("parking", .0)):
        g = sf.get(k)
        if g is not None and g.contains(p):
            return d
    return .06


def _clothes_line(m, p, q, h=1.7, sag=.22):
    """Two steel poles with one sagging wire between them — the yard dryers of every block."""
    za, zb = ground(*p), ground(*q)
    for (x, y), z in ((p, za), (q, zb)):
        m.tube("metal", [(x, y, z - .05), (x, y, z + h)], .028, sides=5)
    n = 6
    pts = []
    for i in range(n + 1):
        t = i / n
        x = p[0] + (q[0] - p[0]) * t
        y = p[1] + (q[1] - p[1]) * t
        z = za + (zb - za) * t + h - sag * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, .006, sides=4)


# ---------------------------------------------------------------- the cell

def build(cell, m, lod):
    if lod > 0:
        return
    avoid = _lane(cell)
    r = rng(cell, "courtyards")

    # ---- bl. 212: worn path along all seven stairwell doors (they face north-west)
    _path(m, cell, avoid, [(1391, 4056), (1406, 4065), (1421, 4073), (1435, 4082),
                     (1454, 4086), (1468, 4093), (1483, 4102)], 1.8)
    # cross paths from the door path over the back yard towards the street side
    _path(m, cell, avoid, [(1408, 4066), (1416, 4058), (1424, 4052)], 1.4)
    _path(m, cell, avoid, [(1435, 4082), (1446, 4074), (1456, 4066)], 1.4)
    _path(m, cell, avoid, [(1468, 4093), (1480, 4084), (1492, 4078)], 1.4)
    # a shortcut from the door path to the pitch gate
    _path(m, cell, avoid, [(1421, 4073), (1430, 4084), (1440, 4094)], 1.4)

    # ---- bl. 211: from the two doors to the footway end (1486, 4150)
    _path(m, cell, avoid, [(1455, 4162), (1468, 4157), (1484, 4150)], 1.8)
    _path(m, cell, avoid, [(1447, 4177), (1462, 4168), (1483, 4151)], 1.5)
    # worn shortcut across the big lawn towards EKO and the service loop
    _path(m, cell, avoid, [(1455, 4162), (1444, 4152), (1432, 4140), (1424, 4130)], 1.4)

    # ---- EKO: doorstep link from the service loop
    _path(m, cell, avoid, [(1426, 4126), (1421, 4128)], 1.6, mat="gravel")

    # ---- depot edge: gravel between the shed, the garage and the small hut
    _path(m, cell, avoid, [(1516, 4147), (1506, 4160), (1496, 4175), (1488, 4186)], 2.2, mat="gravel")
    _path(m, cell, avoid, [(1533, 4149), (1524, 4152), (1516, 4148)], 1.6, mat="gravel")

    # ---- clothes lines in the sunny back yard of 212 (two, a little crooked)
    for (p, q) in (((1452, 4062), (1464, 4069)), ((1461, 4057), (1473, 4064))):
        _clothes_line(m, p, q, h=1.6 + .2 * r.random())
    # one in the 211 yard
    _clothes_line(m, (1452, 4172), (1461, 4166), h=1.7)


def place(cell):
    avoid = _lane(cell, pad=.4)
    blds = shapely.union_all([b.poly().buffer(.3) for b in D.buildings
                              if b.poly().intersects(_cell_box(cell).buffer(30))])
    shapely.prepare(avoid)
    shapely.prepare(blds)

    def ok(x, y):
        p = Point(x, y)
        return not (avoid.contains(p) or blds.contains(p))

    items = [
        # benches by the stairwells of 212 and 211, facing the doors
        ("furniture/bench_iron", 1417, 4078, 55, 1.0),
        ("furniture/bench", 1451, 4090, 55, 1.0),
        ("furniture/bench_iron", 1458, 4157, 125, 1.0),
        ("furniture/bench", 1449, 4172, 125, 1.0),
        # bins next to the benches
        ("furniture/bin_steel", 1414, 4081, 0, 1.0),
        ("furniture/bin_steel", 1461, 4154, 0, 1.0),
        # waste containers grouped by the depot sheds
        ("furniture/container", 1521, 4140, 20, 1.0),
        ("furniture/container_green", 1526, 4143, 20, 1.0),
    ]
    for name, x, y, rot, k in items:
        if not ok(x, y):
            continue
        yield name, x, y, ground(x, y) + _dz_on(cell, x, y), rot, k