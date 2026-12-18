"""c-5_14: the Ovcha kupel 1 market strip, the Lidl construction site and the blocks 508/527/521.

Worn slab paths along the panel facades, a gravelled market yard with produce stalls and
crates in front of the kiosk row, a boarded construction fence around the Lidl land,
concrete pads with container groups, benches and bins by the shops.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng
from ks import roads as R

PATH_W, PATH_DZ = 2.2, 0.09        # slab path, above the yard patches (.035-.06), under pavement (.13)
CFENCE_H = 2.2                     # construction fence
STALL_H = 2.1
TINTS = [None, "#e8e4da", "#ded9cf", "#e2ded2"]
AWN = [(0.55, 0.30, 0.26), (0.36, 0.45, 0.30), (0.30, 0.38, 0.48), (0.62, 0.55, 0.30)]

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


def _area_ring(cell, name):
    for a in D.in_cell("areas", cell):
        if (a.get("tags") or {}).get("name") == name:
            return shapely.Polygon(a["ring"])
    return None


def _stall(m, x, y, r, z):
    """Produce stall: wooden table, four posts, flat striped canopy, two crates."""
    ang = math.radians(r.uniform(0, 8)) - 90
    c, s = math.cos(ang), math.sin(ang)
    w, d = 2.4, 1.1
    ring = [(x + u * w / 2 * c - v * d / 2 * s, y + u * w / 2 * s + v * d / 2 * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.prism("wood", ring, z + .68, z + .78)                       # table top
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        px, py = x + u * (w / 2 - .08) * c - v * (d / 2 - .08) * s, y + u * (w / 2 - .08) * s + v * (d / 2 - .08) * c
        _post(m, px, py, z, STALL_H, s=.06, mat="wood")
    roof = [(x + u * (w / 2 + .25) * c - v * (d / 2 + .25) * s, y + u * (w / 2 + .25) * s + v * (d / 2 + .25) * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    col = r.choice(AWN)
    m.polygon("fabric", roof, z + STALL_H, color=col)
    m.polygon("fabric", [(p[0], p[1]) for p in reversed(roof)], z + STALL_H - .02, color=col)
    for k in range(2):                                            # crates of produce
        cx = x + (w / 2 + .5 + k * .62) * c
        cy = y + (w / 2 + .5 + k * .62) * s
        m.prism("wood", [(cx - .25, cy - .18), (cx + .25, cy - .18), (cx + .25, cy + .18), (cx - .25, cy + .18)], z + .06, z + .46)


def build(cell, m, lod):
    lanes, houses, sf = _ctx(cell)
    r = rng(cell, "court")
    step = 8 if lod == 0 else 16
    by_id = {b["id"]: b for b in D.buildings}
    cb = sbox(*D.cells[cell]["bounds"])

    # ---- slab paths along the panel blocks ---------------------------------------
    for bid in ("w167325986", "w167326014", "w167326007"):        # bl. 508, 527, 521
        b = by_id.get(bid)
        if not b: continue
        for a, c in _walk_lines(b):
            for f in _frags(a, c, lanes, houses):
                _path(m, f, PATH_W, "paving", PATH_DZ, step, lanes, houses, r.choice(TINTS), clip=cb)
    # link from bl. 527's south end down to the market yard
    _path(m, [(-2737, 1246), (-2745, 1240), (-2758, 1238)], 1.8, "gravel", .08, step, lanes, houses, clip=cb)
    # link across the service road to the pavilion row
    _path(m, [(-2747, 1382), (-2720, 1386), (-2698, 1390)], 1.6, "gravel", .08, step, lanes, houses, clip=cb)

    if lod == 0:
        # ---- the market yard: stalls and crates in the free paved pockets -----------
        mk = _area_ring(cell, "Пазар Овча Купел 1")
        if mk is not None:
            picked = []
            for gy in np.arange(1238, 1308, 2.0):
                for gx in np.arange(-2785, -2763, 2.0):
                    if len(picked) >= 6: break
                    p = (gx + r.uniform(-.6, .6), gy + r.uniform(-.6, .6))
                    if not mk.contains(Point(*p)): continue
                    if _surf(sf, p) not in ("path_paved", "yard", "pavement"): continue
                    if not _free(p, lanes, houses, gap=1.3): continue
                    if houses.buffer(2.2).contains(Point(*p)): continue
                    if any(math.dist(p, q) < 7 for q in picked): continue
                    picked.append(p)
            for p in picked:
                _stall(m, p[0], p[1], r, ground(*p) + .13)
            # loose crates and trash bags around the yard
            for _ in range(16):
                x, y = r.uniform(-2785, -2764), r.uniform(1236, 1308)
                if not _free((x, y), lanes, houses, gap=.5): continue
                if houses.buffer(1.0).contains(Point(x, y)): continue
                if _surf(sf, (x, y)) not in ("path_paved", "yard", "pavement"): continue
                z = ground(x, y) + .13
                if r.random() < .6:
                    m.prism("wood", [(x - .26, y - .19), (x + .26, y - .19), (x + .26, y + .19), (x - .26, y + .19)], z, z + .42)
                else:
                    m.prism("plastic", [(x - .3, y - .3), (x + .3, y - .3), (x + .3, y + .3), (x - .3, y + .3)], z, z + .35, color=(.25, .25, .27))
        # ---- container pads (paving slabs) by bl. 508 and the pavilion row --------
        for cx, cy in ((-2652, 1214), (-2712, 1378)):
            g = sbox(cx - 4, cy - 1.6, cx + 4, cy + 1.6)
            if lanes.intersects(g) or houses.intersects(g): continue
            m.drape("paving_slab", g, .075, 4)
        # ---- the Lidl construction site: dirt + boarded fence ----------------------
        lid = _area_ring(cell, "Lidl")
        if lid is not None:
            x0, y0, x1, y1 = D.cells[cell]["bounds"]
            lid = lid.intersection(sbox(x0 - 2, y0 - 2, x1 + 2, y1 + 2))     # the land runs past the cell edge
            m.drape("soil", lid.difference(houses), .07, 4)
            ring = list(lid.exterior.coords)
            gate = np.array([-2693.2, 1288.0])                    # gate on the west side
            for piece in R.clear(ring):
                pl = LineString(piece)
                if pl.length < 2: continue
                n = max(1, int(round(pl.length / 3.0)))
                nodes = [pl.interpolate(pl.length * i / n) for i in range(n + 1)]
                for p in nodes:                                   # posts, but not across the gate
                    if p.x > x1 + 1.8: continue
                    if math.dist([p.x, p.y], gate) < 2.2: continue
                    _post(m, p.x, p.y, ground(p.x, p.y), CFENCE_H, s=.08, mat="metal")
                for j in range(n):                                # panels between the posts
                    p0, p1 = nodes[j], nodes[j + 1]
                    if max(p0.x, p1.x) > x1 + 1.8: continue
                    mid = np.array([(p0.x + p1.x) / 2, (p0.y + p1.y) / 2])
                    if math.dist(mid, gate) < 2.6: continue
                    x0, y0, z0 = p0.x, p0.y, ground(p0.x, p0.y)
                    x1, y1, z1 = p1.x, p1.y, ground(p1.x, p1.y)
                    L = math.hypot(x1 - x0, y1 - y0) or 1e-9
                    nx, ny = -(y1 - y0) / L * .02, (x1 - x0) / L * .02
                    for sx in (1, -1):
                        a = (x0 + sx * nx, y0 + sx * ny, z0 + .12)
                        b = (x1 + sx * nx, y1 + sx * ny, z1 + .12)
                        m.quad("metal", a, b, (b[0], b[1], b[2] + CFENCE_H - .22), (a[0], a[1], a[2] + CFENCE_H - .22),
                               color=(.58, .40, .22) if sx > 0 else (.52, .36, .20))


def place(cell):
    lanes, houses, sf = _ctx(cell)
    r = rng(cell, "props")
    out = []
    by_id = {b["id"]: b for b in D.buildings}

    def ok(p, gap=.8):
        return _free(p, lanes, houses) and not lanes.buffer(gap).contains(Point(*p))

    # benches: market yard, block shops, pavilion row
    for p in ((-2764, 1262), (-2764, 1292), (-2748, 1246), (-2733, 1252), (-2740, 1352), (-2725, 1376), (-2700, 1384), (-2680, 1388)):
        if not ok(p, 1.0): continue
        k = _surf(sf, p)
        if k not in ("yard", "grass", "pavement", "path_paved", "bare", "gravel"): continue
        z = ground(*p) + (.11 if k in ("pavement", "path_paved") else .07)
        out.append(("furniture/bench", round(p[0], 1), round(p[1], 1), round(z, 2), round(r.uniform(0, 360)), 1))
    # bins by the shops and the market
    for p in ((-2768, 1245), (-2776, 1300), (-2762, 1310), (-2735, 1246), (-2660, 1196), (-2624, 1342)):
        if not ok(p, 1.0): continue
        k = _surf(sf, p)
        if k not in ("yard", "grass", "pavement", "bare"): continue
        out.append(("furniture/bin_steel", round(p[0], 1), round(p[1], 1), round(ground(*p) + .07, 2), round(r.uniform(0, 360)), 1))
    # container groups on concrete pads (one by bl. 508, one by the pavilions)
    for cx, cy in ((-2652, 1214), (-2712, 1378)):
        g = sbox(cx - 4, cy - 1.6, cx + 4, cy + 1.6)
        if lanes.intersects(g) or houses.intersects(g): continue
        for i, dx in enumerate((-1.4, 0, 1.4)):
            p = (cx + dx, cy)
            if ok(p, 1.0):
                out.append(("furniture/container_green", round(p[0], 1), round(p[1], 1), round(ground(*p) + .08, 2), 90, 1))
    # bike rack by the bl. 527 shops
    for p in ((-2731, 1250),):
        if ok(p, 1.2):
            out.append(("furniture/bike_rack", p[0], p[1], round(ground(*p) + .12, 2), round(r.uniform(0, 180)), 1))
    # bus shelter on the service road by bl. 527
    for p in ((-2726, 1322),):
        if ok(p, 1.5):
            out.append(("furniture/shelter", p[0], p[1], round(ground(*p) + .12, 2), round(r.uniform(0, 360)), 1))
    return out