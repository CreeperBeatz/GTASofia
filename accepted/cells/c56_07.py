"""c56_07: logistics yard - DSV and Tehnottest halls, warehouses, tennis courts.
The shared utility hall leaves the loading doors out (doors:false override), so the cell
adds the loading bays, parked trucks, court fences, lamps and worn paths itself."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point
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
    """point off metres outside edge i of building b, u metres along it"""
    Rr = _ccw(b["ring"])
    p, q = np.array(Rr[i], float), np.array(Rr[(i + 1) % len(Rr)], float)
    d = (q - p); d /= np.hypot(*d)
    n = np.array([d[1], -d[0]])                      # outward for a ccw ring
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
    """True when the whole loading-bay footprint (du along the wall, do out from it)
    stays inside the cell box bx - buildings here reach over the cell line."""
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
    """Loading shutter in a concrete surround, standing 2-9 cm out of the blank hall wall."""
    col = r.choice(DOOR)
    if lod == 0:
        m.block("concrete", w, u - 2.0, 0.0, 4.0, .16, .02, .08, "#a19d93")            # lintel
        m.block("concrete", w, u - 2.0, 0.0, .13, 3.9, .02, .08, "#a19d93")
        m.block("concrete", w, u + 1.87, 0.0, .13, 3.9, .02, .08, "#a19d93")
        m.block("pvc", w, u - 1.72, .12, 3.44, 3.5, .02, .07, col)                       # slatted leaf
        k = 7
        for i in range(k):
            m.block("pvc", w, u - 1.72, .18 + i * (3.4 / k), 3.44, .07, .07, .09, col if i % 2 else "#6d7674")
        m.block("metal_dark", w, u - 1.72, .12, 3.44, .14, .02, .08, "#43474a")
        m.block("concrete", w, u - 2.2, 3.85, 4.4, .13, 0, .85, "#a5a199")              # dock canopy
    else:
        m.block("pvc", w, u - 1.72, .12, 3.44, 3.5, .0, .05, col)


def truck(m, x, y, rot, lod, r):
    """Box truck: cargo box, cab, six wheels. rot = heading deg, +x = nose."""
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


def fence_clip(m, ring, bx, lod, h=2.0, step=2.6):
    """Post-and-rail fence around a pitch, clipped to the cell box (bx = x0,y0,x1,y1);
    edges that lie on the box line are left open."""
    if lod >= 1:
        return
    from shapely.geometry import box as SBox
    g = Polygon(_ccw(list(ring))).buffer(1.2).intersection(SBox(*bx))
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
                m.tube("metal_dark", [(x, y, ground(x, y)), (x, y, ground(x, y) + h)], .035, 5, "#565a5c")
            for lv in (.35, h * .6, h):
                m.tube("metal", [(p[0], p[1], ground(*p) + lv), (q[0], q[1], ground(*q) + lv)], .02, 4, "#77797a")


def path(m, pts, w=1.4, mat="gravel", dz=.09):
    m.drape(mat, LineString(pts).buffer(w, cap_style=2), dz, 2.0)


def build(cell, m, lod):
    from ks import D
    r = rng(cell, "yard")
    bx = cell_box(cell).buffer(-0.5).bounds
    bs = [b for b in D.in_cell("buildings", cell)]
    dsv = D.by_id["w167326878"]; tn = D.by_id["w167326479"]
    w = edge_wall(dsv, 0)
    for u in (14, 32, 50, 68, 86, 104, 120):
        if bay_ok(dsv, 0, u, 0.0, bx):
            bay(m, w, u, lod, r)
    w = edge_wall(tn, 0)
    for u in (12, 25, 38, 51, 64, 77, 90, 103):
        if bay_ok(tn, 0, u, 0.0, bx):
            bay(m, w, u, lod, r)
    # trucks and containers standing in the yard, clear of lanes and footprints
    for b, i, us, off in ((dsv, 0, (40, 75), 5.5), (tn, 2, (30, 65, 100), 6.0)):
        for u in us:
            x, y, ang = wall_point(b, i, u, off)
            if free(bs, x, y) and truck_ok(x, y, ang, bx) and not R.blocks_lane(x, y, ang, 3.8, 1.4):
                truck(m, x, y, ang, lod, r)
    # tennis courts: fence each one, a worn path from the road
    for a in D.in_cell("areas", cell):
        t = a.get("tags") or {}
        if t.get("sport") == "tennis":
            fence_clip(m, a["ring"], bx, lod)
    # worn gravel paths from the road to the hall doors, narrow and straight-ish
    path(m, [(9543.0, -44.0), (9551.0, -52.0), (9556.0, -60.0)], 0.9, dz=.06)
    path(m, [(9494.0, -92.0), (9503.0, -101.0), (9512.0, -110.0)], 1.0, dz=.05)
    path(m, [(9432.0, -20.0), (9441.0, -29.0), (9450.0, -38.0)], 0.9, dz=.05)


def place(cell):
    from ks import D
    sf = surfaces(cell)
    x0, y0, x1, y1 = cell_box(cell).buffer(-1.0).bounds
    bs = [Polygon(_ccw(b["ring"])) for b in D.in_cell("buildings", cell)]
    pav = sf.get("pavement")
    def ok(x, y, lm=0.6):
        return x0 + 0.5 <= x <= x1 - 0.5 and y0 + 0.5 <= y <= y1 - 0.5 and \
               not R.in_lane(x, y, lm) and not any(g.contains(Point(x, y)) for g in bs)
    for rd in D.in_cell("roads", cell):
        ln = LineString(rd["pts"])
        off = rd["width"] / 2 + 0.9
        for s in range(15, int(ln.length) - 5, 55):
            p = ln.interpolate(s); a = ln.interpolate(max(0, s - 1)); b = ln.interpolate(min(ln.length, s + 1))
            dx, dy = b.x - a.x, b.y - a.y; d = math.hypot(dx, dy) or 1
            nx, ny = -dy / d, dx / d
            for side in (1, -1):
                x, y = p.x + nx * side * off, p.y + ny * side * off
                if not ok(x, y):
                    continue
                yield "lights/lamp_steel", x, y, ground(x, y), math.degrees(math.atan2(p.y - y, p.x - x)), 1.0
                break
    for x, y in ((9560.0, -66.0), (9420.0, -2.0)):
        if not ok(x, y):
            continue
        yield "furniture/container_green", x, y, ground(x, y), 25.0, 1.0
    for x, y in ((9543.4, -65.7), (9429.7, -29.1)):
        if not ok(x, y):
            continue
        yield "furniture/bin_steel", x, y, ground(x, y), 140.0, 1.0