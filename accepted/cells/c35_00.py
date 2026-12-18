"""c35_00 - zh.k. Diana Bad bl. 45-53 (1970s panel slabs + tower 53).

Cell layer on top of the ground modules: worn dirt desire lines between the
block entrances and the footways, worn patches at the two playgrounds and
inside "Kompleks Pliska", plus the benches / bins / bike racks the OSM data
does not map and the two unmapped playground points. Standalone on purpose:
the small helpers are copied into every cell file (contract)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ------------------------------------------------------------------ helpers
_C = {}


def _sf(cell):
    if cell not in _C:
        _C[cell] = surfaces(cell)
    return _C[cell]


def _uni(cell, classes):
    gs = [g for g in (_sf(cell).get(c) for c in classes) if g is not None and not g.is_empty]
    return shapely.union_all(gs) if gs else shapely.GeometryCollection()


def _split(m, cell, g, mat="soil", hi=.10, lo=.045, color=None, step=2):
    """Drape a flat shape on top of whatever ground class lies under it:
    2 cm above yard/grass patches and aprons, 2 cm above mapped dirt paths,
    never on pavement or carriageway (those are clipped away)."""
    hi_g = g.intersection(_uni(cell, ("yard", "grass", "bare", "industrial", "wood")))
    if hi_g.area > .5:
        m.drape(mat, hi_g, hi, step, color)
    lo_g = g.intersection(_sf(cell).get("path_unpaved", shapely.GeometryCollection()))
    if lo_g.area > .5:
        m.drape(mat, lo_g, lo, step, color)


def worn(m, cell, pts, w=1.6, color=None):
    """A worn desire line: the dirt strip people actually walk."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(cell_box(cell))
    if not g.is_empty:
        _split(m, cell, g, color=color)


def dirt(m, cell, cx, cy, rx, ry, ang=0.0, color=None):
    """One worn courtyard patch: a wavy ellipse of bare soil."""
    r = rng(cx, cy, "dirt")
    n = 10
    ring = []
    for i in range(n):
        a = 2 * math.pi * i / n + r.uniform(-.2, .2)
        k = r.uniform(.75, 1.15)
        u, v = math.cos(a) * rx * k, math.sin(a) * ry * k
        ca, sa = math.cos(ang), math.sin(ang)
        ring.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    g = Polygon(ring).intersection(cell_box(cell))
    if not g.is_empty:
        _split(m, cell, g, color=color)


_CLS = (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
        ("yard", .07), ("grass", .06), ("wood", .06), ("playground", .06),
        ("flowerbed", .06), ("bare", .06), ("industrial", .06), ("path_unpaved", .02))


def cls_z(cell, x, y):
    p = Point(x, y)
    for c, z in _CLS:
        g = _sf(cell).get(c)
        if g is not None and g.contains(p):
            return z
    return 0.0


def spot(cell, x, y):
    """(x, y, z) for a placed object: pushed out of traffic lanes, stood on its ground."""
    if R.in_lane(x, y, .25):
        q = R.push_out(x, y, .55)
        if q is None:
            return None
        x, y = q
    return x, y, float(ground(x, y)) + cls_z(cell, x, y)


# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    r = rng(cell, "worn")
    step = 4 if lod else 2
    # desire lines: block entrance -> footway, through the courtyard grass
    for _item in (
            ((5252, -1498), (5248, -1486), (5240, -1478), (5236, -1474), 1.8),   # bl.46 -> N footway
            ((5296, -1530), (5290, -1520), (5291, -1512), 1.6),                   # bl.50 -> bl.46 gap
            ((5300, -1558), (5298, -1566), (5305, -1560), 1.5),                   # bl.50 -> S footway
            ((5313, -1545), (5320, -1541), (5326, -1536), 1.4),                   # bl.50 -> bl.49
            ((5330, -1517), (5336, -1508), (5340, -1496), 1.8),                   # bl.49 -> footway
            ((5290, -1466), (5284, -1470), (5280, -1472), 1.6),                   # bl.45 -> W footway
            ((5342, -1484), (5348, -1490), (5352, -1492), 1.6),                   # bl.45 -> E footway
            ((5320, -1444), (5324, -1452), (5330, -1462), 2.0),                   # tower 53 -> footway
            ((5350, -1444), (5352, -1452), (5346, -1478), 1.6),                   # tower 53 -> S footway
            ((5370, -1482), (5372, -1490), (5368, -1488), 1.4),                   # shop 38 -> footway
            ((5360, -1560), (5372, -1548), (5384, -1536), 1.6),                   # through Kompleks Pliska
            ((5384, -1536), (5392, -1522), (5390, -1508), 1.4),
    ):
        pts, w = _item[:-1], _item[-1]
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(cell_box(cell))
        if not g.is_empty:
            _split(m, cell, g, step=step, color="#8a7a63" if r.random() < .4 else None)
    # worn patches: playgrounds and the Pliska courtyard
    for cx, cy, rx, ry in ((5205.6, -1472.8, 6.0, 4.5), (5350.5, -1491.1, 6.5, 5.0),
                           (5372, -1524, 9.0, 7.0), (5344, -1560, 7.0, 5.0)):
        dirt(m, cell, cx, cy, rx, ry, r.uniform(0, 3.14), color="#8d7c66" if r.random() < .5 else None)


def place(cell):
    z = lambda x, y: spot(cell, x, y)
    out = []
    # benches facing the path they stand on
    for x, y, rot in ((5246, -1486, 200), (5336, -1508, 160), (5300, -1463, 90),
                      (5327, -1458, 250), (5376, -1546, 300), (5262, -1440, 30)):
        q = z(x, y)
        if q:
            out.append(("furniture/bench", q[0], q[1], q[2], rot, 1.0))
    # bins at the entrances
    for x, y in ((5252, -1499), (5330, -1514), (5348, -1490), (5298, -1559), (5362, -1550)):
        q = z(x, y)
        if q:
            out.append(("furniture/bin_steel", q[0], q[1], q[2], 0, 1.0))
    # bike racks by the two big slabs
    for x, y, rot in ((5240, -1501, 90), (5356, -1519, 0), (5300, -1576, 90)):
        q = z(x, y)
        if q:
            out.append(("furniture/bike_rack", q[0], q[1], q[2], rot, 1.0))
    # the two playground points that have no leisure=playground record:
    # a full set at the bigger one, a small one at the other
    for x, y, items in ((5350.5, -1491.1, ("swing", "slide", "climbing_frame", "seesaw")),
                        (5205.6, -1472.8, ("swing", "slide"))):
        rr = rng(x, y, "play")
        for i, nm in enumerate(items):
            a = 2 * math.pi * i / len(items) + rr.uniform(-.3, .3)
            q = z(x + math.cos(a) * 3.2, y + math.sin(a) * 3.2)
            if q:
                out.append(("furniture/" + nm, q[0], q[1], q[2], rr.uniform(0, 360), 1.0))
    return out