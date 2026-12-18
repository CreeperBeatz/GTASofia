"""Streets and yards of c-12_00 (the edge of Gorna banya): a dead-end lane (Поточе) runs in from
the east and stops among the houses, so the east row gets gravel drives and garage courts from it,
the west row (beside the railway cutting and the wood) gets yard aprons and hedges, and the
lonely industrial hall by the wood gets a gravel working yard. place() adds bins by the entrances;
parked cars are left to the shared vehicles module. All geometry stays inside the cell box and out
of the traffic lanes.

Nothing here imports another gen/cells file; helpers are local on purpose.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, kit
from ks import roads as RO

CLOTH = ["#b9c4c9", "#c9b8a8", "#a8b0b9", "#c4b9a4", "#9fa8ad", "#cdbfae", "#b7c0ae"]
DRIVE = ("gravel", "gravel", "gravel", "soil", "paving_slab")


def _box(cell):
    return SBox(*D.cells[cell]["bounds"])


def _roads():
    out = []
    for r in RO.drivable():
        if r.get("tunnel"): continue
        out.append((RO.line(r), r.get("width") or 6.0))
    return out


def _guards(cell):
    bx = _box(cell)
    near = bx.buffer(40)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(hs)
    return bx, hs


def _free(x, y, roads, bx, hs, gap=1.2):
    if not bx.buffer(-1.0).contains(Point(x, y)): return False
    if shapely.contains(hs, Point(x, y)): return False
    p = Point(x, y)
    for ln, w in roads:
        if ln.distance(p) < w / 2 + gap - .1: return False
    return True


def _front(b):
    """(road_dist, midpoint, outward normal, along-dir, edge length) of the most road-facing free edge."""
    R, best = b["ring"], None
    for e in b.get("edges") or []:
        if e.get("party", 0) > .5: continue
        i = e["i"]; p, q = R[i], R[(i + 1) % len(R)]
        rd = e.get("road_dist", 99)
        if best is None or rd < best[0]:
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            n = e.get("normal") or (0.0, 0.0)
            L = math.hypot(*n) or 1.0
            nx, ny = n[0] / L, n[1] / L
            best = (rd, (mx, my), (nx, ny), (-ny, nx), e.get("len", math.dist(p, q)))
    return best


def _near_road(x, y, roads):
    best = None
    for ln, w in roads:
        t = ln.project(Point(x, y)); p = ln.interpolate(t)
        d = math.hypot(x - p.x, y - p.y)
        if best is None or d < best[0]: best = (d, p, ln, w, t)
    return best


def _waste(cell):
    """Mapped waste-disposal points: the furniture module drops black bags there, so hedges and
    clotheslines keep clear of them instead of swallowing the bags."""
    return [(p["x"], p["y"]) for p in D.points.get("waste_disposal", []) if p.get("cell") == cell]


def _drive(m, b, roads, bx, r, lod):
    fe = _front(b)
    if not fe or fe[0] > 38 or fe[0] < 4.5: return
    rd, mid, n, u, elen = fe
    cx, cy = b["centre"]
    d, p, ln, w, t = _near_road(cx, cy, roads)
    if d > 42: return
    vx, vy = cx - p.x, cy - p.y; L = math.hypot(vx, vy) or 1.0
    start = (p.x + vx / L * (w / 2 + .5), p.y + vy / L * (w / 2 + .5))
    end = (mid[0] - n[0] * .3, mid[1] - n[1] * .3)
    if math.dist(start, end) < 2.5: return
    wd = r.uniform(2.2, 3.2)
    q = LineString([start, end]).buffer(wd / 2, cap_style=2).intersection(bx)
    if q.is_empty or q.area < 3: return
    m.drape(r.choice(DRIVE), q, .05, 2 if not lod else 4)


def _apron(m, b, roads, bx, r, lod, mat="gravel", dep=None):
    fe = _front(b)
    if not fe: return
    rd, mid, n, u, elen = fe
    L = min(max(elen, 6.0), 14.0); dep = dep or r.uniform(4.5, 6.5)
    p0 = (mid[0] - u[0] * L / 2, mid[1] - u[1] * L / 2)
    p1 = (mid[0] + u[0] * L / 2, mid[1] + u[1] * L / 2)
    p2 = (p1[0] + n[0] * dep, p1[1] + n[1] * dep)
    p3 = (p0[0] + n[0] * dep, p0[1] + n[1] * dep)
    q = shapely.Polygon([p0, p1, p2, p3]).intersection(bx)
    if q.is_empty or q.area < 4: return
    m.drape(mat, q, .05, 2 if not lod else 4)


def _hedge(m, b, roads, bx, hs, r, lod, waste=()):
    fe = _front(b)
    if not fe or not (8 <= fe[0] <= 30) or r.random() > .5: return
    rd, mid, n, u, elen = fe
    back = min(rd * .45, 6.0)
    side = 1 if r.random() < .5 else -1
    L = min(max(elen * .7, 4.0), 8.0)
    s0 = (mid[0] + n[0] * back + u[0] * side * 2.2, mid[1] + n[1] * back + u[1] * side * 2.2)
    s1 = (s0[0] + u[0] * side * L, s0[1] + u[1] * side * L)
    for t in (.15, .5, .85):
        x, y = s0[0] + (s1[0] - s0[0]) * t, s0[1] + (s1[1] - s0[1]) * t
        if not _free(x, y, roads, bx, hs, 1.4): return
        if any(math.hypot(x - wx, y - wy) < 3.0 for wx, wy in waste): return
    if abs(ground(*s1) - ground(*s0)) > .6: return          # on the slope a 1.1 m hedge reads as a collapsed log
    if not bx.buffer(-1.5).covers(LineString([s0, s1])): return
    kit.hedge(m, [s0, s1], [ground(*s0), ground(*s1)], 1.25, lod, r)


def _clothesline(m, b, roads, bx, hs, r, waste=()):
    fe = _front(b)
    if not fe or not (6 <= fe[0] <= 26) or r.random() > .45: return
    rd, mid, n, u, elen = fe
    side = 1 if r.random() < .5 else -1
    cx = mid[0] + n[0] * min(rd * .55, 7.0) + u[0] * side * min(elen * .4, 6.0)
    cy = mid[1] + n[1] * min(rd * .55, 7.0) + u[1] * side * min(elen * .4, 6.0)
    if any(math.hypot(cx - wx, cy - wy) < 3.5 for wx, wy in waste): return
    ang = math.atan2(u[1], u[0]) + r.uniform(-.25, .25)
    Lh = r.uniform(4.5, 6.0)
    dx, dy = math.cos(ang) * Lh / 2, math.sin(ang) * Lh / 2
    ends = []
    for s in (-1, 1):
        px, py = cx + s * dx, cy + s * dy
        if not _free(px, py, roads, bx, hs, 1.0): return
        ends.append((px, py, ground(px, py)))
    (x1, y1, z1), (x2, y2, z2) = ends
    hp = r.uniform(1.75, 2.0)
    for (px, py, gz) in ends:
        m.tube("wood", [(px, py, gz - .1), (px, py, gz + hp)], .04, 5)
    pts = [(x1 + (x2 - x1) * i / 8, y1 + (y2 - y1) * i / 8,
            z1 + (z2 - z1) * i / 8 + hp - .05 - .28 * math.sin(math.pi * i / 8)) for i in range(9)]
    m.tube("metal_dark", pts, .012, 4)
    for k in range(r.randint(1, 2)):
        i = r.randint(1, 7); a, bb = pts[i], pts[i + 1]
        wx, wy = (bb[0] - a[0]) * .5, (bb[1] - a[1]) * .5
        wl = math.hypot(wx, wy) or 1.0
        ex, ey = wx / wl * r.uniform(.35, .55), wy / wl * r.uniform(.35, .55)
        hgt = r.uniform(.55, .8)
        col = r.choice(CLOTH)
        a4 = (a[0] - ex, a[1] - ey, a[2] - .03); b4 = (a[0] + ex, a[1] + ey, a[2] - .03)
        c4 = (b4[0], b4[1], b4[2] - hgt); d4 = (a4[0], a4[1], a4[2] - hgt)
        m.quad("fabric", a4, b4, c4, d4, color=col)
        m.quad("fabric", d4, c4, b4, a4, color=col)


def build(cell, m, lod):
    r = rng(cell, "cells")
    roads, (bx, hs), waste = _roads(), _guards(cell), _waste(cell)
    for b in D.in_cell("buildings", cell):
        kind = b.get("kind")
        if b["id"] == "w1041277348":                               # the industrial hall: working yard
            _apron(m, b, roads, bx, r, lod, mat="gravel", dep=9.0)
            continue
        if kind in ("garage", "garages", "shed"):
            _apron(m, b, roads, bx, r, lod)
            continue
        if kind in ("service",): continue
        _drive(m, b, roads, bx, r, lod)
        if not lod:
            _hedge(m, b, roads, bx, hs, r, lod, waste)
            _clothesline(m, b, roads, bx, hs, r, waste)


def place(cell):
    r = rng(cell, "place")
    roads, (bx, hs) = _roads(), _guards(cell)
    out = []

    def put(name, x, y, rot, dz=.0, scale=1.0):
        if not _free(x, y, roads, bx, hs, 1.0): return
        out.append((name, x, y, ground(x, y) + dz, rot, scale))

    for bid in ("w442498502", "w442491614", "w442491659"):
        b = D.by_id.get(bid)
        if not b: continue
        fe = _front(b)
        if not fe: continue
        rd, mid, n, u, elen = fe
        put("furniture/bin_steel", mid[0] + n[0] * 2.0 + u[0] * 2.5, mid[1] + n[1] * 2.0 + u[1] * 2.5,
            math.degrees(math.atan2(-n[1], -n[0])), .06)
    # parked cars belong to the shared vehicles module (kerb rows on every mapped road);
    # placing our own here only put them on verges in front of front doors.
    return out