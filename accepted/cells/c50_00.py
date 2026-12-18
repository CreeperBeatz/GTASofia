"""Cell c50_00 (Druzhba 1, south edge): the crossroad of бул. Христофор Колумб /
Проф. Цветан Лазаров / Капитан Димитър Списаревски with its grass medians, the
8-floor бл.115 at the north corner, the MotoExpert repair shop, and the 110 kV
line with its three lattice pylons that no shared module builds.  Here: the
pylons with sagging conductors, the two billboards facing the road, gravel
desire-lines across the medians at the crossings, and a concrete apron in
front of the repair shop."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

GRAVEL_Z = 0.02
APRON_Z = 0.10
PYLONS = ((8273.0, -1460.0), (8323.0, -1490.0), (8325.0, -1522.0))
LINE_ENDS = ((8198.0, -1368.0), (8438.0, -1659.0))     # mapped 110 kV way, both ends
BILLBOARDS = ((8391.0, -1555.0), (8303.0, -1567.0))
AD_COLS = ("#b23a2c", "#2f5c9e", "#d99b28", "#3d7a50", "#b8b2a4", "#7a4f8e")
AD_BAND = ("#e8e4da", "#26343f", "#e8e4da", "#f0d9a8", "#dfe3e6", "#e8e4da")


def _pylon(m, x, y, z, h=30.0):
    """lattice pylon: four tapered legs with X-bracing, two triangular
    crossarms with insulator strings, a peak mast on top"""
    base, top = 2.2, 0.9
    STEEL = "#6e6a62"
    HT = h * 0.88
    def legw(zz):
        return base + (top - base) * min(zz, HT) / HT
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        m.tube("metal_dark", [(x + sx * base, y + sy * base, z - 0.1),
                              (x + sx * top, y + sy * top, z + HT)], 0.12, 5, STEEL)
    zs = [h * f for f in (0.02, 0.22, 0.42, 0.62, 0.88)]
    faces = (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))
    for z0, z1 in zip(zs, zs[1:]):
        w0, w1 = legw(z0), legw(z1)
        for (ax, ay), (bx, by) in faces:
            A = (x + ax * w0, y + ay * w0, z + z0)
            B = (x + bx * w0, y + by * w0, z + z0)
            C = (x + bx * w1, y + by * w1, z + z1)
            Dq = (x + ax * w1, y + ay * w1, z + z1)
            m.tube("metal_dark", [A, B], 0.05, 4, STEEL)
            m.tube("metal_dark", [A, C], 0.035, 4, STEEL)
            m.tube("metal_dark", [B, Dq], 0.035, 4, STEEL)
    for zz, aw, co in ((h * 0.62, 3.6, 2.9), (h * 0.82, 2.9, 2.2)):
        for s in (-1, 1):
            m.tube("metal_dark", [(x, y, z + zz), (x + s * aw, y, z + zz)], 0.07, 5, STEEL)
            m.tube("metal_dark", [(x + s * top * 0.6, y, z + zz + 1.5),
                                  (x + s * aw, y, z + zz)], 0.045, 4, STEEL)
            for f in (0.45, 0.75):
                m.tube("metal_dark", [(x + s * aw * f, y, z + zz),
                                      (x + s * aw * f, y, z + zz + 1.5 * (1 - f) + 0.12)], 0.035, 4, STEEL)
            m.tube("metal_dark", [(x + s * co, y, z + zz), (x + s * co, y, z + zz - 0.55)],
                   0.09, 6, "#5d6b60")                       # insulator string
    m.tube("metal_dark", [(x - top, y - top, z + HT), (x, y, z + h + 1.6)], 0.05, 4, STEEL)
    m.tube("metal_dark", [(x + top, y + top, z + HT), (x, y, z + h + 1.6)], 0.05, 4, STEEL)


def _span(m, a, b, r, offs=(-2.9, 2.9), sag=0.032):
    """two conductors from a to b (x, y, z of the attachment), with sag"""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 1:
        return
    px, py = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
    for off in offs:
        pts = []
        n = 8
        for i in range(n + 1):
            t = i / n
            x = a[0] + (b[0] - a[0]) * t + px * off
            y = a[1] + (b[1] - a[1]) * t + py * off
            z = a[2] + (b[2] - a[2]) * t - sag * L * math.sin(math.pi * t)
            pts.append((x, y, z))
        m.tube("metal_dark", pts, 0.035, 4, "#5f5b54")


def _billboard(m, x, y, z, rot, r):
    """rot = degrees of the direction the ad face looks (towards the road)"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))   # facing
    ax, ay = -sa, ca                                                     # panel axis
    for t in (-2.4, 2.4):
        px, py = x + ax * t, y + ay * t
        m.tube("metal_dark", [(px, py, z - 0.05), (px, py, z + 3.8)], 0.10, 6, "#71695f")
    ci = r.randrange(len(AD_COLS))
    col, band = AD_COLS[ci], AD_BAND[ci]
    hw, h0, h1, lean = 3.0, 3.6, 6.4, 0.30        # the top leans 30 cm away

    def P(s, zz, off):
        o = off - lean * (zz - h0) / (h1 - h0)
        return (x + ax * s * hw + ca * o, y + ay * s * hw + sa * o, z + zz)

    m.quad("metal", P(-1, h0, 0.0), P(1, h0, 0.0), P(1, h1, 0.0), P(-1, h1, 0.0))

    def both(a, b, c, d, color):        # both windings: always visible, one side
        m.quad("flat", a, b, c, d, color=color)
        m.quad("flat", a, d, c, b, color=color)

    # ad face looks at the road, dull back faces away; 4 cm out of the core
    both(P(-1, h0, 0.045), P(1, h0, 0.045), P(1, h1, 0.045), P(-1, h1, 0.045), col)
    both(P(-1, h0, -0.045), P(1, h0, -0.045), P(1, h1, -0.045), P(-1, h1, -0.045), "#8f8b82")
    # a lighter band across the upper part, like a real printed ad
    both(P(-1, h1 - 1.5, 0.075), P(1, h1 - 1.5, 0.075), P(1, h1 - 0.25, 0.075),
         P(-1, h1 - 0.25, 0.075), band)
    m.tube("metal_dark", [P(-1, h0, 0.0), P(1, h0, 0.0)], 0.06, 4, "#71695f")


def _obstacles(cell, roads=True):
    x0, y0, x1, y1 = cell_box(cell).bounds
    obs = [Polygon(b["ring"]).buffer(0.4) for b in D.buildings
           if x0 - 60 <= b["centre"][0] <= x1 + 60 and y0 - 60 <= b["centre"][1] <= y1 + 60]
    if roads:
        for rd in D.in_cell("roads", cell):
            if rd["kind"] == "footway":
                continue
            w = rd.get("width") or 3.0
            obs.append(LineString([(p[0], p[1]) for p in rd["pts"]]).buffer(w / 2 + 0.5))
    return shapely.union_all(obs)


def _ribbon(m, pts, w, mat, tint, dz, step, r, obs, cb):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(cb).difference(obs)
    for gg in getattr(g, "geoms", [g]):
        if not gg.is_empty and gg.area > 0.5:
            m.drape(mat, gg, dz, step, tint)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    cb = cell_box(cell)
    obs = _obstacles(cell)

    # 110 kV pylons and conductors (two levels: lower and upper crossarm)
    LEVELS = ((0.62, 2.9), (0.82, 2.2))
    tops = [[] for _ in LEVELS]
    for (x, y) in PYLONS:
        z = ground(x, y)
        if lod == 0:
            _pylon(m, x, y, z)
        for li, (fr, _off) in enumerate(LEVELS):
            tops[li].append((x, y, z + fr * 30.0 - 0.55))
    for li, (_fr, off) in enumerate(LEVELS):
        for a, b in zip(tops[li], tops[li][1:]):
            _span(m, a, b, r, (-off, off))
        # stubs towards the mapped line ends, clipped at the cell border
        for end, last in ((LINE_ENDS[0], tops[li][0]), (LINE_ENDS[1], tops[li][-1])):
            ln = LineString([last[:2], end])
            cut = ln.intersection(cb.boundary)
            q = None
            if cut is not None and not cut.is_empty:
                q = max(getattr(cut, "geoms", [cut]), key=lambda g: math.dist(g.coords[0], last[:2]))
            far = q.coords[0] if q is not None else end
            _span(m, last, (far[0], far[1], last[2]), r, (-off, off))

    # billboards facing the nearest road
    roads = [rd for rd in D.in_cell("roads", cell) if rd["kind"] != "footway"]
    for (x, y) in BILLBOARDS:
        best, bd = None, 1e9
        for rd in roads:
            ln = LineString([(p[0], p[1]) for p in rd["pts"]])
            d = ln.distance(Point(x, y))
            if d < bd:
                bd, best = d, ln.interpolate(ln.project(Point(x, y)))
        rot = math.degrees(math.atan2(best.y - y, best.x - x)) if best else 0.0
        _billboard(m, x, y, ground(x, y), rot, r)

    # gravel desire-lines across the medians at the crossings
    for p in D.points.get("crossing", []):
        if p.get("cell") != cell:
            continue
        rd_dir = p.get("road_dir")
        if rd_dir is None:
            continue
        a = math.radians(rd_dir + 90)
        x, y = p["x"], p["y"]
        pts = [(x - math.cos(a) * 11, y - math.sin(a) * 11), (x + math.cos(a) * 11, y + math.sin(a) * 11)]
        _ribbon(m, pts, 1.8, "gravel", "#c3b9a3", GRAVEL_Z, step, r, obs, cb)

    # concrete apron in front of the repair shop, on its two street sides
    b = D.by_id["w1058640915"]
    ring = b["ring"]
    obs2 = _obstacles(cell, roads=False)
    for i in (0, 1):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        u, n = (dx / L, dy / L), (dy / L, -dx / L)
        poly = Polygon([(p[0], p[1]), (q[0], q[1]),
                        (q[0] + n[0] * 3.0, q[1] + n[1] * 3.0), (p[0] + n[0] * 3.0, p[1] + n[1] * 3.0)])
        poly = poly.difference(obs2)
        for rd in D.in_cell("roads", cell):
            if rd["kind"] == "footway":
                continue
            w = rd.get("width") or 3.0
            poly = poly.difference(LineString([(pp[0], pp[1]) for pp in rd["pts"]]).buffer(w / 2 + 0.3))
        for gg in getattr(poly, "geoms", [poly]):
            if not gg.is_empty and gg.area > 0.5:
                m.drape("concrete", gg, APRON_Z, step, "#a9a59d")


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "props")
    cb = cell_box(cell)
    hs = [Polygon(b["ring"]) for b in D.buildings if b["cell"] == cell]

    def ok(x, y, margin=1.5):
        if not cb.buffer(-margin).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, 0.4):
            return False
        return not any(p.covers(Point(x, y)) for p in hs)

    # a bin and a bench by the repair shop door, on the apron side
    b = D.by_id["w1058640915"]
    p, q = b["ring"][0], b["ring"][1]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    n = (dy / L, -dx / L)
    x, y = (p[0] + q[0]) / 2 + n[0] * 2.2, (p[1] + q[1]) / 2 + n[1] * 2.2
    if ok(x, y, 1.0):
        yield "furniture/bin_steel", round(x, 2), round(y, 2), round(ground(x, y) + 0.05, 2), round(r.uniform(0, 360), 1), 1.0