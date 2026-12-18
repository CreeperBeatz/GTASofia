"""c-7_14 - the yards of Ovcha kupel 1 (bl. 417/423/429/430/431, the office and the
shop row) between Promishlena and the Lincoln boulevard. Mostly yard and service
roads, so the cell gets what ties it together: gravel desire lines from the mapped
footway ends to the stair doors of bl. 417, through the tree grove and past the
parking apron; door pads, a bench for the parents at the little mapped playground
(8 m2 - no equipment fits) and benches under the trees. Standalone: helpers copied
in, nothing imported from other cell files."""
import math
import functools
import shapely
from shapely.geometry import Point, Polygon
from ks import ground, rng, surfaces, D
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06, "bare": .02}

# gravel desire lines (x, y), tied into the mapped footway ends:
#   P1 south footway -> east under the trees;  P2 footway -> around to the central service road;
#   P3 parking footway stub;                   P4 along bl. 430's south side to the footway junction;
#   P5 up bl. 430's east side to the tree by the office;   P6 bl. 417 stairs -> grove -> footway;
#   P7 grove exit -> east to the shop row corner
WALKS = [
    [(-3139.4, 1218.4), (-3128, 1215), (-3116, 1212), (-3105, 1210.5), (-3096, 1212), (-3089.5, 1217.5)],
    [(-3100.2, 1253.3), (-3094.5, 1257), (-3092.5, 1263), (-3097, 1271), (-3105.5, 1277.1)],
    [(-3169.1, 1297.7), (-3162, 1299), (-3157.5, 1301.5)],
    [(-3145, 1267), (-3136, 1265.5), (-3128, 1265), (-3123.7, 1266.4)],
    [(-3157.5, 1327), (-3150, 1332), (-3142, 1335.5), (-3139.5, 1337.2), (-3133, 1341), (-3127.6, 1348.1)],
    [(-3013.7, 1219.3), (-3018.1, 1241.1), (-3026.2, 1262.3), (-3026, 1276), (-3034, 1280.5),
     (-3046, 1284.5), (-3058, 1289), (-3068, 1293.5), (-3077.9, 1301.7)],
    [(-3077.9, 1301.7), (-3068, 1300), (-3058, 1298.5), (-3050, 1297)],
]

# bench for the parents waiting at the mapped playground (w1319307569, 8 m2, no
# equipment fits), 3 m north of it, turned towards the sand
PLAY_BENCH = (-3166.6, 1301.6)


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
    """point on the wall of entrance e plus the outward normal and the edge direction"""
    ring = b.ring
    p, q = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
    L = math.dist(p, q)
    at = max(0.0, min(e.get("at", 0.0), L))
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (d[1], -d[0])                                    # CCW outline: outward
    return (p[0] + d[0] * at, p[1] + d[1] * at), d, n


def _apron_and_pads(m, b, cell):
    """gravel strip along every wall that has stair doors + a paved pad at each door;
    clipped to the cell (bounds + 2 m)"""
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


def build(cell, m, lod):
    if lod > 0:
        return
    for w in WALKS:
        m.ribbon("gravel", w, 1.8, z=lambda xs, ys: ground(xs, ys) + .07, color="#d3d1cb")   # 2 cm under the aprons
    for b in D.buildings:
        if b.cell == cell and b.entrances:
            _apron_and_pads(m, b, cell)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "yard")
    # the parents' bench by the playground, turned to the sand
    x, y = PLAY_BENCH
    if _free(cell, x, y, .3):
        yield "furniture/bench", x, y, _z(sf, x, y), -90 + r.uniform(-6, 6), 1.0
    # a bin at every stair door of bl. 417
    for b in D.buildings:
        if b.cell != cell:
            continue
        for e in [e for e in (b.entrances or []) if e.get("kind") == "staircase"]:
            (px, py), d, nn = _edge_pts(b, e)
            bx, by = px + nn[0] * 1.7, py + nn[1] * 1.7
            if _cls(sf, bx, by) is None or not _free(cell, bx, by, .3):
                continue
            yield "furniture/bin_steel", bx, by, _z(sf, bx, by), math.degrees(math.atan2(nn[1], nn[0])) + 90, 1.0
    # benches under the trees, turned to the walk they stand on
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    spine = [q for w in WALKS for q in w]
    n = 0
    for t in trees:
        if n >= 8:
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