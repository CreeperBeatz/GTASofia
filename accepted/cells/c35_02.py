"""c35_02 - Iztok South / Diana Bad edge: 3-fl brick houses with yard clotheslines,
the ribbon-office row with the parking gate, the basketball pitch and the picnic
corner. Cell layer: worn desire lines (doors -> lanes, block -> parking gate,
court approaches), worn courtyard patches, the yard clotheslines with muted
laundry, two parasols over the picnic tables, and the bins / benches / bike rack
the map data misses. Standalone on purpose: helpers are copied into every cell
file (contract)."""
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


# ------------------------------------------------------- clotheslines, parasols
_CLOTH = ("#b9c0c6", "#c9c2b2", "#8fa0ad", "#c4b39a", "#a8b5a0", "#b5a8b0", "#cfc9bc", "#9aa8b5")


def _wire_pts(p0, p1, z, sag, n=9):
    pts = []
    for i in range(n):
        t = i / (n - 1)
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                    z - sag * math.sin(math.pi * t)))
    return pts


def _line(m, p0, p1, z, r, n_cloth=3):
    """One clothesline: two wooden poles, a sagging wire, hanging laundry."""
    for (x, y) in (p0, p1):
        m.tube("wood", [(x, y, z - .05), (x, y, z + 2.3)], .05, 6)
    pts = _wire_pts(p0, p1, z + 2.18, .28)
    m.tube("metal_dark", pts, .012, 4, caps=False)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1.0
    n = len(pts)
    for i in range(n_cloth):
        t = r.uniform(.08, .88)
        j = min(n - 2, max(0, int(t * (n - 1))))
        a, b = pts[j], pts[j + 1]
        w = r.uniform(.7, 1.3) / L * (n - 1)          # width along the wire, in points
        k2 = min(n - 1, j + 1 + int(w))
        if k2 <= j:
            continue
        a, b = pts[j], pts[k2]
        drop = r.uniform(.75, 1.15)
        jx, jy = r.uniform(-.06, .06), r.uniform(-.06, .06)
        m.quad("fabric", a, b, (b[0] + jx, b[1] + jy, b[2] - drop), (a[0] + jx, a[1] + jy, a[2] - drop),
               _CLOTH[r.randrange(len(_CLOTH))])


def _parasol(m, x, y, z, rad, color):
    """Market parasol over a picnic table: pole, small base, conical canopy."""
    m.tube("concrete", [(x, y, z - .02), (x, y, z + .07)], .2, 8)
    m.tube("metal_dark", [(x, y, z), (x, y, z + 2.4)], .035, 6)
    m.revolve("fabric", [(rad, 2.02), (rad * .55, 2.3), (.05, 2.44)], (x, y, z), 10, color, smooth=False)


# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    r = rng(cell, "worn")
    step = 6 if lod else 2
    # desire lines: doors -> lanes, block -> parking gate, court approaches
    for _item in (
            ((5351, -1068), (5356, -1066), 1.5),                       # brick house -> clothesline yard
            ((5357, -1068), (5363, -1066), (5368, -1060), 1.5),        # through the yard
            ((5348, -1037), (5353, -1039), 1.5),                       # house door -> lane
            ((5365, -1090), (5360, -1088), 1.6),                       # block -> bike rack
            ((5366, -1190), (5365, -1178), 1.8),                       # court approach (west of pitch)
            ((5399, -1180), (5396, -1190), 1.6),                       # court approach (east)
            ((5344, -1140), (5338, -1133), (5335.5, -1129.5), 1.6),    # houses -> parking gate
            ((5362, -1134), (5372, -1132), 1.5),                       # along the parking apron
    ):
        pts, w = _item[:-1], _item[-1]
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(cell_box(cell))
        if not g.is_empty:
            _split(m, cell, g, step=step, color="#8a7a63" if r.random() < .4 else None)
    # worn courtyard patches
    for cx, cy, rx, ry in ((5357, -1068, 5.0, 4.0), (5352, -1036, 4.0, 3.0),
                           (5375, -1030, 6.0, 4.0), (5340, -1020, 4.0, 3.0),
                           (5380, -1084, 6.0, 3.0)):
        dirt(m, cell, cx, cy, rx, ry, r.uniform(0, 3.14), color="#8d7c66" if r.random() < .5 else None)
    # yard clotheslines between the brick houses
    rl = rng(cell, "line")
    for (x0, y0, x1, y1, nc) in ((5353, -1068, 5363, -1068, 3),
                                 (5365, -1030, 5390, -1030, 6),
                                 (5350, -1036, 5357, -1036, 2)):
        z = float(ground((x0 + x1) / 2, (y0 + y1) / 2)) + cls_z(cell, (x0 + x1) / 2, (y0 + y1) / 2)
        _line(m, (x0, y0), (x1, y1), z, rl, nc)
    # parasols over the two picnic tables
    for x, y in ((5328, -1106), (5330, -1110)):
        z = float(ground(x, y)) + cls_z(cell, x, y)
        _parasol(m, x, y, z, 1.45, "#a8b0a0" if rl.random() < .5 else "#b0a890")


def place(cell):
    z = lambda x, y: spot(cell, x, y)
    out = []
    # benches: one watching the court, one by the waste container
    for x, y, rot in ((5366, -1180, 0), (5340, -1109, 180)):
        q = z(x, y)
        if q:
            out.append(("furniture/bench", q[0], q[1], q[2], rot, 1.0))
    # bins at the block entrance, the court gate, the office row, the picnic corner
    for x, y in ((5357, -1066), (5366, -1173), (5345, -1112), (5368, -1108)):
        q = z(x, y)
        if q:
            out.append(("furniture/bin_steel", q[0], q[1], q[2], 0, 1.0))
    # picnic tables under the parasols
    for x, y in ((5328, -1106), (5330, -1110)):
        q = z(x, y)
        if q:
            out.append(("furniture/picnic_table", q[0], q[1], q[2], rng(x, y, "picnic").uniform(0, 180), 1.0))
    # bike rack by the block entrance
    q = z(5362, -1092)
    if q:
        out.append(("furniture/bike_rack", q[0], q[1], q[2], 0, 1.0))
    return out