"""c-4_14: the north end of Ovcha kupel 1 - bl. 514/518/520/522/525, the restaurant and the car park.

Worn slab paths from the staircases to the service roads, a paved terrace in front of the
restaurant, a parking booth with a barrier at the car park entrance, container pads,
benches and bins by the blocks. The grass and scrub east of bl. 520 is left as it is.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng
from ks import roads as R

PATH_W, PATH_DZ = 2.2, 0.09        # slab path, above the yard patches (.035-.06), under pavement (.13)
BOOTH = (2.2, 1.8, 2.5)            # parking booth, m
BARRIER_L, BARRIER_H = 5.0, 1.0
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


def _area_ring(cell, tag):
    for a in D.in_cell("areas", cell):
        if a.get("kind") == tag:
            return shapely.Polygon(a["ring"])
    return None


def build(cell, m, lod):
    lanes, houses, sf = _ctx(cell)
    r = rng(cell, "court")
    step = 8 if lod == 0 else 16
    by_id = {b["id"]: b for b in D.buildings}
    cb = sbox(*D.cells[cell]["bounds"])

    # ---- slab paths along the panel blocks ---------------------------------------
    for bid in ("w167325998", "w167326012", "w24401678", "w167326008", "w167326002"):
        b = by_id.get(bid)
        if not b: continue
        for a, c in _walk_lines(b):
            for f in _frags(a, c, lanes, houses):
                _path(m, f, PATH_W, "paving", PATH_DZ, step, lanes, houses, r.choice(TINTS), clip=cb)
    # link from the restaurant to bl. 520's court and to the shop row
    _path(m, [(-2506, 1262), (-2498, 1266), (-2492, 1276)], 1.6, "gravel", .08, step, lanes, houses, clip=cb)
    _path(m, [(-2545, 1306), (-2540, 1316), (-2536, 1326)], 1.6, "gravel", .08, step, lanes, houses, clip=cb)

    if lod == 0:
        # ---- restaurant terrace: paving slab pad on its open side ------------------
        b = by_id.get("w442126475")
        if b:
            cx, cy = b["centre"]
            for dx, dy in ((0, -8), (8, 0), (0, 8), (-8, 0)):
                p = (cx + dx, cy + dy)
                if not _free(p, lanes, houses, gap=.6): continue
                if houses.buffer(1.0).contains(Point(*p)): continue
                g = sbox(p[0] - 4, p[1] - 3, p[0] + 4, p[1] + 3)
                m.drape("paving_slab", g, .12, 4)
                break
        # ---- parking booth and barrier at the car park entrance --------------------
        park = _area_ring(cell, "amenity=parking")
        if park is not None:
            x0, y0, x1, y1 = D.cells[cell]["bounds"]
            # entrance from the road that runs along the park's west/south edge
            p = (-2512.0, 1396.0)
            if _free(p, lanes, houses, gap=.8) and not houses.contains(Point(*p)):
                z = ground(*p)
                bw, bd, bh = BOOTH
                m.prism("plaster", [(p[0] - bw / 2, p[1] - bd / 2), (p[0] + bw / 2, p[1] - bd / 2),
                                    (p[0] + bw / 2, p[1] + bd / 2), (p[0] - bw / 2, p[1] + bd / 2)], z + .05, z + bh)
                m.prism("roof_bitumen", [(p[0] - bw / 2 - .15, p[1] - bd / 2 - .15), (p[0] + bw / 2 + .15, p[1] - bd / 2 - .15),
                                         (p[0] + bw / 2 + .15, p[1] + bd / 2 + .15), (p[0] - bw / 2 - .15, p[1] + bd / 2 + .15)], z + bh, z + bh + .12)
                # barrier arm across the entrance, slightly raised look: straight arm
                d = np.array([.66, -.75]); d /= np.hypot(*d)
                a = (p[0] + d[0] * .9, p[1] + d[1] * .9)
                bpt = (a[0] + d[0] * BARRIER_L, a[1] + d[1] * BARRIER_L)
                m.box("flat", ((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2, z + BARRIER_H), (BARRIER_L, .12, .12),
                      rot=math.degrees(math.atan2(d[1], d[0])), color="#b8452c", bottom=False)
                for t in np.arange(0, 1.0, .25):                    # red/white stripes
                    q = (a[0] + d[0] * BARRIER_L * t, a[1] + d[1] * BARRIER_L * t)
                    m.box("flat", (q[0], q[1], z + BARRIER_H), (.35, .13, .13),
                          rot=math.degrees(math.atan2(d[1], d[0])), color="#efece2", bottom=False)
                for s in (-1, 1):                                   # entrance bollards
                    q = (p[0] + d[0] * 1.6 - d[1] * s * 3.2, p[1] + d[1] * 1.6 + d[0] * s * 3.2)
                    if _free(q, lanes, houses, gap=.3):
                        _post(m, q[0], q[1], ground(*q), .9, s=.12, mat="metal")
        # ---- container pads ---------------------------------------------------------
        for cx, cy in ((-2545, 1322), (-2462, 1332)):
            g = sbox(cx - 4, cy - 1.6, cx + 4, cy + 1.6)
            if lanes.intersects(g) or houses.intersects(g): continue
            m.drape("paving_slab", g, .075, 4)


def place(cell):
    lanes, houses, sf = _ctx(cell)
    r = rng(cell, "props")
    out = []
    by_id = {b["id"]: b for b in D.buildings}

    def ok(p, gap=.8):
        return _free(p, lanes, houses) and not lanes.buffer(gap).contains(Point(*p)) and not houses.buffer(.6).contains(Point(*p))

    # benches: block courts, restaurant, shop row
    for p in ((-2548, 1210), (-2530, 1214), (-2492, 1288), (-2478, 1290), (-2502, 1262), (-2544, 1308), (-2488, 1352), (-2470, 1356)):
        if not ok(p, 1.0): continue
        k = _surf(sf, p)
        if k not in ("yard", "grass", "pavement", "path_paved", "bare"): continue
        z = ground(*p) + (.11 if k in ("pavement", "path_paved") else .07)
        out.append(("furniture/bench", round(p[0], 1), round(p[1], 1), round(z, 2), round(r.uniform(0, 360)), 1))
    # bins by the blocks and the restaurant
    for p in ((-2540, 1212), (-2500, 1264), (-2486, 1292), (-2540, 1310), (-2480, 1352)):
        if not ok(p, 1.0): continue
        k = _surf(sf, p)
        if k not in ("yard", "grass", "pavement", "bare"): continue
        out.append(("furniture/bin_steel", round(p[0], 1), round(p[1], 1), round(ground(*p) + .07, 2), round(r.uniform(0, 360)), 1))
    # container groups on the pads
    for cx, cy in ((-2545, 1322), (-2462, 1332)):
        for dx in (-1.4, 0, 1.4):
            p = (cx + dx, cy)
            if ok(p, 1.0):
                out.append(("furniture/container_green", round(p[0], 1), round(p[1], 1), round(ground(*p) + .08, 2), 90, 1))
    # picnic tables on the restaurant terrace
    b = by_id.get("w442126475")
    if b:
        cx, cy = b["centre"]
        for dx, dy in ((0, -8), (8, 0), (0, 8), (-8, 0)):
            p = (cx + dx - 1.5, cy + dy)
            if ok(p):
                out.append(("furniture/picnic_table", round(p[0], 1), round(p[1], 1), round(ground(*p) + .12, 2), round(r.uniform(0, 360)), 1))
                p2 = (cx + dx + 1.5, cy + dy + 1.0)
                if ok(p2):
                    out.append(("furniture/picnic_table", round(p2[0], 1), round(p2[1], 1), round(ground(*p2) + .12, 2), round(r.uniform(0, 360)), 1))
                break
    # bike rack by the shop row
    for p in ((-2549, 1305),):
        if ok(p, 1.2):
            out.append(("furniture/bike_rack", p[0], p[1], round(ground(*p) + .12, 2), round(r.uniform(0, 180)), 1))
    return out