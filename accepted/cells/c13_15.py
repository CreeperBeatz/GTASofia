"""c13_15: the west end of the Serdika industrial ravine - small workshops, a food factory
(Вимакс клима), Балкан САСТ, an admin block, dirt tracks and a long fence above the scrub slope.
Ground detail: gravel aprons around the workshops, worn soil tracks, oil stains,
company name boards; props: lamps, containers, bins, parked work vans, shrubs by the fence."""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from ks import D, Wall, ground, rng, cell_box
from signs import sign_uv

CELL = "c13_15"
DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service road busway motorway_link trunk_link primary_link secondary_link tertiary_link".split())

# service roads and tracks from the map data (x, y), for worn ground and lamp rows
R1 = [(902, 1581), (871, 1559), (871, 1554), (877, 1547), (871, 1543), (870, 1540),
      (890, 1511), (893, 1511), (934, 1528), (936, 1531), (935, 1534)]
R2 = [(839, 1524), (849, 1492), (773, 1467)]
R3 = [(785, 1514), (827, 1526), (831, 1527), (835, 1527), (839, 1524)]
T1 = [(889, 1486), (896, 1484), (910, 1485), (1025, 1536)]          # dirt track to the east
T2 = [(855, 1533), (839, 1524)]
N1 = [(839, 1524), (820, 1523), (800, 1522)]                        # worn path along the factory north wall
FENCE = [(722, 1381), (800, 1424), (853, 1445), (933, 1476), (1079, 1535)]

APRON_IDS = ["w167324134", "w302431597", "w302431589", "w624777776", "w626329817"]

_NEAR = None


def _near():
    """(drivable lanes as (LineString, width), every building polygon) around this cell -
    neighbours included, the same world the checker uses."""
    global _NEAR
    if _NEAR is None:
        b = cell_box(CELL).buffer(15)
        lanes = []
        for r in D.roads:
            if r["kind"] in DRIVE and len(r.get("pts") or []) > 1:
                ls = LineString([p[:2] for p in r["pts"]])
                if ls.intersects(b):
                    lanes.append((ls, r["width"]))
        blds = []
        for x in D.buildings:
            p = Polygon(x["ring"])
            if p.intersects(b):
                blds.append(p)
        _NEAR = (lanes, blds)
    return _NEAR


def _ellipse(x, y, rx, ry, rot=0.0, n=10):
    c, s = math.cos(rot), math.sin(rot)
    return Polygon([(x + rx * math.cos(2 * math.pi * t / n) * c - ry * math.sin(2 * math.pi * t / n) * s,
                     y + rx * math.cos(2 * math.pi * t / n) * s + ry * math.sin(2 * math.pi * t / n) * c)
                    for t in range(n)])


def _clean(g):
    """Minus every building and road, clipped to the cell box."""
    lanes, blds = _near()
    g = g.difference(shapely.union_all(blds))
    g = g.difference(shapely.union_all([ls.buffer(max(w / 2, 2.0) + .4) for ls, w in lanes]))
    return g.intersection(box(*cell_box(CELL).bounds))


def _apron(m, ids, ring=4.0, dz=.05, step=4.0):
    sel = [Polygon(D.by_id[i]["ring"]) for i in ids if i in D.by_id]
    if not sel:
        return
    g = shapely.union_all([p.buffer(ring, join_style=2) for p in sel])
    if not g.is_empty:
        m.drape("gravel", _clean(g), dz=dz, step=step)


def _track(m, lines, width=3.0, dz=.085, step=4.0):
    g = shapely.union_all([LineString(p).buffer(width / 2, cap_style=1) for p in lines])
    if not g.is_empty:
        m.drape("soil", _clean(g), dz=dz, step=step)


def _stain(m, x, y, rx, ry, rot=0.0):
    g = _clean(_ellipse(x, y, rx, ry, rot))
    if g.is_empty:
        return
    # drop holes and sliver spikes: cracked triangulation shows up as black streaks
    parts = [Polygon(p.exterior).buffer(.05, join_style=2).buffer(-.05, join_style=2)
             for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon"]
    parts = [p for p in parts if not p.is_empty and p.area > .5]
    if parts:
        m.drape("flat", shapely.union_all(parts), dz=.165, step=2.0, color="#4a463d")


def _sign(m, bid, name, v0=2.3, h=.9):
    """Company name board on the road-facing wall: backing panel + sign quad (4:1)."""
    b = D.by_id[bid]
    ring = b["ring"]
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    R = ring if a > 0 else ring[::-1]
    cands = [(e["i"], e) for e in b["edges"] if e["party"] < .5 and e["len"] >= 6.0]
    if not cands:
        return
    i, e = min(cands, key=lambda t: t[1].get("road_dist", 99))
    if i >= len(R):
        return
    p, q = R[i], R[(i + 1) % len(R)]
    L = math.dist(p, q)
    if L < 6.0:
        return
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = uy, -ux                                     # CCW ring: outward normal
    W = Wall((p[0] + nx * .05, p[1] + ny * .05), (q[0] + nx * .05, q[1] + ny * .05), b.z0, b.z1)
    w = min(3.6, L - 2.0)
    u0 = (L - w) / 2
    v0 = (b.zg + v0) - b.z0
    m.block("concrete_panel", W, u0 - .3, v0 - .1, w + .6, h + .2, .0, .06, color="#9b968a")
    uv = sign_uv(name)
    m.quad("sign", W.at(u0, v0 + .05, .08), W.at(u0 + w, v0 + .05, .08),
           W.at(u0 + w, v0 + h - .05, .08), W.at(u0, v0 + h - .05, .08), uv=uv)


def _free(x, y, pad=1.0):
    """True when the point is outside every building and outside the road lanes."""
    pt = Point(x, y)
    lanes, blds = _near()
    if any(p.buffer(pad).contains(pt) for p in blds):
        return False
    return not any(ls.buffer(w / 2 + .3).contains(pt) for ls, w in lanes)


def _lamp_row(pts, spacing=45.0, off=2.6):
    """Lamp positions along a polyline at ~spacing metres, offset to a side free of buildings and lanes."""
    out, acc, nxt = [], 0.0, spacing / 2
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if L < 1:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        while acc + L >= nxt:
            s = min(nxt - acc, L)
            x, y = a[0] + ux * s, a[1] + uy * s
            for sgn in (1, -1):
                px, py = x - uy * off * sgn, y + ux * off * sgn
                if _free(px, py, .8):
                    out.append((px, py, math.degrees(math.atan2(-ux * sgn, uy * sgn))))
                    break
            nxt += spacing
        acc += L
    return out


def _fence(m, pts, step=4.0, h=2.0):
    """Metal yard fence along a polyline: one wall per free segment, feet sunk into the slope."""
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if L < 1:
            continue
        n = max(1, int(L // step))
        for k in range(n):
            p = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
            q = (a[0] + (b[0] - a[0]) * (k + 1) / n, a[1] + (b[1] - a[1]) * (k + 1) / n)
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            if not _free(mx, my, .3):
                continue
            z0 = min(ground(*p), ground(*q)) - .3
            z1 = max(ground(*p), ground(*q)) + h
            m.wall("metal", Wall(p, q, z0, z1), color="#74787c")


def build(cell, m, lod):
    step = 4.0 if lod == 0 else 8.0
    # the shared 'yard' sheet lies at dz .06 here: everything above it, >=2 cm apart
    _apron(m, APRON_IDS, ring=4.0, dz=.09, step=step)
    _track(m, [[(842, 1490), (868, 1498), (898, 1494), (922, 1502)]], width=8.0, dz=.115, step=step)   # worn dirt across the open yard
    _track(m, [T1, T2, N1], width=3.0, dz=.14, step=step)
    if lod == 0:
        _stain(m, 800, 1476, 3.5, 2.0, -.35)            # truck manoeuvring under the factory wall
        _stain(m, 872, 1531, 2.0, 1.4, .4)              # by the sheds
        _stain(m, 899, 1506, 2.5, 1.5, .2)              # Балкан САСТ yard
    _fence(m, [(800, 1424), (853, 1445), (933, 1476), (1000, 1503)])   # ravine-edge yard fence
    _sign(m, "w167324134", "Вимакс клима")
    _sign(m, "w302431597", "Балкан САСТ")


def place(cell):
    r = rng(CELL, "place")
    # street lamps along the service roads (none exist in the data)
    for x, y, rot in _lamp_row([R1[0], R1[1], R1[2], R1[3], R1[4], R1[5], R1[6]]):
        yield "lights/lamp_steel", x, y, ground(x, y), rot, 1.0
    for x, y, rot in _lamp_row(R2):
        yield "lights/lamp_steel", x, y, ground(x, y), rot, 1.0
    if _free(832.5, 1530.0, .8):
        yield "lights/lamp_conc", 832.5, 1530.0, ground(832.5, 1530.0), 200.0, 1.0
    # containers and bins by the workshops
    yield "furniture/container", 843.0, 1494.0, ground(843.0, 1494.0), 15.0, 1.0
    yield "furniture/container", 902.0, 1507.0, ground(902.0, 1507.0), 80.0, 1.0
    yield "furniture/container_green", 848.0, 1548.0, ground(848.0, 1548.0), -30.0, 1.0
    for x, y in ((806.0, 1523.0), (879.0, 1517.0), (845.0, 1528.0)):
        yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0
    # bollards in front of the admin block, smoking corner behind it
    for x, y in ((800.7, 1521.5), (805.7, 1524.2), (810.7, 1526.9)):
        yield "furniture/bollard", x, y, ground(x, y), 0.0, 1.0
    yield "furniture/picnic_table", 817.0, 1553.0, ground(817.0, 1553.0), 25.0, 1.0
    yield "furniture/bench", 813.5, 1551.0, ground(813.5, 1551.0), 120.0, 1.0
    yield "furniture/hydrant", 869.0, 1545.5, ground(869.0, 1545.5), 0.0, 1.0
    # clutter by the sheds
    yield "furniture/trashbag", 873.0, 1541.0, ground(873.0, 1541.0), 0.0, 1.0
    yield "furniture/trashbag", 869.5, 1561.5, ground(869.5, 1561.5), 0.0, 1.0
    yield "furniture/block", 875.0, 1553.0, ground(875.0, 1553.0), 30.0, 1.0
    yield "furniture/block", 879.0, 1558.0, ground(879.0, 1558.0), -60.0, 1.0
    # work vehicles parked in the yards, not in the lanes
    yield "vehicles/ducato", 845.0, 1487.0, ground(845.0, 1487.0), 100.0, 1.0
    yield "vehicles/minivan", 812.0, 1517.0, ground(812.0, 1517.0), 170.0, 1.0
    yield "vehicles/saloon", 800.5, 1556.0, ground(800.5, 1556.0), 60.0, 1.0
    yield "vehicles/hatch", 826.0, 1551.0, ground(826.0, 1551.0), 70.0, 1.0
    # scrub along the inside of the long south fence
    for x, y in ((800.0, 1427.0), (854.0, 1448.0), (932.0, 1479.0), (980.0, 1499.0), (998.0, 1508.0)):
        if _free(x, y, .5):
            yield "trees/shrub", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.8, 1.3)