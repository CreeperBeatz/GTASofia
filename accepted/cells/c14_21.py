"""c14_21 - the old town block south of Pirinska, Sofia (Centre / Vazrazhdane west).

What is really here and what this file adds on top of the generic modules:
  - the Avalon Tower construction site on bulat Todor Aleksandrov: hoarding of faded
    blue-grey panels, a tower crane, stacked pipes and a site container;
  - two smaller fenced construction plots inside the block;
  - the south end of the Dimitar Petkov market row: loose stalls with striped awnings,
    crates and sacks on the pavement;
  - worn dirt desire lines from the little front doors to the kerb;
  - clothes lines and small fenced kitchen gardens in the yards between the houses.
Everything is placed from the map data (surfaces, roads, tram) and never stands in a
traffic lane or inside a building.
"""
import math
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ palette
HOARD = ("#98a2a8", "#8d979e", "#a2aaae", "#93a0a6")        # faded blue-grey site panels
HOARD_BASE = "#a9a49a"                                      # concrete curb under the panels
CRANE = "#b8a53c"                                           # dusty crane yellow
WOOD = "#8a6f52"
CLOTH = ("#c8c2b4", "#aebacd", "#c9b0a0", "#b8c4a8", "#d0cabc", "#8fa2b8", "#c4b8a0")
STALL_CLOTH = ("#b0503c", "#c8bfa8", "#5c7690", "#b8863c", "#6d8a5c")   # faded awning stripes
CRATE = ("#7c9a4c", "#b05a40", "#c8a24c", "#6d8a5c")


def _cellpoly(cell):
    return sbox(*D.cells[cell]["bounds"])


def _free_ground(cell, pad=2.0, keepout=()):
    """Union of the open, non-built surfaces of a cell (yards, grass, bare ground)."""
    sf = surfaces(cell)
    gs = [g for k, g in sf.items() if k in ("yard", "grass", "bare", "dirt")]
    u = unary_union(gs) if gs else None
    for k in keepout:
        if u is not None and k in sf:
            u = u.difference(sf[k])
    return u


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
def _hoard(m, ring, r, h=2.15, skip_edges=(), laneU=None):
    """Panels on posts around a polygon; skip_edges = indices of edges not to fence."""
    n = len(ring)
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
            t0, t1 = k * slot / L, (k + 1) * slot / L
            x0, y0 = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
            x1, y1 = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
            # panel a little shorter than its slot, so a dark gap and a post show
            x0 += (x1 - x0) * .045; y0 += (y1 - y0) * .045
            x1 -= (x1 - x0) * .045; y1 -= (y1 - y0) * .045
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            if laneU is not None and min(laneU.distance(Point(x0, y0)), laneU.distance(Point(mx, my)), laneU.distance(Point(x1, y1))) < .5:
                continue
            z = ground(mx, my)
            col = r.choice(HOARD)
            hh = h + r.uniform(-.07, .04)
            m.box("flat", (mx, my, z + hh / 2 + .12), (math.dist((x0, y0), (x1, y1)), .05, hh), rot=ang, color=col, bottom=False)
            m.box("concrete", (mx, my, z + .1), (math.dist((x0, y0), (x1, y1)), .18, .2), rot=ang, color=HOARD_BASE)
            if True:   # post at the (shrunk) slot start
                px, py = x0, y0
                m.box("metal_dark", (px, py, ground(px, py) + (h + .25) / 2), (.09, .09, h + .25), color="#5f6468")


def _crane(m, x, y, h=40.0, jib=26.0, rot=200.0, r=None):
    """A tower crane: lattice mast, cab, jib with tie, counter-jib, hook."""
    z = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v, w: (x + u * c - v * s, y + u * s + v * c, z + w)
    m.box("concrete", (x, y, z + .25), (3.4, 3.4, .5), rot=rot, color="#a5a199")
    q = .8                                            # mast half width
    for u, v in ((-q, -q), (q, -q), (q, q), (-q, q)):
        m.tube("metal", [P(u, v, .4), P(u, v, h)], .07, 5, CRANE)
    for w in range(4, int(h), 4):                     # ring braces
        for a, b in (((-q, -q), (q, -q)), ((q, -q), (q, q)), ((q, q), (-q, q)), ((-q, q), (-q, -q))):
            m.tube("metal", [P(a[0], a[1], w), P(b[0], b[1], w)], .045, 4, CRANE)
    m.box("flat", P(0, 0, h + .9), (2.0, 1.6, 1.8), rot=rot, color="#c0b452")          # cab
    m.tube("metal", [P(0, 0, h), P(0, 0, h + 3.2)], .09, 5, CRANE)                     # apex
    m.tube("metal", [P(0, 0, h + .2), P(jib, 0, h + .2)], .11, 5, CRANE)               # jib
    m.tube("metal", [P(0, 0, h + 3.1), P(jib * .55, 0, h + .35)], .035, 4, "#777044")  # ties
    m.tube("metal", [P(0, 0, h + 3.1), P(-9, 0, h + .35)], .035, 4, "#777044")
    m.tube("metal", [P(0, 0, h + .2), P(-9, 0, h + .2)], .10, 5, CRANE)                # counter-jib
    m.box("concrete", P(-8.4, 0, h - .4), (1.8, 1.1, 1.6), rot=rot, color="#8f8b82")   # counterweight
    m.tube("metal_dark", [P(jib * .7, 0, h + .1), P(jib * .7, 0, h - 14)], .02, 4, "#4c4a44")   # hoist rope
    m.box("metal_dark", P(jib * .7, 0, h - 14.4), (.3, .3, .5), rot=rot, color="#55524a")


def _site_stuff(m, poly, r):
    """Pipes, blocks and a container lying inside a construction plot."""
    g = poly
    cx, cy = g.centroid.x, g.centroid.y
    for k in range(3):
        a = r.uniform(0, 6.28); d = r.uniform(0, min(g.length, 40) * .18)
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        if R.in_lane(x, y, .5):
            continue
        z = ground(x, y)
        if k == 0:                                    # stack of concrete pipes
            for i in range(3):
                m.tube("concrete", [(x - 1.2, y, z + .3 + (0 if i < 2 else .78)), (x + 1.2, y, z + .3 + (0 if i < 2 else .78))], .38, 8, "#a8a49a")
        elif k == 1:                                  # pallet of blocks
            m.box("concrete", (x, y, z + .5), (2.4, 1.2, 1.0), rot=r.uniform(0, 180), color="#b0aca0")
        else:                                         # site container
            m.box("flat", (x, y, z + 1.3), (6.0, 2.4, 2.5), rot=r.uniform(0, 180), color="#7d8890")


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
    for k in range(nb):                               # striped canopy, slight fall to the front
        u0, u1 = -W / 2 - .12 + (W + .24) * k / nb, -W / 2 - .12 + (W + .24) * (k + 1) / nb
        col = stripe if k % 2 == 0 else "#d8d2c2"
        m.quad("fabric", P(u0, -Dp / 2 - .18, H - .12), P(u1, -Dp / 2 - .18, H - .12), P(u1, Dp / 2 + .1, H + .12), P(u0, Dp / 2 + .1, H + .12), color=col)
        m.quad("fabric", P(u0, Dp / 2 + .1, H + .12), P(u1, Dp / 2 + .1, H + .12), P(u1, -Dp / 2 - .18, H - .12), P(u0, -Dp / 2 - .18, H - .12), color=col)
    m.box("wood", P(0, -.35, .42), (W - .5, .8, .84), rot=rot, color="#9a7c58")        # table
    if goods:
        for k in range(r.randrange(2, 5)):
            u = r.uniform(-W / 2 + .5, W / 2 - .5); v = r.uniform(-.55, -.15)
            m.box("plastic", P(u, v, .95), (.42, .34, .22), rot=rot + r.uniform(-14, 14), color=r.choice(CRATE))
        m.box("fabric", P(-W / 2 + .45, .55, .3), (.7, .5, .6), rot=rot + 20, color="#b0a88f")   # sack
        m.box("fabric", P(-W / 2 + 1.1, .6, .25), (.6, .45, .5), rot=rot - 12, color="#a89f88")


def _market_stalls(m, cell, along, r, n=6, poly=None):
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
    if len(spots) > n:                      # spread them evenly along the market
        k = len(spots) / n
        spots = [spots[min(len(spots) - 1, int((i + .5) * k))] for i in range(n)]
    for x, y in spots:
        _stall(m, x, y, ang + r.uniform(-6, 6), r)


# ------------------------------------------------------------------ yards
def _clothesline(m, x1, y1, x2, y2, r):
    z1, z2 = ground(x1, y1), ground(x2, y2)
    for x, y, z, h in ((x1, y1, z1, 2.15), (x2, y2, z2, 2.05)):
        m.tube("wood", [(x, y, z), (x, y, z + h)], .04, 5, WOOD)
    sag, n = .28, 6
    pts = []
    for i in range(n):
        t = i / (n - 1)
        x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        z = z1 + (z2 - z1) * t + 2.1 - sag * math.sin(math.pi * t)
        pts.append((x, y, z))
    for a, b in zip(pts, pts[1:]):
        m.tube("metal_dark", [a, b], .008, 3, "#5c5850")
    for k in range(r.randrange(2, 5)):
        t = r.uniform(.18, .82)
        i = min(n - 2, int(t * (n - 1)))
        a, b = pts[i], pts[i + 1]
        ft = t * (n - 1) - i
        px, py, pz = (a[j] + (b[j] - a[j]) * ft for j in range(3))
        w = .38
        dx, dy = (b[0] - a[0]), (b[1] - a[1])
        dl = math.hypot(dx, dy) or 1
        ux, uy = -dy / dl * w, dx / dl * w
        col = r.choice(CLOTH)
        m.quad("fabric", (px - ux, py - uy, pz), (px + ux, py + uy, pz), (px + ux * .9, py + uy * .9, pz - .8), (px - ux * .9, py - uy * .9, pz - .8), color=col)
        m.quad("fabric", (px - ux, py - uy, pz - .8), (px + ux * .9, py + uy * .9, pz - .8), (px + ux, py + uy, pz), (px - ux, py - uy, pz), color=col)


def _garden(m, x, y, rot, r):
    """A small fenced kitchen garden: wire fence, soil, green rows."""
    W, Dp = 4.2, 5.6
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
    ring = [P(-W / 2, -Dp / 2), P(W / 2, -Dp / 2), P(W / 2, Dp / 2), P(-W / 2, Dp / 2)]
    z = ground(x, y)
    m.polygon("soil", ring, z + .03)
    for u, v in ((-W / 2, -Dp / 2), (W / 2, -Dp / 2), (W / 2, Dp / 2), (-W / 2, Dp / 2)):
        m.tube("wood", [(*P(u, v), z), (*P(u, v), z + 1.05)], .045, 5, WOOD)
    for hgt in (.45, .8, 1.02):
        for i in range(4):
            a, b = ring[i], ring[(i + 1) % 4]
            m.tube("metal_dark", [(*a, z + hgt), (*b, z + hgt)], .009, 3, "#6a675f")
    for k in range(3):                                # rows of vegetables
        v = -Dp / 2 + 1.1 + k * 1.5
        m.box("grass", (*P(0, v), z + .14), (W - 1.0, .5, .22), rot=rot, color="#5a7a44", bottom=False)


def _desire_paths(m, cell, ids, r, laneU, hs):
    """Worn dirt from a front door towards its street, stopping at the kerb.
    laneU = drivable lane polygons, hs = buildings shrunk by 30 cm; a path is
    cut short as soon as it would touch either or leave the cell."""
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
        t = min(.85, max(.15, (r.uniform(.3, .7) * L) / L))
        mx, my = A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t
        nx, ny = e["normal"]
        p0 = (mx + nx * .8, my + ny * .8)
        cands = roads_by_name.get(e.get("road")) or []
        if not cands:
            continue
        ln = min(cands, key=lambda l: l.distance(Point(p0)))
        tp = ln.project(Point(p0))
        tgt = ln.interpolate(tp)
        d = math.dist(p0, (tgt.x, tgt.y))
        if d < 4 or d > 40:
            continue
        ux, uy = (tgt.x - p0[0]) / d, (tgt.y - p0[1]) / d
        if not good(p0[0], p0[1]):
            continue
        # step along, jittering; cut the path where it would touch the road,
        # a neighbour's wall or leave the cell (ribbon is ~1 m wide)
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
    bx0, by0, bx1, by1 = cp.bounds
    near = cp.buffer(30)
    laneU = unary_union([R.line(rd).buffer(rd["width"] / 2 - .1, cap_style=2) for rd in R.drivable()
                         if not rd["tunnel"] and not rd["bridge"] and R.line(rd).intersects(near)])
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])

    # --- Avalon Tower site (south-west corner, along the boulevard) -------------
    for a in D.areas:
        if a["cell"] != cell or a["kind"] != "landuse=construction":
            continue
        poly = Polygon(a["ring"]).intersection(cp)
        if poly.is_empty or poly.area < 200:
            continue
        name = (a.get("tags") or {}).get("name") or ""
        # plots that lie substantially on the carriageway are road works, not a building site;
        # plots that swallow an existing house are a construction zone around it, not fenced
        if poly.intersection(laneU).area > .12 * poly.area:
            continue
        if blds is not None and poly.intersection(blds).area > 5:
            continue
        if "Avalon" in name:
            ring = list(poly.exterior.coords)[:-1]
            # fence only the edges that belong to the plot itself (not the cell cut)
            skip = set()
            for i in range(len(ring)):
                x, y = ring[i]
                if y < cp.bounds[1] + .5:
                    skip.add(i)
            _hoard(m, ring, r, skip_edges=skip, laneU=laneU)
            cx, cy = poly.representative_point().x, poly.representative_point().y
            _crane(m, cx - 4, cy + 6, h=42, jib=26, rot=215, r=r)
            _site_stuff(m, poly, r)
        else:
            ring = list(poly.exterior.coords)[:-1]
            _hoard(m, ring, r, h=1.9, laneU=laneU)

    # --- market: south end of the Dimitar Petkov row ---------------------------
    mkts = [Polygon(a["ring"]).intersection(cp) for a in D.areas
            if a["kind"] == "amenity=marketplace" and Polygon(a["ring"]).intersects(cp)]
    mkt = unary_union(mkts) if mkts else None
    dptr = []
    for rd in D.roads:
        if (rd.get("tags") or {}).get("name") == "Димитър Петков" and rd["kind"] == "residential":
            ln = LineString([(p[0], p[1]) for p in rd["pts"]])
            seg = ln.intersection(cp)
            if seg.length > 40 and seg.bounds[1] < 2775:
                dptr.append([(q[0], q[1]) for q in seg.coords])
    if dptr:
        along = max(dptr, key=len)
        _market_stalls(m, cell, along, r, n=6, poly=mkt)

    # --- worn paths from the little houses ------------------------------------
    _desire_paths(m, cell, [
        "m2112722653", "m2115122656", "w1298084807", "m2117822663", "m2115422665",
        "w839026741", "w854540220", "w371852769", "w854823846", "m2113622729",
        "w371853806", "w371853814", "m2119022731", "w371852763", "w371852760",
        "w371853810", "w854533060", "w371853817",
    ], r, laneU, hs)

    # --- clothes lines and kitchen gardens in the free yards ------------------
    free = _free_ground(cell)
    if free is not None:
        for a in D.areas:                      # no laundry on a construction plot
            if a["kind"] == "landuse=construction" and Polygon(a["ring"]).intersects(cp):
                free = free.difference(Polygon(a["ring"]))
        x0, y0, x1, y1 = cp.bounds
        lines = gardens = 0
        taken = []
        for gx in range(int(x0) + 6, int(x1) - 6, 5):
            for gy in range(int(y0) + 6, int(y1) - 6, 5):
                x = gx + r.uniform(-1.5, 1.5); y = gy + r.uniform(-1.5, 1.5)
                if not free.contains(Point(x, y)):
                    continue
                if not _ok(x, y, blds, tram, lane_m=.5, bld_pad=2.2, tram_pad=5):
                    continue
                if any(math.dist((x, y), q) < 9 for q in taken):
                    continue
                if gardens < 3 and r.random() < .10:
                    rot = r.uniform(0, 180)
                    if _fits(x, y, 2.4, 3.1, rot, blds, tram):
                        _garden(m, x, y, rot, r); taken.append((x, y)); gardens += 1
                elif lines < 6 and r.random() < .16:
                    a = r.uniform(0, 6.28); L = r.uniform(6, 9)
                    x2, y2 = x + math.cos(a) * L, y + math.sin(a) * L
                    if free.contains(Point(x2, y2)) and all(
                            _ok(x + (x2 - x) * t, y + (y2 - y) * t, blds, tram, lane_m=.4, bld_pad=1.0, tram_pad=5)
                            for t in (0, .25, .5, .75, 1)):
                        _clothesline(m, x, y, x2, y2, r); taken.append((x, y)); lines += 1


def place(cell):
    """A bench and bins on the pavement by the market row and the little square.
    (There is no mapped playground in this cell, so no play gear here.)"""
    yield "furniture/bin_steel", 1018.0, 2716.0, ground(1018.0, 2716.0) + .13, 0, 1.0
    yield "furniture/bench_iron", 1015.5, 2741.0, ground(1015.5, 2741.0) + .13, 90, 1.0
    yield "furniture/bin_steel", 1129.0, 2775.0, ground(1129.0, 2775.0) + .13, 0, 1.0
    yield "furniture/bench_iron", 1060.0, 2765.5, ground(1060.0, 2765.5) + .13, 25, 1.0