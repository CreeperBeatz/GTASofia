"""c57_07: one huge warehouse on a service road, and the CSKA youth-school football
pitches behind it. The cell adds the loading bays the shared module omits, trucks in
the yard, pitch fences (clipped to the cell), a gate path, benches, bins and lamps."""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box as SBox
from ks import Wall, rng, ground, surfaces, cell_box
from ks import roads as R

DOOR = ["#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a"]
TRUCK = ["#b9bdbf", "#93a0a4", "#a58f6f", "#7c8a8f", "#c2c0b8"]


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def edge_wall(b, i):
    Rr = _ccw(b["ring"])
    return Wall(Rr[i], Rr[(i + 1) % len(Rr)], b.z0, b.z1)


def wall_point(b, i, u, off):
    Rr = _ccw(b["ring"])
    p, q = np.array(Rr[i], float), np.array(Rr[(i + 1) % len(Rr)], float)
    d = (q - p); d /= np.hypot(*d)
    n = np.array([d[1], -d[0]])
    e = [e for e in b["edges"] if e["i"] == i]
    if e and np.dot(n, e[0]["normal"]) < 0:
        n = -n
    x, y = p + d * u + n * off
    return float(x), float(y), math.degrees(math.atan2(d[1], d[0]))


def free(bs, x, y, pad=1.6):
    if R.in_lane(x, y, 1.0):
        return None
    for b in bs:
        if Polygon(_ccw(b["ring"])).buffer(pad).contains(Point(x, y)):
            return None
    return x, y


def bay_ok(b, i, u, off, bx, du=2.3, do=0.95):
    """True when the whole loading-bay footprint stays inside the cell box bx -
    the warehouse here reaches over the cell line to the south-west."""
    Rr = _ccw(b["ring"])
    p, q = np.array(Rr[i], float), np.array(Rr[(i + 1) % len(Rr)], float)
    d = (q - p); d /= np.hypot(*d)
    n = np.array([d[1], -d[0]])
    e = [e for e in b["edges"] if e["i"] == i]
    if e and np.dot(n, e[0]["normal"]) < 0:
        n = -n
    for uu in (u - du, u + du):
        for oo in (off - 0.05, off + do):
            x, y = p + d * uu + n * oo
            if not (bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3]):
                return False
    return True


def truck_ok(x, y, ang, bx):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for uu in (-3.9, 3.9):
        for vv in (-1.5, 1.5):
            X, Y = x + uu * ca - vv * sa, y + uu * sa + vv * ca
            if not (bx[0] <= X <= bx[2] and bx[1] <= Y <= bx[3]):
                return False
    return True


def bay(m, w, u, lod, r):
    col = r.choice(DOOR)
    if lod == 0:
        m.block("concrete", w, u - 2.0, 0.0, 4.0, .16, .02, .08, "#a19d93")
        m.block("concrete", w, u - 2.0, 0.0, .13, 3.9, .02, .08, "#a19d93")
        m.block("concrete", w, u + 1.87, 0.0, .13, 3.9, .02, .08, "#a19d93")
        m.block("pvc", w, u - 1.72, .12, 3.44, 3.5, .02, .07, col)
        k = 7
        for i in range(k):
            m.block("pvc", w, u - 1.72, .18 + i * (3.4 / k), 3.44, .07, .07, .09, col if i % 2 else "#6d7674")
        m.block("metal_dark", w, u - 1.72, .12, 3.44, .14, .02, .08, "#43474a")
        m.block("concrete", w, u - 2.2, 3.85, 4.4, .13, 0, .85, "#a5a199")
    else:
        m.block("pvc", w, u - 1.72, .12, 3.44, 3.5, .0, .05, col)


def truck(m, x, y, rot, lod, r):
    z = ground(x, y)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v, zz):
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + zz)
    box_col = r.choice(TRUCK)
    if lod >= 1:
        m.box("pvc", P(-1.3, 0, 2.0), (4.4, 2.35, 2.2), rot, box_col)
        m.box("pvc", P(2.3, 0, 1.8), (2.0, 2.25, 1.9), rot, "#5d6a70")
        return
    m.box("metal_dark", P(0.0, 0, .72), (6.6, 2.0, .22), rot, "#4a4d50")
    m.box("pvc", P(-1.3, 0, 2.0), (4.4, 2.35, 2.2), rot, box_col)
    m.box("metal", P(-1.3, 0, 3.14), (4.46, 2.41, .08), rot, "#8d9194")
    m.box("pvc", P(2.3, 0, 1.8), (2.0, 2.25, 1.9), rot, box_col)
    m.box("glass", P(3.32, 0, 2.35), (.1, 2.0, .7), rot, "#414d55")
    m.box("metal_dark", P(3.42, 0, .62), (.25, 2.2, .45), rot, "#4a4d50")
    for u in (2.6, -2.2, -1.1):
        for s in (1, -1):
            m.tube("rubber", [P(u, s * .92, .5), P(u, s * 1.24, .5)], .5, 8, "#26282a")


def fence_clip(m, ring, bx, lod, h=2.5, step=3.0):
    """Fence around a pitch clipped to the cell box (bx = x0,y0,x1,y1); edges lying on
    the box line are left open so no fence runs across a neighbouring cell's ground."""
    if lod >= 1:
        return
    from shapely.geometry import box as SBox
    g = Polygon(_ccw(list(ring))).buffer(2.0).intersection(SBox(*bx))
    geoms = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
    xs = (bx[0], bx[2]); ys = (bx[1], bx[3])
    for poly in geoms:
        if poly.geom_type != "Polygon":
            continue
        Rr = list(poly.exterior.coords)
        for i in range(len(Rr) - 1):
            p, q = Rr[i], Rr[i + 1]
            onb = any(abs(p[0] - L) < 1e-6 and abs(q[0] - L) < 1e-6 for L in xs) or \
                  any(abs(p[1] - L) < 1e-6 and abs(q[1] - L) < 1e-6 for L in ys)
            if onb:
                continue
            a, b = np.array(p), np.array(q)
            L = np.hypot(*(b - a))
            n = max(1, int(L / step))
            for k in range(n):
                x, y = a + (b - a) * k / n
                m.tube("metal_dark", [(x, y, ground(x, y)), (x, y, ground(x, y) + h)], .04, 5, "#565a5c")
        for lv in (.3, h * .55, h):
            for i in range(len(Rr) - 1):
                p, q = Rr[i], Rr[i + 1]
                onb = any(abs(p[0] - L) < 1e-6 and abs(q[0] - L) < 1e-6 for L in xs) or \
                      any(abs(p[1] - L) < 1e-6 and abs(q[1] - L) < 1e-6 for L in ys)
                if onb:
                    continue
                m.tube("metal", [(p[0], p[1], ground(*p) + lv), (q[0], q[1], ground(*q) + lv)], .02, 4, "#77797a")


def build(cell, m, lod):
    from ks import D
    r = rng(cell, "yard")
    bx = cell_box(cell).buffer(-0.5).bounds
    bs = [b for b in D.in_cell("buildings", cell)]
    wh = D.by_id["w1218951770"]
    w = edge_wall(wh, 1)                                   # south-east wall, by the road
    for u in (12, 25, 38, 51, 64, 77, 90, 103, 113):
        if bay_ok(wh, 1, u, 0.0, bx):
            bay(m, w, u, lod, r)
    w = edge_wall(wh, 0)                                   # loading on the wide yard side
    for u in (20, 40, 60, 80, 100):
        if bay_ok(wh, 0, u, 0.0, bx):
            bay(m, w, u, lod, r)
    for u in (20, 45, 70, 95):
        x, y, ang = wall_point(wh, 0, u, 6.0)
        if free(bs, x, y) and truck_ok(x, y, ang, bx) and not R.blocks_lane(x, y, ang, 3.8, 1.4):
            truck(m, x, y, ang, lod, r)
    # trucks parked in the paved yard north-east of the hall (the loading face
    # itself falls outside the cell box, so nothing stands on it)
    for x, y, ang in ((9742.0, -152.0, 45.0), (9753.0, -140.0, 45.0)):
        if free(bs, x, y) and truck_ok(x, y, ang, bx) and not R.blocks_lane(x, y, ang, 3.8, 1.4):
            truck(m, x, y, ang, lod, r)
    for a in D.in_cell("areas", cell):
        t = a.get("tags") or {}
        if t.get("sport") == "soccer":
            fence_clip(m, a["ring"], bx, lod)
    # gravel path from the road gate into the school, to the nearest pitch
    m.drape("gravel", LineString([(9652.0, -128.0), (9668.0, -108.0), (9680.0, -96.0)]).buffer(1.3, cap_style=2), .06, 2.0)


def place(cell):
    from ks import D
    sf = surfaces(cell)
    x0, y0, x1, y1 = cell_box(cell).buffer(-1.0).bounds
    bs = [Polygon(_ccw(b["ring"])) for b in D.in_cell("buildings", cell)]
    def ok(x, y, lm=0.6):
        return x0 + 0.5 <= x <= x1 - 0.5 and y0 + 0.5 <= y <= y1 - 0.5 and \
               not R.in_lane(x, y, lm) and not any(g.contains(Point(x, y)) for g in bs)
    for rd in D.in_cell("roads", cell):
        ln = LineString(rd["pts"])
        off = rd["width"] / 2 + 0.9
        for s in range(20, int(ln.length) - 5, 50):
            p = ln.interpolate(s); a = ln.interpolate(max(0, s - 1)); b = ln.interpolate(min(ln.length, s + 1))
            dx, dy = b.x - a.x, b.y - a.y; d = math.hypot(dx, dy) or 1
            nx, ny = -dy / d, dx / d
            for side in (1, -1):
                x, y = p.x + nx * side * off, p.y + ny * side * off
                if not ok(x, y):
                    continue
                yield "lights/lamp_steel", x, y, ground(x, y), math.degrees(math.atan2(p.y - y, p.x - x)), 1.0
                break
    for x, y in ((9660.0, -112.0), (9672.0, -100.0)):
        if not ok(x, y):
            continue
        yield "furniture/bin_steel", x, y, ground(x, y), 30.0, 1.0
    for x, y in ((9676.0, -94.0),):
        if not ok(x, y):
            continue
        yield "furniture/bench", x, y, ground(x, y), 45.0, 1.0