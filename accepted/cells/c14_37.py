"""c14_37 - Nadezhda 2 West, north part: the 1974-88 panel bl. 264 / 265 around a big
courtyard with the playground, the brick blocks and the shop by Проф. Петър Ников, the
civic house, garages and the old villa row on Екзарх Стефан.
Hand-made details: playground equipment and its worn paths, benches and bins in the
courtyard of the blocks, paved aprons in front of the civic house and the shop, a
gravel yard in front of the garages, container park by the recycling point."""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

X0, Y0, X1, Y1 = 1000, 5800, 1200, 6000
BOX = sbox(X0 + .2, Y0 + .2, X1 - .2, Y1 - .2)

PLAY = Polygon([[1085.63, 5962.61], [1102.37, 5943.09], [1124.59, 5961.99], [1107.86, 5981.51]])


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
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(BOX)
    g = _clear(cell, g)
    if g.is_empty: return
    m.drape(mat, g, dz, step, tint)


def _on(sf, anchor, kinds, reach, cell=None):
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


def _road_pt(x, y):
    """nearest point of a drivable road to (x, y)"""
    best, bd = None, 1e18
    for rd in R.drivable():
        q = nearest_points(Point(x, y), LineString(rd["pts"]))[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q.x, q.y)
    return best


def build(cell, m, lod):
    if lod > 0: return

    # ---- worn paths in the courtyard: playground <-> blocks <-> road -----------------
    pc = PLAY.centroid
    b265, b264 = D.by_id.get("w70210760"), D.by_id.get("w70214181")
    for b in (b265, b264):
        if not b: continue
        q = nearest_points(pc, Polygon(b["ring"]))[1]
        _path(m, cell, [[pc.x, pc.y], [q.x, q.y]], 1.8, "soil", .04, "#e8e1d2")     # worn dirt shortcuts
    rp = _road_pt(1128, 5918)
    if rp:
        _path(m, cell, [[rp[0], rp[1]], [pc.x + 8, pc.y - 4], [pc.x, pc.y]], 2.0, "paving_slab", .12, "#d9d4c8")

    # ---- civic house (w538570508): paved apron to its door + walk to the road --------
    for bid, wide in (("w538570508", 3.0), ("w1306105635", 2.4)):
        b = D.by_id.get(bid)
        if not b: continue
        e = max(b["edges"], key=lambda k: k["len"])
        Rg = b["ring"]
        i = e["i"]
        p, q = np.array(Rg[i]), np.array(Rg[(i + 1) % len(Rg)])
        n = np.array([q[1] - p[1], -(q[0] - p[0])]) / max(np.hypot(*(q - p)), 1e-9)
        cx, cy = b["centre"]
        if np.dot((p + q) / 2 - [cx, cy], n) < 0: n = -n
        rp = _road_pt(cx, cy)
        if rp and np.dot(np.array(rp) - (p + q) / 2, n) < 0: n = -n
        a0, a1 = p + n * 1.6, q + n * 1.6
        _path(m, cell, [a0.tolist(), a1.tolist()], wide, "paving_slab", .12, "#ddd8cc")
        if bid == "w538570508":
            mid = (a0 + a1) / 2
            rp2 = _road_pt(mid[0], mid[1])
            if rp2: _path(m, cell, [[mid[0], mid[1]], [rp2[0], rp2[1]]], 1.6, "paving", .10, "#e0dbd0")

    # ---- garages (w1306105636): gravel yard in front of the doors ---------------------
    b = D.by_id.get("w1306105636")
    if b:
        poly = Polygon(b["ring"]).buffer(4.0, join_style=1).intersection(BOX)
        if not poly.is_empty:
            m.drape("gravel", poly, .03, 6, "#d8d2c4")

    # ---- around bl. 265: slab walk along the courtyard facade -------------------------
    if b265:
        cx, cy = b265["centre"]
        Rg = b265["ring"]
        best = None
        for i in range(len(Rg)):
            p, q = np.array(Rg[i]), np.array(Rg[(i + 1) % len(Rg)])
            L = float(np.hypot(*(q - p)))
            if L < 30: continue
            n = np.array([q[1] - p[1], -(q[0] - p[0])]) / L
            if np.dot((p + q) / 2 - [cx, cy], n) < 0: n = -n
            if n[0] + n[1] < .3: continue            # NE face, towards the courtyard
            if best is None or L > best[0]: best = (L, p, q, n)
        if best:
            L, p, q, n = best
            a0, a1 = p + n * 2.0, q + n * 2.0
            _path(m, cell, [a0.tolist(), a1.tolist()], 2.2, "paving_slab", .12, "#ddd8cc")


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "props")
    pc = PLAY.centroid
    inner = PLAY.buffer(-1.5)

    # ---- playground equipment, all inside the mapped playground ----------------------
    def put(name, u, v, rot=None, k=1.0):
        x, y = pc.x + u, pc.y + v
        if not inner.contains(Point(x, y)): return
        yield name, x, y, float(ground(x, y)) + .06, (math.degrees(math.atan2(-v, -u)) if rot is None else rot) + r.uniform(-4, 4), k

    yield from put("furniture/slide", -7, 3)
    yield from put("furniture/swing", -1, -7)
    yield from put("furniture/climbing_frame", 8, 1)
    yield from put("furniture/seesaw", 3, 8)
    yield from put("furniture/spring_rider", 11, -5)
    yield from put("furniture/bench_iron", -11, -3, math.degrees(math.atan2(3, 11)), 1.0)
    yield from put("furniture/bench_iron", 4, -12, math.degrees(math.atan2(12, -4)), 1.0)
    yield from put("furniture/bin_steel", -9, 6)
    yield from put("furniture/picnic_table", 12, 6)

    # ---- benches + bins in the courtyard of bl. 264 / 265 ----------------------------
    for anchor, rot in (((1062, 5905), 45), ((1088, 5930), 20), ((1120, 5945), -60), ((1135, 5930), -100)):
        pt = _on(sf, anchor, ("grass", "yard"), 14, cell)
        if pt:
            yield "furniture/bench_iron", pt[0], pt[1], float(ground(pt[0], pt[1])) + .06, rot + r.uniform(-8, 8), 1.0
    for anchor in ((1046, 5898), (1075, 5872), (1130, 5926)):
        pt = _on(sf, anchor, ("grass", "yard"), 10, cell)
        if pt:
            yield "furniture/bin_steel", pt[0], pt[1], float(ground(pt[0], pt[1])) + .02, r.uniform(0, 360), 1.0

    # ---- container park by the recycling point (1103, 5906) ---------------------------
    for u, v, nm in ((3.5, 1.0, "furniture/container"), (5.6, 2.2, "furniture/container_green")):
        x, y = 1103 + u, 5906 + v
        if _free(cell, x, y):
            yield nm, x, y, float(ground(x, y)) + .02, 40 + r.uniform(-6, 6), 1.0

    # ---- benches on the pavement of Екзарх Стефан / Проф. Петър Ников ----------------
    for anchor in ((1036, 5806), (1013, 5856)):
        pt = _on(sf, anchor, "pavement", 10, cell)
        if pt:
            yield "furniture/bench_iron", pt[0], pt[1], _z(cell, *pt), \
                math.degrees(math.atan2(anchor[1] - pt[1], anchor[0] - pt[0])) + 90 + r.uniform(-8, 8), .95

    # ---- civic house: two benches by the apron ----------------------------------------
    b = D.by_id.get("w538570508")
    if b:
        e = max(b["edges"], key=lambda k: k["len"])
        Rg = b["ring"]; i = e["i"]
        p, q = np.array(Rg[i]), np.array(Rg[(i + 1) % len(Rg)])
        n = np.array([q[1] - p[1], -(q[0] - p[0])]) / max(np.hypot(*(q - p)), 1e-9)
        cx, cy = b["centre"]
        if np.dot((p + q) / 2 - [cx, cy], n) < 0: n = -n
        for t in (.25, .75):
            u = p + (q - p) * t + n * 3.2
            x, y = float(u[0]), float(u[1])
            if _free(cell, x, y):
                yield "furniture/bench_iron", x, y, float(ground(x, y)) + .06, \
                    math.degrees(math.atan2(n[1], n[0])) + r.uniform(-6, 6), 1.0