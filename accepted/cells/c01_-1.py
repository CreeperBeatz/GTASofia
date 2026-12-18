"""c01_-1 — Buxton South: 1993 blocks 136/136А/136Б/136В/137, the 5-floor street row on
Симеон Радев, old 1930-60s houses, garages and sheds.

Hand details (lod 0 only):
- worn dirt paths across the yards: service road -> block entrances, around бл. 136,
  between the street row and the old houses; clipped so they never cross a building,
  a carriageway or the pavement
- two clothes lines in the courtyards (poles, sagging wire, a few faded sheets)
- concrete pads under the waste-container groups
place(): benches, bins, containers, trash bags, bike rack, hydrant, postbox — every
spot checked against surfaces, traffic lanes and the placed trees/lights/vehicles.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon

from ks import D, surfaces, ground, cell_box, rng
from ks import roads as R

CELL = "c01_-1"

# ---- worn paths: polyline + width (m); clipped to yard+grass before draping --------
_PATHS = [
    ((-1545, -1744), (-1551, -1757), (-1556, -1768), (-1560, -1775), 1.8),   # service road -> 136Б/136В yard
    ((-1556, -1768), (-1565, -1771), (-1572, -1774), 1.4),                    # branch to 136Б
    ((-1587, -1749), (-1590, -1756), (-1592, -1762), 1.6),                    # service road -> 136А
    ((-1594, -1698), (-1586, -1694), (-1578, -1690), 1.5),                    # past бл. 136
    ((-1573, -1613), (-1570, -1620), (-1567, -1626), 1.5),                    # Кота 1050
    ((-1510, -1644), (-1514, -1636), (-1518, -1629), 1.4),                    # between the street row
    ((-1535, -1617), (-1529, -1611), (-1525, -1606), 1.3),                    # NW corner yards
    ((-1521, -1701), (-1526, -1706), (-1530, -1711), 1.4),                    # panel block gap
]

# ---- clothes lines: (pole A, pole B, wire height, sag) ------------------------------
_LINES = [
    ((-1466.0, -1664.0), (-1461.0, -1667.0), 2.0, 0.22),
    ((-1531.5, -1706.0), (-1526.0, -1709.5), 2.0, 0.22),
]

# ---- concrete pads: (x, y, size x, size y, rot) ------------------------------------
_PADS = [
    (-1534.0, -1706.0, 3.6, 2.4, 30.0),      # container group, panel-block yard
    (-1585.5, -1752.0, 2.8, 2.2, 0.0),       # bins by the 136А path
]

_CLOTH = ["#b9b4a6", "#a8b0b4", "#c2b49a", "#98a2a8"]


def _open(cell):
    """yard + grass: where a worn path or a pad may lie"""
    sf = surfaces(cell)
    g = None
    for k in ("yard", "grass"):
        if k in sf:
            g = sf[k] if g is None else g.union(sf[k])
    return shapely.make_valid(g) if g is not None else None


def _drape_clipped(m, mat, g, open_g, dz, step=2.0):
    if open_g is None or g.is_empty:
        return
    q = g.intersection(open_g)
    if q.is_empty or q.area < 0.4:
        return
    m.drape(mat, q, dz, step)


def build(cell, m, lod):
    if lod > 0:
        return
    box = cell_box(cell)
    op = _open(cell)

    for path in _PATHS:
        pts, w = path[:-1], path[-1]
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(box)
        _drape_clipped(m, "soil", g, op, 0.075)

    for x, y, sx, sy, rot in _PADS:
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        ring = [(x + u * sx / 2 * c - v * sy / 2 * s, y + u * sx / 2 * s + v * sy / 2 * c)
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        g = Polygon(ring).intersection(box)
        _drape_clipped(m, "concrete", g, op, 0.08)

    # clothes lines
    r = rng(cell, "clothes")
    for (ax, ay), (bx, by), h, sag in _LINES:
        za = ground(ax, ay) + 0.06
        zb = ground(bx, by) + 0.06
        for px, py, pz in ((ax, ay, za), (bx, by, zb)):
            m.tube("metal_dark", [(px, py, pz), (px, py, pz + h)], 0.035, 5)
        pts = []
        for i in range(7):
            t = i / 6
            pts.append((ax + (bx - ax) * t, ay + (by - ay) * t,
                        za + (zb - za) * t + h - sag * 4 * t * (1 - t)))
        m.tube("metal_dark", pts, 0.008, 4, caps=False)
        for t in (0.3, 0.52, 0.74):
            if r.random() < 0.25:
                continue
            x = ax + (bx - ax) * t; y = ay + (by - ay) * t
            z = za + (zb - za) * t + h - sag * 4 * t * (1 - t)
            dx, dy = bx - ax, by - ay
            n = math.hypot(dx, dy) or 1
            ux, uy = dx / n * 0.30, dy / n * 0.30            # half width along the wire
            drop = 0.62 + r.random() * 0.25
            col = _CLOTH[r.randrange(len(_CLOTH))]
            m.quad("fabric", (x - ux, y - uy, z), (x + ux, y + uy, z),
                   (x + ux, y + uy, z - drop), (x - ux, y - uy, z - drop), color=col)


# ---- props ---------------------------------------------------------------------------
# (name, x, y, surface, rot, scale) — z from the surface top; checked against
# buildings, lanes and the trees/lights/vehicles that are already placed.
_PLACE = [
    ("bench",          -1560.0, -1685.0, "yard",     90.0, 1.0),    # east of бл. 136
    ("bench",          -1466.0, -1660.0, "yard",    225.0, 1.0),    # old-houses yard, facing the line
    ("bench",          -1494.0, -1686.0, "pavement", 180.0, 1.0),   # pavement by the panel block
    ("bench",          -1550.0, -1775.0, "yard",    135.0, 1.0),    # south of 136В
    ("bin_steel",      -1585.0, -1753.0, "yard",     0.0, 1.0),
    ("bin_steel",      -1516.0, -1632.0, "yard",     0.0, 1.0),     # by the street row
    ("bin_steel",      -1419.0, -1693.0, "yard",   180.0, 1.0),     # Суворов 78Б wall
    ("bin_steel",      -1447.0, -1662.0, "yard",   270.0, 1.0),
    ("bin_steel",      -1486.0, -1630.0, "pavement", 0.0, 1.0),
    ("container",      -1534.0, -1706.0, "yard",     30.0, 1.0),    # on the pad
    ("container_green", -1586.0, -1750.5, "yard",   90.0, 1.0),
    ("trashbag",       -1532.6, -1704.2, "yard",     0.0, 1.0),
    ("trashbag",       -1535.8, -1708.0, "grass",    120.0, 1.0),
    ("trashbag",       -1584.6, -1750.8, "yard",      0.0, 1.0),
    ("bike_rack",      -1465.0, -1712.0, "grass",    0.0, 1.0),     # panel-block entrance side
    ("hydrant",        -1492.0, -1680.0, "yard",     0.0, 1.0),
    ("postbox",        -1488.0, -1638.0, "pavement", 90.0, 1.0),    # by the street row
]

_DZ = {"pavement": 0.13, "path_paved": 0.13, "yard": 0.06, "grass": 0.06,
       "path_unpaved": 0.02, "parking": 0.0}


def place(cell):
    sf = surfaces(cell)
    taken = [(p["x"], p["y"]) for p in D.points.get("tree", ()) if p["cell"] == cell]
    taken += [(p["x"], p["y"]) for p in D.points.get("light_pole", ()) if p["cell"] == cell]
    for name, x, y, surf, rot, sc in _PLACE:
        pt = Point(x, y)
        g = sf.get(surf)
        if g is None or not shapely.covers(g, pt):          # must really stand on that surface
            continue
        if R.in_lane(x, y, 0.3):
            continue
        if any((px - x) ** 2 + (py - y) ** 2 < 4.0 for px, py in taken):
            continue
        yield "furniture/" + name, x, y, ground(x, y) + _DZ.get(surf, 0.0), rot, sc