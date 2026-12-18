"""c-8_14 - bl. 33/35, the garage row and the back of the Lincoln boulevard shops.
The empty yard between slab and boulevard gets what a yard needs: a gravel main
walk from the pavement door to door, a gravel apron in front of the garage doors,
a paved pad at the stair of bl. 35, benches under the trees - and the terrace of
the restaurant on Lincoln 74 (Спортела), mapped as amenity=restaurant.
Standalone: helpers copied in, nothing imported from other cell files."""
import math
import functools
import shapely
from shapely.geometry import Point, Polygon
from ks import ground, rng, surfaces, D
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06, "bare": .02}

# main yard walk from the boulevard pavement, the garage apron and the desire lines
WALKS = [
    [(-3340, 1330), (-3344, 1310), (-3348, 1288), (-3352, 1268), (-3352, 1259)],
    [(-3348, 1288), (-3336, 1272), (-3328, 1252), (-3327, 1241)],
    [(-3344, 1310), (-3330, 1306), (-3316, 1302)],
    [(-3352, 1259), (-3368, 1240), (-3376, 1218), (-3378, 1202)],
]
GARAGE_APRON = Polygon([(-3356, 1249), (-3316, 1249), (-3316, 1259), (-3356, 1259)])

# restaurant terrace (Спортела, Lincoln 74): deck, tables, parasols on the strip between
# the restaurant's south wall (y~1354.5) and the service road that runs north at x~-3290.
# The east edge stops at -3300: the boulevard's lane (w727893086, 13 m wide) ends at
# (-3291, 1345.5) and its edge reaches y 1350.4 at x -3300, so the corner clears it.
DECK = Polygon([(-3321.5, 1351.0), (-3300, 1351.0), (-3300, 1353.5), (-3321.5, 1353.5)])
TABLES = [(-3319, 1352.25), (-3315, 1352.25), (-3311, 1352.25), (-3307, 1352.25), (-3303, 1352.25)]
PARASOLS = [(-3319, 1352.25), (-3311, 1352.25), (-3303, 1352.25)]


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _z(sf, x, y, extra=0.0):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0) + extra


@functools.lru_cache(None)
def _zone(cell):
    """(lane, building) footprints exactly as the check builds them; a point may not
    stand in either (place objects) and geometry there must stay under 0.2 m dz."""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable()
                              if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
                             or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    return lane, hs


def _cell_box(cell):
    bx = D.cells[cell]["bounds"]
    return shapely.box(bx[0] - 2, bx[1] - 2, bx[2] + 2, bx[3] + 2)


def _clip(g, cell):
    """the part of g inside the cell (bounds + 2 m); None if nothing is left"""
    out = g.intersection(_cell_box(cell))
    return None if out.is_empty else out


def _free(cell, x, y, pad=0.0):
    """True where a placed object may stand: inside the cell, out of the traffic lane
    and out of any building footprint."""
    lane, hs = _zone(cell)
    if not _cell_box(cell).covers(Point(x, y)):
        return False
    p = Point(x, y)
    return not lane.intersects(p.buffer(pad)) and not hs.intersects(p.buffer(pad))


def _edge_pts(b, e):
    ring = b.ring
    p, q = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
    L = math.dist(p, q)
    at = max(0.0, min(e.get("at", 0.0), L))
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    return (p[0] + d[0] * at, p[1] + d[1] * at), d, (d[1], -d[0])


def _apron_and_pads(m, b, cell):
    """gravel strip + paved door pads along every wall with stair doors; clipped to
    the cell (bounds + 2 m): blk 33 spills south-west over the cell edge and its
    staircases must not drag geometry into the neighbour's cell"""
    stairs = [e for e in (b.entrances or []) if e.get("kind") == "staircase"]
    byedge = {}
    for e in stairs:
        byedge.setdefault(e["edge"], []).append(e)
    for edge, es in byedge.items():
        ring = b.ring
        p, q = ring[edge], ring[(edge + 1) % len(ring)]
        L = math.dist(p, q)
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (d[1], -d[0])
        ats = [max(0.0, min(e.get("at", 0.0), L)) for e in es]
        a0, a1 = max(min(ats) - 3.0, 0.0), min(max(ats) + 3.0, L)
        if a1 - a0 < 1.0:
            continue
        g = _clip(Polygon([
            (p[0] + d[0] * a0 + n[0] * .9, p[1] + d[1] * a0 + n[1] * .9),
            (p[0] + d[0] * a1 + n[0] * .9, p[1] + d[1] * a1 + n[1] * .9),
            (p[0] + d[0] * a1 + n[0] * 2.7, p[1] + d[1] * a1 + n[1] * 2.7),
            (p[0] + d[0] * a0 + n[0] * 2.7, p[1] + d[1] * a0 + n[1] * 2.7)]), cell)
        for part in getattr(g, "geoms", [g]) if g is not None else []:
            if part.geom_type == "Polygon" and part.area > .5:
                m.drape("gravel", part, dz=.09, color="#d3d1cb")
        for e, a in zip(es, ats):
            g = _clip(Polygon([
                (p[0] + d[0] * (a - 1.3) - n[0] * .1, p[1] + d[1] * (a - 1.3) - n[1] * .1),
                (p[0] + d[0] * (a + 1.3) - n[0] * .1, p[1] + d[1] * (a + 1.3) - n[1] * .1),
                (p[0] + d[0] * (a + 1.3) + n[0] * 2.1, p[1] + d[1] * (a + 1.3) + n[1] * 2.1),
                (p[0] + d[0] * (a - 1.3) + n[0] * 2.1, p[1] + d[1] * (a - 1.3) + n[1] * 2.1)]), cell)
            for part in getattr(g, "geoms", [g]) if g is not None else []:
                if part.geom_type == "Polygon" and part.area > .5:
                    m.drape("paving_slab", part, dz=.13, color="#c9c7c1")


def _terrace(m):
    """deck + tables + parasols in front of the restaurant. The deck top clears the
    terrain everywhere (the yard patches reach ground + 6 cm), the skirt is buried
    below the lowest ground, so no surface ever sits in another's plane."""
    g = [float(ground(x, y)) for x in (-3321.5, -3316.5, -3311.5, -3306.5, -3303.5, -3300)
         for y in (1351.0, 1352.25, 1353.5)]
    z_top, z_bot = max(g) + .15, min(g) - .35
    m.prism("wood", list(DECK.exterior.coords)[:-1], z_bot, z_top,
            color="#6f6049", top_color="#7f6c52")            # deck on a low wooden curb, muted
    for x, y in TABLES:
        m.revolve("flat", [(0.05, 0), (0.05, .72), (.4, .72), (.4, .76), (0, .76)],
                  (x, y, z_top), sides=10, color="#8b8a86")
        for sx in (-1, 1):                                    # one chair each side, facing the table
            cx = x + sx * .62
            m.box("wood", (cx, y, z_top + .44), (.40, .42, .05), color="#7f6c52")
            m.box("wood", (cx + sx * .17, y, z_top + .68), (.05, .42, .44), color="#7f6c52")
            for sy in (-1, 1):
                m.box("wood", (cx, y + sy * .185, z_top + .21), (.36, .05, .42), color="#6b5c44")
    for x, y in PARASOLS:
        m.tube("metal", [(x, y, z_top), (x, y, z_top + 2.3)], .035, sides=6, color="#7d7466")
        m.revolve("fabric", [(0, 2.35), (1.3, 1.88), (0, 1.88)], (x, y, z_top), sides=10,
                  color="#c8bfae", smooth=False)


def build(cell, m, lod):
    if lod > 0:
        return
    for w in WALKS:
        m.ribbon("gravel", w, 1.8, z=lambda xs, ys: ground(xs, ys) + .07, color="#d3d1cb")   # 2 cm under the aprons
    m.drape("gravel", GARAGE_APRON, dz=.09, color="#d3d1cb")
    for b in D.buildings:
        if b.cell == cell and b.entrances:
            _apron_and_pads(m, b, cell)
    _terrace(m)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "yard")
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    spine = [q for w in WALKS for q in w]
    n = 0
    for t in trees:
        if n >= 6:
            break
        x, y = t["x"], t["y"]
        if _cls(sf, x, y) not in ("grass", "yard", "wood", "bare"):
            continue
        wx, wy = min(spine, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
        dx, dy = wx - x, wy - y
        L = math.hypot(dx, dy)
        if L < 4 or L > 30:
            continue
        bx, by = x + dx / L * 2.0, y + dy / L * 2.0
        if _cls(sf, bx, by) not in ("grass", "yard"):
            continue
        if not _free(cell, bx, by, .4):
            continue
        n += 1
        yield "furniture/bench", bx, by, _z(sf, bx, by), math.degrees(math.atan2(dy, dx)) + r.uniform(-5, 5), 1.0
    seen = 0
    for b in D.buildings:
        if b.cell != cell or not b.entrances:
            continue
        for e in [e for e in b.entrances if e.get("kind") == "staircase"]:
            seen += 1
            if seen % 3:
                continue
            (x, y), d, nn = _edge_pts(b, e)
            bx, by = x + nn[0] * 1.6, y + nn[1] * 1.6
            if _cls(sf, bx, by) is None or not _free(cell, bx, by, .3):
                continue
            yield "furniture/bin_steel", bx, by, _z(sf, bx, by), math.degrees(math.atan2(nn[1], nn[0])) + 90, 1.0