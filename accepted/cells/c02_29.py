"""c02_29: the wood in the north-east, the old houses of Архиепископ Прохор
Охридски, three panel blocks and the retail row. Detail added here: a winding
gravel footpath with a clearing and an info board in the wood, low wire-and-post
garden fences along the old-house row, desire lines from the stair doors, and
bins / bike racks on the pavement by the shops. Everything clipped away from
lanes and buildings.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box
from ks import roads as R

GRAVEL = "#d8d4cc"
PAVING = "#b6b2aa"
WIRE = "#4d4a44"
POST = "#5f564c"

APARTMENTS = ("w317601052", "w317600986", "w26650378",
              "w317605175", "w547689975", "w26668779")
# the old-house row, west to east, and the garden fence line just north of it
HOUSES = ((-1331, 4237), (-1323, 4242), (-1308, 4258), (-1296, 4241), (-1290, 4238), (-1284, 4234))


def _safe(cell, gap=0.6):
    bx = sbox(*cell_box(cell).bounds)
    near = bx.buffer(30)
    try:
        lanes = [R.line(r).buffer(r["width"] / 2 - 0.1 + gap, cap_style=2)
                 for r in R.drivable() if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near)]
        lane = unary_union(lanes) if lanes else shapely.Point(1e7, 1e7)
        blds = [b.poly().buffer(-0.3) for b in D.buildings if b.poly().intersects(near)]
        hs = unary_union(blds) if blds else shapely.Point(1e7, 1e7)
        return bx.difference(lane).difference(hs)
    except Exception:
        return bx


def _ent_pts(b):
    ring = b["ring"]
    out = []
    for e in b.get("entrances") or []:
        if e.get("kind") not in ("staircase", "yes"):
            continue
        i = e["edge"] % len(ring)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
        t = min(e.get("at", 1.0), L) / L
        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _nearest_road(p, dmax=60.0):
    best, bd = None, dmax
    q = Point(p)
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        ln = R.line(r)
        d = ln.distance(q)
        if d < bd:
            bd, best = d, ln.interpolate(ln.project(q))
    return (best.x, best.y) if best else None


def track(m, safe, pts, width=1.6, dz=0.09, mat="gravel", color=GRAVEL, step=3.0):
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=2).intersection(safe)
    if g.is_empty or g.area < 3:
        return
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area)
    m.drape(mat, g, dz, step, color)


def wire_fence(m, safe, pts, h=0.95, step=2.8):
    """low metal posts with two wire rails, garden-edge style; the line stops where
    the road takes over, and lone posts with no wire on either side are dropped."""
    ln = LineString(pts)
    n = max(1, int(ln.length / step))
    keep = []
    for i in range(n + 1):
        p = ln.interpolate(ln.length * i / n)
        if safe.contains(p):
            keep.append(p)
    for p in keep:
        z = ground(p.x, p.y)
        m.box("metal_dark", (p.x, p.y, z + h / 2), (0.09, 0.09, h), 0, POST)
    for p, q in zip(keep, keep[1:]):
        for zz in (0.45, 0.82):
            m.tube("metal_dark", [(p.x, p.y, ground(p.x, p.y) + zz), (q.x, q.y, ground(q.x, q.y) + zz)], 0.013, 4, WIRE)


def build(cell, m, lod):
    safe = _safe(cell)
    r = rng(cell, "wood")
    by = {b["id"]: b for b in D.in_cell("buildings", cell)}
    step = 3.0 if lod == 0 else 12.0

    # the winding footpath through the wood, with a clearing for the info board
    track(m, safe, [(-1212, 4362), (-1235, 4345), (-1252, 4332), (-1268, 4312),
                    (-1282, 4296), (-1300, 4282), (-1314, 4266)], width=1.6, step=step)
    g = Point(-1247, 4336).buffer(2.6).intersection(safe)
    if not g.is_empty and g.area > 4:
        m.drape("gravel", g, 0.09, step, "#d2cec6")
    # a branch from the path down towards the old houses
    track(m, safe, [(-1300, 4282), (-1308, 4272), (-1316, 4260)], width=1.3, step=step)

    # desire lines from the stair doors of the blocks
    for bid in APARTMENTS:
        b = by.get(bid)
        if not b:
            continue
        for e in _ent_pts(b)[:4]:
            t = _nearest_road(e)
            if t and 6.0 < math.dist(e, t) < 60.0 and r.random() < 0.9:
                track(m, safe, [e, ((e[0] + t[0]) / 2 + r.uniform(-3, 3), (e[1] + t[1]) / 2 + r.uniform(-3, 3)), t],
                      width=r.uniform(1.3, 1.8), step=step)

    if lod == 0:
        # low garden fences along the old-house row (posts fall out at the road)
        wire_fence(m, safe, [(-1336, 4246), (-1324, 4250), (-1310, 4262), (-1298, 4250), (-1288, 4244), (-1280, 4236)])
        wire_fence(m, safe, [(-1336, 4230), (-1322, 4232), (-1312, 4240)])
        # worn gravel aprons in front of the shop doors
        for x, y in ((-1346, 4327), (-1364, 4337), (-1208, 4337)):
            g = Point(x, y).buffer(1.8).intersection(safe)
            if not g.is_empty and g.area > 3:
                m.drape("gravel", g, 0.09, 2.0, GRAVEL)


def place(cell):
    safe = _safe(cell)
    by = {b["id"]: b for b in D.in_cell("buildings", cell)}
    r = rng(cell, "props")

    def ok(x, y):
        return safe.contains(Point(x, y))

    # benches and the info board along the wood path
    for x, y, rot, name in ((-1250, 4330, 135, "furniture/bench"), (-1284, 4294, 135, "furniture/bench_iron"),
                            (-1233, 4352, 45, "furniture/picnic_table")):
        if ok(x, y):
            yield name, x, y, round(ground(x, y), 2), rot, 1.0
    if ok(-1245.5, 4337.5):
        yield "furniture/info_board", -1245.5, 4337.5, round(ground(-1245.5, 4337.5), 2), 215, 1.0
    # bins and bike racks: shops row, blocks, modern flats
    for x, y in ((-1348, 4326), (-1366, 4336), (-1384, 4344), (-1206, 4336)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, round(ground(x, y), 2), 0, 1.0
    for x, y in ((-1350, 4333), (-1210, 4333)):
        if ok(x, y):
            yield "furniture/bike_rack", x, y, round(ground(x, y), 2), r.choice((0, 90)), 1.0
    # a bench or two by the stair doors of the blocks
    for i, bid in enumerate(APARTMENTS):
        b = by.get(bid)
        if not b:
            continue
        eps = _ent_pts(b)
        if not eps:
            continue
        e = eps[0]
        t = _nearest_road(e, 40.0)
        if not t:
            continue
        d = math.dist(e, t) or 1.0
        bx, byy = e[0] + (t[0] - e[0]) / d * 3.0, e[1] + (t[1] - e[1]) / d * 3.0
        if ok(bx, byy) and i % 2 == 0:
            rot = math.degrees(math.atan2(t[1] - e[1], t[0] - e[0]))
            yield "furniture/bench_iron", round(bx, 2), round(byy, 2), round(ground(bx, byy), 2), round(rot, 1), 1.0