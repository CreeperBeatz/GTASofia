"""c14_36 - Nadezhda 2 West, south part: the old villa quarter along Екзарх Стефан,
the 2000s flats on Дравски бой / Кирил Дрангов, the panel blk. 266 at the north edge,
the shops and the metro entrance by бул. Ломско шосе, and two fenced construction sites.
Hand-made details: site hoardings with gates and material yards, a paved walk in front
of blk 266, a cafe terrace by the restaurant, benches on the pavement near the metro
and along Екзарх Стефан."""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R
from signs import sign_uv

X0, Y0, X1, Y1 = 1000, 5600, 1200, 5800
BOX = sbox(X0 + .2, Y0 + .2, X1 - .2, Y1 - .2)

_FENCE = ["#9aa3a8", "#b4b9ba", "#8d979c", "#a7aeb0"]     # faded hoarding sheets
_BANNER = ["ЖЕЛЕЗАРИЯ", "АВТОЧАСТИ", "ПОД НАЕМ", "ПРОДАВА СЕ", "СУПЕРМАРКЕТ", "КАФЕ", "ЛОТАРИЯ"]   # ads taped to the hoarding
_POST = "#4c4f52"


def _sf(cell):
    if not hasattr(_sf, "c"): _sf.c = {}
    if cell not in _sf.c: _sf.c[cell] = surfaces(cell)
    return _sf.c[cell]


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.covers(pt): return k
    return None


def _free(cell, x, y):
    """stands on free ground inside our cell, out of the traffic"""
    if not (X0 < x < X1 and Y0 < y < Y1): return False
    if R.in_lane(x, y, .3): return False
    return _cls(_sf(cell), x, y) not in ("building", "cut", "carriageway", "tram_bed", "water")


def _z(cell, x, y):
    c = _cls(_sf(cell), x, y)
    dz = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
          "playground": .06, "wood": .06, "bare": .03, "parking": .02}.get(c, .02)
    return float(ground(x, y)) + dz


def _clear(cell, g):
    """geometry with buildings and carriageways cut out"""
    sf = _sf(cell)
    for k in ("building", "carriageway", "cut", "tram_bed", "water"):
        s = sf.get(k)
        if s is not None and not s.is_empty: g = g.difference(s)
    return g


def _path(m, cell, pts, w, mat="paving_slab", dz=.11, tint=None, step=4):
    """a worn walk: ribbon of slabs or dirt draped on the terrain"""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(BOX)
    g = _clear(cell, g)
    if g.is_empty: return
    m.drape(mat, g, dz, step, tint)


def _on(sf, anchor, kinds, reach, cell=None):
    """a standing point of class `kinds` within `reach` m of the anchor"""
    if isinstance(kinds, str): kinds = (kinds,)
    best, bd = None, reach * reach
    for k in kinds:
        g = sf.get(k)
        if g is None: continue
        for part in getattr(g, "geoms", [g]):
            if part.geom_type != "Polygon": continue
            q = nearest_points(Point(*anchor), part)[1]
            d = (q.x - anchor[0]) ** 2 + (q.y - anchor[1]) ** 2
            if d < bd: bd, best = d, (q.x, q.y)
    if best is None: return None
    if cell is not None and not _free(cell, best[0], best[1]): return None
    return best


def _hoarding(m, cell, ring, gates=(), h=2.0):
    """galvanised construction hoarding: 3 m sheet panels on posts, gaps for gates"""
    r = list(ring)
    if not Polygon(r).exterior.is_ccw: r = r[::-1]
    sf = _sf(cell)
    bld = sf.get("building")
    for i in range(len(r) - 1):
        a, b = np.array(r[i]), np.array(r[i + 1])
        L = float(np.hypot(*(b - a)))
        if L < .3: continue
        d = (b - a) / L
        n = np.array([d[1], -d[0]])
        ang = math.degrees(math.atan2(d[1], d[0]))
        for k in range(int(L / 3.0) + 1):
            u0, u1 = k * 3.0 + .06, min((k + 1) * 3.0 - .06, L)
            if u1 - u0 < .4: continue
            mid = a + d * (u0 + u1) / 2
            if any(math.dist(mid[:2], g[:2]) < g[2] for g in gates): continue
            if bld is not None and bld.contains(Point(mid[0], mid[1])): continue
            if R.in_lane(mid[0], mid[1], .1): continue
            rr = rng(round(mid[0] * 3), round(mid[1] * 3), "hoard")
            za = float(ground(*mid)) + .02
            p0, p1 = a + d * u0, a + d * u1
            col = _FENCE[rr.randrange(len(_FENCE))]
            for s in (0, 1):
                off = n * (.03 if s else -.03)
                m.quad("metal", (p0[0] + off[0], p0[1] + off[1], za), (p1[0] + off[0], p1[1] + off[1], za),
                       (p1[0] + off[0], p1[1] + off[1], za + h), (p0[0] + off[0], p0[1] + off[1], za + h), color=col)
            if rr.random() < .3:                                   # an ad strip taped to the outer face
                key = _BANNER[rr.randrange(len(_BANNER))]
                q0, q1 = a + d * (u0 + .45), a + d * (u1 - .45)    # 2.1 m of a 3 m panel, 4:1 like the atlas cell
                off = n * .055
                m.quad("sign", (q0[0] + off[0], q0[1] + off[1], za + .8), (q1[0] + off[0], q1[1] + off[1], za + .8),
                       (q1[0] + off[0], q1[1] + off[1], za + 1.325), (q0[0] + off[0], q0[1] + off[1], za + 1.325),
                       uv=sign_uv(key))
            m.box("metal_dark", (mid[0], mid[1], za + (h + .1) / 2), (.07, .07, h + .1), ang, _POST)
        # top rail, skipping gate gaps
        for k in range(int(L / 3.0)):
            u0, u1 = k * 3.0, (k + 1) * 3.0
            mid = a + d * (u0 + u1) / 2
            if any(math.dist(mid[:2], g[:2]) < g[2] for g in gates): continue
            if bld is not None and bld.contains(Point(mid[0], mid[1])): continue
            if R.in_lane(mid[0], mid[1], .1): continue
            p0, p1 = a + d * u0, a + d * u1
            m.tube("metal_dark", [(p0[0], p0[1], float(ground(*p0)) + h), (p1[0], p1[1], float(ground(*p1)) + h)], .025, 5, _POST)


def _yard(m, x, y):
    """material store inside a site: brick pallets, pipe stack, sand heap, WC cabin"""
    r = rng(round(x), round(y), "yard")
    za = float(ground(x, y))
    a = r.uniform(0, 360)
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    for i in range(2 + int(r.random() < .5)):                   # pallets of brick / block
        px, py = x + ca * (i * 1.6) - sa * .9, y + sa * (i * 1.6) + ca * .9
        m.box("clinker", (px, py, za + .45), (1.2, .8, .9), a, r.choice(["#a8624a", "#9c958a", "#b0644a"]))
    px, py = x + ca * 1.0 - sa * 2.2, y + sa * 1.0 + ca * 2.2   # pipe stack
    for j in range(2):
        for i in range(3 - j):
            m.tube("concrete", [(px - ca * 1.5, py - sa * 1.5, za + .16 + j * .3),
                                (px + ca * 1.5, py + sa * 1.5, za + .16 + j * .3)], .14, 8, "#a9a49a")
    gx, gy = x + ca * 4.5, y + sa * 4.5                          # sand / gravel heap
    ring = [(gx + 1.6 * math.cos(t), gy + 1.6 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
    m.polygon("gravel", ring, za + .02)
    ts = np.linspace(0, 2 * math.pi, 10)
    for tt, tt2 in zip(ts[:-1], ts[1:]):
        m.tri("gravel", [(gx + 1.5 * math.cos(tt), gy + 1.5 * math.sin(tt), za + .05),
                         (gx + 1.5 * math.cos(tt2), gy + 1.5 * math.sin(tt2), za + .05),
                         (gx, gy, za + .95)], color="#c8bda4")
    wx, wy = x - ca * 3.5, y - sa * 3.5                          # site WC cabin
    m.box("plastic", (wx, wy, za + 1.15), (1.1, 1.2, 2.3), a, "#4a6f8e")
    m.box("metal_dark", (wx, wy, za + 2.36), (1.2, 1.3, .12), a, "#3d4a52")


def _road_pt(x, y):
    """nearest point of a drivable road to (x, y)"""
    best, bd = None, 1e18
    for rd in R.drivable():
        q = nearest_points(Point(x, y), LineString(rd["pts"]))[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q.x, q.y)
    return best


def _facade_walk(b, want=None, minL=25):
    """longest outer wall of b whose outward normal best matches `want` (2d, may be None)"""
    cx, cy = b["centre"]
    Rg = b["ring"]
    best = None
    for i in range(len(Rg)):
        p, q = np.array(Rg[i]), np.array(Rg[(i + 1) % len(Rg)])
        L = float(np.hypot(*(q - p)))
        if L < minL: continue
        n = np.array([q[1] - p[1], -(q[0] - p[0])]) / L          # outward for a ccw ring
        if np.dot((p + q) / 2 - [cx, cy], n) < 0: n = -n
        if want is not None and np.dot(n, want) < .5: continue
        if best is None or L > best[0]: best = (L, p, q, n)
    if best is None: return None
    L, p, q, n = best
    return p + n * 2.3, q + n * 2.3, n


def build(cell, m, lod):
    if lod > 0: return
    sf = _sf(cell)

    # ---- fenced construction sites (landuse=construction areas) ----------------------
    for a in D.in_cell("areas", cell):
        if a["kind"] != "landuse=construction": continue
        ring = Polygon(a["ring"]).buffer(1.6, join_style=1).intersection(BOX)
        if ring.is_empty: continue
        outer = list(ring.exterior.coords)
        gates = []
        for rd in D.roads:
            if rd["kind"] != "service": continue
            q = LineString(rd["pts"]).intersection(ring.buffer(16))
            if q.is_empty: continue
            gx, gy = q.centroid.coords[0]
            p = nearest_points(Point(gx, gy), LineString(outer))[1]
            gates.append((p.x, p.y, 2.6))
        _hoarding(m, cell, outer, gates)
        c = ring.centroid
        _yard(m, c.x + 1, c.y - 1)

    # ---- the new build at (1110, 5623): hoarding + yard beside the frame -------------
    b = D.by_id.get("w1424728233")
    if b:
        ring = Polygon(b["ring"]).buffer(2.5, join_style=1).intersection(BOX)
        if not ring.is_empty:
            _hoarding(m, cell, list(ring.exterior.coords))
        sf2 = _sf(cell)
        Rg = b["ring"]
        for i in range(len(Rg)):                     # yard just outside one wall, on clear ground
            p, q = np.array(Rg[i]), np.array(Rg[(i + 1) % len(Rg)])
            L = float(np.hypot(*(q - p)))
            if L < 8: continue
            n = np.array([q[1] - p[1], -(q[0] - p[0])]) / L
            if np.dot((p + q) / 2 - b["centre"], n) < 0: n = -n
            u = (p + q) / 2 + n * 7.0
            x, y = float(u[0]), float(u[1])
            if not (X0 + 8 < x < X1 - 8 and Y0 + 8 < y < Y1 - 8): continue
            if any(g is not None and g.contains(Point(x, y)) for g in (sf2.get("building"), sf2.get("carriageway"))): continue
            if R.in_lane(x, y, .5): continue
            _yard(m, x, y)
            break

    # ---- blk 266: paved walk + benches along the courtyard (SW) facade ---------------
    b = D.by_id.get("w70210768")
    if b:
        w = _facade_walk(b, (-.6, -.8))
        if w:
            a0, a1, n = w
            _path(m, cell, [a0.tolist(), a1.tolist()], 2.6, "paving_slab", .12, "#ddd8cc")

    # ---- restaurant: paved terrace apron on the street side --------------------------
    b = D.by_id.get("w1049398329")
    if b:
        w = _facade_walk(b, None, minL=9)
        if w:
            a0, a1, n = w
            rp = _road_pt(*b["centre"])
            if rp and np.dot(np.array(rp) - (a0 + a1) / 2, n) < 0: n = -n
            _path(m, cell, [a0.tolist(), a1.tolist()], 3.0, "paving", .12, "#e2dccf")

    # ---- Екзарх Стефан: worn paths from the pavement to the house gates ---------------
    sf = surfaces(cell)
    for bid in ("w674729088", "w674729085", "w674729095", "w1306414456"):
        b = D.by_id.get(bid)
        if not b: continue
        cx, cy = b["centre"]
        # wall edge nearest the road the house stands on
        rp = _road_pt(cx, cy)
        if not rp: continue
        e, bd = None, 1e18
        Rg = b["ring"]
        for i in range(len(Rg)):
            p, q = np.array(Rg[i]), np.array(Rg[(i + 1) % len(Rg)])
            mid = (p + q) / 2
            d = math.dist(mid, rp)
            if d < bd: e, bd = (p, q, mid), d
        if e is None: continue
        p, q, mid = e
        pt = _on(sf, rp, "pavement", 15, cell)
        if pt is None: continue
        _path(m, cell, [[mid[0], mid[1]], pt], 1.3, "soil", .04, "#e6dfd0")


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "props")

    # benches + bin in front of blk 266
    b = D.by_id.get("w70210768")
    if b:
        w = _facade_walk(b, (-.6, -.8))
        if w:
            a0, a1, n = w
            d = a1 - a0
            for t in (.2, .5, .8):
                u = a0 + d * t + n * 1.0
                x, y = float(u[0]), float(u[1])
                if _free(cell, x, y):
                    yield "furniture/bench_iron", x, y, float(ground(x, y)) + .06, \
                        math.degrees(math.atan2(n[1], n[0])) + r.uniform(-5, 5), 1.0
            for u in (a0 + d * .06, a1 - d * .06):
                x, y = float(u[0]) + n[0], float(u[1]) + n[1]
                if _free(cell, x, y):
                    yield "furniture/bin_steel", x, y, float(ground(x, y)) + .02, r.uniform(0, 360), 1.0

    # cafe tables by the restaurant
    b = D.by_id.get("w1049398329")
    if b:
        w = _facade_walk(b, None, minL=9)
        if w:
            a0, a1, n = w
            rp = _road_pt(*b["centre"])
            mid = (a0 + a1) / 2
            if rp and np.dot(np.array(rp) - mid, n) < 0: n = -n; a0, a1 = a1, a0
            d = a1 - a0
            for t in (.25, .5, .75):
                u = a0 + d * t + n * 1.6
                x, y = float(u[0]), float(u[1])
                if _free(cell, x, y):
                    yield "furniture/picnic_table", x, y, float(ground(x, y)) + .02, \
                        math.degrees(math.atan2(d[1], d[0])) + r.uniform(-10, 10), 1.0
            x, y = float(a0[0]), float(a0[1])
            if _free(cell, x, y): yield "furniture/bin_steel", x, y, float(ground(x, y)) + .02, 0, 1.0

    # metro plaza: benches and a board on the pavement near the entrance
    for anchor, rot in (((1021, 5627), None), ((1028, 5634), None)):
        pt = _on(sf, anchor, "pavement", 9, cell)
        if pt:
            yield "furniture/bench_iron", pt[0], pt[1], _z(cell, *pt), \
                math.degrees(math.atan2(5632.23 - pt[1], 1018.04 - pt[0])) + 180 + r.uniform(-6, 6), 1.0
    pt = _on(sf, (1016.5, 5628.0), "pavement", 6, cell)
    if pt: yield "furniture/info_board", pt[0], pt[1], _z(cell, *pt), \
        math.degrees(math.atan2(1018.04 - pt[0], -(5632.23 - pt[1]))), 1.0
    pt = _on(sf, (1024, 5630), "pavement", 6, cell)
    if pt: yield "furniture/bin_steel", pt[0], pt[1], _z(cell, *pt), 0, 1.0

    # a bench along Екзарх Стефан where the pavement is wide
    for anchor in ((1141, 5664), (1091, 5740), (1039, 5799)):
        pt = _on(sf, anchor, "pavement", 10, cell)
        if pt:
            yield "furniture/bench_iron", pt[0], pt[1], _z(cell, *pt), \
                math.degrees(math.atan2(anchor[1] - pt[1], anchor[0] - pt[0])) + 90 + r.uniform(-8, 8), .95

    # courtyard between the 2010 flats on Дравски бой
    pt = _on(sf, (1152, 5618), ("yard", "grass"), 12, cell)
    if pt:
        yield "furniture/bench", pt[0], pt[1], _z(cell, *pt), 20 + r.uniform(-8, 8), 1.0
        x, y = pt[0] + 1.5, pt[1] + .9
        if _free(cell, x, y):
            yield "furniture/bin_steel", x, y, float(ground(x, y)) + .02, 0, 1.0