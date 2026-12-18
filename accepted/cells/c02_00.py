"""Cell c02_00 - Buxton North: worn soil paths through the school frontage and the
green between the blocks, flowerbeds at a few house doors, a garage court with
clotheslines and tyre planters, and the school yard furniture (playground, benches).

Everything here is small and quiet: the map data already has the roads, the school,
the pitches and the garden fences; this module only adds what people leave behind.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, cell_box
from ks import roads as R

CELL = "c02_00"
PATH_DZ = .09               # worn soil sits just above the grass
FLOWERS = ["#8a4a44", "#9a7a3a", "#b8b0a0", "#6a5a78", "#9a5a3a", "#8a3a50", "#9a8a44"]
CLOTH = ["#b8b4a8", "#8a9aa8", "#a86a5a", "#c8c0b0"]

# ---------------------------------------------------------------- helpers

_L = _H = None

def lanes():
    """Traffic lanes of the roads around this cell (same buffers as ks check)."""
    global _L
    if _L is None:
        near = cell_box(CELL).buffer(30)
        gs = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
              for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
        _L = shapely.union_all(gs) if gs else shapely.Point(1e7, 1e7)
    return _L

def houses():
    global _H
    if _H is None:
        near = cell_box(CELL).buffer(30)
        _H = shapely.union_all([shapely.Polygon(b["ring"]).buffer(-.3)
                                for b in D.buildings if shapely.Polygon(b["ring"]).intersects(near)])
    return _H

def ok(x, y, pad=.6):
    """True where small things may stand: out of the lanes and out of the buildings."""
    p = Point(x, y)
    return (not lanes().buffer(pad).intersects(p)) and (not houses().contains(p))

def circle(x, y, r, n=12):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]

def dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)

def clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump (as in ground/areas)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)

def worn(m, name, pts, width, lod):
    """A worn soil path along a polyline, cut where a road runs over it.
    The line wanders a little so the edges are not machine-straight."""
    r = rng(CELL, name)
    line = LineString(pts)
    n = max(2, int(line.length / 4.5))
    s = [line.interpolate(t, normalized=True) for t in [k / (n - 1) for k in range(n)]]
    out = []
    for k, p in enumerate(s):
        if k in (0, n - 1): out.append((p.x, p.y)); continue
        q0, q1 = s[k - 1], s[k + 1]
        ux, uy = q1.x - q0.x, q1.y - q0.y; L = math.hypot(ux, uy) or 1
        w = r.uniform(-.55, .55)
        out.append((p.x - uy / L * w, p.y + ux / L * w))
    g = LineString(out).buffer(width / 2, cap_style=1, join_style=2).difference(lanes().buffer(.35))
    step = 2 if not lod else 8
    for p in shapely.get_parts(g):
        if p.geom_type == "Polygon" and p.area > 1.5:
            m.drape("soil", p, PATH_DZ, step)

# worn paths: door of the school -> zebra on the Suvorov stub, door -> the courts,
# and the green track from the north pavement along the pitches
PATHS = [
    ("school_main", [(-1352, -1498.5), (-1355, -1512), (-1357, -1528), (-1357.5, -1543),
                     (-1355.5, -1553), (-1353.5, -1557.5)], 1.25),
    ("school_courts", [(-1362, -1494), (-1366, -1484), (-1372, -1472), (-1376, -1462)], 1.0),
    ("north_green", [(-1334, -1404), (-1340, -1416), (-1348, -1426), (-1356, -1433), (-1362, -1437)], 1.1),
    ("school_east", [(-1337, -1492), (-1329, -1496), (-1322, -1501), (-1316, -1508)], 1.0),
]

def flowerbed(m, x, y, w, h, ang, r):
    """A small tended bed beside a house door: soil patch and flower clumps."""
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    if not all(ok(px, py, .3) for px, py in ring): return
    m.drape("soil", shapely.Polygon(ring), .09, 2)
    z = ground(x, y) + .09
    for _ in range(r.randint(8, 14)):
        u, v = r.uniform(-w / 2 + .15, w / 2 - .15), r.uniform(-h / 2 + .1, h / 2 - .1)
        clump(m, x + u * ca - v * sa, y + u * sa + v * ca, z, r.uniform(.28, .45), r.uniform(.14, .26), r.choice(FLOWERS))

def door_bed(m, bid, side, r):
    """A flowerbed 2-4 m along the street face from the door of a house."""
    b = D.by_id[bid]; e = b.main_edge(); ring = b["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    L = e["len"]; ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    t = .5 + side * r.uniform(.2, .32)
    nx, ny = e["normal"]
    flowerbed(m, p[0] + ux * L * t + nx * 1.4, p[1] + uy * L * t + ny * 1.4,
              1.5, .8, math.atan2(uy, ux), r)

def tyre_planter(m, x, y, r):
    """A car tyre filled with soil and flowers, the classic of the garage courts."""
    if not ok(x, y, .4): return
    z = ground(x, y)
    m.prism("rubber", circle(x, y, .40), z - .02, z + .26, holes=[circle(x, y, .24)], color="#43403c")
    m.polygon("soil", circle(x, y, .24), z + .21, (), None)
    for _ in range(4):
        a, d = r.uniform(0, 2 * math.pi), r.uniform(0, .15)
        clump(m, x + d * math.cos(a), y + d * math.sin(a), z + .21, r.uniform(.4, .6), r.uniform(.2, .3), r.choice(FLOWERS))

def clothesline(m, p, q, n_cloth, r):
    """Two steel posts with a sagging wire and a few hanging cloths."""
    if not all(ok(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, .4)
               for t in (0, .25, .5, .75, 1)): return
    zp, zq = ground(*p), ground(*q)
    for (x, y), zg in ((p, zp), (q, zq)):
        m.tube("metal_dark", [(x, y, zg - .05), (x, y, zg + 2.2)], .035, 6, color="#63625e")
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (zp + zq) / 2 + 2.12)
    m.tube("metal_dark", [(p[0], p[1], zp + 2.15), mid, (q[0], q[1], zq + 2.15)], .008, 4, color="#63625e")
    for k in range(n_cloth):
        t = (k + 1) / (n_cloth + 1)
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        z = zp + (zq - zp) * t + 2.15 - .22 * math.sin(math.pi * t) * .9
        wdt, hgt, ang = r.uniform(.6, .9), r.uniform(.8, 1.1), r.uniform(-.25, .25)
        ca, sa = math.cos(ang), math.sin(ang)
        dbl(m, "fabric", (x - ca * wdt / 2, y - sa * wdt / 2, z), (x + ca * wdt / 2, y + sa * wdt / 2, z),
            (x + ca * wdt / 2, y + sa * wdt / 2, z - hgt), (x - ca * wdt / 2, y - sa * wdt / 2, z - hgt), r.choice(CLOTH))

# ---------------------------------------------------------------- build

def build(cell, m, lod):
    for name, pts, w in PATHS:
        worn(m, name, pts, w, lod)
    if lod: return
    r = rng(cell)
    # worn apron at the school door and by the courts gate
    for x, y, rr in ((-1351.5, -1499.5, 1.8), (-1363, -1493, 1.4), (-1345.5, -1424.5, 1.5)):
        g = Point(x, y).buffer(rr).difference(lanes().buffer(.35))
        if not g.is_empty: m.drape("soil", g, .09, 2)
    # flowerbeds beside four house doors (beside, never in front of, the door)
    for i, (bid, side) in enumerate((("w313020536", 1), ("w313252107", -1),
                                     ("w313004201", 1), ("w313430977", -1))):
        door_bed(m, bid, side, rng(cell, f"bed{i}"))
    # garage court: tyres, a clothesline, a bench-sized clearing
    g = Point(-1323.2, -1580).buffer(7).difference(lanes().buffer(.3)).difference(houses())
    if not g.is_empty: m.drape("soil", g, .09, 4)
    for x, y in ((-1320, -1587.2), (-1326.2, -1575.8), (-1319.6, -1575.6)):
        tyre_planter(m, x, y, rng(cell, f"tyre{x}"))
    clothesline(m, (-1327.4, -1577), (-1319.4, -1577.4), 3, rng(cell, "line1"))
    clothesline(m, (-1327.8, -1584.8), (-1327.2, -1578.6), 2, rng(cell, "line2"))
    # school yard: a gravel pad for the play equipment (placed as props)
    pad = Point(-1371, -1529).buffer(6.5, resolution=3)
    pad = pad.difference(lanes().buffer(.3)).difference(houses())
    if not pad.is_empty: m.drape("gravel", pad, .09, 4, "#b9b4ac")

# ---------------------------------------------------------------- place

def place(cell):
    def z(x, y, extra=.0): return ground(x, y) + extra
    # playground on the sand pad of the school yard
    for name, x, y, rot in (("swing", -1374, -1527.5, 90), ("slide", -1368, -1530.5, 200),
                            ("climbing_frame", -1370.5, -1524.5, 15), ("seesaw", -1375.5, -1532.5, 40)):
        if ok(x, y, .8): yield "furniture/" + name, x, y, z(x, y, .09), rot, 1.0
    # benches along the paths and by the school door
    for name, x, y, rot in (("furniture/bench", -1359.5, -1537, 0),
                            ("furniture/bench", -1364.5, -1435.5, 270),
                            ("furniture/bench", -1342.5, -1414.5, 135),
                            ("furniture/bench", -1321, -1587.6, 0),
                            ("furniture/bench_iron", -1347.5, -1501.5, 90),
                            ("furniture/bench_iron", -1356, -1503, 20)):
        if ok(x, y, .6): yield name, x, y, z(x, y), rot, 1.0
    # picnic tables by the courts and the pad
    for x, y, rot in ((-1366, -1534.5, 20), (-1379, -1522, 100)):
        if ok(x, y, .8): yield "furniture/picnic_table", x, y, z(x, y), rot, 1.0
    # bike racks at the school door and by the second pitch
    for x, y, rot in ((-1350, -1501, 90), (-1373.5, -1466, 0)):
        if ok(x, y, .6): yield "furniture/bike_rack", x, y, z(x, y), rot, 1.0
    # bins near the door, the pad and the garage court
    for x, y in ((-1349, -1502.5), (-1365, -1526.5), (-1319.6, -1586.8)):
        if ok(x, y, .5): yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0
    # bollards: guard the school-door path edges, close the parking entrance
    for x, y in ((-1357, -1501.5), (-1354.5, -1501.8), (-1349, -1503.5), (-1346.5, -1503),
                 (-1206, -1570.8), (-1208.5, -1573)):
        if ok(x, y, .4): yield "furniture/bollard", x, y, z(x, y), 0, 1.0