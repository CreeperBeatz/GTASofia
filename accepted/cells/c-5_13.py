"""c-5_13: dvorite of zh.k. Ovcha kupel 1 (bl. 505-507, 414) and the Montevideo shop row.

Worn slab paths from the staircase entrances to the service roads, benches by the trees,
container sites on concrete pads, small fenced garden plots and clothes poles in the
strip between bl. 414 and the shops, picnic tables by the fast food.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng
from ks import roads as R

PATH_W, PATH_DZ = 2.2, 0.09        # slab path, above the yard patches (.035-.06), under pavement (.13)
GARDEN = (5.0, 4.0)                # small plot, m
FENCE_H = 1.05
CLOTH_H = 2.3
TINTS = [None, "#e8e4da", "#ded9cf", "#e2ded2"]

_C = {}


def _ctx(cell):
    if cell in _C: return _C[cell]
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    near = sbox(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
    lanes = unary_union([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)])
    houses = unary_union([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(lanes); shapely.prepare(houses)
    sf = surfaces_of(cell)
    _C[cell] = (lanes, houses, sf)
    return _C[cell]


def surfaces_of(cell):
    try:
        from ks import surfaces
        return surfaces(cell)
    except Exception:
        return {}


def _free(p, lanes, houses, gap=.0):
    q = Point(p)
    if lanes.contains(q) or houses.contains(q): return False
    return gap <= 0 or not lanes.buffer(gap).contains(q)


def _surf(sf, p):
    """Ground class under a point."""
    q = Point(p)
    for k, g in sf.items():
        if g.contains(q): return k
    return "?"


def _path(m, pts, width, mat, dz, step, lanes, houses, tint=None, clip=None):
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2).difference(lanes).difference(houses)
    if clip is not None: g = g.intersection(clip)
    if g.is_empty or g.area < 1: return
    m.drape(mat, g, dz, step, tint)


def _walk_lines(b, off=2.6, min_len=14):
    """Offset polylines along the long facades of a building, 2.6 m out."""
    ring = [np.asarray(p, float) for p in b["ring"]]
    out = []
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = float(np.hypot(*(q - p)))
        if L < min_len: continue
        d = (q - p) / L
        nrm = np.array([d[1], -d[0]])            # ccw ring -> outward
        out.append((p + nrm * off, q + nrm * off))
    return out


def _frags(a, b, lanes, houses, gap=.3):
    """Free sub-lists of the segment a-b (points outside lanes and houses)."""
    L = float(np.hypot(*(b - a))) or 1e-9
    ts = np.arange(0, 1.0001, min(.9, 1.0 / L))
    pts = [a + (b - a) * t for t in ts]
    frags, cur = [], []
    for p in pts:
        if _free(p, lanes, houses) and not lanes.buffer(gap).contains(Point(*p)):
            cur.append(tuple(p))
        elif cur:
            frags.append(cur); cur = []
    if len(cur) > 1: frags.append(cur)
    return [f for f in frags if LineString(f).length > 4]


def _post(m, x, y, z0, h, s=.07, mat="metal_dark"):
    r = s / 2
    ring = [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
    m.prism(mat, ring, z0, z0 + h)


def _fence(m, pts, lanes, h=FENCE_H, mat="metal_dark"):
    """Wood fence: 0.09 m posts every 2 m, two 0.13 m boards (double sided); cut where it would block a road."""
    line = LineString(pts)
    for piece in R.clear(list(line.coords)):
        pl = LineString(piece)
        if pl.length < .5: continue
        n = max(1, int(round(pl.length / 2.0)))
        top = []
        for i in range(n + 1):
            p = pl.interpolate(pl.length * i / n)
            z = ground(p.x, p.y)
            _post(m, p.x, p.y, z, h + .06, s=.09, mat="wood")
            top.append((p.x, p.y, z))
        for j in range(len(top) - 1):
            (x0, y0, z0), (x1, y1, z1) = top[j], top[j + 1]
            L = math.hypot(x1 - x0, y1 - y0) or 1e-9
            nx, ny = -(y1 - y0) / L * .014, (x1 - x0) / L * .014
            for hz in (.52, .95):
                for sx in (1, -1):
                    a = (x0 + sx * nx, y0 + sx * ny, z0 + hz)
                    b = (x1 + sx * nx, y1 + sx * ny, z1 + hz)
                    c = (b[0], b[1], b[2] + .13)
                    d = (a[0], a[1], a[2] + .13)
                    m.quad("wood", a, b, c, d, color=(.42, .34, .26) if sx > 0 else (.36, .29, .22))


def _garden(m, cx, cy, ang, r, lanes, houses):
    """A small fenced plot with soil inside; returns its centre for shrub placement."""
    w, h = GARDEN[0] * r.uniform(.8, 1.3), GARDEN[1] * r.uniform(.8, 1.2)
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ring = [(cx + u * w / 2 * c - v * h / 2 * s, cy + u * w / 2 * s + v * h / 2 * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    g = shapely.Polygon(ring)
    if any(lanes.intersects(g.boundary) for _ in (0,)) or houses.intersects(g): return None
    m.drape("soil", g, .10, 4)
    _fence(m, ring + [ring[0]], lanes)
    return (cx, cy)


def _clothline(m, a, b, r):
    """Two poles and a sagging line between them."""
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        _post(m, p[0], p[1], z, CLOTH_H, s=.09, mat="metal")
    n = 6
    prev = None
    for i in range(n + 1):
        t = i / n
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + CLOTH_H - .12 - .25 * math.sin(math.pi * t)
        if prev: m.quad("metal", (prev[0], prev[1], prev[2]), (x, y, z), (x, y, z + .004), (prev[0], prev[1], prev[2] + .004))
        prev = (x, y, z)


def build(cell, m, lod):
    lanes, houses, sf = _ctx(cell)
    r = rng(cell, "court")
    step = 8 if lod == 0 else 16
    by_id = {b["id"]: b for b in D.buildings}

    # ---- slab paths along the panel blocks and the shops -------------------------
    cb = sbox(*D.cells[cell]["bounds"])
    ids = ["w167325983", "w167325984", "w167325985", "w167325897"]     # bl. 505-507, 414
    for bid in ids:
        b = by_id.get(bid)
        if not b: continue
        for a, c in _walk_lines(b):
            for f in _frags(a, c, lanes, houses):
                _path(m, f, PATH_W, "paving", PATH_DZ, step, lanes, houses, r.choice(TINTS), clip=cb)

    # cross paths: from each block's middle to the service road on both sides
    for bid in ids[:3]:
        b = by_id.get(bid)
        if not b: continue
        cx, cy = b["centre"]
        for dx, dy in ((0, -14), (0, 14)):
            a, c = np.array([cx + dx, cy + dy]), np.array([cx + dx * .2, cy + dy * 2.2])
            for f in _frags(a, c, lanes, houses):
                _path(m, f, 1.8, "gravel", .08, step, lanes, houses, clip=cb)

    if lod == 0:
        # ---- dry grass patches on the bare yard dirt, breaks up the flat brown -----
        x0, y0, x1, y1 = D.cells[cell]["bounds"]
        for _ in range(110):
            x, y = r.uniform(x0 + 3, x1 - 3), r.uniform(y0 + 3, y1 - 3)
            if _surf(sf, (x, y)) not in ("bare", "yard"): continue
            if lanes.buffer(.6).contains(Point(x, y)) or houses.contains(Point(x, y)): continue
            m.drape("grass_dry", Point(x, y).buffer(r.uniform(1.6, 3.6), resolution=5), .075, 2)
        # ---- allotment gardens along bl. 414's south-east facade -------------------
        b414 = by_id.get("w167325897")
        if b414:
            ring = [np.asarray(p, float) for p in b414["ring"]]
            # the long facade facing the shops: find it by direction
            best = None
            for i in range(len(ring)):
                p, q = ring[i], ring[(i + 1) % len(ring)]
                L = float(np.hypot(*(q - p)))
                if L < 40: continue
                d = (q - p) / L; nrm = np.array([d[1], -d[0]])
                if nrm[0] + nrm[1] > 0 and (best is None or L > best[0]): best = (L, p, d, nrm)
            if best:
                L, p0, d, nrm = best
                gardens = []
                for t in np.arange(6, L - 4, 8.5):
                    a = p0 + d * t
                    c = a + nrm * 6.5                       # plot centre, 6.5 m off the wall
                    if not _free(c, lanes, houses, gap=1.0): continue
                    if _surf(sf, c) not in ("yard", "grass", "bare"): continue
                    g = _garden(m, c[0], c[1], math.degrees(math.atan2(d[1], d[0])), r, lanes, houses)
                    if g: gardens.append((a, c))
                # worn footpath along the garden row, with links to each gate
                if len(gardens) > 2:
                    line = [tuple(a + nrm * 3.6) for a, c in gardens]
                    _path(m, line, 1.4, "gravel", .08, step, lanes, houses, clip=cb)
                    for a, c in gardens:
                        _path(m, [tuple(a + nrm * 3.6), tuple(c)], 1.0, "gravel", .08, step, lanes, houses, clip=cb)
        # clothes poles between the gardens and the shops
        if b414:
            for t in (20, 55, 90):
                a = p0 + d * t + nrm * 11 if best else None
                c2 = a + np.array([4.0, 2.0]) if a is not None else None
                if a is not None and c2 is not None and _free(a, lanes, houses) and _free(c2, lanes, houses):
                    _clothline(m, tuple(a), tuple(c2), r)
        # ---- container sites on concrete pads -------------------------------------
        for cx, cy in ((-2664, 1085), (-2652, 1151)):
            g = sbox(cx - 4, cy - 1.6, cx + 4, cy + 1.6)
            if lanes.intersects(g) or houses.intersects(g): continue
            m.drape("paving_slab", g, .075, 4)
        # ---- picnic tables by the fast food (w423499227, "Palachinkite") ----------
        b = by_id.get("w423499227")
        if b:
            cx, cy = b["centre"]
            for dx, dy in ((2, -9), (6, -9), (10, -9)):
                p = (cx + dx, cy + dy)
                if _free(p, lanes, houses) and _surf(sf, p) in ("yard", "grass", "pavement", "path_paved"):
                    m.polygon("paving_slab", sbox(p[0] - 1.6, p[1] - 1.2, p[0] + 1.6, p[1] + 1.2).exterior.coords, ground(*p) + .12)


def place(cell):
    lanes, houses, sf = _ctx(cell)
    r = rng(cell, "props")
    out = []
    trees = [p for p in D.points["tree"] if p["cell"] == cell]

    def ok(p, gap=.8):
        return _free(p, lanes, houses) and not lanes.buffer(gap).contains(Point(*p))

    # benches by every third tree, facing the nearest block
    blocks = [b for b in D.buildings if b["cell"] == cell and (b.get("levels") or 0) >= 6]
    for i, t in enumerate(trees):
        if i % 3: continue
        for ang in (r.uniform(0, 360),):
            d = 2.6
            p = (t["x"] + d * math.cos(math.radians(ang)), t["y"] + d * math.sin(math.radians(ang)))
            if not ok(p): continue
            k = _surf(sf, p)
            if k not in ("yard", "grass", "pavement", "path_paved", "bare"): continue
            z = ground(*p) + (.11 if k in ("pavement", "path_paved") else .07)
            rot = math.degrees(math.atan2(t["y"] - p[1], t["x"] - p[0])) + 180
            out.append(("furniture/bench", round(p[0], 1), round(p[1], 1), round(z, 2), round(rot), 1))
            break
    # bins near the panel blocks' path ends
    by_id = {b["id"]: b for b in D.buildings}
    for bid in ("w167325983", "w167325984", "w167325985"):
        b = by_id.get(bid)
        if not b: continue
        cx, cy = b["centre"]
        for dx in (-30, 0, 30):
            p = (cx + dx, cy - 12)
            if not ok(p, 1.2): continue
            k = _surf(sf, p)
            if k not in ("yard", "grass", "pavement"): continue
            out.append(("furniture/bin_steel", round(p[0], 1), round(p[1], 1), round(ground(*p) + .07, 2), round(r.uniform(0, 360)), 1))
    # container groups on the pads
    for cx, cy in ((-2664, 1085), (-2652, 1151)):
        for i, dx in enumerate((-1.4, 0, 1.4)):
            p = (cx + dx, cy)
            if ok(p, 1.0):
                out.append(("furniture/container_green", round(p[0], 1), round(p[1], 1), round(ground(*p) + .08, 2), 90, 1))
    # bike racks by the shops
    for p in ((-2735, 1120), (-2739, 1064)):
        if ok(p, 1.5):
            out.append(("furniture/bike_rack", p[0], p[1], round(ground(*p) + .12, 2), round(r.uniform(0, 180)), 1))
    # shrubs in and around the gardens by bl. 414
    for cy in np.arange(1042, 1146, 5.5):
        for cx in (-2756, -2749, -2743):
            p = (cx + r.uniform(-1.5, 1.5), cy + r.uniform(-2, 2))
            if r.random() < .45 or not ok(p): continue
            if _surf(sf, p) not in ("yard", "grass", "bare"): continue
            out.append(("trees/shrub", round(p[0], 1), round(p[1], 1), round(ground(*p) + .06, 2), round(r.uniform(0, 360)), round(r.uniform(.6, 1.1), 2)))
    # picnic tables by the fast food
    b = by_id.get("w423499227")
    if b:
        cx, cy = b["centre"]
        for dx in (2, 6, 10):
            p = (cx + dx, cy - 9)
            if ok(p):
                out.append(("furniture/picnic_table", round(p[0], 1), round(p[1], 1), round(ground(*p) + .1, 2), round(r.uniform(0, 360)), 1))
    # street tree row on the Montevideo west strip (the map data has none there)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    for road in D.in_cell("roads", cell):
        if road.get("width") != 13.0: continue            # bul. Montevideo
        line = R.line(road)
        ts = np.arange(10, line.length - 6, 13)
        pts = [line.interpolate(float(t)) for t in ts]
        for i, p in enumerate(pts):
            a, c2 = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            d = np.array([c2.x - a.x, c2.y - a.y]); d /= float(np.hypot(*d)) or 1
            nrm = np.array([d[1], -d[0]])                 # line runs north -> east side
            q = np.array([p.x, p.y]) - nrm * 11.0         # west strip, ~4.5 m off the carriageway
            if not (x0 - 2 <= q[0] <= x1 + 2 and y0 - 2 <= q[1] <= y1 + 2): continue
            if not ok(q, 1.2): continue
            k = _surf(sf, tuple(q))
            if k not in ("grass", "bare", "yard"): continue
            sp = "ash" if i % 3 else "lime"
            out.append((f"trees/{sp}", round(q[0], 1), round(q[1], 1), round(ground(*q) + .05, 2), round(r.uniform(0, 360)), round(r.uniform(.85, 1.1), 2)))
    # a few extra benches in the courts between the blocks
    for p in ((-2652, 1042), (-2668, 1108), (-2646, 1160), (-2698, 1128)):
        if ok(p, 1.0) and _surf(sf, p) in ("yard", "grass", "pavement", "path_paved"):
            out.append(("furniture/bench", round(p[0], 1), round(p[1], 1), round(ground(*p) + .07, 2), round(r.uniform(0, 360)), 1))
    return out