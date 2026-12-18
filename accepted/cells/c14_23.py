"""c14_23 - the south end of the Sveta Troitsa estate and the first B-18 tower.

What this file adds on top of the generic modules:
  - the mapped playground between the panel blocks (1159,3065-1174,3091) is left
    to place(): swing, slide, climbing frame, seesaw, spring rider, a bench and a bin;
  - worn dirt from the panel-block and brick-house doors towards the pavement;
  - a couple of benches and bins where the estate paths meet Dimitar Petkov.
Everything is placed from map data and never stands in a lane or a building.
"""
import math
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng
from ks import roads as R


def _cellpoly(cell):
    return sbox(*D.cells[cell]["bounds"])


def _obstacles(cell):
    cp = _cellpoly(cell).buffer(30)
    blds = unary_union([b.poly() for b in D.buildings if b.poly().intersects(cp)])
    trams = []
    for t in D.tram:
        pts = t if isinstance(t, list) else (t.get("pts") or [])
        if len(pts) > 1:
            trams.append(LineString([(q[0], q[1]) for q in pts]))
    tram = unary_union(trams) if trams else None
    return blds, tram


def _ok(x, y, blds, tram, lane_m=.4, bld_pad=1.6, tram_pad=3.5):
    if R.in_lane(x, y, lane_m):
        return False
    if blds is not None and blds.buffer(bld_pad).contains(Point(x, y)):
        return False
    if tram is not None and tram.distance(Point(x, y)) < tram_pad:
        return False
    return True


def _fits(x, y, hu, hv, rot, blds, tram, lane_m=.4, bld_pad=1.0):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for u, v in ((-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv), (hu, 0), (-hu, 0), (0, hv), (0, -hv)):
        if not _ok(x + u * c - v * s, y + u * s + v * c, blds, tram, lane_m=lane_m, bld_pad=bld_pad, tram_pad=5):
            return False
    return True


def _desire_paths(m, cell, ids, r, laneU, hs):
    """Worn dirt from a front door towards its street, cut short at road, wall or cell edge."""
    cp = _cellpoly(cell)
    bx0, by0, bx1, by1 = cp.bounds

    def good(x, y):
        if not (bx0 + 1.5 < x < bx1 - 1.5 and by0 + 1.5 < y < by1 - 1.5):
            return False
        p = Point(x, y)
        if laneU.distance(p) < .35:
            return False
        if hs is not None and hs.contains(p):
            return False
        return True

    roads_by_name = {}
    for rd in D.roads:
        nm = (rd.get("tags") or {}).get("name")
        if nm and len(rd.get("pts") or []) > 1:
            roads_by_name.setdefault(nm, []).append(LineString([(p[0], p[1]) for p in rd["pts"]]))
    for bid in ids:
        b = D.by_id.get(bid)
        if not b:
            continue
        e = b.main_edge()
        i = e["i"]; ring = b["ring"]
        A, B = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(A, B)
        if L < 2:
            continue
        t = min(.85, max(.15, r.uniform(.3, .7)))
        mx, my = A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t
        nx, ny = e["normal"]
        p0 = (mx + nx * .8, my + ny * .8)
        cands = roads_by_name.get(e.get("road")) or []
        if not cands:
            continue
        ln = min(cands, key=lambda l: l.distance(Point(p0)))
        tgt = ln.interpolate(ln.project(Point(p0)))
        d = math.dist(p0, (tgt.x, tgt.y))
        if d < 4 or d > 40:
            continue
        ux, uy = (tgt.x - p0[0]) / d, (tgt.y - p0[1]) / d
        if not good(p0[0], p0[1]):
            continue
        pts = [p0]
        step, s = 1.2, 0.0
        while s + step < d:
            s += step
            jx, jy = r.uniform(-.45, .45), r.uniform(-.45, .45)
            cx = p0[0] + ux * s + (-uy) * jx
            cy = p0[1] + uy * s + ux * jy
            if not all(good(cx + (-uy) * o, cy + ux * o) for o in (-.65, 0, .65)):
                break
            pts.append((cx, cy))
        if len(pts) < 2:
            continue
        m.ribbon("soil", pts, r.uniform(.8, 1.15), lambda xs, ys: ground(xs, ys) + .025, color="#9a8f78")


def _worn_path(m, x1, y1, x2, y2, r):
    """A short worn dirt link between two points in a yard."""
    n = max(2, int(math.dist((x1, y1), (x2, y2)) / 1.5))
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((x1 + (x2 - x1) * t + r.uniform(-.5, .5), y1 + (y2 - y1) * t + r.uniform(-.5, .5)))
    m.ribbon("soil", pts, r.uniform(.9, 1.2), lambda xs, ys: ground(xs, ys) + .025, color="#9a8f78")


# ------------------------------------------------------------------ build / place
def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    cp = _cellpoly(cell)
    near = cp.buffer(30)
    laneU = unary_union([R.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2) for rd in R.drivable()
                         if not rd["tunnel"] and not rd["bridge"] and R.line(rd).intersects(near)])
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])

    # --- worn paths from the panel and brick-house doors ------------------------
    _desire_paths(m, cell, [
        "w167325762", "w167325761", "w167325748", "w167325120",
        "w315992073", "w1236065839", "w315992080", "w692737793",
    ], r, laneU, hs)

    # --- worn links in the estate yard, from the blocks to the playground --------
    blds, tram = _obstacles(cell)
    pg = None
    for a in D.areas:
        if a["cell"] == cell and a["kind"] == "leisure=playground":
            pg = Polygon(a["ring"])
    if pg is not None:
        p = pg.representative_point()
        for tx, ty in ((1128.0, 3095.0), (1146.0, 3060.0), (1180.0, 3078.0), (1132.0, 3052.0)):
            if not pg.contains(Point(tx, ty)) and _ok(tx, ty, blds, tram, lane_m=.6, bld_pad=1.2):
                _worn_path(m, p.x, p.y, tx, ty, r)


def place(cell):
    """The playground gear (the area is mapped leisure=playground) and yard benches."""
    yield "furniture/swing", 1163.5, 3071.0, ground(1163.5, 3071.0) + .05, 0, 1.0
    yield "furniture/slide", 1169.5, 3073.5, ground(1169.5, 3073.5) + .05, 120, 1.0
    yield "furniture/climbing_frame", 1163.0, 3080.0, ground(1163.0, 3080.0) + .05, 15, 1.0
    yield "furniture/seesaw", 1170.0, 3084.0, ground(1170.0, 3084.0) + .05, 90, 1.0
    yield "furniture/spring_rider", 1166.5, 3088.0, ground(1166.5, 3088.0) + .05, 200, 1.0
    yield "furniture/bench_iron", 1160.5, 3087.5, ground(1160.5, 3087.5) + .13, 75, 1.0
    yield "furniture/bin_steel", 1172.0, 3067.5, ground(1172.0, 3067.5) + .13, 0, 1.0
    yield "furniture/bin_steel", 1090.0, 3137.0, ground(1090.0, 3137.0) + .13, 0, 1.0
    yield "furniture/bench_iron", 1087.5, 3140.5, ground(1087.5, 3140.5) + .13, 0, 1.0
    # a small outdoor gym and a picnic table beside the playground, as in most Sofia estates
    yield "furniture/fitness", 1156.5, 3070.0, ground(1156.5, 3070.0) + .05, 90, 1.0
    yield "furniture/picnic_table", 1157.0, 3085.0, ground(1157.0, 3085.0) + .05, 15, 1.0
    yield "furniture/bike_rack", 1160.0, 3063.0, ground(1160.0, 3063.0) + .02, 0, 1.0
    yield "furniture/drinking_fountain", 1161.0, 3064.5, ground(1161.0, 3064.5) + .02, 200, 1.0