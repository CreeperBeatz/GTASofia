"""c-9_14 - Ovcha kupel 2, bl. 30/32/32A and the Lincoln boulevard shop row.
Courtyards between the Бс-69 slabs: gravel worn paths from the stair doors to the
service road, entrance pads, benches under the trees. North of the boulevard the
commercial yard gets a paved forecourt in front of the supermarket.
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


def _gravel(m, ring_poly, dz=0.09):
    for part in getattr(ring_poly, "geoms", [ring_poly]):      # clipping can leave several pieces
        if part.geom_type == "Polygon" and part.area > .5:
            m.drape("gravel", part, dz=dz, color="#d3d1cb")    # same dusty tint family as the terrain gravel


def _paving(m, g, dz=.13):
    for part in getattr(g, "geoms", [g]):
        if part.geom_type == "Polygon" and part.area > .5:
            m.drape("paving_slab", part, dz=dz, color="#c9c7c1")


def _apron_and_pads(m, b, cell):
    """gravel strip along every wall that has stair doors + a paved pad at each door;
    clipped to the cell (bounds + 2 m): staircases of buildings that spill over the
    cell edge must not drag geometry into the neighbour's cell"""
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
        a0, a1 = min(ats) - 3.0, max(ats) + 3.0
        a0, a1 = max(a0, 0.0), min(a1, L)
        if a1 - a0 < 1.0:
            continue
        c = [(p[0] + d[0] * a0 + n[0] * .9, p[1] + d[1] * a0 + n[1] * .9),
             (p[0] + d[0] * a1 + n[0] * .9, p[1] + d[1] * a1 + n[1] * .9),
             (p[0] + d[0] * a1 + n[0] * 2.7, p[1] + d[1] * a1 + n[1] * 2.7),
             (p[0] + d[0] * a0 + n[0] * 2.7, p[1] + d[1] * a0 + n[1] * 2.7)]
        g = _clip(Polygon(c), cell)
        if g is not None:
            _gravel(m, g)
        for e, a in zip(es, ats):                          # paved pad at the door
            c = [(p[0] + d[0] * (a - 1.3) + n[0] * -.1, p[1] + d[1] * (a - 1.3) + n[1] * -.1),
                 (p[0] + d[0] * (a + 1.3) + n[0] * -.1, p[1] + d[1] * (a + 1.3) + n[1] * -.1),
                 (p[0] + d[0] * (a + 1.3) + n[0] * 2.1, p[1] + d[1] * (a + 1.3) + n[1] * 2.1),
                 (p[0] + d[0] * (a - 1.3) + n[0] * 2.1, p[1] + d[1] * (a - 1.3) + n[1] * 2.1)]
            g = _clip(Polygon(c), cell)
            if g is not None:
                _paving(m, g)


# courtyard spine and the desire lines from it to the doors (x, y)
WALKS = [
    [(-3566, 1237), (-3540, 1242), (-3522, 1244), (-3505, 1247), (-3487, 1252), (-3469, 1262)],
    [(-3541, 1243), (-3541, 1262), (-3540, 1272)],          # up to bl. 32
    [(-3523, 1245), (-3522, 1262), (-3522, 1274)],          # up to bl. 32
    [(-3499, 1247), (-3496, 1258), (-3492, 1268)],          # over to bl. 32A
    [(-3560, 1240), (-3566, 1252), (-3570, 1266), (-3568, 1280)],   # west footway link
]


def build(cell, m, lod):
    if lod > 0:
        return
    for w in WALKS:
        m.ribbon("gravel", w, 1.8, z=lambda xs, ys: ground(xs, ys) + .07, color="#d3d1cb")   # 2 cm under the aprons
    for b in D.buildings:
        if b.cell == cell and b.entrances:
            _apron_and_pads(m, b, cell)
    # paved forecourt along the shop wall of Lincoln 76, outside the wall, clipped to the cell
    b = D.by_id.get("w239563401")
    shop = [e for e in (b.entrances or []) if e.get("kind") == "shop"] if b else []
    if shop:
        e = shop[0]
        ring = b.ring
        p, q = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
        L = math.dist(p, q)
        at = max(0.0, min(e.get("at", 0.0), L))
        d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (d[1], -d[0])
        a0, a1 = max(0.0, at - 5.0), min(L, at + 5.5)
        g = _clip(Polygon([(p[0] + d[0] * a0 + n[0] * .25, p[1] + d[1] * a0 + n[1] * .25),
                           (p[0] + d[0] * a1 + n[0] * .25, p[1] + d[1] * a1 + n[1] * .25),
                           (p[0] + d[0] * a1 + n[0] * 2.6, p[1] + d[1] * a1 + n[1] * 2.6),
                           (p[0] + d[0] * a0 + n[0] * 2.6, p[1] + d[1] * a0 + n[1] * 2.6)]), cell)
        if g is not None:
            _paving(m, g)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "yard")
    # benches under the courtyard trees, turned to the walk
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    spine = [q for w in WALKS for q in w]
    n = 0
    for t in trees:
        if n >= 7:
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
    # one bin at every second stair door
    seen = 0
    for b in D.buildings:
        if b.cell != cell or not b.entrances:
            continue
        for e in [e for e in b.entrances if e.get("kind") == "staircase"]:
            seen += 1
            if seen % 2:
                continue
            (x, y), d, nn = _edge_pts(b, e)
            bx, by = x + nn[0] * 1.6, y + nn[1] * 1.6
            if _cls(sf, bx, by) is None or not _free(cell, bx, by, .3):
                continue
            yield "furniture/bin_steel", bx, by, _z(sf, bx, by), math.degrees(math.atan2(nn[1], nn[0])) + 90, 1.0