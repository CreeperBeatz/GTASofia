"""c14_16: the Danon Serdika factory (huge 1-floor food plant, zigzag plan), the shop row and
small halls south of it, three little houses in the north-east and an abandoned warehouse at the
east edge. Ground detail: concrete/gravel apron around the plant, worn tracks, oil stains, the
company name board on the road-facing wall; props: lamps, containers, bins, the dock van row,
shrubs along the factory fence, clutter around the abandoned warehouse."""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from ks import D, Wall, ground, rng, cell_box
from signs import sign_uv

CELL = "c14_16"
DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service road busway motorway_link trunk_link primary_link secondary_link tertiary_link".split())

# service roads from the map data (x, y), in-cell parts
R_WALL = [(1036, 1643), (1061, 1655), (1091, 1676)]    # w623131943 along the factory south wall
R_SOUTH = [(1036, 1643), (1040, 1637), (1041, 1633), (1041, 1629), (1041, 1624),
           (1042, 1619), (1047, 1605), (1105, 1630)]   # w687251845 along the south edge
GATE = [(1009, 1800), (1013, 1795)]                    # w687427186 gate road stub
Y1 = [(1170, 1622), (1185, 1617), (1200, 1621)]        # worn track to the abandoned warehouse
Y2 = [(1112, 1688), (1119, 1708), (1124, 1730)]        # yard track between factory and east plots
Y3 = [(1105, 1630), (1115, 1612), (1125, 1608)]        # worn spur into the south yard

APRON_IDS = ["w167323616", "w167324515", "w427893439", "w302431594", "w167324478",
             "w312217043", "w428088061", "w312217045", "m97", "m198"]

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


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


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


def _apron(m, ids, ring=3.5, dz=.05, step=4.0):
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


def _sign(m, bid, name, v0=2.6, h=.9):
    """Company name board on the road-facing wall: backing panel + sign quad (4:1)."""
    b = D.by_id[bid]
    R = _ccw(b["ring"])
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
    nx, ny = uy, -ux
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


def build(cell, m, lod):
    step = 4.0 if lod == 0 else 8.0
    _apron(m, APRON_IDS, ring=3.5, dz=.05, step=step)
    _track(m, [Y1, Y2, Y3], width=3.0, dz=.085, step=step)
    if lod == 0:
        _stain(m, 1055, 1646, 2.5, 1.5, .1)             # loading apron under the south wall
        _stain(m, 1093, 1649, 1.8, 1.2, -.3)            # by w167324515
        _stain(m, 1185, 1621, 2.5, 1.8, .2)             # abandoned warehouse door
        _stain(m, 1122, 1712, 1.6, 1.1, .6)             # east yard
    _sign(m, "w167323616", "Данон Сердика АД")


def place(cell):
    r = rng(CELL, "place")

    def ok(x, y):
        return _free(x, y, .8)

    # street lamps along the service roads (none exist in the data)
    for x, y, rot in _lamp_row(R_WALL, spacing=30.0):
        yield "lights/lamp_steel", x, y, ground(x, y), rot, 1.0
    for x, y, rot in _lamp_row(R_SOUTH, spacing=30.0):
        yield "lights/lamp_steel", x, y, ground(x, y), rot, 1.0
    for x, y in ((1024.0, 1787.0), (1027.0, 1790.0)):      # the factory gate
        if ok(x, y):
            yield "lights/lamp_steel", x, y, ground(x, y), 215.0, 1.0
            break
    if ok(1185.0, 1612.0):
        yield "lights/lamp_steel2", 1185.0, 1612.0, ground(1185.0, 1612.0), 340.0, 1.0
    # containers and bins: south yard, shop row, factory wall, east plots, abandoned warehouse
    for x, y, rot in ((1115.0, 1610.0, 100.0), (1122.0, 1616.0, 105.0)):
        if ok(x, y):
            yield "furniture/container", x, y, ground(x, y), rot, 1.0
    if ok(1165.0, 1631.0):
        yield "furniture/container_green", 1165.0, 1631.0, ground(1165.0, 1631.0), 70.0, 1.0
    for x, y in ((1063.0, 1661.0), (1104.0, 1646.0), (1112.0, 1715.0), (1164.0, 1746.0), (1180.0, 1620.0)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0
    if ok(1096.0, 1686.0):
        yield "furniture/bench", 1096.0, 1686.0, ground(1096.0, 1686.0), 200.0, 1.0
    if ok(1044.0, 1637.0):
        yield "furniture/hydrant", 1044.0, 1637.0, ground(1044.0, 1637.0), 0.0, 1.0
    # vans and cars: dock row under the south wall, shop row, east yard
    for name, x, y, rot in (("vehicles/ducato", 1066.0, 1662.0, 37.0),
                            ("vehicles/minivan", 1074.0, 1668.0, 37.0),
                            ("vehicles/saloon", 1082.0, 1674.0, 37.0),
                            ("vehicles/minivan", 1075.0, 1631.0, 200.0),
                            ("vehicles/saloon", 1100.0, 1647.0, 85.0),
                            ("vehicles/saloon", 1110.0, 1716.0, 170.0),
                            ("vehicles/hatch", 1143.0, 1744.0, 60.0),
                            ("vehicles/ducato", 1125.0, 1608.0, 260.0)):
        if ok(x, y):
            yield name, x, y, ground(x, y), rot, 1.0
    # clutter around the abandoned warehouse
    for x, y in ((1176.0, 1620.0), (1178.0, 1616.0)):
        if ok(x, y):
            yield "furniture/trashbag", x, y, ground(x, y), 0.0, 1.0
    for x, y, rot in ((1183.0, 1619.0, 25.0), (1190.0, 1612.0, -50.0)):
        if ok(x, y):
            yield "furniture/block", x, y, ground(x, y), rot, 1.0
    # shrubs: along the factory east fence, by the houses, overgrowth at the east edge, by the gate
    for x, y in ((1092.0, 1683.0), (1099.0, 1705.0), (1105.0, 1725.0), (1106.0, 1718.0),
                 (1102.0, 1730.0), (1098.0, 1740.0), (1112.0, 1735.0), (1117.0, 1760.0),
                 (1148.0, 1736.0), (1160.0, 1755.0), (1170.0, 1622.0), (1178.0, 1668.0),
                 (1188.0, 1672.0), (1196.0, 1645.0), (1120.0, 1605.0), (1100.0, 1608.0),
                 (1022.0, 1793.0)):
        if ok(x, y):
            kind = "trees/shrub_b" if (x, y) in ((1148.0, 1736.0), (1160.0, 1755.0)) else "trees/shrub"
            yield kind, x, y, ground(x, y), r.uniform(0, 360), r.uniform(.8, 1.4)