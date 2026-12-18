"""c48_17: the village of Hristo Botev NW along asphalt 527-ма: one-storey houses of the
1960s-80s on both sides, sheds, two garage colonies at the north end by the meadow,
vegetable gardens, clothes lines, low wire fences, worn dirt paths to the chestnuts.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import ground, rng
from ks import roads as R
from ks.data import D

PATH_DZ = .10          # worn dirt path above the yard patches (.06) and the aprons (.08)
CLOTH = ["#c8c2b4", "#b4574e", "#5a6e8c", "#d8d2c0", "#7a8a6a", "#a89478", "#8c6a5a"]
WOODC = ["#8a7a68", "#9c8a70", "#7a6a56", "#a8946f"]


def _roads(cell):
    bx = sbox(*D.cells[cell]["bounds"])
    out = []
    for r in D.roads:
        if len(r.get("pts") or []) < 2 or r.get("tunnel"): continue
        l = LineString([p[:2] for p in r["pts"]])
        if l.intersects(bx): out.append((l.intersection(bx), r))
    return out


def _bpolys(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        out.append((b, Polygon(b["ring"])))
    return out


def _tube_fence(m, pts, r, h=1.0, kind="wire"):
    """Low yard fence: wooden posts + wire, or close plank boards. pts = open line (x, y)."""
    L = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    if L < 1.5: return
    n = max(2, int(L / 2.4))
    P = [LineString(pts).interpolate(L * i / n) for i in range(n + 1)]
    for p in P:
        zz = ground(p.x, p.y)
        m.box("wood", (p.x, p.y, zz + h / 2), (.09, .09, h), 0, r.choice(WOODC))
    for i in range(n):
        a, b = P[i], P[i + 1]
        za, zb = ground(a.x, a.y), ground(b.x, b.y)
        if kind == "wire":
            for hh in (.45, .85):
                m.tube("rail", [[a.x, a.y, za + hh], [b.x, b.y, zb + hh]], .012, 4, "#6d7073")
        else:
            c = r.choice(WOODC)
            for s in (0, .035):
                nx, ny = (b.y - a.y), -(b.x - a.x)
                ln = math.hypot(nx, ny) or 1; nx, ny = nx / ln * s, ny / ln * s
                m.quad("wood", [a.x + nx, a.y + ny, za], [b.x + nx, b.y + ny, zb],
                       [b.x + nx, b.y + ny, zb + h - .12], [a.x + nx, a.y + ny, za + h - .12], c)


def _clothesline(m, a, b, r):
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.box("wood", (p[0], p[1], z + .8), (.07, .07, 1.6), 0, r.choice(WOODC))
    m.tube("rail", [[a[0], a[1], za + 1.52], [b[0], b[1], zb + 1.52]], .01, 4, "#77787a")
    n = 2 + r.randint(0, 2)
    for i in range(n):
        t0 = (i + .3) / (n + .2); t1 = t0 + .55 / (n + .2)
        if t1 > 1: t1 = 1
        p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
        p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
        z0 = za + (zb - za) * t0 - .02; z1 = za + (zb - za) * t1 - .02
        hh = .9 + r.random() * .5
        c = r.choice(CLOTH)
        m.quad("fabric", [p0[0], p0[1], z0], [p1[0], p1[1], z1], [p1[0], p1[1], z1 - hh], [p0[0], p0[1], z0 - hh], c)


def _garden(m, g, r):
    """One fenced vegetable plot: soil, crop rows, wire fence with wooden posts."""
    x0, y0, x1, y1 = g.bounds
    m.drape("soil", g, .085, 2.0, "#8a7458")
    w, h = x1 - x0, y1 - y0
    n = max(3, int(w / 1.4))
    for i in range(n):
        u = x0 + w * (i + .5) / n
        m.drape("grass", sbox(u - .28, y0 + .4, u + .28, y1 - .4), .17, 2.0, "#5f7a42")
    ring = list(g.exterior.coords)
    _tube_fence(m, ring[:-1] + [ring[0]], r, 1.0, "wire")


def _pile(m, x, y, r, logs=7):
    """Wood pile + a drum or two: the endless courtyard clutter of a village."""
    z = ground(x, y)
    a = r.uniform(0, math.pi)
    for i in range(logs):
        lx = x + math.cos(a) * (i % 4) * .27 + r.uniform(-.03, .03)
        ly = y + math.sin(a) * (i % 4) * .27 + r.uniform(-.03, .03)
        lz = z + .13 + (i // 4) * .24
        m.box("bark", (lx, ly, lz), (1.1, .24, .22), r.uniform(0, 180), r.choice(["#7a6a56", "#8a7a68", "#6e5f4e"]))
    if r.random() < .7:
        m.tube("metal_dark", [[x + 1.2, y + .3, z], [x + 1.2, y + .3, z + .88]], .29, 8, r.choice(["#7c5a40", "#5f6a6e", "#6e7d84"]))


def build(cell, m, lod):
    if lod: return                                       # far away: the ground modules carry it
    r = rng(cell, "details")
    bx = D.cells[cell]["bounds"]
    inner = sbox(bx[0] + 2.5, bx[1] + 2.5, bx[2] - 2.5, bx[3] - 2.5)
    roads = _roads(cell)
    blds = _bpolys(cell)
    bu = unary_union([p for _, p in blds])
    lanes_ok = lambda x, y: not R.in_lane(x, y, margin=.6)

    def free(x, y, mb=1.4):
        if not inner.contains(Point(x, y)): return False
        if shapely.distance(Point(x, y), bu) < mb: return False
        if not lanes_ok(x, y): return False
        return True

    # ---- worn dirt paths: from every front door to the road it faces
    paths = []
    for b, p in blds:
        if b.get("kind") not in ("house", "yes", "residential"): continue
        best = None
        for l, rd in roads:
            d = p.distance(l)
            if d < 45 and (best is None or d < best[0]): best = (d, l, rd)
        if not best: continue
        d, l, rd = best
        fp = nearest_points(p, l)[0].coords[0]
        rp = nearest_points(p, l)[1].coords[0]
        if math.dist(fp, rp) < 2.5: continue
        mid = ((fp[0] + rp[0]) / 2, (fp[1] + rp[1]) / 2)
        if not free(*mid, mb=1.0): continue
        paths.append(LineString([fp, rp]).buffer(.9, cap_style=2))
    # the trod between the garage colony and the chestnut trees at the meadow edge
    paths.append(LineString([(7836, 1974.5), (7822, 1965.5), (7812.5, 1970)]).buffer(1.3, cap_style=1))
    if paths:
        m.drape("soil", unary_union(paths), PATH_DZ, 2.0, "#9c8a6e")

    # ---- clothes lines in the gaps between neighbouring houses
    ps = sorted(blds, key=lambda bp: (bp[0]["centre"][0], bp[0]["centre"][1]))
    for i in range(len(ps) - 1):
        (b1, p1), (b2, p2) = ps[i], ps[i + 1]
        if math.dist(b1["centre"], b2["centre"]) > 17: continue
        gap = p1.distance(p2)
        if not (2.6 < gap < 9): continue
        a = nearest_points(p1, p2)[0].coords[0]
        b = nearest_points(p1, p2)[1].coords[0]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if not free(*mid, mb=1.2): continue
        if r.random() < .7: _clothesline(m, a, b, r)

    # ---- vegetable gardens behind the houses, on the open meadow side
    n_g = 0
    for b, p in blds:
        if n_g >= 8: break
        if b.get("kind") not in ("house", "yes", "residential") or r.random() < .35: continue
        c = np.array(b["centre"], float)
        best = None
        for l, rd in roads:
            d = p.distance(l)
            if d < 60 and (best is None or d < best[0]): best = (d, l)
        if not best: continue
        l = best[1]
        away = c - np.asarray(nearest_points(p, l)[0].coords[0], float)
        n = np.linalg.norm(away)
        if n < 1e-6: continue
        away /= n
        rad = math.sqrt(p.area / math.pi)
        gc = c + away * (rad + 7.5)
        if not free(gc[0], gc[1], mb=2.0): continue
        w, h = 6.5 + r.uniform(-1, 2.5), 5.0 + r.uniform(-1, 2)
        g = sbox(gc[0] - w / 2, gc[1] - h / 2, gc[0] + w / 2, gc[1] + h / 2)
        if not all(free(*q, mb=1.6) for q in g.exterior.coords): continue
        _garden(m, g, r)
        n_g += 1

    # ---- low wire fences across the lot fronts along the village streets
    for b, p in blds:
        if b.get("kind") not in ("house", "yes", "residential"): continue
        if r.random() < .55: continue
        best = None
        for l, rd in roads:
            d = p.distance(l)
            if d < 40 and (best is None or d < best[0]): best = (d, l, rd)
        if not best: continue
        d, l, rd = best
        if d > 22: continue
        c = np.array(p.centroid.coords[0])
        rp = np.asarray(nearest_points(p, l)[1].coords[0], float)
        u = (c - rp); u /= np.linalg.norm(u)                    # from road to house
        side = np.array([-u[1], u[0]])
        base = rp + u * ((rd.get("width") or 6) / 2 + 1.6)      # just behind the verge
        proj = [np.dot(np.asarray(q), side) for q in p.exterior.coords]
        a0, a1 = min(proj) - 1.0, max(proj) + 1.0
        if a1 - a0 > 26: continue
        pts = [(base + side * a0)[0:2], (base + side * a1)[0:2]]
        mid = ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
        if not free(*mid, mb=1.0): continue
        _tube_fence(m, pts, r, 1.05 if r.random() < .4 else .95, "plank" if r.random() < .3 else "wire")

    # ---- wood piles and drums by the sheds and the garage colonies
    for b, p in blds:
        if b.get("kind") != "utility" or r.random() < .35: continue
        c = np.array(b["centre"], float)
        for k in range(6):
            a = r.uniform(0, 2 * math.pi)
            q = c + np.array([math.cos(a), math.sin(a)]) * (math.sqrt(p.area / math.pi) + 2.5 + r.uniform(0, 3))
            if free(q[0], q[1], mb=1.8):
                _pile(m, q[0], q[1], r, 5 + r.randint(0, 6))
                break


def place(cell):
    # the village meeting point: bench between the two chestnuts by the garage colony
    yield "furniture/bench", 7816.2, 1970.0, ground(7816.2, 1970.0) + .13, 205, 1.0
    # bins where the garage doors open
    yield "furniture/bin_steel", 7829.0, 1973.4, ground(7829.0, 1973.4) + .06, 30, 1.0
    yield "furniture/bin_steel", 7851.5, 1957.6, ground(7851.5, 1957.6) + .06, 130, 1.0
    # bench by the fruit tree out in the meadow
    yield "furniture/bench_iron", 7862.6, 1945.6, ground(7862.6, 1945.6) + .06, 315, 1.0