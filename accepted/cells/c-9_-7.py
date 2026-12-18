"""c-9_-7: the tennis court at the edge of the Belovoditsa villas.
Chain-link fence with a dark-green windscreen band around the mapped pitch, a gate
gap to the north-east, a worn gravel path from the gate to the service road, benches
and a bin by the court, clothes lines in two gardens, gravel aprons before the two
garage rows. All heights from ground(x, y); nothing in the traffic lane."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces

CELL = "c-9_-7"
FENCE_H = 3.3            # tennis fence height
SCREEN0, SCREEN1 = .35, 2.65     # windscreen band bottom / top
POST_STEP, POST_R = 3.0, .04
GATE_W = 2.8
PATH_W = 1.2
APRON_D = 4.5            # gravel apron depth in front of garages
GREEN = "#31493b"        # windscreen, dark and muted
METAL = "#8f9295"
CLOTH = ["#cfd4d6", "#b8c4cc", "#d6c8b8", "#a8b0a0", "#c2a8a8"]


def _class_at(sf, q):
    q = q if isinstance(q, Point) else Point(*q)
    for k, g in sf.items():
        if k in ("building", "cut"): continue
        try:
            if g.contains(q): return k
        except Exception: pass
    return None


def _open(sf, q, ok=("yard", "grass", "bare", "path_paved")):
    return _class_at(sf, q) in ok


def _pitch(cell):
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=pitch" and (a.get("tags") or {}).get("sport") == "tennis":
            return Polygon([tuple(p[:2]) for p in a["ring"]])
    return None


def _densify(ring, step=.5):
    """Closed polyline densified to ~step, with cumulative arc lengths."""
    p = np.array(list(ring))
    if np.hypot(*(p[0] - p[-1])) > 1e-6: p = np.vstack([p, p[:1]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    out = []
    for i in range(len(p) - 1):
        L = s[i + 1] - s[i]; n = max(1, int(L / step))
        for k in range(n):
            out.append(p[i] + (p[i + 1] - p[i]) * (k / n))
    return np.array(out), s[-1]


def _at(pts, total, s):
    """Point and direction at arc length s of the densified closed polyline."""
    s = s % total
    i = int(np.searchsorted(np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))], s)) - 1
    i = max(0, min(i, len(pts) - 2))
    return pts[i]


def _exclusions(cell):
    """Buildings and traffic lanes of every road near the cell, like the checker."""
    from ks import roads as RO
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    geoms = [b.poly().buffer(.5) for b in D.buildings if b.poly().intersects(near)]
    for r in RO.drivable():
        if r.get("tunnel") or r.get("bridge"): continue
        L = RO.line(r)
        if L.intersects(near): geoms.append(L.buffer(r["width"] / 2 + .3, cap_style=2))
    return shapely.union_all(geoms) if geoms else shapely.Point(1e9, 1e9)


def _bad(exc, p):
    return bool(exc.contains(Point(float(p[0]), float(p[1]))))


def _court_frame(cell):
    """Densified fence polyline around the pitch + the gate point, or None."""
    pitch = _pitch(cell)
    if pitch is None: return None
    exc = _exclusions(cell)
    ring = shapely.Polygon(pitch.exterior).buffer(1.0, join_style=2).exterior.coords
    pts, total = _densify(ring)
    # gate: on the north edge near the NE corner, facing the service road to the east
    ne = max(pitch.exterior.coords, key=lambda p: p[0] + p[1])
    tgt = np.array(ne) + np.array([2.0, 1.0])
    cs = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    ok = np.array([not exc.buffer(.4).contains(Point(float(p[0]), float(p[1]))) for p in pts])
    if not ok.any(): return None
    d = np.where(ok, np.hypot(*(pts - tgt).T), 1e9)
    s_gate = float(cs[int(np.argmin(d))])
    return pts, total, s_gate, exc


def _fence_run(m, pts, total, s0, s1, exc):
    """Fence from arc s0 to s1 along the closed polyline: posts + windscreen + top rail.
    Segments that would stand in a building or on the road are left out."""
    span = (s1 - s0) % total
    n = max(1, round(span / POST_STEP))
    prev = None
    for k in range(n + 1):
        s = s0 + span * k / n
        p = _at(pts, total, s)
        if _bad(exc, p):
            prev = None; continue
        if prev is not None:
            za, zb = ground(*prev), ground(*p)
            # windscreen band, both faces so it reads from inside and outside
            m.quad("metal", [prev[0], prev[1], za + SCREEN0], [p[0], p[1], zb + SCREEN0],
                   [p[0], p[1], zb + SCREEN1], [prev[0], prev[1], za + SCREEN1], color=GREEN)
            m.quad("metal", [p[0], p[1], za + SCREEN0], [prev[0], prev[1], zb + SCREEN0],
                   [prev[0], prev[1], zb + SCREEN1], [p[0], p[1], za + SCREEN1], color=GREEN)
            m.tube("metal", [[prev[0], prev[1], za + FENCE_H], [p[0], p[1], zb + FENCE_H]], .025, 4, METAL)
        z = ground(*p)
        m.box("metal", (float(p[0]), float(p[1]), z + FENCE_H / 2), (.08, .08, FENCE_H), 0, METAL)
        prev = p


def _court(m, sf, cell):
    fr = _court_frame(cell)
    if fr is None: return None
    pts, total, s_gate, exc = fr
    gp = _at(pts, total, s_gate)
    # fence all around except the gate
    _fence_run(m, pts, total, s_gate + GATE_W / 2, s_gate - GATE_W / 2 + total, exc)
    # heavier gate posts + one leaf standing open
    for sgn in (-1, 1):
        p = _at(pts, total, s_gate + sgn * GATE_W / 2)
        if _bad(exc, p): continue
        z = ground(*p)
        m.box("metal", (float(p[0]), float(p[1]), z + (FENCE_H + .15) / 2), (.11, .11, FENCE_H + .15), 0, "#7c7f82")
    p0 = _at(pts, total, s_gate - GATE_W / 2)
    if not _bad(exc, p0):
        za = ground(*p0)
        leaf = np.array([p0[0] + GATE_W * .8, p0[1] + GATE_W * .45])     # swung open towards the road
        if not _bad(exc, leaf):
            m.quad("metal", [p0[0], p0[1], za + .3], [leaf[0], leaf[1], ground(*leaf) + .3],
                   [leaf[0], leaf[1], ground(*leaf) + SCREEN1], [p0[0], p0[1], za + SCREEN1], color=GREEN)
            m.quad("metal", [leaf[0], leaf[1], za + .3], [p0[0], p0[1], ground(*leaf) + .3],
                   [p0[0], p0[1], ground(*leaf) + SCREEN1], [leaf[0], leaf[1], za + SCREEN1], color=GREEN)
    # worn gravel path: gate -> service road
    road = None
    for r in D.in_cell("roads", cell):
        L = LineString([q[:2] for q in r["pts"]])
        if L.distance(Point(gp)) < (road[0] if road else 1e9): road = (L.distance(Point(gp)), L, r.get("width", 4.0))
    if road and road[0] < 30:
        d0, L, w = road
        q = L.interpolate(L.project(Point(gp)))
        a = np.array(gp); b = np.array([q.x, q.y])
        u = (b - a) / (np.linalg.norm(b - a) or 1)
        mid = (a + b) / 2 + np.array([-u[1], u[0]]) * rng(cell, "path").uniform(-1.2, 1.2)
        end = b - u * (w / 2 + .2)                            # stop at the road edge
        m.ribbon("gravel", [tuple(a), tuple(mid), tuple(end)], PATH_W, lambda xs, ys: ground(xs, ys) + .02)
    return gp


def _apron(m, sf, bid):
    """Gravel apron in front of a garage row: along the edge nearest a road."""
    b = D.by_id[bid]
    ring = [tuple(p[:2]) for p in b["ring"]]
    best = None
    for r in D.in_cell("roads", b["cell"]):
        L = LineString([q[:2] for q in r["pts"]])
        for i in range(len(ring)):
            p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            mid = (p + q) / 2
            d = L.distance(Point(mid))
            if best is None or d < best[0]: best = (d, p, q, L)
    if best is None or best[0] > 25: return
    d, p, q, L = best
    e = q - p; e = e / np.linalg.norm(e)
    n = np.array([e[1], -e[0]])
    mid = (p + q) / 2
    rp = L.interpolate(L.project(Point(mid)))
    if n @ (np.array([rp.x, rp.y]) - mid) < 0: n = -n       # apron on the road side
    c = np.array(b["centre"][:2])
    if n @ (mid - c) < 0: n = -n
    a, b2 = p + n * .15, p + n * APRON_D
    c, d2 = q + n * APRON_D, q + n * .15
    if not _open(sf, (a + b2) / 2) or not _open(sf, (c + d2) / 2): return
    m.polygon("gravel", [tuple(a), tuple(b2), tuple(c), tuple(d2)], lambda xs, ys: ground(xs, ys) + .02)


def _clothes_line(m, base, t, r):
    """Two steel poles, a sagging wire, a few pieces of laundry."""
    h = 2.1
    p1 = base - np.array(t) * 2.9; p2 = base + np.array(t) * 2.9
    for p in (p1, p2):
        z = ground(*p)
        m.tube("metal", [[p[0], p[1], z], [p[0], p[1], z + h]], .028, 5, METAL)
    z1, z2 = ground(*p1) + h, ground(*p2) + h
    mid = [(p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, min(z1, z2) - .14]
    m.tube("metal", [[p1[0], p1[1], z1], mid, [p2[0], p2[1], z2]], .007, 4, "#6a6d70")
    for k in range(r.randint(2, 4)):
        u = r.uniform(-2.2, 2.2)
        q = base + np.array(t) * u
        top = min(z1, z2) - .14 * (1 - (u / 2.9) ** 2)
        wdt, hgt = r.uniform(.75, 1.05), r.uniform(.95, 1.35)
        side = np.array([-t[1], t[0]]) * .02
        col = CLOTH[r.randrange(len(CLOTH))]
        zb = top - hgt
        m.quad("fabric", [q[0] - side[0] - t[0] * wdt / 2, q[1] - side[1] - t[1] * wdt / 2, top],
               [q[0] - side[0] + t[0] * wdt / 2, q[1] - side[1] + t[1] * wdt / 2, top],
               [q[0] + side[0] + t[0] * wdt / 2, q[1] + side[1] + t[1] * wdt / 2, zb],
               [q[0] + side[0] - t[0] * wdt / 2, q[1] + side[1] - t[1] * wdt / 2, zb], color=col)
        m.quad("fabric", [q[0] + side[0] - t[0] * wdt / 2, q[1] + side[1] - t[1] * wdt / 2, top],
               [q[0] + side[0] + t[0] * wdt / 2, q[1] + side[1] + t[1] * wdt / 2, top],
               [q[0] + side[0] + t[0] * wdt / 2, q[1] + side[1] + t[1] * wdt / 2, zb],
               [q[0] + side[0] - t[0] * wdt / 2, q[1] + side[1] - t[1] * wdt / 2, zb], color=col)


def _line_in_garden(m, sf, bid):
    """Clothes line in the first open garden spot around a house."""
    b = D.by_id[bid]; c = np.array(b["centre"][:2])
    r = rng(bid, "cl")
    for ang in np.arange(0, 2 * math.pi, math.pi / 6):
        for d in (8, 11, 14):
            q = c + np.array([math.cos(ang), math.sin(ang)]) * d
            if not _open(sf, q, ok=("yard", "grass", "bare")): continue
            t = np.array([math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)])
            _clothes_line(m, q, t, r)
            return


def build(cell, m, lod):
    if lod: return                                          # court details: near view only
    sf = surfaces(cell)
    gp = _court(m, sf, cell)
    for bid in ("m1657617085", "w493769946"):
        _apron(m, sf, bid)
    for bid in ("w169801299", "w493769969"):
        _line_in_garden(m, sf, bid)


def place(cell):
    sf = surfaces(cell)
    fr = _court_frame(cell)
    gp = _at(fr[0], fr[1], fr[2]) if fr is not None else None
    if gp is not None:
        for off in ((2.8, .4), (3.6, 1.2), (2.2, 1.8), (4.2, .2), (3.0, -1.2)):
            q = np.array(gp) + np.array(off)
            c = _class_at(sf, q)
            if c not in ("yard", "grass", "bare", "pavement", "path_paved"): continue
            x, y = float(q[0]), float(q[1])
            rz = .13 if c in ("pavement", "path_paved") else .06
            rot = math.degrees(math.atan2(float(gp[1]) - y, float(gp[0]) - x))     # bench faces the gate
            yield "furniture/bench", x, y, ground(x, y) + rz, rot, 1.0
            bx, by = x + 1.3, y + .5
            if _open(sf, (bx, by), ok=("yard", "grass", "bare", "pavement", "path_paved")):
                yield "furniture/bin_steel", bx, by, ground(bx, by) + (.13 if c in ("pavement", "path_paved") else .06), 0.0, 1.0
            break
    # shrubs along the court fence and a few in the gardens
    r = rng(cell, "shrub")
    pitch = _pitch(cell)
    if pitch is not None:
        exc = _exclusions(cell)
        for k in range(6):
            s = r.uniform(0, 1)
            # a point just outside the south / west fence
            q = np.array(pitch.exterior.coords[int(s * (len(pitch.exterior.coords) - 1))])
            q = q + (np.array(pitch.centroid.coords[0]) - q) * -.06
            if _bad(exc, q) or not _open(sf, q): continue
            x, y = float(q[0]), float(q[1])
            yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.8, 1.2)