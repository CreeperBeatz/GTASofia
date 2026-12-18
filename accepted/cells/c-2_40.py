"""c-2_40: wholesale and garages on the Obelya side of the rail cut - the huge М&M
hall, a three-storey box now used as a warehouse, garage rows, and the road where
the service track crosses Обелско шосе twice. Detail: loading apron and wheel stops
by the wholesale hall, level-crossing posts with raised red-white booms, crossbucks
and lamp heads at the three crossings, drums and pallets in the garage yard."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, cell_box
from ks import roads as R

DRUM = ["#7c5a40", "#5f6e62", "#6b675e", "#7a4a3a", "#6e7a72"]
WHITE = "#d8d5cc"
RED = "#b23a2e"
_HSG = None
_RAILBUF = None


def _hsg():
    global _HSG
    if _HSG is None:
        _HSG = shapely.union_all([b.poly().buffer(.3) for b in D.buildings])
    return _HSG


def _railbuf():
    """Everything within 2.5 m of a rail centre line - tracks, ballast shoulders."""
    global _RAILBUF
    if _RAILBUF is None:
        _RAILBUF = shapely.union_all([R.line(r) for r in R.by_id().values()
                                      if "rail" in str(r.get("kind") or "")]).buffer(2.5)
    return _RAILBUF


def free(x, y, m=1.0):
    """Ground where clutter may stand: out of every traffic lane, out of buildings
    and out of the rail buffers."""
    p = Point(x, y)
    return (not R.in_lane(x, y, m)) and (not _hsg().contains(p)) and (not _railbuf().contains(p))


def box_ok(x, y, rot, L, W, m=0.5):
    """True when all four corners of an L x W box at (x, y, rot) stand on free ground."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for su in (-1, 1):
        for sv in (-1, 1):
            px = x + su * L / 2 * ca - sv * W / 2 * sa
            py = y + su * L / 2 * sa + sv * W / 2 * ca
            if not free(px, py, m):
                return False
    return True


def in_cell(x, y, cell, pad=1.2):
    x0, y0, x1, y1 = cell_box(cell).bounds
    return x0 + pad < x < x1 - pad and y0 + pad < y < y1 - pad


def container(m, x, y, rot, color, lod):
    z = ground(x, y)
    L, W, H = 6.06, 2.44, 2.59
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(u, v, h):
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + h)

    for s in (-1, 1):
        m.box("wood", P(s * (L / 2 - .6), 0, .05), (.24, W + .2, .1), rot, "#6f5f4c")
    m.box("metal", (x, y, z + .1 + H / 2), (L, W, H), rot, color)
    if lod: return
    for su in (-1, 1):
        for sv in (-1, 1):
            m.box("metal", P(su * (L / 2 - .07), sv * (W / 2 - .07), .1 + H / 2), (.14, .14, H + .02), rot, "#4a4640")
    for sv in (-1, 1):
        m.tube("metal", [P(L / 2 + .05, sv * W / 4, .3), P(L / 2 + .05, sv * W / 4, .1 + H - .15)], .03, sides=5, color="#8e8a80")


def pallets(m, x, y, rot, n, lod, r):
    z = ground(x, y)
    for k in range(n):
        m.box("wood", (x + r.uniform(-.06, .06), y + r.uniform(-.06, .06), z + .065 + k * .15), (1.2, .8, .13), rot + r.uniform(-7, 7), "#9a8a68" if k % 2 else "#8a7a58")


def drums(m, x, y, n, lod, r):
    for k in range(n):
        px, py = x + r.uniform(-.9, .9), y + r.uniform(-.9, .9)
        if not free(px, py, .6): continue
        zz = ground(px, py)
        m.tube("metal", [(px, py, zz), (px, py, zz + .95)], .3, sides=10, color=r.choice(DRUM))


def wheel_stops(m, p0, p1, lod):
    """Low concrete wheel stops along a parking line - 12 cm, below car-door height."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    if L < 1: return
    n = max(1, round(L / 3.0))
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    for k in range(n):
        t = (k + .5) / n
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        m.box("concrete", (x, y, ground(x, y) + .06), (1.4, .28, .12), ang, "#a5a199")


def crossing(m, cell, road_id, cx, cy, lod):
    """Rail level crossing: on the right of each approach a boom post with a raised
    red-white boom and two red lamp heads; further back a white crossbuck facing the
    oncoming driver. Posts stand clear of the lane buffer and of the rails."""
    r = R.by_id().get(road_id)
    if r is None: return
    ls = R.line(r)
    s = ls.project(Point(cx, cy))
    a, b = ls.interpolate(max(0.0, s - .8)), ls.interpolate(min(ls.length, s + .8))
    dx, dy = b.x - a.x, b.y - a.y
    nrm = math.hypot(dx, dy) or 1.0
    dx, dy = dx / nrm, dy / nrm            # road direction at the crossing
    nx, ny = -dy, dx                       # left-hand normal
    w = r.get("width", 6.0)
    lat = w / 2 + 1.1                      # lateral stand-off: outside the lane buffer
    for along, sgn in ((1, -1), (-1, 1)):  # right-hand side of each approach
        px = cx + dx * along * (w / 2 + 2.6) + nx * sgn * lat
        py = cy + dy * along * (w / 2 + 2.6) + ny * sgn * lat
        if not in_cell(px, py, cell) or not free(px, py, .5): continue
        z = ground(px, py)
        m.box("concrete", (px, py, z + .12), (.5, .5, .24), 0, "#a8a49a")             # base
        for h0, h1, col in ((0, .45, WHITE), (.45, .72, RED), (.72, 1.02, WHITE), (1.02, 1.22, RED)):
            m.box("metal", (px, py, z + (h0 + h1) / 2), (.15, .15, h1 - h0), 0, col)  # striped post
        m.box("metal_dark", (px, py, z + 1.26), (.22, .22, .12), 0, "#3a3d40")        # boom hinge
        if not lod:
            for k in range(8):                                                        # boom, raised
                col = WHITE if k % 2 == 0 else RED
                m.box("metal", (px, py, z + 1.32 + .5 * (k + .5)), (.1, .1, .5), 0, col)
        for lv in (2.35, 2.62):                                                       # lamp heads toward the road
            lx, ly = px - nx * .16 * sgn, py - ny * .16 * sgn
            m.box("metal_dark", (lx, ly, z + lv), (.2, .16, .2), math.degrees(math.atan2(dy, dx)), "#33363a")
            m.quad("light_red", (lx - dx * .11, ly - dy * .11, z + lv - .06),
                   (lx + dx * .11, ly + dy * .11, z + lv - .06),
                   (lx + dx * .11, ly + dy * .11, z + lv + .06),
                   (lx - dx * .11, ly - dy * .11, z + lv + .06), "#c22b20")
        # crossbuck further back on the same side, its face toward the driver
        qx = cx + dx * along * (w / 2 + 9.0) + nx * sgn * (lat + .6)
        qy = cy + dy * along * (w / 2 + 9.0) + ny * sgn * (lat + .6)
        if in_cell(qx, qy, cell) and free(qx, qy, .5):
            qz = ground(qx, qy)
            m.tube("metal", [(qx, qy, qz), (qx, qy, qz + 2.35)], .045, sides=6, color="#8e8a80")
            # sign plane: facing back along the approach; X planks at +/-45 deg in it
            fx, fy = -dx * along, -dy * along                     # facing direction
            hx, hy = fy, -fx                                      # horizontal axis in the plane
            s2, ah, bw = .7071, .62, .085
            c0 = (qx, qy, qz + 1.95)
            d1 = (hx * s2, hy * s2, s2)
            d2 = (hx * s2, hy * s2, -s2)
            for d, t in ((d1, d2), (d2, d1)):                     # the two planks
                p1 = tuple(c0[i] - ah * d[i] - bw * t[i] for i in range(3))
                p2 = tuple(c0[i] + ah * d[i] - bw * t[i] for i in range(3))
                p3 = tuple(c0[i] + ah * d[i] + bw * t[i] for i in range(3))
                p4 = tuple(c0[i] - ah * d[i] + bw * t[i] for i in range(3))
                m.quad("flat", p1, p2, p3, p4, "#e8e6e0")
                m.quad("flat", p4, p3, p2, p1, "#e8e6e0")         # back face too


def build(cell, m, lod):
    r = rng(cell, "whsl240")
    x0, y0, x1, y1 = cell_box(cell).bounds

    def put(x, y):
        return x0 + 2.5 < x < x1 - 2.5 and y0 + 2.5 < y < y1 - 2.5

    # loading apron along the north face of the М&M hall (its road wall), 12 cm high
    b = D.by_id.get("w26671985")
    if b is not None:
        E = [e for e in b.get("edges") or [] if e.get("party", 0) < .5 and e.get("road_dist") is not None]
        if E:
            e = min(E, key=lambda e: e["road_dist"])
            ring = b["ring"]
            i = e["i"]
            p0, p1 = ring[i], ring[(i + 1) % len(ring)]
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if L > 8:
                ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
                nx, ny = uy, -ux                                     # outward of a CCW ring
                wdt = min(4.5, max(2.0, e["road_dist"] - 1.6))
                cxm, cym = (p0[0] + p1[0]) / 2 + nx * (1.0 + wdt / 2), (p0[1] + p1[1]) / 2 + ny * (1.0 + wdt / 2)
                ang = math.degrees(math.atan2(uy, ux))
                zz = min(ground(*p0), ground(*p1))
                m.box("concrete", (cxm, cym, zz + .06), (L - 1, wdt, .12), ang, "#b0aca2")
                if not lod:                                          # joint lines every 6 m
                    for k in range(1, int(L / 6)):
                        t = k * 6.0 / L
                        jx, jy = p0[0] + ux * L * t + nx * (1.0 + wdt / 2), p0[1] + uy * L * t + ny * (1.0 + wdt / 2)
                        m.box("concrete", (jx, jy, zz + .125), (.06, wdt, .015), ang, "#8f8b81")
    # wheel stops in the wholesale parking line north of the hall
    wheel_stops(m, (-2186, 6572), (-2166, 6572), lod)
    wheel_stops(m, (-2146, 6574), (-2126, 6574), lod)
    # yard clutter: containers and pallets in the open strip north of the hall,
    # corners verified clear of the siding that curves through it
    for x, y, rot, col in ((-2178, 6580, 8, "#5e6e62"), (-2154, 6582, 45, "#7a4a3a")):
        if put(x, y) and box_ok(x, y, rot, 6.06, 2.44, .6):
            container(m, x, y, rot, col, lod)
    if put(-2160, 6578) and box_ok(-2160, 6578, 4, 1.4, 1.0, .5): pallets(m, -2160, 6578, 4, r.randint(2, 4), lod, r)
    if put(-2098, 6572) and box_ok(-2098, 6572, 0, 1.4, 1.0, .5): pallets(m, -2098, 6572, 0, r.randint(1, 3), lod, r)
    # garage yard: drums and a pallet by the garage row
    if put(-2058, 6447) and free(-2058, 6447, 1.0): drums(m, -2058, 6447, r.randint(3, 5), lod, r)
    if put(-2064, 6443) and free(-2064, 6443, 1.0): pallets(m, -2064, 6443, 22, r.randint(1, 3), lod, r)
    # the three road x rail crossings
    crossing(m, cell, "w342137047", -2141, 6598, lod)
    crossing(m, cell, "w1188713502", -2013, 6540, lod)
    crossing(m, cell, "w1188713502", -2003, 6550, lod)