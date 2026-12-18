"""c-19_18, Suhodol centre: the village lots between Ovcho pole, Beli brod, Hristo
Andonov and Traian Tanev. What the generic modules leave empty: worn earth paths from
the kerb to every door and across the commons, fenced plots (wire on posts, plank
fences, a couple of plaster garden walls), clothes lines with cloth, vegetable plots
with hedge rows, gravel aprons in front of the garages, benches under the trees and
waste bins at the clusters. Lod 1 gets nothing."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

PATH_W = (1.2, 1.7)                 # worn earth path widths
WIRE = "#6e7d84"                    # weathered galvanised wire
POST = "#a8a49a"                    # dusty concrete fence posts
WOOD = ["#7d6a52", "#6b5a44", "#8a7a5e", "#79685a"]
WALL = ["#d8cdb6", "#cfc4ae", "#c9bfae"]     # plastered garden walls
CLOTH = ["#a85a50", "#5a7086", "#d8d4c6", "#7a8a5a", "#c99a80"]
FENCE_STEP = 2.8                    # post spacing, m
COMMONS = [((-5478, 2052), (-5470, 2090)), ((-5520, 2020), (-5516, 2052)), ((-5444, 2118), (-5452, 2150))]   # worn crossings of the commons


def _uni(geoms):
    geoms = [g for g in geoms if g is not None and not g.is_empty]
    return shapely.union_all(geoms) if geoms else shapely.Polygon()


def _setup(cell):
    sf = surfaces(cell)
    pick = lambda ks: _uni([sf[k] for k in ks if k in sf])
    free = pick(("grass", "yard"))
    hard = pick(("pavement", "carriageway", "building"))
    bx = D.cells[cell]["bounds"]
    near = sbox(*bx).buffer(80)
    roads = [(r, R.line(r), r["width"] / 2) for r in R.drivable()
             if R.line(r).intersects(near)]
    lanes = _uni([ln.buffer(hw - .1, cap_style=2) for _, ln, hw in roads])
    hs = _uni([b.poly().buffer(.3) for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(free); shapely.prepare(hs); shapely.prepare(lanes)
    return free, hard, roads, lanes, hs, sbox(*bx)


def _ok(pt, free, lanes, hs, bx, pad=.4):
    if pt.x < bx.bounds[0] + pad or pt.x > bx.bounds[2] - pad or pt.y < bx.bounds[1] + pad or pt.y > bx.bounds[3] - pad:
        return False
    return free.contains(pt) and not lanes.contains(pt) and not hs.contains(pt)


def _seg_ok(p, q, free, lanes, hs, bx, n=4):
    for i in range(n + 1):
        t = i / n
        if not _ok(Point(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), free, lanes, hs, bx):
            return False
    return True


def _drape_path(m, a, b, free, r, w=None):
    """One worn earth path, curved a little, only on free ground."""
    w = w or r.uniform(*PATH_W)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    d = math.dist(a, b) or 1
    nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
    off = r.uniform(-.12, .12) * d
    mid = (mx + nx * off, my + ny * off)
    g = LineString([a, mid, b]).buffer(w / 2, cap_style=2, join_style=1).intersection(free)
    if g.is_empty or g.area < 2: return
    m.drape("soil", g, dz=.02, step=2)


def _wire_fence(m, pts, r):
    """Posts + three strands of wire along a polyline that is clear of everything."""
    P = np.asarray(pts, float)
    # resample: posts at vertices and every FENCE_STEP
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    I = np.unique(np.r_[s, np.linspace(0, s[-1], max(2, int(s[-1] / FENCE_STEP) + 1))])
    Q = np.stack([np.interp(I, s, P[:, 0]), np.interp(I, s, P[:, 1])], 1)
    Z = ground(Q[:, 0], Q[:, 1])
    for q, z in zip(Q, Z):
        m.box("concrete", (q[0], q[1], z + .55), (.09, .09, 1.1), bottom=False)
    for h in (.4, .8, 1.1):
        m.tube("metal_dark", [(q[0], q[1], z + h) for q, z in zip(Q, Z)], .014, sides=3)


def _plank_fence(m, pts, r):
    P = np.asarray(pts, float)
    col = r.choice(WOOD)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    step = 2.0
    I = np.unique(np.r_[s, np.linspace(0, s[-1], max(2, int(s[-1] / step) + 1))])
    Q = np.stack([np.interp(I, s, P[:, 0]), np.interp(I, s, P[:, 1])], 1)
    Z = ground(Q[:, 0], Q[:, 1])
    for q, z in zip(Q, Z):
        m.box("wood", (q[0], q[1], z + .6), (.1, .1, 1.2), color=col, bottom=False)
    for i in range(len(Q) - 1):
        a, b = Q[i], Q[i + 1]
        L = math.dist(a, b)
        if L < .3: continue
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        za, zb = Z[i], Z[i + 1]
        for h in (.5, .95):
            m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + h), (L, .05, .14), rot=ang, color=col, bottom=False)


def _wall_fence(m, pts, r):
    """Plaster garden wall as a two-sided ribbon that follows the slope (no stepped boxes)."""
    col = r.choice(WALL)
    P = np.asarray(pts, float)
    Z = ground(P[:, 0], P[:, 1])
    H = 1.9
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        L = math.dist(a, b)
        if L < .3: continue
        nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        t = .09
        za, zb = Z[i] - .15, Z[i + 1] - .15
        m.quad("plaster", (a[0] + nx * t, a[1] + ny * t, za), (a[0] + nx * t, a[1] + ny * t, za + H + .15),
               (b[0] + nx * t, b[1] + ny * t, zb + H + .15), (b[0] + nx * t, b[1] + ny * t, zb), color=col)
        m.quad("plaster", (a[0] - nx * t, a[1] - ny * t, za), (b[0] - nx * t, b[1] - ny * t, zb),
               (b[0] - nx * t, b[1] - ny * t, zb + H + .15), (a[0] - nx * t, a[1] - ny * t, za + H + .15), color=col)


def _clothes_line(m, a, b, r):
    za, zb = ground(*a), ground(*b)
    for q, z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(q[0], q[1], z), (q[0], q[1], z + 1.7)], .03, sides=5)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + 1.62)
    m.tube("metal_dark", [(a[0], a[1], za + 1.7), mid, (b[0], b[1], zb + 1.7)], .008, sides=3)
    for k in range(r.randint(1, 4)):
        t = r.uniform(.2, .8)
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = (za + 1.7) + ((zb + 1.7) - (za + 1.7)) * t - .05 * math.sin(math.pi * t)
        wdt, hgt = r.uniform(.5, .8), r.uniform(.7, 1.1)
        m.quad("fabric", (x - wdt / 2, y, z), (x + wdt / 2, y, z), (x + wdt / 2, y, z - hgt), (x - wdt / 2, y, z - hgt), color=r.choice(CLOTH))


def build(cell, m, lod):
    if lod >= 1: return
    r = rng(cell, "yard")
    free, hard, roads, lanes, hs, bx = _setup(cell)
    houses = [b for b in D.in_cell("buildings", cell) if b.get("kind") == "house" and (b.get("area") or 0) > 55]
    fences = 0
    for b in houses:
        rb = rng(b["id"], "lot")
        poly = b.poly()
        c = Point(b["centre"])
        r0, ln, hw = min(roads, key=lambda t: t[1].distance(c))
        s = ln.project(c)
        p0 = ln.interpolate(s); p1 = ln.interpolate(min(ln.length, s + .5)); p2 = ln.interpolate(max(0, s - .5)); a = np.array([p0.x, p0.y]); dv = np.array([p1.x - p2.x, p1.y - p2.y]); dv /= np.linalg.norm(dv) or 1
        nrm = np.array([-dv[1], dv[0]])
        if (c.x - a[0]) * nrm[0] + (c.y - a[1]) * nrm[1] < 0: nrm = -nrm
        kerb = a + nrm * (hw + .3)
        door = poly.exterior.interpolate(poly.exterior.project(Point(kerb)))
        away = np.array([c.x - door.x, c.y - door.y]); away /= np.linalg.norm(away) or 1
        # ---- worn path to the door
        dist = ln.distance(c)
        if dist < 45 and rb.random() < .6:
            _drape_path(m, kerb, (door.x, door.y), free, rb)
        # ---- fenced plot
        ringg = poly.buffer(2.6 + rb.uniform(0, 1.2))
        if ringg.geom_type == "MultiPolygon": ringg = max(ringg.geoms, key=lambda g: g.area)
        alone = not any(o is not b and o.poly().intersects(poly.buffer(2.2)) for o in houses)
        if fences < 10 and alone and rb.random() < .7 and ringg.area > 150:
            ring = list(ringg.exterior.coords)[:-1]
            kind = rb.choice(["wire", "wire", "wire", "plank", "wall"])
            dpt = Point(door.x, door.y)
            run = []
            for p, q in zip(ring, ring[1:] + ring[:1]):
                good = _seg_ok(p, q, free, lanes, hs, bx)
                if good and LineString([p, q]).distance(dpt) < 1.4: good = False   # gate at the door
                if good:
                    run.append(p)
                else:
                    if len(run) > 1:
                        _maybe_fence(m, run, kind, rb)
                        fences += 1
                    run = []
            if len(run) > 1:
                _maybe_fence(m, run, kind, rb)
        # ---- clothes line behind the house
        if rb.random() < .35:
            p1 = (c.x + away[0] * 4.5 + nrm[1] * 1.5, c.y + away[1] * 4.5 - nrm[0] * 1.5)
            p2 = (p1[0] + nrm[1] * 5, p1[1] - nrm[0] * 5)
            if all(_ok(Point(p), free, lanes, hs, bx, .6) for p in (p1, p2)):
                _clothes_line(m, p1, p2, rb)
        # ---- vegetable plot with a hedge row
        if rb.random() < .3:
            side_n = np.array([nrm[1], -nrm[0]])
            base = np.array([c.x, c.y]) + away * 3.5 + nrm * rb.uniform(-6, 6)
            L = rb.uniform(3, 5.5)
            g = Polygon([base, base + nrm * L, base + nrm * L + side_n * 2, base + side_n * 2])
            if g.intersection(free).area > g.area * .8 and not lanes.intersects(g) and not hs.intersects(g):
                m.drape("soil", g, dz=.03, step=2)
                if rb.random() < .6:
                    kit.hedge(m, [base + nrm * L * .1, base + nrm * L * .9], [ground(*base[:2]), ground(*(base + nrm * L)[:2])], .55, 0, rb, half=.3)
    # ---- garages: gravel apron on the street side
    for b in D.in_cell("buildings", cell):
        if (b.get("kind"), b.get("subkind")) not in (("utility", "garage"), ("utility", "garages")): continue
        rg = rng(b["id"], "apron")
        if rg.random() < .3: continue
        poly = b.poly(); c = Point(b["centre"])
        r0, ln, hw = min(roads, key=lambda t: t[1].distance(c))
        s = ln.project(c)
        p0 = ln.interpolate(s); p1 = ln.interpolate(min(ln.length, s + .5)); p2 = ln.interpolate(max(0, s - .5)); a = np.array([p0.x, p0.y]); dv = np.array([p1.x - p2.x, p1.y - p2.y]); dv /= np.linalg.norm(dv) or 1
        nrm = np.array([-dv[1], dv[0]])
        if (c.x - a[0]) * nrm[0] + (c.y - a[1]) * nrm[1] < 0: nrm = -nrm
        rad = math.sqrt(poly.area) * .55
        ctr = np.array([c.x, c.y]) + nrm * (rad + 1.5)
        ang = math.degrees(math.atan2(dv[1], dv[0]))
        g = Polygon([(ctr[0] + u * dv[0] - v * nrm[0], ctr[1] + u * dv[1] - v * nrm[1]) for u, v in ((-3.5, -2), (3.5, -2), (3.5, 2), (-3.5, 2))])
        if g.intersection(free).area > 12 and not lanes.intersects(g):
            m.drape("gravel", g, dz=.015, step=2)
    # ---- a few worn crossings of the commons between the two street clusters
    for p, q in COMMONS:
        _drape_path(m, p, q, free, rng(p, "common"))


def _maybe_fence(m, run, kind, r):
    """Skip solid fences that would block a worn commons crossing."""
    if kind in ("plank", "wall") and any(LineString(run).distance(LineString(c)) < 1.0 for c in COMMONS):
        return
    _draw_fence(m, run, kind, r)


def _draw_fence(m, run, kind, r):
    if kind == "wire": _wire_fence(m, run, r)
    elif kind == "plank": _plank_fence(m, run, r)
    else: _wall_fence(m, run, r)


def place(cell):
    r = rng(cell, "props")
    sf = surfaces(cell)
    free = _uni([sf[k] for k in ("grass", "yard") if k in sf])
    hs = _uni([b.poly().buffer(.3) for b in D.buildings])
    shapely.prepare(free); shapely.prepare(hs)
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    for p in r.sample(trees, min(6, len(trees))):
        x, y = p["x"], p["y"]
        a = r.uniform(0, 2 * math.pi)
        bx, by = x + 1.7 * math.cos(a), y + 1.7 * math.sin(a)
        if not free.contains(Point(bx, by)) or hs.contains(Point(bx, by)) or R.in_lane(bx, by, .2): continue
        yield r.choice(["furniture/bench_iron", "furniture/bench"]), bx, by, ground(bx, by), r.uniform(0, 360), 1.0
    # waste bins where the houses cluster, one container pair at the warehouses
    for x, y in [(-5512, 2046), (-5546, 2058), (-5470, 2126), (-5424, 2122)]:
        q = R.push_out(x, y, .5) or (x, y)
        if free.contains(Point(*q)) and not hs.contains(Point(*q)) and not R.in_lane(*q, .2):
            yield "furniture/bin_steel", q[0], q[1], ground(*q), r.uniform(0, 360), 1.0
    for x, y in [(-5556, 2150), (-5553, 2152)]:
        q = R.push_out(x, y, .5) or (x, y)
        if free.contains(Point(*q)) and not hs.contains(Point(*q)) and not R.in_lane(*q, .2):
            yield "furniture/container", q[0], q[1], ground(*q), 90, 1.0