"""c48_-10 Mladost 1, metro and the two towers: the plaza in front of the metro.

What is here, and what it looks like (from the map + Mladost 1 stock):
  - a covered bicycle parking canopy where the line-4 entrance wants one
  - two small kiosks (МАГАЗИН) on the grass strip between road and parking
  - a construction fence around the bare site west of the metro
  - benches, steel bins and an info board at both metro entrances,
    a bench and a bin at the west tower's staircase door
The plaza furniture is steel and concrete, muted; the kiosk walls are
sun-faded plaster, the fascia signs the only saturated colour.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R
from signs import sign_uv

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}

BIKE1 = (7895.34, -3462.38)         # covered bicycle parking on the carriageway -> pushed out
METRO1 = (7889.41, -3477.95)        # line 4, ул. Жечо Гюмюшев
METRO2 = (7897.73, -3449.24)        # line 4, бул. Андрей Ляпчев
TOWER_ENT = (7845.6, -3586.1)       # staircase door of the west tower (w166111592)
KIOSKS = ((7910.0, -3564.0), (7916.0, -3566.0))
KIOSK_FACE = (7926.0, -3573.0)      # toward the road / parking
SITE = ((7813.2, -3456.5), (7874.5, -3477.9), (7857.4, -3529.5))   # bare site west of the metro


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _z(x, y, sf):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _road_dir(x, y, rad=18.0):
    """angle (deg) of the nearest drivable road line at the nearest point"""
    best, bd = None, 1e18
    for r in R.drivable():
        g = LineString(r["pts"])
        d = g.distance(Point(x, y))
        if d < bd and d < rad:
            bd = d
            best = g
    if best is None:
        return 0.0
    q = nearest_points(Point(x, y), best)[1]
    q2 = shapely.line_interpolate_point(best, min(shapely.line_locate_point(best, q) + 2.0, best.length))
    return math.degrees(math.atan2(q2.y - q.y, q2.x - q.x))


def _frame(a_deg):
    """(right, forward) unit vectors for a rot of a_deg (forward = +x at rot 0)"""
    a = math.radians(a_deg)
    return (-math.sin(a), math.cos(a)), (math.cos(a), math.sin(a))


def _kiosk(m, x, y, a, wall_col, lod):
    """small shop kiosk: plaster walls, shop glass, fascia sign, flat roof slab"""
    U, F = _frame(a)

    def P(u, v):
        return (x + u * U[0] + v * F[0], y + u * U[1] + v * F[1])

    W, Dp, H = 3.0, 2.3, 2.5
    hw, hd = W / 2, Dp / 2
    zs = [float(ground(*P(u, v))) for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
    z0 = max(zs)
    if lod > 0:   # far: one block + fascia
        m.prism("plaster", [P(-hw, -hd), P(hw, -hd), P(hw, hd), P(-hw, hd)], z0, z0 + H, top=True, color=wall_col)
        a0, a1 = P(-1.1, hd + .02), P(1.1, hd + .02)
        m.quad("sign", (*a0, z0 + H * .84), (*a1, z0 + H * .84), (*a1, z0 + H * .84 + .35), (*a0, z0 + H * .84 + .35), uv=sign_uv("shop=kiosk"))
        return
    # walls (wound so the normals point outwards)
    for (u0, v0, u1, v1) in ((hw, -hd, -hw, -hd), (hw, hd, hw, -hd), (-hw, hd, hw, hd), (-hw, -hd, -hw, hd)):
        a0, a1 = P(u0, v0), P(u1, v1)
        m.quad("plaster", (*a0, z0), (*a1, z0), (*a1, z0 + H), (*a0, z0 + H), color=wall_col)
    # front: low band, shop glass, fascia band
    a0, a1 = P(hw, hd), P(-hw, hd)
    m.quad("plaster", (*a0, z0), (*a1, z0), (*a1, z0 + .75), (*a0, z0 + .75), color=wall_col)
    m.quad("glass_shop", (*P(1.2, hd - .04), z0 + .75), (*P(-1.2, hd - .04), z0 + .75), (*P(-1.2, hd - .04), z0 + 2.05), (*P(1.2, hd - .04), z0 + 2.05))
    m.quad("plaster", (*a0, z0 + 2.05), (*a1, z0 + 2.05), (*a1, z0 + H), (*a0, z0 + H), color=wall_col)
    m.quad("sign", (*P(-1.2, hd + .03), z0 + 2.08), (*P(1.2, hd + .03), z0 + 2.08), (*P(1.2, hd + .03), z0 + 2.45), (*P(-1.2, hd + .03), z0 + 2.45), uv=sign_uv("shop=kiosk"))
    # door leaf in the glass
    m.quad("door", (*P(-.45, hd - .02), z0 + .05), (*P(.45, hd - .02), z0 + .05), (*P(.45, hd - .02), z0 + 2.0), (*P(-.45, hd - .02), z0 + 2.0))
    # roof slab with a small overhang
    m.prism("metal_dark", [P(-hw - .15, -hd - .15), P(hw + .15, -hd - .15), P(hw + .15, hd + .15), P(-hw - .15, hd + .15)], z0 + H, z0 + H + .14, top=True)
    return


def _fence(m, a, b, lod):
    """construction hoarding: posts, solid sheet panels, top rail, one edge"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    step = 2.4 if lod == 0 else 4.8
    n = max(1, int(round(L / step)))
    r = rng(a, b, "hoard")
    pts = [(a[0] + ux * L * i / n, a[1] + uy * L * i / n) for i in range(n + 1)]
    for (px, py) in pts:
        zg = float(ground(px, py))
        m.tube("metal_dark", [(px, py, zg - .05), (px, py, zg + 1.8)], .05, 5)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        z0 = min(float(ground(x0, y0)), float(ground(x1, y1)))
        col = "#8d9094" if (i + r.randrange(2)) % 3 else "#a7a9ab"
        m.quad("metal", (x0, y0, z0 + .08), (x1, y1, z0 + .08), (x1, y1, z0 + 1.72), (x0, y0, z0 + 1.72), color=col)
    m.tube("metal_dark", [(pts[0][0], pts[0][1], float(ground(*pts[0])) + 1.78),
                          (pts[-1][0], pts[-1][1], float(ground(*pts[-1])) + 1.78)], .04, 5)
    return


def build(cell, m, lod):
    if lod > 1:
        return
    sf = surfaces(cell)

    # ---- covered bicycle parking canopy beside the pushed-out rack spot
    q = R.push_out(*BIKE1, gap=.8)
    if q is not None:
        a = _road_dir(q[0], q[1]) + 90.0     # canopy length along the road
        U, F = _frame(a)
        hw, hd = 2.1, .9
        ux, uy = q[0] - BIKE1[0], q[1] - BIKE1[1]
        d = math.hypot(ux, uy) or 1.0
        ux, uy = ux / d, uy / d
        cx = cy = corners = None
        for shift in (0.0, .6, 1.2, 1.8, 2.4):     # slide away from the lane until the roof is clear
            tx, ty = float(q[0]) + ux * shift, float(q[1]) + uy * shift
            cs = [(tx + u * U[0] + v * F[0], ty + u * U[1] + v * F[1]) for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
            if not any(R.in_lane(x, y) for x, y in cs):
                cx, cy, corners = tx, ty, cs
                break
        if corners is not None:
            z0 = max(float(ground(*c)) for c in corners)
            for c in corners:
                m.tube("metal_dark", [(c[0], c[1], float(ground(*c)) - .05), (c[0], c[1], z0 + 2.3)], .07, 6)
            # sloped roof: high over v=-hd, low over v=+hd; underside so it reads from below
            m.quad("metal", (*corners[0], z0 + 2.3), (*corners[1], z0 + 2.3), (*corners[2], z0 + 2.14), (*corners[3], z0 + 2.14))
            m.quad("metal", (*corners[3], z0 + 2.14), (*corners[2], z0 + 2.14), (*corners[1], z0 + 2.3), (*corners[0], z0 + 2.3))
            m.quad("metal_dark", (*corners[0], z0 + 2.3), (*corners[1], z0 + 2.3), (*corners[1], z0 + 2.06), (*corners[0], z0 + 2.06))
            m.quad("metal_dark", (*corners[2], z0 + 2.14), (*corners[3], z0 + 2.14), (*corners[3], z0 + 2.06), (*corners[2], z0 + 2.06))

    # ---- two kiosks on the grass strip, facing the road and the parking
    for i, (kx, ky) in enumerate(KIOSKS):
        a = math.degrees(math.atan2(KIOSK_FACE[1] - ky, KIOSK_FACE[0] - kx))
        _kiosk(m, kx, ky, a, ("#d8cfba", "#c9c2b2")[i], lod)

    # ---- construction hoarding around the bare site west of the metro
    c = ((SITE[0][0] + SITE[1][0] + SITE[2][0]) / 3, (SITE[0][1] + SITE[1][1] + SITE[2][1]) / 3)

    def inward(p, t=.8):
        vx, vy = c[0] - p[0], c[1] - p[1]
        d = math.hypot(vx, vy) or 1.0
        return (p[0] + vx / d * t, p[1] + vy / d * t)
    for i in range(3):
        _fence(m, inward(SITE[i]), inward(SITE[(i + 1) % 3]), lod)
    return


def place(cell):
    sf = surfaces(cell)

    def ok(x, y):
        return not R.in_lane(x, y, .25) and _cls(sf, x, y) not in ("building", "cut", "carriageway", "water")

    def face(x, y, tx, ty):
        return math.degrees(math.atan2(ty - y, tx - x))

    # ---- metro entrance 1: benches either side along the pavement, info board, bin
    a = _road_dir(*METRO1)
    ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
    for s, nm in ((-2.2, "furniture/bench_iron"), (2.2, "furniture/bench")):
        bx, by = METRO1[0] + ux * s, METRO1[1] + uy * s
        if ok(bx, by):
            yield nm, bx, by, _z(bx, by, sf), face(bx, by, *METRO1), 1.0
    bx, by = METRO1[0] - ux * 3.6, METRO1[1] - uy * 3.6
    if ok(bx, by):
        yield "furniture/info_board", bx, by, _z(bx, by, sf), face(bx, by, *METRO1), 1.0
    bx, by = METRO1[0] + ux * 1.1, METRO1[1] + uy * 1.1
    if ok(bx, by):
        yield "furniture/bin_steel", bx, by, _z(bx, by, sf), 0, 1.0

    # ---- metro entrance 2: a bench and a bin
    a = _road_dir(*METRO2)
    ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
    bx, by = METRO2[0] + ux * 2.2, METRO2[1] + uy * 2.2
    if ok(bx, by):
        yield "furniture/bench_iron", bx, by, _z(bx, by, sf), face(bx, by, *METRO2), 1.0
    bx, by = METRO2[0] - ux * 1.2, METRO2[1] - uy * 1.2
    if ok(bx, by):
        yield "furniture/bin_steel", bx, by, _z(bx, by, sf), 0, 1.0

    # ---- bin by the covered bike parking
    q = R.push_out(*BIKE1, gap=.6)
    if q is not None and ok(q[0] + 1.3, q[1] + .7):
        yield "furniture/bin_steel", q[0] + 1.3, q[1] + .7, _z(q[0] + 1.3, q[1] + .7, sf), 0, 1.0

    # ---- west tower staircase door: a bench and a bin
    bx, by = TOWER_ENT[0] - 3.2, TOWER_ENT[1] - 1.0
    if ok(bx, by):
        yield "furniture/bench_iron", bx, by, _z(bx, by, sf), face(bx, by, *TOWER_ENT), 1.0
        yield "furniture/bin_steel", bx - .8, by - 1.2, _z(bx - .8, by - 1.2, sf), 0, 1.0

    # ---- a bin in front of each kiosk
    for kx, ky in KIOSKS:
        aa = math.atan2(KIOSK_FACE[1] - ky, KIOSK_FACE[0] - kx)
        bx, by = kx + math.cos(aa) * 1.8, ky + math.sin(aa) * 1.8
        if ok(bx, by):
            yield "furniture/bin_steel", bx, by, _z(bx, by, sf), 0, 1.0
    return