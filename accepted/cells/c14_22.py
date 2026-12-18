"""c14_22 - the junction cell: Pirotska x Dimitar Petkov, Zone B-18 towers and the
school building site of the Ronald Lauder school.

What this file adds on top of the generic modules:
  - the open west side of the Dimitar Petkov market: loose stalls with faded
    striped awnings, crates and sacks (the florists' row keeps its own shops);
  - the construction hoarding of the new school + kindergarten site
    (1064,2878-1157,2976): grey panels on posts, a tower crane, pipes and a container;
  - worn dirt from the panel-block doors towards the pavement, a bench by the
    tram curve and bins by the market.
Everything is placed from map data and never stands in a lane or a building.
"""
import math
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ palette
HOARD = ("#98a2a8", "#8d979e", "#a2aaae", "#93a0a6", "#7e8a94", "#8b95a0", "#9aa5a4")
HOARD_BASE = "#a9a49a"
BAND = ("#5f7d99", "#9a5748", "#6d8a5c", "#8a7d52")     # faded builder banners on some panels
CRANE = "#b8a53c"
WOOD = "#8a6f52"
STALL_CLOTH = ("#b0503c", "#c8bfa8", "#5c7690", "#b8863c", "#6d8a5c")
CRATE = ("#7c9a4c", "#b05a40", "#c8a24c", "#6d8a5c")


def _cellpoly(cell):
    return sbox(*D.cells[cell]["bounds"])


def _obstacles(cell):
    """Buildings and tram corridors to keep away from."""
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
    """True when the whole rectangle (half sizes hu, hv, rotated) clears road, building and tram."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for u, v in ((-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv), (hu, 0), (-hu, 0), (0, hv), (0, -hv)):
        if not _ok(x + u * c - v * s, y + u * s + v * c, blds, tram, lane_m=lane_m, bld_pad=bld_pad, tram_pad=5):
            return False
    return True


# ------------------------------------------------------------------ site hoarding
def _hoard(m, ring, r, h=2.15, skip_edges=(), laneU=None, hs=None):
    """Panels on posts around a polygon; a dark gap and a post show between panels.
    Some panels carry a faded builder banner on the street-facing side."""
    n = len(ring)
    rcx = sum(p[0] for p in ring) / n
    rcy = sum(p[1] for p in ring) / n
    for i in range(n):
        if i in skip_edges:
            continue
        a, b = ring[i], ring[(i + 1) % n]
        L = math.dist(a, b)
        if L < 1.2:
            continue
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        nseg = max(1, round(L / 2.5))
        slot = L / nseg
        for k in range(nseg):
            x0, y0 = a[0] + (b[0] - a[0]) * (k * slot / L), a[1] + (b[1] - a[1]) * (k * slot / L)
            x1, y1 = a[0] + (b[0] - a[0]) * ((k + 1) * slot / L), a[1] + (b[1] - a[1]) * ((k + 1) * slot / L)
            x0 += (x1 - x0) * .045; y0 += (y1 - y0) * .045
            x1 -= (x1 - x0) * .045; y1 -= (y1 - y0) * .045
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            if laneU is not None and min(laneU.distance(Point(x0, y0)), laneU.distance(Point(mx, my)), laneU.distance(Point(x1, y1))) < .5:
                continue
            if hs is not None and any(hs.contains(Point(px, py)) for px, py in ((x0, y0), (mx, my), (x1, y1))):
                continue
            z = ground(mx, my)
            hh = h + r.uniform(-.07, .04)
            m.box("flat", (mx, my, z + hh / 2 + .12), (math.dist((x0, y0), (x1, y1)), .05, hh), rot=ang, color=r.choice(HOARD), bottom=False)
            m.box("concrete", (mx, my, z + .1), (math.dist((x0, y0), (x1, y1)), .18, .2), rot=ang, color=HOARD_BASE)
            px, py = x0, y0   # post at the (shrunk) slot start
            m.box("metal_dark", (px, py, ground(px, py) + (h + .25) / 2), (.09, .09, h + .25), color="#5f6468")
            if r.uniform(0, 1) < .3:      # a faded builder banner, 3 cm off the panel face
                lb = math.dist((x0, y0), (x1, y1))
                nx, ny = -(y1 - y0), x1 - x0
                nl = math.hypot(nx, ny) or 1
                nx, ny = nx / nl, ny / nl
                if (mx - rcx) * nx + (my - rcy) * ny < 0:
                    nx, ny = -nx, -ny
                m.box("flat", (mx + nx * .06, my + ny * .06, z + 1.75), (lb * .9, .02, .42), rot=ang, color=r.choice(BAND))


def _crane(m, x, y, h=40.0, jib=26.0, rot=200.0):
    """A tower crane: lattice mast, cab, jib with tie, counter-jib, hook."""
    z = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v, w: (x + u * c - v * s, y + u * s + v * c, z + w)
    m.box("concrete", (x, y, z + .25), (3.4, 3.4, .5), rot=rot, color="#a5a199")
    q = .8
    for u, v in ((-q, -q), (q, -q), (q, q), (-q, q)):
        m.tube("metal", [P(u, v, .4), P(u, v, h)], .07, 5, CRANE)
    for w in range(4, int(h), 4):
        for a, b in (((-q, -q), (q, -q)), ((q, -q), (q, q)), ((q, q), (-q, q)), ((-q, q), (-q, -q))):
            m.tube("metal", [P(a[0], a[1], w), P(b[0], b[1], w)], .045, 4, CRANE)
    m.box("flat", P(0, 0, h + .9), (2.0, 1.6, 1.8), rot=rot, color="#c0b452")
    m.tube("metal", [P(0, 0, h), P(0, 0, h + 3.2)], .09, 5, CRANE)
    m.tube("metal", [P(0, 0, h + .2), P(jib, 0, h + .2)], .11, 5, CRANE)
    m.tube("metal", [P(0, 0, h + 3.1), P(jib * .55, 0, h + .35)], .035, 4, "#777044")
    m.tube("metal", [P(0, 0, h + 3.1), P(-9, 0, h + .35)], .035, 4, "#777044")
    m.tube("metal", [P(0, 0, h + .2), P(-9, 0, h + .2)], .10, 5, CRANE)
    m.box("concrete", P(-8.4, 0, h - .4), (1.8, 1.1, 1.6), rot=rot, color="#8f8b82")
    m.tube("metal_dark", [P(jib * .7, 0, h + .1), P(jib * .7, 0, h - 14)], .02, 4, "#4c4a44")
    m.box("metal_dark", P(jib * .7, 0, h - 14.4), (.3, .3, .5), rot=rot, color="#55524a")


def _site_stuff(m, poly, r, hs=None):
    """Pipes, blocks and a container lying inside a construction plot."""
    g = poly
    cx, cy = g.centroid.x, g.centroid.y
    for k in range(4):
        a = r.uniform(0, 6.28); d = r.uniform(0, min(g.length, 60) * .16)
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        if not g.contains(Point(x, y)) or R.in_lane(x, y, .5):
            continue
        if hs is not None and hs.buffer(1.5).contains(Point(x, y)):
            continue
        z = ground(x, y)
        if k == 0:
            for i in range(3):
                m.tube("concrete", [(x - 1.2, y, z + .3 + (0 if i < 2 else .78)), (x + 1.2, y, z + .3 + (0 if i < 2 else .78))], .38, 8, "#a8a49a")
        elif k == 1:
            m.box("concrete", (x, y, z + .5), (2.4, 1.2, 1.0), rot=r.uniform(0, 180), color="#b0aca0")
        elif k == 2:
            m.box("flat", (x, y, z + 1.3), (6.0, 2.4, 2.5), rot=r.uniform(0, 180), color="#7d8890")
        else:                                        # sand heap with a mixer track
            m.box("soil", (x, y, z + .35), (3.0, 2.2, .7), rot=r.uniform(0, 180), color="#a89a7c", bottom=False)


# ------------------------------------------------------------------ market stalls
def _stall(m, x, y, rot, r, goods=True):
    z = ground(x, y)
    W, Dp, H = 3.0, 2.3, 2.25
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v, w: (x + u * c - v * s, y + u * s + v * c, z + w)
    for u, v in ((-W / 2, -Dp / 2), (W / 2, -Dp / 2), (W / 2, Dp / 2), (-W / 2, Dp / 2)):
        m.tube("metal", [P(u, v, 0), P(u, v, H)], .035, 5, "#77726a")
    stripe = r.choice(STALL_CLOTH)
    nb = 5
    for k in range(nb):
        u0, u1 = -W / 2 - .12 + (W + .24) * k / nb, -W / 2 - .12 + (W + .24) * (k + 1) / nb
        col = stripe if k % 2 == 0 else "#d8d2c2"
        m.quad("fabric", P(u0, -Dp / 2 - .18, H - .12), P(u1, -Dp / 2 - .18, H - .12), P(u1, Dp / 2 + .1, H + .12), P(u0, Dp / 2 + .1, H + .12), color=col)
        m.quad("fabric", P(u0, Dp / 2 + .1, H + .12), P(u1, Dp / 2 + .1, H + .12), P(u1, -Dp / 2 - .18, H - .12), P(u0, -Dp / 2 - .18, H - .12), color=col)
    m.box("wood", P(0, -.35, .42), (W - .5, .8, .84), rot=rot, color="#9a7c58")
    if goods:
        for k in range(r.randrange(2, 5)):
            u = r.uniform(-W / 2 + .5, W / 2 - .5); v = r.uniform(-.55, -.15)
            m.box("plastic", P(u, v, .95), (.42, .34, .22), rot=rot + r.uniform(-14, 14), color=r.choice(CRATE))
        m.box("fabric", P(-W / 2 + .45, .55, .3), (.7, .5, .6), rot=rot + 20, color="#b0a88f")
        m.box("fabric", P(-W / 2 + 1.1, .6, .25), (.6, .45, .5), rot=rot - 12, color="#a89f88")


def _market_stalls(m, cell, along, r, n=8, poly=None):
    """Stalls along a street polyline, on the free pavement beside it."""
    blds, tram = _obstacles(cell)
    ln = LineString(along)
    ang = math.degrees(math.atan2(along[1][1] - along[0][1], along[1][0] - along[0][0]))
    spots = []
    for side in (1, -1):
        s = 4.0
        while s < ln.length - 4 and len(spots) < n * 3:
            p = ln.interpolate(s, normalized=False)
            q = ln.interpolate(min(s + 1, ln.length), normalized=False)
            nx, ny = -(q.y - p.y), q.x - p.x
            nl = math.hypot(nx, ny) or 1
            for off in (4.9, 5.9, 6.9):
                x, y = p.x + nx / nl * off * side, p.y + ny / nl * off * side
                if poly is not None and not poly.contains(Point(x, y)):
                    continue
                if not _fits(x, y, 1.55, 1.35, ang, blds, tram, lane_m=.35, bld_pad=.8):
                    continue
                if any(math.dist((x, y), q) < 6.5 for q in spots):
                    continue
                spots.append((x, y))
                break
            s += 2.0
    if len(spots) > n:
        k = len(spots) / n
        spots = [spots[min(len(spots) - 1, int((i + .5) * k))] for i in range(n)]
    for x, y in spots:
        _stall(m, x, y, ang + r.uniform(-6, 6), r)


# ------------------------------------------------------------------ worn paths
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


# ------------------------------------------------------------------ build / place
def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    cp = _cellpoly(cell)
    blds, tram = _obstacles(cell)
    near = cp.buffer(30)
    laneU = unary_union([R.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2) for rd in R.drivable()
                         if not rd["tunnel"] and not rd["bridge"] and R.line(rd).intersects(near)])
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])

    # --- the Ronald Lauder school + kindergarten site --------------------------
    for a in D.areas:
        if a["cell"] != cell or a["kind"] != "landuse=construction":
            continue
        poly = Polygon(a["ring"]).intersection(cp)
        if poly.is_empty or poly.area < 200:
            continue
        ring = list(poly.exterior.coords)[:-1]
        skip = {i for i, (x, y) in enumerate(ring)
                if x < cp.bounds[0] + .5 or x > cp.bounds[2] - .5 or y < cp.bounds[1] + .5 or y > cp.bounds[3] - .5}
        _hoard(m, ring, r, h=2.25, skip_edges=skip, laneU=laneU, hs=hs)
        p = poly.representative_point()
        # crane base clear of any building on the plot
        for dx, dy in ((-6, 8), (6, 8), (-6, -8), (8, 0), (0, 10), (-10, 0), (0, -10), (10, 10), (-10, -10)):
            cx, cy = p.x + dx, p.y + dy
            if poly.contains(Point(cx, cy)) and not (hs is not None and hs.buffer(3).contains(Point(cx, cy))):
                _crane(m, cx, cy, h=34, jib=24, rot=160)
                break
        _site_stuff(m, poly, r, hs=hs)

    # --- the market: stalls on the open west side of Dimitar Petkov -------------
    mkts = [Polygon(a["ring"]).intersection(cp) for a in D.areas
            if a["kind"] == "amenity=marketplace" and Polygon(a["ring"]).intersects(cp)]
    mkt = unary_union(mkts) if mkts else None
    dptr = []
    for rd in D.roads:
        if (rd.get("tags") or {}).get("name") == "Димитър Петков" and rd["kind"] == "residential":
            seg = LineString([(p[0], p[1]) for p in rd["pts"]]).intersection(cp)
            if seg.length > 40:
                dptr.append([(q[0], q[1]) for q in seg.coords])
    if dptr:
        _market_stalls(m, cell, max(dptr, key=len), r, n=8, poly=mkt)

    # --- worn paths from the panel-block and shop doors -------------------------
    _desire_paths(m, cell, [
        "w167325756", "w167325758", "w540849871", "w540849868",
        "w316661107", "w316527559", "w167324654",
    ], r, laneU, hs)


def place(cell):
    """Benches and bins on the school frontage and by the market street;
    bollards keep cars off the new school-site pavement, a bike rack serves it."""
    yield "furniture/bench_iron", 1059.5, 2875.5, ground(1059.5, 2875.5) + .13, 0, 1.0
    yield "furniture/bin_steel", 1061.5, 2871.5, ground(1061.5, 2871.5) + .13, 0, 1.0
    yield "furniture/bench_iron", 1100.0, 2866.0, ground(1100.0, 2866.0) + .13, 90, 1.0
    yield "furniture/bin_steel", 1120.0, 2870.0, ground(1120.0, 2870.0) + .13, 0, 1.0
    for bx in (1064.0, 1070.0, 1073.0, 1080.0):
        yield "furniture/bollard", bx, 2876.0, ground(bx, 2876.0) + .02, 0, 1.0
    yield "furniture/bollard", 1110.0, 2864.0, ground(1110.0, 2864.0) + .02, 0, 1.0
    yield "furniture/bike_rack", 1087.0, 2876.0, ground(1087.0, 2876.0) + .02, 90, 1.0