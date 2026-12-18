"""c-12_08 — the village lanes of Gorna banya north-east: Перуника, Градище, Планиница,
Каменица. Old mahala houses with deep gardens, sheds and garages on plots, a few shops
on the corners. What the generic modules leave empty here: the worn paths from every
gate to the pavement, low hedges along a few front gardens, clothes lines and small
fenced vegetable plots in the side yards, and benches by the bus stops.

build(): lod 0 only (paths and garden furniture are invisible from further away).
place(): benches by the three bus stops, bins by the shops.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

CELL = "c-12_08"
PATH_DZ = 0.09            # above grass (.06) and the yard patches, below pavement (.13)
GRAVEL_TINTS = ("#e2ded6", "#dad6ce", "#e6e2da", "#d8d4cc")
PAVE_TINTS = ("#b6b2aa", "#aeaaa2", "#bcb8b0")
SOIL_TINTS = ("#acc4d8", "#a0b8cc", "#b0c0d2")      # cool tints, as terrain.py uses for soil
HEDGE_H = (0.95, 1.25)


def _polys(g):
    if g is None or g.is_empty: return []
    if g.geom_type == "Polygon": return [g]
    if g.geom_type in ("MultiPolygon", "GeometryCollection"):
        return [p for q in g.geoms for p in _polys(q)]
    return []


def _front(b):
    """Mid-point of the facade edge facing the street, its outward normal and the edge."""
    cands = [e for e in b.edges if e.get("road") is not None and e.get("party", 0) <= 0.5 and e["len"] >= 2.0]
    if not cands:
        me = b.main_edge()
        cands = [me] if me and me.get("party", 0) <= 0.5 else []
    if not cands: return None
    e = min(cands, key=lambda e: e.get("road_dist") if e.get("road_dist") is not None else 99)
    R_ = b.ring; p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    nx, ny = e["normal"]
    cx = sum(r[0] for r in R_) / len(R_); cy = sum(r[1] for r in R_) / len(R_)
    if nx * (mid[0] - cx) + ny * (mid[1] - cy) < 0: nx, ny = -nx, -ny     # make sure: outwards
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    t = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    return mid, (nx, ny), t, e


def _samples(line, step):
    n = max(2, int(line.length / step) + 1)
    return [line.interpolate(line.length * i / (n - 1)) for i in range(n)]


def _trim(pts, blocked):
    """Longest prefix of the polyline that stays clear of `blocked` (and of the cell box)."""
    out = [pts[0]]
    for p in pts[1:]:
        if blocked is not None and (blocked.contains(Point(p)) or blocked.distance(Point(p)) < 0.15): break
        out.append(p)
    return out


def build(cell, m, lod):
    if lod > 0: return
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    inset = SBox(bx0 + 0.5, by0 + 0.5, bx1 - 0.5, by1 - 0.5)
    sf = surfaces(cell)
    blocked = unary_union([g for k in ("carriageway", "pavement", "parking", "tram_bed")
                           if (g := sf.get(k)) is not None and not g.is_empty])
    builds = unary_union([Polygon(b.ring) for b in D.buildings if b.cell == cell and not Polygon(b.ring).is_empty])
    nogo = unary_union([blocked, builds.buffer(0.4)])      # paths stop at walls and hard surfaces
    shapely.prepare(blocked); shapely.prepare(builds); shapely.prepare(nogo)
    roads_lines = [(LineString(r["pts"]), r) for r in D.in_cell("roads", cell)
                   if r["kind"] in ("residential", "service", "footway", "path") and len(r["pts"]) > 1]

    hedges, lines, plots = [], [], []
    for b in D.buildings:
        if b.cell != cell or b.area < 24: continue
        r = rng(b.id, "cell")
        f = _front(b)
        if not f: continue
        mid, n, t, e = f
        p0 = (mid[0] + n[0] * 1.0, mid[1] + n[1] * 1.0)
        # aim at the nearest street: the closest point of a mapped road line, else the blocked edge
        best, bd = None, 1e18
        for g, _ in roads_lines:
            q = nearest_points(Point(p0), g)[1]
            d = (q.x - p0[0]) ** 2 + (q.y - p0[1]) ** 2
            if d < bd: bd, best = d, (q.x, q.y)
        if best is None: continue
        if math.sqrt(bd) > 60: continue
        # gentle S-curve so the path is not a rule: one jittered middle point
        mx, my = (p0[0] + best[0]) / 2, (p0[1] + best[1]) / 2
        j = r.uniform(-1.6, 1.6)
        mid_p = (mx - n[1] * j, my + n[0] * j)
        line = LineString([p0, mid_p, best])
        pts = [(p.x, p.y) for p in _trim(_samples(line, 2.2), nogo)]
        if len(pts) < 2 or math.dist(pts[0], pts[-1]) < 2.0: continue
        pts = [(x, y) for x, y in pts if inset.contains(Point(x, y))]
        if len(pts) < 2: continue
        w = r.uniform(1.0, 1.5)
        if b.kind in ("retail", "restaurant") or (b.levels or 1) >= 3:
            m.ribbon("paving", pts, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color=r.choice(PAVE_TINTS))
        else:
            m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color=r.choice(GRAVEL_TINTS))
        # a low hedge along one side of the front garden, kept clear of the path
        if r.random() < 0.4 and (b.levels or 1) <= 2:
            side = r.choice((-1, 1))
            for k in range(3):
                off = side * (1.3 + k * 0.4)
                L = r.uniform(3.5, 8.0)
                a = (p0[0] + t[0] * off + n[0] * r.uniform(0.5, 2.0), p0[1] + t[1] * off + n[1] * r.uniform(0.5, 2.0))
                bb = (a[0] + t[0] * side * L, a[1] + t[1] * side * L)
                seg = LineString([a, bb])
                if any(not inset.contains(Point(*q)) for q in (a, bb)): continue
                if blocked.intersects(seg) or builds.intersects(seg): continue
                hedges.append((seg, r.uniform(*HEDGE_H), rng(b.id, "hedge%d" % k)))
                break
        # clothes line and vegetable plot in the side / back yard of some houses
        if (b.levels or 1) <= 2 and b.kind not in ("retail", "restaurant"):
            depth = math.sqrt(b.area)
            back = (mid[0] - n[0] * (depth * 0.5 + 3.5), mid[1] - n[1] * (depth * 0.5 + 3.5))
            spot_ok = (inset.contains(Point(back)) and not blocked.intersects(Point(back).buffer(1.5))
                       and not builds.intersects(Point(back).buffer(1.2)))
            if spot_ok:
                if r.random() < 0.5:
                    lines.append((back, t, r))
                if r.random() < 0.4:
                    side = r.choice((-1, 1))
                    c = (back[0] + t[0] * side * 6.0, back[1] + t[1] * side * 6.0)
                    if (inset.contains(Point(c)) and not blocked.intersects(Point(c).buffer(3.0))
                            and not builds.intersects(Point(c).buffer(1.0))):
                        plots.append((c, t, n, r))

    for seg, h, r in hedges[:9]:
        n = max(2, int(seg.length / 1.2) + 1)
        P = np.array([[seg.interpolate(seg.length * i / (n - 1)).x, seg.interpolate(seg.length * i / (n - 1)).y] for i in range(n)])
        z = ground(P[:, 0], P[:, 1])
        kit.hedge(m, P, z, h, 0, r)
    for back, t, r in lines[:8]:
        L = r.uniform(4.5, 6.5)
        posts = []
        for k in (-1, 0, 1):
            px, py = back[0] + t[0] * L / 2 * k, back[1] + t[1] * L / 2 * k
            z = ground(px, py)
            m.tube("metal_dark", [(px, py, z), (px, py, z + 2.0)], 0.028, 5, "#6d7073")
            posts.append((px, py, z))
        for a, b_ in ((posts[0], posts[1]), (posts[1], posts[2])):
            midz = (a[2] + b_[2]) / 2 - 0.18
            m.tube("metal_dark", [(a[0], a[1], a[2] + 1.9), (( a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2, midz),
                                  (b_[0], b_[1], b_[2] + 1.9)], 0.010, 3, "#4c4f52")
    for c, t, nrm, r in plots[:5]:
        a, b_ = r.uniform(3.5, 5.0), r.uniform(2.5, 4.0)       # half sizes
        u, v = (t[0], t[1]), (nrm[1], -nrm[0])
        corners = [(c[0] + u[0] * a * su + v[0] * b_ * sv, c[1] + u[1] * a * su + v[1] * b_ * sv)
                   for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        poly = Polygon(corners)
        if not all(inset.contains(Point(*q)) for q in corners): continue
        if blocked.intersects(poly) or builds.intersects(poly): continue
        soil = Polygon([(c[0] + (x - c[0]) * 0.92, c[1] + (y - c[1]) * 0.92) for x, y in corners])
        m.drape("soil", soil, 0.10, 2.0, color=r.choice(SOIL_TINTS))
        ring = corners + [corners[0]]
        zs = [ground(x, y) for x, y in ring]
        for i in range(4):                                       # corner and mid posts
            for f in (0.0, 0.5):
                x = ring[i][0] + (ring[i + 1][0] - ring[i][0]) * f
                y = ring[i][1] + (ring[i + 1][1] - ring[i][1]) * f
                z = ground(x, y)
                m.tube("metal_dark", [(x, y, z), (x, y, z + 1.05)], 0.024, 5, "#74706a")
        for h in (0.5, 0.95):                                     # two wires around
            m.tube("metal_dark", [(x, y, ground(x, y) + h) for x, y in ring], 0.008, 3, "#55524d")


def _standing(cell, x, y):
    """A spot beside the mapped point: pushed out of the lane, on pavement if there is any."""
    sf = surfaces(cell)
    pav = sf.get("pavement")
    roads = [(LineString(r["pts"])) for r in D.in_cell("roads", cell)
             if r["kind"] in ("residential", "service") and len(r["pts"]) > 1]
    best = None
    for g in roads:
        q = nearest_points(Point(x, y), g)[1]
        loc = shapely.line_locate_point(g, q)
        q2 = shapely.line_interpolate_point(g, min(loc + 2, g.length))
        ang = math.degrees(math.atan2(q2.y - q.y, q2.x - q.x))
        pa = math.radians(ang + 90)
        for side in (1, -1):
            for off in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0):
                px, py = x + math.cos(pa) * off * side, y + math.sin(pa) * off * side
                if R.in_lane(px, py, 0.3): continue
                if best is None or off < best[0]:
                    onpav = pav is not None and pav.contains(Point(px, py))
                    best = (off, px, py, ang, onpav)
                    break
            if best and best[1] is not None and math.hypot(best[1] - x, best[2] - y) <= off + 0.01: break
        if best: break
    return best


def place(cell):
    for p in D.points.get("bus_stop", []):
        if p["cell"] != cell: continue
        s = _standing(cell, p["x"], p["y"])
        if not s: continue
        _, x, y, ang, onpav = s
        z = ground(x, y) + (0.13 if onpav else 0.06)
        yield "furniture/bench_iron", x, y, z, ang + 180.0 + rng(x, y, "benchrot").uniform(-5, 5), 1.0
    # bins where the shops are
    for bid, k in (("w175189148", 2), ("w1539185740", 1), ("w441984231", 1)):
        b = D.by_id.get(bid)
        if not b: continue
        f = _front(b)
        if not f: continue
        mid, n, t, e = f
        r = rng(bid, "bins")
        for i in range(k):
            x = mid[0] + n[0] * r.uniform(1.5, 3.0) + t[0] * (i - (k - 1) / 2) * 1.4
            y = mid[1] + n[1] * r.uniform(1.5, 3.0) + t[1] * (i - (k - 1) / 2) * 1.4
            if R.in_lane(x, y, 0.4): x, y = mid[0] + n[0] * 1.2, mid[1] + n[1] * 1.2
            yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0