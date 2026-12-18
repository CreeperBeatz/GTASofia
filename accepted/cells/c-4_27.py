"""c-4_27: the quiet west end - Индира Ганди street, the two-storey houses with their gardens,
the garage and shed, bl. 719 and the four-storey corner with the shop on the ground floor.

The generic modules give the houses, the lawns and the mapped furniture; what they leave empty
is what people made here: worn dirt paths from every gate to the front door and on to the
pavement, clothes lines in the gardens, a few thuja and shrub hedges along the garden edges,
a bench under each tree that has none, and a cafe terrace at the corner shop.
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
    """from every house's and block's street-facing wall towards the nearest pavement: the way
    people actually walk from the gate or the stairwell door to the street"""
    pave = ("pavement", "path_paved")
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments", "retail", "public", "yes", "commercial"): continue
        if b["kind"] == "yes" and (b.get("levels") or 1) < 2: continue   # garage and shed have no path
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
        # a couple of doors along the edge, not one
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


def build(cell, m, lod):
    r = rng(cell, "detail")
    sf, pts = _site(cell)
    bx = D.cells[cell]["bounds"]
    keep = SBox(*bx)
    blds = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(keep)])

    # ---- worn paths from the gates and the stairwells to the pavement (both lods)
    if lod == 0:
        _door_paths(m, cell, sf, r, keep, blds)

        # ---- clothes lines in the gardens and in the court of bl. 719
        for (ax, ay, bx2, by2) in [(-2516, 3858, -2524, 3864), (-2560, 3946, -2552, 3950),
                                   (-2544, 3876, -2536, 3880), (-2445, 3941, -2437, 3945)]:
            mid = ((ax + bx2) / 2, (ay + by2) / 2)
            if not (keep.contains(Point(ax, ay)) and keep.contains(Point(bx2, by2))): continue
            if not (_ok(sf, ax, ay) and _ok(sf, bx2, by2)): continue
            if blds.contains(Point(mid)): continue
            _clothesline(m, (ax, ay), (bx2, by2), r)
    else:
        _door_paths(m, cell, sf, rng(cell, "detail1"), keep, blds)

    # ---- paved apron at the corner shop (lod 0 and 1)
    for a in D.in_cell("buildings", cell):
        if a["kind"] not in ("retail", "restaurant", "commercial"): continue
        poly = Polygon(a["ring"], a.get("holes") or ())
        if poly.is_empty: continue
        road = _near(sf, poly.centroid.x, poly.centroid.y, ("pavement", "path_paved", "carriageway"))
        if road is None: continue
        apron = poly.buffer(4.0, join_style=2).difference(
            shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])).intersection(keep)
        if apron.is_empty or apron.area < 12: continue
        m.drape("paving", apron, .13, 8, PAVE_TINT)


def place(cell):
    """benches under the trees that have none, thuja hedges in the gardens,
    cafe terrace at the corner shop"""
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
        # a bench a few metres from the trunk, on standing ground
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
    # thuja and shrubs along the street-facing edge of every two-storey garden
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "yes" or (b.get("levels") or 1) < 2: continue
        e = b.main_edge()
        ring = b["ring"]
        p, q = np.array(ring[e["i"]], float), np.array(ring[(e["i"] + 1) % len(ring)], float)
        L = math.hypot(*(q - p))
        if L < 3: continue
        d = (q - p) / L
        nrm = np.array([d[1], -d[0]])
        for k in range(r.randrange(2, 5)):
            at = r.uniform(.15, .85)
            s = p + (q - p) * at + nrm * r.uniform(2.0, 4.5)
            if not _ok(sf, s[0], s[1]): continue
            if _cls(sf, s[0], s[1]) not in ("grass", "yard", None): continue
            c = _cls(sf, s[0], s[1])
            nm = ("trees/thuja" if r.random() < .4 else
                  "trees/shrub_b" if r.random() < .5 else "trees/shrub")
            out.append((nm, float(s[0]), float(s[1]), float(ground(s[0], s[1])) + _DZ.get(c, 0),
                        r.uniform(0, 360), r.uniform(.8, 1.3)))
    # cafe terrace at the four-storey corner shop
    for b in D.in_cell("buildings", cell):
        if b["id"] != "w918161583": continue
        poly = Polygon(b["ring"])
        c = np.array([poly.centroid.x, poly.centroid.y])
        pv = _near(sf, c[0], c[1], ("pavement", "path_paved"))
        if pv is None: continue
        v = np.array(pv) - c
        L = np.hypot(*v) or 1
        u = v / L
        s = c + u * (L * .55)
        if not _ok(sf, s[0], s[1]): continue
        z = float(ground(s[0], s[1])) + .13
        rot = math.degrees(math.atan2(u[1], u[0]))
        for k in (-2.0, 2.0):
            tx, ty = s[0] - u[1] * k, s[1] + u[0] * k
            if _ok(sf, tx, ty):
                out.append(("furniture/picnic_table", tx, ty, z, rot + 90, 1.0))
        for k in (-2.0, 2.0):
            tx, ty = s[0] - u[1] * (k + 1.2), s[1] + u[0] * (k + 1.2)
            if _ok(sf, tx, ty):
                out.append(("furniture/bench", tx, ty, z, rot + 90, 1.0))
        out.append(("furniture/bin_steel", s[0] + 2.0 * u[0], s[1] + 2.0 * u[1], z, 0, 1.0))
        out.append(("furniture/bike_rack", s[0] - 2.2 * u[1], s[1] + 2.2 * u[0], z, rot, 1.0))
    return [o for o in out if keep.contains(Point(o[1], o[2]))]