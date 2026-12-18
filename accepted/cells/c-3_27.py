"""c-3_27: Lyulin 7 courtyards around Yordan Antonov street (bl. 709, 718, 720, 721, 722),
the kindergarten "Ран Босилек" with its yard, the shop row (Вълшебното място, Minimart,
КАМ Маркет), the playgrounds and the fitness corner.

The generic modules give the blocks, the lawns and the mapped furniture; what they leave empty
is what people made here: worn dirt paths from the stairwell doors to the pavement, clothes
lines in the courtyards, a low rail fence + sandbox + flower beds around the kindergarten yard,
a paved apron with a café terrace in front of the shop row, and benches under the trees that
have no mapped bench.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

SOIL_TINT = "#d3c9b4"          # worn earth of a thousand feet, warm grey-brown
PAVE_TINT = "#b6b2aa"
CLOTH = ["#c8d0d8", "#d8cfc0", "#b8c4b0", "#cbb8a8", "#a8b8c8", "#d6cec0"]
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "parking": 0.0, "bare": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _site(cell):
    sf = surfaces(cell)
    pts = [(p["x"], p["y"], p.get("tags") or {}) for k in ("tree", "bench", "waste_disposal", "waste_basket")
           for p in D.points.get(k, []) if p.get("cell") == cell]
    return sf, pts


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _ok(sf, x, y):
    return _cls(sf, x, y) not in _BLOCK and not R.in_lane(x, y, .3)


def _near(sf, x, y, kinds):
    """nearest point of the union of `kinds` surfaces"""
    bd, best = 1e18, None
    for k in kinds:
        g = sf.get(k)
        if g is None: continue
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q.x, q.y)
    return best


def _clean(pts, keep):
    """clip a polyline to the cell and drop the parts inside traffic lanes; longest run wins"""
    ls = LineString(pts)
    g = ls.intersection(keep)
    if g.is_empty: return None
    parts = list(g.geoms) if g.geom_type == "MultiLineString" else [g]
    best = None
    for p in parts:
        coords = [tuple(c) for c in p.coords]
        if p.length < 3: continue
        runs, cur = [], []
        for (x, y) in coords:
            if R.in_lane(x, y, .6):
                if len(cur) > 1: runs.append(cur)
                cur = []
            else:
                cur.append((x, y))
        if len(cur) > 1: runs.append(cur)
        runs.sort(key=len, reverse=True)
        if runs and (best is None or len(runs[0]) > len(best)): best = runs[0]
    return best


def _worn(m, a, b, r, w=1.15, keep=None, blocked=None):
    """a worn desire path: a slightly curved dirt ribbon from a to b"""
    ax, ay = a; bx, by = b
    L = math.hypot(bx - ax, by - ay)
    if L < 2 or L > 60: return
    n = max(2, int(L / 3))
    nx, ny = -(by - ay) / L, (bx - ax) / L
    pts = []
    for i in range(n + 1):
        t = i / n
        j = r.uniform(-.8, .8) * math.sin(math.pi * t)
        pts.append((ax + (bx - ax) * t + nx * j, ay + (by - ay) * t + ny * j))
    if blocked is not None:
        for (x, y) in pts:
            if blocked.contains(Point(x, y)): return
    if keep is not None:
        pts = _clean(pts, keep)
        if not pts or len(pts) < 2: return
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + .09, SOIL_TINT)


def _door_paths(m, cell, sf, r, keep, blocked):
    """from every block's street-facing wall towards the nearest pavement: the way people
    actually walk from the stairwell door to the street"""
    pave = ("pavement", "path_paved")
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments", "retail", "public", "yes", "commercial"): continue
        e = b.main_edge()
        ring = b["ring"]
        p, q = np.array(ring[e["i"]], float), np.array(ring[(e["i"] + 1) % len(ring)], float)
        d = (q - p) / (np.hypot(*(q - p)) or 1)
        nrm = np.array([d[1], -d[0]])
        # outward normal: ring is ccw so (dy, -dx) points out
        mid = (p + q) / 2 + nrm * 1.2
        tgt = _near(sf, mid[0], mid[1], pave)
        if tgt is None: continue
        v = np.array(tgt) - mid
        dist = np.hypot(*v)
        if dist > 55: continue
        # a couple of stairwell doors along the edge, not one
        for k in range(2):
            at = .3 + .4 * k + r.uniform(-.08, .08)
            s = p + (q - p) * at + nrm * 1.0
            t2 = _near(sf, s[0], s[1], pave)
            if t2 is None: continue
            v2 = np.array(t2) - s
            if not np.isfinite(v2).all() or np.hypot(*v2) > 55: continue
            _worn(m, tuple(s), tuple(t2), r, keep=keep, blocked=blocked)


def _clothesline(m, a, b, r, sag=.25):
    """two steel posts with a sagging wire and a few hung cloths"""
    ax, ay = a; bx, by = b
    za, zb = ground(ax, ay), ground(bx, by)
    for (x, y, z) in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal", [(x, y, z), (x, y, z + 1.9)], .035, 6)
    pts = []
    for i in range(7):
        t = i / 6
        pts.append((ax + (bx - ax) * t, ay + (by - ay) * t,
                    za + (zb - za) * t + 1.85 - sag * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .012, 5)
    for i in range(r.randrange(2, 4)):
        t = r.uniform(.15, .8)
        x = ax + (bx - ax) * t; y = ay + (by - ay) * t
        z = za + (zb - za) * t + 1.85 - sag * math.sin(math.pi * t)
        w, h = r.uniform(.7, 1.1), r.uniform(.8, 1.2)
        col = CLOTH[r.randrange(len(CLOTH))]
        dx, dy = (bx - ax), (by - ay)
        L = math.hypot(dx, dy) or 1
        ux, uy = dx / L * w / 2, dy / L * w / 2
        m.quad("fabric", (x - ux, y - uy, z), (x + ux, y + uy, z),
               (x + ux, y + uy, z - h), (x - ux, y - uy, z - h), col)


def _rail_fence(m, ring, gate=None, h=1.4, skip_lane=False, blocked=None):
    """low steel rail fence: posts every 2.2 m, two rails; gate = a gap centre on the ring"""
    R_ = list(ring)
    if R_[0] != R_[-1]: R_.append(R_[0])
    acc = 0.0; posts = []; next_post = 0.0; prev_kept = True
    for i in range(len(R_) - 1):
        p, q = np.array(R_[i], float), np.array(R_[i + 1], float)
        L = math.hypot(*(q - p))
        if L < .1: continue
        u = np.array([(q - p)[0] / L, (q - p)[1] / L])
        s = 0.0
        while s < L:
            step = min(2.2, L - s)
            if acc + s >= next_post - 1e-6:
                x, y = p + u * s
                kept = (gate is None or math.hypot(x - gate[0], y - gate[1]) > 1.4) \
                    and not (skip_lane and R.in_lane(x, y, .8)) \
                    and not (blocked is not None and blocked.contains(Point(x, y)))
                if kept:
                    posts.append([x, y, ground(x, y), not prev_kept])   # 4th: first post of a new run
                prev_kept = kept
                next_post += 2.2
            s += step
        acc += L
    for (x, y, z, _new) in posts:
        m.tube("metal", [(x, y, z), (x, y, z + h)], .04, 6)
    # rails: polyline through consecutive posts of one run (broken at gates, lanes, buildings)
    runs, cur = [], []
    for post in posts:
        x, y, z, new = post
        if new and cur: runs.append(cur); cur = []
        cur.append((x, y, z))
    if len(cur) > 1: runs.append(cur)
    for run in runs:
        for hh in (.55, h - .15):
            m.tube("metal", [(x, y, z + hh) for (x, y, z) in run], .025, 5)


def build(cell, m, lod):
    r = rng(cell, "detail")
    sf, pts = _site(cell)
    bx = D.cells[cell]["bounds"]
    keep = SBox(*bx)
    blds = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(keep)])

    # ---- worn paths from the blocks to the pavement (both lods; they are cheap)
    if lod == 0:
        _door_paths(m, cell, sf, r, keep, blds)

        # ---- clothes lines in the courtyards of 718 / 720 / 721 / 722
        for (ax, ay, bx2, by2) in [(-2352, 3946, -2344, 3941), (-2378, 3862, -2370, 3857),
                                   (-2290, 3868, -2282, 3864), (-2334, 3806, -2326, 3803)]:
            if not (keep.contains(Point(ax, ay)) and keep.contains(Point(bx2, by2))): continue
            if not (_ok(sf, ax, ay) and _ok(sf, bx2, by2)): continue
            _clothesline(m, (ax, ay), (bx2, by2), r)

        # ---- kindergarten yard: rail fence with a gate to the building, sandbox, flower beds
        for a in D.in_cell("areas", cell):
            if a.get("kind") != "amenity=kindergarten": continue
            poly = Polygon(a["ring"], a.get("holes") or ())
            if poly.is_empty or not keep.intersects(poly): continue
            poly = poly.intersection(SBox(*bx).buffer(-1.0))      # the yard reaches into the next cells
            if poly.is_empty: continue
            ring = list(poly.exterior.coords)
            # gate on the side nearest the kindergarten building
            kb = D.by_id.get("r20017824")
            gx, gy = (kb["centre"] if kb else (-2232, 3836))
            c = poly.centroid
            # nearest ring point towards the building = the gate
            best, bd = None, 1e18
            for i in range(len(ring) - 1):
                p, q = np.array(ring[i], float), np.array(ring[i + 1], float)
                mid = (p + q) / 2
                d = math.hypot(mid[0] - gx, mid[1] - gy)
                if d < bd: bd, best = d, tuple(mid)
            _rail_fence(m, ring, gate=best, h=1.5, skip_lane=True, blocked=blds)
            # sandbox: a sand circle in the yard
            sx, sy = c.x - 3, c.y - 2
            if _cls(sf, sx, sy) in ("grass", "yard", None) and not blds.contains(Point(sx, sy)):
                ang = np.linspace(0, 2 * math.pi, 10, endpoint=False)
                m.polygon("sand", [(sx + 1.6 * math.cos(t), sy + 1.6 * math.sin(t)) for t in ang],
                          float(ground(sx, sy)) + .10)
            # flower beds along two fence sides
            for i in range(2, min(6, len(ring) - 1)):
                p, q = np.array(ring[i], float), np.array(ring[i + 1], float)
                mid = (p + q) / 2
                inn = np.array([c.x, c.y]) - mid
                inn = inn / (np.hypot(*inn) or 1)
                p2, q2 = p + inn * .3, q + inn * .3
                strip = Polygon([p2, q2, q2 - inn * 1.1, p2 - inn * 1.1])
                if keep.contains(strip.representative_point()) and not blds.contains(strip.representative_point()):
                    m.drape("soil", strip, .10, 4, "#d8d4cc")

    if lod == 1:
        # far view: only the worn paths and the shop apron read at distance
        _door_paths(m, cell, sf, rng(cell, "detail1"), keep, blds)

    # ---- paved apron in front of the shop row (lod 0 and 1)
    for a in D.in_cell("buildings", cell):
        if a["kind"] != "retail": continue
        poly = Polygon(a["ring"], a.get("holes") or ())
        if poly.is_empty: continue
        road = _near(sf, poly.centroid.x, poly.centroid.y, ("pavement", "path_paved", "carriageway"))
        if road is None: continue
        apron = poly.buffer(4.0, join_style=2).difference(
            shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])).intersection(keep)
        if apron.is_empty or apron.area < 12: continue
        m.drape("paving", apron, .13, 8, PAVE_TINT)


def place(cell):
    """benches under the trees that have none, café tables at the restaurant, shops' bins"""
    sf, pts = _site(cell)
    keep = SBox(*D.cells[cell]["bounds"])
    tr = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    benches = [(p["x"], p["y"]) for p in D.points.get("bench", []) if p.get("cell") == cell]
    r = rng(cell, "place")
    out = []
    for (x, y) in tr:
        if not _ok(sf, x, y): continue
        if any(math.hypot(x - bx, y - by) < 14 for bx, by in benches): continue
        if r.random() > .45: continue
        a = r.uniform(0, 360)
        # a bench a few metres from the trunk, facing the nearest path
        bx2, by2 = x + math.cos(math.radians(a)) * 3.2, y + math.sin(math.radians(a)) * 3.2
        if not _ok(sf, bx2, by2): continue
        c = _cls(sf, bx2, by2)
        if c not in ("grass", "yard", "wood", None): continue
        rot = r.uniform(0, 360)
        out.append(("furniture/bench_iron" if r.random() < .5 else "furniture/bench",
                    bx2, by2, float(ground(bx2, by2)) + _DZ.get(c, 0), rot, r.uniform(.95, 1.1)))
        benches.append((bx2, by2))
        if r.random() < .3:
            out.append(("furniture/bin_steel", bx2 + 1.4, by2, float(ground(bx2, by2)) + _DZ.get(c, 0), 0, 1.0))
    # café terrace at the restaurant (Вълшебното място) and benches at the markets
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "retail": continue
        cx, cy = b["centre"]
        poly = Polygon(b["ring"])
        c = np.array([poly.centroid.x, poly.centroid.y])
        # towards the street side: the nearest pavement
        pv = _near(sf, c[0], c[1], ("pavement", "path_paved"))
        if pv is None: continue
        v = np.array(pv) - c
        L = np.hypot(*v) or 1
        u = v / L
        s = c + u * (L * .55)
        if not _ok(sf, s[0], s[1]): continue
        z = float(ground(s[0], s[1])) + .13
        rot = math.degrees(math.atan2(u[1], u[0]))
        if b["id"] == "w26668134":                       # restaurant: two tables, two benches
            for k in (-2.2, 2.2):
                tx, ty = s[0] - u[1] * k, s[1] + u[0] * k
                if _ok(sf, tx, ty):
                    out.append(("furniture/picnic_table", tx, ty, z, rot + 90, 1.0))
            for k in (-2.2, 2.2):
                tx, ty = s[0] - u[1] * (k + 1.2), s[1] + u[0] * (k + 1.2)
                if _ok(sf, tx, ty):
                    out.append(("furniture/bench", tx, ty, z, rot + 90, 1.0))
        else:                                            # markets: a bench and a bin
            if _ok(sf, s[0], s[1]):
                out.append(("furniture/bench_iron", s[0], s[1], z, rot, 1.0))
            out.append(("furniture/bin_steel", s[0] + 1.6 * u[0], s[1] + 1.6 * u[1], z, 0, 1.0))
            out.append(("furniture/bike_rack", s[0] - 2.0 * u[1], s[1] + 2.0 * u[0], z, rot, 1.0))
    return [o for o in out if keep.contains(Point(o[1], o[2]))]