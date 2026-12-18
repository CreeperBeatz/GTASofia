"""кв. Полигона, cell c47_01: the old factory base - 1968-72 brick blocks (бл. 1, 2, 3, 5)
beside ~18 one/two-floor warehouse sheds of the former polygon, on the gravel service
street. Hand details: the worn gravel tracks the sheds' doors actually use, clothes
lines in the blocks' yards, two small fenced garden plots by the old workers' houses,
and the street furniture nobody mapped (benches, bins, a recycling bell, a hydrant)."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks.data import D, ground, surfaces
from ks import roads as R

WASTE = ((7608.47, -1319.65), (7671.5, -1380.31))   # the two waste_disposal points
TRACKS = (
    ((7615, -1319), (7660, -1322), (7710, -1318), (7758, -1314)),      # east-west between the shed rows
    ((7697, -1356), (7697, -1330), (7698, -1312)),                     # north-south down to the track
    ((7606, -1268), (7650, -1266), (7700, -1262), (7742, -1262)),      # along the long 57 m warehouse
)
LINES = (((7662, -1392), (7674, -1387)), ((7638, -1388), (7650, -1388)))   # block yards
GARDENS = ((7617, -1229, 10, 8), (7643, -1226, 9, 7))                        # x, y, w, d by the old houses
BLOCKS = ("w363481159", "w224320826", "w224320825", "w224214652")            # бл. 1, 2, 3 and 5

_cache = {}


def _lanes(cell):
    if cell not in _cache:
        _cache[cell] = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                          for r in R.drivable() if not r["tunnel"] and not r["bridge"]])
    return _cache[cell]


def _built(cell):
    if (cell, "b") not in _cache:
        _cache[(cell, "b")] = shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    return _cache[(cell, "b")]


def _free(cell, x, y, gap=.4):
    if R.in_lane(x, y, .3):
        return False
    return not _built(cell).buffer(-gap).contains(Point(x, y))


def _open_segment(cell, a, b, clear=1.4):
    if not _free(cell, *a) or not _free(cell, *b):
        return False
    line = LineString([a, b])
    return not line.intersects(_built(cell).buffer(clear)) and not line.intersects(_lanes(cell))


def _track(m, cell, pts, w=2.6):
    """A worn gravel track: the poly-line clipped out of the lanes and the shed footprints."""
    g = LineString(pts).buffer(w / 2, cap_style=1).difference(_lanes(cell)).difference(_built(cell).buffer(.3))
    if g.is_empty or g.area < 2:
        return
    m.drape("gravel", g, .04, 4, "#e6e2d8")


def _door(cell, bid, out=3.0):
    b = next(bb for bb in D.in_cell("buildings", cell) if bb["id"] == bid)
    edges = b["edges"]
    cands = [e for e in edges if (e.get("party") or 0) < .5 and e["len"] > 4]
    e = min(cands or edges, key=lambda e: e.get("road_dist") or 99)
    ring = b["ring"]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    n = e.get("normal") or (0, -1)
    return (p[0] + q[0]) / 2 + n[0] * out, (p[1] + q[1]) / 2 + n[1] * out


def _clothesline(m, cell, a, b):
    if not _open_segment(cell, a, b, 1.2):
        return
    L = math.dist(a, b)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    for p in (a, b):
        m.box("metal_dark", (p[0], p[1], ground(*p) + 1.15), (.07, .07, 2.3))
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    m.box("metal_dark", (mx, my, ground(mx, my) + 2.24), (L, .03, .03), ang)
    for s, col, h in ((.25, "#b0413a", .8), (.55, "#e8e4da", .9), (.8, "#5a7a5a", .72)):
        x, y = a[0] + ux * L * s, a[1] + uy * L * s
        zt = ground(mx, my) + 2.22
        m.quad("fabric", (x, y, zt), (x + ux * .66, y + uy * .66, zt),
               (x + ux * .66, y + uy * .66, zt - h), (x, y, zt - h), color=col)


def _garden(m, cell, cx, cy, w, d):
    """A small fenced plot with soil beds - the guards' families kept them by the houses."""
    if not all(_free(cell, cx + sx * w / 2, cy + sy * d / 2, .2) for sx in (-1, 1) for sy in (-1, 1)):
        return
    corners = [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)]
    for i in range(4):                                   # plank fence, gate gap on the north side
        a, b = corners[i], corners[(i + 1) % 4]
        L = math.dist(a, b)
        if i == 0:
            a = (a[0] + 1.2, a[1])                       # 1.2 m gate
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        LL = math.dist(a, b)
        zg = ground(mx, my)
        for h in (.55, 1.0):
            m.box("wood", (mx, my, zg + h), (LL, .04, .18), ang, color="#7d6a50")
        m.box("wood", (a[0], a[1], zg + .6), (.09, .09, 1.2), ang, color="#6b5a42")
    for k in range(3):                                   # three soil beds
        bx, by = cx - w / 2 + 1.2 + k * (w - 2.4) / 2.0, cy + .5
        bed = Polygon([(bx - .45, by - d / 2 + 1.2), (bx + .45, by - d / 2 + 1.2),
                       (bx + .45, by + d / 2 - 1.2), (bx - .45, by + d / 2 - 1.2)])
        m.drape("soil", bed, .12, 2, "#e4e0da")


def build(cell, m, lod):
    if lod:
        return                                  # far tiles keep the clean mapped ground
    for t in TRACKS:
        _track(m, cell, t)
    for a, b in LINES:
        _clothesline(m, cell, a, b)
    for g in GARDENS:
        _garden(m, cell, *g)


def place(cell):
    """Street furniture the map data does not contain for this cell."""
    S = surfaces(cell)
    pav = S.get("pavement")
    z = lambda x, y: ground(x, y) + (.13 if pav and pav.contains(Point(x, y)) else .02)

    def spot(x, y, out=1.0):
        """A standing point: the door pushed out of any lane, inside this cell only."""
        q = R.push_out(x, y, out)
        if q is None or not (7603 < q[0] < 7797 and -1397 < q[1] < -1203):
            return None
        return q if _free(cell, *q) else None

    # benches and bins at the doors of the four blocks
    for bid in BLOCKS:
        q = spot(*_door(cell, bid, 5.0))
        if q:
            yield "furniture/bin_steel", q[0], q[1], z(*q), 0, 1.0
    for bid, rot in (("w363481159", 20), ("w224320826", 200), ("w224214652", 90)):
        q = spot(*_door(cell, bid, 6.5))
        if q:
            yield "furniture/bench", q[0], q[1], z(*q), rot, .95

    # recycling bells beside the two waste corners (containers come from the furniture module)
    for (x, y), bell in zip(WASTE, ("furniture/bell_blue", "furniture/bell_green")):
        q = spot(x + 2.5, y + 1.5, 1.2)
        if q:
            yield bell, q[0], q[1], z(*q), 30, 1.0

    # a hydrant where the new water line would want one, and a fruit tree in each garden
    q = spot(*_door(cell, "w224320825", 7.5), 1.2)
    if q:
        yield "furniture/hydrant", q[0], q[1], z(*q), 0, 1.0
    for gx, gy, _w, _d in GARDENS:
        q = spot(gx - 2.0, gy + 1.5, .5)
        if q:
            yield "trees/fruit", q[0], q[1], z(*q), 0, .9

    # two bins and a bench by the service street gate
    q = spot(*_door(cell, "w224320826", 8.0), 1.2)
    if q:
        yield "furniture/bin_stone", q[0], q[1], z(*q), 0, 1.0
        q2 = spot(q[0] + 3.0, q[1] - 1.0, .5)
        if q2:
            yield "furniture/bench_iron", q2[0], q2[1], z(*q2), 250, 1.0