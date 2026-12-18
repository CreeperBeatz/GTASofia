"""c14_15: north-east workshops and warehouses of the Serdika industrial estate. A huge diagonal
warehouse (neighbour cell) fills the north-west, two roads run along its edges, four warehouses
stand in the north-east and a row of three small Balkan sheds lines the south edge.
Ground detail: gravel aprons around the warehouses, worn dirt tracks, oil stains.
Props: lamps along the north roads, containers, bins, parked work vans, shrubs by the big wall."""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from ks import D, ground, rng, cell_box

CELL = "c14_15"
DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service road busway motorway_link trunk_link primary_link secondary_link tertiary_link".split())

# roads and tracks from the map data (x, y), clipped to what lies in this cell
S1 = [(1091, 1465), (1140, 1400)]                          # service road w1387824351, along the big wall
S2 = [(1154, 1400), (1125, 1443)]                          # service road w302430501, north-east
T0 = [(1000, 1525), (1012, 1530), (1025, 1536)]            # track w1419252626 entering from the west
T1 = [(1028, 1569), (1030, 1544), (1025, 1536)]            # track w1463471064
Y1 = [(1120, 1447), (1150, 1438), (1180, 1424)]            # worn yard track between the warehouses
Y2 = [(1032, 1566), (1052, 1563), (1075, 1566), (1095, 1571)]   # worn track by the shed row

APRON_IDS = ["w167323483", "w167324693", "w302430496", "w428088057"]
ROW_IDS = ["w302431590", "w302431595", "w302431592"]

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
        m.drape("flat", shapely.union_all(parts), dz=.075, step=2.0, color="#4a463d")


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


def build(cell, m, lod):
    step = 4.0 if lod == 0 else 8.0
    _apron(m, APRON_IDS, ring=4.0, dz=.05, step=step)
    _apron(m, ROW_IDS, ring=3.5, dz=.05, step=step)
    _track(m, [T0, T1, Y1, Y2], width=3.0, dz=.085, step=step)
    if lod == 0:
        _stain(m, 1148, 1438, 3.0, 2.0, .3)              # loading side of the big warehouse
        _stain(m, 1186, 1444, 2.0, 1.4, -.4)             # between the two east warehouses
        _stain(m, 1060, 1565, 2.0, 1.3, .1)              # shed row
        _stain(m, 1170, 1426, 1.8, 1.2, .5)              # gap between the north-east warehouses


def place(cell):
    r = rng(CELL, "place")
    # street lamps along the two north roads (none exist in the data)
    for x, y, rot in _lamp_row(S1, spacing=35.0):
        yield "lights/lamp_steel", x, y, ground(x, y), rot, 1.0
    for x, y, rot in _lamp_row(S2, spacing=30.0):
        yield "lights/lamp_steel", x, y, ground(x, y), rot, 1.0
    if _free(1034.0, 1558.0, .8):
        yield "lights/lamp_steel2", 1034.0, 1558.0, ground(1034.0, 1558.0), 150.0, 1.0
    # containers and bins by the warehouses and the shed row
    yield "furniture/container", 1150.0, 1496.0, ground(1150.0, 1496.0), 100.0, 1.0
    yield "furniture/container_green", 1098.0, 1508.0, ground(1098.0, 1508.0), -15.0, 1.0
    for x, y in ((1162.0, 1430.0), (1050.0, 1555.0), (1072.0, 1560.0), (1092.0, 1568.0)):
        yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0
    yield "furniture/hydrant", 1101.0, 1461.0, ground(1101.0, 1461.0), 0.0, 1.0
    # work vehicles in the yards, not in the lanes
    yield "vehicles/ducato", 1036.0, 1546.0, ground(1036.0, 1546.0), 165.0, 1.0
    yield "vehicles/minivan", 1062.0, 1540.0, ground(1062.0, 1540.0), 140.0, 1.0
    yield "vehicles/saloon", 1095.0, 1512.0, ground(1095.0, 1512.0), 30.0, 1.0
    yield "vehicles/hatch", 1068.0, 1556.0, ground(1068.0, 1556.0), 105.0, 1.0
    # a rest corner in the middle yard
    yield "furniture/picnic_table", 1098.0, 1546.0, ground(1098.0, 1546.0), 200.0, 1.0
    yield "furniture/bench", 1094.0, 1543.0, ground(1094.0, 1543.0), 20.0, 1.0
    # clutter
    yield "furniture/trashbag", 1082.0, 1566.0, ground(1082.0, 1566.0), 0.0, 1.0
    yield "furniture/trashbag", 1086.0, 1564.0, ground(1086.0, 1564.0), 0.0, 1.0
    yield "furniture/block", 1108.0, 1528.0, ground(1108.0, 1528.0), 40.0, 1.0
    yield "furniture/block", 1046.0, 1502.0, ground(1046.0, 1502.0), -60.0, 1.0
    # scrub: candidates along the big neighbour wall and in the yards, the free ones are kept
    for x, y in ((1068.0, 1447.0), (1075.0, 1455.0), (1060.0, 1440.0), (1052.0, 1432.0),
                 (1043.0, 1424.0), (1035.0, 1416.0), (1030.0, 1585.0), (1035.0, 1560.0),
                 (1105.0, 1548.0), (1120.0, 1530.0), (1105.0, 1575.0)):
        if _free(x, y, .8):
            yield "trees/shrub", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.8, 1.3)