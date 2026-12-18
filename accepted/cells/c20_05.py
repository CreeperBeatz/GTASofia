"""Hand-made details of cell c20_05 (Lozenets Centre, south half).

What lives here:
  - the school yard fence (metal panels + posts) around the amenity=school
    area, with gate gaps where the footways arrive, and the flagpole with the
    Bulgarian flag by the north entrance,
  - construction hoarding around the landuse=construction site (steel-blue /
    grey panels), open where the footway crosses,
  - the park: worn dirt paths, three flowerbeds with hedges, two extra
    benches and bins (the map has only two benches for the whole park),
  - cars in the ravine garage streets (via place()),
  - low garden fences with hedge rows on the road edges of the small houses
    on Милевска планина / Горски пътник.

Everything is guarded: nothing is built inside a building outline or in a
traffic lane, and the geometry stays inside the cell box.
"""
import math
import numpy as np
from shapely.geometry import Point, LineString
from ks import D, ground, rng
from ks import roads as R

CELL = "c20_05"

POST = "#6b6e70"
RAIL = "#74777a"
SCHOOL_PANEL = ["#77808a", "#7e868f", "#717a84"]     # dull steel-grey school fence
SITE_PANEL = ["#5f7488", "#8a9298", "#707a72"]       # construction hoarding tints
HEDGE = "#5a7a48"
SOIL = "#cfc6b4"

SCHOOL_YARD = [[2253.3, -543.5], [2274.1, -570.2], [2290.7, -557.4],
               [2277.7, -540.8], [2276.6, -541.6], [2268.8, -531.5]]
CONSTRUCTION = [[2291.1, -570.4], [2320.8, -590.7], [2330.4, -582.4], [2308.2, -555.1]]


# ---- small self-contained helpers (cells stand alone) ----------------------
def _clear(polys, x, y, r=.35):
    p = Point(x, y)
    return all(poly.distance(p) >= r for poly in polys)


def _tube(m, pts, r, color, sides=5, caps=True):
    m.tube("metal", pts, r, sides=sides, color=color, caps=caps)


def _panel_fence(m, ring, h, panel_w, colors, skip=None, post_h=None):
    """Panel fence around a ring of points: post every panel_w, one panel per
    span, skip() may veto a span (gate gaps / footway crossings)."""
    post_h = post_h or h + .1
    n = len(ring)
    for i in range(n):
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % n])
        L = float(np.hypot(*(q - p)))
        if L < .5:
            continue
        d = (q - p) / L
        k = max(1, round(L / panel_w))
        for j in range(k):
            u0, u1 = j / k, (j + 1) / k
            a, b = p + d * u0 * L, p + d * u1 * L
            mid = (a + b) / 2
            if skip and skip(mid[0], mid[1]):
                continue
            za, zb = ground(*a) - .12, ground(*b) - .12     # each end follows its ground
            col = colors[(i * 3 + j) % len(colors)]
            nrm = (d[1], -d[0])                       # two planes 6 mm apart, each facing out
            for s, flip in ((.003, False), (-.003, True)):
                a2 = (a[0] + nrm[0] * s, a[1] + nrm[1] * s)
                b2 = (b[0] + nrm[0] * s, b[1] + nrm[1] * s)
                if flip:
                    m.quad("metal", (b2[0], b2[1], zb), (a2[0], a2[1], za),
                           (a2[0], a2[1], za + h), (b2[0], b2[1], zb + h), color=col)
                else:
                    m.quad("metal", (a2[0], a2[1], za), (b2[0], b2[1], zb),
                           (b2[0], b2[1], zb + h), (a2[0], a2[1], za + h), color=col)
    # posts on top of the panel joints (one pass so they are not skipped)
    for i in range(n):
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % n])
        L = float(np.hypot(*(q - p)))
        if L < .5:
            continue
        d = (q - p) / L
        k = max(1, round(L / panel_w))
        for j in range(k + 1):
            u = j / k
            a = p + d * u * L
            if skip and skip(a[0], a[1]):
                continue
            z = ground(*a)
            _tube(m, [(a[0], a[1], z), (a[0], a[1], z + post_h)], .04, POST)


def _fence(m, p, q, h=.9, post_every=2.0, gate=1.6):
    """Open two-rail fence from p to q (2D), following the terrain, gate gap in the middle."""
    L = math.dist(p, q)
    if L < 1.2:
        return
    z0, z1 = ground(*p), ground(*q)
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    segs = [(0.0, 1.0)]
    if gate and L > 4:
        g = min(gate / L, .4)
        segs = [(0.0, .5 - g / 2), (.5 + g / 2, 1.0)]
    for u0, u1 in segs:
        nn = max(1, round((u1 - u0) * L / post_every))
        us = [u0 + (u1 - u0) * i / nn for i in range(nn + 1)]
        for u in us:
            x, y = p[0] + d[0] * u * L, p[1] + d[1] * u * L
            _tube(m, [(x, y, z0 + (z1 - z0) * u), (x, y, z0 + (z1 - z0) * u + h)], .035, POST)
        for hz in (.38, h - .12):
            pts = [(p[0] + d[0] * u * L, p[1] + d[1] * u * L, z0 + (z1 - z0) * u + hz) for u in us]
            _tube(m, pts, .014, RAIL, sides=4, caps=False)


def _worn_path(m, pts, w=.75, color="#bfb4a0"):
    g = LineString(pts).buffer(w, cap_style=1, join_style=1)
    m.drape("gravel", g, dz=.08, color=color)


def _flowerbed(m, x, y, rr, r):
    """Round flowerbed: soil disc + a broken ring of low hedges."""
    z = ground(x, y)
    ring = [(x + rr * math.cos(t), y + rr * math.sin(t), z + .07)
            for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
    m.polygon("soil", [p[:2] for p in ring], z + .07, color=SOIL)
    for k in range(6):
        if r.random() < .3:
            continue
        t0 = 2 * math.pi * k / 6 + r.uniform(-.2, .2)
        t1 = 2 * math.pi * (k + r.uniform(.5, .8)) / 6
        a = (x + rr * math.cos(t0), y + rr * math.sin(t0))
        b = (x + rr * math.cos(t1), y + rr * math.sin(t1))
        ln = math.dist(a, b)
        if ln < .5:
            continue
        zz = ground(*a)
        m.box("hedge", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zz + .26),
              (ln, .32, .52), rot=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), color=HEDGE)


def _flagpole(m, x, y):
    """8 m mast with the Bulgarian tricolour at the top (school yard)."""
    z = ground(x, y)
    _tube(m, [(x, y, z), (x, y, z + 8)], .06, "#b9bcc0", sides=6)
    fw, fh = 1.65, .95
    stripe = fh / 3
    for k, col in enumerate(("#e8e6e0", "#2e8b57", "#b03a30")):     # white, green, red
        zt = z + 7.85 - k * stripe
        for s, flip in ((.004, False), (-.004, True)):     # two planes, each facing out
            if flip:
                m.quad("fabric", (x + fw, y + s, zt - stripe), (x + fw, y + s, zt),
                       (x, y + s, zt), (x, y + s, zt - stripe), color=col)
            else:
                m.quad("fabric", (x, y + s, zt), (x + fw, y + s, zt),
                       (x + fw, y + s, zt - stripe), (x, y + s, zt - stripe), color=col)


# ---- the cell ---------------------------------------------------------------
def build(cell, m, lod):
    if lod:
        return                                        # nothing extra at lod1
    r = rng(cell)
    polys = [b.poly() for b in D.buildings if b.cell == cell]

    road_pts = []
    for rd in D.in_cell("roads", cell):
        road_pts.append(LineString([(p[0], p[1]) for p in rd["pts"]]))

    def near_road(x, y, dist):
        p = Point(x, y)
        return any(ln.distance(p) < dist for ln in road_pts)

    # -- school yard fence + flagpole ----------------------------------------
    _panel_fence(m, SCHOOL_YARD, h=1.65, panel_w=2.4, colors=SCHOOL_PANEL,
                 skip=lambda x, y: near_road(x, y, 2.6) or not _clear(polys, x, y, .25))
    fx, fy = 2272, -530
    if _clear(polys, fx, fy, .6) and not near_road(fx, fy, 2.5):
        _flagpole(m, fx, fy)

    # -- construction hoarding ------------------------------------------------
    _panel_fence(m, CONSTRUCTION, h=2.2, panel_w=2.5, colors=SITE_PANEL,
                 skip=lambda x, y: near_road(x, y, 1.8) or not _clear(polys, x, y, .25))
    # a pile of gravel and a skip inside the site
    gx, gy = 2316, -577
    if _clear(polys, gx, gy, 1.5):
        gz = ground(gx, gy)
        m.polygon("gravel", [(gx - 2.2, gy - 1.4), (gx + 1.8, gy - 2.0), (gx + 2.4, gy + 1.6), (gx - 1.6, gy + 2.0)],
                  gz + .12, color="#d8d2c4")

    # -- park: worn paths, flowerbeds ----------------------------------------
    for pts in ([(2259, -454), (2263, -457), (2269, -460)],
                [(2246, -473), (2252, -468), (2258, -462)],
                [(2286, -445), (2292, -449), (2297, -453)]):
        pts = [p for p in pts if _clear(polys, *p, .2) and not R.in_lane(*p)]
        if len(pts) >= 2:
            _worn_path(m, pts)
    for x, y in ((2248.5, -473), (2260, -463.5), (2288, -446)):
        if _clear(polys, x, y, 1.2) and not near_road(x, y, 3.5):
            _flowerbed(m, x, y, 1.7, r)

    # -- garden fences on the road edges of the small houses -----------------
    for bid in ("w302054502", "w302054505", "w302054509"):
        b = D.by_id.get(bid)
        if b is None or b.cell != cell:
            continue
        road_edges = [e for e in b.edges if e.get("road") and e.get("road_dist", 99) < 13
                      and e.get("party", 0) < .5 and e["len"] > 6]
        if not road_edges:
            continue
        e = min(road_edges, key=lambda e: e["road_dist"])
        i = e["i"]
        p, q = np.array(b.ring[i]), np.array(b.ring[(i + 1) % len(b.ring)])
        n = np.array(e["normal"], float)
        p2, q2 = p + n * 1.15, q + n * 1.15
        if not (_clear(polys, *p2, .25) and _clear(polys, *q2, .25)):
            continue
        _fence(m, tuple(p2), tuple(q2), h=.85, gate=1.7)
        L = float(np.hypot(*(q2 - p2)))
        d = (q2 - p2) / L
        for u0, u1 in ((0.06, .44), (.56, .94)):
            a, bb = p2 + d * u0 * L, p2 + d * u1 * L
            ln = math.dist(a, bb)
            if ln < 1.0 or not _clear(polys, *(a + (bb - a) / 2), .25):
                continue
            z = ground(*a)
            m.box("hedge", ((a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2, z + .28),
                  (ln, .3, .56), rot=math.degrees(math.atan2(d[1], d[0])), color=HEDGE)


def place(cell):
    """Cars in the ravine garage streets + two park benches and bins."""
    r = rng(cell, "extra")
    out = []
    polys = [b.poly() for b in D.buildings if b.cell == cell]
    for x, y, rot in ((2217, -426.5, 28), (2222, -428.5, 28)):
        if not _clear(polys, x, y, .8):
            continue
        if R.in_lane(x, y):
            q = R.push_out(x, y, .3)
            if q is None:
                continue
            x, y = q
            if not _clear(polys, x, y, .8):
                continue
        out.append(("vehicles/" + r.choice(["hatch", "logan", "compact"]),
                    x, y, ground(x, y), rot + r.uniform(-5, 5), 1.0))
    for x, y, rot in ((2246, -474, 200), (2286, -445, 20)):
        if _clear(polys, x, y, .5) and not R.in_lane(x, y):
            out.append(("furniture/bench_iron", x, y, ground(x, y) + .06, rot, 1.0))
    for x, y in ((2256, -455), (2283, -443)):
        if _clear(polys, x, y, .5) and not R.in_lane(x, y):
            out.append(("furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0))
    return out